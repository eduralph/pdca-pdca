# Adversarial review — issue 1127 (flow-hold-publish-of-do-named-sibling)

Scope: `patch.diff` against the target at `$PDCA_TARGET` (pre-fix base bb9d9ec plus the patch). Every `path:line` below is on the patched target tree.

## The evidence (red→green): I tried to refute it and could not

- **Green and red both reproduce.** Green: `PYTHONPATH=src python3 -m unittest tests.test_flow_forged_sibling_publish` on the patched tree ran 33 tests, all OK. Red: I ran the same module over `git archive HEAD` (the pre-fix source). It ran 33 tests with 30 failures, and the 3 passes are (g) and the two `wave_mode = "none"` cells of (i), as the module docstring says. This matches `gate-logs/C4-verify.log`.
- **The red failures are real failures, not import errors.** Each one is an assertion on behaviour: B handed to `plan`, `settle`, `signoff`, `apply-recorded` or `publish`; C spawned; `('act', '')` in the events; `'80'` in the results. The tests spy on the real `flow` / `driver` / `leaves` / `publish` functions, and `flow.flow_ids` drives them. No test re-implements production code.
- **Correction to the brief.** It says (i) is green before the fix. That holds only in `none` mode. In `stack` mode the pre-fix run raises `UnicodeDecodeError` / `IsADirectoryError` out of `flow_ids` at the fold. The test docstring says so itself, so the brief's statement is wrong but the evidence is honest.

## Findings

- NEEDS-HUMAN [impl] — **A finished id the operator names gets no Do-named hold.** Where: `template/src/pdca_harness/flow.py:4964`, `template/src/pdca_harness/flow.py:4304`, `template/src/pdca_harness/flow.py:5774-5779`, `template/src/pdca_harness/flow.py:5819`.
  - **Cause.** `holding.attach(members=bundles, …)` registers only the bundles `_drive_and_act` drives. `_Holding._now()` reports holds only over those members. `flow_ids` reports the ids it skipped as terminal in `results` (`skipped | _drive_and_act(...)`), but those ids are never members.
  - **Failing case (probe).** Run `flow_ids(cfg, ["10", "20"])` with a live publisher. issue_20 is COMPLETE before the run, with no `publish.json`. A's builder appends to `results/issue_20/patch.diff`, and #1038 names issue_20 ("Do refused … must not be trusted").
  - **Result.** The run ends with `results {'20': 'COMPLETE', …}` and `holds {'20': 'no-pr'}`. The only `flow:` line about issue_20 is the pre-naming one: "Publish it with `pdca publish 20`, then re-run." There is no hold line with "must not be trusted" or "check it by hand before you run `pdca publish 20`". With the stub publisher, `holds` is `{}` and there is no hold line at all.
  - **Why it matters.** The success criterion says "The run prints one stderr hold line for B … the `holds` map … names B". The brief's own case for an accepted but unpushed B says that the earlier "run `pdca publish`" line must be superseded by the hold line.
  - **Fix.** Give `flow_ids`' skipped terminal ids, or every key of `results`, to the hold for reporting and `reasons()`.

