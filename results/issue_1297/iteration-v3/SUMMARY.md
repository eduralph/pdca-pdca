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

Review #1297’s extension of unfinished-beat holds to bundle commands, dependency scans, and publish and merge base guards.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm merged and closed or rejected prior art for `flow.py`, `integrate.py`, `leaves.py`, `state.py`, and `unfinished.py` — the brief records the check for selected command paths, and the disposable target has only its base snapshot. See the prior-art entry in `brief.md`. |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the 64-test module produced 237 failures, including the named-batch refusal and both shared-base guards. `template/tests/test_unfinished_commands.py:462`, `template/tests/test_unfinished_commands.py:876` |
| C3 Change | PASS | The changed surfaces fit the approved scope for command intake, hold reporting, and host-step recovery. All regression tests are additive. `template/src/pdca_harness/flow.py:4093`, `docs/05-check.md:818` |
| C4 Verification (red→green) | PASS | The same 64-test module passed after restoring the patch, independently reproducing the frozen red and green results. `template/tests/test_unfinished_commands.py:315`, `gate-logs/C4-verify.log` |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Reject held prerequisites before reading integration candidates — a malformed held patch currently crashes `flow` before it can name the record and release procedure. `template/src/pdca_harness/integrate.py:1214`, `template/src/pdca_harness/flow.py:2456` |
| T1 Structure | PASS | Hold and settlement decisions are deterministic, with batched settlement using the existing record locks. The production-path scanner confirmed the new suite imports the driver it exercises. `template/src/pdca_harness/unfinished.py:1052`, `template/tests/test_unfinished_commands.py:45`, `gate-logs/C5-prod-path.log` |
| T2 Shape | FAIL | Add the exit-1 cases for named and late unfinished-beat holds to the shipped exit-status summaries so operators can interpret the result correctly. The local and frozen documentation checks passed. `template/PCDA/quality-cycle/03-cycle-automation.md:246`, `template/PCDA/quality-cycle/08-glossary.md:275`, `docs/08-command-reference.md:105`, `gate-logs/T2-docs.log`, `gate-logs/host-ci-docs.log` |
| T3 Runtime | PASS | All 315 tests in the adjacent publish, flow and merge suites passed locally. The frozen T3 log records 62 root tests passing and 4,722 driver tests run with five skips. `gate-logs/T3-suite.log` |
| T4 Contribution | N/A | Check deferred the contribution audit because the PR body is drafted later. Publish reruns the substantive audit. `gate-logs/T4-contribution.log` |
| T5 Judgment | NEEDS-HUMAN [impl] | Keep post-host records in the original bundle and bind T4 approval to the text actually checked — the probes found cross-bundle record writes and a successful push of a different commit message. `template/src/pdca_harness/unfinished.py:1204`, `template/src/pdca_harness/publish.py:1611` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether local manual release and the named-versus-discovered refusal behavior fit operator recovery, including when a host step already succeeded and its record must be recovered. `docs/05-check.md:820`, `docs/05-check.md:845` |

### Focused reproductions

- A stack-mode run with a held transitive prerequisite exited 1 with `UnicodeDecodeError` and left the dependent `PLANNED`. The held prerequisite’s non-UTF-8 patch was already present when integration enumerated candidates. The existing transitive regression uses decodable fixture content. `template/src/pdca_harness/integrate.py:218`, `template/src/pdca_harness/integrate.py:1214`, `template/tests/test_unfinished_commands.py:654`
- When the original bundle directory became a symlink during the simulated host step and there was no leftover record, both `publish` and `revert` returned 0 and wrote their results into the other bundle. Replacing the destination entry protects a symlink at the filename, while the parent directory still determines where the replacement lands. The suite skips the directory-replacement case without a leftover record. `template/src/pdca_harness/unfinished.py:1199`, `template/tests/test_unfinished_commands.py:1569`
- A local T4 row validated the commit subject `fix: reviewed variant`. The bundle subject returned to `fix: f` before the row exited, and `publish` returned 0 after pushing `fix: f`. Matching reads before and after the gate do not establish which text the gate read during its run. `template/src/pdca_harness/publish.py:1591`, `template/src/pdca_harness/publish.py:1610`

