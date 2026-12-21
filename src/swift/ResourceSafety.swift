import Foundation

public enum SafetyResourceKind: String { case file, memory, device, dma, library, process }
public enum SafetyBorrowMode { case shared, exclusive }
public enum SafetyOwnership { case value, borrowShared, borrowExclusive, move }
public enum SafetyEffect: String, Hashable {
    case consoleRead, consoleWrite, filesystemRead, filesystemWrite
    case networkReceive, networkSend, processSpawn, nativeInvoke
    case deviceRead, deviceWrite, memoryAllocate, memoryRelease
}

public struct ResourceSafetyError: Error, Equatable {
    public let code: String
    public init(_ code: String) { self.code = code }
}

private final class ResourceState<Value> {
    let lock = NSRecursiveLock()
    var value: Value
    let kind: SafetyResourceKind
    let rights: Set<String>
    var generation: UInt64 = 1
    var ownerID: UInt64
    var active = true
    var nextLease: UInt64 = 1
    var leases: [UInt64: SafetyBorrowMode] = [:]

    init(_ value: Value, kind: SafetyResourceKind, rights: Set<String>, ownerID: UInt64) {
        self.value = value
        self.kind = kind
        self.rights = rights
        self.ownerID = ownerID
    }
}

private enum OwnerSequence {
    static let lock = NSLock()
    static var value: UInt64 = 1
    static func next() throws -> UInt64 {
        lock.lock(); defer { lock.unlock() }
        guard value < UInt64.max else { throw ResourceSafetyError("identity-exhausted") }
        let result = value
        value += 1
        return result
    }
}

public protocol LinearOwnerBox: AnyObject {
    func canMove() -> Bool
    func canBorrow(_ mode: SafetyBorrowMode) -> Bool
    func moveBoxed() throws -> Any
    func borrowBoxed(_ mode: SafetyBorrowMode) throws -> AnyObject
}

public final class ResourceOwner<Value>: LinearOwnerBox {
    private let state: ResourceState<Value>
    private let generation: UInt64
    private let ownerID: UInt64
    private var valid = true

    private init(state: ResourceState<Value>, generation: UInt64, ownerID: UInt64) {
        self.state = state
        self.generation = generation
        self.ownerID = ownerID
    }

    public static func create(
        _ value: Value,
        kind: SafetyResourceKind,
        rights: Set<String>
    ) throws -> ResourceOwner<Value> {
        let allowed: Set<String> = ["read", "write", "move", "release", "execute", "manage"]
        guard !rights.isEmpty, rights.isSubset(of: allowed) else {
            throw ResourceSafetyError("invalid-rights")
        }
        let id = try OwnerSequence.next()
        let state = ResourceState(value, kind: kind, rights: rights, ownerID: id)
        return ResourceOwner(state: state, generation: 1, ownerID: id)
    }

    private func validate(_ right: String? = nil) throws {
        guard valid, state.active, state.generation == generation, state.ownerID == ownerID else {
            throw ResourceSafetyError("stale-owner")
        }
        if let right, !state.rights.contains(right) { throw ResourceSafetyError("permission-denied") }
    }

    public var resourceKind: SafetyResourceKind { state.kind }
    public var currentGeneration: UInt64 { generation }

    public func read() throws -> Value {
        state.lock.lock(); defer { state.lock.unlock() }
        try validate("read")
        if state.leases.values.contains(.exclusive) { throw ResourceSafetyError("borrow-conflict") }
        return state.value
    }

    public func write(_ value: Value) throws {
        state.lock.lock(); defer { state.lock.unlock() }
        try validate("write")
        guard state.leases.isEmpty else { throw ResourceSafetyError("borrow-conflict") }
        state.value = value
    }

    public func canMove() -> Bool {
        state.lock.lock(); defer { state.lock.unlock() }
        return valid && state.active && state.generation == generation &&
            state.ownerID == ownerID && state.rights.contains("move") && state.leases.isEmpty
    }

    public func canBorrow(_ mode: SafetyBorrowMode) -> Bool {
        state.lock.lock(); defer { state.lock.unlock() }
        guard valid && state.active && state.generation == generation && state.ownerID == ownerID else { return false }
        if mode == .shared && !state.rights.contains("read") { return false }
        if mode == .exclusive && !state.rights.contains("write") { return false }
        if mode == .exclusive { return state.leases.isEmpty }
        return !state.leases.values.contains(.exclusive)
    }

