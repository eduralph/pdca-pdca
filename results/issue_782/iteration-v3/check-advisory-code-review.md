# Advisory code review — issue_782 (same-wave conflict refused at accept)

Lens: bugs the patch adds, plus reuse / simplification / efficiency. Grounded on `$PDCA_TARGET`
(working tree = base c48df96 + this patch). I found no correctness bug that needs a human
or a rebuild. Below: what I checked and found sound, then two low-priority notes.

## Checked and found sound

- I suspected the refused bundle would spin to the pass budget, since its `signoff-decision`
  file is kept after a refusal (template/src/pdca_harness/flow.py:208-213). It doesn't. The
  feature's own §6 row is open, so the C6 guard (the existing "§6 NEEDS-HUMAN still open"
  check, flow.py:205-207) refuses every later re-apply before `_same_wave_refused` runs. So
  the refusal record's `offered` count is not reset to 0 by the stale accept, and `_parked`
  (flow.py:501) does stop it after one more session. A tick gets past C6 and reaches the
  check, which is the intended override / retry path.
- `integrate.same_wave_clash` (template/src/pdca_harness/integrate.py:756) follows the fold's
  rule. It uses the same `_held_by`, merges in name order onto `pre`, and skips a commit
  that conflicts with `pre` alone (not held, not merged), as `fold` does. `pre` is
  `folded_tips.get(target)`, else `<base_remote>/<base>`. That matches the fold's
  `continue`/`fresh` choice from `folded_this_run=dict(folded_tips)` (integrate.py:564-565,
  flow.py:3980). The line branch name uses the same `run_batch` as the fold (flow.py:3883 vs
  :3980). Target keys `(repo_spec, base)` come from `_resolve_target` on both sides.
- `_would_be` (integrate.py, below :827) uses publish's own steps (`git apply`, then
  `add --all`, publish.py:301-307). It builds on `publish.cut_base`, which shares
  `_checkout_base` with `publish()`. That refactor (publish.py:257-263) is equivalent to the
  old `wave_stacked and bool(wave_tip)` rule.
- Locking: the check takes `integ_lock` on its own `ExitStack` from `_drive_wave`. That is
  never inside `_fold_lines`' lock scope (flow.py:1787), so the run can't deadlock on its own
  flock (the file lock both use).
- The `_trial` / `_put_back_after` rewrite keeps the old behaviour. A clean exit still
  raises the reset error as-is. A failed step plus a failed reset now raises the reset error
  `from` the step's error. A `^C` (`BaseException`) is never replaced.
- In `flow_ids`, `_unpark` runs after the CLI has already claimed every id
  (flow.py:4282-4283 docstring). That meets `_unpark`'s "the caller holds the claim" rule.

## Notes (advisory, no action required)

- template/src/pdca_harness/flow.py:4315 — `flow_ids` un-parks (archives to UNPLANNED) every
  parked id even when neither `plan_missing` nor `csv` is set, so no Plan pre-pass follows
  (flow.py:4318). With `plan_missing=False` the bundle would be archived, then dropped as
  briefless, with its parked iterate-plan used up. Only `cli._flow` calls this today, and it
  always passes `plan_missing=True` (cli.py:667), so nothing breaks now. Guarding the loop
  with `if plan_missing or csv:` would make the coupling explicit.
- template/src/pdca_harness/integrate.py:815-827 — efficiency. Each accept re-fetches and
  rebuilds every accepted sibling's would-be commit, then re-runs the sibling-only fold
  (`alone`). So a wave of n bundles on one target costs O(n²) builds and n fetches during
  sign-off. That's fine at today's wave sizes. If waves grow, caching each sibling's
  would-be commit per wave (keyed on its patch hash and cut ref) would remove the repeat
  work. Not worth doing in this bundle.

No NEEDS-HUMAN findings from this lens.

<!-- pdca:leaf-complete -->
