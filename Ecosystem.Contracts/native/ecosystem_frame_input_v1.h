#ifndef ECOSYSTEM_FRAME_INPUT_V1_H
#define ECOSYSTEM_FRAME_INPUT_V1_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct EcosystemFrameInputV1 {
    uint32_t struct_size;
    uint16_t abi_major;
    uint16_t abi_minor;
    uint32_t kind;
    uint32_t reserved0;
    uint64_t sequence;
    uint64_t captured_monotonic_ns;
    uint64_t device_id;
    uint32_t code;
    int32_t value_x;
    int32_t value_y;
    uint32_t reserved1;
} EcosystemFrameInputV1;

#ifdef __cplusplus
static_assert(sizeof(EcosystemFrameInputV1) == 56, "EcosystemFrameInputV1 size mismatch");
static_assert(offsetof(EcosystemFrameInputV1, sequence) == 16, "sequence offset mismatch");
static_assert(offsetof(EcosystemFrameInputV1, captured_monotonic_ns) == 24, "captured_monotonic_ns offset mismatch");
static_assert(offsetof(EcosystemFrameInputV1, device_id) == 32, "device_id offset mismatch");
static_assert(offsetof(EcosystemFrameInputV1, code) == 40, "code offset mismatch");
#else
_Static_assert(sizeof(EcosystemFrameInputV1) == 56, "EcosystemFrameInputV1 size mismatch");
_Static_assert(offsetof(EcosystemFrameInputV1, sequence) == 16, "sequence offset mismatch");
_Static_assert(offsetof(EcosystemFrameInputV1, captured_monotonic_ns) == 24, "captured_monotonic_ns offset mismatch");
_Static_assert(offsetof(EcosystemFrameInputV1, device_id) == 32, "device_id offset mismatch");
_Static_assert(offsetof(EcosystemFrameInputV1, code) == 40, "code offset mismatch");
#endif

#ifdef __cplusplus
}
#endif

#endif
