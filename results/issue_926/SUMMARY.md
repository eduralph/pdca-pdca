# Result — issue 926 / no-pr-hold

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: An accepted (COMPLETE) bundle whose accepted work is on no PR is reported as a clean run. If its branch is pushed but `gh pr create` fails (`publish.py:424-432` on main 43b112c), or it is accepted in the final wave and never pushed (texts fail T4, `flow.py:3458-3461`), or an iterated bundle's rebuild is never published so its old PR still holds rejected work, `pdca flow <ids>` exits 0. Stack mode's existing `"unpushed"` hold (#593, `flow.py:3478-3491`) runs only at a non-final wave boundary and never looks at the PR. A re-run of the same command prints the terminal hint `already complete … To redo it: rm -rf <dir>` (`_terminal_hint`, `flow.py:2086`, printed at `:3851-3855`), pointing the operator at deleting accepted work when the fix is to publish it. The `Onto branch` record writer (`_publish_stacked`, `publish.py:472`, record at `:565-571`) writes no patch digest, so an iterated `Onto branch` bundle cannot be checked at all.
- Success criterion: On the real-git fixture `StackFoldGit` with `gh` stubbed and the publisher in `command` mode, under `wave_mode = "stack"` unless a leg says otherwise:
  (a) a single-wave bundle whose branch is pushed but whose `gh pr create` fails exits 3 with hold kind `"no-pr"`, and so does the same `pdca flow <ids>` command re-run, including `pdca flow <id> <new-id>` (the terminal filter in `flow_ids`, `flow.py:3851-3855`, re-checks the record). The hold line contains `pdca publish <id>`; on a re-run it replaces `_terminal_hint`'s text, so `rm -rf` is not printed. The test asserts both. The hold reason is worded neutrally, so it is also correct for a record written by `--no-pr` (R3);
  (b) an iterated bundle whose rebuild is never published (its texts fail) is held the same way, and so is the `Onto branch` variant. Asserted on the RE-RUN (the terminal filter), where only the digest comparison can hold it: on the first run the bundle is not in `pushed` (`flow.py:3451-3461`), so R1 holds it whatever its digest, and that half is (c)'s;
  (c) a run that accepted a bundle but did not push it is held even if an old no-digest record has a `pr_url` (R1). On a later re-run the same no-digest record is trusted, the run exits 0, and stderr has exactly one note line;
  (d) a record with the right digest but an off-target repo/base (brief retargeted after publish) is held on re-run;
  (e) re-running `pdca flow <split parent>` holds an adopted COMPLETE child that has no PR (`_adoptable`, `flow.py:2399`, today never runs the check for a terminal child);
  (f) `_publish_stacked` writes `patch_digest` on a `mode: "stacked"` record, asserted directly. Its reader is this child's no-PR check ((b)'s `Onto branch` variant). `merged.py` is not edited: `merged_into` never counts a `"stacked"` record for a targeted dependent (`counts_into`, `merged.py:136`), and whatever #865's digest read does for an untargeted one is #865's, not pinned here;
  (g) a bundle the stack fold already holds as `"unpushed"` keeps that one hold kind and one message: no second `"no-pr"` line for it;
  (h) under `"merge"`, the same failed-create bundle in the FINAL (or only) wave exits 3 with hold kind `"no-pr"` (R4). `merge.merge_wave` runs only for non-final waves (`if k < len(wave_list) - 1`, `flow.py:3470-3477`), so `_merge_one` never sees this bundle; the end-of-run check is what holds it. (h2) GUARD: in a NON-final merge wave, `_merge_one` stops the wave on the empty `pr_url` (`merge.py:787`), later waves stay PLANNED, and the run exits 1 as today; the new `"no-pr"` hold may be recorded too, but 1 wins over 3 (`cli.py:741-746`);
  (i) GUARDS: a close/no-fix bundle and a no-target bundle exit 0; an own-repo hand-declared `Stacks on` bundle whose `"stacked-pr"` record names the parent's branch as base (and a matching digest) exits 0 on re-run; a dry run (stub publisher or `--no-publish`) asks no host and reports no missing PRs; a `--from-csv` sweep re-run does not see a COMPLETE bundle (its resume set excludes terminal states), and the docs say the re-check belongs to the named-ids command; existing stack and merge suites stay green apart from (h).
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
- T4 PR body has a user-impact opener + tracker id in both artifacts: pass — ./scripts/pdca contribcheck
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Fix #926 so `pdca flow` reports a `no-pr` hold when the accepted patch has no recorded PR against its target, including on named reruns.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines when exit 3 is owed, which records can establish publication, and when exit 1 or the legacy exception applies. `brief.md:6`, `brief.md:15`, `brief.md:22`. |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the real Git push succeeded and the stubbed PR creation failed, yet the flow returned 0 where the regression test expects 3. `template/tests/test_flow_no_pr_hold.py:296`, `gate-logs/C4-verify.log:804`. |
| C3 Change | PASS | The change covers newly accepted bundles, named reruns, and completed split children through the existing hold mechanism. The focused guards preserved dry-run and sweep behavior and non-final merge exit precedence. `template/src/pdca_harness/flow.py:3350`, `template/src/pdca_harness/flow.py:4452`, `template/src/pdca_harness/flow.py:4787`, `template/tests/test_flow_no_pr_hold.py:623`, `template/tests/test_flow_no_pr_hold.py:882`. |
| C4 Verification (red→green) | PASS | On the disposable target I ran all 199 focused tests with the production patch stashed and again after restoring it. The red leg had 22 assertion failures and the green leg passed all 199, matching the frozen gate. `gate-logs/C4-verify.log:391`, `gate-logs/C4-verify.log:1016`, `gate-logs/C4-verify.log:1028`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Fix three reproduced cases before relying on the hold for recovery — a blank URL returns success, the carry path raises on a patch the terminal check already held as unreadable, and a retargeted record gets URL-only advice that cannot clear the hold. `template/src/pdca_harness/flow.py:2857`, `template/src/pdca_harness/flow.py:2452`, `template/src/pdca_harness/flow.py:2864`. |
| T1 Structure | PASS | Named and adopted checks share run state and feed the same deterministic CLI exit policy, preserving one place for exit 1 to take precedence. `template/src/pdca_harness/flow.py:2730`, `template/src/pdca_harness/flow.py:2920`, `template/src/pdca_harness/cli.py:752`. |
| T2 Shape | PASS | Docs lint, the 70-page site render and link audit, six checker tests, and both base-tree documentation scanners passed locally. The two frozen docs logs also show clean lint and rendering. `.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`. |
| T3 Runtime | PASS | The local offline driver suite ran 3,061 tests with two skips. The Copier rerun passed its render test and skipped update compatibility because the disposable checkout has no release tags. The frozen root suite ran all 52 tests, including the update cases. `tests/test_update_compat.py:245`, `gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2421`. |
| T4 Contribution | N/A | The artifacts are drafted after Check and audited again at publish. The frozen row records a silent exit 0, and a local rerun of the contribution checker explicitly reported deferral for the undrafted PR body. `gate-logs/T4-contribution.log:9`, `template/src/pdca_harness/cli.py:1281`. |
| T5 Judgment | NEEDS-HUMAN | Confirm prior art by affected path before sign-off — the brief records merged and closed/rejected searches for the core files and identifies #910 as overlapping, but the disposable target has one synthetic commit and no upstream or closed PR history to corroborate the search across the full diff. `brief.md:26`, `brief.md:75`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether local publish records, including the one-warning trust of records without a digest, give operators sufficient evidence to rely on the flow exit status and recovery instructions. `docs/07-crosscutting.md:895`. |

