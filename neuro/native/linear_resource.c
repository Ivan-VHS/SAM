#include "linear_resource.h"

#include <string.h>

static void lock_registry(sam_resource_registry *registry) {
    while (atomic_flag_test_and_set_explicit(&registry->lock, memory_order_acquire)) {}
}
static void unlock_registry(sam_resource_registry *registry) {
    atomic_flag_clear_explicit(&registry->lock, memory_order_release);
}
static int has_borrow(const sam_resource_slot *slot) {
    return slot->exclusive_lease != 0u || slot->shared_count != 0u;
}
static sam_safety_status validate_owner(sam_resource_registry *registry,
    sam_owner_handle owner, sam_resource_slot **out) {
    if (registry == NULL || owner.slot >= registry->capacity ||
        owner.generation == 0u || owner.owner_id == 0u || out == NULL)
        return SAM_SAFETY_INVALID_ARGUMENT;
    sam_resource_slot *slot = &registry->slots[owner.slot];
    if (!slot->active || slot->retired || slot->generation != owner.generation ||
        slot->owner_id != owner.owner_id) return SAM_SAFETY_STALE_OWNER;
    if (slot->kind != owner.kind) return SAM_SAFETY_WRONG_KIND;
    if (slot->rights != owner.rights) return SAM_SAFETY_PERMISSION_DENIED;
    *out = slot;
    return SAM_SAFETY_OK;
}
static sam_safety_status validate_lease(sam_resource_registry *registry,
    sam_borrow_lease lease, sam_resource_slot **out) {
    if (registry == NULL || lease.slot >= registry->capacity ||
        lease.generation == 0u || lease.lease_id == 0u || out == NULL)
        return SAM_SAFETY_INVALID_ARGUMENT;
    if (lease.mode != SAM_BORROW_SHARED && lease.mode != SAM_BORROW_EXCLUSIVE)
        return SAM_SAFETY_STALE_LEASE;
    sam_resource_slot *slot = &registry->slots[lease.slot];
    if (!slot->active || slot->generation != lease.generation) return SAM_SAFETY_STALE_LEASE;
    if (lease.mode == SAM_BORROW_EXCLUSIVE) {
        if (slot->exclusive_lease != lease.lease_id) return SAM_SAFETY_STALE_LEASE;
    } else {
        uint32_t i; int found = 0;
        for (i = 0u; i < SAM_LINEAR_SHARED_BORROWS; ++i)
            if (slot->shared_leases[i] == lease.lease_id) found = 1;
        if (!found) return SAM_SAFETY_STALE_LEASE;
    }
    *out = slot;
    return SAM_SAFETY_OK;
}

sam_safety_status sam_resource_registry_init(sam_resource_registry *registry, uint32_t capacity) {
    uint32_t i;
    if (registry == NULL || capacity == 0u || capacity > SAM_LINEAR_RESOURCE_SLOTS)
        return SAM_SAFETY_INVALID_ARGUMENT;
    memset(registry, 0, sizeof(*registry));
    atomic_flag_clear_explicit(&registry->lock, memory_order_release);
    registry->capacity = capacity;
    registry->next_owner = 1u;
    registry->next_lease = 1u;
    for (i = 0u; i < capacity; ++i) registry->slots[i].generation = 1u;
    return SAM_SAFETY_OK;
}

sam_safety_status sam_resource_acquire(sam_resource_registry *registry, sam_resource_kind kind,
    uint32_t rights, uint64_t payload, sam_owner_handle *out) {
    uint32_t i;
    if (registry == NULL || out == NULL || registry->capacity == 0u || rights == 0u)
        return SAM_SAFETY_INVALID_ARGUMENT;
    lock_registry(registry);
    for (i = 0u; i < registry->capacity; ++i) {
        sam_resource_slot *slot = &registry->slots[i];
        if (slot->active || slot->retired) continue;
        if (registry->next_owner == UINT64_MAX) { unlock_registry(registry); return SAM_SAFETY_ID_EXHAUSTED; }
        slot->owner_id = registry->next_owner++;
        slot->kind = kind; slot->rights = rights; slot->payload = payload;
        slot->exclusive_lease = 0u; slot->shared_count = 0u;
        memset(slot->shared_leases, 0, sizeof(slot->shared_leases));
        slot->active = 1u;
        *out = (sam_owner_handle){i, slot->generation, slot->owner_id, kind, rights};
        unlock_registry(registry);
        return SAM_SAFETY_OK;
    }
    unlock_registry(registry);
    return SAM_SAFETY_TABLE_FULL;
}

