# SAM: delivery media quality lane

Build trustworthy PR, CI, merge-queue and release explainers without confusing visual presentation with operational evidence.

## Use

```bash
python media_generation/prompt_builder.py --modality image --brief "Illustrate the verified merge-evidence decision flow"
python media_generation/prompt_builder.py --modality gif --brief "Show a demo of a CI review flow" --avoid "Do not show fabricated success indicators"
python media_generation/prompt_builder.py --modality video --brief "Explain the release reconciliation workflow"
python media_generation/prompt_builder.py --modality audio --brief "Narrate a short release report"
python media_generation/quality_gate.py
python -m unittest discover -s tests -p 'test_media_generation*.py' -v
```

## Evidence policy

Visual assets are explanatory surfaces, not evidence. Pull-request status, required checks, approvals and merge outcomes must be collected from actual GitHub records and reconciled after an action. Never infer success from an animation, generated chart or mock UI. Redact credentials and private content before any external provider call.

The gate verifies asset hashes, safe paths and available technical metadata. A human must verify factual accuracy before publication.
