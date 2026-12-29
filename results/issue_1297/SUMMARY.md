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

Make PDCA commands respect unfinished-beat holds, explain refusals, and preserve recovery after a host action completes.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines which commands refuse, how named and discovered holds differ, and when a command can settle a record. A real SIGKILL, local Git, and the scripted tracker make those outcomes testable with no external service dependency. `brief.md:5`, `brief.md:27`, `brief.md:48`. |
| C2 Reproduction (red pre-fix) | PASS | The SIGKILL fixture reached production command paths on the stashed base. Publish omitted the record-specific refusal and flow omitted the held prerequisite from its explanation, both on assertions. `template/tests/test_unfinished_commands.py:323`, `template/tests/test_unfinished_commands.py:507`, `reviewer-red.log:5197`. |
| C3 Change | PASS | The carry-forward changes address retry safety after a push without a PR and base planning with a held transitive prerequisite. The tests exercise both through the CLI. `template/tests/test_unfinished_commands.py:1409`, `template/tests/test_unfinished_commands.py:720`. |
| C4 Verification (red→green) | PASS | I stashed the patch and ran all 73 cases against the base, which exited 1 with 279 assertion failures. I restored the patch and reran the same 73 cases, which exited 0. The frozen gate recorded the same outcomes. `reviewer-red.log:5197`, `reviewer-green.log:3`, `gate-logs/C4-verify.log:5216`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | A late-held bundle can still add a scheduling conflict through its readable brief and stop an independent build. In the SIGKILL comparison, issue 10 reached Do with a note-only edit to issue 7, and stayed `PLANNED` when the held brief added `Conflicts with: 10`. `template/src/pdca_harness/waves.py:359`, `template/src/pdca_harness/flow.py:1616`, `reviewer-late-hold.log:38`. |
| T1 Structure | PASS | The driver makes the refusal decisions before the ready-mark and again before merge, keeping host decisions in deterministic code. `template/src/pdca_harness/merge.py:967`, `template/src/pdca_harness/merge.py:1082`. |
| T2 Shape | PASS | The updated recovery guide passed local lint, an 82-page render and internal-link audit, and the source-link and ADR checks. The two frozen docs gates also show successful lint and render audits. `docs/05-check.md:819`, `reviewer-docs.log:1`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`. |
| T3 Runtime | PASS | The local rerun passed 314 adjacent driver tests, 13 workflow and guard tests, and a Copier render smoke test. The frozen suite shows 62 root tests passed and 4,731 driver tests ran successfully with five skips. `reviewer-runtime.log:69`, `reviewer-render.log:4`, `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3896`. |
| T4 Contribution | N/A | The contribution text is drafted after Check. The gate deferred by design and runs the substantive audit at publish. `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | PASS | Recovery after a completed host action still has a durable result or the JSON needed to reconstruct it when the bundle cannot store it. The tests cover the unwritable record cases for publish and revert. `template/src/pdca_harness/unfinished.py:1189`, `template/tests/test_unfinished_commands.py:1758`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that the completed-step message and release instructions give operators enough information to resume a partial publish or revert without repeating a completed host action. `docs/05-check.md:846`. |

The production-path scan confirmed that the added test imports and runs the target CLI. The full release-update suite evidence comes from the frozen T3 run. This disposable checkout has no release tags. `reviewer-production.log:1`, `gate-logs/C5-prod-path.log:10`, `gate-logs/T3-suite.log:94`.

The brief records the prior-art search by affected file path across merged history and closed-unmerged work. The previous sign-off settled that review. The disposable checkout has one commit and no remote, so the review relies on those recorded results for history. `brief.md:51`, `brief.md:98`.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue #1297, iteration 4

**Result: the fix is not refuted.** This round's two code fixes hold. One gap next to fix 1 needs a ruling. It is not a regression, and it does not break the letter of the brief.

## For the human

- NEEDS-HUMAN [human] — `template/src/pdca_harness/publish.py:620` (`again=pr_failed`): `pdca publish --no-pr` still ends in the forged push that this round closes for a failed `gh pr create`.
  - **Reproduced** with the test file's own fixture. A `pdca gates` is killed while its row still runs. `pdca publish 7 --no-pr` pushes, exits 0 and removes the record. The row then writes `patch.diff`, and the bundle still reads `COMPLETE`. `pdca flow 7` exits 3 and advises "Publish it with `pdca publish 7`". That command exits 0 and force-pushes the row's patch: `f` on `origin/fix/7-hold` goes from `fixed` to `forged`, and a PR is opened.
  - **Controls:** if the row writes nothing, the re-run pushes `fixed`. If `gh pr create` fails instead, the record stays, the bundle reads `HELD` and nothing is pushed.
  - **Why it needs a ruling:** the command succeeded, so by (f) its record may go, and `docs/05-check.md:714` says so on purpose ("its PR, if it opens one"). But `publish.json` has an empty `pr_url` in both cases, and `flow` advises the same re-run. The sign-off ruled only on `pr_failed`.
  - **If it should be covered:** `again=not pr_url` looks sufficient (not tried), plus a test and the sentence in docs 05. No test in `test_unfinished_commands.py` uses `--no-pr`. Otherwise, name it beside the known limits in ADR-0026.

