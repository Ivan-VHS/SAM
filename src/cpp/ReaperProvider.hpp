#pragma once

#include <cstdint>

#if defined(_WIN32)
#  if defined(SAM_REAPER_PROVIDER_BUILD)
#    define SAM_REAPER_PROVIDER_API __declspec(dllexport)
#  else
#    define SAM_REAPER_PROVIDER_API __declspec(dllimport)
#  endif
#else
#  define SAM_REAPER_PROVIDER_API __attribute__((visibility("default")))
#endif

#ifdef __cplusplus
extern "C" {
#endif

#define SAM_REAPER_PROVIDER_ABI_VERSION UINT32_C(1)

SAM_REAPER_PROVIDER_API std::uint32_t sam_reaper_provider_abi_compatible_v1(std::uint32_t requested_abi);
SAM_REAPER_PROVIDER_API std::int32_t sam_reaper_title_valid_v1(const char* title);
SAM_REAPER_PROVIDER_API std::int32_t sam_reaper_path_risk_v1(const char* changed_path);
SAM_REAPER_PROVIDER_API std::int32_t sam_reaper_gate_eligible_v1(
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
);

#ifdef __cplusplus
}
#endif
