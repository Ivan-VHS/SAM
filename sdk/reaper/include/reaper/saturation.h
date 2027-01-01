#ifndef REAPER_SATURATION_H
#define REAPER_SATURATION_H

#include <stddef.h>
#include <stdint.h>

#include "reaper/typed_registry.h"

#ifdef __cplusplus
extern "C" {
#endif

#define REAPER_SATURATION_ABI_VERSION 1U
#define REAPER_SATURATION_MAX_EXPORTS 256U
#define REAPER_SATURATION_ID_CAPACITY 96U
#define REAPER_SATURATION_REPOSITORY_CAPACITY 96U
#define REAPER_SATURATION_REVISION_LENGTH 40U
#define REAPER_SATURATION_DIGEST_LENGTH 64U

typedef enum {
    REAPER_SATURATION_OK = 0,
    REAPER_SATURATION_INVALID_ARGUMENT = -1,
    REAPER_SATURATION_FULL = -2,
    REAPER_SATURATION_DUPLICATE = -3,
    REAPER_SATURATION_NOT_FOUND = -4,
    REAPER_SATURATION_NOT_SEALED = -5,
    REAPER_SATURATION_REGISTRY_SEALED = -6,
    REAPER_SATURATION_NOT_VERIFIED = -7,
    REAPER_SATURATION_ABI_MISMATCH = -8,
    REAPER_SATURATION_TRANSPORT_MISMATCH = -9,
    REAPER_SATURATION_EFFECT_DENIED = -10,
    REAPER_SATURATION_CAPABILITY_DENIED = -11,
    REAPER_SATURATION_PROVENANCE_INVALID = -12,
    REAPER_SATURATION_TYPED_REGISTRY_ERROR = -13
} ReaperSaturationStatus;

typedef enum {
    REAPER_SATURATION_TRANSPORT_C_ABI = 1,
    REAPER_SATURATION_TRANSPORT_JSON = 2,
    REAPER_SATURATION_TRANSPORT_FILE = 3,
    REAPER_SATURATION_TRANSPORT_SOURCE_METADATA = 4
} ReaperSaturationTransport;

typedef enum {
    REAPER_SATURATION_MATURITY_PLANNED = 1,
    REAPER_SATURATION_MATURITY_SPECIFIED_ONLY = 2,
    REAPER_SATURATION_MATURITY_PARTIAL = 3,
    REAPER_SATURATION_MATURITY_IMPLEMENTED = 4,
    REAPER_SATURATION_MATURITY_VERIFIED = 5
} ReaperSaturationMaturity;

/* Effects describe observable behavior, not merely required privileges. */
enum {
    REAPER_SATURATION_EFFECT_FILESYSTEM_READ = UINT64_C(1) << 0U,
    REAPER_SATURATION_EFFECT_FILESYSTEM_WRITE = UINT64_C(1) << 1U,
    REAPER_SATURATION_EFFECT_PROCESS = UINT64_C(1) << 2U,
    REAPER_SATURATION_EFFECT_NETWORK = UINT64_C(1) << 3U,
    REAPER_SATURATION_EFFECT_CLOCK = UINT64_C(1) << 4U,
    REAPER_SATURATION_EFFECT_ENVIRONMENT = UINT64_C(1) << 5U,
    REAPER_SATURATION_EFFECT_DEVICE_READ = UINT64_C(1) << 6U,
    REAPER_SATURATION_EFFECT_DEVICE_WRITE = UINT64_C(1) << 7U,
    REAPER_SATURATION_EFFECT_MEMORY_MUTATION = UINT64_C(1) << 8U,
    REAPER_SATURATION_EFFECT_UNSAFE = UINT64_C(1) << 9U
};

#define REAPER_SATURATION_EFFECT_ALL ((UINT64_C(1) << 10U) - UINT64_C(1))

typedef struct {
    const char *contract_id;
    const char *provider_repository;
    const char *consumer_repository;
    const char *source_revision;
    const char *manifest_sha256;
    uint16_t abi_major;
    uint16_t abi_minor;
    uint32_t transport;
    uint32_t maturity;
    uint64_t effects;
    ReaperTypedOperationSpec operation;
} ReaperSaturationExportSpec;

typedef struct {
    char contract_id[REAPER_SATURATION_ID_CAPACITY];
    char provider_repository[REAPER_SATURATION_REPOSITORY_CAPACITY];
    char consumer_repository[REAPER_SATURATION_REPOSITORY_CAPACITY];
    char source_revision[REAPER_SATURATION_REVISION_LENGTH + 1U];
    char manifest_sha256[REAPER_SATURATION_DIGEST_LENGTH + 1U];
    char operation_domain[REAPER_SATURATION_ID_CAPACITY];
    char operation_name[REAPER_SATURATION_ID_CAPACITY];
    uint16_t abi_major;
    uint16_t abi_minor;
    uint32_t transport;
    uint32_t maturity;
    uint64_t effects;
    uint64_t required_capabilities;
} ReaperSaturationExport;

typedef struct {
    const char *contract_id;
    const char *provider_repository;
    const char *consumer_repository;
    uint16_t abi_major;
    uint16_t minimum_abi_minor;
    uint32_t transport;
    uint64_t allowed_effects;
    uint64_t granted_effects;
    uint64_t granted_capabilities;
} ReaperSaturationImportSpec;

typedef struct {
    const void *owner;
    const ReaperSaturationExport *export_record;
    uint64_t granted_effects;
    uint64_t granted_capabilities;
    uint16_t minimum_abi_minor;
} ReaperSaturationBinding;

typedef struct {
    ReaperTypedRegistry *typed_registry;
    ReaperSaturationExport *exports;
    size_t capacity;
    size_t count;
    uint32_t abi_version;
    uint8_t sealed;
} ReaperSaturationRegistry;

/*
 * The caller owns all storage. This layer does not load libraries, scan source,
 * fetch repositories or execute imported declarations. It binds explicitly
 * registered, provenance-pinned exports to a separately approved consumer.
 */
ReaperSaturationStatus reaper_saturation_registry_init(
    ReaperSaturationRegistry *registry,
    ReaperTypedRegistry *typed_registry,
    ReaperSaturationExport *exports,
    size_t export_capacity);

ReaperSaturationStatus reaper_saturation_register_export(
    ReaperSaturationRegistry *registry,
    const ReaperSaturationExportSpec *export_spec,
    ReaperTypedStatus *typed_status);

ReaperSaturationStatus reaper_saturation_registry_seal(
    ReaperSaturationRegistry *registry);

ReaperSaturationStatus reaper_saturation_bind(
    const ReaperSaturationRegistry *registry,
    const ReaperSaturationImportSpec *import_spec,
    ReaperSaturationBinding *binding);

ReaperTypedStatus reaper_saturation_invoke(
    const ReaperSaturationRegistry *registry,
    const ReaperSaturationBinding *binding,
    const ReaperTypedValue *arguments,
    size_t argument_count,
    ReaperTypedValue *result);

size_t reaper_saturation_export_count(const ReaperSaturationRegistry *registry);
const char *reaper_saturation_status_name(ReaperSaturationStatus status);

#ifdef __cplusplus
}
#endif

#endif
