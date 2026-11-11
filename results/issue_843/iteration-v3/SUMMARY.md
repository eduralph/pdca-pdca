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

Review #843: add `wave_mode = "none"` for independent draft PRs without wave integration or merging, with dependency refusal and explicit missing-PR holds.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines observable mode, dependency, base-selection, publishing and exit-status outcomes, including legacy-record exceptions; the allowed values match those requirements (brief.md:10; target/template/src/pdca_harness/config.py:742). |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing production changes while retaining the regression tests reproduced forbidden integration/base behavior and absent holds: 25 tests, 22 failures and 3 errors (review-red.log:518; target/template/tests/test_flow_wave_mode_none.py:298). |
| C3 Change | PASS | Changes stay within the third mode and its explicitly scoped record-format exception; existing modes retain failed-create handling, while both publish paths record patch identity (target/template/src/pdca_harness/publish.py:449; target/template/src/pdca_harness/publish.py:597). |
| C4 Verification (red→green) | PASS | Restoring the stash made all 25 regression tests pass; the full driver suite also passes, and reverse-apply checking confirms the reviewed patch was restored intact (review-green.log:209; review-driver-suite.log:2182; gate-logs/C4-verify.log:774). |
| C5 Causal adequacy | PASS | Explicit mode dispatch prevents the unwanted fold itself; tests exercise real Git refs, stale bases, publication failures and digest identity rather than a copied implementation, including the prior failed-rebuild case (target/template/src/pdca_harness/flow.py:4189; target/template/tests/test_flow_wave_mode_none.py:472; target/template/tests/test_flow_wave_mode_none.py:642). |
| T1 Structure | PASS | Scheduling policy remains in waves, publication recovery in publish, and hold reporting in flow; the shared marker reader preserves the existing accessor contract and the Stacks-on fallback (target/template/src/pdca_harness/waves.py:102; target/template/src/pdca_harness/publish.py:829). |
| T2 Shape | PASS | Independently passed docs lint, 70-page render/link audit, six checker tests, relative-link and ADR scans, production-import scanning, and diff whitespace checking; shipped configuration and docs describe the new behavior (review-doc-checkers.log:11; target/docs/07-crosscutting.md:1170; gate-logs/host-ci-docs.log:15). |
| T3 Runtime | PASS | Independently passed 3,052 driver tests and 47 root tests with Copier; release-update coverage is supplied by the frozen log because this synthetic target has no release tags (review-driver-suite.log:2184; review-root-copier.log:7; gate-logs/T3-suite.log:68; gate-logs/T3-suite.log:83). |
| T4 Contribution | N/A | Contribution artifacts are deliberately absent during Check; the logged deferred gate requires the substantive contribution audit at publish (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Confirm the affected-path search against current merged and closed/rejected work still excludes superseding prior art — the brief records that search, but this target has only one synthetic commit and no remotes, preventing independent confirmation (brief.md:26; review-prior-art.log:19). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm the specified legacy-trust and held-sweep tradeoffs meet operational needs, and accept or discharge the unexercised GitHub dependency — real Git was exercised, but gh responses were stubbed, so host-side PR recovery remains unverified (target/docs/07-crosscutting.md:1184; target/template/src/pdca_harness/flow.py:2740; target/template/tests/test_flow_wave_mode_none.py:175). |

Independent evidence and limits:

- The target is readable and matches the patch; no stale-target caveat applies. Production changes were stashed only for the red run and restored before all green checks. No implementation defect was established within the specified contract.
- The legacy exception has a concrete consequence: an accepted rebuild whose publish texts fail exits 3, but repeating the same named-ids command exits 0 when its retained old record has no digest. I reproduced both outcomes (review-legacy-experiment.log:1; review-legacy-experiment.log:3). This follows the brief's explicit trust rule, rather than contradicting its implementation. The human fitness decision should account for that exception to persistent missing-PR reporting.
- The system interpreter could not import Copier. Re-running with the installed Copier interpreter passed the root suite; only the update-compatibility class lacked release tags. The frozen gate actually ran all five update tests successfully (gate-logs/T3-suite.log:68). Its evidence discharges that coverage; the local snapshot limitation is not a patch defect.
- Although the brief lists no external dependencies, no live GitHub API or real gh response was exercised. For a concrete host check, use an accepted bundle in a disposable GitHub-backed instance with `wave_mode = "none"` and command publishing: run `pdca publish <id>` to open its draft, then repeat `pdca publish <id>` while that draft remains open. Expect exit 0, the same URL recorded, and a digest equal to `sha256sum results/issue_<id>/patch.diff`. Run `gh pr view <url> --json baseRefName,headRefName,isDraft,headRefOid` and compare its head to `git ls-remote origin refs/heads/<branch>`; verify the intended base and draft state. No host repository or remote was supplied for this check here.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_843 (wave_mode = "none")

## Refutations

- NEEDS-HUMAN [impl] — The re-run check passes a PR into the wrong base. `template/src/pdca_harness/flow.py:2733-2749` (`_no_pr_why`) trusts any record that has a `pr_url` and a matching `patch_digest`. It never compares the record's `repo`/`base` with the brief's current target, even though it computes that target at `flow.py:2727`. Iteration 1 fixed this same gap for the (f) look-up (`publish.py:449`), but not here. I reproduced it with a scratch test on the real `StackFoldGit` fixture, through `cli.main`:
  - Run 1: `pdca flow A` with A `@ main` opens a PR into `main`.
  - Iterate A, retarget its brief to `@ develop`, rebuild to a byte-identical `patch.diff`, and fail its texts. Run 2 exits **3**, which is correct.
  - Run 3: the same `pdca flow A` exits **0** and prints `To redo it: rm -rf …/issue_A`. Its record is still `base: main` with the `main` PR, while the target is `develop`, so no PR into the target exists.
  
  So the run holds A, but re-running the same command calls it clean. That breaks the brief's goal ("never reported as a clean run by … that command re-run") and puts the `rm -rf` hint back. Cheap fix: for a non-`stacked` record, also require `merged.counts_into(rec, repo_spec, base)` (`merged.py:155`), and hold otherwise. One caveat: the brief's binding definition of "no PR" is digest-only, so the human may decide this is out of scope. The fix is still in the builder's hands.

- NEEDS-HUMAN [human] — When (f) records an existing PR, that PR keeps the earlier attempt's title and body. `template/src/pdca_harness/publish.py:449-455` records the PR and returns 0, with no `gh pr edit`. The commit subject and the `pr-description.md` drafted and T4-gated (T4 is the contribution-text gate) for this rebuild never reach it. Concrete case: iterated bundle A has old draft PR #7, whose title and body describe approach 1. The rebuild uses approach 2 and is force-pushed to `fix/A`. `gh pr create` is refused, the look-up records #7, the run exits 0, and #7 now shows approach-2 code under approach-1 text. The one stderr line does not mention this. Before this patch the same case failed loudly (rc 1). The brief rules (f) without asking for the text to be updated, so whether to edit the PR's title and body, or at least say on stderr that they are stale, is a scope decision.

- `docs/07-crosscutting.md:1187` says that under `"none"`, `$PDCA_VERIFY_BASE` uses the target base. In fact `gates.py:570-575` leaves `$PDCA_VERIFY_BASE` unset and exports `$PDCA_BRIEF_BASE`. The test pins exactly that (`template/tests/test_flow_wave_mode_none.py:699-700`: `UNSET, UNSET, origin/main`). A verifier that reads only `$PDCA_VERIFY_BASE` would take the doc at its word. Also, `docs/07-crosscutting.md:1185` says a `--from-csv` sweep exits "0 when every bundle it drove finished". A sweep whose driven bundle is held as "no-pr" exits 3 (`cli.py:755`). Both are doc nits, not gating, and can ride along with any rebuild.

## Attacks that did not land

- **Red→green proof.** I re-ran `tests.test_flow_wave_mode_none` and `tests.test_config_wave_mode` on the patched target: 28 tests, OK. `gate-logs/C4-verify.log:771-773` shows the red leg on 842's base: 22 failures and 3 errors across the 25 new tests. The four guard tests ((e2), (e3), (h), and stack mode keeping a refused `gh pr create`) pass on both sides, as the brief says they should. The tests drive the real `cli.main` → `flow.flow_ids` → `publish.publish` with real git. Only `_drive_wave` and `draft_texts` are stubbed, and the stub records `same_wave`. That is the production path, not a copy.
- **Missed marker readers.** Every reader that takes `cfg` goes through `_wave_marker` or the `gates.py:570` gate. `integrate.py:1313` reads the marker directly, but it is only reached in stack mode. `_point_at_integration` (`flow.py:4108`) also clears the marker under `"none"`.
- **(f) exception safety and base match.** `_open_pr_holding` (`publish.py:627-639`) catches the raise, and the record is still written at `publish.py:481`. A PR into another base is rejected (`publish.py:663`).
- **In-run check bypassed.** Act runs before the end-of-run check (`flow.py:4254` vs `:4281`), but it does not move bundle directories. Every bundle accepted in the run goes through `pushed` first (`flow.py:2730`).
- **Refusal side effects.** `check_dep_graph` raises at the top under `"none"` (`waves.py:102-107`), before any build or `gh` call.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #843 (wave_mode = "none")

No correctness bugs found on either lens. Nothing here needs a human or a rebuild. The
round-1 and round-2 carry-forward findings are fixed in the current tree:

- The (f) lookup now matches the PR's base. `baseRefName` is requested and compared at
  `template/src/pdca_harness/publish.py:615-639` and `:663`. gh's own stderr is printed
  before the lookup (`publish.py:436`), and the lookup cannot raise
  (`_open_pr_holding`, try/except around `_existing_pr`).
- `_publish_stacked` writes `patch_digest` (`publish.py:597`), and a test covers it
  (`test_an_onto_branch_commit_records_its_digest_and_an_iterate_of_it_is_held`).
- The `same_wave` guard (`flow.py:4121-4124`, now `== "stack"`) is covered: the stub
  records `same_wave` and the Conflicts-with test asserts `[None, None]` over two waves,
  which would fail with the old `!= "merge"` test.
- In-run, the no-PR check reads `pushed` before the record (`flow.py:2730-2732`,
  called at `:4281-4283`), so a stale record with no digest no longer hides a failed
  publish. `pushed` and `published` are both fresh per run (`flow.py:3869`, `:3872`).
  The legacy no-digest trust path is tested on the re-run side
  (`test_a_record_with_no_digest_is_trusted_with_one_note`).

Other paths I checked and found correct: the found-PR branch leaves `pr_failed` False,
so `publish()` returns 0 and the record is written with that URL and the digest
(`publish.py:449-471`). A `gh pr create` that raises still goes through the same branch
and writes the record (`publish.py:429-433`). `_no_pr_why` returns `""` for close/no-fix
and no-target bundles before it reads `pushed` (`flow.py:2725-2729`). `_publish_bundle`
counts a written record as pushed even when publish returns 1, so a PR-less record ends
on the `pr_url == ""` hold, as intended. Under "none", stale `stack-base` markers are
cleared by `_point_at_integration` (`flow.py:4108`, `integ` is empty), and every
cfg-taking reader ignores them through `_wave_marker` (`publish.py:832`) or the
`gates.py:570` guard.

Minor cleanups (advisory, no action required):

- `template/src/pdca_harness/waves.py:197-200`: `_DEP_FIELDS` lists the same three brief
  readers that `declared_deps` (`waves.py:49-58`) concatenates. The new list needs the
  field names for the refusal message, so the copy has a reason. Building `declared_deps`
  from `_DEP_FIELDS` would keep the two from drifting if a fourth prerequisite field is
  ever added.
- `template/src/pdca_harness/waves.py:202`: `none_mode_edges` takes `cfg` but never uses
  it. This is harmless and matches the `merge_groups(cfg, …)` signature next to it.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Confirm the affected-path search against current merged and closed/rejected work still excludes superseding prior art — the brief records that search, but this target has only one synthetic commit and no remotes, preventing independent confirmation (brief.md:26; review-prior-art.log:19).
- [ ] Validation — fitness-to-purpose — Confirm the specified legacy-trust and held-sweep tradeoffs meet operational needs, and accept or discharge the unexercised GitHub dependency — real Git was exercised, but gh responses were stubbed, so host-side PR recovery remains unverified (target/docs/07-crosscutting.md:1184; target/template/src/pdca_harness/flow.py:2740; target/template/tests/test_flow_wave_mode_none.py:175).
- [ ] The re-run check passes a PR into the wrong base. `template/src/pdca_harness/flow.py:2733-2749` (`_no_pr_why`) trusts any record that has a `pr_url` and a matching `patch_digest`. It never compares the record's `repo`/`base` with the brief's current target, even though it computes that target at `flow.py:2727`. Iteration 1 fixed this same gap for the (f) look-up (`publish.py:449`), but not here. I reproduced it with a scratch test on the real `StackFoldGit` fixture, through `cli.main`:
- [ ] When (f) records an existing PR, that PR keeps the earlier attempt's title and body. `template/src/pdca_harness/publish.py:449-455` records the PR and returns 0, with no `gh pr edit`. The commit subject and the `pr-description.md` drafted and T4-gated (T4 is the contribution-text gate) for this rebuild never reach it. Concrete case: iterated bundle A has old draft PR #7, whose title and body describe approach 1. The rebuild uses approach 2 and is force-pushed to `fix/A`. `gh pr create` is refused, the look-up records #7, the run exits 0, and #7 now shows approach-2 code under approach-1 text. The one stderr line does not mention this. Before this patch the same case failed loudly (rc 1). The brief rules (f) without asking for the text to be updated, so whether to edit the PR's title and body, or at least say on stderr that they are stale, is a scope decision.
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
- [ ] T5 Judgment — Confirm prior art by every affected file path in merged history and closed/rejected work — the brief reports selected-path searches, but this snapshot exposes only one base commit and no PR history, so duplication cannot be independently settled; brief.md:26 and reviewer-scanners.log:3.
- [ ] `template/src/pdca_harness/flow.py:2731-2735` with `:4161-4163` and `:4268`. A run can exit 0 even though it knows it did not publish the accepted work. **Case (I ran it):** A has an earlier attempt's record with a `pr_url` and no `patch_digest`. That means a record from before #865, or **any `Onto branch` record written before this change**, since none of those has a digest. A is rebuilt and accepted, and its publish texts fail this run. The run prints `issue_A — … NOT published this run`, then `note — issue_A's publish record carries no patch digest … it counts as published`, and **exits 0**. That breaks the goal "never reported as a clean run by the `pdca flow <ids>` command that drove it". The builder followed the brief's binding rule that a record with no digest is trusted, so the two rules in the brief collide. The cheap fix is to not trust a no-digest record for an accepted bundle of *this* run that is not in `pushed` (`flow.py:3862`, `:4159`). That changes the 2026-10-30 ruling, so a human has to decide.
- [ ] `template/src/pdca_harness/publish.py:451-455`. The (f) path records the branch's old open PR as the bundle's PR and returns 0. But it never updates that PR's title or body. No `gh pr edit` exists in `publish.py`. So the PR shows the **rejected attempt's** description over the accepted rebuild's code, while the rebuild's `pr-description.md` (the one T4 just passed) is never posted. Any review or approval already on that PR now sits on different code, with nothing on the PR saying so. The brief rules that the PR is recorded but says nothing about its text. Updating the PR text would add a new write to the host, so this is a scope call.
- [ ] `template/src/pdca_harness/publish.py:458-462` with `flow.py:2728`. Under `"none"` the failure text still says "Open the draft PR by hand, or re-run `pdca publish`". A user who opens the PR by hand is held at exit 3 on every re-run of `pdca flow <ids>`: the record keeps `pr_url == ""`, and `_no_pr_why` only reads files. The hold line does name `pdca publish <id>`, which finds the hand-opened PR through the (f) lookup, so there is a way out. But the printed advice leads to a hold that never clears on its own. The brief told the builder to keep this text as it is ("the existing text … stand"), so changing the wording under `"none"` needs a human's OK. Low severity.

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
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — The re-run check passes a PR into the wrong base. `template/src/pdca_harness/flow.py:2733-2749` (`_no_pr_why`) trusts any record that has a `pr_url` and a matching `patch_digest`. It never compares the record's `repo`/`base` with the brief's current target, even though it computes that target at `flow.py:2727`. Iteration 1 fixed this same gap for the (f) look-up (`publish.py:449`), but not here. I reproduced it with a scratch test on the real `StackFoldGit` fixture, through `cli.main`:. Deferred, not addressed here: 11 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 9 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
