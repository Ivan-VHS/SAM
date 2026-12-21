#include "linear_resource.h"

#include <string.h>
#include <stdlib.h>
#include <limits.h>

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
        lease.generation == 0u || lease.lease_id == 0u || out == NULL ||
        (lease.mode != SAM_BORROW_EXCLUSIVE &&
         lease.mode != SAM_BORROW_SHARED))
        return SAM_SAFETY_INVALID_ARGUMENT;
    if (lease.mode != SAM_BORROW_SHARED && lease.mode != SAM_BORROW_EXCLUSIVE)
        return SAM_SAFETY_STALE_LEASE;
    sam_resource_slot *slot = &registry->slots[lease.slot];
    if (!slot->active || slot->generation != lease.generation) return SAM_SAFETY_STALE_LEASE;
    if (lease.mode == SAM_BORROW_EXCLUSIVE) {
        if (slot->exclusive_lease != lease.lease_id) return SAM_SAFETY_STALE_LEASE;
    } else {
        uint32_t i; int found = 0;
        for (i = 0u; i < slot->shared_count; ++i)
            if (slot->shared_leases[i] == lease.lease_id) found = 1;
        if (!found) return SAM_SAFETY_STALE_LEASE;
    }
    *out = slot;
    return SAM_SAFETY_OK;
}

sam_safety_status sam_resource_registry_init(
    sam_resource_registry *registry,
    uint32_t initial_capacity
) {
    if (registry == NULL ||
        (uintmax_t)initial_capacity >
            (uintmax_t)SIZE_MAX / sizeof(*registry->slots)) {
        return SAM_SAFETY_INVALID_ARGUMENT;
    }

    memset(registry, 0, sizeof(*registry));
    atomic_flag_clear_explicit(&registry->lock, memory_order_release);
    registry->next_owner = 1u;
    registry->next_lease = 1u;

    if (initial_capacity != 0u) {
        registry->slots = (sam_resource_slot *)calloc(
            (size_t)initial_capacity, sizeof(*registry->slots)
        );
        if (registry->slots == NULL) return SAM_SAFETY_OUT_OF_MEMORY;
        registry->capacity = initial_capacity;
        for (uint32_t index = 0u; index < initial_capacity; ++index)
            registry->slots[index].generation = 1u;
    }
    return SAM_SAFETY_OK;
}

void sam_resource_registry_destroy(sam_resource_registry *registry) {
    if (registry == NULL) return;

    for (uint32_t index = 0u; index < registry->capacity; ++index) {
        free(registry->slots[index].shared_leases);
        registry->slots[index].shared_leases = NULL;
        registry->slots[index].shared_count = 0u;
        registry->slots[index].shared_capacity = 0u;
    }
    free(registry->slots);
    registry->slots = NULL;
    registry->capacity = 0u;
    registry->next_owner = 0u;
    registry->next_lease = 0u;
    atomic_flag_clear_explicit(&registry->lock, memory_order_release);
}

static sam_safety_status grow_registry(sam_resource_registry *registry) {
    uint64_t proposed;
    uint32_t next_capacity;
    sam_resource_slot *slots;

    if (registry->capacity == UINT32_MAX) return SAM_SAFETY_TABLE_FULL;

    proposed = registry->capacity == 0u
        ? UINT64_C(16)
        : (uint64_t)registry->capacity * UINT64_C(2);
    if (proposed > UINT32_MAX) proposed = UINT32_MAX;
    next_capacity = (uint32_t)proposed;

    if ((uintmax_t)next_capacity >
        (uintmax_t)SIZE_MAX / sizeof(*registry->slots)) {
        return SAM_SAFETY_TABLE_FULL;
    }

    slots = (sam_resource_slot *)realloc(
        registry->slots, (size_t)next_capacity * sizeof(*registry->slots)
    );
    if (slots == NULL) return SAM_SAFETY_OUT_OF_MEMORY;

    memset(
        slots + registry->capacity,
        0,
        (size_t)(next_capacity - registry->capacity) * sizeof(*slots)
    );
    for (uint32_t index = registry->capacity; index < next_capacity; ++index)
        slots[index].generation = 1u;

    registry->slots = slots;
    registry->capacity = next_capacity;
    return SAM_SAFETY_OK;
}

