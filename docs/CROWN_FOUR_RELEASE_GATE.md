# CROWN//FOUR release evidence gate

SAM owns release eligibility and reconciliation, not chess gameplay. The gate
ties the DAK native build and the two canonical CTest checks to the supporting
repository contracts and privacy/package evidence.

An accepted merge request is not a completed merge. The final state requires
current approved review, current successful checks, reconciliation of every
required supporting PR, and verification of the remote merge SHA. Branch
protection is never bypassed; auto-merge is not allowed before the gate is
satisfied. The current integration state is intentionally recorded as open and
pending checks; this contract does not claim the release is already qualified.
