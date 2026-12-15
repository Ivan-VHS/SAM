package dak.automerge.sam

import java.util.concurrent.atomic.AtomicLong

enum class SafetyResourceKind { FILE, MEMORY, DEVICE, DMA, LIBRARY, PROCESS }
enum class SafetyBorrowMode { SHARED, EXCLUSIVE }
enum class SafetyOwnership { VALUE, BORROW_SHARED, BORROW_EXCLUSIVE, MOVE }
enum class SafetyEffect {
    CONSOLE_READ, CONSOLE_WRITE, FILESYSTEM_READ, FILESYSTEM_WRITE,
    NETWORK_RECEIVE, NETWORK_SEND, PROCESS_SPAWN, NATIVE_INVOKE,
    DEVICE_READ, DEVICE_WRITE, MEMORY_ALLOCATE, MEMORY_RELEASE
}

class ResourceSafetyException(val code: String, message: String) : IllegalStateException(message)

internal data class ResourceState<T>(
    var value: T,
    val kind: SafetyResourceKind,
    val rights: Set<String>,
    var generation: Long,
    var ownerId: Long,
    var active: Boolean = true,
    var nextLease: Long = 1,
    val leases: MutableMap<Long, SafetyBorrowMode> = mutableMapOf()
)

interface LinearOwnerBox {
    fun canMove(): Boolean
    fun canBorrow(mode: SafetyBorrowMode): Boolean
    fun moveBoxed(): Any
    fun borrowBoxed(mode: SafetyBorrowMode): AutoCloseable
}

private val nextOwnerId = AtomicLong(1)

class ResourceOwner<T> private constructor(
    private val state: ResourceState<T>,
    private val generation: Long,
    private val ownerId: Long
) : LinearOwnerBox, AutoCloseable {
    private var valid = true

    companion object {
        fun <T> create(value: T, kind: SafetyResourceKind, rights: Set<String>): ResourceOwner<T> {
            val known = setOf("read", "write", "move", "release", "execute", "manage")
            if (rights.isEmpty() || !known.containsAll(rights)) {
                throw ResourceSafetyException("invalid-rights", "empty or unknown resource rights")
            }
            val id = nextOwnerId.getAndIncrement()
            if (id <= 0) throw ResourceSafetyException("identity-exhausted", "owner identity exhausted")
            val state = ResourceState(value, kind, rights.toSet(), 1, id)
            return ResourceOwner(state, 1, id)
        }
    }

    private fun validate(right: String? = null) {
        if (!valid || !state.active || state.generation != generation || state.ownerId != ownerId) {
            throw ResourceSafetyException("stale-owner", "owner was moved, released or invalidated")
        }
        if (right != null && right !in state.rights) {
            throw ResourceSafetyException("permission-denied", "resource right was not granted")
        }
    }

    @Synchronized
    fun read(): T = synchronized(state) {
        validate("read")
        if (state.leases.values.contains(SafetyBorrowMode.EXCLUSIVE)) {
            throw ResourceSafetyException("borrow-conflict", "exclusive borrow blocks owner reads")
        }
        state.value
    }

    @Synchronized
    fun write(value: T) = synchronized(state) {
        validate("write")
        if (state.leases.isNotEmpty()) throw ResourceSafetyException("borrow-conflict", "active lease blocks owner write")
        state.value = value
    }

    @Synchronized
    override fun canMove(): Boolean = synchronized(state) {
        valid && state.active && state.generation == generation && state.ownerId == ownerId &&
            "move" in state.rights && state.leases.isEmpty()
    }

    @Synchronized
    override fun canBorrow(mode: SafetyBorrowMode): Boolean = synchronized(state) {
        if (!valid || !state.active || state.generation != generation || state.ownerId != ownerId) return@synchronized false
        if (mode == SafetyBorrowMode.SHARED && "read" !in state.rights) return@synchronized false
        if (mode == SafetyBorrowMode.EXCLUSIVE && "write" !in state.rights) return@synchronized false
        if (mode == SafetyBorrowMode.EXCLUSIVE) state.leases.isEmpty()
        else !state.leases.values.contains(SafetyBorrowMode.EXCLUSIVE)
    }

    fun move(): ResourceOwner<T> = synchronized(state) {
        validate("move")
        if (state.leases.isNotEmpty()) throw ResourceSafetyException("borrow-conflict", "cannot move with active borrows")
        val id = nextOwnerId.getAndIncrement()
        if (id <= 0) throw ResourceSafetyException("identity-exhausted", "owner identity exhausted")
        state.ownerId = id
        valid = false
        ResourceOwner(state, generation, id)
    }

    override fun moveBoxed(): Any = move()

    fun borrow(mode: SafetyBorrowMode): BorrowLease<T> = synchronized(state) {
        validate(if (mode == SafetyBorrowMode.SHARED) "read" else "write")
        if (mode == SafetyBorrowMode.EXCLUSIVE && state.leases.isNotEmpty()) {
            throw ResourceSafetyException("borrow-conflict", "exclusive borrow conflicts with active lease")
        }
        if (mode == SafetyBorrowMode.SHARED && state.leases.values.contains(SafetyBorrowMode.EXCLUSIVE)) {
            throw ResourceSafetyException("borrow-conflict", "shared borrow conflicts with exclusive lease")
        }
        val id = state.nextLease++
        if (id <= 0) throw ResourceSafetyException("lease-exhausted", "borrow identity exhausted")
        state.leases[id] = mode
        BorrowLease(state, generation, id, mode)
    }

    override fun borrowBoxed(mode: SafetyBorrowMode): AutoCloseable = borrow(mode)

    fun release() = synchronized(state) {
        validate("release")
        if (state.leases.isNotEmpty()) throw ResourceSafetyException("borrow-conflict", "cannot release with active borrows")
        state.active = false
        state.ownerId = 0
        state.generation += 1
        valid = false
    }

    override fun close() = release()
}

