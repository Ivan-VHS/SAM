# SAM × Mora integration

This repository publishes a versioned `mora.workbench.v1` descriptor for the SAM Merge Queue Workbench.

## Integration boundary

The descriptor defines a **read-only, panel-only** surface for merge policy, queue gate evidence, human approvals and release-package provenance. The upstream SAM repository remains the source of truth for its policy and queue implementation.

Mora does not receive a GitHub credential, does not call GitHub APIs, does not change branch protection, does not submit merges or auto-merge requests, and does not execute shell commands. A future live status view requires a separately reviewed, least-privilege local adapter and explicit user initiation.

## Verification status

The descriptor is specified but not yet activated in the Mora runtime. It must pass the DAK schema and integration tests before any adapter is enabled.
