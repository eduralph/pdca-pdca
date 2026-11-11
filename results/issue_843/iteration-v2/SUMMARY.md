# Result — issue 843 / wave-mode-none-core

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: On the real-git fixture `StackFoldGit` with `gh` stubbed and the publisher in `command` mode, under `wave_mode = "none"`, runs driven through `flow.flow_ids` unless a leg says otherwise:
  (a) independent A and C publish with `gh pr create --base <target base>`, no `pdca-integration/*` branch reaches origin, no bundle has a `stack-base` file or a base of its own (`_base_plans` / `_bundle_bases` do not run), `_carry_finished` does not run, and neither `gh pr ready` nor `gh pr merge` is called; the run exits 0;
  (b) `Config.load` accepts `"none"`: no exception, nothing on stderr, `cfg.wave_mode == "none"` (red on 842's result, where it raises `ValueError`, see above); an unknown value such as `"bogus"` still raises as 842 made it, with `stack | merge | none` in the message;
  (c) `pdca flow <ids>` over a batch where any bundle declares `Depends on`, `Depends on (merged)` or `Stacks on` — to an in-batch bundle OR to an out-of-batch COMPLETE/archived one — is refused before anything is built, exit 2, with a message naming the bundle, the edge, and `"stack"` or `"merge"` as the way out (`waves.check_dep_graph` raises `DependencyGraphError`, exit 2 at `cli.py:673-679`). Deliberately with no carve-out for a satisfied prerequisite: under `"none"` nothing puts a prerequisite's unmerged work on the dependent's base, so refusing is the safe answer until 844 replaces this refusal with a hold. (c2) The `--from-csv` sweep and split-child adoption go through `waves.partition_schedulable` (`flow.py:3327`, `:2164-2180`): there the same reason HOLDS the bundle (named on stderr, left in flight) instead of raising, as an unresolved dependency is held today, and the sweep's exit code follows its existing rule for held bundles (an all-held sweep returns `{}` → 0, `flow.py:3337-3340`, `cli.py:732`; a held adopted child exits 0, `flow.py:2320-2326`) — unchanged by this bundle and stated in the docs. (c3) `pdca waves` under `"none"` with such an edge prints `unschedulable:` + the same message and exits 1 (`cli.py:1096-1098`), as for any `DependencyGraphError`;
  (d) `pdca publish` of a bundle with a leftover `stack-base` file cuts from and opens its PR against the target base; and every other reader of the marker ignores it under `"none"`: the Do worktree base (`worktree.py:96-98`), `$PDCA_VERIFY_BASE` (`gates.py:568-570`) and the drift base (`drift.py:67-69`) resolve to `<base_remote>/<base>`. ONLY the marker file is ignored. The accessors `read_stack_base(d)` / `_read_stack_base(d)` (`publish.py:683`, `:689`) take no `cfg`, so they keep their one-argument signature (callers such as `test_verify_base.py:219` and `integrate.py:956` are untouched) and the mode is gated at each of the four callers: `publish.py:236` (`wave_base`), `gates.py:568`, and the `_read_stack_base(d)` term inside `_stack_base_branch` (`publish.py:759`), through which `worktree.py:96` and `drift.py:67` read. The `or _stacks_on_branch(cfg, d)` fallback in `_stack_base_branch` is NOT changed: a `Stacks on` bundle keeps the same base in Do, verify, drift and direct publish (`publish.py:238`), so the test base and the deploy base cannot split (`gates.py:528-530`) — 844 redefines `Stacks on` under `"none"`, and inside the flow (c) refuses it anyway. `integrate.py:956` sits in `_member_cut_point`, a fold-path helper reached only under `"stack"`, and is left alone;
  (e) a bundle whose `gh pr create` fails exits 3 with hold kind `"no-pr"`, and so does the same `pdca flow <ids>` command re-run, including `pdca flow <id> <new-id>` (the terminal-bundle paths `flow.py:1739`, `:3459` re-check the record); it does not exit 0. The hold line names the remedy — it contains `pdca publish <id>` — and on the re-run it REPLACES the COMPLETE hint of `_terminal_hint` (`flow.py:1739`, printed at `:3460-3462`): the `rm -rf` text is not printed for a `"no-pr"` hold, since the fix is to publish, not to destroy accepted work. The test asserts both: `pdca publish <id>` in stderr and `rm -rf` absent. The same holds for an iterated bundle whose texts fail, so its accepted rebuild is on no PR while the old PR still holds rejected work (the digest differs). (e2) A close/no-fix bundle and a no-target bundle are not `"no-pr"` holds: the run exits 0 with them. (e3) A `--from-csv` sweep re-run does not see a COMPLETE bundle (its resume set excludes terminal states) and so cannot report it; the docs say the re-check is the named-ids command's;
  (f) UNDER `"none"` ONLY: an iterated bundle whose old draft PR is still open, when `gh pr create` refuses a second PR. `publish()` then looks the branch's open PR up through `_existing_pr` (`publish.py:580`, with the same `pr_list` command it already built at `:492` and used at `:526`). If one is found: `publish.json` records its URL and the digest, `publish()` prints one stderr line naming that PR as the one now holding the pushed work (not the "`gh pr create` FAILED — no draft PR was opened … This is NOT done" text of `publish.py:427-431`), and returns 0 — the bundle is clean, the flow prints no "publish did not complete" line (`flow.py:662-663`), a direct `pdca publish <id>` of it exits 0, and the run exits 0. If none is found, or the lookup raises: the record is still written with `pr_url == ""`, the existing text and return code 1 stand, and the bundle is a `"no-pr"` hold as in (e). The lookup MUST be exception-safe: `_existing_pr` calls `subprocess.run` with no guard (`publish.py:588`), and the record write at `:450` must still happen when `gh` is missing, else a pushed branch ends with no `publish.json` and `_publish_bundle` reports "not pushed" — the #632 failure. The test covers three cases: a PR found (URL recorded, rc 0, no "no draft PR was opened"); `gh pr list` returning no match (rc 1, `pr_url == ""`, the (e) hold); and a stub whose `gh pr create` AND `gh pr list` both raise `FileNotFoundError` (`publish.json` exists, `pr_url == ""`, rc 1). `template/tests/test_publish_slice.py:379` and `template/tests/test_flow_publish_raise_after_push.py:134` (whose stub raises only on `gh pr create`, `:114-117`) pin `pr_url == ""` for the no-PR case and stay as they are. Under `"stack"` and `"merge"` nothing in this leg applies: a refused `gh pr create` still records `""` and returns 1, because `merge.py:545-550` reads a recorded `pr_url` as permission to ready and merge, and `merge_wave` (`merge.py:132-141`) never sees publish's return code — recording the old PR's URL there would open a new path to an unattended merge;
  (g) `pdca waves` under `"none"` prints `none mode` and not "each wave builds on the prior's accepted work" (`cli.py:1099-1100`);
  (h) a dry run (stub publisher or `--no-publish`) asks no host and reports nothing about missing PRs;
  (i) `"stack"` and `"merge"` suites stay green (the only change they see: the digest key in both record writers, plus the legacy-record note).
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: 

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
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

Review adding `wave_mode = "none"` so independent bundles publish against their target bases without wave integration, while unpublished accepted work remains visibly held.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The binding contract distinguishes dependency refusal, publish holds, dry runs and legacy records, with observable exit codes and explicit exclusions; brief.md:6 and brief.md:9. |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing production changes reproduced rejected configuration, unwanted integration/base selection and missing publish holds: 70 tests, 21 failures and 4 errors, with no import failure; reviewer-red.log:177 and reviewer-red.log:508. |
| C3 Change | PASS | The changes stay within the declared mode, record and documentation scope; recovery checks the PR base and preserves the pushed-branch record on lookup exceptions; template/src/pdca_harness/publish.py:449, template/src/pdca_harness/publish.py:633 and template/src/pdca_harness/publish.py:663. |
| C4 Verification (red→green) | PASS | Independent red→green is established: the stashed production tree fails, the patched selection passes all 70 tests, and the restored patch passes the full driver suite; reviewer-red.log:510, reviewer-green.log:203 and reviewer-driver-suite.log:2176. |
| C5 Causal adequacy | PASS | Explicit stack-only dispatch removes unwanted wave work, and accepted-patch digests prevent false clean results after an unpublished rebuild; this is mode selection rather than a capability probe masking a load-time cause; template/src/pdca_harness/flow.py:3949, template/src/pdca_harness/flow.py:3972 and template/src/pdca_harness/flow.py:2736. |
| T1 Structure | PASS | Shared marker and dependency-edge helpers keep the relevant paths consistent without changing the one-argument marker accessors or the legacy parent-branch fallback; template/src/pdca_harness/publish.py:829, template/src/pdca_harness/publish.py:832 and template/src/pdca_harness/waves.py:204. |
| T2 Shape | PASS | Independent whitespace checking, docs lint and the 70-page render/link audit pass, consistent with both frozen documentation gates; reviewer-scanners.log:2, reviewer-docs-lint.log:1, reviewer-docs-render.log:3 and gate-logs/host-ci-docs.log:14. |
| T3 Runtime | PASS | Independent offline driver execution passes 3,051 tests (2 skipped); frozen evidence also shows all 52 root tests passing, including render/update coverage; reviewer-driver-suite.log:2176, gate-logs/T3-suite.log:39 and gate-logs/T3-suite.log:83; local root-run limitation is recorded below. |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check; the substantive contribution audit must rerun at publish, so this deferred row is not a verified contribution verdict; gate-logs/T4-contribution.log:10. |
| T5 Judgment | NEEDS-HUMAN | Confirm prior art by every affected file path in merged history and closed/rejected work — the brief reports selected-path searches, but this snapshot exposes only one base commit and no PR history, so duplication cannot be independently settled; brief.md:26 and reviewer-scanners.log:3. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Approve the strict refusal of already-satisfied dependencies, legacy-record trust and all-held sweep success for the intended workflow, and confirm the unavailable split-proposal rulings — these policy choices determine whether the feature meets the intended safety and usability goals; docs/07-crosscutting.md:1181, docs/07-crosscutting.md:1184, docs/07-crosscutting.md:1200 and brief.md:56. |

Source citations above are relative to `$PDCA_TARGET` (`target/`); review and frozen logs are relative to this directory. The target was readable and matched the patch: reverse-apply checking succeeded after the production stash was restored. No new implementation defect was found.

The independent selected-test command was `cd target/template && PYTHONPATH=src python3 -m unittest tests.test_config_wave_mode tests.test_flow_out_of_batch_prereq_hold tests.test_flow_wave_mode_none`. Only production changes were stashed for the red leg, leaving the tests available; restoration succeeded. The full restored-tree command was `PYTHONPATH=src python3 -m unittest discover -s tests`. Tests used scratch storage inside this review directory.

The local root entry point, `python3 -m tests.run_root_suite`, exited 77 because this interpreter cannot import `copier`; its skipped coverage is not counted as passing (reviewer-root-suite.log:6). The frozen root log does show actual render and update tests executing successfully, followed by 52 passing tests (gate-logs/T3-suite.log:39 and gate-logs/T3-suite.log:83). This is a local host limitation, not a reproduced patch failure or an unmet dependency in the frozen gate run.

Instance-specific scanner wrappers were unavailable here; their frozen logs were read. Independent AST inspection confirmed production imports in the affected tests (reviewer-scanners.log:1), and the tests exercised real Git through the CLI and publisher with the specified `gh` stub (template/tests/test_flow_wave_mode_none.py:19). Live GitHub behavior was not exercised. No additional `INTEGRATION.md` was supplied, so any project-specific human-only checklist there remains outside this report's evidence.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue #843 (`wave_mode = "none"`)

**Evidence re-run.** I re-ran the bundle tests on a scratch copy of `$PDCA_TARGET`, once with the
patch and once with `template/src` reverted to the base. With the patch: 27/27 pass. Reverted:
21 failures and 4 errors. That matches `gate-logs/C4-verify.log`, and the guard legs (e2, e3, h,
the stack-mode (f) guard) pass both times, as the brief says they should. The tests drive the
real `cli.main` → `flow.flow_ids` → real `publish.publish` over real git. Only `_drive_wave`,
`draft_texts` and `gh` are stubbed, and the `gh pr list` stub answers only the `--json` fields
it is asked for, so the base check in (f) is really exercised. I found no tautology and no
copy of production code.

**What I tried and could not break:**
- Every `wave_mode` check in `src/`. The leftover `!= "merge"` tests at `publish.py:258` and
  `:852` can no longer fire under `"none"`, because `_wave_marker` (`publish.py:832-842`)
  returns `""` there.
- All four marker readers, which the tests cover.
- `same_wave` is `None` under `"none"`, now asserted.
- `_open_pr_holding` (`publish.py:627-639`): it is exception-safe and matches `baseRefName`.
- A `gh pr create` that returns rc 0 with no URL: the bundle is held at exit 3, and
  `pdca publish` fixes it through the lookup.
- The `issue_`-prefixed id keys in `holds` / `skipped`.
- Whether the Act step moves bundles before the end-of-run check: archiving is manual only.

None of these failed.

## Findings

- NEEDS-HUMAN [human] — `template/src/pdca_harness/flow.py:2731-2735` with `:4161-4163` and
  `:4268`. A run can exit 0 even though it knows it did not publish the accepted work. **Case
  (I ran it):** A has an earlier attempt's record with a `pr_url` and no `patch_digest`. That
  means a record from before #865, or **any `Onto branch` record written before this change**,
  since none of those has a digest. A is rebuilt and accepted, and its publish texts fail this
  run. The run prints `issue_A — … NOT published this run`, then
  `note — issue_A's publish record carries no patch digest … it counts as published`, and
  **exits 0**. That breaks the goal "never reported as a clean run by the `pdca flow <ids>`
  command that drove it". The builder followed the brief's binding rule that a record with no
  digest is trusted, so the two rules in the brief collide. The cheap fix is to not trust a
  no-digest record for an accepted bundle of *this* run that is not in `pushed`
  (`flow.py:3862`, `:4159`). That changes the 2026-10-30 ruling, so a human has to decide.
- NEEDS-HUMAN [human] — `template/src/pdca_harness/publish.py:451-455`. The (f) path records
  the branch's old open PR as the bundle's PR and returns 0. But it never updates that PR's
  title or body. No `gh pr edit` exists in `publish.py`. So the PR shows the **rejected
  attempt's** description over the accepted rebuild's code, while the rebuild's
  `pr-description.md` (the one T4 just passed) is never posted. Any review or approval already
  on that PR now sits on different code, with nothing on the PR saying so. The brief rules
  that the PR is recorded but says nothing about its text. Updating the PR text would add a
  new write to the host, so this is a scope call.
- NEEDS-HUMAN [human] — `template/src/pdca_harness/publish.py:458-462` with `flow.py:2728`.
  Under `"none"` the failure text still says "Open the draft PR by hand, or re-run
  `pdca publish`". A user who opens the PR by hand is held at exit 3 on every re-run of
  `pdca flow <ids>`: the record keeps `pr_url == ""`, and `_no_pr_why` only reads files. The
  hold line does name `pdca publish <id>`, which finds the hand-opened PR through the (f)
  lookup, so there is a way out. But the printed advice leads to a hold that never clears on
  its own. The brief told the builder to keep this text as it is ("the existing text … stand"),
  so changing the wording under `"none"` needs a human's OK. Low severity.

Apart from the three items above, I could not break the fix: the red→green proof, the
production path, the mode checks, the marker readers, and the (f) base and exception handling
all held up. The reviewer's pass is justified on the implementation. The open questions are
about the brief's rules, not the code.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 843 (`wave_mode = "none"`)

Both lenses found no blocking defect. The four implementation findings carried over from
round 1 are fixed in this patch:

- The (f) lookup now matches on `baseRefName` (`template/src/pdca_harness/publish.py:615-616`, `:659-663`).
- `gh`'s stderr is printed first (`publish.py:436`).
- The `same_wave` argument is recorded and asserted to be `None` (`template/tests/test_flow_wave_mode_none.py:210`, `:327`).
- New tests cover the `Onto branch` record digest (`test_flow_wave_mode_none.py:430`, `:612`) and the legacy no-digest record (`:452`).

The gates pass (T3: driver suite 3051 tests OK). The remaining items are small.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/flow.py:2729-2735` together with `flow.py:4268`. In-run, the no-PR check reads only `publish.json`, so it ignores what this run already knows. Take a COMPLETE bundle whose old record has a `pr_url` but no `patch_digest` (written before #865). If it is rebuilt and its publish fails this run before the push (texts not ready at `flow.py:4152`, or a failed apply), it is not in `pushed`. `_no_pr_why` still trusts the stale record ("counts as published"), and the run exits 0 while the accepted rebuild is on no PR. The brief rules that a digest-less record is trusted. That ruling fits a re-run, but inside the run the drive knows this bundle's publish failed. The fix is cheap: treat "in `to_publish` but not in `pushed`" as a no-PR hold before reading the record. Only long-lived, pre-#865 bundles can hit this, so the risk is low.
- `template/src/pdca_harness/flow.py:2719` with `:2736-2738`. `merged.has_patch` returns `None` for a `patch.diff` it cannot read (`merged.py:253-263`). That case falls through to the digest compare, and `patch_hash` returns `None` there too. The hold is the safe outcome, but the message says "its PR … holds another attempt", which is wrong: the real cause is that the patch cannot be read. A separate message for `now is None` would point the operator at the right fix. This is a wording issue, not a correctness bug.
- `template/src/pdca_harness/publish.py:477-481` with `:479-489`. When the (f) lookup finds the open PR, publish goes on to print "Draft PR prepared on … STOP: review CI, then mark it ready". The PR it found may no longer be a draft, because a human may have marked it ready since. The wording overstates what the code knows, and it is cosmetic only. No change is needed unless the human wants the message to say "PR recorded".
- Reuse note: `waves.none_mode_edges` re-reads the three brief fields itself (`template/src/pdca_harness/waves.py:675-695`), while `declared_deps` (`waves.py:49-57`) already returns their union. The per-field split is there so the message can name each edge (`Depends on: A`), so the duplication is justified. No action needed.
- Correctness of the core changes looks right:
  - The mode gates switch from `!= "merge"` to `== "stack"` (`flow.py:3949`, `:3967`, `:3972`, `:4113`, `:4180`).
  - `_wave_marker` gates the marker at every reader that has a `cfg` (`publish.py:244`, `:827`, `:869`; `gates.py:570`). The `Stacks on` fallback is kept.
  - `_open_pr_holding` swallows exceptions, so the record write still happens when `gh` is missing (`publish.py:548-554`).
  - The terminal-path hold replaces the `rm -rf` hint (`flow.py:4584-4591`).
  - `_point_at_integration` clears a leftover marker under `"none"`, because `integ` stays empty there (`flow.py:1642-1648`, `:4098`).
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Confirm prior art by every affected file path in merged history and closed/rejected work — the brief reports selected-path searches, but this snapshot exposes only one base commit and no PR history, so duplication cannot be independently settled; brief.md:26 and reviewer-scanners.log:3.
- [ ] Validation — fitness-to-purpose — Approve the strict refusal of already-satisfied dependencies, legacy-record trust and all-held sweep success for the intended workflow, and confirm the unavailable split-proposal rulings — these policy choices determine whether the feature meets the intended safety and usability goals; docs/07-crosscutting.md:1181, docs/07-crosscutting.md:1184, docs/07-crosscutting.md:1200 and brief.md:56.
- [ ] `template/src/pdca_harness/flow.py:2731-2735` with `:4161-4163` and `:4268`. A run can exit 0 even though it knows it did not publish the accepted work. **Case (I ran it):** A has an earlier attempt's record with a `pr_url` and no `patch_digest`. That means a record from before #865, or **any `Onto branch` record written before this change**, since none of those has a digest. A is rebuilt and accepted, and its publish texts fail this run. The run prints `issue_A — … NOT published this run`, then `note — issue_A's publish record carries no patch digest … it counts as published`, and **exits 0**. That breaks the goal "never reported as a clean run by the `pdca flow <ids>` command that drove it". The builder followed the brief's binding rule that a record with no digest is trusted, so the two rules in the brief collide. The cheap fix is to not trust a no-digest record for an accepted bundle of *this* run that is not in `pushed` (`flow.py:3862`, `:4159`). That changes the 2026-10-30 ruling, so a human has to decide.
- [ ] `template/src/pdca_harness/publish.py:451-455`. The (f) path records the branch's old open PR as the bundle's PR and returns 0. But it never updates that PR's title or body. No `gh pr edit` exists in `publish.py`. So the PR shows the **rejected attempt's** description over the accepted rebuild's code, while the rebuild's `pr-description.md` (the one T4 just passed) is never posted. Any review or approval already on that PR now sits on different code, with nothing on the PR saying so. The brief rules that the PR is recorded but says nothing about its text. Updating the PR text would add a new write to the host, so this is a scope call.
- [ ] `template/src/pdca_harness/publish.py:458-462` with `flow.py:2728`. Under `"none"` the failure text still says "Open the draft PR by hand, or re-run `pdca publish`". A user who opens the PR by hand is held at exit 3 on every re-run of `pdca flow <ids>`: the record keeps `pr_url == ""`, and `_no_pr_why` only reads files. The hold line does name `pdca publish <id>`, which finds the hand-opened PR through the (f) lookup, so there is a way out. But the printed advice leads to a hold that never clears on its own. The brief told the builder to keep this text as it is ("the existing text … stand"), so changing the wording under `"none"` needs a human's OK. Low severity.
- [ ] `template/src/pdca_harness/flow.py:2729-2735` together with `flow.py:4268`. In-run, the no-PR check reads only `publish.json`, so it ignores what this run already knows. Take a COMPLETE bundle whose old record has a `pr_url` but no `patch_digest` (written before #865). If it is rebuilt and its publish fails this run before the push (texts not ready at `flow.py:4152`, or a failed apply), it is not in `pushed`. `_no_pr_why` still trusts the stale record ("counts as published"), and the run exits 0 while the accepted rebuild is on no PR. The brief rules that a digest-less record is trusted. That ruling fits a re-run, but inside the run the drive knows this bundle's publish failed. The fix is cheap: treat "in `to_publish` but not in `pushed`" as a no-PR hold before reading the record. Only long-lived, pre-#865 bundles can hit this, so the risk is low.
- [ ] **Leg (f) changes merge-mode behaviour, which the brief says it does not do.** The brief rules (f) "in every mode" as a "record change", and leg (i) says the only changes `"merge"` sees are "the digest key and the (f) record". But `merge.py:545-550` treats that record as a control input: `if not pr_url` prints "COMPLETE but has no recorded PR" and stops the wave. Today an iterated bundle whose `gh pr create` is refused records `""`, so a merge-mode wave stops there. With (f) it records the old PR's URL, and `_merge_one` goes on to ready and merge that PR, even though `publish` returned 1. `merge_wave` (`merge.py:132-141`) never sees that return code. So a mode with unattended merges gains a new path to a merge, and no leg tests it. Either scope the (f) URL to `"none"`, which also removes a change `"none"` does not need in the other two modes, or rule the merge-mode change explicitly and add a leg for it.
- [ ] **The (f) lookup can undo #632 while the pinned test stays green.** (f) calls `_existing_pr` when `gh pr create` fails. That includes the path at `publish.py:418-422`, which catches any raise "after the push" (`gh` not installed) so the record still gets written. `_existing_pr` calls `subprocess.run` with no guard (`publish.py:588`), so with `gh` missing it raises `FileNotFoundError` before the record write at `publish.py:450`. The result is no `publish.json` for a pushed branch, and `_publish_bundle` then reports "not pushed" (`flow.py:661-665`), which is the #632 failure. The brief says `test_flow_publish_raise_after_push.py:134` "stay[s] as" it is, but that test's stub raises only on `gh pr create` and returns OK for every other command (`:114-117`), so it cannot catch this. The brief should require the lookup to be exception-safe and add a case where `gh pr list` raises as well.
- [ ] **Under (f) a clean run prints that it failed.** (f) keeps return code 1 and says the bundle is then "clean", with the run exiting 0. No leg changes the messages on that path. stderr will still say "`gh pr create` FAILED — no draft PR was opened ... This is NOT done" (`publish.py:427-431`) and "COMPLETE but publish did not complete (rc 1) — NOT published; run `pdca publish`" (`flow.py:662-663`). Following that advice repeats the same failure, and a direct `pdca publish` keeps exiting 1 on a healthy bundle. The brief should rule the wording for the case where a PR exists, and what a direct `pdca publish` returns, and assert the wording in (f). The existing assertion at `test_flow_publish_raise_after_push.py:140` applies only when no PR exists.
- [ ] **Leg (d) cannot be built as written, and its wording conflicts with the scope section.** It says all four readers go through `read_stack_base` / `_read_stack_base` / `_stack_base_branch`, "which return nothing under `none`". There are two problems:
- [ ] **Leg (e) tells the operator to delete the accepted bundle.** On a re-run the COMPLETE bundle goes through the terminal path, which prints `_terminal_hint`: "already complete — nothing to run. To redo it: rm -rf {d}" (`flow.py:1739`, printed at `:3460-3462`). The brief adds a `"no-pr"` re-check at that same point, but does not rule what the hold says or that this hint must be replaced. An exit 3 alongside "rm -rf" points the operator at destroying accepted work when the fix is `pdca publish <id>`. (e) should require the hold line to name that remedy, require the hint to be suppressed for this case, and assert both.
- [ ] **The falsifiability claim is too broad.** It says "(c)–(h) fail because none of the mode's behaviour exists". Some of those legs should pass before the change:
- [ ] **The docs list misses the two pages that state this contract, and some citations are wrong.**
- [ ] **The tracker record could not be checked, so the rulings are unverified.** `notes.json` and `sources/` are absent from this run's inputs; only `brief.md` and `dependency-state.json` were present. `results/issue_464/split-proposal.md` is not in the target either (only the template `template/templates/split-proposal.md.tpl`). Three things therefore rest only on the brief's own account, and the human should confirm them at sign-off: the 2026-10-30 rulings (fail rather than fall back; trust a legacy record with no digest), the no-carve-out refusal in (c), and the existence of the parent-thread context in #843/#464.
- [ ] **The dependency resolves, but everything said about 842 is a forecast.** `dependency-state.json` shows 842 exists and is `PLANNED`, so `Depends on: 842` is valid and the target `main` is plausible. It has not been built, though. The target has no `template/tests/test_config_wave_mode.py` and no validation at `config.py:733`, so leg (b)'s exact message, the test this bundle edits, and "path:line on 842's fold" are all unconfirmed, and the line citations are against `main`. If 842's accepted form differs, (b) needs revising; the brief should say to re-check these when 842 lands.
- [ ] T5 Judgment — Confirm affected-path prior art across merged history and closed/rejected work — the disposable target contains one synthetic commit and no remotes, so the brief's five-path search cannot be independently corroborated or extended to gates.py and merged.py; brief.md:26, target/template/src/pdca_harness/gates.py:570, target/template/src/pdca_harness/merged.py:56.
- [ ] The run that built a bundle can still exit 0 when it knows it pushed nothing. See `template/src/pdca_harness/flow.py:2731` (an old record with no digest is trusted) and `flow.py:4268` (the end-of-run check reads only `publish.json`, never this run's `pushed` set). Concrete case, reproduced on the fixture: bundle A has an earlier attempt's record with a `pr_url` and no `patch_digest`, as every record written before #865 does, and as every `Onto branch` record written before this patch does. A is rebuilt and accepted under `"none"`, and its publish texts fail T4. The run prints `flow: issue_A — publish texts not ready … NOT published this run` (`flow.py:4162`), then `…carries no patch digest… it counts as published`, and **exits 0**. The same happens when the host-CI gate, `git apply` or `_check_repo` fails before the push. This follows the letter of the brief's no-digest ruling, but it breaks the goal's "never reported as a clean run by the `pdca flow <ids>` command that drove it". In this case the record is not unconfirmable: the run has direct evidence that nothing was pushed. A human should rule whether the no-digest ruling covers the in-run case. If it does not, the fix is small: in `_drive_and_act`, hold `"no-pr"` any accepted bundle with a patch and a target that is not in `pushed`, whatever its old record says.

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — `template/src/pdca_harness/flow.py:2729-2735` together with `flow.py:4268`. In-run, the no-PR check reads only `publish.json`, so it ignores what this run already knows. Take a COMPLETE bundle whose old record has a `pr_url` but no `patch_digest` (written before #865). If it is rebuilt and its publish fails this run before the push (texts not ready at `flow.py:4152`, or a failed apply), it is not in `pushed`. `_no_pr_why` still trusts the stale record ("counts as published"), and the run exits 0 while the accepted rebuild is on no PR. The brief rules that a digest-less record is trusted. That ruling fits a re-run, but inside the run the drive knows this bundle's publish failed. The fix is cheap: treat "in `to_publish` but not in `pushed`" as a no-PR hold before reading the record. Only long-lived, pre-#865 bundles can hit this, so the risk is low.. Deferred, not addressed here: 13 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 9 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
