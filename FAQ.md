# SAM — FAQ

## Does SAM merge pull requests immediately?
No. The GitHub adapter requests auto-merge. GitHub performs the final merge only after repository rules and required conditions pass.

## What happens when required checks or reviews are missing?
The policy fails closed. Missing, pending, failed, cancelled, skipped, or ambiguous checks/review data do not make a PR eligible.

## Does SAM bypass branch protection or approvals?
No. It does not add bypass labels, disable repository rules, or waive required human approval.

## Does the fleet script force-push?
No. Force-push is not part of the merge operation. Repository permission settings are separate from what the SAM worker does.

## What is the first command I should run?
Start with `DRY_RUN=1 bash scripts/fleet_automerge.sh .github/federation-repos.json`. Review the allow-list and output before considering any network-side request.

## Which adapter has network side effects?
Only the GitHub/Bash adapter performs network-side effects. Other language implementations are tested policy or queue-planning surfaces.

## Why is Malbolge in the repository?
It is an educational/archive sentinel artifact and is not loaded or executed by the production merge worker or CI policy path.

## How do I add another language implementation?
Implement the same canonical eligibility policy and run the shared contract cases. Preserve fail-closed behavior for missing or ambiguous evidence, and document the toolchain used for verification.
