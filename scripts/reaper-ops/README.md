# SAM Reaper operations

`change_impact.rpr` maps changed paths to explicit module ownership, identifies advisory queue conflicts and checks decision-receipt consistency.

It does not replace SAM's canonical merge gate, persist queue state, request auto-merge or merge pull requests. GitHub remains the merge authority; unknown host evidence is never converted into success.

Run from the repository root:

```sh
python -m reaper --check reaper-ops/change_impact.rpr
python -m reaper reaper-ops/test_change_impact.rpr
```
