# Result — issue 782 / same-wave-conflict-refused-at-accept

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: the #395 report: a 13-issue pdca-pdca batch whose wave 0 published four
  draft PRs that conflicted pairwise (all touched `config.py`, no `Conflicts with`
  declared); the fold then stopped the run with nine bundles unbuilt. Since #674 the fold
  holds the conflicting bundle instead of stopping, but only after both PRs are open.
- Success criterion: on the real-git `StackFoldGit` fixture
  (`template/tests/test_integrate_stack_bases.py:126`), `gh` stubbed, publisher in `command`
  mode. Every accept goes through the real `flow._drive_wave` → `flow._apply_decision`
  path, and every run goes through `flow.flow_ids` (not a hand-built call into
  `_drive_and_act`, so a COMPLETE id is skipped and carried exactly as in production):
  Do+Check stubbed, the decision written to `leaves.SIGNOFF_DECISION`, nothing calls
  `signoff.record(... "accept")` directly. A later wave exists in every leg except (g).
  `holds` below means the `holds=` dict `cli._flow` passes into `flow.flow_ids` →
  `flow._drive_and_act` (cli.py:667) and on to `cli._results_rc` (:707) — the one the driver
  writes, never a test-local dict. The stubbed `flow._build_all` writes each bundle's
  `patch.diff` from the SAME `changes[iid]` content the reused `_publish_bundle` stub
  pushes (`test_flow_same_wave_conflict.py:131-139`), so the trial and the fold see the
  same change and legs (a)/(b) test the rule, not the fixture. Legs (a)–(d), (e2)–(j) are
  the round-3 legs, reviewed clean; keep their tests. (e), (k) and the messages are amended;
  (e5) is new.
  - (a) A and B in wave 0, no `Conflicts with`, patches change the same lines of a shared
    file, both carry `accept`. A is COMPLETE, pushed, `gh pr create` called for it. B is
    AWAITING_SIGNOFF; B's §6 has an open row naming A and the shared file, returned by
    `signoff.open_needs_human`. B's branch is not on origin; no `gh pr create` names B;
    `holds` has no entry for B; `cli._results_rc` is 1. A wave-1 bundle that depends on
    neither still builds and completes.
  - (a2) Middle wave: wave 0 = X (a file neither A nor B touches), wave 1 = A and B as in
    (a), wave 2 = one more bundle. After wave 0's fold the target's line holds X. The
    trial for B runs onto that line tip (`pre` = `folded_tips[target]`), not onto
    `origin/main`: B is refused naming A; A is published and folded; X's work is still on
    the line; the wave-2 bundle builds. Assert the trial's `onto` (by the commit it
    merges onto, or by a probe on `integrate._trial`) is the line tip.
  - (a3) Line conflict is not a same-wave conflict: wave 0 = X, wave 1 = B whose patch
    conflicts with X's lines and with no sibling. B's accept is NOT refused by this
    feature (no row of this feature); the fold then handles B as on `main` today.
  - (a4) The check builds each would-be commit where publish cuts its branch: for a wave>0
    bundle, an own-base (#727) bundle and an `Onto branch` bundle, `publish.cut_base`'s ref
    equals the `checkout_base` a dry `publish.publish` would use, and the would-be commit's
    parent and tree equal the branch publish pushes. **(a4-neg, NEW)** The negative holds
    too: for 10 in (e5), after the base move, `git apply --check` of 10's `patch.diff` on
    `publish.cut_base`'s ref fails, and the step publish's own `checkout -B` + `git apply`
    fails at is that `apply` on that ref — so "left out of the trial" and "publish could not
    push it" are the same fact, not two stubs agreeing.
  - (b) A and B change different lines of the same file: both COMPLETE, both published,
    no §6 row.
  - (c) Order independence: with B's decision applied first (B carries a recorded
    decision the pre-apply at flow.py:2900-2905 applies; A's comes from the session), A
    is refused. Exactly one of the pair is COMPLETE and `holds` is empty.
  - (d) Override in the SAME run: after B's refusal, the session ticks B's conflict row
    and writes `accept`. B is accepted and published; the fold holds B as `"conflict"`
    as on `main` (#674). The row is not added twice (`signoff.ensure_needs_human_item`,
    `signoff.py:177-215`).
  - (e) **(amended)** Check cannot run — a failure that is the CANDIDATE's own or the
    check's: A is accepted; then inject, for every later trial, a failure of building the
    candidate's OWN would-be commit (B's `git apply` fails; A's must still build, so the
    fault is keyed on B's patch, not on every `apply`), and separately a failed fetch. B
    (same target as A, sharing NO file with A) is refused with a §6 "check could not
    complete" row whose text names no free-text error cause — no shared-path fallback lets
    it through; stderr names what failed (B's would-be commit / the fetch). A bundle whose
    accept needs no check (no accepted same-wave sibling on its target yet) is accepted and
    published as today. Nothing is accepted on a check that did not complete.
  - (e2) Retry semantics: after (e), the session ticks B's check-failure row and writes
    `accept` while the fault is STILL injected. B is refused again, and its row is
    re-opened unticked (`- [x]` → `- [ ]`, see Design pointers — a writer of its own, since
    `ensure_needs_human_item` leaves a ticked row alone, signoff.py:181). Then clear the
    fault, tick, `accept`: the check runs, finds no conflict, and B is accepted and
    published.
  - (e3) Broken tree: inject `integrate.IntegrationTreeError` (or `_LineBroken`) from the
    trial. The accept is refused under the same retry semantics as (e)/(e2) — the run
    does NOT stop at accept time (stopping there would leave already-accepted siblings
    COMPLETE with no PR). B is never accepted while the fault persists, including after a
    tick. The fold after the wave keeps its existing stop on a broken tree
    (flow.py:3511-3518), unchanged. The first error is chained (`raise … from`) through
    the trial's `finally` resets, and stderr names what failed first.
  - (e4) Stable row key: two check failures with different error messages produce ONE
    row, not two, and a tick on it is honoured by the next attempt (which then re-runs
    the check per e2).
  - (e5) **(NEW, C2)** Base moves under an accepted sibling: wave 0 = 10 (edits line 2 of
    `shared.txt`), 11 (new `eleven.txt`), 12 (new `twelve.txt`); wave 1 = 20, `Depends on:
    12`. After the builds and before any accept, `origin/main` gets a commit that changes
    line 2 of `shared.txt`, so 10's `patch.diff` no longer applies onto its cut ref. All
    three accept, 10 first. 10 is COMPLETE; its publish fails at `git apply` as on `main`
    (publish.py:302-303 → `_publish_bundle` False, flow.py:642), so 10 enters
    `held_unpushed` ("pushed no branch this run") and `holds == {"10": "unpushed"}`. 11 and
    12 are COMPLETE and published: for each, the stderr says 10 was left out of its check
    and why (its would-be commit could not be built), and NEITHER has a "could not
    complete" row nor any row of this feature. 20 builds and completes on the line that
    holds 11 and 12. Exit code as on `main` for an unpushed hold with no dependent in the
    run (3, docs/07-crosscutting.md:792-803). 10's failed publish MUST come from the
    publish steps themselves **(revised, plan review r4)**: for this leg the `_publish_bundle`
    stub runs publish's own `git fetch` + `checkout -B <branch> <cut_base ref>` + `git apply
    patch.diff` (publish.py:301-303) and returns False when the apply fails — the
    `publish_fails` hook is NOT allowed here (it would assert by fiat that the trial's
    "left out" matches publish's "could not push"; the round-3 stub pushes `changes[iid]`
    and never applies `patch.diff`, test_flow_same_wave_conflict.py:131-142). (k) keeps the
    hook: there the partner's publish fails for any reason. (e5b) The same with 11
    sharing line 8 of `shared.txt` with 10's patch: 11 is still accepted (10 is no partner);
    nothing of this feature holds or refuses 11.
  - (e6) **(NEW, plan review r4)** The carve-out's boundary — a tree fault during a
    SIBLING's build refuses, it does not drop the sibling: A accepted; then inject, for B's
    trial, a failure of building A's would-be commit that is not A's own — A's cut ref
    resolves and `git apply --check` of A's patch passes on it, but one later step of A's
    build fails (its `checkout --detach`, or its `apply` after the `--check`, or its
    `commit`; e.g. a wrapper on `integrate._git` that fails that one step for A, or an
    `index.lock` dropped in the integration worktree once the fetch is done). B (same target,
    sharing NO file with A) is refused with the "could not complete" row; stderr names A's
    build step, and NO stderr line says A was left out; nothing is accepted. Clear the
    fault, tick, `accept`: the check runs with A as a partner and B is accepted.
  - (f) The row lives only in SUMMARY §6, not in `assemble.collect_needs_human`
    (`assemble.py:389`) or any Check artifact. Reassemble B's SUMMARY with the driver's
    own assembly step, write `accept`, drive another pass: B is refused again and the row
    is back, unticked.
  - (g) Last wave: the same conflicting A/B as the only wave. Both accepted and
    published, exit code as on `main`.
  - (h) Bounded re-offer: with `max_passes = 20` and B's session stub writing nothing
    after the refusal, B is offered at most one session after the refusing pass
    (`leaves.run_signoff_batch` calls naming B ≤ 2). The wave ends with B
    AWAITING_SIGNOFF; the stderr line names the conflict, the partner and the step, and
    does NOT say "raise [driver].max_passes". A plain C6 refusal keeps today's behaviour.
  - (h2) A session that raises is not counted as B's one more session: count only after
    `run_signoff_batch` returns.
  - (h3) Re-run: on a second `pdca flow` run with B's row still unticked, B is offered one
    session again, then parked with the conflict step — not spun to the pass budget. The
    "offered" record is reset per run, not deleted.
  - (i) In-session iterate-plan on a refused bundle is parked: the session writes
    `iterate-plan` for B; §9 records it, but B is NOT archived, re-planned, rebuilt or
    re-checked in this run (`_apply_decision` applies an iterate-plan immediately today
    even under `apply_now=False`, flow.py:210-211 — this is the one new branch there, for
    a bundle with an open row of this feature), the wave's stuck check does not spin on it,
    and the row / wave-end text says it will be re-planned on the next run. On the next
    `pdca flow` run naming B, B is archived and re-planned first (before the Plan pre-pass,
    `_build_all`, flow.py:526 and the wave layout), then built and offered a fresh session.
    A re-open that fails leaves B parked for that run too (round-2 finding, kept).
  - (i2) In-session iterate-do on a refused bundle is NOT parked: the rebuild may remove
    the overlap, so it runs on the next pass as today (flow.py:2859), its SUMMARY is
    reassembled (the row drops, per f), and the "offered" count starts over for the rebuilt
    attempt, so B gets its own session. If the rebuilt B still conflicts with A it is
    refused again and offered once more (h). `discontinue` on a refused bundle behaves as
    today (DISCONTINUED, no row).
  - (j) Standalone re-plan (regression check on the sibling child 780, which makes
    `cli._signoff` delete `signoff-decision`): refuse B, `pdca signoff B --iterate-plan`,
    re-plan, re-run — B reaches AWAITING_SIGNOFF and gets a fresh session, not
    auto-accepted. 780's fix is on `main` (PR #848, `cli.py:1542` unlinks
    `signoff-decision` before `run_issue`), so this leg is a regression check on the base.
    It must not be made green by a decision cleanup inside this bundle.
  - (k) **(amended, C1)** Partner whose publish fails: A accepted, B refused against A (row
    names A), then A's publish fails (`_publish_bundle` returns False, flow.py:3456; A
    enters `held_unpushed` at the fold, :3486-3493). B stays AWAITING_SIGNOFF with its row
    unticked; nothing accepts B later in this run; the run exits 1 and A is reported as
    unpushed as on `main`. Re-run 2 naming A and B with a PLAIN `accept` for B (no tick): A
    is skipped as terminal and is NOT carried (no pushed branch on record →
    `held_finished`, flow.py:3266); no check runs for B (`integrate.same_wave_clash` is
    never called — no sibling); B's accept is refused by C6 on run 1's still-open row
    (today's "a §6 row is the human's" rule — the stale row itself is the 0.62 follow-up,
    not this slice); B is offered one session, then parked; the parked line and the row
    name A and the step but do NOT mention a PR of A ("once issue_10's PR has merged" is
    forbidden wording — see Messages); B's dependent stays PLANNED; rc 1. Re-run 3 with a
    tick on that row and `accept`: B has no accepted same-wave sibling, so its accept needs
    no check — B is accepted and published, its dependent builds. (Once A is published by
    hand and carried, a conflict between B and A is the fold's #747 case.)
  - (D) **(NEW)** Docs and docstring: docs/07-crosscutting.md's same-wave paragraph and the
    `integrate.same_wave_clash` docstring say "the bundle accepted first is kept, unless an
    earlier override already has the fold holding a bundle of the wave". Judged by T2 and
    review, not C4. Do MAY add the adversary's scenario as a leg (wave 0 = 09 (line 2), 10
    (lines 2 and 8), 12 (line 8); 10 accepted, 12 refused then overridden, 09 then accepted
    with a plain accept; the fold holds 10, `holds == {"10": "conflict"}`) — it documents
    the accepted loophole; it is not required.
  - **Messages (binding, C1):** the conflict row (`_same_wave_conflict_row`), the refusal's
    `step`, the stderr refusal line and the end-of-wave parked line never assert that a
    partner HAS or WILL HAVE a PR. Say "once <partner>'s change is on your base" (or
    equivalent) instead of "once <partner>'s PR has merged into your base". The
    "could not complete" row and step are unchanged. Leg (k) and leg (h) assert the
    wording.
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

Review accept-time refusal of same-wave textual conflicts in non-final stack-mode flow waves, including retry/re-plan recovery and cleanup of ignored files created by the trial.

Source citations below are relative to `$PDCA_TARGET` (`target/`); input artifacts, frozen `gate-logs/`, and independent `review-*.log` evidence are relative to this review directory.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The accept/refuse boundary, sibling exclusions and override behavior are explicit and testable; final-wave and standalone exclusions remain deliberate (docs/07-crosscutting.md:792, docs/07-crosscutting.md:839; input brief.md:593). |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing the tracked fix leaves 34 assertion failures among 144 tests, including the conflicting candidate reaching COMPLETE; no import failures substitute for reproduction (review-red.log:572, review-red.log:1065; template/tests/test_flow_same_wave_accept_trial.py:555). |
| C3 Change | PASS | The changes remain within the authorized accept/refusal lifecycle, shared publish-cut rule and worktree cleanup; the latest carry-forward requests are covered (template/src/pdca_harness/flow.py:212, template/src/pdca_harness/integrate.py:965; input brief.md:594). |
| C4 Verification (red→green) | PASS | Restoring the stash makes all 144 focused tests pass; disabling only cleanup independently reproduces the ignored-file poisoning, so the latest regression test distinguishes the fix (review-green.log:472, review-cleanup-mutation.log:26; template/tests/test_flow_same_wave_accept_trial.py:1169). |
| C5 Causal adequacy | PASS | Removing trial-created paths addresses the persistent-worktree cause while preserving existing ignored files; independent failed-commit/retry probes also pass, and no capability-probe symptom guard was added (template/src/pdca_harness/integrate.py:983, template/src/pdca_harness/integrate.py:1005; review-error-cleanup.log:1). |
| T1 Structure | PASS | Shared cut selection and the existing fold trial rule avoid competing eligibility definitions; decision handling stays in flow and git work stays in integration (template/src/pdca_harness/publish.py:765, template/src/pdca_harness/integrate.py:1041, template/src/pdca_harness/flow.py:283). |
| T2 Shape | PASS | Independent diff-whitespace, docs lint, 70-page render/link audit and six checker tests pass; frozen docs and host-parity logs corroborate the audited tree (docs/07-crosscutting.md:805; gate-logs/T2-docs.log:10, gate-logs/host-ci-docs.log:10). |
| T3 Runtime | PASS | Independent driver discovery passes 2,982 tests (two skips); Copier-dependent root coverage is supported by the frozen run's 52 passing tests, with the local host limitation recorded below (review-suite.log:1975; gate-logs/T3-suite.log:83). |
| T4 Contribution | N/A | Contribution artifacts are intentionally absent at Check; the deferred gate explicitly requires the substantive audit at publish (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Confirm the affected-path merged-history and closed/rejected-work clearance recorded in the brief — this snapshot has one synthetic base commit and no remotes, preventing independent historical confirmation (review-prior-art.log:1, review-prior-art.log:17; input brief.md:532). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm the observed refusal, retry and re-plan workflow suits the intended batch operation — real-git tests establish its mechanics, while operational fitness remains a sign-off decision (docs/07-crosscutting.md:799, docs/07-crosscutting.md:824). |

Independent verification used `cd target/template && PYTHONPATH=src python3 -m unittest tests.test_flow_same_wave_accept_trial tests.test_flow_slice`, first with tracked changes stashed and then restored. The new untracked regression module remained present in both legs. The patch was restored successfully; `git diff --check` passes and no review stash remains.

The cleanup-only mutation produces the precise prior failure: issue_12 stays AWAITING_SIGNOFF because `ten.log` already exists, and its dependent cannot build (review-cleanup-mutation.log:26). With the patch intact, both the generated-file cleanup case and the pre-existing-leftover refusal case pass (template/tests/test_flow_same_wave_accept_trial.py:1097, template/tests/test_flow_same_wave_accept_trial.py:1169). A separate real-git probe injects commit failure after apply: generated `ten.log` is removed, existing `build-cache.log` survives, and retry builds successfully (review-error-cleanup.log:1).

The reviewer host's root-suite rerun exits 77: Copier is installed only as a CLI and is not importable by `/usr/bin/python3` (review-root-suite.log:6). This is a host caveat, not a patch failure or an unexercised dependency in the frozen evidence: that gate explicitly executed render and update-compat cases and passed all 52 root tests (gate-logs/T3-suite.log:39, gate-logs/T3-suite.log:68, gate-logs/T3-suite.log:83). The instance-scoped wrapper scripts are unavailable here; their full captured logs were read. The production-path scanner reports a production-package import (gate-logs/C5-prod-path.log:10), supplemented by the independent behavioral runs above.

Prior-art investigation ran separately for every affected file: seven paths expose only the synthetic base commit, the new test has no history, and `git remote -v` is empty (review-prior-art.log:1). The input brief records path-based merged and closed-unmerged searches plus rejected attempts; their substantive historical clearance remains the T5 human decision. No implementation defect was found.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_782, round 6 (ignored-file cleanup in the same-wave check)

The main fix holds up: I could not show that the round-5 self-poisoning comes back on any
realistic input. I found two problems the builder can fix: one input that breaks the new
cleanup, and one cleanup path no test covers.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/integrate.py:1013` (with `:1001-1002`, `:986`):
  `_remove_added` puts every path the patch adds on one `git clean` command line. That includes
  the new tracked files the would-be commit already holds, not just the ignored leftovers. A
  patch that adds enough files goes over the kernel's argument-size limit (ARG_MAX, 2 MiB here).
  **Concrete failing case, reproduced through the production function:** a `patch.diff` that adds
  45,000 files at paths like `vendor/pkg_0000/module_000000_component.py`. Then
  `integrate._would_be(repo, bundle, "master")` raises `OSError [Errno 7] Argument list too long:
  'git'`. At 20,000 such paths it still works; at about 40,000 it breaks (fewer if the paths are
  longer). The round-5 code built that commit fine, so this is a regression from this round.
  `flow.py:310` catches the error, so the run does not crash. But every accept that has this
  bundle as candidate or sibling is refused "could not complete", and a tick only retries the
  same failure. One large vendoring bundle would block every wave-mate on its target with no way
  through except iterate. This is unlikely in practice, but the fix is cheap. After the commit,
  pass only the paths that are still untracked (most new files are now in the commit), for
  example by intersecting `added` with `git ls-files -z --others --ignored --exclude-standard`.
  Or split the argument list into batches. Add a unit-level test that builds a would-be commit
  from a patch whose added paths total more than ARG_MAX.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/integrate.py:983-985`: no test covers the
  error-path cleanup the round-5 sign-off asked for ("and on the error path"). **Mutation:** I
  replaced `_put_back_after(exc, lambda: _remove_added(wt, d, added))` with `pass`, and all 36
  legs of `test_flow_same_wave_accept_trial` still pass. **Case it guards:** sibling 10's patch adds
  an ignored `ten.log`, then its `git add --all` or `git commit` fails once (as e6 injects, test
  `:1092`). Without that line, `ten.log` stays in the worktree. When the human ticks the row after
  the fault clears, the retry fails again at the real apply ("already exists in working
  directory"), so the tick never clears it. The code is right today, but nothing pins it. Cheap
  fix: in `_tree_fault_while_10_is_built` (test `:1040-1082`), give 10 a `.gitignore` of `*.log`
  and an added `ten.log` for the `"commit"` variant. That leg's existing "once cleared … 11 is
  published" assertions then go red if the error-path cleanup is removed.

## Checks on the red→green evidence (no action needed)

- C4's red leg (`gate-logs/C4-verify.log:919`) reverts the whole feature to `main`, so on its own
  it does not show that this round's new leg is specific to this round's fix. I checked it by
  mutating a copy of the patched source and running the real test file:
  - No cleanup at all (`_remove_added` made a no-op): leg `test_an_ignored_file_a_siblings_patch_adds_is_removed_after_each_build`
    (test `:1169`) fails (`'AWAITING_SIGNOFF' != 'COMPLETE'`).
  - A blanket `git clean -ffdx` instead of the listed paths: the same leg fails on the
    `build-cache.log` assertion (test `:1222`).
  - Dropping the "already on disk" filter (`integrate.py:1002`): leg
    `test_an_ignored_leftover_where_a_siblings_patch_adds_a_file_keeps_it_a_partner` (test `:1097`)
    fails. So the check does not delete a leftover it did not write.

  The new leg runs the production `flow.flow_ids` → `_drive_wave` → `integrate.same_wave_clash`
  path on real git, not a copy.

## Attacks that did not land (tried, could not refute)

- **Renames and copies in `_paths_added`** (`integrate.py:997-1002`): `git apply --numstat -z`
  prints only the new name (git 2.53, checked on a patch with `old.txt => renamed.log`). The
  parse returns `renamed.log`, so a rename into an ignored path is cleaned.
- **Files inside ignored directories** (`logs/`, `build/` patterns) and a `*.log` file at the top
  level: `git --literal-pathspecs clean -ffdx -- <file>` removes each one and leaves other
  ignored files alone. A path that is not on disk returns 0, so a failed atomic apply does not
  turn into an `IntegrationTreeError`.
- **A patch that adds `.gitignore` itself, plus a file the new rule ignores**: `_paths_added` reads
  both before the apply. The committed `.gitignore` is tracked, so `clean` leaves it, and the
  ignored file is removed.
- **A leftover the check did not write**: it is filtered out before the apply
  (`integrate.py:1002`), the real apply then fails, and the leftover is kept. That is fail-closed,
  as ruled, and stderr names the file through `_git_stderr` (`integrate.py:969-972`). The row key
  stays free of the cause (test `:1153`).
- **The `publish.py` refactor** (`publish.py:251`, `:765-775`): `_checkout_base`'s
  `wave_mode != "merge" and wave_base and wave_tip` is the same condition as the old
  `wave_stacked and bool(wave_tip)`. Publish's behaviour does not change.
- **Small leftover (not flagged):** cleaning `build/gen.c` leaves an empty ignored `build/`
  directory, so "leaves nothing behind" (`integrate.py:827-828`) slightly overstates it. An empty
  directory does not block a later apply into it, so I am not filing this.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_782, round 6

Scope: this round's changes against the round-5 sign-off (cleanup of files the check's own `git apply` adds, git's stderr on the failed apply, the `_reset_tree` docstring, and printing the "left out" lines only once the check completes). Earlier rounds' code was reviewed clean and was only skimmed here.

**Result: no correctness bugs found, and nothing for a human to decide.** Three small optional notes follow.

What I checked:

- **The file list from `git apply --numstat -z`** (`template/src/pdca_harness/integrate.py:990-1002`). I ran it on a scratch patch with a rename, an added file under an ignored directory, an added ignored `*.log`, and an added plain file. It prints one `added\tdeleted\tpath` row per file, using the new name for a rename. So `row.split("\t", 2)[2]` reads it correctly. Paths that already exist are filtered out with `os.path.lexists`, so a leftover the check did not write is kept, and the real apply still refuses on it (fail-closed, as round 5 required).
- **The targeted clean** (`integrate.py:1013`). `git --literal-pathspecs clean -ffdx -- <paths>` removed only the listed ignored files. It left tracked and staged files alone and did not touch other ignored files. On the error path, files that were staged but never committed are removed by the reset in `_back_on` that runs next. So no added file survives either path.
- **Error chaining** (`integrate.py:982-984`). The cleanup runs through `_put_back_after`, so a failed cleanup is chained to the first error (`raise … from`), and Ctrl-C is not replaced. This matches how the rest of the patch handles cleanup.
- **The new test** (`template/tests/test_flow_same_wave_accept_trial.py:1169`, `test_an_ignored_file_a_siblings_patch_adds_is_removed_after_each_build`). It builds 10's commit twice in the same worktree with nothing planted, checks that `ten.log` is gone, and checks that an unrelated ignored file (`build-cache.log`) survives. So it tests both sides of "remove only what the check added." The leg with a planted leftover still expects a refusal, and its stderr assertion (`ten.log: already exists in working directory`) covers the round-5 message fix.
- **The gates.** C4 is red without the fix and green with it. T3: 2982 tests OK, 2 skipped.

Optional notes (not NEEDS-HUMAN, builder's call):

- `template/src/pdca_harness/integrate.py:1013` — when a patch adds a file inside an ignored directory (for example `build/out.txt` with `build/` in `.gitignore`), the targeted clean removes the file but leaves the empty `build/` directory. The next `_reset_tree` (`clean -ffd`, no `-x`) does not remove an ignored empty directory either. An empty directory does not block a later `git apply` or merge, so this is cosmetic. Adding the parent directories that `_paths_added` finds missing to the clean would remove it.
- `template/src/pdca_harness/integrate.py:220-225` — `_git_stderr` repeats `_git`'s subprocess call (`integrate.py:214-217`). `_git` could be written as `return _git_stderr(repo, *args)[0]`. This is a small dedup, and leaving it as is is fine.
- `template/src/pdca_harness/integrate.py:965-984` — each sibling build now runs two more git processes (`apply --numstat` and `clean`). That adds to the O(n²) per-accept cost the brief already lists as out of scope (no caching of sibling commits). It doesn't matter at today's wave sizes. I'm only noting it so the 0.62 caching follow-up counts it.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T5 Judgment — Confirm the affected-path merged-history and closed/rejected-work clearance recorded in the brief — this snapshot has one synthetic base commit and no remotes, preventing independent historical confirmation (review-prior-art.log:1, review-prior-art.log:17; input brief.md:532).
- [x] Validation — fitness-to-purpose — Confirm the observed refusal, retry and re-plan workflow suits the intended batch operation — real-git tests establish its mechanics, while operational fitness remains a sign-off decision (docs/07-crosscutting.md:799, docs/07-crosscutting.md:824).
- [x] `template/src/pdca_harness/integrate.py:1013` (with `:1001-1002`, `:986`): `_remove_added` puts every path the patch adds on one `git clean` command line. That includes the new tracked files the would-be commit already holds, not just the ignored leftovers. A patch that adds enough files goes over the kernel's argument-size limit (ARG_MAX, 2 MiB here). **Concrete failing case, reproduced through the production function:** a `patch.diff` that adds 45,000 files at paths like `vendor/pkg_0000/module_000000_component.py`. Then `integrate._would_be(repo, bundle, "master")` raises `OSError [Errno 7] Argument list too long: 'git'`. At 20,000 such paths it still works; at about 40,000 it breaks (fewer if the paths are longer). The round-5 code built that commit fine, so this is a regression from this round. `flow.py:310` catches the error, so the run does not crash. But every accept that has this bundle as candidate or sibling is refused "could not complete", and a tick only retries the same failure. One large vendoring bundle would block every wave-mate on its target with no way through except iterate. This is unlikely in practice, but the fix is cheap. After the commit, pass only the paths that are still untracked (most new files are now in the commit), for example by intersecting `added` with `git ls-files -z --others --ignored --exclude-standard`. Or split the argument list into batches. Add a unit-level test that builds a would-be commit from a patch whose added paths total more than ARG_MAX.
- [x] `template/src/pdca_harness/integrate.py:983-985`: no test covers the error-path cleanup the round-5 sign-off asked for ("and on the error path"). **Mutation:** I replaced `_put_back_after(exc, lambda: _remove_added(wt, d, added))` with `pass`, and all 36 legs of `test_flow_same_wave_accept_trial` still pass. **Case it guards:** sibling 10's patch adds an ignored `ten.log`, then its `git add --all` or `git commit` fails once (as e6 injects, test `:1092`). Without that line, `ten.log` stays in the worktree. When the human ticks the row after the fault clears, the retry fails again at the real apply ("already exists in working directory"), so the tick never clears it. The code is right today, but nothing pins it. Cheap fix: in `_tree_fault_while_10_is_built` (test `:1040-1082`), give 10 a `.gitignore` of `*.log` and an added `ten.log` for the `"commit"` variant. That leg's existing "once cleared … 11 is published" assertions then go red if the error-path cleanup is removed.
- [x] **A candidate with nothing to publish is unsaid, and the fail-closed rule would refuse it forever.** This covers a close-disposition bundle, one with an empty `patch.diff`, and one with no usable target. The target separates these states:
- [x] **The fail-closed rule only covers the trial. It says nothing about the bundle's own record files.** The rule at brief.md:369-372 is worded as "anything not listed that keeps the check from completing". The slice also adds three driver-written records that other paths read:
- [x] **A parked iterate-plan reached by a path other than `pdca flow` is unsaid.** Leg (i) records `iterate-plan` in §9 but does not archive B (brief.md:206-214). The target maps that §9 outcome to `ITERATE_PLAN`, not `AWAITING_SIGNOFF` (`state.py:26`, `:191`, `:386`), and `ITERATE_PLAN` is not in `HALTED` (`state.py:32`). So between runs a parked B looks like an ordinary iterate-plan bundle to every other entry point.
- [x] **The C2 carve-out can let a candidate through when the check itself is broken, and no test leg covers that.** The brief puts the same failure on both sides of the rule:
- [x] **(e5) can pass without testing the premise of the C2 ruling.** The ruling says a sibling left out "will never push" (brief:47-49). (e5) lets the test fake 10's failed publish with "the stub's `publish_fails` hook" (brief:186-188). That hook is not on the target: the reused `_publish_bundle` stub (test_flow_same_wave_conflict.py:131-142) always `return True` and publishes `self.changes[iid]` via `fx._publish`, never `patch.diff`. With the hook, the test asserts by fiat that "the trial dropped 10" matches "publish could not push 10". Leg (a4) checks that cut ref and tree match publish only for bundles that *do* build, never the failing case. Require the other option the brief already allows (the stub runs publish's real fetch/checkout/`git apply` on `patch.diff`), or add a negative (a4) case.
- [x] **The brief changes the tracker's scope but doesn't record it as superseded.** The tracker body (notes.json, Goal) says "The last wave, one-wave runs, **single-issue `flow`** … do not change". The brief makes the rule bind "a one-id `pdca flow <split-parent>` whose adopted children form several waves" (brief:22-23), with its own exit-code wording (rc 0 or 3, brief:381-383). The target supports the mechanics: docs/07-crosscutting.md:796-798, and `_adopt_split_children` at flow.py:3421. But `Supersedes:` (brief:430-437) and the planned tracker comment cover only the C2 narrowing. Two gaps follow:
- [x] **The change is bigger than its one-line Scope description.** Besides the accept-time refusal, Do will:
- [x] size backstop — this slice is behaving oversized: patch is 181 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] T5 Judgment — Confirm prior art by all affected production, documentation, and test paths across merged history and closed/rejected work — this target exposes one synthetic base commit, and the brief records a search by only the earlier test path; review-prior-art.log:1, brief.md:265.
- [x] T5 Judgment — Confirm semantic distinctness from rejected #395 designs — affected-path searches cover merged and closed work, including related fold-time fixes, but the rejected local iterations are only summarized in the supplied brief; review-prior-art.log:1, review-closed-art.log:17, brief.md:265.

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
- By / date: Eduard Ralph / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- issue_782 follow-up: `integrate._remove_added` (integrate.py:1080) passes every added path to one `git clean` — a patch adding ~40k+ files exceeds ARG_MAX and refuses "could not complete"; pass only still-untracked paths (or batch) and add a unit test over ARG_MAX.
- issue_782 follow-up: the error-path cleanup in `_would_be` (integrate.py:1051) is untested — give the e6 `"commit"` variant an ignored `ten.log` (`.gitignore` `*.log`) so removing that line goes red.
