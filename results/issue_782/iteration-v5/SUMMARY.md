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

Review #782: refuse same-wave conflicting accepts before publication in non-final stack-mode waves, preserving fail-closed checks and excluding only siblings publish cannot build.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The approved scope distinguishes unbuildable siblings from check infrastructure faults and candidate failures; the index-only applicability check satisfies this iteration's correction (target/template/src/pdca_harness/integrate.py:935). |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing the tracked patch produced 32 assertion failures across 34 tests, including the conflicting-pair outcome, with no import errors (target/template/tests/test_flow_same_wave_accept_trial.py:546; reviewer-evidence/red.log). |
| C3 Change | PASS | Refusal precedes acceptance recording, and both decision routes receive the wave context; the patch matches the supplied target and stays within the expressly approved scope (target/template/src/pdca_harness/flow.py:212; target/template/src/pdca_harness/flow.py:3353). |
| C4 Verification (red→green) | PASS | Restoring the stash made all 34 regression tests pass; the ignored-file mutation and all three cut-boundary mutations were independently detected by assertion failures (target/template/tests/test_flow_same_wave_accept_trial.py:1085; reviewer-evidence/green.log; reviewer-evidence/boundary-mutations.log). |
| C5 Causal adequacy | PASS | Checking the ref's index removes ignored-worktree contamination from sibling classification while subsequent build faults still refuse acceptance; the regression observes both refusal and the later real conflict, using production flow and real git (target/template/src/pdca_harness/integrate.py:935; target/template/tests/test_flow_same_wave_accept_trial.py:1125). |
| T1 Structure | PASS | Publish owns the shared cut rule, integration owns locked trial merges, and flow owns refusal and recovery; the existing fold rule remains the conflict oracle (target/template/src/pdca_harness/publish.py:777; target/template/src/pdca_harness/integrate.py:974). |
| T2 Shape | PASS | Independent whitespace checking, docs lint, and the 70-page rendered-site link audit passed; the frozen docs and host-parity logs agree with these results (target/docs/07-crosscutting.md:792; gate-logs/T2-docs.log:10; gate-logs/host-ci-docs.log:10). |
| T3 Runtime | PASS | The independent driver suite passed all 2,980 tests with two skips; the frozen root-suite log shows 52 passing render/update tests, which were not independently repeated because Copier is absent here (reviewer-evidence/driver-suite.log:1975; gate-logs/T3-suite.log:83). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check; the substantive audit must run at publish, as the deferred gate explicitly records (gate-logs/T4-contribution.log:10). |
| T5 Judgment | PASS | Affected-path GitHub history matches the brief's base-history record, and closed-unmerged PRs 649/648/639/638/637/600/599/598 match its rejected-work inventory; this iteration preserves the approved recovery and override tradeoffs (reviewer-evidence/prior-art.log:1; target/docs/07-crosscutting.md:805). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether this corrected iteration is fit to publish — independent runs establish the ignored-file and cut-boundary behavior, while acceptance of the operator workflow remains human sign-off (target/template/tests/test_flow_same_wave_accept_trial.py:1085; target/template/tests/test_flow_same_wave_accept_trial.py:1154; target/docs/07-crosscutting.md:823). |

Independent execution used the disposable target only. `git stash` restored the pre-fix tracked tree while retaining the new regression module; `git stash pop` restored the complete patch before green verification. Final reverse-apply checking succeeded, and no stash remains. Runtime mutations ran in separate Python processes without editing production files. Removing `--cached` reproduced the erroneous sibling exclusion; changing each missing-cut/deleted-ref boundary made its corresponding new test fail. The submitted implementation passed without those mutations.

The instance-scoped gate wrappers are not part of this target checkout. Their frozen logs were read: C4 records 34 regression tests green, 32 assertion failures pre-fix, and 108 flow tests passing in both legs; C5 records a production-package import, also independently confirmed at target/template/tests/test_flow_same_wave_accept_trial.py:61. The root-suite coverage above is frozen evidence, not a claimed local rerun. No external dependency needed by the specified real-git acceptance fixture remained unexercised; GitHub publication is stubbed as the brief requires.

No implementation findings remain. The human-only validation row is advisory; the deferred contribution row is owed to publish, not to human clearance at Check.
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_782, iteration 5

I could not break the evidence: the red→green proof holds, and the new legs catch every mutation I tried. I did find one input that breaks the fix. A check that ran cleanly can leave behind a file that makes every later check of the same sibling fail. It fails closed, so it never accepts anything without a check, but it refuses bundles that conflict with nothing.