The complete T3 run is grounded in the frozen log. The disposable copy has no prior release tags for an update-compatibility rerun. The independent documentation run rendered 82 pages and found zero broken relative links or ADR index problems.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: #1297, iteration 3

**Verdict: the red→green proof holds, but I found two gaps in leg (e).** In both, a command fails on the host, and what it did to the record lets a row's later write pass as evidence. I reproduced both on the patched tree with the project's own killed-driver fixture (`_Commands._outlived`) and a stub `gh`.

## Findings

- NEEDS-HUMAN [impl] — **`publish` deletes the leftover record when `gh pr create` fails, and the re-run it then advises pushes the row's patch.** Location: `template/src/pdca_harness/publish.py:617`, through the second `_settle_all([d])` at `template/src/pdca_harness/unfinished.py:1171`.
  - **Steps:** bundle 7 is COMPLETE with its texts, and `pdca gates 7` was killed while its row still runs. `pdca publish 7` pushes, `gh pr create` exits 1, and `publish` exits 1 with "This is NOT done" and "re-run `pdca publish 7`". The record is already gone. The row then writes `patch.diff`.
  - **Result:** the bundle reads `COMPLETE`, not `HELD`. The advised re-run exits 0 and force-pushes the row's patch: `f` on `fix/7-hold` goes from `fixed` to `forged`.
  - **Control:** if the push itself fails, the record stays and the bundle reads `HELD`. `revert` also keeps its record when its push works and `gh pr create` fails.
  - **Why it counts:** (e) says that a `publish` that fails on the host leaves the record. The brief's "goes only once that step has worked" sets the earliest moment for removal, so keeping the record here does not break it.
  - **Possible fix:** when `pr_failed`, leave only `publish.json` out of the record and keep the rest.
  - **Test gap:** `test_so_does_one_that_the_host_refuses` (`template/tests/test_unfinished_commands.py:1120`) makes `publish` fail only at the push.

- NEEDS-HUMAN [human] — **A failed attempt stops the record from covering the files it wrote, so the next command acts on what a row plants there.** Location: `template/src/pdca_harness/merge.py:885` and `:946`, `template/src/pdca_harness/publish.py:111` and `:1948`, through `_without` at `template/src/pdca_harness/unfinished.py:642`.
  - **Merge mode:** the PR is unmarked. Attempt 1 marks it, and the host refuses `gh pr ready`. The row then plants a `publish.json` that names `pull/666`. The bundle reads `COMPLETE`, and attempt 2 runs `gh pr ready` and `gh pr merge` on `pull/666` and exits 0. (Stub host, `merge_requires = "required"`.)
  - **Control:** with a PR that was already marked, attempt 1 writes nothing, the same plant reads `HELD`, and attempt 2 asks the host for nothing.
  - **Publish:** the texts were drafted by `publish` and the push failed. The row then replaces both texts, and the next `pdca publish 7` opens the PR with the title "planted title". No T4 check was configured in this run; with one, a planted text only has to pass it.
  - **Why a human:** the last sign-off ruled "leave out of the record only what the driver itself writes there", and the code does that. ADR-0026 (`docs/design/adr/0026-an-unfinished-beat-holds-its-bundle.md:72`) says that such a change does not hold the bundle, but not that the next command then acts on it.
  - **Decision:** either accept this and state it in the ADR, or have the record keep a digest of what the driver wrote instead of dropping the name. The second changes what the record stores, which the brief put out of scope.

## Smaller points, not worth a round

- `template/src/pdca_harness/unfinished.py:1199`: with no leftover record, if the path of bundle 7 becomes a link to bundle 8 during the push, `publish` overwrites the `publish.json` of 8 and exits 0. The test skips this case on purpose (`template/tests/test_unfinished_commands.py:1571`). It needs something other than a dead beat to swap the directory.
- `template/src/pdca_harness/cleanup.py:651`: `pdca cleanup 7` on a held bundle exits 2 with only the login message when `gh` is not logged in. (a) asks for exit 1 and the hold line. Nothing is changed or closed.

## What I tried and could not refute