## Minor, no rebuild needed for these alone

- P3, `template/src/pdca_harness/cli.py:174`: the exit-status text of `pdca flow --help` lacks the rule that this round added to the two quality-cycle pages (a run stopped by a record, or with a bundle that reads `HELD` at its end, exits 1, not 3). `docs/08-command-reference.md:94` introduces its summary as "from the tool's own help", but the sentences this diff adds at `:105` are not in that help.
- `template/src/pdca_harness/integrate.py:1315` (`_none_held`): no test pins the check *before* the read, which the sign-off asked for. With the first `ask()` removed, the four tests I ran for this round stay green. The check after a failed read gives the same line, so I found no input where the outcome differs.

## What I tried and could not refute

- **Red to green.** I re-ran the new file on the patched tree: 73 tests, OK. I did not re-run the red leg. `gate-logs/C4-verify.log` shows 279 failures on the base, all assertion failures and no import errors. 67 of the 73 tests are red there. The other 6 are guards for behaviour that already held, such as (j), the live window. The tests run the real CLI in new processes, against a real git origin and a scripted `gh`.
- **Fix 1, `publish.py:620`.** With `again=False`, 2 tests go red (10 subtests). I also ran a failed `gh pr create` followed by `flow 7 8` in stack, merge and none mode, with and without a later row write. The remote did not move, 8 was not built, and a write by the row always gave `HELD`. A `gh` killed by a signal behaves the same.
- **Fix 2, `integrate.py:1217` and `:1272`.** With the checks after the read removed, 8 subtests go red.
- **Unreadable files in a held bundle.** I made each of 7 files of a held bundle non-UTF-8, across 4 kinds of edge and 3 wave modes, and ran `waves`, `status`, `queue`, `cleanup`, `record` and `flow`. There was no traceback. No bundle that depends or stacks on the held one was built, and each such `flow` named the record.
- **Holds that appear late.** In stack mode I had the hold appear at 9 further points of a run (fold, carried tips, base plans, late-rewrite check and others), with 3 kinds of unreadable file. There was no traceback, and every run exited 1 with 7 reading `HELD`.
- **Docs items 3 and 4.** Both quality-cycle summaries and the ADR-0026 limit say what the sign-off asked for.
- **No existing assertion changed (h).** The only test file in the diff is the new one.

Not re-run here: the full driver suite (T3) and the host CI check. For those I rely on the frozen logs, which are green.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue_1297 (iteration 4)