    public func move() throws -> ResourceOwner<Value> {
        state.lock.lock(); defer { state.lock.unlock() }
        try validate("move")
        guard state.leases.isEmpty else { throw ResourceSafetyError("borrow-conflict") }
        let id = try OwnerSequence.next()
        state.ownerID = id
        valid = false
        return ResourceOwner(state: state, generation: generation, ownerID: id)
    }

    public func moveBoxed() throws -> Any { try move() }

    public func borrow(_ mode: SafetyBorrowMode) throws -> BorrowLease<Value> {
        state.lock.lock(); defer { state.lock.unlock() }
        try validate(mode == .shared ? "read" : "write")
        if mode == .exclusive ? !state.leases.isEmpty : state.leases.values.contains(.exclusive) {
            throw ResourceSafetyError("borrow-conflict")
        }
        guard state.nextLease < UInt64.max else { throw ResourceSafetyError("lease-exhausted") }
        let id = state.nextLease
        state.nextLease += 1
        state.leases[id] = mode
        return BorrowLease(state: state, generation: generation, id: id, mode: mode)
    }

    public func borrowBoxed(_ mode: SafetyBorrowMode) throws -> AnyObject { try borrow(mode) }

    public func release() throws {
        state.lock.lock(); defer { state.lock.unlock() }
        try validate("release")
        guard state.leases.isEmpty else { throw ResourceSafetyError("borrow-conflict") }
        state.active = false
        state.ownerID = 0
        state.generation &+= 1
        valid = false
    }
}

public final class BorrowLease<Value>: AnyObject {
    private let state: ResourceState<Value>
    private let generation: UInt64
    private let id: UInt64
    public let mode: SafetyBorrowMode
    private var active = true

    fileprivate init(state: ResourceState<Value>, generation: UInt64, id: UInt64, mode: SafetyBorrowMode) {
        self.state = state
        self.generation = generation
        self.id = id
        self.mode = mode
    }

    private func validate() throws {
        guard active, state.active, state.generation == generation, state.leases[id] == mode else {
            throw ResourceSafetyError("stale-lease")
        }
    }

    public func read() throws -> Value {
        state.lock.lock(); defer { state.lock.unlock() }
        try validate()
        return state.value
    }

    public func write(_ value: Value) throws {
        state.lock.lock(); defer { state.lock.unlock() }
        try validate()
        guard mode == .exclusive else { throw ResourceSafetyError("permission-denied") }
        state.value = value
    }

    public func close() throws {
        state.lock.lock(); defer { state.lock.unlock() }
        try validate()
        state.leases.removeValue(forKey: id)
        active = false
    }
}

public struct CapabilityRequest {
    public let principal: String
    public let resource: String
    public let objectID: String
    public let generation: UInt64
    public let operation: SafetyEffect
    public let range: Range<UInt64>
}

public struct CapabilityToken: Hashable { fileprivate let id: UUID }

public final class HostCapabilityAuthority {
    private struct Grant {
        let request: CapabilityRequest
        let expiresAt: UInt64
        var remaining: UInt64
    }
    private let lock = NSRecursiveLock()
    private var grants: [CapabilityToken: Grant] = [:]

    public init() {}

    public func issue(_ request: CapabilityRequest, expiresAt: UInt64, quota: UInt64) throws -> CapabilityToken {
        guard !request.principal.isEmpty, !request.resource.isEmpty, !request.objectID.isEmpty,
            request.generation > 0, !request.range.isEmpty, expiresAt > 0, quota > 0 else {
            throw ResourceSafetyError("invalid-grant")
        }
        let token = CapabilityToken(id: UUID())
        lock.lock(); defer { lock.unlock() }
        grants[token] = Grant(request: request, expiresAt: expiresAt, remaining: quota)
        return token
    }

