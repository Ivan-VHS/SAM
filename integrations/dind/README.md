# SAM × DIND Motion Studio — release evidence gate

**Status:** versioned fail-closed contract; not yet connected to the DIND release workflow.

SAM remains the owner of merge policy, eligibility evidence, queue plans and host reconciliation. DIND owns render receipts and media verification. This descriptor defines the evidence SAM should require before a Motion Studio release is eligible for human review.

## Gate evidence

The contract at [dind-motion-release-gate.v1.json](dind-motion-release-gate.v1.json) requires:
- project contract validation;
- Python and C11 test results;
- complete frame-sequence and frame QA receipts;
- FFprobe stream verification;
- final artifact SHA-256 and size;
- renderer/toolchain and host provenance.

Each evidence record binds to the project hash, render-job ID and source revision. A rerender invalidates previous delivery evidence.

## Fail-closed behavior

Missing, stale, failed or inconclusive evidence blocks eligibility. An exception cannot silently convert an unknown result into success. A render plan or CI test result alone is not proof that a 8K output was rendered and verified.

The gate must never bypass branch protection, skip required checks, issue an immediate merge or equate “eligible for human review” with “merged”. GitHub remains the final protected-branch authority, using SAM's existing host actuator and reconciliation model.

## Activation status

This PR adds the contract and documentation only. No DIND-to-SAM receipt adapter, CI workflow hook or automatic merge action is enabled.
