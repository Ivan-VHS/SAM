#include "ReaperProvider.hpp"

#include "MergeQueueGate.hpp"

#include <string>
#include <vector>

extern "C" std::uint32_t sam_reaper_provider_abi_compatible_v1(std::uint32_t requested_abi) {
    return requested_abi == SAM_REAPER_PROVIDER_ABI_VERSION ? 1U : 0U;
}

extern "C" std::int32_t sam_reaper_title_valid_v1(const char* title) {
    if (title == nullptr) return -1;
    return sam::policy::has_conventional_title(std::string(title)) ? 1 : 0;
}

extern "C" std::int32_t sam_reaper_path_risk_v1(const char* changed_path) {
    if (changed_path == nullptr) return -1;
    const std::vector<std::string> paths{std::string(changed_path)};
    return static_cast<std::int32_t>(sam::policy::classify_risk(paths));
}

extern "C" std::int32_t sam_reaper_gate_eligible_v1(
    const char* title,
    const char* changed_path,
    const char* label,
    std::int32_t state,
    std::int32_t checks_present,
    std::int32_t ci_green,
    std::int32_t approvals,
    std::int32_t required_approvals,
    std::int32_t all_threads_resolved,
    std::int32_t auto_merge_intent
) {
    if (title == nullptr || changed_path == nullptr || label == nullptr ||
        state < 0 || state > 5 ||
        (checks_present != 0 && checks_present != 1) ||
        (ci_green != 0 && ci_green != 1) ||
        (all_threads_resolved != 0 && all_threads_resolved != 1) ||
        (auto_merge_intent != 0 && auto_merge_intent != 1)) {
        return -1;
    }

    sam::policy::PullRequestContext request{};
    request.id = "reaper-native-provider";
    request.state = static_cast<sam::policy::PrState>(state);
    request.conventional_title = title;
    request.checks_present = checks_present == 1;
    request.ci_green = ci_green == 1;
    request.approvals = approvals;
    request.required_approvals = required_approvals;
    request.all_threads_resolved = all_threads_resolved == 1;
    request.has_auto_merge_intent = auto_merge_intent == 1;
    request.changed_paths.emplace_back(changed_path);
    if (label[0] != '\0') request.labels.emplace_back(label);

    return sam::policy::evaluate_can_queue(request).allowed ? 1 : 0;
}
