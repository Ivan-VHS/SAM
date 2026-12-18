#include "ecosystem_frame_input_v1.h"
#include "ecosystem_loop_modifiers_v1.h"

#include <stdio.h>

int main(void)
{
    const EcosystemLoopModifiersV1 modifiers = {
        1.0f, 1.0f, 0U, 0U, 0U, 0U
    };
    const EcosystemFrameInputV1 input = {
        (uint32_t)sizeof(EcosystemFrameInputV1),
        1U, 0U, 2U, 0U, 1U, 1000U, 7U, 13U, -1, 1, 0U
    };

    if (modifiers.speed_scale != 1.0f || modifiers.window_scale != 1.0f) {
        return 1;
    }
    if (input.struct_size != sizeof(EcosystemFrameInputV1)
        || input.sequence != 1U
        || input.captured_monotonic_ns != 1000U) {
        return 2;
    }

    puts("ECOSYSTEM_NATIVE_ABI_V1:PASS");
    return 0;
}