### Independent probes on the patched target

- After a failed PR creation, setting `publish.json`’s `pr_url` to spaces and a tab made `pdca flow A` return 0 with no holds. A blank value should produce the same hold as an empty string. `template/src/pdca_harness/flow.py:2856`.
- With a non-UTF-8 `patch.diff`, `pdca flow U` returned 3 with `U` held. Adding a planned bundle `D` with `Depends on: U` made `pdca flow U D` raise `UnicodeDecodeError` before it could report its exit status. The carry enumerates finished patches before applying the no-PR hold. `template/src/pdca_harness/flow.py:2452`, `template/src/pdca_harness/flow.py:2476`, `template/src/pdca_harness/integrate.py:211`.
- After PR creation failed against `main`, retargeting the brief to `release` left a matching digest and an empty PR URL in the old record. The hold said to record the URL alone if a PR to `release` was open. Recording it left exit 3 because the record still named `main`. Apply the target check before recommending a URL-only repair. `template/src/pdca_harness/flow.py:2864`, `template/src/pdca_harness/flow.py:2872`.

The production-path scan confirmed direct imports and calls into the CLI and publisher, and the real-Git fixture exercised the specified push topology with a stub only for GitHub. The brief declares no external dependencies. The patch adds no optional-capability probe. `template/tests/test_flow_no_pr_hold.py:60`, `template/tests/test_flow_no_pr_hold.py:258`, `template/tests/test_flow_no_pr_hold.py:272`, `gate-logs/C5-prod-path.log:10`, `brief.md:23`.

