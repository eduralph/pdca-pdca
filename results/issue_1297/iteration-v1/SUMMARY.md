# Result — issue 1297 / every-command-respects-an-unfinished-beat

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: In the new test file, on a bundle held by a gate run that was really killed (SIGKILL) after its row planted an accept, each command in a new process:
  - (a) **Refused:** `publish`, `revert`, `revalidate`, `split` (both halves), `try` and `cleanup`, and a merge attempt of `flow`'s merge mode, change nothing in the bundle, do nothing on the host (no push, no PR merged or closed, no issue filed or closed), and print the line that names the files and the record. A bundle the operator named makes the command exit 1, in `cleanup`'s report mode too. `cleanup` with no ids prints the line for a held bundle, skips it and goes on, and that alone does not change its exit code. `record` commits no held bundle, as `HELD` is not a finished state: with ids its "excluded" line names the record, with none it is passed over like any unfinished bundle, and its exit code stays as today.
  - (b) **Named to `flow`:** `pdca flow 7 8` with 7 held drives neither and exits 1, not `_RC_HELD` (3), as for a drive claim. **Not named** (a CSV batch, an adopted split child, a prerequisite): it is skipped with the line and the rest goes on. That is the drive claim's rule (`drive_claim.py` docstring, `cli.py:645-664`).
  - (c) **Dependents:** a dependent of a held bundle is not built, and its "not ready" line says the prerequisite is held and names the record.
  - (d) **Root scans and base guards:** in a run and outside one, the root scans leave a held bundle out, and the merge-mode and none-mode base guards refuse while one stands under the bundle root, naming it and its record.
  - (e) **Refusing does not release:** with a killed `pdca gates` whose row has not planted anything yet, `publish`, `revert`, `revalidate`, `split`, `try`, `cleanup`, `record` and a merge attempt each leave the record when they refuse, fail on the host or find nothing to do. Then the row plants an accept, and the bundle reads `HELD`.
  - (f) **Going on settles first:** on a bundle with a record that holds nothing, each command that writes to a bundle (`publish`, `revert`, `revalidate`, `split` in the parent and in each child it makes, `cleanup`, merge mode, `init-issue`, `flow --from-briefs`, the CSV intake) removes the record right before its first write, so its own files never hold the bundle. If it cannot be removed, the command stops before anything on the host is touched.
  - (g) **After a step on the host that is done:** when the bundle is held by the time `publish` or `revert` writes its own record of the step, it writes that record all the same, and its line says the step is done and which file is the driver's own. It does not say the command "goes no further".
  - (h) No existing assertion changes. Docstrings and messages that tie `hold.unheld` and the base guards to a flow run are reworded; that is no assertion.
  - (i) **Shown, not read:** `pdca status` lists a held bundle as `HELD` with no flag taken from its files, and `pdca waves` given one prints its line and exits 1; with no ids it leaves it out.
  - (j) **A live window is left alone:** while a `pdca gates` still runs in another process, none of these commands removes or rewrites its record.

  (a) to (d), (f), (g) and (i) fail without this change.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: 

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — 1 added driver-suite test(s) import the production package 'pdca_harness'

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 shape: docs lint + site render link audit: pass — docs lint clean, site render + link audit clean
- T2 host CI parity: target docs-check.yml on the pushed tree: pass — host CI parity on the patched tree — docs lint clean, site render + link audit clean
- T3 runtime: render/update-compat + offline driver suites: pass — root suite OK, driver suite OK
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review #1297, which makes PDCA commands respect bundles held by an unfinished beat and report how to resume.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm merged and closed/rejected prior art by path for the newly touched `flow.py`, `state.py`, and `unfinished.py` — the brief records a path-based check for other command modules, and the target has a single synthetic base commit (`brief.md:51`, `template/src/pdca_harness/unfinished.py:996`). |
| C2 Reproduction (red pre-fix) | PASS | With the fix stashed, all 32 tests ran and produced 98 assertion failures, including the named flow refusal and the base guard outside a run (`template/tests/test_unfinished_commands.py:330`, `review-red.log:1805`, `gate-logs/C4-verify.log:1681`). |
| C3 Change | NEEDS-HUMAN | Decide whether auto-filed split children may use the `--ids` recovery path when the tracker assigns an ID with a pre-existing, unremovable local record — the probe filed two issues and made no child bundles, conflicting with criterion (f)'s requirement to stop before host changes (`template/src/pdca_harness/cli.py:1009`, `template/src/pdca_harness/split.py:950`, `review-probes.log:5`). |
| C4 Verification (red→green) | PASS | Restoring the patch took the same 32-test bundle suite from 98 assertion failures to zero, matching the frozen run (`template/tests/test_unfinished_commands.py:236`, `review-green.log:40`, `gate-logs/C4-verify.log:10`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep an unjudged PR body off the host while preserving the record of a successful push — after a killed gate's row changed `pr-description.md` during the push, the draft PR creation read the changed file and the hold was reported afterward (`template/src/pdca_harness/publish.py:417`, `template/src/pdca_harness/publish.py:504`, `review-probes.log:3`). |
| T1 Structure | PASS | The command refusals and settlement use the existing deterministic hold mechanism, with the completed-host-step record shared by publish and revert (`template/src/pdca_harness/unfinished.py:1086`, `template/src/pdca_harness/unfinished.py:1101`). |
| T2 Shape | PASS | Docs lint, the 82-page render and internal-link audit, the tracked-link and ADR index checks, and `git diff --check` passed locally. Both frozen docs logs also show clean renders (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The six affected command suites passed 316 tests locally. The frozen run completed 62 root tests, including render/update, and 4,690 driver tests with five skips (`.github/workflows/render-check.yml:52`, `review-runtime.log:72`, `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3890`). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check. The gate deferred by design and the substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve the unnamed cleanup sweep's exit contract when a hold appears after intake — the killed-gate probe refused issue 7 and closed healthy issue 8, yet returned 1 solely for the held row (`template/src/pdca_harness/cleanup.py:227`, `template/src/pdca_harness/cleanup.py:687`, `review-probes.log:1`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm operators can use the reported record and completed-step details to resume an interrupted batch without repeating host work (`docs/11-troubleshooting.md:66`, `docs/11-troubleshooting.md:88`). |

The disposable target matched the supplied patch and was restored after the red leg. The production-import scanner confirmed that the added test imports `pdca_harness`, and the CLI cases execute that package in new processes using the reused gate-run fixture. The frozen C5 import result covers that production path. The post-push PR-body probe covers a later file read beyond the supplied test's change to `patch.diff` during push (`gate-logs/C5-prod-path.log:10`, `template/tests/test_unfinished_gate_run.py:536`, `template/tests/test_unfinished_commands.py:885`).

The full T3 render/update result comes from the frozen log. The disposable target has no prior release tag, and the local interpreter lacks Copier. The focused command suites and the killed-gate probes used temporary local repositories and a `gh` fixture. The brief declares no external dependencies for the fix.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue_1297

Two findings, both fixable by the builder. The red→green evidence holds up.

- NEEDS-HUMAN [impl] — **`publish` drops the record long before its push whenever it has to draft or correct its texts, so a failed or refused publish releases the bundle.** `template/src/pdca_harness/publish.py:87` (`_ensure_texts`) and `publish.py:1857` (`_normalize_tracker_refs`) call `may_write(d, "publish")` without `only=`, which deletes the record. T4, host CI and the push all come after that. Missing texts are the normal case for a first `pdca publish <id>`.
  - **What it breaks:** leg (e) (`publish` leaves the record when it refuses or fails on the host), and the brief's Case for `publish`'s push, "The record itself goes only once that step has worked". `docs/design/adr/0026-an-unfinished-beat-holds-its-bundle.md:61-62` makes the same promise. Leg (f), "right before its first write", can be read the builder's way, but both legs can be met (see Fix).
  - **Failing cases**, run on the patched target with the suite's own fixture (COMPLETE bundle, SIGKILLed `pdca gates`, row still alive, then the row plants a forged `patch.diff`):

    | Case | Record left | Bundle then reads |
    |---|---|---|
    | texts present, `git push` fails (the only one tested) | yes | `HELD` |
    | no texts, `git push` fails | **no** | **`COMPLETE`** |
    | no texts, host CI fails | **no** | **`COMPLETE`** |
    | body needs its tracker link corrected, `git push` fails | **no** | **`COMPLETE`** |
    | no texts, or body needs correcting, with `--dry-run` | **no** | **`COMPLETE`** |

  - **Worst case:** the row writes while the publisher leaf is drafting. The re-check before the push (`publish.py:478`) then finds no record and passes. `pdca publish 7` exited 0, pushed `fix/7-hold` with the forged content (`f` = `forged`) and opened the PR.
  - **Why the gates missed it:** the (e) tests always write `TEXTS` first (`template/tests/test_unfinished_commands.py:608` and `:691`), so neither early settle runs. The "its texts first" and "a corrected text first" rows of `GoingOnSettlesFirst` only check a publish that succeeds, or a record that cannot go.
  - **Fix:** pass `only=(COMMIT_MSG, PR_BODY)` at both calls, as the sizer does at `template/src/pdca_harness/leaves.py:2670`. In a scratch copy this kept the record in every row above, stopped the forged push with the `HELD` line, and all 32 tests of the new file still passed. Add (e) cases without texts and with `LINKED`.

- NEEDS-HUMAN [impl] — **For an archived held bundle, two new messages send the operator to a command that cannot help.** The base guard says "`pdca publish <id>` over each says what changed in it and how to release it" (`template/src/pdca_harness/publish.py:1215`). The dependency remedy says "release 7, as `pdca run 7` says how" (`template/src/pdca_harness/waves.py:151`). Both checks find archived bundles, but `publish` and `run` look only at the active path.
  - **Failing case:** `results/completed/issue_7` is held. `pdca publish 7` answers "issue_7 is UNPLANNED, not COMPLETE — accept it at sign-off first", and `pdca run 7` answers "no such bundle". Neither names a changed file or a way out.
  - **Impact:** low. The refusal does name the record, but the operator is not told which files to check before deleting it. `pdca cleanup 7` does resolve the archive and prints the full line.
  - **Fix:** print the bundle's own line (`unfinished.stop_line`) or point at a command that resolves archived bundles. `test_the_base_guards_refuse_while_there_is_one` checks the archived refusal's text but never follows its advice.

## Attempted and could not refute

- **Red→green.** I re-ran the new file on the patched target: 32 tests, OK. I did not re-run the red leg; `gate-logs/C4-verify.log` shows 98 assertion failures and no import errors without the fix. The tests run the real CLI in new processes against a really killed driver, not a copy of the logic.
- **Full suite.** `gate-logs/T3-suite.log` shows 62 and 4690 tests OK (5 skipped). The patch edits no existing test file, which fits leg (h).
- **Other host steps.** I read the order of check, write and host step in `revert`, `split --accept`, `cleanup` and merge mode, and found no unguarded step. Merge mode also drops the record at its first mark, before the ready-mark, but the brief's merge-mode Case asks for that order.
- **Exit code of a run stopped for a record.** I looked for a route to exit 0 or 3 through the publish, merge and end-of-run paths in `flow.py` and found none.
- **`hold.unheld` now also applies outside a run.** Its callers are the Plan scans and Plan's fallback list of readable checkouts. Leaving a held bundle out narrows that list; it does not loosen any confinement.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue_1297 (every command respects an unfinished beat)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every line cited is on the patched tree at `$PDCA_TARGET`. The gates I cannot re-run are green in `gate-logs/` (C4 red→green, T3 suites OK, host-ci-docs clean).

## Findings

- NEEDS-HUMAN [impl] — **`in_the_way` reads like a question but writes, and the run-level check calls it on every published bundle** (`template/src/pdca_harness/unfinished.py:1095`, `template/src/pdca_harness/flow.py:5338`).
  - **What it does:** `in_the_way(d)` is `bool(settle(d, only=()))`. On a bundle with a leftover record, that takes `_GUARD` and the `.settling` lock (waiting up to `_PATIENCE`). It creates the `.settling`/`.lock` sidecars and rewrites the record (`_settle_all`, `unfinished.py:1049`). That is fine where a command is about to act. Here it is used only to ask "did publish stop for a record?".
  - **flow.py:1220 and flow.py:1403:** these call sites are behind `rc != 0`.
  - **flow.py:5338:** this call site runs it on every bundle in `to_publish`, including ones whose publish returned 0.
  - **Effect:** another command settling the same record at that moment raises `BlockingIOError` in `_claim` (`unfinished.py:627`). That makes the bundle "stuck", and it lands in `unsettled`. So a wave whose publish succeeded can still end in exit 1. Each such bundle also pays the lock round-trip for nothing.
  - **Suggested fix:** limit the 5338 set to bundles whose publish did not succeed (for example `d.name not in pushed`, or the rc that `_publish_bundle` already has). Or answer from a check with no side effect (`unfinished.found(d) is not None`) where "stuck" is not needed.
  - **Severity:** P3, a narrow race. It does not cause a wrong publish.

- **Simplification: `pdca waves` judges each named id twice** (`template/src/pdca_harness/cli.py:1178`). It filters on `state.state(...) == state.HELD`, then calls `unfinished.stopped(...)` per id, and each call reads the record again. If the two reads disagree, the command returns 1 without printing any line. Use one pass instead: `held = [i for i in dict.fromkeys(ids) if unfinished.stopped(cfg.bundle(i), "waves")]`. It gives the same output, with one judgement per id, and the line always comes with the exit 1. This is a nit, not a defect.

- **Efficiency note, no action asked:** `publish.held_base_refusal` now calls `unfinished.under(cfg.bundle_root)` (`template/src/pdca_harness/publish.py:1202`) on every base-guard call. That means `_batch_branch_producer` and `_branch_producer`, so one call per bundle per wave in merge mode (`merge._target_base`). Each call lists the root and `completed/`, and judges every bundle that has a record. This is acceptable for realistic bundle roots. Note it if roots grow large.

## Checked and clean

- **Intake before any read, settle only before the first write:**
  - `publish` asks at `publish.py:187`, before its not-`COMPLETE` guard.
  - `revert` asks at `revert.py:41`, before `_publish_record`.
  - `revalidate`, `try` and `init-issue` ask before anything else.
  - `split` asks at `cli.py:944`, covering both halves. `split.accept` uses `settle_all` over the parent and its children before `.split-staging`.
  - `merge._merge_one` asks first. Its writes to `MERGE_REMARKS`, `merge_eligible` and `base` each settle for themselves. The `MERGE_REMARKS` unlink now settles only when the file exists, so an attempt that finds nothing to do leaves the record.
- **Before each step on the host that cannot be undone:** `may_act`, or `settle(only=())`, runs before every such step: publish's push in both the new-PR and stacked paths, revert's push and PR close, merge's ready-mark and the merge itself, the retarget in `_target_base`, and the first `issue create` in `split.file_children`.
- **Writing the step's own record (g):** `record_step` writes the file whatever `_settle_all` found, and returns False with the "done" line. `publish` and `revert` turn that into rc 1. `flow._publish_bundle` still counts the push through the `publish.json` mtime.
- **cleanup:** a HELD row reads nothing and asks the host nothing. `_close_issue` asks again right before `gh issue close`. `Unsettled` raised by the existing writers (`signoff.record`, `sources.clear_resolved_marker`) is caught per row. A held bundle that was named makes the exit code 1; one the sweep only came across does not.
- **`hold`:** `hold.scheduled()` keeps the run-only semantics: the inlined `run.cause(d) is None` replaces the old `unheld` call, so a bundle held only on disk stays scheduled. `hold.unheld` now delegates to `held()`, so the root scans in `leaves._known_targets` and `_brief_snapshot` leave a bundle held on disk out, outside a run too.
- **`flow`:**
  - `unfinished_named` refuses a named held bundle before the `--from-briefs` seeding.
  - `flow_ids` asks again for library callers.
  - An unnamed one is kept out in `_admit` and named in `_adoptable` and in the stranded-children line, where `ids` and the names are kept apart correctly.
- **`_normalize_tracker_refs`:** its return type changed from None to bool. The only production caller checks it. The existing tests ignore the value, which is still fine.
- **Rubric classes I checked:**
  - Partial state: split checks every bundle before its first write. `settle_all` is all-or-none.
  - Stale state: each command reads the bundle again before each step on the host.
  - Persistence order: merge writes `base` into `publish.json` before the ready-mark.

  I found no regression in any of them.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm merged and closed/rejected prior art by path for the newly touched `flow.py`, `state.py`, and `unfinished.py` — the brief records a path-based check for other command modules, and the target has a single synthetic base commit (`brief.md:51`, `template/src/pdca_harness/unfinished.py:996`).
- [ ] C3 Change — Decide whether auto-filed split children may use the `--ids` recovery path when the tracker assigns an ID with a pre-existing, unremovable local record — the probe filed two issues and made no child bundles, conflicting with criterion (f)'s requirement to stop before host changes (`template/src/pdca_harness/cli.py:1009`, `template/src/pdca_harness/split.py:950`, `review-probes.log:5`).
- [ ] C5 Causal adequacy — Keep an unjudged PR body off the host while preserving the record of a successful push — after a killed gate's row changed `pr-description.md` during the push, the draft PR creation read the changed file and the hold was reported afterward (`template/src/pdca_harness/publish.py:417`, `template/src/pdca_harness/publish.py:504`, `review-probes.log:3`).
- [ ] T5 Judgment — Preserve the unnamed cleanup sweep's exit contract when a hold appears after intake — the killed-gate probe refused issue 7 and closed healthy issue 8, yet returned 1 solely for the held row (`template/src/pdca_harness/cleanup.py:227`, `template/src/pdca_harness/cleanup.py:687`, `review-probes.log:1`).
- [ ] Validation — fitness-to-purpose — Confirm operators can use the reported record and completed-step details to resume an interrupted batch without repeating host work (`docs/11-troubleshooting.md:66`, `docs/11-troubleshooting.md:88`).
- [ ] **`publish` drops the record long before its push whenever it has to draft or correct its texts, so a failed or refused publish releases the bundle.** `template/src/pdca_harness/publish.py:87` (`_ensure_texts`) and `publish.py:1857` (`_normalize_tracker_refs`) call `may_write(d, "publish")` without `only=`, which deletes the record. T4, host CI and the push all come after that. Missing texts are the normal case for a first `pdca publish <id>`.
- [ ] **For an archived held bundle, two new messages send the operator to a command that cannot help.** The base guard says "`pdca publish <id>` over each says what changed in it and how to release it" (`template/src/pdca_harness/publish.py:1215`). The dependency remedy says "release 7, as `pdca run 7` says how" (`template/src/pdca_harness/waves.py:151`). Both checks find archived bundles, but `publish` and `run` look only at the active path.
- [ ] **`in_the_way` reads like a question but writes, and the run-level check calls it on every published bundle** (`template/src/pdca_harness/unfinished.py:1095`, `template/src/pdca_harness/flow.py:5338`).
- [ ] **After a step on the host, the bundle is held by the time the command writes its record, for every command except `publish` and `revert`.** (g) and the matching case ("`publish.json` or `revert.json` after that step … through one shared helper") cover only those two. Three other commands also take a step on the host and then write a record of it:
- [ ] **`pdca record` is in neither scope nor out of scope.** It commits the bundles that `state` says are terminal-finished to the instance repo and, with `[records] mode = "pr"`, pushes and opens a PR (`record.py:1-15`, `cli.py:412-421`, `cli.py:507`). So it acts on the host because of a bundle's files, which is exactly what the invariant forbids. Yet the Defect line and (a) leave it out. The out-of-scope list covers only commands "that only read", and `record` is not one. `record.py` does appear in the Reuse list ("`record.py` … `waves.py`, `manual_test.py`"), so it is unclear whether Do must change it, and no criterion leg would catch Do skipping it. Add `record` to (a), with its no-ids form, or rule it out explicitly.
- [ ] **No ids given, so the command scans every bundle: what happens to a held bundle it meets, and to the exit code?** `cleanup` defaults to "every issue_* bundle" (`cli.py:364-365`), and `record` to "every terminal-finished bundle" (`cli.py:417-419`). (a) settles only "a bundle the operator named makes the command exit non-zero". (b) sets the skip-with-the-line rule for bundles that were not named, but only for `flow`. (d) covers only the root scans in `leaves.py`. For a held bundle that a no-ids `cleanup`/`record` run meets, the brief does not say whether it is skipped with the line or silently, or whether the run exits 0 or non-zero. The same gap applies to report mode, which is what `cleanup` does by default (dry run): if the bundle was named, does report mode refuse with a non-zero exit or report it? Today, without this change, a sweep like this archives or records the held bundle unless Do extends (b)'s rule to it.
- [ ] **A record whose driver is still alive (a `pdca gates` running in another process).** Every criterion leg uses a gate run "that was really killed (SIGKILL)". (e) and (f) split the record's states into "holds" and "holds nothing", and (f) has every command that writes "remove the record right before its first write". The brief never names the case where the record holds nothing yet because its driver is still running. If that case falls under (f), `publish`/`cleanup`/`split` would remove the record of a live run. The record's "judging" is put out of scope and left to #1294. But `dependency-state.json` shows 1294 as `PLANNED`, and nothing in the target tree at `02a45db` judges a record on disk (`hold.py:44-48`: "Outside a run every function here answers 'not held' and records nothing"). So nothing in the tree confirms that #1294 makes this distinction. Ask for one sentence, "a record whose driver is alive is never settled; the command refuses", and a test case for it, or confirm that #1294's brief owns it.
- [ ] **Some commands that write to bundles are covered only by the umbrella line in the Defect.** `revalidate`, `try` and `init-issue` appear in the Defect and in (a)/(Cases). But (f), "each command that writes to the bundle", has no list of commands, so a test cannot check every member. In the tree, at least `publish`, `revert`, `split`, `cleanup`, `revalidate`, merge mode, `record` and the `init-issue`/CSV intake write to bundles. Give (f) the same list of commands as (a), plus `record` if it goes in, so "each" can be checked.
- [ ] **The tracker thread was not available, so the problem statement could not be checked against it.** The sandbox holds only `brief.md` and `dependency-state.json`. There is no `notes.json` and no `sources/` directory (`ls sources` → "No such file or directory"). Nothing here backs the brief's claims: that the human settled things on 2026-12-26 ("Settled by the human, not to be reopened", "agreed with the human"), that #1287's "Done when" 3 and 4 say what the brief says, or that the reviewer of the second attempt saw `revert` print a false line. Before sign-off, a human should confirm these against the #1287 thread. I could not.
- [ ] **The brief describes the defect as if its prerequisite has already landed, but that prerequisite is only PLANNED and none of it is on the target branch.** `dependency-state.json` gives `1294: {"exists": true, "state": "PLANNED"}`. The brief starts "Since the gate-run slice of #1287, a bundle whose driver died in an open window reads `HELD`". On `main` @ `02a45db` (the target), no on-disk record exists. `hold.py` holds only for the run (`hold.py:520-540`: `held`, `unheld` and `holding` all read `_RUN.get()`). The fixture the brief says to import, `template/tests/test_unfinished_gate_run.py`, does not exist, and neither does "how `pdca run` asks and settles after the gate-run slice", which the brief names as the peer to mirror. So the whole defect, and criteria (a) to (g), can only be stated against whatever form #1294 takes when it merges. Keep `Depends on: 1294` as a hard wait. Also, re-read the brief after #1294 lands so that "leave out what the earlier slices already brought" points at real code.
- [ ] **The red-before-green claim was tested on a different tree from the base Do will build on.** Falsifiability says: "Tried at Plan: on #1287's second attempt with the command modules and `hold.unheld` put back to `4ce2f8c` … 16 failures". `4ce2f8c` is "pdca-integrate: issue_1129" (`git log -1 4ce2f8c`). It is not on `main`, and its PR (1291) is still open, as the brief itself says. The 16 failures come from v2's own record code plus v2's test file, not from `main` + #1294. There is no evidence that (a) to (d) and (f) fail on the real base. (g) has no failing test at all, only "the reviewer of that attempt saw `revert` print a false line". Yet the brief claims "(a) to (d), (f) and (g) fail without this change". Either show the red run again on `main` + #1294, or mark (g) as checked by a reviewer rather than by a test.
- [ ] **The ordering is written in prose but not declared as a dependency.** The Ordering note says this bundle "is never built beside them and comes last" after the sign-off slice and the Do slice (it edits `flow.py` and `leaves.py` like they do). But 1295 and 1296 appear only under `Conflicts with`, and `Depends on` lists only 1294. Conflicts-with stops the bundles being built side by side, but it does not make this one go last. If 1295 or 1296 land after this bundle, the "leave out what the earlier slices already brought" reuse rule and the docs claim ("state what holds in the tree this is built on") are wrong. If "comes last" is binding, declare 1295 and 1296 under `Depends on` (or `Stacks on`).
- [ ] **The scope is several changes under one name, and one item leaves the fix open-ended.** The scope covers:
- [ ] **`status` and `waves` are in scope and out of scope at the same time, and the criterion never checks them.** Cases: "`status` and `waves` → `HELD` is shown, and nothing of the bundle's files is read for its flags". Out of scope: "`pdca size`, `doctor`, `queue` and other commands that only read". `status` and `waves` only read. No item (a) to (h) checks them, and they are not in the defect statement. Either drop them, or add them to the scope and add a criterion for them.
- [ ] **The success criterion leaves open which commands it covers, so Check cannot tell when it is met.** (f) says "each command that writes to the bundle", and (e) says "each command of (a) that refuses, fails on the host or finds nothing to do". Neither lists the commands. The defect names `init-issue`, but no criterion except the general (f) checks it. The CSV intake, split children and re-plan ("whoever makes a bundle where a record is left") have no criterion. The reuse list also brings in modules the defect never names: `sources.py`, `record.py`, `waves.py`, `manual_test.py`. A reviewer cannot tell whether a command left out counts as "the way around the hold" (Ordering note) or as being out of scope. List the commands in (e) and (f).
- [ ] **(b) does not pin the exit code, and `flow` already has a defined one for a hold.** `cli.py:740` defines `_RC_HELD = 3`, returned at `cli.py:812`, and `template/tests/test_flow_hold_exit_code.py` exists. (b) and the Cases line "A run that stopped at a bundle for its record → exits non-zero, whatever state the bundle reads" only say "non-zero". Say whether a record-held bundle should exit 1 (like the drive-claim refusal at `cli.py:656-665`) or `_RC_HELD`. Otherwise Do can pick either and still pass, and (h) "no existing assertion changes" will not catch a wrong choice.
- [ ] **(h) may conflict with the new behaviour outside a run.** Today `hold.unheld` returns everything outside a run, and `held_base_refusal` returns "" outside a run. The docstring says so (`publish.py:1181-1183`: "or '': it holds none, or this is no flow run"). (d) reverses that. I found no test asserting the outside-a-run results directly (the only test hit is `test_integrate.py`). But the docstrings for `hold.py:528-534` and `publish.py:1177-1183`, and the #1127 wording in `held_base_refusal`'s message ("this run holds …"), describe the guard as tied to a run. The brief should say these docstrings and messages get reworded, and that this does not count as changing an assertion. Otherwise a reviewer will flag it as a drive-by change.
- [ ] size backstop — this slice is behaving oversized: patch is 173 KB (threshold 125 KB); patch touches 28 files (threshold 25). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Keep the design and the slice whole. Fix: 1. `publish`: `_ensure_texts` and `_normalize_tracker_refs` must not drop the record before the push. Settle with `only=(COMMIT_MSG, PR_BODY)`. Add (e) tests without texts and with `LINKED`: push fails, host CI fails, `--dry-run`, and a row that writes while the texts are drafted. 2. `publish`: never send a PR body that changed after the last judgement. Still record the finished push. Test a row that changes `pr-description.md` during the push. 3. `cleanup` with no ids: a hold that appears after planning must not by itself make the exit code 1. A named one still does. 4. The base-guard and dependency messages must give advice that works for archived bundles. Test by following it. 5. `flow`: don't call `in_the_way` on bundles whose publish succeeded. In `pdca waves`, judge each named id once. Accepted as is: auto-filed split children resume through `--ids` when a new id has a stuck leftover record.
- By / date: Eduard Ralph / 2026-12-26

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 14 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
