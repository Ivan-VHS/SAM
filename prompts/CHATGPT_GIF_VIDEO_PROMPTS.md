# SAM — ChatGPT Motion Prompt Pack

## Main video prompt

> Create a clear product video for SAM, a GitHub delivery control center. Visualize this evidenced flow: [real PR snapshot] → review/check evidence → policy decision → queue plan → authorized request → remote reconciliation. Use the supplied timestamped source snapshot; keep every status truthful. Distinguish a requested action from a completed merge. Never depict branch-protection bypass or a fabricated green check.

## GIF prompt

> Create a short loop showing the SAM review-evidence panel moving from [real initial state] to [real final state]. Preserve exact PR IDs, check labels and state names from the provided snapshot. Do not invent approvals, CI results or merged state. Make the loop return to a neutral, non-misleading state.

## Review prompt

> Audit this SAM animation against the supplied PR and CI evidence. Flag any invented user/repository/PR, incorrect status, missing required check, bypass implication or claim that an auto-merge request means the merge completed.

## Do not generate

- fake PR numbers or usernames
- fabricated passing checks
- fake merged status
- branch protection bypass
- invented merge queue outcome
- secret tokens or private repository data

Use the supplied source as the authority. Separate positive visual direction from negative constraints. Do not invent source facts to make the animation look more impressive.
