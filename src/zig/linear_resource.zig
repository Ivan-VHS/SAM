const std = @import("std");

pub const ResourceKind = enum(u8) { file, memory, device, dma, library, process };
pub const BorrowMode = enum(u8) { shared, exclusive };
pub const EffectOperation = enum(u8) {
    console_read, console_write, filesystem_read, filesystem_write,
    network_receive, network_send, process_spawn, native_invoke,
    device_read, device_write, memory_allocate, memory_release,
};
pub const OwnershipMode = enum(u8) { value, borrow_shared, borrow_exclusive, move };

pub const Rights = struct {
    pub const read: u32 = 1 << 0;
    pub const write: u32 = 1 << 1;
    pub const move: u32 = 1 << 2;
    pub const release: u32 = 1 << 3;
    pub const execute: u32 = 1 << 4;
    pub const manage: u32 = 1 << 5;
};

const MaxSlots = 128;
const MaxSharedBorrows = 32;
const MaxGrants = 128;
const MaxDynamicCalls = 64;

const Slot = struct {
    generation: u32 = 1,
    owner_id: u64 = 0,
    kind: ResourceKind = .memory,
    rights: u32 = 0,
    payload: u64 = 0,
    active: bool = false,
    retired: bool = false,
    exclusive_lease: u64 = 0,
    shared_count: u32 = 0,
    shared_leases: [MaxSharedBorrows]u64 = [_]u64{0} ** MaxSharedBorrows,
};

pub const ResourceRegistry = struct {
    mutex: std.Thread.Mutex = .{},
    slots: [MaxSlots]Slot = [_]Slot{Slot{}} ** MaxSlots,
    capacity: usize = 0,
    next_owner: u64 = 1,
    next_lease: u64 = 1,

    pub fn init(self: *ResourceRegistry, capacity: usize) !void {
        if (capacity == 0 or capacity > MaxSlots) return error.InvalidCapacity;
        self.* = .{};
        self.capacity = capacity;
    }

    pub fn acquire(self: *ResourceRegistry, kind: ResourceKind, rights: u32, payload: u64) !Owner {
        if (rights == 0) return error.PermissionDenied;
        self.mutex.lock();
        defer self.mutex.unlock();
        if (self.next_owner == std.math.maxInt(u64)) return error.IdentityExhausted;
        for (self.slots[0..self.capacity], 0..) |*slot, index| {
            if (slot.active or slot.retired) continue;
            if (slot.generation == 0) slot.generation = 1;
            slot.owner_id = self.next_owner;
            self.next_owner += 1;
            slot.kind = kind;
            slot.rights = rights;
            slot.payload = payload;
            slot.active = true;
            slot.exclusive_lease = 0;
            slot.shared_count = 0;
            slot.shared_leases = [_]u64{0} ** MaxSharedBorrows;
            return Owner{
                .registry = self, .slot = @intCast(index), .generation = slot.generation,
                .owner_id = slot.owner_id, .kind = kind, .rights = rights, .valid = true,
            };
        }
        return error.RegistryFull;
    }

    fn validateLocked(self: *ResourceRegistry, owner: *const Owner, required: u32) !*Slot {
        if (!owner.valid or owner.slot >= self.capacity) return error.StaleOwner;
        const slot = &self.slots[owner.slot];
        if (!slot.active or slot.generation != owner.generation or slot.owner_id != owner.owner_id)
            return error.StaleOwner;
        if (slot.kind != owner.kind) return error.WrongResourceKind;
        if ((slot.rights & required) != required) return error.PermissionDenied;
        return slot;
    }

    fn anyBorrow(slot: *const Slot) bool {
        return slot.exclusive_lease != 0 or slot.shared_count != 0;
    }
};

