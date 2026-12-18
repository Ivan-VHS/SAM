#include "ecosystem_loop_modifiers_v1.h"

#include <stdio.h>

int main(void)
{
    const EcosystemLoopModifiersV1 sample = {
        1.0f, 1.0f, 0U, 0U, 0U, 0U
    };

    if (sample.speed_scale != 1.0f || sample.window_scale != 1.0f) {
        return 1;
    }

    puts("ECOSYSTEM_NATIVE_ABI_V1:PASS");
    return 0;
}