sam_safety_status sam_resource_read(sam_resource_registry *registry, sam_owner_handle owner, uint64_t *out) {
    sam_resource_slot *slot = NULL; sam_safety_status status;
    if (registry == NULL || out == NULL) return SAM_SAFETY_INVALID_ARGUMENT;
    lock_registry(registry); status = validate_owner(registry, owner, &slot);
    if (status == SAM_SAFETY_OK && !(slot->rights & SAM_RIGHT_READ)) status = SAM_SAFETY_PERMISSION_DENIED;
    if (status == SAM_SAFETY_OK && slot->exclusive_lease) status = SAM_SAFETY_BORROW_CONFLICT;
    if (status == SAM_SAFETY_OK) *out = slot->payload;
    unlock_registry(registry); return status;
}

sam_safety_status sam_resource_write(sam_resource_registry *registry, sam_owner_handle owner, uint64_t value) {
    sam_resource_slot *slot = NULL; sam_safety_status status;
    if (registry == NULL) return SAM_SAFETY_INVALID_ARGUMENT;
    lock_registry(registry); status = validate_owner(registry, owner, &slot);
    if (status == SAM_SAFETY_OK && !(slot->rights & SAM_RIGHT_WRITE)) status = SAM_SAFETY_PERMISSION_DENIED;
    if (status == SAM_SAFETY_OK && has_borrow(slot)) status = SAM_SAFETY_BORROW_CONFLICT;
    if (status == SAM_SAFETY_OK) slot->payload = value;
    unlock_registry(registry); return status;
}

sam_safety_status sam_resource_can_move(sam_resource_registry *registry, sam_owner_handle owner) {
    sam_resource_slot *slot = NULL; sam_safety_status status;
    if (registry == NULL) return SAM_SAFETY_INVALID_ARGUMENT;
    lock_registry(registry); status = validate_owner(registry, owner, &slot);
    if (status == SAM_SAFETY_OK && !(slot->rights & SAM_RIGHT_MOVE)) status = SAM_SAFETY_PERMISSION_DENIED;
    if (status == SAM_SAFETY_OK && has_borrow(slot)) status = SAM_SAFETY_BORROW_CONFLICT;
    unlock_registry(registry); return status;
}

sam_safety_status sam_resource_move(sam_resource_registry *registry, sam_owner_handle owner, sam_owner_handle *out) {
    sam_resource_slot *slot = NULL; sam_safety_status status;
    if (registry == NULL || out == NULL) return SAM_SAFETY_INVALID_ARGUMENT;
    lock_registry(registry); status = validate_owner(registry, owner, &slot);
    if (status == SAM_SAFETY_OK && !(slot->rights & SAM_RIGHT_MOVE)) status = SAM_SAFETY_PERMISSION_DENIED;
    if (status == SAM_SAFETY_OK && has_borrow(slot)) status = SAM_SAFETY_BORROW_CONFLICT;
    if (status == SAM_SAFETY_OK && registry->next_owner == UINT64_MAX) status = SAM_SAFETY_ID_EXHAUSTED;
    if (status == SAM_SAFETY_OK) {
        slot->owner_id = registry->next_owner++;
        *out = (sam_owner_handle){owner.slot, slot->generation, slot->owner_id, slot->kind, slot->rights};
    }
    unlock_registry(registry); return status;
}

sam_safety_status sam_resource_release(sam_resource_registry *registry, sam_owner_handle owner) {
    sam_resource_slot *slot = NULL; sam_safety_status status;
    if (registry == NULL) return SAM_SAFETY_INVALID_ARGUMENT;
    lock_registry(registry); status = validate_owner(registry, owner, &slot);
    if (status == SAM_SAFETY_OK && !(slot->rights & SAM_RIGHT_RELEASE)) status = SAM_SAFETY_PERMISSION_DENIED;
    if (status == SAM_SAFETY_OK && has_borrow(slot)) status = SAM_SAFETY_BORROW_CONFLICT;
    if (status == SAM_SAFETY_OK) {
        slot->active = 0u; slot->owner_id = 0u; slot->payload = 0u;
        if (slot->generation == UINT32_MAX) slot->retired = 1u;
        else slot->generation++;
    }
    unlock_registry(registry); return status;
}