class BorrowLease<T> internal constructor(
    private val state: ResourceState<T>,
    private val generation: Long,
    private val id: Long,
    val mode: SafetyBorrowMode
) : AutoCloseable {
    private var active = true

    private fun validate() {
        if (!active || !state.active || state.generation != generation || state.leases[id] != mode) {
            throw ResourceSafetyException("stale-lease", "borrow lease has expired")
        }
    }

    fun read(): T = synchronized(state) {
        validate()
        state.value
    }

    fun write(value: T) = synchronized(state) {
        validate()
        if (mode != SafetyBorrowMode.EXCLUSIVE) {
            throw ResourceSafetyException("permission-denied", "shared borrow is read-only")
        }
        state.value = value
    }

    override fun close() = synchronized(state) {
        validate()
        state.leases.remove(id)
        active = false
    }
}

data class CapabilityRequest(
    val principal: String,
    val resource: String,
    val objectId: String,
    val generation: Long,
    val operation: SafetyEffect,
    val rangeStart: Long,
    val rangeEnd: Long
)

class CapabilityToken internal constructor(internal val id: Long)

class HostCapabilityAuthority {
    private data class Grant(
        val request: CapabilityRequest,
        val expiresAt: Long,
        var remaining: Int
    )
    private val grants = mutableMapOf<Long, Grant>()
    private var nextId = 1L

    @Synchronized
    fun issue(request: CapabilityRequest, expiresAt: Long, quota: Int): CapabilityToken {
        if (request.principal.isBlank() || request.resource.isBlank() || request.objectId.isBlank() ||
            request.generation <= 0 || request.rangeStart < 0 || request.rangeEnd <= request.rangeStart ||
            expiresAt <= 0 || quota <= 0) {
            throw ResourceSafetyException("invalid-grant", "capability grant is malformed")
        }
        val id = nextId++
        if (id <= 0) throw ResourceSafetyException("identity-exhausted", "capability token IDs exhausted")
        grants[id] = Grant(request, expiresAt, quota)
        return CapabilityToken(id)
    }

    @Synchronized
    fun authorizeBatch(requests: List<Pair<CapabilityToken, CapabilityRequest>>, now: Long) {
        val seen = mutableSetOf<Long>()
        val selected = mutableListOf<Grant>()
        for ((token, request) in requests) {
            if (!seen.add(token.id)) throw ResourceSafetyException("duplicate-grant", "capability reused in one batch")
            val grant = grants[token.id] ?: throw ResourceSafetyException("missing-grant", "effect has no host grant")
            val actual = grant.request
            if (grant.expiresAt <= now) throw ResourceSafetyException("expired-grant", "host grant expired")
            if (actual.principal != request.principal || actual.resource != request.resource) {
                throw ResourceSafetyException("wrong-principal", "host principal or resource mismatch")
            }
            if (actual.objectId != request.objectId || actual.generation != request.generation) {
                throw ResourceSafetyException("wrong-object", "object or generation mismatch")
            }
            if (actual.operation != request.operation) throw ResourceSafetyException("wrong-operation", "operation not granted")
            if (request.rangeStart < actual.rangeStart || request.rangeEnd > actual.rangeEnd ||
                request.rangeEnd <= request.rangeStart) throw ResourceSafetyException("out-of-range", "range exceeds grant")
            if (grant.remaining <= 0) throw ResourceSafetyException("quota-exceeded", "operation quota exhausted")
            selected += grant
        }
        selected.forEach { it.remaining -= 1 }
    }
}

