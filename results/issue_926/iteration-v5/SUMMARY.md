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
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review the `no-pr` flow hold: accepted work without a matching published PR must not report success, and stale finished prerequisites must not reach dependent PRs.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines falsifiable exit codes, target/digest matching, legacy trust, and exclusions; the latest carry-forward limits the follow-up to prerequisite safety, missing-repo compatibility, and precise merge wording (brief.md:18; brief.md:63). |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing the tracked fix left all 32 new tests importable: 22 assertion failures reproduced false success, stale carry, and missing stacked digests (review-red.log:618; template/tests/test_flow_no_pr_hold.py:296). |
| C3 Change | PASS | Rejected prerequisite work is excluded from the carry, legacy records retain their PR URL, and non-final merge documentation describes the empty-URL case accurately (template/src/pdca_harness/flow.py:2476; template/src/pdca_harness/publish.py:878; docs/07-crosscutting.md:892). |
| C4 Verification (red→green) | PASS | After stash pop, the same 32 tests pass; frozen C4 evidence also shows the 25 dependency-base and 142 merge-resume tests passing on both legs, with 22 focused failures only before the fix (review-green.log:362; gate-logs/C4-verify.log:1014). |
| C5 Causal adequacy | PASS | The missing success-condition check is now exercised through the real CLI, publisher, and Git push; stale accepted digests and their transitive carry are covered, rather than merely changing the printed hint (template/tests/test_flow_no_pr_hold.py:391; template/tests/test_flow_no_pr_hold.py:422; template/src/pdca_harness/flow.py:4447). |
| T1 Structure | PASS | The terminal filter, adoption, and end-of-run checks share one run result and note set; hold collection preserves the existing deterministic exit precedence (template/src/pdca_harness/flow.py:2729; template/src/pdca_harness/flow.py:4178; template/src/pdca_harness/cli.py:715). |
| T2 Shape | PASS | Independently rerun docs lint, 70-page render/link audit, production-import scanner, and git diff --check pass; frozen host-CI evidence agrees (gate-logs/host-ci-docs.log:10; template/tests/test_flow_no_pr_hold.py:60). |
| T3 Runtime | PASS | Independent full driver run passes all 3,061 tests (two skips); frozen evidence also records 52 root tests passing, while the local root rerun lacks importable Copier (review-suite.log:2336; gate-logs/T3-suite.log:83; review-root.log:6). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check; the deferred gate explicitly requires its substantive audit at publish (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Confirm the affected-path merged-history and closed/rejected-work search, including the #910 overlap — the brief records it, but this snapshot has only one synthetic commit and no remote or closed-PR evidence to independently establish it (brief.md:26; review-prior-art.log:1). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm the tested hold and recovery guidance serves operator workflows — offline scenarios pass, while PR coverage is intentionally inferred from local records and pre-digest records remain trusted on rerun (docs/07-crosscutting.md:888; docs/07-crosscutting.md:899). |

Source citations resolve under `/tmp/pdca-review-_ey05um4/target`; evidence and brief citations resolve in the review sandbox. No patch defect was established. The target was usable, and the supplied changes were restored after the independent red leg.

Independent commands: `git -C target stash push -m reviewer-red-check`; from `target/template`, `PYTHONPATH=src python3 -m unittest discover -s tests -p test_flow_no_pr_hold.py`; `git -C target stash pop`; repeat the same test command. Both legs used `PYTHONDONTWRITEBYTECODE=1` and a sandbox-local `TMPDIR`. Results: red 32 run / 22 assertion failures; green 32 run / all pass. The unchanged guard cases also executed in the red leg.

Docs checks ran from the target using `python3 docs/publishing/tools/lint_docs.py` and `python3 docs/publishing/tools/render_site.py --check --out /tmp/pdca-review-_ey05um4/review-site`. The production scanner ran with this sandbox as `PDCA_BUNDLE` and `pdca_harness` as `PDCA_PROD_PACKAGE`.

The root rerun returned 77: Copier is installed only as an isolated CLI, not importable by `/usr/bin/python3`. Its 47 collected cases, including three skips, do not independently establish rendering/update compatibility; that conclusion rests on the frozen gate's successful 52-test run. No external dependency declared by the brief remains undischarged in that frozen evidence. Instance-scoped gate wrappers were adjudicated from their supplied logs; their absence from this target is expected.

The independent full driver command, from `target/template`, was `PYTHONPATH=src python3 -m unittest discover -s tests`, with the same sandbox-local temporary directory and bytecode setting. It ran 3,061 tests in 176.633 seconds: OK, two skipped (review-suite.log:2336). No added capability probe masks a load-time side effect; the new checks judge the publication invariant itself.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_926 (no-PR hold), iteration 5

Bottom line: I could not break this round's three requested fixes. The red→green evidence is real: each new test fails when only its own fix is taken out. I found two gaps next to the fixes. Both behave the same before and after this patch, and both are scope calls, so I tag them `[human]`.

## Findings

- NEEDS-HUMAN [human] — **A `Stacks on` dependent of a finished bundle held "no-pr" is still built and published on that bundle's rejected branch.** Item 1 keeps a held finished id out of the carry (`template/src/pdca_harness/flow.py:2476`, fed from `:4153`). But `_runnable` holds an out-of-batch prerequisite only through a plain `Depends on` edge (`flow.py:1329`, `not out_of_batch or dep in plain_deps`). This is documented at `flow.py:1176` ("a `Stacks on` edge to it is not held"). **Probe P2:** A is published, then iterated, and its texts fail, so its record still names the old PR with the old digest. B has `Stacks on: A` (own-repo). Running `pdca flow A B` exits 3 with holds `{'A': 'no-pr'}`, and B ends COMPLETE. B's record is `stacked-pr` with base `fix/A-fix`, and B's branch holds `a.txt` (A's rejected attempt) plus `b.txt`. When A is published again (a force-push of `fix/A-fix`), B's PR will show the rejected `a.txt` again. This is the same harm the round-4 sign-off asked to stop ("B must not end COMPLETE with A's old code"), reached through `Stacks on` instead of `Depends on`. The sign-off limited item 1 to plain `Depends on`, and the base (pre-patch) code behaves the same (it exited 0 there; now it exits 3). So whether to extend the hold to `Stacks on` dependents is a scope decision. The code change would be small: at `flow.py:1329`, also hold any edge to an id the no-PR check held.
- NEEDS-HUMAN [human] — **Item 2 makes two readers of the same legacy record disagree.** `on_pr_target` now reads a missing `repo` as the target's repo (`template/src/pdca_harness/publish.py:878`). `merged.counts_into` (`template/src/pdca_harness/merged.py:159`) still requires `rec["repo"] == repo`, and `merged_into` uses it. **Probe P3:** L is COMPLETE with a record that has no `repo` and no digest, and its PR is merged. X has `Depends on (merged): L`. Running `pdca flow L X` exits 1. The no-PR check trusts L ("flow: note — … it is trusted"). Then `merged:` prints "L's PR … merged, but into ? @ main; treating as not merged into org/repo @ main". X is held: "wait until their PR merges into main". That wait never ends, because the PR has already merged into main. This bug exists on the base too, and the brief's leg (f) says `merged.py` is not edited. But the brief defined the on-target test as "the same shape test as `merged.counts_into`", and after item 2 the two differ for this record. Also, the precedent the ruling cites (`publish.py:960`, `_batch_branch_producer`) reads a missing `repo` that way to fail *closed*, while here the same read fails *open*. A no-`repo` record never has a digest, so a cross-repo retarget of one is trusted with only the "cannot be confirmed" note. That case is rare.