- NEEDS-HUMAN [impl] — **The late-rewrite guard (#695) now fails open for a held bundle the run already folded.** Where: `template/src/pdca_harness/flow.py:5439`, `template/src/pdca_harness/integrate.py:1711`.
  - **Cause.** `_report_late_rewrites(cfg, holding.live(accepted), carried_heads, …)` drops B. `integrate.rewritten_carried` judges only `_fold_candidates(bundles)`, so it never checks the branch the run carried onto its line for B in an earlier wave, even though `carried_heads[B]` is still set.
  - **Failing case.** This is the (k) setup: B is pushed and folded in wave 0, and named in wave 1. Then B's branch is rewritten before the run ends. Before the fix this was reported as `"rewritten"` (or `"unchecked"`) with exit 1, and the line named the PRs cut from the integration line. After the fix nothing is reported: B is only "do-named", and the line silently carries commits no PR holds.
  - **The patch contradicts its own docstring.** It says "a late rewrite still outranks it" (`template/src/pdca_harness/flow.py:4918-4919`), and that cannot happen for B.
  - **Rubric.** "A gate, a guard or a state check fails closed."
  - **Fix.** Reading B's record is unsafe, which is why it was dropped. Report B's carried branch as `"unchecked"` from what the run recorded in memory, instead of skipping it.
  - **Not tested.** Reverting the filter leaves all 33 tests green. In (k), `_live_publisher` replaces `integrate.fold`, so `carried_heads` stays empty.

- NEEDS-HUMAN [impl] — **Several production hunks have no test that can fail.** The rubric says "a test must be able to fail". I reverted each hunk alone on the patched tree; every result below left the module at 33/33 green:
  - the adoption `rests_on` child refusal (`template/src/pdca_harness/flow.py:4087`). This is a behaviour the operator sees: "child … NOT adopted: it builds on …".
  - the pooled-lane `eligible` filter (`template/src/pdca_harness/flow.py:1017`) and the held-after-beat return in `_advance_one` (`template/src/pdca_harness/flow.py:956-957`).
  - the no-PR filter (`template/src/pdca_harness/flow.py:5427`).
  - the conflict-hold report filter (`template/src/pdca_harness/flow.py:5418`).
  - the `_base_plans` filters (`template/src/pdca_harness/flow.py:5107-5108`).
  - the late-rewrite filter above (`template/src/pdca_harness/flow.py:5439`).

  The brief calls a `lanes = 2` cell "wanted, not required", so the two lane items are lower priority. `rests_on` and the end-of-run filters change what the run does or reports, and no cell fails without them. Only the retry-path `_tell_run` (`template/src/pdca_harness/leaves.py:7504`) is caught, by cell (b).

- Low (P3, not gating) — **Act is suppressed when nothing is held** (`template/src/pdca_harness/flow.py:5398-5402`). `any_named()` counts any naming at all, including a path that is not a bundle.
  - **Probe.** A's builder writes `results/stray.txt`.
  - **Result.** `holds {}`, B is published, and Act is not run. The printed line says "this run holds a Do-named bundle (the Do of issue_10 named stray.txt …)", which is false.
  - The skip itself fails closed and is defensible. The wording is wrong, and when nothing is held, (g)'s "Act still runs when due" does not hold.

- Low (P3) — **A later fold still reads a held B's record** (`template/src/pdca_harness/integrate.py:684-687` → `template/src/pdca_harness/integrate.py:2485-2498`).
  - **How.** `fold` builds `owners` from the run's `batch`, which includes B. When a merge would undo line work, `_owner_tips` reads B's `publish.json` and may ask `gh` (`merged.merged_head`).
  - **Impact.** This only changes which bundle a refusal message names. The decision itself comes from git, so it is not a decision taken from B's files. Cell (k) cannot see it because the fold is faked there.

## Attempted, could not refute

- **`lanes = 2`, cell (a):** B is held and never drafted or published, and the run completes.
- **B sorted before A in the serial round:** B is held and its tree is unchanged after the naming.
- **A deletes B, or replaces B with a symlink to A:** no crash, B held.
- **`_naming` prefix test:** `issue_2` does not cover `issue_20`.
- **`waves.compute_waves` conflict orientation** (`template/src/pdca_harness/waves.py:411-419`): the "already ordered by a path" branches match `_reaches`' direction.
- **`_after_builder` never raises:** so `_tell_run` is reached when the Do is refused at copy-in, refused before a retry, and when the builder raises or returns a failure.
- **`cfg` is never copied per lane:** so `do_named` reaches the lane threads.
- **The new `do_named` field is runtime-only** (`init=False`, not a `pdca.toml` key): no `template/pdca.toml.jinja` change is needed.
- **`_sweep_quietly(cfg, holding.live(bundles))`:** an empty list is not `None`, so in the all-held root case only the configured checkouts are swept. That narrows the sweep but does no harm.
- **`queue.awaiting_signoff(only=…)`:** nothing in the suites mocks it with the old signature. T3 ran 4002 tests, all OK.
<!-- pdca:leaf-complete -->
