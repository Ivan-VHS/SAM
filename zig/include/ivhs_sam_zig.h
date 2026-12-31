#ifndef IVHS_SAM_ZIG_H
#define IVHS_SAM_ZIG_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* ABI v1: 0 success, 1 null output, 2 corrupt state, 3 capacity exceeded. */
uint32_t ivhs_sam_zig_abi_version(void);
uint8_t ivhs_sam_validate_queue_reservation(uint32_t capacity, uint32_t used, uint32_t requested, uint32_t *out_remaining);
#ifdef __cplusplus
}
#endif
#endif
