# Adversarial review — issue 1127 (attempt 9, hold.py design)

Re-ran the asserted proof: the new module is green here, 47/47 on the patched tree. The frozen red leg (`gate-logs/C4-verify.log`) shows 43 FAIL + 3 ERROR, and the only test green on the reverted tree is (g) `ControlBuiltByTheRun`, which the brief exempts. (i) and (n) go red through `IsADirectoryError`, as the brief predicts. The cells drive the real `flow.flow_ids`; only the builder spawn and #1038's wrapper are faked. Two things break the fix, each reproduced with a scratch probe that reuses the module's own `_Run` fixture.

- NEEDS-HUMAN [impl] — **An out-of-run named prerequisite holds every remaining bundle of the run, unrelated ones included, and their hold lines are false.** `template/src/pdca_harness/hold.py:331-332` reads `theirs = self._edges.get(n)` as "edges the run never read → held". But `_edges` is only filled for run members (`hold.py:237-254`, via `drives`). A named out-of-run prerequisite gets into `named` through `_reach` (`hold.py:312-316`) and never has edges, so every bundle in `_ahead()` is held "with" it.
  - Concrete case: `flow_ids(["1","3","4"])` with `issue_2` COMPLETE outside the run. `issue_3` has `Depends on: 2` and `Conflicts with: 1`. `issue_4` has only `Conflicts with: 1`, so no edge to 2. A=`issue_1` writes a file into `issue_2`.
  - Result: `holds == {'3': 'held with issue_2', '4': 'held with issue_2', '2': 'named by issue_1'}`. The builder ran only for `['issue_1']`, so `issue_4` was never built. Its stderr line says `issue_4 held — it may depend on or `Conflicts with` issue_2`, which is false.
  - Control: with B in the run, the same unrelated `issue_4` is built and reaches COMPLETE.
  - This goes against the brief ("Partner edges come from the run's scheduled conflict map", and `waves.conflict_map` drops out-of-batch partners). It also goes against the patch's own `docs/04-do.md` text ("Each bundle the run scheduled to build on a held one, or beside a named one … is held with it").
  - Cell (j) has no unrelated bundle in wave 1, so it cannot catch this.
  - Fix: for a named key that was never on the schedule (`n not in self._edges`), treat its partner set as empty, not unknown. Keep `None` = unknown for a member whose brief did not read. Add an unrelated wave-1 bundle to (j) and assert it is built and published.
- NEEDS-HUMAN [impl] — **The `pdca flow` reporter still reads a held bundle's files and reports from them, after `flow_ids` returns.** `template/src/pdca_harness/cli.py:808-820` (`_report_entry`, called from `_report_single`, `cli.py:722`) opens `d / "SUMMARY.md"` for every result that reads `AWAITING_SIGNOFF`. That includes a held B, whose `results[B]` is, by design, the state read before the naming.
  - Concrete case: a single-id `pdca flow 7`, where 7 is a split seed with children `1` (PLANNED) and `2` (AWAITING_SIGNOFF). `issue_1`'s Do edits `issue_2/SUMMARY.md`.
  - Result: `holds == {'2': 'named by issue_1'}`, and `results['2'] == 'AWAITING_SIGNOFF'`. `cli._report_single` then records `('open', …/issue_2/SUMMARY.md)` and prints the planted text, `- [ ] FORGED BY issue_1 …`, as B's open sign-off item on stdout. The exit code stays 1.
  - The success criterion includes "reporting". The (Z) window ends at the return of `flow_ids`, so C4 cannot see this, and the reviewer had no cell to fail.
  - Fix: skip the §6 listing (and any file read) for an id that `holds` names with a Do-named, `not checked` or `held with` cause (the holds map is already passed to `_report_single`). Add a cell that arms the audit around `cli._report_single`.
- Note, not a NEEDS-HUMAN item: `template/src/pdca_harness/flow.py:1063` adds `_running(d) and` before `_advance_one` in the pooled beat sweep, with a #1127 comment. The review bar names a hold check at a beat-sweep call site as a finding. It is defensible as parity with the serial sweep (`flow.py:1008`). `_isolate` (`flow.py:68`) already stops the beat, and the guard mainly satisfies (m1)'s count of `_advance_one` calls. It belongs on build-notes' list of places the hold is consulted.
- Attempted to refute these and could not:
  - **Lanes losing the run context:** the only threads are at `flow.py:1073`, which copies the context, and the `progress.py` drain threads, which touch no bundle.
  - **Split re-levelling putting a held bundle back:** `remaining` is built from the pruned `wave_list` (`flow.py` `_adopt_split_children`).
  - **The fold reading B as an "owner":** the `integrate.py:684` owners go through `_published_ref` → the guarded `publish._publish_record`.
  - **Late-rewrite / unpushed causes overwriting the Do-named one:** `Run.report` runs after `_drive_and_act`'s `holds.update`, so the Do-named cause is written last.
  - **Exit code lowered through `results[A]`:** A's `_last` is read before its builder launches, and `_after_builder` runs directly in the `finally` (`leaves.py:7550`).
  - **Name clash in leaves.py:** the new module `hold` versus the local `_Hold` variables named `hold` in `run_do`. None of the new module uses (`leaves.py:1668`, `:7134`, `:10511`, `:10529`) is in a function with such a local.
  - **Claim files written into B:** drive claims live under `process_dir`, outside every bundle.
- Not raised: the base guards refuse every merge/none-mode publish while the run holds anything (`publish.py` `held_base_refusal`). That is the human's attempt-8 decision.
- Side effect to know about: my first local test run was made without `PYTHONDONTWRITEBYTECODE`, so it may have left gitignored `__pycache__/` directories under `$PDCA_TARGET/template/{src/pdca_harness,tests}`. They may also have existed before.

<!-- pdca:leaf-complete -->