Lenses: correctness bugs the patch introduces, and reuse/simplification. Every line below was checked against the patched tree at `$PDCA_TARGET`. All gates pass (C4 red→green, T3 suites, host-CI docs). T4 is deferred to publish.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/integrate.py:340-353` (`_targeted`). A held bundle whose `brief.md` cannot be read is no longer dropped. It is returned as `(d, "", "", "")`. Because `_targeted` feeds `_fold_candidates`, every fold caller now sees a candidate with an empty target, not just `build_bundle_base`, which is already covered by `_none_held`.
  - `fold` (`integrate.py:546`, grouped at `:570-571`) puts it under the key `("", "")`.
  - `fold` then runs `integration_branch(cfg, "", batch)` and `publish._checkout_path(cfg, "")` (`:589-590`).
  - `targets._checkout_place` (`targets.py:55`) turns `""` into `cfg.root.parent`, the directory *above* the project. Git steps would then run there.
  - The carried-branch check (`integrate.py:1708-1712`) builds the same `("", "")` group and fetches in that directory.
  - `fold` itself does not check `hold.held`. The only things keeping a late-held accepted bundle out of a fold are flow's filters before the fold.
  - Before this patch the same input raised `UnicodeDecodeError`/`OSError`, which was loud but harmless.
  - The new behaviour also contradicts the function's own contract ("bundles with no target … are dropped") and the `if repo_spec and base` filter just below it.
  - Fix, either one: (a) raise `IntegrationError` with `unfinished.told(d)` there (fail closed, the same line `_none_held` gives); or (b) keep the sentinel but have `fold` and the carried-branch check skip, or refuse, an empty-target candidate. Add a test: a held, accepted bundle with a non-UTF-8 `brief.md` reaches `integrate.fold` and runs no git step outside the project. P2 if flow can hand such a bundle to `fold`, P3 if a filter before the fold provably prevents it. I could not prove either from the diff.

- `template/src/pdca_harness/integrate.py:218-222` (`_has_patch` → `merged.has_patch(d) is not False`). This is a deliberate behaviour change for **unheld** bundles too: an unreadable or non-UTF-8 `patch.diff` now counts as "has a patch" in `fold`, `unpublished`, `_fold_candidates` and `flow`'s `bare` sets, where it used to crash. That agrees with `merged.has_patch`'s #839 contract, and `test_nor_is_a_patch_that_cannot_be_read_taken_for_none` (`test_unfinished_commands.py:754`) covers it. I'm noting it only so the sign-off sees that the change reaches beyond held bundles. No action needed.

- `template/src/pdca_harness/unfinished.py:1159-1195` (`record_step`). Checked the iteration-3 item 1 path: `publish.py:619-620` passes `again=pr_failed`. The first `_settle_all(only=("publish.json",))` takes the file out of the record, and the second `_settle_all(only=())` rewrites the record as it is instead of deleting it, so a later row's write to `patch.diff` still holds the bundle. `test_one_on_no_pr_yet_is_held_by_what_a_row_writes_next` (`test_unfinished_commands.py:667`) exercises both the "row writes" and the "nothing changed, re-run goes on" branches. No defect found.

- `template/src/pdca_harness/integrate.py:1314-1336` (`_none_held`). It asks before the read, again on an exception, and after the read, which is correct for iteration-3 item 2. `test_nor_is_a_file_of_it_read_for_the_base_of_another` (`:957`) asserts `_fold_candidates` is not called, and `test_so_it_does_where_the_files_of_that_one_cannot_be_read` (`:720`) covers non-text files planted at each read point, with no `Traceback`. No defect found.

- `template/src/pdca_harness/merge.py:835-837, 885-886, 946-947, 967, 1085-1086, 1110`. Merge mode now leaves out of the record only the file it is about to write, uses `may_act` before `gh pr ready`, and settles once more before `gh pr merge`. The record goes only in `step_done` after the merge has worked. That matches the iteration-2 ruling, and I found no ordering bug. Moving `pub = integrate._published_ref(d)` earlier (`:840`) is safe: `_published_ref` reads only `branch`/`mode` for non-`stacked` records, and stacked records are refused before this point.

- Reuse/simplification: none worth a round. `told` / `told_of_all` / `short` / `_by` / `_release` (`unfinished.py:966-1009`) are one source of wording, shared by flow, integrate, merge and waves rather than copied, which is the right direction.

The diff is otherwise clean on both lenses, apart from the first bullet.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C5 Causal adequacy — A late-held bundle can still add a scheduling conflict through its readable brief and stop an independent build. In the SIGKILL comparison, issue 10 reached Do with a note-only edit to issue 7, and stayed `PLANNED` when the held brief added `Conflicts with: 10`. `template/src/pdca_harness/waves.py:359`, `template/src/pdca_harness/flow.py:1616`, `reviewer-late-hold.log:38`.
- [x] Validation — fitness-to-purpose — Confirm that the completed-step message and release instructions give operators enough information to resume a partial publish or revert without repeating a completed host action. `docs/05-check.md:846`.
- [x] `template/src/pdca_harness/publish.py:620` (`again=pr_failed`): `pdca publish --no-pr` still ends in the forged push that this round closes for a failed `gh pr create`.
- [x] `template/src/pdca_harness/integrate.py:340-353` (`_targeted`). A held bundle whose `brief.md` cannot be read is no longer dropped. It is returned as `(d, "", "", "")`. Because `_targeted` feeds `_fold_candidates`, every fold caller now sees a candidate with an empty target, not just `build_bundle_base`, which is already covered by `_none_held`.
- [x] size backstop — this slice is behaving oversized: patch is 319 KB (threshold 125 KB); patch touches 30 files (threshold 25); 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-26

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 14 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up to file: `waves.conflict_map` believes the readable brief of a bundle held on disk: a removed `Conflicts with` line lets its partner build without its work. Use the edges the run scheduled it with (#1297 follow-up).
- Follow-up to file: once a `publish` has succeeded (with a PR or with `--no-pr`), its leftover record is gone, so a row that still runs can change `patch.diff` and a second `publish` force-pushes that (see #1289).