    public func authorizeBatch(_ requests: [(CapabilityToken, CapabilityRequest)], now: UInt64) throws {
        lock.lock(); defer { lock.unlock() }
        var seen = Set<CapabilityToken>()
        var selected: [CapabilityToken] = []
        for (token, request) in requests {
            guard seen.insert(token).inserted else { throw ResourceSafetyError("duplicate-grant") }
            guard let grant = grants[token] else { throw ResourceSafetyError("missing-grant") }
            guard grant.expiresAt > now else { throw ResourceSafetyError("expired-grant") }
            guard grant.request.principal == request.principal && grant.request.resource == request.resource else {
                throw ResourceSafetyError("wrong-principal")
            }
            guard grant.request.objectID == request.objectID && grant.request.generation == request.generation else {
                throw ResourceSafetyError("wrong-object")
            }
            guard grant.request.operation == request.operation else { throw ResourceSafetyError("wrong-operation") }
            guard request.range.lowerBound >= grant.request.range.lowerBound &&
                request.range.upperBound <= grant.request.range.upperBound && !request.range.isEmpty else {
                throw ResourceSafetyError("out-of-range")
            }
            guard grant.remaining > 0 else { throw ResourceSafetyError("quota-exceeded") }
            selected.append(token)
        }
        for token in selected { grants[token]!.remaining -= 1 }
    }
}

public enum DynamicOwnership { case value, borrowShared, borrowExclusive, move }
public struct DynamicParameter {
    public let validate: (Any) -> Bool
    public let ownership: DynamicOwnership
    public init(ownership: DynamicOwnership, validate: @escaping (Any) -> Bool) {
        self.ownership = ownership
        self.validate = validate
    }
}

public struct DynamicContext {
    public let principal: String
    public let resource: String
    public let objectID: String
    public let generation: UInt64
    public let range: Range<UInt64>
    public let now: UInt64
}

public struct DynamicCallContract {
    public let signature: String
    public let parameters: [DynamicParameter]
    public let effects: [SafetyEffect]
    public let validateResult: (Any) -> Bool
    public let implementation: ([Any]) throws -> Any
}

public final class DynamicCallRegistry {
    private let lock = NSRecursiveLock()
    private var entries: [String: DynamicCallContract] = [:]

    public init() {}

    public func register(_ name: String, contract: DynamicCallContract) throws {
        lock.lock(); defer { lock.unlock() }
        guard !name.isEmpty, !contract.signature.isEmpty, entries[name] == nil,
            Set(contract.effects).count == contract.effects.count else {
            throw ResourceSafetyError("invalid-registration")
        }
        entries[name] = contract
    }

    public func dispatch(
        _ name: String,
        signature: String,
        args: [Any],
        authority: HostCapabilityAuthority,
        grants: [SafetyEffect: CapabilityToken],
        context: DynamicContext
    ) throws -> Any {
        lock.lock()
        let contract = entries[name]
        lock.unlock()
        guard let contract else { throw ResourceSafetyError("unknown-symbol") }
        guard contract.signature == signature && args.count == contract.parameters.count else {
            throw ResourceSafetyError("signature-mismatch")
        }

        var linearCount = 0
        for (value, parameter) in zip(args, contract.parameters) {
            guard parameter.validate(value) else { throw ResourceSafetyError("type-mismatch") }
            if case .value = parameter.ownership { continue }
            guard let owner = value as? LinearOwnerBox else { throw ResourceSafetyError("ownership-mismatch") }
            linearCount += 1
            guard linearCount <= 1 else { throw ResourceSafetyError("linear-arity") }
            switch parameter.ownership {
            case .move: guard owner.canMove() else { throw ResourceSafetyError("move-unavailable") }
            case .borrowShared: guard owner.canBorrow(.shared) else { throw ResourceSafetyError("borrow-unavailable") }
            case .borrowExclusive: guard owner.canBorrow(.exclusive) else { throw ResourceSafetyError("borrow-unavailable") }
            case .value: break
            }
        }

        var requests: [(CapabilityToken, CapabilityRequest)] = []
        for effect in contract.effects {
            guard let token = grants[effect] else { throw ResourceSafetyError("missing-grant") }
            requests.append((token, CapabilityRequest(
                principal: context.principal, resource: context.resource,
                objectID: context.objectID, generation: context.generation,
                operation: effect, range: context.range
            )))
        }
        try authority.authorizeBatch(requests, now: context.now)

        var prepared = args
        var leases: [BorrowLeaseBox] = []
        defer { for lease in leases.reversed() { try? lease.closeBoxed() } }
        for (index, parameter) in contract.parameters.enumerated() {
            if case .borrowShared = parameter.ownership {
                let lease = try (args[index] as! LinearOwnerBox).borrowBoxed(.shared) as! BorrowLeaseBox
                leases.append(lease); prepared[index] = lease
            } else if case .borrowExclusive = parameter.ownership {
                let lease = try (args[index] as! LinearOwnerBox).borrowBoxed(.exclusive) as! BorrowLeaseBox
                leases.append(lease); prepared[index] = lease
            }
        }
        for (index, parameter) in contract.parameters.enumerated() {
            if case .move = parameter.ownership { prepared[index] = try (args[index] as! LinearOwnerBox).moveBoxed() }
        }
        let result = try contract.implementation(prepared)
        guard contract.validateResult(result) else { throw ResourceSafetyError("result-mismatch") }
        return result
    }
}