<!-- pdca:leaf-complete -->

### Advisory — adversary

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

### Advisory — code-review

# Advisory code review — issue_926 (no-pr hold)

Lens: correctness bugs the patch introduces, and reuse, simplification or efficiency. Grounded on `$PDCA_TARGET` (the patched tree). Gates: all rows pass (C4 red→green, T3 suites green, host-CI docs, T4).

**Verdict: clean on both lenses.** I found no correctness defect in the patch, and nothing worth routing back to Do. I checked the following and found each correct:

- `_NoPrCheck` is one shared check for the whole run (`template/src/pdca_harness/flow.py:4108-4113`, handed in at `:4832`). Each bundle is read and held once, and `noted` is the same set that `_note_no_digest` uses (`flow.py:4178`). This settles the duplicate-note findings from iterations 1 and 2.
- The holds are written on every exit path that returns a hold:
  - the terminal-only `flow_ids` return (`flow.py:4821`);
  - the adoption pre-pass no-op (`flow.py:4138`);
  - the normal end of `_drive_and_act` (`flow.py:4475`).

  A `PreflightError` raise loses the holds, but that run already exits non-zero.
- The end-of-run check (`flow.py:4452-4455`) skips the `held_unpushed` bundles, which is leg (g). It runs after the merge-wave `break`, so leg (h2) still exits 1, and 1 outranks 3.
- `_publish_bundle` fills `pushed` only when the `publish.json` mtime changes (`flow.py:1088`). So a publish that refused before its push correctly counts as "not pushed" for R1.
- `publish._pr_base` (`template/src/pdca_harness/publish.py:791-799`) is a refactor that keeps the old inline expression's behaviour, and `merge_base_refusal` (`publish.py:930-951`) reuses it, so the two cannot drift.
- `_publish_stacked` hashes the patch before the stash and apply (`publish.py:558`). If the patch cannot be read, the record holds `None`, and `merged.for_this_patch` then returns False. That fails closed, the same way as the new-PR path at `publish.py:449`.
- `on_pr_target`'s missing-`repo` default (`publish.py:878`) uses the same `.get("repo", repo)` form as `_batch_branch_producer` (`publish.py:953-965`).

Minor, non-blocking notes (neither needs a human):

- `template/src/pdca_harness/flow.py:2895-2903`: part of the legacy-record note in `_no_pr` repeats the "if it was rebuilt after that PR was published, re-publish, else `--iterate-do`" advice from `_note_no_digest` (`flow.py:1479-1490`). The two notes are about different situations (a PR this check trusts vs. a merged prerequisite that was counted), so they cannot simply be merged into one. But the shared "rebuilt after …" sentence could come from one small helper, so the two cannot drift apart in wording. This is a cosmetic reuse nit only.
- `template/src/pdca_harness/flow.py:4475-4476`: suppose a bundle the fold held as `"conflict"` also had its `gh pr create` fail. It then prints both a no-pr hold line and the conflict line, and the `holds` map keeps only `"conflict"` because that entry is written last. The exit code is 3 either way, and both lines are true, so this is acceptable. The brief's one-hold rule (g) covers only `"unpushed"`. I mention it so the behaviour is a known choice and not a surprise.