data class DynamicParameter(
    val validate: (Any?) -> Boolean,
    val ownership: SafetyOwnership
)
data class DynamicContext(
    val principal: String, val resource: String, val objectId: String,
    val generation: Long, val rangeStart: Long, val rangeEnd: Long, val now: Long
)
data class DynamicCallContract(
    val signature: String,
    val parameters: List<DynamicParameter>,
    val effects: List<SafetyEffect>,
    val validateResult: (Any?) -> Boolean,
    val implementation: (List<Any?>) -> Any?
)

class DynamicCallRegistry {
    private val entries = mutableMapOf<String, DynamicCallContract>()

    @Synchronized
    fun register(name: String, contract: DynamicCallContract) {
        if (name.isBlank() || contract.signature.isBlank() || entries.containsKey(name) ||
            contract.effects.distinct().size != contract.effects.size) {
            throw ResourceSafetyException("invalid-registration", "dynamic call contract invalid or duplicate")
        }
        entries[name] = contract
    }

    fun dispatch(
        name: String,
        signature: String,
        args: List<Any?>,
        authority: HostCapabilityAuthority,
        grants: Map<SafetyEffect, CapabilityToken>,
        context: DynamicContext
    ): Any? {
        val contract = synchronized(this) { entries[name] }
            ?: throw ResourceSafetyException("unknown-symbol", "dynamic symbol is not registered")
        if (contract.signature != signature || args.size != contract.parameters.size) {
            throw ResourceSafetyException("signature-mismatch", "dynamic signature or arity mismatch")
        }
        var linearCount = 0
        contract.parameters.forEachIndexed { index, parameter ->
            val value = args[index]
            if (!parameter.validate(value)) throw ResourceSafetyException("type-mismatch", "dynamic argument failed validation")
            if (parameter.ownership != SafetyOwnership.VALUE) {
                val owner = value as? LinearOwnerBox
                    ?: throw ResourceSafetyException("ownership-mismatch", "linear argument is not an owner")
                linearCount++
                if (linearCount > 1) throw ResourceSafetyException("linear-arity", "v1 admits one linear argument per call")
                val admissible = when (parameter.ownership) {
                    SafetyOwnership.MOVE -> owner.canMove()
                    SafetyOwnership.BORROW_SHARED -> owner.canBorrow(SafetyBorrowMode.SHARED)
                    SafetyOwnership.BORROW_EXCLUSIVE -> owner.canBorrow(SafetyBorrowMode.EXCLUSIVE)
                    SafetyOwnership.VALUE -> true
                }
                if (!admissible) throw ResourceSafetyException("ownership-unavailable", "linear operation is not admissible")
            }
        }
        val requests = contract.effects.map { effect ->
            val token = grants[effect] ?: throw ResourceSafetyException("missing-grant", "declared effect has no host grant")
            token to CapabilityRequest(context.principal, context.resource, context.objectId,
                context.generation, effect, context.rangeStart, context.rangeEnd)
        }
        authority.authorizeBatch(requests, context.now)

        val prepared = args.toMutableList()
        val leases = mutableListOf<AutoCloseable>()
        try {
            contract.parameters.forEachIndexed { index, parameter ->
                if (parameter.ownership == SafetyOwnership.BORROW_SHARED ||
                    parameter.ownership == SafetyOwnership.BORROW_EXCLUSIVE) {
                    val owner = args[index] as LinearOwnerBox
                    val mode = if (parameter.ownership == SafetyOwnership.BORROW_SHARED) SafetyBorrowMode.SHARED
                        else SafetyBorrowMode.EXCLUSIVE
                    val lease = owner.borrowBoxed(mode)
                    leases += lease
                    prepared[index] = lease
                }
            }
            contract.parameters.forEachIndexed { index, parameter ->
                if (parameter.ownership == SafetyOwnership.MOVE) {
                    prepared[index] = (args[index] as LinearOwnerBox).moveBoxed()
                }
            }
            val result = contract.implementation(prepared)
            if (!contract.validateResult(result)) throw ResourceSafetyException("result-mismatch", "dynamic result failed validation")
            return result
        } finally {
            leases.asReversed().forEach { it.close() }
        }
    }
}