pub const Owner = struct {
    registry: *ResourceRegistry,
    slot: u32,
    generation: u32,
    owner_id: u64,
    kind: ResourceKind,
    rights: u32,
    valid: bool,

    pub fn read(self: *Owner) !u64 {
        const registry = self.registry;
        registry.mutex.lock();
        defer registry.mutex.unlock();
        const slot = try registry.validateLocked(self, Rights.read);
        if (slot.exclusive_lease != 0) return error.BorrowConflict;
        return slot.payload;
    }

    pub fn write(self: *Owner, payload: u64) !void {
        const registry = self.registry;
        registry.mutex.lock();
        defer registry.mutex.unlock();
        const slot = try registry.validateLocked(self, Rights.write);
        if (ResourceRegistry.anyBorrow(slot)) return error.BorrowConflict;
        slot.payload = payload;
    }

    pub fn canMove(self: *Owner) bool {
        const registry = self.registry;
        registry.mutex.lock();
        defer registry.mutex.unlock();
        const slot = registry.validateLocked(self, Rights.move) catch return false;
        return !ResourceRegistry.anyBorrow(slot);
    }

    pub fn canBorrow(self: *Owner, mode: BorrowMode) bool {
        const registry = self.registry;
        registry.mutex.lock();
        defer registry.mutex.unlock();
        const required = if (mode == .shared) Rights.read else Rights.write;
        const slot = registry.validateLocked(self, required) catch return false;
        if (mode == .exclusive) return !ResourceRegistry.anyBorrow(slot);
        return slot.exclusive_lease == 0;
    }

    pub fn move(self: *Owner) !Owner {
        const registry = self.registry;
        registry.mutex.lock();
        defer registry.mutex.unlock();
        const slot = try registry.validateLocked(self, Rights.move);
        if (ResourceRegistry.anyBorrow(slot)) return error.BorrowConflict;
        if (registry.next_owner == std.math.maxInt(u64)) return error.IdentityExhausted;
        slot.owner_id = registry.next_owner;
        registry.next_owner += 1;
        self.valid = false;
        return Owner{
            .registry = registry, .slot = self.slot, .generation = self.generation,
            .owner_id = slot.owner_id, .kind = self.kind, .rights = self.rights, .valid = true,
        };
    }

    pub fn release(self: *Owner) !void {
        const registry = self.registry;
        registry.mutex.lock();
        defer registry.mutex.unlock();
        const slot = try registry.validateLocked(self, Rights.release);
        if (ResourceRegistry.anyBorrow(slot)) return error.BorrowConflict;
        slot.active = false;
        slot.owner_id = 0;
        slot.payload = 0;
        if (slot.generation == std.math.maxInt(u32)) {
            slot.retired = true;
        } else {
            slot.generation += 1;
        }
        self.valid = false;
    }

    pub fn borrow(self: *Owner, mode: BorrowMode) !BorrowLease {
        const registry = self.registry;
        registry.mutex.lock();
        defer registry.mutex.unlock();
        const required = if (mode == .shared) Rights.read else Rights.write;
        const slot = try registry.validateLocked(self, required);
        if (mode == .exclusive and ResourceRegistry.anyBorrow(slot)) return error.BorrowConflict;
        if (mode == .shared and slot.exclusive_lease != 0) return error.BorrowConflict;
        if (registry.next_lease == std.math.maxInt(u64)) return error.IdentityExhausted;
        const lease_id = registry.next_lease;
        registry.next_lease += 1;
        if (mode == .exclusive) {
            slot.exclusive_lease = lease_id;
        } else {
            for (&slot.shared_leases) |*entry| {
                if (entry.* == 0) {
                    entry.* = lease_id;
                    slot.shared_count += 1;
                    return BorrowLease{
                        .registry = registry, .slot = self.slot, .generation = self.generation,
                        .lease_id = lease_id, .mode = mode, .active = true,
                    };
                }
            }
            return error.BorrowLimit;
        }
        return BorrowLease{
            .registry = registry, .slot = self.slot, .generation = self.generation,
            .lease_id = lease_id, .mode = mode, .active = true,
        };
    }
};

pub const BorrowLease = struct {
    registry: *ResourceRegistry,
    slot: u32,
    generation: u32,
    lease_id: u64,
    mode: BorrowMode,
    active: bool,

    fn validateLocked(self: *BorrowLease) !*Slot {
        if (!self.active or @as(usize, self.slot) >= self.registry.capacity) return error.StaleLease;
        const slot = &self.registry.slots[self.slot];
        if (!slot.active or slot.generation != self.generation) return error.StaleLease;
        if (self.mode == .exclusive) {
            if (slot.exclusive_lease != self.lease_id) return error.StaleLease;
        } else {
            var found = false;
            for (slot.shared_leases) |id| {
                if (id == self.lease_id) found = true;
            }
            if (!found) return error.StaleLease;
        }
        return slot;
    }

    pub fn read(self: *BorrowLease) !u64 {
        self.registry.mutex.lock();
        defer self.registry.mutex.unlock();
        const slot = try self.validateLocked();
        return slot.payload;
    }

    pub fn write(self: *BorrowLease, payload: u64) !void {
        self.registry.mutex.lock();
        defer self.registry.mutex.unlock();
        const slot = try self.validateLocked();
        if (self.mode != .exclusive) return error.PermissionDenied;
        slot.payload = payload;
    }

    pub fn close(self: *BorrowLease) !void {
        self.registry.mutex.lock();
        defer self.registry.mutex.unlock();
        const slot = try self.validateLocked();
        if (self.mode == .exclusive) {
            slot.exclusive_lease = 0;
        } else {
            for (&slot.shared_leases) |*id| {
                if (id.* == self.lease_id) {
                    id.* = 0;
                    slot.shared_count -= 1;
                    break;
                }
            }
        }
        self.active = false;
    }
};