- **C4:** reproduced. Patched tree: 64 tests pass. Production code from the base commit with the new test file: 237 failures, 0 errors, and 58 of 64 tests fail. The six that stay green are controls or behaviour the base already had, such as `test_a_batch_goes_on_without_it_and_its_partners_are_driven`.
- **Could the tests pass for the wrong reason?** They start the real CLI in new processes and kill it with SIGKILL. I ran twelve mutants against the new test file, and it caught all twelve. They removed the judgement before a push, a PR close, a merge, an issue close and the first filed issue, and also hit the link-safe write, the end-of-run report, the base guards and the reads of held briefs.
- **A `Conflicts with` partner of a bundle held right after its push:** not built, whether the row forged the patch, emptied it, or changed the target in the brief.
- **CRLF texts:** the tracker link is still corrected, and body and title are sent as expected.

## On the gate record

- C5 only shows that the test file imports `pdca_harness`. The stronger evidence that it exercises production is the subprocess runs above.
- T4 is deferred in `check-gates.json`, so `overall: pass` says nothing yet about the PR texts.
- I did not re-run T3. Its log shows 4722 driver tests OK, 5 skipped.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue_1297 (every command respects an unfinished beat)

Lenses: correctness bugs the patch introduces, and reuse/simplification/efficiency. Line numbers are on the patched tree at `$PDCA_TARGET`. I checked the round-2 carry-forward items in the code, in merge mode, `unfinished.record_step`, the end-of-run line in `flow`, publish's texts that passed T4, and `waves._never_lands`, and found no correctness defect in them. Details:

- No finding: merge mode keeps the leftover record until the merge has worked. Each of its writes leaves only its own file out of the record: `template/src/pdca_harness/merge.py:836` for the stale remarks, `:885` for the mark, `:946` for the base, `:724` for the remarks. `may_act` (`:967`) and `settle(only=())` (`:1085`) judge the bundle again before the ready-mark and before the merge. `step_done` (`:1110`) removes the record only after `gh pr merge` succeeds. Moving `pub = integrate._published_ref(d)` up to `merge.py:840`, before the base is rewritten, changes nothing: for a non-`stacked` record `_published_ref` reads only `branch` (`integrate.py:268-277`), and a `stacked` record is refused before that point.
- No finding: `unfinished.record_step` (`template/src/pdca_harness/unfinished.py:1159`) writes through `_replace_entry` (`:1199`). That function creates a temporary file with `open(..., "x")` and then calls `os.replace`, so a planted link is replaced, not followed. A directory standing there, or a bundle that is gone, returns `UNWRITTEN` with the record's JSON in the line, not a traceback. `publish`, `revert` and `cli` turn `UNWRITTEN` into exit 1: `cli.py:511`, `revert.py:162` and `:185`, and `cli._signoff` at `cli.py:1732`.
- No finding: `publish` commits and sends the `Texts` captured by `_through_t4` (`publish.py:1604`), not the bundle's files. The commit message goes in through `-F -` on stdin (`publish.py:422` and `:526`, and `:733` for a stacked PR, via `_message`). The PR body goes through a temporary file (`publish.py:549-554`). `pr_cmd[:-1]` relies on `--body-file <path>` being the last argument. It is, as `pr_cmd` is built once at `publish.py:454-456` and never extended. `Texts` is a 2-tuple, so `_NO_TEXTS` is truthy. It therefore reaches the empty-commit-message refusal (`publish.py:285-290`), which comes after the not-COMPLETE, empty-patch and no-target guards. It is never mistaken for "not prevalidated".
- Efficiency (P3, advisory, no gate). `publish.held_base_refusal` (`template/src/pdca_harness/publish.py:1266`) calls `unfinished.under(cfg.bundle_root)` every time a base guard asks. That runs `unfinished.found()` on every active and archived bundle (`unfinished.py:1006-1016`), and `_batch_branch_producer` / `_branch_producer` ask once per bundle they check. Likewise, `hold.unheld` (`hold.py:591`) now judges every path, which includes all of `completed/issue_*` in `leaves._known_targets` (`leaves.py:1785`), where it was a plain pass-through outside a run before. This is correct and fails closed. If large archives make it slow, `under()` could run `found()` only for the bundles that `whose()` names in the record directory, plus one readability check of that directory. Not worth a round on its own.

