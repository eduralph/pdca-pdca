# Build notes — #782 same-wave conflict refused at accept

Target: `eduralph/pdca-harness @ main`, worktree at `565b373` (`origin/main`). The brief
cites lines against `3c11556`; `main` has moved since (#839, #626, #842 and others touched
`flow.py`, `integrate.py`, `publish.py`, `state.py`, docs), so every citation below is
against `565b373` (old lines) or the patched file (new lines). The mapping for the brief's
anchors: `_drive_wave` :2447 → :2830, `_drive_and_act` :3021 → :3092 (its `_drive_wave`
call :3413), publish loop :3034-3070 → :3426-3462, fold :3108-3118 → :3486-3518,
`_held_by` :1785 → `integrate.py:1855`, `_trial` :2095 → `integrate.py:2165`, publish
`checkout_base` :259-265 → `publish.py:261-265`, docs same-wave paragraph :719-735 →
`docs/07-crosscutting.md:777-790`, exit-code paragraph :736-746 → `:792-803`.

## What the patch does

**The check** — `integrate.same_wave_clash` (`integrate.py:756`, new). For a candidate `d`
and its accepted siblings on the same `(repo, base)`:

- builds each bundle's would-be commit: `patch.diff` applied on publish's own cut base
  (`publish.cut_base`, `publish.py:777`, new), committed on a detached HEAD, never pushed
  (`_would_be`, `integrate.py:845`);
- merges them in name order onto `pre` = `folded_tips[target]` or `<base_remote>/<base>`,
  once without `d` and once with it, using the fold's own merge (`_merge`) and the fold's own
  hold rule (`_held_by`) (`_wave_holds`, `integrate.py:871`). A commit that does not merge
  onto `pre` alone is neither held nor merged, so `_held_by_line` (#747) never counts;
- "conflict" = more holds with `d` than without (the 2026-10-23 ruling), partners and paths
  sorted so the same conflict always gives the same row;
- runs under the fold's `integ_lock` on an `ExitStack` (as `flow._fold_lines`,
  `flow.py:1368` old), in the fold's shared integration worktree, after the fold's fetch
  (`_prepare_worktree`). Every exit puts the tree back on the line's branch at `pre`
  (`_back_on`, `integrate.py:898`); if that reset fails while an error is already being
  raised, the reset error is raised `from` the first one and its message keeps the first
  cause.

`publish.py:261-265` now calls `_checkout_base` (`publish.py:765`, new) so publish and the
trial cannot disagree about the cut base. Behaviour of `publish` is unchanged: same
condition (`wave_mode != "merge" and wave_base and wave_tip`), same refs.

**The refusal** — `flow._apply_decision` (`flow.py:152`). After C6, before `signoff.record`:
`if action == "accept" and same_wave is not None and _same_wave_refused(...)` → `"blocked"`
(`flow.py:212`). The decision file stays, exactly like a C6 refusal.

- `_same_wave_refused` (`flow.py:283`): siblings = bundles of the same `_drive_wave` call's
  `runnable` that are COMPLETE now and are fold candidates on `d`'s target
  (`_same_wave_siblings`, `flow.py:315`). No siblings → no check. Any exception from the
  sibling read or the check → `_refuse_unchecked` (no fallback of any kind).
- Conflict row (`_same_wave_conflict_row`, `flow.py:333`): text built only from the
  bundle, sorted partners and sorted files. Added with `signoff.ensure_needs_human_item`. If
  that exact row is already there and ticked → override, accept goes on (`_refuse_conflict`,
  `flow.py:376`). Override is detected as "ticked row exists" (`_row_state`, `flow.py:363`),
  not as "row not open", so a row that could not be written can never read as an override.
- Check-failure row (`_same_wave_unchecked_row`, `flow.py:347`): fixed text per bundle, no
  cause. `_refuse_unchecked` (`flow.py:405`) adds it, or re-opens it if ticked with the new
  writer `signoff.reopen_needs_human_item` (`signoff.py:218`), and always returns True. The
  cause (and the chained cause) goes to stderr only. A tree error is refused the same way;
  the run does not stop at accept time; the fold after the wave keeps its stop
  (`flow.py:3486-3518` old, unchanged).
