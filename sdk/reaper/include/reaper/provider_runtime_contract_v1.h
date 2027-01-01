#ifndef REAPER_PROVIDER_RUNTIME_CONTRACT_V1_H
#define REAPER_PROVIDER_RUNTIME_CONTRACT_V1_H

#include <stdint.h>
#include "reaper/provider_sdk_v1.h"

/*
 * Reaper host/runtime contract v1.
 *
 * The host loads one trusted native image from an explicit absolute path,
 * verifies its artifact SHA-256 against a separately provisioned manifest,
 * supplies source revision and manifest digest, calls the registration
 * entrypoint, then seals registration before resolving imports.
 *
 * Providers remain loaded while any registered handler may be called.
 * Calls are synchronous; borrowed text/byte values remain valid only for the
 * duration defined by ReaperTypedValue. The module loader is not a sandbox:
 * native providers execute in-process with host privileges.
 *
 * The provider SDK header defines the concrete entrypoint and callback ABI.
 * The core runtime is owned by Reaper and must not be reimplemented by peers.
 */
#define REAPER_PROVIDER_RUNTIME_CONTRACT_ABI_VERSION UINT32_C(1)
#define REAPER_PROVIDER_RUNTIME_ENTRYPOINT REAPER_PROVIDER_SDK_ENTRYPOINT

#endif
