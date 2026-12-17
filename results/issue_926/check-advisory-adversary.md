# Adversarial review: issue_926 (no-pr hold), iteration 6

Paths are under `$PDCA_TARGET/template/`. The probes are in `probes/probe_nopr.py` in this sandbox. They subclass the bundle's own `NoPrHold` fixture: real `publish.publish`, a real push to the bare `origin`, and `gh` stubbed.

## Findings

- NEEDS-HUMAN [impl] — **The first-run (R1) hold line for an iterated bundle whose old PR is still open gives a step that fails and wipes the record's `pr_url`.** `src/pdca_harness/flow.py:2849-2850` returns only "this run accepted it, but no publish of it completed this run. Publish it with `pdca publish A`, then re-run." This is the brief's own named case: an iterated bundle whose rebuild is never published, seen on the run that accepted it.
  - **Probe P4.** A is published (PR /pull/100), then iterated and rebuilt, and its texts fail T4. `pdca flow A` exits 3 with the line above. Following that step, `pdca publish A` returns 1: `gh pr create` refuses a second PR from `fix/A-fix` into `main`. Publish then rewrites `publish.json` with `pr_url: ""` (`src/pdca_harness/publish.py:445-449`), so the old PR's URL is no longer on disk. The re-run is still held, now as "names no PR … put its URL in publish.json".
  - The digest-mismatch line (`flow.py:2883-2890`) and the empty-`pr_url` line already carry the "while that PR is open … put that PR's URL back" guidance. The R1 line does not, although at that point the record on disk names that PR's URL and branch.
  - This disproves the test module's claim at `tests/test_flow_no_pr_hold.py:22-27`: "The step a hold line gives is one that clears it … where a PR is open on the bundle's branch … it says to put that PR's URL in the record".
  - **Fix:** in the R1 branch, when the record has a non-empty on-target `pr_url`, add the same open-PR wording and name the URL, so it survives publish's overwrite. Add a test leg: iterate with the PR open and texts failing, then follow the line's step.
- NEEDS-HUMAN [impl] — **A `"no-pr"` hold can now name an id that is not in the results map, which makes the comment above the writer false.** The patch inserts `_no_pr_holds(holds, no_pr)` (`src/pdca_harness/flow.py:4475`, also `:4138` and `:4821`) directly under the comment "Keyed exactly as `results` is, so each held id is a key of the map returned beside it" (`flow.py:4468-4470`).
  - **Probe P2.** `pdca flow SP` is re-run with child K1 COMPLETE and on no PR. Exit is 3 and `holds={'K1': 'no-pr'}`. Stdout is only `COMPLETE\t…/results/issue_SP`, so K1 appears only on stderr.
  - The exit code is still right, because `cli._results_rc` (`cli.py:752-757`) does not need hold keys to be in `results`. But the machine output on stdout no longer names the bundle that set the exit code, which is the gap `_report_single`'s docstring (`cli.py:786-805`) exists to close.
  - **Fix:** at least correct the comment. Better, report the held child on stdout.
- NEEDS-HUMAN [human] — **A dry run still tells the operator to `rm -rf` accepted work that the files show is on no PR.** Under `--no-publish` or a stub publisher, `no_pr` is `None` (`src/pdca_harness/flow.py:4772`), so `_terminal_hint` (`flow.py:2720`) prints its `rm -rf` hint.
  - **Probe P1.** A's `gh pr create` failed, then `pdca flow A --no-publish` runs: exit 0, and stderr says "already complete — nothing to run. To redo it: rm -rf …/issue_A".
  - The brief's leg (i) rules that a dry run "reports no missing PRs", so exit 0 is what the brief asks for. But the check reads files only, so the hint could be dropped there without adding a hold. Whether to remove the hazard the Defect names on that path too is a scope call for a human.

## Attempted to refute, could not

- **The red→green proof.** The frozen `gate-logs/C4-verify.log` shows 22 of 32 tests red with the fix reverted. Each RED leg (a), (b), (b-Onto), (c), (d), (e), (f), (h) fails on its core assertion: rc `0 != 3`, a missing digest, or `rm -rf` printed. None fails on an import. I re-ran `tests.test_flow_no_pr_hold` on the patched tree: 32 tests OK. T3 shows 3061 tests OK.
- **The production path.** C5 passes. The fixture stubs only the build, the texts and `gh`. `publish.publish`, `flow_ids` and `cli._flow` are the real ones, and the asserts are strong: exact `holds`, exactly one hold line, `pdca publish <id>` in it, no `rm -rf`.
- **The per-run cache (`_NoPrCheck`).** The terminal filter and adoption check only terminal bundles, with `pushed=None`. The end-of-run check covers only bundles driven this run. Those sets are disjoint, so a cached answer is never reused under the other R1 rule.
- **The `_pr_base` refactor** (`publish.py:791-799`). The removed local `wave_stacked` had no other use in `publish()`, so publish's `--base` is unchanged.
- **Fail-closed reads.** Each of these is held, not reported clean: a record that is a JSON list, a non-string `pr_url`, an unreadable `patch.diff`, a brief or state read that raises. Nothing after the guarded block in `_no_pr` can raise.
- **One hold per bundle.** The `"unpushed"` hold is never doubled, because the end-of-run loop skips `held_unpushed` (`flow.py:4452-4455`). A late rewrite still overrides a hold.
- **Merge mode.** Merge's own retarget rewrites `rec["base"]` (`merge.py:861-864`), so a PR it merged stays on target.

<!-- pdca:leaf-complete -->
