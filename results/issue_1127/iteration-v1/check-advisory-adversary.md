# Adversarial review — issue 1127 (flow holds a Do-named sibling from publish)

Advisory only. Grounded on the patched tree at `$PDCA_TARGET` (pre-fix base bb9d9ec plus the
working-tree patch). Each probe below ran in this leaf's sandbox on a copy of
`template/`, reusing the new test module's `_Run` fixture. Nothing was written to the target.

## Evidence: attempted to refute, could not

- `gate-logs/C4-verify.log`: the red leg is 11 failures and 1 pass. Every red fails on the real
  defect: `'2' unexpectedly found in ['2'] : issue_2 was published` at
  `template/tests/test_flow_forged_sibling_publish.py:246`. The one exception is the `--no-publish`
  cell, which fails on the missing hold line at `:250`. Control (g) (`:443`) passes in both legs,
  as designed. I re-ran the green leg locally: 12/12 OK.
- The test drives production, not a copy: the real `flow.flow_ids`, the real wave loop and the real
  `leaves._do_build_launch`. Only the builder spawn (`_invoke_leaf_resilient`, or `_invoke` for
  (b)) and the four sinks (`draft_texts`, `publish`, `_fold_lines`, `merge_wave`) are replaced.
- Mutation check: I removed each production hunk separately, and every removal turned at least one
  cell red:
  - the retry-point hand-off (`leaves.py:7494`) turns (b) red;
  - the `finally` hand-off (`leaves.py:7557`) turns 10 cells red;
  - the per-wave filter (`flow.py:4899`) turns (d) red;
  - the `complete` filter (`flow.py:5046`) turns 9 cells red;
  - `named_deps` / `named_partners` in `others` turn (f) and the partner cell red;
  - an exact-match-only `covering()` turns (d) red;
  - filtering only `to_publish` (but still folding and merging B) trips the live "was folded" and
    "was merged" assertions.

  So no assertion is vacuous.
- Other attempts that did not break the fix:
  - `_after_builder` and `_siblings_changed` never raise (`leaves.py:7026`, `:7127`), so the
    hand-off cannot be skipped after the names are printed.
  - No `dataclasses.replace`, `deepcopy` or `asdict` of `cfg` exists, so the `init=False` field
    `do_named` survives.
  - Lanes are in-process threads (`flow.py:1050`).
  - `conflict_map` is symmetric (`waves.py`), so a partner that declares the edge either way is
    held.
  - `find_bundle` never raises.
  - `cli._results_rc` (`cli.py:800-805`) treats `"untrusted"` as a generic hold.
  - `docs/04-do.md` has no rendered twin under `template/`.
  - `do_named` is runtime-only, so `pdca.toml.jinja` needs no new key.

## Findings

- NEEDS-HUMAN [impl] — `docs/04-do.md:1050-1051` says "From then on the run does not build, draft,
  publish, fold or merge it". The comment at `flow.py:4746-4747` says it is "never built". Both
  are false for a bundle in the same wave. The hold is only taken at `flow.py:5044`, after
  `_drive_wave` (`:5028`) has driven the whole wave. Failing case: A's unconfined builder rewrites
  only `results/issue_2/brief.md`, so B is still PLANNED. #1038 names `issue_2`, and B's own Do is
  then spawned in that same wave from the forged brief (probe: `spawned == ['issue_1',
  'issue_2']`). The hold line only comes after that. The fix is to word the docs and comment as
  "once that Do's wave has been driven", or to skip bundles that `do_named.covering()` hits inside
  the beat sweep.
- NEEDS-HUMAN [human] — Within the same wave, the run still offers a named bundle to sign-off and
  applies a decision planted in it: the pre-apply via `_apply_recorded_decision` (`flow.py:4307-4311`)
  and `leaves.run_signoff_batch` (`flow.py:4316`). Failing case: A plants `patch.diff`, a passing
  `check-gates.json` and a `SUMMARY.md` with §9 empty into B, so B reads AWAITING_SIGNOFF. B is
  offered to sign-off twice in that wave (probe: `[['issue_2'], ['issue_2']]`). It ends COMPLETE
  (the stub accepted it) and is only held afterwards. With a real human, the session asks them to
  accept a bundle this run's own Do already named untrusted, and nothing in the session says so.
  That acceptance on forged gate evidence is saved in B, and the next `pdca flow` publishes it as
  human-accepted, which is the ADR-0017 "unevidenced sign-off" the brief cites. This is within the
  letter of the brief (publish, draft, fold, merge) but against its STOP-discipline rationale.
  Decide whether the hold should also cover the rest of the wave's Do/Check/sign-off band, or file
  a follow-up.
- NEEDS-HUMAN [human] — A bundle in the run that depends on a Do-named bundle outside the run's
  ids is not held. `_hold_named` only walks `bundles` (`flow.py:4564`), and `_runnable` checks
  `named_deps` only against `untrusted` (`flow.py:1312-1316`), which holds only bundles in the
  run. Failing case: `flow_ids(["1","3"])`, where `issue_2` was COMPLETE before the run and is not
  in it, and `issue_3` declares `Depends on: 2` (or `Stacks on: 2`) plus `Conflicts with: 1`. A's
  Do re-plants into `issue_2` and #1038 names it, but `issue_3` is still built in wave 1, with no
  hold line and `holds == {}` (probe, under the stub publisher; cell (f) requires dry-run holds).
  With a real publisher, a plain `Depends on` waits for a merge. A `Stacks on` edge does not wait,
  because `waits` requires `dep in plain_deps` (`flow.py:1354`). So `issue_3` is built and
  published stacked on the named bundle's branch. The brief puts "outside the run's drive set"
  out of scope because "the run never publishes them", but that reason does not cover their
  dependents in the run, which it does publish. Decide: fix in this PR (have `_runnable` ask
  `do_named.covering(cfg.find_bundle(dep))`), or file a follow-up issue.
- NEEDS-HUMAN [impl] — `_hold_named` skips any bundle in `published` (`flow.py:4565`, docstring
  `:4561`), but `published` records a publish that was *attempted*: `published.add` at
  `flow.py:5084` runs even when the texts failed. `docs/04-do.md:1057-1058` exempts only a bundle
  "already published". Failing case: B is COMPLETE in wave 0 and its draft fails, so the run
  prints "NOT published this run; fix and run `pdca publish 2`". A (`Depends on: 2`, wave 1) then
  plants into B and #1038 names it. The run prints no hold line for B and records no `"untrusted"`
  hold (probe: `holds == {}`). The run's last word on B is its own advice to publish it. B is not
  re-published in this run, so this is a lost hold line and reason, not a publish (P3). The fix is
  to key the skip on actually pushed/published, and then keep `held_named` out of the
  `_fold_lines` list at `flow.py:5150`, since such a B is already in `accepted`.

<!-- pdca:leaf-complete -->