## Refutation attempts that did not land

- **Red→green evidence.** The C4 red leg (`gate-logs/C4-verify.log`) fails on assertions, not imports: B ends `COMPLETE` instead of `PLANNED`, the exit is 0 instead of 3, and there are 0 notes instead of 1. I also took each fix out alone, in a scratch copy:
  - Without item 1 (`no_pr=frozenset()` at `flow.py:4153`), both new carry tests fail (`'COMPLETE' != 'PLANNED'`).
  - Without item 2 (removing `publish.py:878`), `test_a_record_with_no_repo_field_is_this_repos` fails (`3 != 0`).

  So the new tests check these fixes specifically, not just the round-4 code. The tests run the real `cli._flow`, the real `publish.publish` and real git. Only the build, sign-off and `gh` are stubbed. The 32 tests pass on the patched tree.
- **Once-per-run cache vs. R1.** I looked for a bundle that is first checked with `pushed=None` and later read from the cache, which would skip R1. A split child this run drives is in `known`, and it is refused before the terminal check (`flow.py:3322-3332`). A named terminal id is never driven. I found no path where a bundle the run accepted gets a cached answer from `pushed=None`.
- **Item 1 in merge mode.** The carry does not run in merge mode. A held finished prerequisite is still kept out by #839's marker digest and #865's `merged_into` digest, so its old PR is neither merged nor counted for B.
- **`Onto branch` rebuild (probe P1).** I followed the hold's step (`pdca publish O`). The PR branch keeps the earlier commit and adds the rebuild's, and the run goes clean. This is not a defect: publish requires the patch to apply to the branch's current tip (`publish.py`'s `git apply --check`), so the rebuild is a change on top of that branch, which is what Check tested.
- **Item 3 (docs).** `docs/07-crosscutting.md:892` now says "a bundle whose record names no PR". That matches `merge.py:784` (`if not pr_url: return 1`), which also covers a missing record.