pub const CapabilityRequest = struct {
    principal: u64,
    resource: u64,
    object_id: u64,
    generation: u32,
    operation: EffectOperation,
    range_start: u64,
    range_end: u64,
};

pub const CapabilityToken = struct { id: u64 };

const Grant = struct {
    token_id: u64,
    request: CapabilityRequest,
    expires_at: u64,
    remaining: u32,
    active: bool = true,
};

pub const HostAuthority = struct {
    mutex: std.Thread.Mutex = .{},
    grants: [MaxGrants]Grant = [_]Grant{Grant{
        .token_id = 0, .request = undefined, .expires_at = 0, .remaining = 0, .active = false,
    }} ** MaxGrants,
    next_id: u64 = 1,

    pub fn issue(self: *HostAuthority, request: CapabilityRequest, expires_at: u64, quota: u32) !CapabilityToken {
        if (request.generation == 0 or request.range_end <= request.range_start or expires_at == 0 or quota == 0)
            return error.InvalidGrant;
        self.mutex.lock();
        defer self.mutex.unlock();
        for (&self.grants) |*grant| {
            if (grant.active) continue;
            if (self.next_id == std.math.maxInt(u64)) return error.IdentityExhausted;
            const id = self.next_id;
            self.next_id += 1;
            grant.* = .{ .token_id = id, .request = request, .expires_at = expires_at, .remaining = quota, .active = true };
            return .{ .id = id };
        }
        return error.GrantTableFull;
    }

    pub fn authorizeBatch(self: *HostAuthority, tokens: []const CapabilityToken, requests: []const CapabilityRequest, now: u64) !void {
        if (tokens.len != requests.len) return error.MissingGrant;
        self.mutex.lock();
        defer self.mutex.unlock();

        var selected: [MaxGrants]*Grant = undefined;
        if (tokens.len > MaxGrants) return error.GrantTableFull;
        for (tokens, requests, 0..) |token, request, index| {
            var found: ?*Grant = null;
            for (&self.grants) |*grant| {
                if (!grant.active) continue;
                if (grant.token_id == token.id) { found = grant; break; }
            }
            const grant = found orelse return error.MissingGrant;
            if (grant.expires_at <= now) return error.ExpiredGrant;
            if (grant.request.principal != request.principal or grant.request.resource != request.resource or
                grant.request.object_id != request.object_id or grant.request.generation != request.generation)
                return error.WrongScope;
            if (grant.request.operation != request.operation) return error.WrongOperation;
            if (request.range_start < grant.request.range_start or request.range_end > grant.request.range_end or
                request.range_end <= request.range_start) return error.OutOfRange;
            if (grant.remaining == 0) return error.QuotaExhausted;
            selected[index] = grant;
        }
        for (selected[0..tokens.len]) |grant| grant.remaining -= 1;
    }
};

pub const DynamicValue = union(enum) {
    invalid: void,
    integer: i64,
    owner: Owner,
    lease: BorrowLease,
};

pub const DynamicParameter = struct {
    value_kind: std.meta.Tag(DynamicValue),
    ownership: OwnershipMode,
};

pub const DynamicContext = struct {
    principal: u64,
    resource: u64,
    object_id: u64,
    generation: u32,
    range_start: u64,
    range_end: u64,
    now: u64,
};

pub const DynamicImplementation = *const fn (*anyopaque, []const DynamicValue) anyerror!DynamicValue;

pub const DynamicContract = struct {
    symbol: u64,
    signature: u64,
    parameters: []const DynamicParameter,
    effects: []const EffectOperation,
    implementation: DynamicImplementation,
    context: *anyopaque,
};

