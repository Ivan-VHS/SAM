# OmniRepo: Full-Portfolio Task Execution

OmniRepo treats every task as a coordinated portfolio task. The current roster is all 13 repositories under Ivan-VHS. Every task receives one repository-specific work package per repository. A package must produce a local artifact, an integration contract, verification, evidence and documentation.

## Control plane

- **Reaper** owns the canonical 13-repository roster, task adapters, acceptance policy and task planner.
- **SAM** validates portfolio/fleet alignment and is the only GitHub issue-dispatch actuator.
- **Each repository** owns its native implementation and a local OmniRepo manifest, issue validator, completion receipt gate and CI workflow.
- **HopeYouRise** provides non-duplicating cross-project prototypes, adapters and acceptance fixtures. It does not replace the owning project's source of truth.

A task may not be marked **not applicable**, **skip** or **out of scope**. Translate the task into a real local artifact appropriate to each repository's capabilities. Do not create empty commits or token changes merely to satisfy the roster.

## Generate a task plan

From a Reaper checkout:

    python tools/omni_repo.py validate
    python tools/omni_repo.py plan \
      --title "Task title" \
      --summary "Shared task brief" \
      --acceptance "A measurable acceptance criterion" \
      --output omni_repo_task_plan.json

The planner fails closed unless all 13 unique repositories and all 13 native task adapters are present. It emits exactly one work package per repository.

## Preview or dispatch issues

From a SAM checkout, using the plan created by Reaper:

    python tools/omni_repo_dispatch.py --plan omni_repo_task_plan.json

The default is dry-run. To create the 13 issues:

    OMNI_REPO_GH_TOKEN=... python tools/omni_repo_dispatch.py \
      --plan omni_repo_task_plan.json --apply

The dispatcher verifies exact roster parity between the task plan, SAM portfolio map and fleet registry; checks task_dispatch_enabled=true for every repository; searches for an existing task marker before creating an issue; and keeps attempting all repositories if one API call fails.

The GitHub token needs **Issues: read and write** on all 13 repositories. For the Reaper workflow, it must also be available as the Actions secret **OMNI_REPO_GH_TOKEN** in Reaper. The workflow checks out SAM and invokes this dispatcher. The secret is not created by repository commits and must be configured by an administrator.

## Finish a task

Every issue body includes a machine-readable JSON package between dedicated task-package start and end markers. The local CI gate validates that the package belongs to the repository, matches its registered workstream and describes the complete 13-repository task.

When opening the implementation PR, copy the exact task marker from the issue body into the PR body. The marker is an HTML comment containing the task ID, in the format:
    
    omni-repo-task:task-id-from-the-issue

Add .omni-repo/evidence/task-id-from-the-issue.json with the schema ivhs.omni-repo-task-evidence.v1:

    {
      "schema": "ivhs.omni-repo-task-evidence.v1",
      "task_id": "task-id-from-the-issue",
      "repository": "Ivan-VHS/RepositoryName",
      "status": "completed",
      "contribution_summary": "What this repository implemented for the task.",
      "changed_artifacts": ["src/example.c", "tests/test_example.c"],
      "checks": [
        {"name": "target test", "command": "ctest --test-dir build --output-on-failure", "result": "passed"}
      ],
      "evidence": ["CI run URL", "test output or artifact URL"]
    }

The local CI gate requires the receipt, an actual repository-relative artifact path and at least one passed verification. A documentation-only no-op is not a substitute for a substantive native contribution.

## Separate participation from auto-merge

The task_dispatch_enabled field is mandatory and independent of the SAM enabled auto-merge qualification field. A repository can be temporarily ineligible for automatic PR merging and must still receive and complete every OmniRepo task. GitHub branch protection remains authoritative.