public protocol BorrowLeaseBox: AnyObject {
    func closeBoxed() throws
}

extension BorrowLease: BorrowLeaseBox {
    public func closeBoxed() throws { try close() }
}

public enum ResourceSafetyProbe {
    public static func run() throws {
        let owner = try ResourceOwner<Int>.create(41, kind: .memory, rights: ["read", "write", "move", "release"])
        let sharedA = try owner.borrow(.shared)
        let sharedB = try owner.borrow(.shared)
        guard try sharedA.read() == 41 else { throw ResourceSafetyError("bad-shared-read") }
        do { _ = try owner.move(); throw ResourceSafetyError("move-with-borrow-accepted") }
        catch let error as ResourceSafetyError where error.code == "borrow-conflict" {}
        try sharedA.close(); try sharedB.close()
        let exclusive = try owner.borrow(.exclusive)
        do { _ = try owner.read(); throw ResourceSafetyError("owner-read-during-exclusive") }
        catch let error as ResourceSafetyError where error.code == "borrow-conflict" {}
        try exclusive.write(42); try exclusive.close()
        guard try owner.read() == 42 else { throw ResourceSafetyError("exclusive-write-lost") }

        let registry = DynamicCallRegistry()
        try registry.register("storage.consume", contract: DynamicCallContract(
            signature: "v1(move:Memory)->int",
            parameters: [DynamicParameter(ownership: .move, validate: { $0 is ResourceOwner<Int> })],
            effects: [.filesystemRead],
            validateResult: { $0 is Int },
            implementation: { values in try (values[0] as! ResourceOwner<Int>).read() }
        ))
        let target = try ResourceOwner<Int>.create(77, kind: .memory, rights: ["read", "move", "release"])
        let authority = HostCapabilityAuthority()
        let context = DynamicContext(
            principal: "sam-host", resource: "storage/log", objectID: "file-1",
            generation: 3, range: 0..<64, now: 10
        )
        do {
            _ = try registry.dispatch("storage.consume", signature: "v1(move:Memory)->int",
                args: [target], authority: authority, grants: [:], context: context)
            throw ResourceSafetyError("declared-effect-authorized-call")
        } catch let error as ResourceSafetyError where error.code == "missing-grant" {}
        guard try target.read() == 77 else { throw ResourceSafetyError("failed-grant-consumed-owner") }
        let request = CapabilityRequest(
            principal: context.principal, resource: context.resource,
            objectID: context.objectID, generation: context.generation,
            operation: .filesystemRead, range: context.range
        )
        let token = try authority.issue(request, expiresAt: 100, quota: 1)
        let result = try registry.dispatch("storage.consume", signature: "v1(move:Memory)->int",
            args: [target], authority: authority, grants: [.filesystemRead: token], context: context)
        guard (result as? Int) == 77 else { throw ResourceSafetyError("dynamic-result-mismatch") }
        do { _ = try target.read(); throw ResourceSafetyError("moved-owner-still-valid") }
        catch let error as ResourceSafetyError where error.code == "stale-owner" {}
        print("SAM_SWIFT_RESOURCE_SAFETY:PASS")
    }
}
