#ifndef SAM_LINEAR_RESOURCE_H
#define SAM_LINEAR_RESOURCE_H

#include <stdatomic.h>
#include <stdint.h>

typedef enum {
    SAM_RESOURCE_FILE = 1, SAM_RESOURCE_MEMORY, SAM_RESOURCE_DEVICE,
    SAM_RESOURCE_DMA, SAM_RESOURCE_LIBRARY, SAM_RESOURCE_PROCESS
} sam_resource_kind;

typedef enum { SAM_BORROW_SHARED = 1, SAM_BORROW_EXCLUSIVE = 2 } sam_borrow_mode;

enum {
    SAM_RIGHT_READ = 1u << 0,
    SAM_RIGHT_WRITE = 1u << 1,
    SAM_RIGHT_MOVE = 1u << 2,
    SAM_RIGHT_RELEASE = 1u << 3
};

typedef enum {
    SAM_SAFETY_OK = 0,
    SAM_SAFETY_INVALID_ARGUMENT,
    SAM_SAFETY_TABLE_FULL,
    SAM_SAFETY_STALE_OWNER,
    SAM_SAFETY_WRONG_KIND,
    SAM_SAFETY_PERMISSION_DENIED,
    SAM_SAFETY_BORROW_CONFLICT,
    SAM_SAFETY_STALE_LEASE,
    SAM_SAFETY_LEASE_LIMIT,
    SAM_SAFETY_ID_EXHAUSTED,
    SAM_SAFETY_OUT_OF_MEMORY
} sam_safety_status;

typedef struct {
    uint32_t slot;
    uint32_t generation;
    uint64_t owner_id;
    sam_resource_kind kind;
    uint32_t rights;
} sam_owner_handle;

typedef struct {
    uint32_t slot;
    uint32_t generation;
    uint64_t lease_id;
    sam_borrow_mode mode;
} sam_borrow_lease;

typedef struct {
    uint32_t generation;
    uint64_t owner_id;
    uint64_t exclusive_lease;
    uint64_t *shared_leases;
    uint32_t shared_count;
    uint32_t shared_capacity;
    sam_resource_kind kind;
    uint32_t rights;
    uint8_t active;
    uint8_t retired;
    uint64_t payload;
} sam_resource_slot;

typedef struct {
    atomic_flag lock;
    uint64_t next_owner;
    uint64_t next_lease;
    uint32_t capacity;
    sam_resource_slot *slots;
} sam_resource_registry;

/* Initial capacity may be zero; the registry grows as slots and leases are needed.
 * Capacity is limited only by the uint32_t handle index and available memory. */
sam_safety_status sam_resource_registry_init(sam_resource_registry *registry, uint32_t initial_capacity);
/* Call only after all users have stopped accessing the registry. */
void sam_resource_registry_destroy(sam_resource_registry *registry);
sam_safety_status sam_resource_acquire(sam_resource_registry *registry, sam_resource_kind kind,
    uint32_t rights, uint64_t payload, sam_owner_handle *out);
sam_safety_status sam_resource_read(sam_resource_registry *registry, sam_owner_handle owner, uint64_t *out);
sam_safety_status sam_resource_write(sam_resource_registry *registry, sam_owner_handle owner, uint64_t value);
sam_safety_status sam_resource_can_move(sam_resource_registry *registry, sam_owner_handle owner);
sam_safety_status sam_resource_move(sam_resource_registry *registry, sam_owner_handle owner, sam_owner_handle *out);
sam_safety_status sam_resource_release(sam_resource_registry *registry, sam_owner_handle owner);
sam_safety_status sam_resource_borrow(sam_resource_registry *registry, sam_owner_handle owner,
    sam_borrow_mode mode, sam_borrow_lease *out);
sam_safety_status sam_borrow_read(sam_resource_registry *registry, sam_borrow_lease lease, uint64_t *out);
sam_safety_status sam_borrow_write(sam_resource_registry *registry, sam_borrow_lease lease, uint64_t value);
sam_safety_status sam_borrow_close(sam_resource_registry *registry, sam_borrow_lease lease);

#endif
