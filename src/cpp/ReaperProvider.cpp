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


#include "reaper/provider_sdk_v1.h"

static ReaperTypedStatus sam_title_valid_handler(
    void *, const ReaperTypedValue *arguments, std::size_t count, ReaperTypedValue *result
) {
    if (arguments == nullptr || result == nullptr || count != 1U ||
        arguments[0].kind != REAPER_TYPED_UTF8 || arguments[0].as.text.data == nullptr ||
        arguments[0].as.text.length > 2048U)
        return REAPER_TYPED_INVALID_ARGUMENT;
    const std::string title(arguments[0].as.text.data, arguments[0].as.text.length);
    result->kind = REAPER_TYPED_I64;
    result->flags = 0U;
    result->as.i64 = sam_reaper_title_valid_v1(title.c_str());
    return REAPER_TYPED_OK;
}

extern "C" std::int32_t reaper_provider_register_v1(const ReaperProviderHostV1 *host) {
    static const ReaperTypedArgumentSpec args[] = {
        {.kind = REAPER_TYPED_UTF8, .max_length = 2048U}
    };
    static const ReaperTypedOperationSpec operation = {
        .domain = "merge", .name = "title_valid",
        .abi_major = 1U, .abi_minor = 0U, .required_capabilities = 0U,
        .arguments = args, .argument_count = 1U,
        .result = {.kind = REAPER_TYPED_I64},
        .handler = sam_title_valid_handler, .context = nullptr
    };
    static const ReaperProviderExportV1 provider_export = {
        .struct_size = static_cast<std::uint32_t>(sizeof(ReaperProviderExportV1)),
        .contract_suffix = "merge.title_valid",
        .domain = "merge", .name = "title_valid",
        .abi_major = 1U, .abi_minor = 0U, .effects = 0U,
        .operation = &operation
    };
    if (host == nullptr || host->struct_size < sizeof(*host) ||
        host->abi_version != REAPER_PROVIDER_SDK_ABI_VERSION ||
        host->identity == nullptr || host->register_export == nullptr)
        return REAPER_PROVIDER_SDK_ABI_MISMATCH;
    return host->register_export(host->context, &provider_export);
}
