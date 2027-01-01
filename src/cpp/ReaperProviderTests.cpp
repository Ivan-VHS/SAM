#include "ReaperProvider.hpp"

#include <cassert>
#include <cstdint>

int main() {
    assert(sam_reaper_provider_abi_compatible_v1(1U) == 1U);
    assert(sam_reaper_provider_abi_compatible_v1(2U) == 0U);

    assert(sam_reaper_title_valid_v1("feat: add native provider") == 1);
    assert(sam_reaper_title_valid_v1("work in progress") == 0);
    assert(sam_reaper_title_valid_v1(nullptr) == -1);

    assert(sam_reaper_path_risk_v1(".github/workflows/ci.yml") == 3);
    assert(sam_reaper_path_risk_v1("packages/core/main.cpp") == 2);
    assert(sam_reaper_path_risk_v1("docs/provider.md") == 0);
    assert(sam_reaper_path_risk_v1(nullptr) == -1);

    assert(sam_reaper_gate_eligible_v1(
        "feat: integrate native provider", "src/main.cpp", "",
        1, 1, 1, 2, 2, 1, 1
    ) == 1);
    assert(sam_reaper_gate_eligible_v1(
        "feat: integrate native provider", "src/main.cpp", "",
        1, 1, 0, 2, 2, 1, 1
    ) == 0);
    assert(sam_reaper_gate_eligible_v1(
        "feat: integrate native provider", "src/main.cpp", "do-not-merge",
        1, 1, 1, 2, 2, 1, 1
    ) == 0);
    assert(sam_reaper_gate_eligible_v1(
        "feat: integrate native provider", "src/main.cpp", "",
        1, 1, 1, 2, 2, 1, 0
    ) == 0);
    assert(sam_reaper_gate_eligible_v1(
        "feat: integrate native provider", "src/main.cpp", "",
        99, 1, 1, 2, 2, 1, 1
    ) == -1);
    return 0;
}