sam_safety_status sam_resource_borrow(sam_resource_registry *registry, sam_owner_handle owner,
    sam_borrow_mode mode, sam_borrow_lease *out) {
    sam_resource_slot *slot = NULL; sam_safety_status status; uint32_t i;
    if (registry == NULL || out == NULL || (mode != SAM_BORROW_SHARED && mode != SAM_BORROW_EXCLUSIVE))
        return SAM_SAFETY_INVALID_ARGUMENT;
    lock_registry(registry); status = validate_owner(registry, owner, &slot);
    if (status == SAM_SAFETY_OK && mode == SAM_BORROW_SHARED && !(slot->rights & SAM_RIGHT_READ))
        status = SAM_SAFETY_PERMISSION_DENIED;
    if (status == SAM_SAFETY_OK && mode == SAM_BORROW_EXCLUSIVE && !(slot->rights & SAM_RIGHT_WRITE))
        status = SAM_SAFETY_PERMISSION_DENIED;
    if (status == SAM_SAFETY_OK && mode == SAM_BORROW_EXCLUSIVE && has_borrow(slot))
        status = SAM_SAFETY_BORROW_CONFLICT;
    if (status == SAM_SAFETY_OK && mode == SAM_BORROW_SHARED && slot->exclusive_lease)
        status = SAM_SAFETY_BORROW_CONFLICT;
    if (status == SAM_SAFETY_OK && registry->next_lease == UINT64_MAX)
        status = SAM_SAFETY_ID_EXHAUSTED;
    if (status == SAM_SAFETY_OK) {
        uint64_t id = registry->next_lease++;
        if (mode == SAM_BORROW_EXCLUSIVE) slot->exclusive_lease = id;
        else {
            for (i = 0u; i < SAM_LINEAR_SHARED_BORROWS; ++i) if (!slot->shared_leases[i]) break;
            if (i == SAM_LINEAR_SHARED_BORROWS) status = SAM_SAFETY_LEASE_LIMIT;
            else { slot->shared_leases[i] = id; slot->shared_count++; }
        }
        if (status == SAM_SAFETY_OK) *out = (sam_borrow_lease){owner.slot, owner.generation, id, mode};
    }
    unlock_registry(registry); return status;
}

sam_safety_status sam_borrow_read(sam_resource_registry *registry, sam_borrow_lease lease, uint64_t *out) {
    sam_resource_slot *slot = NULL; sam_safety_status status;
    if (registry == NULL || out == NULL) return SAM_SAFETY_INVALID_ARGUMENT;
    lock_registry(registry); status = validate_lease(registry, lease, &slot);
    if (status == SAM_SAFETY_OK) *out = slot->payload;
    unlock_registry(registry); return status;
}

sam_safety_status sam_borrow_write(sam_resource_registry *registry, sam_borrow_lease lease, uint64_t value) {
    sam_resource_slot *slot = NULL; sam_safety_status status;
    if (registry == NULL) return SAM_SAFETY_INVALID_ARGUMENT;
    lock_registry(registry); status = validate_lease(registry, lease, &slot);
    if (status == SAM_SAFETY_OK && lease.mode != SAM_BORROW_EXCLUSIVE) status = SAM_SAFETY_PERMISSION_DENIED;
    if (status == SAM_SAFETY_OK) slot->payload = value;
    unlock_registry(registry); return status;
}

sam_safety_status sam_borrow_close(sam_resource_registry *registry, sam_borrow_lease lease) {
    sam_resource_slot *slot = NULL; sam_safety_status status; uint32_t i;
    if (registry == NULL) return SAM_SAFETY_INVALID_ARGUMENT;
    lock_registry(registry); status = validate_lease(registry, lease, &slot);
    if (status == SAM_SAFETY_OK && lease.mode == SAM_BORROW_EXCLUSIVE) slot->exclusive_lease = 0u;
    else if (status == SAM_SAFETY_OK) {
        for (i = 0u; i < SAM_LINEAR_SHARED_BORROWS; ++i) {
            if (slot->shared_leases[i] == lease.lease_id) {
                slot->shared_leases[i] = 0u; slot->shared_count--; break;
            }
        }
    }
    unlock_registry(registry); return status;
}