## Finding

- NEEDS-HUMAN [impl] — **The check leaves a file in the integration worktree that breaks the next check of the same sibling.** `template/src/pdca_harness/integrate.py:938` runs a real `git apply` of the sibling's patch in the shared integration worktree. When the patch adds a file the base's `.gitignore` covers, `git add --all` skips it (so it is in no commit), and both resets that follow leave it on disk: `_back_on` (`integrate.py:980`) and the reset at the top of `_would_be` (`integrate.py:929`) both call `_reset_tree`, which runs `clean -ffd` without `-x` (`integrate.py:2597`). The next check that builds that sibling passes `git apply --check --cached` (`:935`), then fails at the real `git apply` with "already exists in working directory". That raises a plain `IntegrationError`, and `flow.py:311` refuses the candidate as "could not complete".
  **Concrete failing case.** I ran this through the real `flow.flow_ids` → `_drive_wave` path on the leg's own fixture, in my scratch copy, with no leftover planted. The base has `shared.txt` plus `.gitignore: *.log`. Wave 0: 10 edits line 2 of `shared.txt` and adds `ten.log`; 11 adds `eleven.txt`; 12 adds `twelve.txt`. Wave 1: 20, `Depends on: 12`. All three wave-0 bundles accept, in name order.
  - 11 is accepted: its check builds 10 and 11, which creates `ten.log` in the worktree.
  - 12 is refused: `flow: issue_12 — cannot accept: the same-wave conflict check could not complete (issue_10's would-be commit could not be built: `git apply` failed onto origin/main, though `git apply --check` passed …)`.
  - The end state: 12 is AWAITING_SIGNOFF with an open "could not complete" row, and 20 is never built (`prerequisite(s) not ready (12)`). The run exits 1.

  12 shares no file with 10 or 11. A tick on the row does not help on its own: the human has to find and delete `ten.log` in `<repo>.pdca-integ-<base>` by hand, and the next check that builds 10 creates it again. So every later accept on that target needs another manual delete.

  **Why the tests miss it.** The sign-off's ignored-leftover leg (`template/tests/test_flow_same_wave_accept_trial.py:1085-1150`) plants the file and blames "a re-gate's build output" (`:1087-1088`). In fact the check itself creates it. The leg then deletes the file and runs only one more check that builds 10, so it never sees the file come back.

  **Builder's fix.** After a would-be commit is built, remove only the paths its patch adds, ignored ones included: for example `git clean -ffdx -- <new paths>`, taken from the patch's `+++ b/` / `new file` entries. This keeps the re-gate's build caches. Then add a leg like the case above (three siblings, the first adding an ignored file) asserting that 12 is accepted and published.

## Refutation attempts that failed

- **Red→green.** I re-ran both legs in my scratch copy. With the fix, `tests.test_flow_same_wave_accept_trial` passes all 34 tests. With `flow`/`integrate`/`publish`/`signoff`/`state.py` and `test_flow_slice.py` restored from base `HEAD`, 32 of 34 fail, all on assertions and none on import errors. This matches `gate-logs/C4-verify.log:1495-1497`. The tests drive `flow.flow_ids` and the real `_drive_wave`/`_apply_decision`; only `_build_all`, publish, `gh` and the sign-off leaf are stubbed, as the brief requires (`test_flow_same_wave_accept_trial.py:362-399`).
- **Mutations.** Each mutation below turns at least one leg red:
  - the five the sign-off named:
    - drop `--cached` (`integrate.py:935`)
    - a sibling with no cut refuses instead of being left out
    - an unresolvable cut ref refuses instead of being left out
    - a candidate with no cut is left out instead of refused
    - a candidate's own `_Unbuildable` is left out instead of raised
  - four more:
    - an `--check` rejection refuses instead of leaving the sibling out
    - `attempts=1` on the fetch
    - ignore `tip` (always use `origin/main`)
    - also check the last wave

  So the "all 29 legs stay green" gap from the iteration-4 sign-off is closed.
