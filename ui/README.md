# SAM Merge Control Room

A local, read-only browser workbench for evaluating pull-request eligibility fixtures.

## Run

From the repository root:

```sh
python -m http.server 4173 --directory ui
```

Open `http://127.0.0.1:4173`.

## Input

Use the built-in fixture set or import a JSON array. Each record uses the same eligibility fields as `src/ts/merge-gate.ts`: `open`, `draft`, `title`, `checksPresent`, `ciGreen`, `approvals`, `requiredApprovals`, `threadsResolved`, `autoMergeIntent`, and `labels`. UI records also carry `repository` and `number` for display.

## Safety boundary

The workbench evaluates data in the browser only. It makes no GitHub requests, does not request auto-merge, and cannot merge pull requests. The GitHub adapter and its existing review/check gates remain the only network-side-effect path.