Neither lens found anything else in this diff. Gate evidence is consistent with this reading: C4 red→green, T3 4722 tests OK, docs/host-CI clean, T4 deferred to publish as designed.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Confirm merged and closed or rejected prior art for `flow.py`, `integrate.py`, `leaves.py`, `state.py`, and `unfinished.py` — the brief records the check for selected command paths, and the disposable target has only its base snapshot. See the prior-art entry in `brief.md`.
- [ ] C5 Causal adequacy — Reject held prerequisites before reading integration candidates — a malformed held patch currently crashes `flow` before it can name the record and release procedure. `template/src/pdca_harness/integrate.py:1214`, `template/src/pdca_harness/flow.py:2456`
- [x] T5 Judgment — Keep post-host records in the original bundle and bind T4 approval to the text actually checked — the probes found cross-bundle record writes and a successful push of a different commit message. `template/src/pdca_harness/unfinished.py:1204`, `template/src/pdca_harness/publish.py:1611`
- [x] Validation — fitness-to-purpose — Decide whether local manual release and the named-versus-discovered refusal behavior fit operator recovery, including when a host step already succeeded and its record must be recovered. `docs/05-check.md:820`, `docs/05-check.md:845`
- [ ] **`publish` deletes the leftover record when `gh pr create` fails, and the re-run it then advises pushes the row's patch.** Location: `template/src/pdca_harness/publish.py:617`, through the second `_settle_all([d])` at `template/src/pdca_harness/unfinished.py:1171`.
- [x] **A failed attempt stops the record from covering the files it wrote, so the next command acts on what a row plants there.** Location: `template/src/pdca_harness/merge.py:885` and `:946`, `template/src/pdca_harness/publish.py:111` and `:1948`, through `_without` at `template/src/pdca_harness/unfinished.py:642`.
- [x] **After a step on the host, the bundle is held by the time the command writes its record, for every command except `publish` and `revert`.** (g) and the matching case ("`publish.json` or `revert.json` after that step … through one shared helper") cover only those two. Three other commands also take a step on the host and then write a record of it:
- [x] **`pdca record` is in neither scope nor out of scope.** It commits the bundles that `state` says are terminal-finished to the instance repo and, with `[records] mode = "pr"`, pushes and opens a PR (`record.py:1-15`, `cli.py:412-421`, `cli.py:507`). So it acts on the host because of a bundle's files, which is exactly what the invariant forbids. Yet the Defect line and (a) leave it out. The out-of-scope list covers only commands "that only read", and `record` is not one. `record.py` does appear in the Reuse list ("`record.py` … `waves.py`, `manual_test.py`"), so it is unclear whether Do must change it, and no criterion leg would catch Do skipping it. Add `record` to (a), with its no-ids form, or rule it out explicitly.
- [x] **No ids given, so the command scans every bundle: what happens to a held bundle it meets, and to the exit code?** `cleanup` defaults to "every issue_* bundle" (`cli.py:364-365`), and `record` to "every terminal-finished bundle" (`cli.py:417-419`). (a) settles only "a bundle the operator named makes the command exit non-zero". (b) sets the skip-with-the-line rule for bundles that were not named, but only for `flow`. (d) covers only the root scans in `leaves.py`. For a held bundle that a no-ids `cleanup`/`record` run meets, the brief does not say whether it is skipped with the line or silently, or whether the run exits 0 or non-zero. The same gap applies to report mode, which is what `cleanup` does by default (dry run): if the bundle was named, does report mode refuse with a non-zero exit or report it? Today, without this change, a sweep like this archives or records the held bundle unless Do extends (b)'s rule to it.
- [x] **A record whose driver is still alive (a `pdca gates` running in another process).** Every criterion leg uses a gate run "that was really killed (SIGKILL)". (e) and (f) split the record's states into "holds" and "holds nothing", and (f) has every command that writes "remove the record right before its first write". The brief never names the case where the record holds nothing yet because its driver is still running. If that case falls under (f), `publish`/`cleanup`/`split` would remove the record of a live run. The record's "judging" is put out of scope and left to #1294. But `dependency-state.json` shows 1294 as `PLANNED`, and nothing in the target tree at `02a45db` judges a record on disk (`hold.py:44-48`: "Outside a run every function here answers 'not held' and records nothing"). So nothing in the tree confirms that #1294 makes this distinction. Ask for one sentence, "a record whose driver is alive is never settled; the command refuses", and a test case for it, or confirm that #1294's brief owns it.
- [x] **Some commands that write to bundles are covered only by the umbrella line in the Defect.** `revalidate`, `try` and `init-issue` appear in the Defect and in (a)/(Cases). But (f), "each command that writes to the bundle", has no list of commands, so a test cannot check every member. In the tree, at least `publish`, `revert`, `split`, `cleanup`, `revalidate`, merge mode, `record` and the `init-issue`/CSV intake write to bundles. Give (f) the same list of commands as (a), plus `record` if it goes in, so "each" can be checked.
- [x] **The tracker thread was not available, so the problem statement could not be checked against it.** The sandbox holds only `brief.md` and `dependency-state.json`. There is no `notes.json` and no `sources/` directory (`ls sources` → "No such file or directory"). Nothing here backs the brief's claims: that the human settled things on 2026-12-26 ("Settled by the human, not to be reopened", "agreed with the human"), that #1287's "Done when" 3 and 4 say what the brief says, or that the reviewer of the second attempt saw `revert` print a false line. Before sign-off, a human should confirm these against the #1287 thread. I could not.
- [x] **The brief describes the defect as if its prerequisite has already landed, but that prerequisite is only PLANNED and none of it is on the target branch.** `dependency-state.json` gives `1294: {"exists": true, "state": "PLANNED"}`. The brief starts "Since the gate-run slice of #1287, a bundle whose driver died in an open window reads `HELD`". On `main` @ `02a45db` (the target), no on-disk record exists. `hold.py` holds only for the run (`hold.py:520-540`: `held`, `unheld` and `holding` all read `_RUN.get()`). The fixture the brief says to import, `template/tests/test_unfinished_gate_run.py`, does not exist, and neither does "how `pdca run` asks and settles after the gate-run slice", which the brief names as the peer to mirror. So the whole defect, and criteria (a) to (g), can only be stated against whatever form #1294 takes when it merges. Keep `Depends on: 1294` as a hard wait. Also, re-read the brief after #1294 lands so that "leave out what the earlier slices already brought" points at real code.
- [x] **The red-before-green claim was tested on a different tree from the base Do will build on.** Falsifiability says: "Tried at Plan: on #1287's second attempt with the command modules and `hold.unheld` put back to `4ce2f8c` … 16 failures". `4ce2f8c` is "pdca-integrate: issue_1129" (`git log -1 4ce2f8c`). It is not on `main`, and its PR (1291) is still open, as the brief itself says. The 16 failures come from v2's own record code plus v2's test file, not from `main` + #1294. There is no evidence that (a) to (d) and (f) fail on the real base. (g) has no failing test at all, only "the reviewer of that attempt saw `revert` print a false line". Yet the brief claims "(a) to (d), (f) and (g) fail without this change". Either show the red run again on `main` + #1294, or mark (g) as checked by a reviewer rather than by a test.
- [x] **The ordering is written in prose but not declared as a dependency.** The Ordering note says this bundle "is never built beside them and comes last" after the sign-off slice and the Do slice (it edits `flow.py` and `leaves.py` like they do). But 1295 and 1296 appear only under `Conflicts with`, and `Depends on` lists only 1294. Conflicts-with stops the bundles being built side by side, but it does not make this one go last. If 1295 or 1296 land after this bundle, the "leave out what the earlier slices already brought" reuse rule and the docs claim ("state what holds in the tree this is built on") are wrong. If "comes last" is binding, declare 1295 and 1296 under `Depends on` (or `Stacks on`).
- [x] **The scope is several changes under one name, and one item leaves the fix open-ended.** The scope covers:
- [x] **`status` and `waves` are in scope and out of scope at the same time, and the criterion never checks them.** Cases: "`status` and `waves` → `HELD` is shown, and nothing of the bundle's files is read for its flags". Out of scope: "`pdca size`, `doctor`, `queue` and other commands that only read". `status` and `waves` only read. No item (a) to (h) checks them, and they are not in the defect statement. Either drop them, or add them to the scope and add a criterion for them.
- [x] **The success criterion leaves open which commands it covers, so Check cannot tell when it is met.** (f) says "each command that writes to the bundle", and (e) says "each command of (a) that refuses, fails on the host or finds nothing to do". Neither lists the commands. The defect names `init-issue`, but no criterion except the general (f) checks it. The CSV intake, split children and re-plan ("whoever makes a bundle where a record is left") have no criterion. The reuse list also brings in modules the defect never names: `sources.py`, `record.py`, `waves.py`, `manual_test.py`. A reviewer cannot tell whether a command left out counts as "the way around the hold" (Ordering note) or as being out of scope. List the commands in (e) and (f).
- [x] **(b) does not pin the exit code, and `flow` already has a defined one for a hold.** `cli.py:740` defines `_RC_HELD = 3`, returned at `cli.py:812`, and `template/tests/test_flow_hold_exit_code.py` exists. (b) and the Cases line "A run that stopped at a bundle for its record → exits non-zero, whatever state the bundle reads" only say "non-zero". Say whether a record-held bundle should exit 1 (like the drive-claim refusal at `cli.py:656-665`) or `_RC_HELD`. Otherwise Do can pick either and still pass, and (h) "no existing assertion changes" will not catch a wrong choice.
- [x] **(h) may conflict with the new behaviour outside a run.** Today `hold.unheld` returns everything outside a run, and `held_base_refusal` returns "" outside a run. The docstring says so (`publish.py:1181-1183`: "or '': it holds none, or this is no flow run"). (d) reverses that. I found no test asserting the outside-a-run results directly (the only test hit is `test_integrate.py`). But the docstrings for `hold.py:528-534` and `publish.py:1177-1183`, and the #1127 wording in `held_base_refusal`'s message ("this run holds …"), describe the guard as tied to a run. The brief should say these docstrings and messages get reworded, and that this does not count as changing an assertion. Otherwise a reviewer will flag it as a drive-by change.
- [x] size backstop — this slice is behaving oversized: patch is 293 KB (threshold 125 KB); patch touches 30 files (threshold 25). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Keep the design and the slice whole, and keep all fixes of the last two rounds. This is a small round: only the items below, with a test for 1 and 2. 1. `publish`: when the push worked but `gh pr create` failed (`pr_failed`), keep the leftover record. Today `unfinished.record_step` (called at `publish.py:617`) removes it through its second `_settle_all([d])` (`unfinished.py:1171`), so a row that writes `patch.diff` afterwards does not hold the bundle, and the advised re-run force-pushes that patch. That breaks (e). Leave only `publish.json` out of the record and keep the rest; `publish.json` is still written, and the exit code stays 1. Test: a killed `pdca gates` whose row still runs, the push works, `gh pr create` fails, the record stays; then the row writes `patch.diff`, the bundle reads `HELD`, and a re-run of `publish` pushes nothing. `test_so_does_one_that_the_host_refuses` (`test_unfinished_commands.py:1120`) covers only a failed push. Also: where nothing changed since, the re-run goes on. 2. `integrate.build_bundle_base` (`integrate.py:1214`): ask whether a member is held before `_fold_candidates(members)` reads its files, so a held prerequisite whose `patch.diff` is not UTF-8 gives the line with the record and the release, not a `UnicodeDecodeError`. Keep the check after the read too, as a row can write in between. Check that no other read of a held member's patch on the way there (`_has_patch`, `integrate.py:218`) crashes `flow`. Test with a held transitive prerequisite and a non-UTF-8 patch in stack mode. 3. Docs: the flow exit-status summaries in `template/PCDA/quality-cycle/03-cycle-automation.md:246` and `template/PCDA/quality-cycle/08-glossary.md:275` must say that a run stopped by an unfinished beat's record, or with a bundle that reads `HELD` at its end, exits 1, not 3. `docs/08-command-reference.md` says it already. 4. ADR-0026 (`:72`): state the known limit that the next command acts on what stands in a file the driver wrote itself and left out of the record (`publish.json` after a failed merge attempt, the two texts after a failed publish). Accepted as is, not to be reopened: a text that changes during T4 and changes back before it ends; a bundle directory swapped for a link during a host step with no leftover record (#1289); the limit in 4 (a follow-up issue, as it changes the record's format); release by hand and the named-versus-discovered rule; prior art; the slice stays whole despite the size signal.
- By / date: Eduard Ralph / 2026-12-26

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 14 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up issue to file: after a failed attempt the leftover record no longer covers files the driver wrote itself (`publish.json` in merge mode, the two texts in `publish`), so the next command can act on what a surviving row plants there; fixing it means the record keeps a digest of what the driver wrote (a record format change, out of scope of #1297).