- Refusal record `state.SAME_WAVE_REFUSAL` (`state.py:74`), in `DOWNSTREAM_OF_BRIEF`
  (`state.py:176`), so an iterate archives it and the count starts over for a rebuild (i2).

**The re-offer bound** — `_drive_wave` (`flow.py:3177`): `_session_offered` counts a session
only in the `else:` of the `try` around `run_signoff_batch` (`flow.py:3290`), i.e. only when
it returned (h2). `_parked` (`flow.py:491`): record, `offered >= 1`, AWAITING_SIGNOFF, its row
open. Parked bundles leave `pending` (`flow.py:3239`); the wave ends when every bundle is
terminal or settled (`flow.py:3294`); `_warn_abandoned` skips settled bundles; and
`_report_same_wave` (`flow.py:563`) prints one line per settled bundle with why and the step.
A plain C6 refusal has no record, so it is offered every pass as before (checked in leg h).
`_same_wave_starts` (`flow.py:540`) resets `offered` to 0 (file kept) at each run's wave
start (h3). The bound works with or without a `_SameWave` (a re-run whose wave is the last).

**The park (leg i)** — `park = action == "iterate-plan" and same_wave is not None and
_refusal_open(d)` (`flow.py:216`), read before anything changes. After §9 is recorded and the
decision file removed, `_park_replan` (`flow.py:506`) writes `state.SAME_WAVE_PARKED`
(`state.py:82`, not in `DOWNSTREAM_OF_BRIEF`) and returns without `driver.run_issue`
(`flow.py:245`). `_build_all` is handed the wave minus parked bundles (`flow.py:3224`). The
next run's `_drive_wave` start removes the marker and calls `driver.run_issue` (archive →
UNPLANNED) before `_build_all`, so `_build_all`'s Plan pre-pass re-plans it first. iterate-do
is not parked; discontinue untouched.

**Plumbing** — `_drive_and_act` builds `_SameWave(wave=runnable, k, folded_tips copy,
batch)` only when `k < len(wave_list) - 1 and do_publish and not merge_mode and
cfg.publisher.mode != "stub"` — the condition of the fold's non-dry `held_out`
(`flow.py:3807`). `_drive_wave` passes it to the pre-apply (`flow.py:3275`) and the
post-session apply (`flow.py:3293`). `flow_batch` and `flow_ids` share `_drive_and_act`, so
the CSV sweep and the one-id split-parent shape get it with no extra code.

**Docs** — `docs/07-crosscutting.md`: a new paragraph after the same-wave paragraph (refusal,
override, retry-only check failure, broken tree, re-offer bound, park, SUMMARY-only row, line
conflicts still at the fold, where it does not apply), and two sentences on the exit code
appended to the exit-code paragraph. `lint_docs.py`: OK.

## What I ruled out

- **v9's shared-path fallback (`same_wave_overlap`) and tick-means-publish for check
  failures** — forbidden by the 2026-10-27 ruling; not carried over. Any exception refuses.
- **v5's hold-after-accept (`conflict-hold.json`)** — forbidden by 2026-10-25; not carried.
- **Calling `integrate.fold` itself in a "no push" mode** instead of `_wave_holds`. `fold` is
  ~400 lines (`integrate.py:355-750`) with push, carried-tip checks, gone-branch handling and
  `skipped` passes; a dry-merge flag would thread through all of it, and the would-be
  commits are not published branches (no `publish.json`, no remote ref), so `_fold_candidates`
  / `refs` would need a second input shape. `_wave_holds` is 25 lines and calls the same two
  primitives the fold's `held_out` branch calls (`_merge`, `_held_by`,
  `integrate.py:655-671`).
