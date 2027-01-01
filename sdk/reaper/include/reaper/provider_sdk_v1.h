#ifndef REAPER_PROVIDER_SDK_V1_H
#define REAPER_PROVIDER_SDK_V1_H

#include <stddef.h>
#include <stdint.h>

#include "reaper/typed_registry.h"

#ifdef __cplusplus
extern "C" {
#endif

#define REAPER_PROVIDER_SDK_ABI_VERSION UINT32_C(1)
#define REAPER_PROVIDER_SDK_ENTRYPOINT "reaper_provider_register_v1"

typedef struct ReaperProviderIdentityV1 {
    uint32_t struct_size;
    uint32_t abi_version;
    const char *repository;
    const char *source_revision;
    const char *artifact_sha256;
    const char *manifest_sha256;
    uint32_t maturity;
    const char *const *consumers;
    size_t consumer_count;
} ReaperProviderIdentityV1;

typedef struct ReaperProviderExportV1 {
    uint32_t struct_size;
    const char *contract_suffix;
    const char *domain;
    const char *name;
    uint16_t abi_major;
    uint16_t abi_minor;
    uint64_t effects;
    const ReaperTypedOperationSpec *operation;
} ReaperProviderExportV1;

typedef int32_t (*ReaperProviderRegisterExportV1)(
    void *context,
    const ReaperProviderExportV1 *provider_export
);

typedef struct ReaperProviderHostV1 {
    uint32_t struct_size;
    uint32_t abi_version;
    const ReaperProviderIdentityV1 *identity;
    void *context;
    ReaperProviderRegisterExportV1 register_export;
} ReaperProviderHostV1;

typedef int32_t (*ReaperProviderRegisterFnV1)(
    const ReaperProviderHostV1 *host
);

enum {
    REAPER_PROVIDER_SDK_OK = 0,
    REAPER_PROVIDER_SDK_INVALID_ARGUMENT = -1,
    REAPER_PROVIDER_SDK_ABI_MISMATCH = -2,
    REAPER_PROVIDER_SDK_REGISTRATION_FAILED = -3
};

#ifdef __cplusplus
}
#endif

#endif
