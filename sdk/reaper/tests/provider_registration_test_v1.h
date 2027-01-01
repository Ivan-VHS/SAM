#ifndef REAPER_PROVIDER_REGISTRATION_TEST_V1_H
#define REAPER_PROVIDER_REGISTRATION_TEST_V1_H

#include "reaper/provider_sdk_v1.h"

#include <string.h>

typedef struct ReaperProviderRegistrationTestStateV1 {
    uint32_t count;
    uint32_t invalid;
} ReaperProviderRegistrationTestStateV1;

static inline int32_t reaper_provider_registration_capture_v1(
    void *opaque,
    const ReaperProviderExportV1 *provider_export
) {
    ReaperProviderRegistrationTestStateV1 *state =
        (ReaperProviderRegistrationTestStateV1 *)opaque;
    if (state == NULL || provider_export == NULL ||
        provider_export->struct_size < (uint32_t)sizeof(*provider_export) ||
        provider_export->contract_suffix == NULL ||
        provider_export->domain == NULL ||
        provider_export->name == NULL ||
        provider_export->abi_major == 0U ||
        provider_export->operation == NULL ||
        provider_export->operation->domain == NULL ||
        provider_export->operation->name == NULL ||
        provider_export->operation->abi_major != provider_export->abi_major ||
        provider_export->operation->abi_minor != provider_export->abi_minor ||
        provider_export->operation->handler == NULL) {
        if (state != NULL) state->invalid = 1U;
        return REAPER_PROVIDER_SDK_INVALID_ARGUMENT;
    }
    if (strlen(provider_export->contract_suffix) > 80U ||
        strlen(provider_export->domain) > 80U ||
        strlen(provider_export->name) > 80U) {
        state->invalid = 1U;
        return REAPER_PROVIDER_SDK_INVALID_ARGUMENT;
    }
    ++state->count;
    return REAPER_PROVIDER_SDK_OK;
}

static inline int reaper_provider_registration_test_v1(
    ReaperProviderRegisterFnV1 register_fn,
    uint32_t expected_export_count
) {
    static const char *consumers[] = {"Ivan-VHS/Reaper"};
    ReaperProviderIdentityV1 identity = {0};
    ReaperProviderHostV1 host = {0};
    ReaperProviderRegistrationTestStateV1 state = {0};
    if (register_fn == NULL || expected_export_count == 0U) return 0;
    identity.struct_size = (uint32_t)sizeof(identity);
    identity.abi_version = REAPER_PROVIDER_SDK_ABI_VERSION;
    identity.repository = "Ivan-VHS/SDKRegistrationTest";
    identity.source_revision = "0123456789abcdef0123456789abcdef01234567";
    identity.artifact_sha256 = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef";
    identity.manifest_sha256 = "abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789";
    identity.maturity = 4U;
    identity.consumers = consumers;
    identity.consumer_count = sizeof(consumers) / sizeof(consumers[0]);

    host.struct_size = (uint32_t)sizeof(host);
    host.abi_version = REAPER_PROVIDER_SDK_ABI_VERSION;
    host.identity = &identity;
    host.context = &state;
    host.register_export = reaper_provider_registration_capture_v1;

    return register_fn(&host) == REAPER_PROVIDER_SDK_OK &&
        state.invalid == 0U && state.count == expected_export_count;
}

#endif
