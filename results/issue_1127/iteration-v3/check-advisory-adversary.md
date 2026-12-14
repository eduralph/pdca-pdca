# Adversarial review: issue 1127 / flow-hold-publish-of-do-named-sibling (round 3)

## The evidence: could not refute

- **Red→green re-run at `$PDCA_TARGET`.** `PYTHONPATH=src python3 -m unittest tests.test_flow_forged_sibling_publish` passes all 26 tests on the patched tree. In the frozen red leg (`gate-logs/C4-verify.log`), 25 tests fail and only `Control` passes. The primary cell (a), and cells (b), (c-raise), (c-fail), (d), (e) and (f) in stack, merge and none mode, all fail on `'2' unexpectedly found in ['2'] : issue_2 was published`. So the red leg does reach `publish.publish` under the stub publisher, as the brief requires. It is not a load failure.
- **Production path.** The fake replaces only `leaves._invoke_leaf_resilient`, or only `_invoke` for cell (b). The real `_do_build_launch` and `_siblings_changed` run, driven by the real `flow.flow_ids` wave loop. `publish.publish`, `publish.draft_texts`, `flow._fold_lines` and `merge.merge_wave` are patched as module attributes, so the recorders see what the code really calls.
- **Cell (b) tests its own hook.** On the `_RetryHalt` path the `finally` runs with `watch=None` (`template/src/pdca_harness/leaves.py:7555-7556`). So cell (b) can only go green through `_hand_named` at `leaves.py:7494`. Cell (c) can only go green through `leaves.py:7557`, which runs before the builder's error is re-raised (`:7614`, `:7657`).
- **Probes that did not break the fix:**
  - With `[driver].lanes = 2`, the two Dos name each other. Both bundles are held, the dependent is held, and nothing is drafted or published. This fails closed, as `docs/04-do.md` says.
  - `Config` is never copied or `replace()`d, so `do_named` (`config.py:369`) cannot be dropped on its way to a lane.
  - A non-UTF-8 brief planted in B crashes the run in `state.state`. The base tree crashes the same way, so this is not a regression.

## Refutations that land on the fix

- NEEDS-HUMAN [impl] — **The same-wave accept check still counts a Do-named bundle as an accepted sibling. A legitimate bundle is refused because of it, and the run says B was "accepted".** `_same_wave_siblings` (`template/src/pdca_harness/flow.py:341-343`) takes every COMPLETE bundle of `same_wave.wave` and never calls `_named_by_a_do`. The patch filters `_drive_wave`'s own loops, but not this check, which those loops call for *another* bundle's accept (`flow.py:212`).
  - **Probe run on the patched tree:** stack mode with a command publisher. Wave 0 holds A, B and D, and a fourth bundle `Conflicts with: 1` makes wave 0 non-final, so `same_wave` is on. A's unconfined builder plants into B a real `patch.diff` that adds `new.txt` (`+y`), a passing `check-gates.json` and an accepted `SUMMARY.md`. D builds `new.txt` (`+x`) cleanly.
  - **Result:** the spy shows `_same_wave_siblings(issue_3) -> ['issue_2']`. The run prints `flow: issue_3 — cannot accept: same-wave conflict: its change conflicts with issue_2's, accepted in wave 0, in new.txt` (wording from `flow.py:403`) and writes that §6 row into D's `SUMMARY.md`. Later the same run holds B as "must not be trusted".
  - **Why it matters:** this fails closed, but the forged patch decides which legitimate accepts of the wave are refused. The row's advice ("declare `Conflicts with: 2` and iterate-plan it") would have the human re-plan D around a bundle the run itself calls untrusted. That breaks the scope rule "Treat the held bundle as unaccepted for this run's fold/merge".
  - **Fix:** in `_same_wave_refused` / `_same_wave_siblings`, drop any sibling `s` with `_named_by_a_do(cfg, s)`.
  - **Missing test:** a cell like `NotSignedOffOnceNamed` in stack mode with a non-stub publisher. It should assert that D is accepted with no same-wave row.
- NEEDS-HUMAN [impl] — **A split record planted in a held bundle still sends the human to drive the children it names.** `_warn_stranded_split_children(cfg, bundles, adopt_seeds)` (`flow.py:5277`, walk at `:4439-4486`) reads the close marker and lineage of every bundle in the drive set, including those in `held_named`.
  - **Probe:** `NoChildAdoptedFromIt` run with stderr printed. The run prints `` flow: issue_2 split; this run did not drive all of its children — 4 left in-flight; drive them with `pdca flow 4` ``. The only source for that line is the record A's builder planted.
  - **Why it matters:** the patch claims "adopts no split children its files name" (`docs/04-do.md:1052`) and "its split record adopts nothing" (`flow.py:4765-4766`). It also already filtered the planted same-wave refusal out of `_report_same_wave` for this reason (the run must not print planted content as its own word). The test only asserts `"adopted children"` is absent (`tests/test_flow_forged_sibling_publish.py:734`), so it misses this line.
  - **Fix:** pass `[d for d in bundles if d.name not in held_named]` at `flow.py:5277`, and assert in that cell that no `left in-flight` line names `issue_4`.
- NEEDS-HUMAN [human] — **Act still runs in the same run over the forged COMPLETE bundle.** `_maybe_run_act(cfg, today, any_complete=any(s == COMPLETE …))` (`flow.py:5270-5272`) counts a held, forged B as COMPLETE. `act.frozen_bundles` (`act.py:87-94`) is "the only material Act reads": every COMPLETE `issue_*`, B included. `pdca flow` runs Act by default (`cli.py:675`, `do_act = not args.no_act`).
  - **Effect:** an unattended run that has just printed "its state must not be trusted" about B can, if Act is due, feed B's forged `SUMMARY.md` to the Act leaf as a frozen cycle. Act then records B in its reviewed frontier.
  - **Why this is a human call:** the brief's invariant lists publish, draft, fold, merge and the dependent/partner holds, not Act, and a later `pdca act` reads B anyway. So the decision is whether this run should leave out its own held bundles (not count them in `any_complete`, and keep them out of Act's material), or whether that belongs in the persisted-hold follow-up the brief already defers.

## Verdict

The red→green evidence holds and the criterion cells (a)–(g) are real. I tried to break the gate evidence, the retry and failed-builder plumbing, lanes, and the dry-run reach, and could not. Two smaller places where this run still treats a Do-named bundle as trusted remain: the same-wave check and the stranded-children report. Both fail closed or are advisory only, and neither publishes B. One scope question is left for the human: Act.

<!-- pdca:leaf-complete -->