- **Un-parking in `flow_ids` before its Plan pre-pass** (so the shared Plan session plans it).
  Rejected: the brief names `_build_all`'s pre-pass, and `flow_batch` (CSV sweep) never
  passes through `flow_ids`; doing it at `_drive_wave` start covers both with one call site.
- **Parking only when the partners are accepted in the current wave** (v9 did this). The
  brief's rule is "an open row of this feature" + a wave with the check; I followed it
  exactly. Cost of the simpler rule: a bundle whose session writes iterate-plan in a LATER
  run's checked wave, with its old row still open, waits one more run. No leg covers it.
- **Deleting the refusal record on accept / discontinue.** Not needed: `_parked` requires
  AWAITING_SIGNOFF, and an iterate archives the record. Leaving it costs nothing.

## Interpretations worth a look at sign-off

- **(a3)** I read "with no sibling" as "conflicting with no sibling". The leg has an accepted
  sibling (`15`) so the check really runs (asserted through the `_trial` probe) and sees the
  line clash, then does not count it. On `main` the fold handles `16` the same way
  (`holds == {"16": "conflict"}`, #747) — this leg is green on both sides by design.
- **(b)**, **(g)** are regression legs and are green on both sides by design.
- **(j)** passes on `main` for its second half (780 is merged); its first half (B refused)
  is red on `main`. Nothing in this patch touches `cli._signoff`.
- **(k)** run 2: B's row from run 1 is still open, so its session must tick it ("OVERRIDE")
  before the accept goes through; the check is then skipped because A is not in the wave
  (asserted: `same_wave_clash` never called in run 2).
- **(h)** "≤ 2" asserted as exactly 2: one session in the refusing pass, one after.
- **(e3)** The injected tree error is raised by the trial's own reset (`_reset_tree`) after
  an injected merge failure, so one case shows both "the trial raises
  `IntegrationTreeError`" and the `raise … from` chain. The fault persists into the fold,
  which stops the run as before ("wave 0 did not integrate … STOPPING").

## Test

`template/tests/test_flow_same_wave_accept_trial.py` — 18 cases, ~8 s, real git. Every run
goes through `flow.flow_ids(..., holds=self.holds)`; `cli._results_rc(results,
holds=self.holds)` gives the rc. Stubbed: `flow._build_all` (writes `patch.diff` from
`changes[iid]`, then the REAL `driver.run_issue` stub Check + assembly), `leaves.run_signoff_batch`
(writes `signoff-decision` / ticks §6 rows, nothing else), `flow._publish_bundle` (the reused
stub from `test_flow_same_wave_conflict.py` + a `gh pr create` through the `gh` stub),
`publish.draft_texts`, `subprocess.run` for `gh` only. Not stubbed: `flow._drive_wave`,
`flow._apply_decision`, the fold, the trial. The test imports modules only; new symbols are
reached at run time (`state.SAME_WAVE_REFUSAL`, `state.SAME_WAVE_PARKED`) or patched with
`create=True` (`integrate.same_wave_clash`).

### One existing test changed: `template/tests/test_flow_slice.py`

`StackModeFlow._live(fold=...)` (`test_flow_slice.py:1333`) fakes the fold and
`integrate.build_bundle_base` so "no push and no gh runs", in a temp project with NO target
checkout. With the patch, the accept-time check is a third git step there: it hits
"checkout not found", which (2026-10-27 ruling) refuses the accept, every pass.
`test_texts_not_ready_hold_the_bundle_though_an_earlier_record_survives` then failed (TU
never accepted, so "publish texts not ready" never printed), and
`test_an_unpublished_bundle_holds_only_its_dependents` passed only by accident (HU refused
instead of accepted-then-unpublished, same downstream effect, 20 spun passes). Fix: stub
`integrate.same_wave_clash` beside the two git steps the fixture already stubs (`create=True`,
so the file still loads and passes on the red leg). Production was right; the fixture was
missing the new step. This is the only edit to an existing test.

## Evidence

- **C4 gate, the project's own runner** (`PDCA_BUNDLE=results/issue_782
  PDCA_WORKTREE=… ./engine/scripts/run-verify.sh`): `PDCA-EVIDENCE: C4 PASS — red without
  the fix, green with it`. Green leg: `test_flow_same_wave_accept_trial` 18/18 OK,
  `test_flow_slice` 108/108 OK. Red leg (production hunks reverted, tests kept):
  `test_flow_same_wave_accept_trial` 18 ran, **16 failures, 0 errors**; `test_flow_slice`
  108 OK.
- **T3 gate** (`./engine/scripts/run-suite.sh`): `PDCA-EVIDENCE: root suite OK, driver suite
  OK` — root 52 tests, driver 2964 tests (2 skipped). The first T3 run, before the
  `test_flow_slice` fixture fix, failed exactly the one case described above (and the same
  case inside the root suite's rendered-instance run).
- `git apply --cached --check patch.diff` on `565b373`: applies cleanly.

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes.** Reverted through the C4 gate itself (`git apply -R` of every
  non-test hunk). 16 of 18 cases fail on assertions — e.g. (a) `'COMPLETE' !=
  'AWAITING_SIGNOFF'` for 11, (e) `1 != 3` sessions (11 accepted in pass 1, no check), (e3)
  no trial exception captured, (a3) no accept-time `_trial` call. The first red run had two
  cases fail with an exception (`KeyError` in (f), `AttributeError` on
  `state.SAME_WAVE_REFUSAL` in (i2)); I reordered both so an assertion trips first, and the
  re-run shows 16 failures, 0 errors. The two green on both sides are (b) and (g), the
  "accepted as before" regression legs, which must behave the same on `main`.
- **(b) Production path? Yes.** Every run is `flow.flow_ids(..., holds=…)` →
  `_drive_and_act` → the real `_drive_wave` → the real `_apply_recorded_decision` /
  `_apply_decision` → the real `integrate.same_wave_clash` (real `git apply`, real `_merge`,
  real `_held_by`/`_trial` in the real shared integration worktree under the real lock) →
  the real publish loop and the real fold against a real bare origin. Stubbed: Do
  (`_build_all` writes `patch.diff`, then the REAL `driver.run_issue` stub Check and the real
  SUMMARY assembly), the human (`run_signoff_batch` writes the decision file and ticks rows
  only), the push + `gh pr create` (`_publish_bundle`, reused stub), `draft_texts`, and `gh`.
  Nothing calls `signoff.record(..., "accept")`; `_drive_wave` is not stubbed.
- **(c) Fixture includes the fault? Yes.** The conflicting pair are real patches changing
  the same line of a real file; the trial merges them for real and git reports the conflict.
  The check-failure legs inject the failure into the trial's own git steps (`git apply` →
  1, `git fetch` → 1, `_merge` raising, `_reset_tree` raising), not around them, and in (e3)
  the broken tree persists into the real fold, which stops the run. (k) makes the partner's
  real publish step return False, and the real fold records it unpushed. (a2) runs the check
  on a real line tip pushed by the real wave-0 fold and asserts the trial's `onto` is that
  commit, not `origin/main`.

## Known shape, not a leg

A session that ticks the check-failure row and accepts on EVERY pass, while the check keeps
failing, gets one more session after each refusal — so it can run to the pass budget. That
is the human (or a stub) actively retrying each time; (h)'s bound is about a session that
records nothing, and that case parks after one session. In production the stub sign-off
leaf (always accept) only runs with a stub publisher, which makes the run a dry-run, where no
check runs. Bounding it harder would block (e2)'s "clear the fault, tick, accept" in the same
run.

## Commit-readiness

The target configures no Python formatter or linter and no pre-commit hooks (`.github/
workflows` run docs lint/render, copier render, DCO). Checked: `python3 -m py_compile` on
every changed module; no added line over 100 characters (the target's convention; the three
longer lines in `flow.py` are pre-existing); no trailing whitespace; `docs/publishing/tools/
lint_docs.py` OK. DCO sign-off is added by publish's `git commit -s`.
