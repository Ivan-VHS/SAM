# Reaper SDK runtime client v1

This repository embeds the consumer-side ABI snapshot only. The implementation of loading, provenance checks, provider registration, typed/saturation registries, sealing and dispatch lives centrally in Reaper and is linked into `reaper_core`.

Include `reaper/provider_client_v1.h` and receive a borrowed `ReaperProviderClientV1` from the Reaper host. Check `abi_version == REAPER_PROVIDER_CLIENT_ABI_VERSION`, then call `bind` with the exact contract ID, provider repository and this consumer repository. A binding is available only after Reaper completes startup registration and sealing and only when the manifest marks the provider `verified`.

Call `invoke` with typed `ReaperTypedValue` arguments. The client and bindings must not outlive the Reaper runtime. Native provider modules remain loaded until the host has stopped all active calls.

This header is a stable interface, not a second runtime implementation. Do not copy the central loader, registry or provider algorithms into this repository.
