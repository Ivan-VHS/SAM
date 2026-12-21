#ifndef ECOSYSTEM_LOOP_MODIFIERS_V1_H
#define ECOSYSTEM_LOOP_MODIFIERS_V1_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct EcosystemLoopModifiersV1 {
    float speed_scale;
    float window_scale;
    uint8_t invert_polarity;
    uint8_t reverse_direction;
    uint8_t blind_pulse;
    uint8_t reserved;
} EcosystemLoopModifiersV1;

#ifdef __cplusplus
static_assert(sizeof(EcosystemLoopModifiersV1) == 12, "EcosystemLoopModifiersV1 size mismatch");
static_assert(offsetof(EcosystemLoopModifiersV1, invert_polarity) == 8, "invert_polarity offset mismatch");
static_assert(offsetof(EcosystemLoopModifiersV1, reverse_direction) == 9, "reverse_direction offset mismatch");
static_assert(offsetof(EcosystemLoopModifiersV1, blind_pulse) == 10, "blind_pulse offset mismatch");
static_assert(offsetof(EcosystemLoopModifiersV1, reserved) == 11, "reserved offset mismatch");
#else
_Static_assert(sizeof(EcosystemLoopModifiersV1) == 12, "EcosystemLoopModifiersV1 size mismatch");
_Static_assert(offsetof(EcosystemLoopModifiersV1, invert_polarity) == 8, "invert_polarity offset mismatch");
_Static_assert(offsetof(EcosystemLoopModifiersV1, reverse_direction) == 9, "reverse_direction offset mismatch");
_Static_assert(offsetof(EcosystemLoopModifiersV1, blind_pulse) == 10, "blind_pulse offset mismatch");
_Static_assert(offsetof(EcosystemLoopModifiersV1, reserved) == 11, "reserved offset mismatch");
#endif

#ifdef __cplusplus
}
#endif

#endif