pub const DynamicCallRegistry = struct {
    calls: [MaxDynamicCalls]?DynamicContract = [_]?DynamicContract{null} ** MaxDynamicCalls,

    pub fn register(self: *DynamicCallRegistry, contract: DynamicContract) !void {
        if (contract.symbol == 0 or contract.signature == 0)
            return error.InvalidContract;
        for (&self.calls) |*entry| {
            if (entry.* != null and entry.*.?.symbol == contract.symbol) return error.DuplicateSymbol;
            if (entry.* == null) { entry.* = contract; return; }
        }
        return error.RegistryFull;
    }

    pub fn dispatch(
        self: *DynamicCallRegistry,
        authority: *HostAuthority,
        symbol: u64,
        signature: u64,
        arguments: []DynamicValue,
        tokens: []const CapabilityToken,
        requests: []const CapabilityRequest,
        now: u64,
    ) !DynamicValue {
        var found: ?DynamicContract = null;
        for (self.calls) |entry| if (entry) |contract| {
            if (contract.symbol == symbol) { found = contract; break; }
        };
        const contract = found orelse return error.UnknownSymbol;
        if (contract.signature != signature or arguments.len != contract.parameters.len)
            return error.SignatureMismatch;
        var linear_count: usize = 0;
        if (arguments.len > 16) return error.ArityLimit;
        for (arguments, contract.parameters) |value, parameter| {
            switch (parameter.ownership) {
                .value => if (std.meta.activeTag(value) != .integer) return error.TypeMismatch,
                .move, .borrow_shared, .borrow_exclusive => {
                    linear_count += 1;
                    if (linear_count > 1) return error.LinearArity;
                    switch (value) {
                        .owner => |owner| {
                            if (parameter.ownership == .move and !owner.canMove()) return error.MoveUnavailable;
                            if (parameter.ownership == .borrow_shared and !owner.canBorrow(.shared)) return error.BorrowUnavailable;
                            if (parameter.ownership == .borrow_exclusive and !owner.canBorrow(.exclusive)) return error.BorrowUnavailable;
                        },
                        else => return error.OwnershipMismatch,
                    }
                },
            }
        }
        // A reused token cannot consume quota twice in one operation batch.
        for (tokens, 0..) |token, index| {
            for (tokens[0..index]) |prior| {
                if (prior.id == token.id) return error.DuplicateGrant;
            }
        }
        try authority.authorizeBatch(tokens, requests, now);

        var prepared: [16]DynamicValue = undefined;
        var lease: ?BorrowLease = null;
        defer {
            if (lease) |*active| active.close() catch {};
        }
        for (contract.parameters, 0..) |parameter, index| {
            switch (parameter.ownership) {
                .value => prepared[index] = arguments[index],
                .move => switch (&arguments[index]) {
                    .owner => |owner| {
                        prepared[index] = .{ .owner = try owner.move() };
                        arguments[index] = .{ .invalid = {} };
                    },
                    else => return error.OwnershipMismatch,
                },
                .borrow_shared, .borrow_exclusive => {
                    const mode: BorrowMode = if (parameter.ownership == .borrow_shared) .shared else .exclusive;
                    switch (&arguments[index]) {
                        .owner => |owner| {
                            lease = try owner.borrow(mode);
                            prepared[index] = .{ .lease = lease.? };
                        },
                        else => return error.OwnershipMismatch,
                    }
                },
            }
        }
        const result = try contract.implementation(contract.context, prepared[0..arguments.len]);
        return result;
    }
};

test "owner move invalidates prior identity and preserves resource" {
    var registry: ResourceRegistry = .{};
    try registry.init(4);
    var owner = try registry.acquire(.memory, Rights.read | Rights.write | Rights.move | Rights.release, 41);
    var moved = try owner.move();
    try std.testing.expectError(error.StaleOwner, owner.read());
    try std.testing.expectEqual(@as(u64, 41), try moved.read());
}

test "shared and exclusive borrow leases obey owner access rules" {
    var registry: ResourceRegistry = .{};
    try registry.init(2);
    var owner = try registry.acquire(.memory, Rights.read | Rights.write | Rights.move | Rights.release, 5);
    var a = try owner.borrow(.shared);
    var b = try owner.borrow(.shared);
    try std.testing.expectError(error.BorrowConflict, owner.move());
    try a.close();
    try b.close();
    var exclusive = try owner.borrow(.exclusive);
    try std.testing.expectError(error.BorrowConflict, owner.read());
    try exclusive.write(9);
    try exclusive.close();
    try std.testing.expectEqual(@as(u64, 9), try owner.read());
}

test "effect capability is required before dynamic move" {
    var registry: ResourceRegistry = .{};
    try registry.init(1);
    var owner = try registry.acquire(.memory, Rights.read | Rights.move | Rights.release, 77);
    try std.testing.expectEqual(@as(u64, 77), try owner.read());
    var authority: HostAuthority = .{};
    const request = CapabilityRequest{
        .principal = 1, .resource = 2, .object_id = 3, .generation = 1,
        .operation = .filesystem_read, .range_start = 0, .range_end = 64,
    };
    const token = try authority.issue(request, 100, 1);
    const tokens = [_]CapabilityToken{token};
    const requests = [_]CapabilityRequest{request};
    try authority.authorizeBatch(&tokens, &requests, 10);
    try std.testing.expectError(error.QuotaExhausted, authority.authorizeBatch(&tokens, &requests, 10));
    _ = &owner;
}
