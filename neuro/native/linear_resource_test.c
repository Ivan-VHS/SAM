#include "linear_resource.h"
#include <assert.h>
#include <stdio.h>

static void test_move_and_generation(void) {
    sam_resource_registry registry;
    sam_owner_handle owner, moved;
    uint64_t value;
    assert(sam_resource_registry_init(&registry, 2u) == SAM_SAFETY_OK);
    assert(sam_resource_acquire(&registry, SAM_RESOURCE_MEMORY,
        SAM_RIGHT_READ | SAM_RIGHT_WRITE | SAM_RIGHT_MOVE | SAM_RIGHT_RELEASE, 41u, &owner) == SAM_SAFETY_OK);
    assert(sam_resource_move(&registry, owner, &moved) == SAM_SAFETY_OK);
    assert(sam_resource_read(&registry, owner, &value) == SAM_SAFETY_STALE_OWNER);
    assert(sam_resource_read(&registry, moved, &value) == SAM_SAFETY_OK && value == 41u);
    assert(sam_resource_release(&registry, moved) == SAM_SAFETY_OK);
    assert(sam_resource_release(&registry, moved) == SAM_SAFETY_STALE_OWNER);
    sam_resource_registry_destroy(&registry);
}

static void test_shared_and_exclusive_borrows(void) {
    sam_resource_registry registry;
    sam_owner_handle owner;
    sam_borrow_lease a, b, exclusive;
    uint64_t value;
    assert(sam_resource_registry_init(&registry, 1u) == SAM_SAFETY_OK);
    assert(sam_resource_acquire(&registry, SAM_RESOURCE_FILE,
        SAM_RIGHT_READ | SAM_RIGHT_WRITE | SAM_RIGHT_RELEASE, 3u, &owner) == SAM_SAFETY_OK);
    assert(sam_resource_borrow(&registry, owner, SAM_BORROW_SHARED, &a) == SAM_SAFETY_OK);
    assert(sam_resource_borrow(&registry, owner, SAM_BORROW_SHARED, &b) == SAM_SAFETY_OK);
    assert(sam_resource_move(&registry, owner, &owner) == SAM_SAFETY_PERMISSION_DENIED ||
           sam_resource_move(&registry, owner, &owner) == SAM_SAFETY_BORROW_CONFLICT);
    assert(sam_resource_release(&registry, owner) == SAM_SAFETY_BORROW_CONFLICT);
    assert(sam_borrow_close(&registry, a) == SAM_SAFETY_OK);
    assert(sam_borrow_close(&registry, b) == SAM_SAFETY_OK);
    assert(sam_resource_borrow(&registry, owner, SAM_BORROW_EXCLUSIVE, &exclusive) == SAM_SAFETY_OK);
    assert(sam_resource_read(&registry, owner, &value) == SAM_SAFETY_BORROW_CONFLICT);
    assert(sam_borrow_write(&registry, exclusive, 9u) == SAM_SAFETY_OK);

    {
        sam_borrow_lease malformed = exclusive;
        malformed.mode = (sam_borrow_mode)0;
        assert(sam_borrow_read(&registry, malformed, &value) == SAM_SAFETY_STALE_LEASE);
        assert(sam_borrow_write(&registry, malformed, 10u) == SAM_SAFETY_STALE_LEASE);
        assert(sam_borrow_close(&registry, malformed) == SAM_SAFETY_STALE_LEASE);
    }

    assert(sam_borrow_close(&registry, exclusive) == SAM_SAFETY_OK);
    assert(sam_resource_read(&registry, owner, &value) == SAM_SAFETY_OK && value == 9u);
    sam_resource_registry_destroy(&registry);
}

static void test_registry_and_shared_borrows_grow_without_fixed_ceilings(void) {
    enum { OWNER_COUNT = 130, SHARED_BORROW_COUNT = 128 };
    sam_resource_registry registry;
    sam_owner_handle owners[OWNER_COUNT];
    sam_borrow_lease leases[SHARED_BORROW_COUNT];

    assert(sam_resource_registry_init(&registry, 0u) == SAM_SAFETY_OK);
    for (uint32_t index = 0u; index < OWNER_COUNT; ++index) {
        assert(sam_resource_acquire(
            &registry, SAM_RESOURCE_MEMORY,
            SAM_RIGHT_READ | SAM_RIGHT_WRITE | SAM_RIGHT_RELEASE,
            index, &owners[index]
        ) == SAM_SAFETY_OK);
    }
    assert(registry.capacity >= OWNER_COUNT);
    assert(owners[OWNER_COUNT - 1u].slot >= 64u);

    for (uint32_t index = 0u; index < SHARED_BORROW_COUNT; ++index) {
        assert(sam_resource_borrow(
            &registry, owners[0], SAM_BORROW_SHARED, &leases[index]
        ) == SAM_SAFETY_OK);
    }
    assert(registry.slots[owners[0].slot].shared_count == SHARED_BORROW_COUNT);
    assert(registry.slots[owners[0].slot].shared_capacity >= SHARED_BORROW_COUNT);

    for (uint32_t index = 0u; index < SHARED_BORROW_COUNT; ++index) {
        assert(sam_borrow_close(&registry, leases[index]) == SAM_SAFETY_OK);
    }
    for (uint32_t index = 0u; index < OWNER_COUNT; ++index) {
        assert(sam_resource_release(&registry, owners[index]) == SAM_SAFETY_OK);
    }
    sam_resource_registry_destroy(&registry);
}

int main(void) {
    test_move_and_generation();
    test_shared_and_exclusive_borrows();
    test_registry_and_shared_borrows_grow_without_fixed_ceilings();
    puts("SAM_C11_RESOURCE_SAFETY:PASS");
    return 0;
}
