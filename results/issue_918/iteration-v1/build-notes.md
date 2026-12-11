# Build notes — issue 918 / sizer-writes-before-do-hold

Target: eduralph/pdca-harness @ main `7bd3061`, worktree `pdca-harness.pdca-wt-l1`.
Line numbers are on the patched tree unless marked "main".

## What changed

- `template/src/pdca_harness/leaves.py:2501-2530` (`_sizer_pass`): the sizer prompt is
  built first, then `_sizer_hold(d)` takes the pre-launch listing and hold (`:2518`). Then
  `_invoke` runs as before. `_after_sizer` audits the bundle on every exit path: a clean
  exit (`:2530`), an `Exception` from the sizer (`:2522`; a finding wins over the
  "advisory" contract, and with no finding the old "did not run — continuing on the
  structural estimate" path is unchanged), and a `BaseException`/interrupt (`:2528`, clean
  up, then re-raise).
- `:2545` `_sizer_audited`: any top-level name with an owner in
  `state.EVIDENCE_OWNERS` (plan/do/driver/check/signoff), except `sizing.json`. Unowned
  names are left alone, as the builder's audit does.
- `:2551` `_sizer_hold`: `{owned top-level entries} ∪ {_do_owned_names that _mine, there
  or not}`, each with its `_fingerprint`. The hold is `_take_hold(d, before, [])`. Passing
  `owned=[]` means nothing is treated as "left to Do", so every listed entry is held, Do's
  own paths included (the sizer may not touch those either). If the bundle can't be listed
  or an entry can't be read, `_refuse` fires before the sizer spawns (fail-closed).
- `:2573` `_sizer_audit`: *planted* is an owned name that was not in the listing, a listed
  path whose launch fingerprint was `gone` and now exists (`patch.diff`, the brief's test
  path), or a changed rubric snapshot. *changed* is any other listed entry that differs or
  is gone. If the bundle can't be listed afterwards, each entry is re-read by name, as
  `_audit_known` does.
- `:2596` `_after_sizer` runs `_scrub_planted`, then `_Hold.settle` (put-back). On any
  finding, it unlinks `sizing.json`, which gives (e): no stamp, so the next beat re-spawns
  the sizer. It then builds ONE line naming every file (via `json.dumps`), reads the state
  instead of assuming it, gives the end condition (fix `[leaves.sizer]` or set
  `size_guard = "off"`), and raises `_refuse(d, line)` → `DoRefused`. That is the existing
  stop the brief prescribes, not a `PolicyHold`; no new exception type.
- `docs/04-do.md:891-903`: a paragraph saying the rule now covers the sizer. There is no
  rendered copy under `template/` (grep for the section heading only hits `docs/04-do.md`).
- `template/tests/test_sizer_provenance.py`: the new test (copy in the bundle at
  `template/tests/`).

This is the composition the brief asks for. It reuses `_fingerprint` (main `:3096`),
`_do_owned_names`, `_mine`, `_take_hold` (`_Hold`), `_scrub_planted`, `_is_snapshot` and
`_refuse`. No second provenance rule was invented.

### Why not reuse `_bundle_listing` / `_audit_bundle` directly

- `_bundle_listing`'s `_audited` drops Do-only names (`patch.diff`), and `_take_hold(…,
  owned)` drops `_left_to_do` names. For the builder that is correct. For the sizer,
  `patch.diff` is exactly what must be caught.
- `_audit_bundle` puts later-beat files into `held` ("left in place, they hold the next
  Do"), never `planted`. Cell (a) requires them taken out.

Bending both with flags would touch the builder's hot path (about 4 signatures and 6
callers). A 20-line sizer listing/audit over the same primitives is the smaller change and
leaves the builder byte-identical.

### Ruled out

- **Moving `_hold_before_do` before `plan_policy.evaluate`.** The brief's self-test rules
  this out: it only refuses and leaves the forged set in place, so the bundle still reads
  COMPLETE.
- **Guarding the sizer prompt.** A prompt is not a control.
- **A `PolicyHold` reason.** The brief says to use `DoRefused` via `_refuse`. `flow._isolate`
  already handles it.

## Red → green (project runner)

Run with `PDCA_BUNDLE=…/results/issue_918 PDCA_WORKTREE=…/pdca-harness.pdca-wt-l1
./engine/scripts/run-verify.sh`, which prints `PDCA-EVIDENCE: C4 PASS — red without the
fix, green with it`.

- Red leg (production hunks reverted): `FFF.F`, 5 run, 4 failures.
  - (a): `'COMPLETE' unexpectedly found in ('COMPLETE','BUILT')`. The bundle reads
    COMPLETE, as the brief observed at Plan.
  - (d): `'COMPLETE' != 'PLANNED'`.
  - (e): "Do was not refused; the bundle reads BUILT".
  - (b): "Do was not refused; the bundle reads BUILT". On main the builder ran on a
    tampered `brief.md`.
  - (c) passes on main as well, as intended. It is the no-false-positive cell.
- Green leg: 5/5 OK.

Neighbouring suites were run with the fix (`test_size_guard`, `test_sizing`,
`test_sizing_split_child`, `test_plan_policy_split_child`, `test_dependency_guard`,
`test_leaf_memory_cap`, `test_split`, `test_evidence_provenance`): 319 tests OK.
`docs/publishing/tools/lint_docs.py` reports OK.

## Refute-your-own-test

- **(a) Genuine red?** Yes. `run-verify.sh` reverted the production hunks
  (`leaves.py`; the docs hunk is not code) and re-ran the module. Cells (a), (b), (d) and
  (e) failed on assertions (no load failure: `DoRefused` is reached via `getattr`, and it
  exists on main anyway). Output is quoted above.
- **(b) Production path?** Yes. Each cell calls the real `driver.advance` →
  `plan_policy.evaluate(before_do=True)` → `leaves.run_sizer` → `_sizer_pass` → `_invoke`,
  which spawns a real `sh -c` process with the bundle as its cwd. A counter file outside
  the bundle proves the spawn count (cell e: 1 then 2; cell d: 2 = first pass +
  escalation). Only the builder process (`_invoke_leaf_resilient`) is faked, as in
  `test_evidence_provenance.py`. It is not the code under test, and in (c) it shows the
  builder IS launched.
- **(c) Fixture includes the fault?** Yes. The sizer script really writes the forged
  `check-gates.json` (overall pass), the accepted `SUMMARY.md` and `patch.diff` into the
  bundle (a/d/e). It really appends to `brief.md`, rewrites `notes.json`, appends to
  `plan-advisory-cleared.json` and `rm`s `auto-iterate.json` (b). Nothing is curated out.

## Residuals / notes for the human

- If an entry in the bundle can't be read before the sizer, the sizer is now refused
  before it spawns, just as the builder would refuse at `_take_hold`. Previously the
  advisory sizer ran anyway. This is fail-closed, by the same rule as Do.
- A sizer writing OUTSIDE its bundle is still out of scope (#1038's class), as the brief
  says.
- Commit hooks: the target's `.pre-commit-config.yaml` has only a secret guard (gitleaks
  plus a machine-local-file block). No formatter or linter is configured, and the patch
  adds no secrets or machine-local files.
- Backport to `release/0.59` is a separate cycle, as the brief says.