## Not checked

- The round-4 sign-off said "change nothing else". `iteration-v4/patch.diff` is not among my inputs, so I could not confirm that nothing outside the three items changed.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_926 (no-pr-hold), round 5

Scope: the three round-5 items (no-PR finished id goes into `held_finished`, a record with
no `repo` reads as the target's repo, and the docs 07 wording), plus a pass over the rest
of the diff for bugs it introduces. All gates passed (C4 red→green, T3 suites green, host
CI docs green; T4 is deferred to publish).

No correctness bug found that needs a human or another build round. Two low-severity notes
follow. Neither changes an exit code, and both fail safe: the bundle stays held.

- `template/src/pdca_harness/flow.py:2494` and `:2496` — once the carry marks a no-PR
  finished id as not clean (`flow.py:2476-2478`), a later `_hold_all` call (if
  `carry_view` raises, or the line is untrusted) replaces that id's reason with the
  generic one. `_hold_all` (`flow.py:2054`) keeps only squash/rebase hints, not `"no_pr"`.
  The id is still held and its dependents still wait, which is correct. But its carry line
  then gives the `"open"` advice ("get its PR open … `pdca publish`") or the `"line"`
  advice ("delete <line> on origin") instead of pointing at its no-PR hold line. A plausible
  way to hit the `"line"` case: the same `pdca flow A B` command re-run after an earlier run
  of that batch folded A's old attempt onto the batch's line. A is now left out of `heads`,
  so `foreign_commit` treats the line as untrusted and holds every finished id on that
  target, clean siblings included. This is the same thing that already happens for any
  other not-clean id, so it is not new behaviour. Small fix if wanted: add `"no_pr"` to the
  hints `_hold_all` keeps. I did not run this; it comes from reading the code.
- `template/src/pdca_harness/publish.py:785` — `on_pr_target` uses the target's repo only
  when the `repo` key is missing. A record with `"repo": null` or `""` is still read as off
  target. This matches `_batch_branch_producer` (`publish.py:962`), which the sign-off asked
  it to match, so I'm only noting it, not asking for a change.

Reuse / simplification: no duplication added this round. The carry reuses the
`_carry_finished` / `held_finished` path that `"unpushed"` already uses, as the sign-off
asked. The missing-`repo` default copies `_batch_branch_producer`'s rule. The new tests
cover both round-5 items, including the indirect case through C at
`template/tests/test_flow_no_pr_hold.py` (patch hunks at `patch.diff:1416-1468`,
`:1531-1556`).

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T5 Judgment — Confirm the affected-path merged-history and closed/rejected-work search, including the #910 overlap — the brief records it, but this snapshot has only one synthetic commit and no remote or closed-PR evidence to independently establish it (brief.md:26; review-prior-art.log:1).
- [x] Validation — fitness-to-purpose — Confirm the tested hold and recovery guidance serves operator workflows — offline scenarios pass, while PR coverage is intentionally inferred from local records and pre-digest records remain trusted on rerun (docs/07-crosscutting.md:888; docs/07-crosscutting.md:899).
- [x] **A `Stacks on` dependent of a finished bundle held "no-pr" is still built and published on that bundle's rejected branch.** Item 1 keeps a held finished id out of the carry (`template/src/pdca_harness/flow.py:2476`, fed from `:4153`). But `_runnable` holds an out-of-batch prerequisite only through a plain `Depends on` edge (`flow.py:1329`, `not out_of_batch or dep in plain_deps`). This is documented at `flow.py:1176` ("a `Stacks on` edge to it is not held"). **Probe P2:** A is published, then iterated, and its texts fail, so its record still names the old PR with the old digest. B has `Stacks on: A` (own-repo). Running `pdca flow A B` exits 3 with holds `{'A': 'no-pr'}`, and B ends COMPLETE. B's record is `stacked-pr` with base `fix/A-fix`, and B's branch holds `a.txt` (A's rejected attempt) plus `b.txt`. When A is published again (a force-push of `fix/A-fix`), B's PR will show the rejected `a.txt` again. This is the same harm the round-4 sign-off asked to stop ("B must not end COMPLETE with A's old code"), reached through `Stacks on` instead of `Depends on`. The sign-off limited item 1 to plain `Depends on`, and the base (pre-patch) code behaves the same (it exited 0 there; now it exits 3). So whether to extend the hold to `Stacks on` dependents is a scope decision. The code change would be small: at `flow.py:1329`, also hold any edge to an id the no-PR check held.
- [x] **Item 2 makes two readers of the same legacy record disagree.** `on_pr_target` now reads a missing `repo` as the target's repo (`template/src/pdca_harness/publish.py:878`). `merged.counts_into` (`template/src/pdca_harness/merged.py:159`) still requires `rec["repo"] == repo`, and `merged_into` uses it. **Probe P3:** L is COMPLETE with a record that has no `repo` and no digest, and its PR is merged. X has `Depends on (merged): L`. Running `pdca flow L X` exits 1. The no-PR check trusts L ("flow: note — … it is trusted"). Then `merged:` prints "L's PR … merged, but into ? @ main; treating as not merged into org/repo @ main". X is held: "wait until their PR merges into main". That wait never ends, because the PR has already merged into main. This bug exists on the base too, and the brief's leg (f) says `merged.py` is not edited. But the brief defined the on-target test as "the same shape test as `merged.counts_into`", and after item 2 the two differ for this record. Also, the precedent the ruling cites (`publish.py:960`, `_batch_branch_producer`) reads a missing `repo` that way to fail *closed*, while here the same read fails *open*. A no-`repo` record never has a digest, so a cross-repo retarget of one is trusted with only the "cannot be confirmed" note. That case is rare.
- [x] **I could not check the problem statement against the tracker thread.** The bundle has no `notes.json` and no `sources/` directory. The cwd holds only `brief.md`, `dependency-state.json` and `.claude/`. So I could not confirm the brief's rulings R1/R3/R4, the two "Supersedes" overrides of #843's issue body, or "Rulings, 2026-11-11 in `results/issue_843/split-proposal.md`" against any thread text. Before sign-off, a human should confirm that #843 / this child's issue body actually record R1 and R4. The brief uses them to override the parent's explicit out-of-scope line ("any change to `"stack"` or `"merge"` behaviour").
- [x] **The off-target rule will falsely hold legacy `Stacks on` bundles on every re-run.** Rule (ii) holds a record that "names a repo/base other than the brief's current target", and Cases lists only `new-pr` and `mode "stacked"` shapes. But `publish.py:282` sets `pr_base = stack_branch if (stack_branch and own_repo and not wave_stacked) else base`, and `publish.py:438-439` writes `"mode": "stacked-pr"` with `"base": pr_base`. So an own-repo bundle with a hand-declared `Stacks on:` and no recorded stack-base (`publish.py:278-280`, "keeps the parent branch as the `--base`") records the parent's branch as its base, not the brief's target. That correctly published PR then fails the shape test, and every `pdca flow <id>` would exit 3 "no-pr" for it, which is a false hold. The brief needs a `"stacked-pr"` row in Cases with its accepted base, and a guard leg for it.
- [x] **Leg (h) says "exits 3", but on main a non-final wave can't reach exit 3, and a final-wave bundle never reaches `_merge_one`.** `merge.merge_wave` runs only when `k < len(wave_list) - 1` (`flow.py:3470-3477`). When it fails, the loop `break`s and later waves stay PLANNED, so `_results_rc` returns **1** (`cli.py:742-743`: any non-OK state → 1, which wins over 3). That makes the brief's reasoning "`_merge_one` already stops the wave on the empty `pr_url` (`merge.py:787`), only the exit code is new" wrong in both cases:
- [x] **Leg (c)'s re-run half contradicts the invariant the brief says it restores.** The invariant reads: "A run's exit status never reports success while an accepted bundle's accepted patch is on no PR". Leg (c) then requires that on a re-run "the same no-digest record is trusted, the run exits 0". That is the run-1 bundle that accepted a rebuild, never pushed it, and still has an old `pr_url`, which is exactly the "old PR still holds rejected work" case in the Defect line. So the hold from run 1 silently clears on run 2. Either narrow the invariant, e.g. to "…unless the record predates digests, said once on stderr", or let a human re-adjudicate R1. As written, a reviewer can show the invariant failing using leg (c) itself.
- [x] **Leg (b) doesn't isolate the digest path on the first run.** An iterated bundle whose rebuild "is never published (its texts fail)" is not added to `pushed` (`flow.py:3451-3461`; `_publish_bundle` is never called). The R1 branch (i) therefore holds it whatever its digest. On the first run, (b) shows nothing that (c) doesn't already show. Only the re-run/terminal-filter path exercises "digest differs". Leg (b), and its `Onto branch` variant, should be asserted on the re-run so the digest comparison is what turns it red→green.
- [x] **Leg (f) hides a `merged.py` behaviour change.** Leg (f) asserts "a test pins that `merged.merged_into` (`merged.py:84`) now digest-checks such a record". The Scope list names no `merged.py` edit. On main, `merged_into` has no digest logic (`merged.py:103-127`), and for a targeted dependent it already rejects every `"stacked"` record via `counts_into` (`merged.py:136`). Two readings:
- [x] **The docstring citation names the wrong function.** Scope says the hold kinds are "documented in `flow_ids`'s docstring, `flow.py:3150-3162`". Those lines are in `_drive_and_act` (`def` at `flow.py:3092`; `holds` documented at `:3154-3168`), not `flow_ids` (`flow.py:3763`). Do could document the new kind in the wrong place. The re-run hold is also raised in `flow_ids`'s terminal filter (`:3851-3856`), which today puts the id only in `skipped` and never touches `holds`. The brief should say that this path must write into the caller's `holds` too, or (a)'s re-run exit 3 has no route to `_results_rc`.
- [x] **The dependencies resolve.** `dependency-state.json` lists 865 and 782 as existing and COMPLETE. The target `eduralph/pdca-harness @ main` is consistent with the `template/src/pdca_harness/` tree. Most file:line citations match main: `publish.py:175-188, 424-432, 437-451, 472, 563-571`; `flow.py:659, 2086, 2399, 3458-3461, 3478-3493, 3567-3570, 3851-3855`; `cli.py:707`; `merged.py:84, 130`; `merge.py:787`. This is not a fault, just a record that the target/prereq leg was checked and holds.
- [x] size backstop — this slice is behaving oversized: 4 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] T5 Judgment — Confirm merged history and closed/rejected work by affected file path against the live repository — the supplied target has one synthetic commit and no remote, so the brief's prior-art assertions cannot be independently confirmed here (review-prior-art.log:1; brief.md:26).
- [x] T5 Judgment — Confirm affected-path merged and closed/rejected prior-art coverage, including the recorded #864 overlap — the brief claims triage, but this target has only one synthetic base commit and no remote or closed-work evidence, so duplication/ordering cannot be independently settled (`brief.md:26`, `reviewer-prior-art.log:1`).
- [x] **When a PR for the branch is already open, the hold can never be cleared, and the step it gives cannot work.** `_no_pr` holds any record with an empty `pr_url` and says only "Publish it with `pdca publish <id>`" (`template/src/pdca_harness/flow.py:2747-2749`). Two common cases leave exactly that record while a PR already exists on the branch:
- [x] T5 Judgment — Confirm prior art by every affected file path against merged history and closed/rejected work, including the #864 overlap, before publication — the supplied copy has one synthetic base commit, no remotes, and no closed-PR evidence, so the brief's claimed search cannot be independently confirmed; `review-prior-art.log:1`, `review-prior-art.log:10`, `brief.md:26`.
- [x] **Scope call: a common iterate path now exits 3 permanently until #928.** In P1 and P4 the accepted patch *is* on an open PR against the target. The brief's definition (ii) ("has an empty `pr_url`") still holds it, and adopting an existing open PR is explicitly out of scope (#928). Before this patch, re-accepting an iterated bundle while its draft PR was open for review exited 0. Now it exits 3 on every re-run, and the only fixes are closing the reviewed PR (which loses its thread) or editing `publish.json` by hand. Even with the [impl] wording fix above, a human should confirm that shipping this hold before #928 lands is acceptable for the iterate-during-review workflow.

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
- Iteration delta (if iterating): Rebuild on a base that holds 912: both change template/src/pdca_harness/flow.py, and 926's branch did not merge onto the line after 912 (wave 3 fold stopped). Conflicts with: 912 is now declared.
- By / date: Eduard Ralph / 2026-11-12

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (#926 sign-off): extend the no-pr carry hold to `Stacks on` dependents — `_runnable` (`flow.py:1329`) holds only plain `Depends on` edges, so a `Stacks on: A` bundle is still built on A's rejected branch (adversary probe P2).
- Follow-up (#926 sign-off): align `merged.counts_into` (`merged.py:159`) with `on_pr_target` on a record with no `repo` field — today a `Depends on (merged)` dependent of such a record waits forever (adversary probe P3).