The test changes look sound. The new suite `template/tests/test_flow_no_pr_hold.py` covers each leg from (a) to (i), plus the probes from earlier rounds. The two existing tests were edited to write records that are on target and carry a digest (`test_flow_dependency_scoped_bases.py:159-166`, `test_merge_resume_stranded_prereq.py:264-276`). Those edits only bring the fixtures in line with the new invariant. They do not weaken what the tests assert.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Fix three reproduced cases before relying on the hold for recovery — a blank URL returns success, the carry path raises on a patch the terminal check already held as unreadable, and a retargeted record gets URL-only advice that cannot clear the hold. `template/src/pdca_harness/flow.py:2857`, `template/src/pdca_harness/flow.py:2452`, `template/src/pdca_harness/flow.py:2864`.
- [ ] T5 Judgment — Confirm prior art by affected path before sign-off — the brief records merged and closed/rejected searches for the core files and identifies #910 as overlapping, but the disposable target has one synthetic commit and no upstream or closed PR history to corroborate the search across the full diff. `brief.md:26`, `brief.md:75`.
- [ ] Validation — fitness-to-purpose — Decide whether local publish records, including the one-warning trust of records without a digest, give operators sufficient evidence to rely on the flow exit status and recovery instructions. `docs/07-crosscutting.md:895`.
- [ ] **The first-run (R1) hold line for an iterated bundle whose old PR is still open gives a step that fails and wipes the record's `pr_url`.** `src/pdca_harness/flow.py:2849-2850` returns only "this run accepted it, but no publish of it completed this run. Publish it with `pdca publish A`, then re-run." This is the brief's own named case: an iterated bundle whose rebuild is never published, seen on the run that accepted it.
- [ ] **A `"no-pr"` hold can now name an id that is not in the results map, which makes the comment above the writer false.** The patch inserts `_no_pr_holds(holds, no_pr)` (`src/pdca_harness/flow.py:4475`, also `:4138` and `:4821`) directly under the comment "Keyed exactly as `results` is, so each held id is a key of the map returned beside it" (`flow.py:4468-4470`).
- [ ] **A dry run still tells the operator to `rm -rf` accepted work that the files show is on no PR.** Under `--no-publish` or a stub publisher, `no_pr` is `None` (`src/pdca_harness/flow.py:4772`), so `_terminal_hint` (`flow.py:2720`) prints its `rm -rf` hint.
- [ ] **I could not check the problem statement against the tracker thread.** The bundle has no `notes.json` and no `sources/` directory. The cwd holds only `brief.md`, `dependency-state.json` and `.claude/`. So I could not confirm the brief's rulings R1/R3/R4, the two "Supersedes" overrides of #843's issue body, or "Rulings, 2026-11-11 in `results/issue_843/split-proposal.md`" against any thread text. Before sign-off, a human should confirm that #843 / this child's issue body actually record R1 and R4. The brief uses them to override the parent's explicit out-of-scope line ("any change to `"stack"` or `"merge"` behaviour").
- [ ] **The off-target rule will falsely hold legacy `Stacks on` bundles on every re-run.** Rule (ii) holds a record that "names a repo/base other than the brief's current target", and Cases lists only `new-pr` and `mode "stacked"` shapes. But `publish.py:282` sets `pr_base = stack_branch if (stack_branch and own_repo and not wave_stacked) else base`, and `publish.py:438-439` writes `"mode": "stacked-pr"` with `"base": pr_base`. So an own-repo bundle with a hand-declared `Stacks on:` and no recorded stack-base (`publish.py:278-280`, "keeps the parent branch as the `--base`") records the parent's branch as its base, not the brief's target. That correctly published PR then fails the shape test, and every `pdca flow <id>` would exit 3 "no-pr" for it, which is a false hold. The brief needs a `"stacked-pr"` row in Cases with its accepted base, and a guard leg for it.
- [ ] **Leg (h) says "exits 3", but on main a non-final wave can't reach exit 3, and a final-wave bundle never reaches `_merge_one`.** `merge.merge_wave` runs only when `k < len(wave_list) - 1` (`flow.py:3470-3477`). When it fails, the loop `break`s and later waves stay PLANNED, so `_results_rc` returns **1** (`cli.py:742-743`: any non-OK state → 1, which wins over 3). That makes the brief's reasoning "`_merge_one` already stops the wave on the empty `pr_url` (`merge.py:787`), only the exit code is new" wrong in both cases:
- [ ] **Leg (c)'s re-run half contradicts the invariant the brief says it restores.** The invariant reads: "A run's exit status never reports success while an accepted bundle's accepted patch is on no PR". Leg (c) then requires that on a re-run "the same no-digest record is trusted, the run exits 0". That is the run-1 bundle that accepted a rebuild, never pushed it, and still has an old `pr_url`, which is exactly the "old PR still holds rejected work" case in the Defect line. So the hold from run 1 silently clears on run 2. Either narrow the invariant, e.g. to "…unless the record predates digests, said once on stderr", or let a human re-adjudicate R1. As written, a reviewer can show the invariant failing using leg (c) itself.
- [ ] **Leg (b) doesn't isolate the digest path on the first run.** An iterated bundle whose rebuild "is never published (its texts fail)" is not added to `pushed` (`flow.py:3451-3461`; `_publish_bundle` is never called). The R1 branch (i) therefore holds it whatever its digest. On the first run, (b) shows nothing that (c) doesn't already show. Only the re-run/terminal-filter path exercises "digest differs". Leg (b), and its `Onto branch` variant, should be asserted on the re-run so the digest comparison is what turns it red→green.
- [ ] **Leg (f) hides a `merged.py` behaviour change.** Leg (f) asserts "a test pins that `merged.merged_into` (`merged.py:84`) now digest-checks such a record". The Scope list names no `merged.py` edit. On main, `merged_into` has no digest logic (`merged.py:103-127`), and for a targeted dependent it already rejects every `"stacked"` record via `counts_into` (`merged.py:136`). Two readings:
- [ ] **The docstring citation names the wrong function.** Scope says the hold kinds are "documented in `flow_ids`'s docstring, `flow.py:3150-3162`". Those lines are in `_drive_and_act` (`def` at `flow.py:3092`; `holds` documented at `:3154-3168`), not `flow_ids` (`flow.py:3763`). Do could document the new kind in the wrong place. The re-run hold is also raised in `flow_ids`'s terminal filter (`:3851-3856`), which today puts the id only in `skipped` and never touches `holds`. The brief should say that this path must write into the caller's `holds` too, or (a)'s re-run exit 3 has no route to `_results_rc`.
- [ ] **The dependencies resolve.** `dependency-state.json` lists 865 and 782 as existing and COMPLETE. The target `eduralph/pdca-harness @ main` is consistent with the `template/src/pdca_harness/` tree. Most file:line citations match main: `publish.py:175-188, 424-432, 437-451, 472, 563-571`; `flow.py:659, 2086, 2399, 3458-3461, 3478-3493, 3567-3570, 3851-3855`; `cli.py:707`; `merged.py:84, 130`; `merge.py:787`. This is not a fault, just a record that the target/prereq leg was checked and holds.
- [ ] size backstop — this slice is behaving oversized: 5 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: discontinued
- Iteration delta (if iterating): Already shipped outside the cycle: PR eduralph/pdca-harness#938 (fix/926-no-pr-hold, commit 251f85a) merged to main on 2026-12-08, and issue #926 was closed as completed the same day. This bundle's round-6 patch.diff matches that commit to within 13 diff lines, so accepting would re-publish work that has already merged (a duplicate PR), and iterating would rebuild it. The work is wanted and has landed. Discontinuing only retires this bundle. Open findings from this round's review (C5 + adversary) now apply to main and should be filed as tracker issues, not rebuilt here: (1) the first-run (R1) hold line for an iterated bundle with its old PR open says `pdca publish`, which fails and blanks pr_url (stack mode; #928 fixed only wave_mode "none"); (2) after a retarget, the hold suggests recording only the URL, which does not clear it; (3) a whitespace-only pr_url passes as clean; (4) a non-UTF-8 patch.diff with dependents crashes in the carry; (5) a held split child appears only on stderr, and the comment at the holds writer is stale; plus (scope call) a dry run still prints the rm -rf hint for a bundle on no PR.
- By / date: Eduard Ralph / 2026-12-17

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
