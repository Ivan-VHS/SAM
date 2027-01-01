# DAK Anthem — Release Evidence and Delivery Gate v1

**Owner:** SAM owns guarded GitHub delivery, release policy evaluation, audit receipts and merge evidence. DAK owns OS implementation and image contents; Reaper owns build-plan semantics; OPlague owns package/driver trust evidence.

A release candidate is not eligible for delivery merely because its archive exists. SAM must bind one source commit, one architecture, one device class, one exact DAK profile, one build receipt, one test set, one signed manifest and one rollback policy.

## Gate sequence

1. Reconcile repository, source commit and build-plan ID.
2. Confirm the target profile is currently marked supported and its revision matches the build receipt.
3. Verify system-image and package SHA-256 values against the manifest.
4. Verify signature and signer identity; preserve an explicit failure when trust cannot be established.
5. Require kernel, driver, boot, suspend/resume, accessibility, security and update/recovery evidence appropriate to the target class.
6. Ensure rollback protection and a recovery path are present.
7. Attach an SBOM and provenance receipt.
8. Only then publish a candidate release receipt and allow the configured GitHub policy to evaluate promotion.

## Separation of authority

SAM reports decisions and performs authorized repository delivery. It does not install an OS on a handset, unlock a bootloader, write partitions or silently accept a failed status check. Approval is evidence-based and reversible; all rejected or incomplete evidence remains visible.