- **Fail-open through `--check --cached`.** I looked for a sibling that `--check --cached` rejects but publish's real `git apply` (`publish.py:301`, and the `Onto branch` path at `publish.py:497-498`) would accept. On a clean checkout of the same ref the two read the same preimage. Line-ending conversion is applied when the worktree file is read, an `index.lock` does not affect `--check`, and publish cuts from the same refs: `cut_base` and `publish` share `_checkout_base` (`publish.py:1201-1210`), which is equivalent to the old inline rule. I found no concrete input.
- **The cut rule versus what publish really pushes.** `cut_base` reads the same `stack-base`, tip and `Onto branch` inputs as `publish.publish` (`publish.py:236-238`). `Stacks on` creates a dependency between waves (`waves.py:53`), so a same-wave `Stacks on` parent that publishes before its child cannot happen. A deleted `Onto branch` is pruned in the shared ref store before publish reads it.
- **Fold condition.** The `_SameWave` condition (`flow.py:3886-3889`) matches the fold's non-dry `held_out` condition (`flow.py:3947-3985`). The split-during-last-wave case is a ruled follow-up.

## Note (no action needed)

- A sibling whose patch adds only ignored files builds no commit (`git commit` has nothing to commit, `integrate.py:938-945`). Publish cannot push it either. Under the brief's three-test rule, it refuses every candidate on its target as "could not complete" instead of being left out. That is fail-closed and what the brief says, so I'm recording it, not tagging it.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_782 (round 5)

Scope: the two sign-off defects this round was rebuilt for (the `--cached` check and the
missing "left out" legs), plus a pass over the rest of the diff for bugs the patch adds.
All gates pass (C4 red→green, T3 suite OK). I found no correctness bug that would make the
feature accept a bundle it should refuse, and nothing that needs a human decision. The
points below are small.

## Correctness

- The `--cached` fix does what the sign-off asked: an ignored leftover can no longer make
  a sibling look unbuildable and get dropped. `integrate.py:935` reads only the ref's index
  and the patch. The real `git apply` that follows, at `integrate.py:938`, still fails on
  the leftover and refuses the accept with a plain `IntegrationError`, so the check fails
  closed. The new leg (`test_flow_same_wave_accept_trial.py:1085-1150`) covers both halves:
  the sibling stays a partner, and once the file is gone the check runs and finds the
  conflict.
- The three new legs each catch the mutation the sign-off named. A sibling with a deleted
  `Onto branch` (`test_flow_same_wave_accept_trial.py:1154`), a sibling with no cut
  (`:1197`) and a candidate with no cut (`:1218`) each assert the stderr "left out" line,
  or the "could not complete" refusal, and tie the result to what real publish does
  (`real_publish`). With these legs, the mutations at `integrate.py:837` and
  `integrate.py:920-922` (refuse instead of leave out), and the candidate branch at
  `:834-836`, would now fail.
- NEEDS-HUMAN [impl] — The failure an ignored leftover now causes cannot be fixed by
  retrying, and the message does not name the file. `_reset_tree` never removes ignored
  files (`integrate.py:2589-2602`, no `-x`). So once an ignored file sits where a sibling's
  patch adds one, every later check that has that sibling as a partner fails at
  `integrate.py:938`, and each tick-and-retry is refused again. `_git` throws away git's
  stderr (`integrate.py:213-216`), so the cause reads only "`git apply` failed onto <ref>,
  though `git apply --check` passed (in <wt>)". It does not say "ten.log already exists in
  working directory". The suggested fix is cheap: pass git's stderr for that one step into
  the `failed(...)` cause at `integrate.py:921`. The cause only reaches stderr, never the
  row key, so the e4 one-row rule still holds. The fix does not change what gets refused.
  Also, `_reset_tree`'s docstring (`integrate.py:2594`) says "an ignored file never makes a
  checkout or merge refuse". This patch adds a `git apply` in that same tree where an
  ignored file does block, so that sentence is now incomplete.
- Minor (stderr wording only): for a sibling with no cut, `_left_out` prints at
  `integrate.py:837` before the lock and the fetch, and says "<d> is checked against the
  rest of its wave". If the lock, the fetch or `d`'s own build then fails, the same run's
  stderr also says the check could not complete. The two lines read as contradicting each
  other, though the outcome (refused) is correct. Printing those `_left_out` lines after
  `_prepare_worktree` succeeds, or saying "will be checked", would remove the clash. No
  action needed for sign-off.

## Reuse / simplification / efficiency

