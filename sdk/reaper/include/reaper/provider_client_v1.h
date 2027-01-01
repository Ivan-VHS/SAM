#ifndef REAPER_PROVIDER_CLIENT_V1_H
#define REAPER_PROVIDER_CLIENT_V1_H
#include <stddef.h>
#include <stdint.h>
#include "reaper/saturation.h"
#ifdef __cplusplus
extern "C" {
#endif
#define REAPER_PROVIDER_CLIENT_ABI_VERSION UINT32_C(1)
typedef ReaperSaturationStatus (*ReaperProviderClientBindFnV1)(
    void *context, const char *contract_id, const char *provider_repository,
    const char *consumer_repository, uint16_t abi_major, uint16_t minimum_abi_minor,
    uint64_t allowed_effects, uint64_t granted_effects,
    uint64_t granted_capabilities, ReaperSaturationBinding *binding
);
typedef ReaperTypedStatus (*ReaperProviderClientInvokeFnV1)(
    void *context, const ReaperSaturationBinding *binding,
    const ReaperTypedValue *arguments, size_t argument_count, ReaperTypedValue *result
);
typedef struct ReaperProviderClientV1 {
    uint32_t struct_size;
    uint32_t abi_version;
    void *context;
    ReaperProviderClientBindFnV1 bind;
    ReaperProviderClientInvokeFnV1 invoke;
} ReaperProviderClientV1;
#ifdef __cplusplus
}
#endif
#endif
