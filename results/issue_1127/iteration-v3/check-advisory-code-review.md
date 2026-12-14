# Advisory code review — issue 1127 (flow-hold-publish-of-do-named-sibling)

Lenses: (1) correctness bugs the patch introduces, and (2) reuse, simplification and efficiency. Every reference is to the patched target at `$PDCA_TARGET`. I read the brief, patch, gates and gate logs only (not build-notes).

**Verdict: I found no P1 or P2 correctness defects in this diff, and nothing needs a human.** There are two P3 notes below. Neither needs to change for this PR.

## What I checked and found sound

- **Plumbing from Do to the run, on every way a Do ends.**
  - `template/src/pdca_harness/leaves.py:7494` hands over the names before a `_RetryHalt`.
  - `template/src/pdca_harness/leaves.py:7557` hands them over in the `finally`. That covers a builder that raised, a builder that returned an error, and a refusal at copy-in. It runs before the `except` arms at `:7558-7614` and before `raise err` at `:7657`, so cells (b) and (c) are reached for real.
  - A second call after a retry halt gets `watch=None`, so it passes `[]`. `_DoNamed.__call__` removes duplicates anyway (`flow.py:4555-4560`).
  - `_hand_named` (`leaves.py:7099`) is a no-op when nothing listens, so Dos outside flow are not affected.
- **Matching a bundle to a named path** (`flow.py:4562-4583`).
  - `is_relative_to` matches whole path components, so `issue_2` does not cover `issue_20`.
  - A path that cannot be resolved counts as covering the bundle, so it fails closed.
  - `_bundle_under` (`leaves.py:7005`) never returns an empty key, so a changed file never turns into the "root" case by accident.
- **Lock and lanes.** `_DoNamed` takes a snapshot under its lock and resolves paths outside it. `cfg.do_named` is set and restored in a try/finally around `_drive_wave` (`flow.py:5095-5101`), the same way `defer_settled_rows` is handled.
- **Every downstream consumer is filtered.**
  - Draft/T4 and publish (`flow.py:5120-5121`), the stack fold (`:5227-5231`), the merge boundary (it only sees this wave's `complete`), and the end-of-run no-PR check (`:5288-5290`) all exclude held bundles.
  - Split adoption is filtered (`:5111`), and so are later waves (`:4967`).
  - `holds` gets `UNTRUSTED_HOLD`. `cli._results_rc` (`cli.py:804-809`) already maps an unlisted reason to rc 3 for a COMPLETE bundle and rc 1 for one that is not, which matches the docstring.
- **Dependents and partners** (`_runnable`, `flow.py:1309-1331` and `:1584-1601`).
  - A named prerequisite is removed from `deps` before any other rule reads its state.
  - The partners of a named bundle come from `known_conflicts`, which keeps every edge read so far, so a rewritten brief cannot drop one. This applies in every mode and is not gated on `not dry`.
- **Stall and exit checks in `_drive_wave`** (`flow.py:4242-4326`). If every bundle in a wave is named, `live` is empty, `all([])` is true, and the wave returns cleanly with no spin.
- **The test can fail.** `gate-logs/C4-verify.log` shows the red leg at "Ran 26 tests … FAILED (failures=25)", with only the control cell green, as the brief intends.

## Findings (advisory, P3)

- `template/src/pdca_harness/flow.py:5020`: **an edge case where the stderr wording is wrong.** When the run's pass budget is spent, this code warns about `[d for w in wave_list[k:] for d in w]`. That reads the unfiltered `wave_list`, not the `wave` already filtered at `:4967`. So a held bundle in a later wave that is not COMPLETE (for example one left PLANNED after its brief was rewritten) gets a plain "resume with `pdca flow N`" line. That line has no "check it by hand first", and the `_drive_wave` comments (`:4310-4312`, `:4317-4318`) say a named bundle never gets one. The comment at `:5009-5015` says this path is reachable only with an allowance of 0, which only a `Config` built in code can hold. The bundle's own hold line has already been printed, and nothing gets published. The fix is to add `if d.name not in held_named` to that comprehension. This is P3, so the answer can be a follow-up issue.
- `template/src/pdca_harness/flow.py:4651-4658` vs `:4572-4581`: **duplicated path logic.** `_same_path` repeats the "absolute or resolved" comparison that `_DoNamed.covering` does inline. A shared `_path_forms(p) -> set[Path]` helper would serve both. It is only used to choose the wording of the hold line, so this is a simplification, not a bug. Efficiency is fine: `_named_by_a_do` re-resolves paths on each beat check, but it does so for a few bundles against a handful of named paths, which costs nothing next to a leaf.

No other findings. Under the rubric's defect classes:
- **Partial state:** nothing is written into a named bundle.
- **Persistence order:** not affected; the hold lasts for this run only by design.
- **Locks:** handled, as noted above.
- **Markdown parsing:** none.
- **Tests CI does not run:** the gate log shows the driver suite ran green.

<!-- pdca:leaf-complete -->