- The fetch retry follows the sign-off's non-blocking suggestion and reuses the existing
  `_fetch(..., attempts=)` knob (#695). It does this through a new keyword on
  `_prepare_worktree` (`integrate.py:849`, `:2643-2649`), not a second retry loop. The new
  leg at `test_flow_same_wave_accept_trial.py:1245` pins it. This is the simplest way to do
  it.
- `remotes=[r for r, _ref in cuts.values()]` (`integrate.py:849`) can repeat a remote and
  can include `base_remote`. `_fetch` already removes repeats (`dict.fromkeys`,
  `integrate.py:2629`) and fetches the base remote last, so there is no extra work and the
  order is unchanged. The only side effect is that `base_remote` is now fetched with
  `--prune` when a bundle's cut is on it. That is harmless, and it is needed when an
  `Onto branch` lives on the base remote.
- The O(n²) cost (every accept rebuilds every sibling's would-be commit and merges twice)
  is still there. The brief puts it out of scope (`brief.md:480-481`), so it is not a
  finding.

Nothing else: the rest of the diff (`flow.py` refusal, park and re-offer; `publish.cut_base`
/ `_checkout_base`; `signoff.reopen_needs_human_item`; `state.py`) is unchanged in shape
from the round-3/4 design that was reviewed clean. I found no new bug in it.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] Validation — fitness-to-purpose — Decide whether this corrected iteration is fit to publish — independent runs establish the ignored-file and cut-boundary behavior, while acceptance of the operator workflow remains human sign-off (target/template/tests/test_flow_same_wave_accept_trial.py:1085; target/template/tests/test_flow_same_wave_accept_trial.py:1154; target/docs/07-crosscutting.md:823).
- [ ] **The check leaves a file in the integration worktree that breaks the next check of the same sibling.** `template/src/pdca_harness/integrate.py:938` runs a real `git apply` of the sibling's patch in the shared integration worktree. When the patch adds a file the base's `.gitignore` covers, `git add --all` skips it (so it is in no commit), and both resets that follow leave it on disk: `_back_on` (`integrate.py:980`) and the reset at the top of `_would_be` (`integrate.py:929`) both call `_reset_tree`, which runs `clean -ffd` without `-x` (`integrate.py:2597`). The next check that builds that sibling passes `git apply --check --cached` (`:935`), then fails at the real `git apply` with "already exists in working directory". That raises a plain `IntegrationError`, and `flow.py:311` refuses the candidate as "could not complete". **Concrete failing case.** I ran this through the real `flow.flow_ids` → `_drive_wave` path on the leg's own fixture, in my scratch copy, with no leftover planted. The base has `shared.txt` plus `.gitignore: *.log`. Wave 0: 10 edits line 2 of `shared.txt` and adds `ten.log`; 11 adds `eleven.txt`; 12 adds `twelve.txt`. Wave 1: 20, `Depends on: 12`. All three wave-0 bundles accept, in name order.
- [ ] The failure an ignored leftover now causes cannot be fixed by retrying, and the message does not name the file. `_reset_tree` never removes ignored files (`integrate.py:2589-2602`, no `-x`). So once an ignored file sits where a sibling's patch adds one, every later check that has that sibling as a partner fails at `integrate.py:938`, and each tick-and-retry is refused again. `_git` throws away git's stderr (`integrate.py:213-216`), so the cause reads only "`git apply` failed onto <ref>, though `git apply --check` passed (in <wt>)". It does not say "ten.log already exists in working directory". The suggested fix is cheap: pass git's stderr for that one step into the `failed(...)` cause at `integrate.py:921`. The cause only reaches stderr, never the row key, so the e4 one-row rule still holds. The fix does not change what gets refused. Also, `_reset_tree`'s docstring (`integrate.py:2594`) says "an ignored file never makes a checkout or merge refuse". This patch adds a `git apply` in that same tree where an ignored file does block, so that sentence is now incomplete.
- [ ] **A candidate with nothing to publish is unsaid, and the fail-closed rule would refuse it forever.** This covers a close-disposition bundle, one with an empty `patch.diff`, and one with no usable target. The target separates these states:
- [ ] **The fail-closed rule only covers the trial. It says nothing about the bundle's own record files.** The rule at brief.md:369-372 is worded as "anything not listed that keeps the check from completing". The slice also adds three driver-written records that other paths read:
- [ ] **A parked iterate-plan reached by a path other than `pdca flow` is unsaid.** Leg (i) records `iterate-plan` in §9 but does not archive B (brief.md:206-214). The target maps that §9 outcome to `ITERATE_PLAN`, not `AWAITING_SIGNOFF` (`state.py:26`, `:191`, `:386`), and `ITERATE_PLAN` is not in `HALTED` (`state.py:32`). So between runs a parked B looks like an ordinary iterate-plan bundle to every other entry point.
- [ ] **The C2 carve-out can let a candidate through when the check itself is broken, and no test leg covers that.** The brief puts the same failure on both sides of the rule:
- [ ] **(e5) can pass without testing the premise of the C2 ruling.** The ruling says a sibling left out "will never push" (brief:47-49). (e5) lets the test fake 10's failed publish with "the stub's `publish_fails` hook" (brief:186-188). That hook is not on the target: the reused `_publish_bundle` stub (test_flow_same_wave_conflict.py:131-142) always `return True` and publishes `self.changes[iid]` via `fx._publish`, never `patch.diff`. With the hook, the test asserts by fiat that "the trial dropped 10" matches "publish could not push 10". Leg (a4) checks that cut ref and tree match publish only for bundles that *do* build, never the failing case. Require the other option the brief already allows (the stub runs publish's real fetch/checkout/`git apply` on `patch.diff`), or add a negative (a4) case.
- [ ] **The brief changes the tracker's scope but doesn't record it as superseded.** The tracker body (notes.json, Goal) says "The last wave, one-wave runs, **single-issue `flow`** … do not change". The brief makes the rule bind "a one-id `pdca flow <split-parent>` whose adopted children form several waves" (brief:22-23), with its own exit-code wording (rc 0 or 3, brief:381-383). The target supports the mechanics: docs/07-crosscutting.md:796-798, and `_adopt_split_children` at flow.py:3421. But `Supersedes:` (brief:430-437) and the planned tracker comment cover only the C2 narrowing. Two gaps follow:
- [ ] **The change is bigger than its one-line Scope description.** Besides the accept-time refusal, Do will:
- [x] size backstop — this slice is behaving oversized: patch is 168 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] T5 Judgment — Confirm prior art by all affected production, documentation, and test paths across merged history and closed/rejected work — this target exposes one synthetic base commit, and the brief records a search by only the earlier test path; review-prior-art.log:1, brief.md:265.
- [ ] T5 Judgment — Confirm semantic distinctness from rejected #395 designs — affected-path searches cover merged and closed work, including related fold-time fixes, but the rejected local iterations are only summarized in the supplied brief; review-prior-art.log:1, review-closed-art.log:17, brief.md:265.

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
- Iteration delta (if iterating): Sign-off 2026-11-05 (round 5): the two round-4 defects are fixed as asked (`--cached` check, the "left out" legs); the core rule, carve-out, wording, docs and the fetch retry stand as built. Size backstop overridden again (168 KB; carve-out was ruled into this slice at round 3). Rebuild for ONE defect, found by the adversary and confirmed in code, keep everything else: 1. The check poisons its own worktree. `_would_be` (integrate.py:929-945) runs a real `git apply` of a sibling's patch in the shared integration worktree; when that patch adds a file `.gitignore` covers, `git add --all` skips it and `_reset_tree` (`clean -ffd`, no `-x`, integrate.py:2589-2602) leaves it on disk — both in `_back_on` and at the top of the next `_would_be`. The next check that builds the same sibling passes `--check --cached`, then fails at the real `apply` ("already exists in working directory") and refuses the candidate "could not complete" — a candidate that shares no file with anyone. A tick does not help; the human must delete the file by hand and the next check creates it again. Fix: after each would-be commit is built (and on the error path), remove exactly the paths the patch adds, ignored ones included — e.g. `git clean -ffdx -- <paths>` from the patch's new-file entries (or `git apply --summary`) — not a blanket `-x`, so the re-gate keeps its build caches. Add a leg with no leftover planted: `.gitignore` = `*.log`; wave 0 = 10 (edits shared.txt line 2 + adds ten.log), 11 (eleven.txt), 12 (twelve.txt); wave 1 = 20 `Depends on: 12`; all three accept in name order; assert 11 AND 12 are accepted and published with no row, 20 builds, and the worktree holds no ten.log after the run. The existing ignored-leftover leg (test :1085-1150) must keep passing: a leftover that is NOT the check's own still refuses on the real apply (fail-closed). 2. Same step, message: `_git` drops git's stderr (integrate.py:213-216), so the "could not be built" cause reads only "`git apply` failed onto <ref>, though `git apply --check` passed". Pass git's stderr for that one apply step into the `failed(...)` cause (integrate.py:921) so stderr names the file. The cause reaches stderr only, never the row key (e4 one-row rule unchanged). 3. `_reset_tree`'s docstring (integrate.py:2594) says "an ignored file never makes a checkout or merge refuse" — now incomplete, since this patch adds a `git apply` in that tree where an ignored file does block. Amend the sentence. Non-blocking, builder's call (code review): print the sibling "left out" lines after `_prepare_worktree` succeeds, or say "will be checked", so they do not read as contradicting a later "could not complete" line in the same run.
- By / date: Eduard Ralph / 2026-11-02

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
