# NEXT-10 — SAM queue console shell

| Stage / outcome | Dependency and reason | Acceptance gate | Risk / contingency | Confidence | Status |
|---|---|---|---|---|---|
| 1. Inspect SAM operating model and merge-gate source | Preserve canonical policy and adapter ownership | Routes match actual queue/merge surfaces | UI may be terminal-only rather than graphical | High | Verified |
| 2. Add Reaper console navigation contract | Reaper is canonical readable policy | Unknown routes/actions fail closed | No TUI renderer is claimed | High | Ready |
| 3. Add preview-only queue actions | Queue planning must be inspectable | Preview has no network effect | Keep deterministic planner separate | High | Ready |
| 4. Add guarded auto-merge request route | GitHub host adapter owns network effects | Repo allowlist, gate and confirmation required | GitHub still has final authority | High | Ready |
| 5. Explicitly deny immediate merge and force-push | Existing operating model forbids these actions | Shell exposes neither | Repository permissions remain separate | High | Ready |
| 6. Add Reaper source checks | Verify policy decisions | Runtime fixture passes | Local runtime not present in this environment | Medium | Blocked |
| 7. Bind console renderer to routes | Needed for visible use | Existing CLI/TUI consumes route ids | No renderer discovered in this pass | Medium | Predicted |
| 8. Validate long queue and audit views | Core operator workflow | Bounded pagination and stable sorting | Requires fixture coverage | Medium | Predicted |
| 9. Test accessibility and terminal widths | Console must work on narrow terminals | Keyboard-only and resize tests pass | Requires live UI integration | Low | Predicted |
| 10. Promote console integration | Final evidence gate | CI and host tests pass | Keep network adapter unchanged | High | Predicted |

## Known / Inferred / Unknown
- **Known:** SAM's README names Reaper as canonical policy; GitHub/Bash adapter performs network-side effects; SAM requests auto-merge, not immediate merge; no force-push is performed.
- **Inferred:** A Reaper console policy file can define the interaction contract before or alongside a renderer.
- **Unknown:** A dedicated terminal UI renderer was not found in the inspected paths. The source is a console shell policy, not a rendered GUI.