static sam_safety_status grow_shared_leases(sam_resource_slot *slot) {
    uint64_t proposed;
    uint32_t next_capacity;
    uint64_t *leases;

    if (slot->shared_capacity == UINT32_MAX) return SAM_SAFETY_TABLE_FULL;
    proposed = slot->shared_capacity == 0u
        ? UINT64_C(8)
        : (uint64_t)slot->shared_capacity * UINT64_C(2);
    if (proposed > UINT32_MAX) proposed = UINT32_MAX;
    next_capacity = (uint32_t)proposed;

    if ((uintmax_t)next_capacity >
        (uintmax_t)SIZE_MAX / sizeof(*slot->shared_leases)) {
        return SAM_SAFETY_TABLE_FULL;
    }

    leases = (uint64_t *)realloc(
        slot->shared_leases,
        (size_t)next_capacity * sizeof(*slot->shared_leases)
    );
    if (leases == NULL) return SAM_SAFETY_OUT_OF_MEMORY;

    memset(
        leases + slot->shared_capacity,
        0,
        (size_t)(next_capacity - slot->shared_capacity) * sizeof(*leases)
    );
    slot->shared_leases = leases;
    slot->shared_capacity = next_capacity;
    return SAM_SAFETY_OK;
}

sam_safety_status sam_resource_acquire(sam_resource_registry *registry, sam_resource_kind kind,
    uint32_t rights, uint64_t payload, sam_owner_handle *out) {
    uint32_t i;
    if (registry == NULL || out == NULL || rights == 0u)
        return SAM_SAFETY_INVALID_ARGUMENT;
    lock_registry(registry);
    for (i = 0u; i < registry->capacity; ++i) {
        sam_resource_slot *slot = &registry->slots[i];
        if (slot->active || slot->retired) continue;
        if (registry->next_owner == UINT64_MAX) { unlock_registry(registry); return SAM_SAFETY_ID_EXHAUSTED; }
        slot->owner_id = registry->next_owner++;
        slot->kind = kind; slot->rights = rights; slot->payload = payload;
        slot->exclusive_lease = 0u; slot->shared_count = 0u;
        slot->active = 1u;
        *out = (sam_owner_handle){i, slot->generation, slot->owner_id, kind, rights};
        unlock_registry(registry);
        return SAM_SAFETY_OK;
    }

    {
        const uint32_t new_slot = registry->capacity;
        sam_safety_status status = grow_registry(registry);
        if (status != SAM_SAFETY_OK) {
            unlock_registry(registry);
            return status;
        }
        i = new_slot;
        sam_resource_slot *slot = &registry->slots[i];
        if (registry->next_owner == UINT64_MAX) {
            unlock_registry(registry);
            return SAM_SAFETY_ID_EXHAUSTED;
        }
        slot->owner_id = registry->next_owner++;
        slot->kind = kind;
        slot->rights = rights;
        slot->payload = payload;
        slot->exclusive_lease = 0u;
        slot->shared_count = 0u;
        slot->active = 1u;
        *out = (sam_owner_handle){i, slot->generation, slot->owner_id, kind, rights};
    }
    unlock_registry(registry);
    return SAM_SAFETY_OK;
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
        free(slot->shared_leases);
        slot->shared_leases = NULL;
        slot->shared_count = 0u;
        slot->shared_capacity = 0u;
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
    if (status == SAM_SAFETY_OK &&
        mode == SAM_BORROW_SHARED &&
        slot->shared_count == slot->shared_capacity) {
        status = grow_shared_leases(slot);
    }
    if (status == SAM_SAFETY_OK && registry->next_lease == UINT64_MAX)
        status = SAM_SAFETY_ID_EXHAUSTED;
    if (status == SAM_SAFETY_OK) {
        uint64_t id = registry->next_lease++;
        if (mode == SAM_BORROW_EXCLUSIVE) {
            slot->exclusive_lease = id;
        } else {
            slot->shared_leases[slot->shared_count++] = id;
        }
        *out = (sam_borrow_lease){owner.slot, owner.generation, id, mode};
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
        for (i = 0u; i < slot->shared_count; ++i) {
            if (slot->shared_leases[i] == lease.lease_id) {
                --slot->shared_count;
                slot->shared_leases[i] = slot->shared_leases[slot->shared_count];
                slot->shared_leases[slot->shared_count] = 0u;
                break;
            }
        }
    }
    unlock_registry(registry); return status;
}
