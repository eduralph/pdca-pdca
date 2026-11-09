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

Review accept-time refusal of same-wave textual conflicts in publishing stack-mode flows, including exclusion of unbuildable siblings, retry semantics, and parked recovery (#782).

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The binding rulings define the sibling-own failure carve-out and preserve the deferred stale-row behavior; the activation boundary matches the specified non-final publishing waves (`brief.md:45`; `target/template/src/pdca_harness/flow.py:3886`). |
| C2 Reproduction (red pre-fix) | PASS | Independently reverting production while retaining the tests yields 27 assertion failures in 29 tests, including COMPLETE instead of AWAITING_SIGNOFF for the conflicting candidate (`reviewer-red.log:63`; `reviewer-red.log:479`; `target/template/tests/test_flow_same_wave_accept_trial.py:488`). |
| C3 Change | PASS | The reviewed scope covers both accept routes and recovery without adding a publish-after-accept hold design; the shared branch-cut rule prevents trial/publish base drift (`target/template/src/pdca_harness/flow.py:3350`; `target/template/src/pdca_harness/flow.py:3371`; `target/template/src/pdca_harness/publish.py:765`). |
| C4 Verification (red→green) | PASS | After restoring production, the same 29 regressions plus 108 existing flow tests pass independently; the frozen gate records the same red/green result (`reviewer-green.log:472`; `gate-logs/C4-verify.log:2304`; `target/template/tests/test_flow_same_wave_accept_trial.py:907`). |
| C5 Causal adequacy | PASS | Real-git cases distinguish an unpublishable sibling from checkout/apply/commit faults that must refuse, and exercise the production accept path; no capability-probe/load-time symptom guard was introduced (`target/template/src/pdca_harness/integrate.py:898`; `target/template/tests/test_flow_same_wave_accept_trial.py:907`; `target/template/tests/test_flow_same_wave_accept_trial.py:1015`). |
| T1 Structure | PASS | Integration owns trial commits and merge judgments, publish owns cut selection, and flow owns refusal/recovery; these boundaries keep the check consistent with existing mechanics (`target/template/src/pdca_harness/integrate.py:766`; `target/template/src/pdca_harness/publish.py:777`; `target/template/src/pdca_harness/flow.py:283`). |
| T2 Shape | PASS | Independent docs lint, 70-page render/link audit, six checker tests, relative-link/ADR checks, and diff whitespace check pass; wording acknowledges the override loophole (`target/docs/07-crosscutting.md:805`; `reviewer-doc-checkers.log:9`; `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | Independent offline driver suite passes 2,975 tests with two skips; render/update coverage is supported by the frozen 52-test root run, since local Copier is unimportable (`reviewer-suite.log:1975`; `gate-logs/T3-suite.log:83`; `reviewer-root-suite.log:6`). |
| T4 Contribution | N/A | Artifacts are absent by design at Check; the gate explicitly defers the substantive contribution audit to its mandatory publish rerun (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | PASS | Affected-path merged history and closed work were independently checked; no competing accept-time implementation surfaced, and the documented hold-count loophole is covered rather than silently broadened (`reviewer-history.json:1`; `reviewer-prior-art.json:1`; `target/template/tests/test_flow_same_wave_accept_trial.py:683`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Complete the required live GitHub stack-mode check and judge operator recovery suitability — sandbox authentication failed with HTTP 401, so current behavior evidence uses real local git with stubbed gh (`target/CONTRIBUTING.md:41`; `reviewer-live-preflight.log:1`; `target/docs/07-crosscutting.md:801`). |

No implementation defect found. Source citations above resolve in the supplied disposable target, whose base identifies 565b373; production changes were stashed for the red run and restored before the green runs. The patch remains applied.

Independent evidence:

- Red: from `target/template`, `PYTHONPATH=src python3 -m unittest tests.test_flow_same_wave_accept_trial`, with production changes stashed: 29 tests, 27 assertion failures, no import errors. Green: restored production, then the same module plus `tests.test_flow_slice`: 137 tests pass.
- Full driver rerun: `PYTHONPATH=src python3 -m unittest discover -s tests`: 2,975 tests pass, two skips. Root rerun reports `PDCA-UNVERIFIABLE` because this interpreter cannot import Copier; it does not independently confirm render/update compatibility. The frozen root log actually records 52 passing tests, so this local host limitation is not a patch failure.
- Documentation: both publishing tools pass, including the 70-page link audit; `.github/docs-check` runs six passing tests, checks 629 relative links with zero broken, and reports zero problems across 14 ADRs. `git diff --check` passes. The unavailable instance-scoped C5 scanner's frozen log reports one added driver test importing production; independently, `target/template/tests/test_flow_same_wave_accept_trial.py:58` imports that package and the regression runs exercise it.
- Prior art: queried GitHub's commit history at base 565b373 for every affected path and examined files on the latest 100 closed PRs (numbers 552–888). This corroborates the brief's path histories and closed-unmerged PRs 649/648/639/638/637/600/599/598. Raw responses are retained in `reviewer-history.json` and `reviewer-prior-art.json`.

Human action owed: with working sandbox credentials, from the patched checkout run `python3 tools/live/stack_mode_live.py preflight`, then `python3 tools/live/stack_mode_live.py setup --workdir <run-directory>`, `python3 tools/live/stack_mode_live.py run --workdir <run-directory>`, and `python3 tools/live/stack_mode_live.py judge --workdir <run-directory>` as documented in `target/CONTRIBUTING.md:49`. Require a passing live report; the live workflow is human-started. Also confirm that refusal/retry/replan messaging is suitable, including the explicitly deferred stale row when a partner's publish fails (`target/template/tests/test_flow_same_wave_accept_trial.py:1304`). No live setup, publication, or merge was attempted during this review.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_782 (same-wave conflict refused at accept)

The core rule holds up. I re-ran the new test file on the patched tree (29 tests, OK). The C4 log shows 27 of 29 red with the production change reverted; the two that pass on `main` are (b) and (g), which is expected. The C2 carve-out is pinned for its `git apply --check` cause: when I put back the round-3 behaviour (every `_Unbuildable` sibling refuses), (e5) and (e5b) go red. I found two concrete gaps, both fixable by the builder.

## Findings

- NEEDS-HUMAN [impl] — **Two of the three "left out" causes have no test, and neither does the candidate's own missing cut.** `template/src/pdca_harness/integrate.py:826-835` (sibling or candidate with `cut_base` None) and `integrate.py:920-922` (sibling cut ref does not resolve) are never reached by any leg. I ran mutations against a scratch copy of the patched tree:
  - Make a sibling with no cut, or with an unresolvable ref, refuse the candidate instead of being left out. This brings back the round-3 bug for those two causes. All 29 tests still pass.
  - Make the candidate's own missing cut "left out" instead of raising. This is fail-open: the candidate is accepted with no check, against the brief's "the candidate's own `cut_base` None … also still raises". All 29 tests still pass.

  The brief's Cases list (brief.md:392-394) credits all three causes to (e5, e5b), but `test_flow_same_wave_accept_trial.py:907` and `:950` only exercise the `apply --check` rejection. A reviewer who took that mapping at face value missed this. The cause most likely to happen in practice is an `Onto branch` sibling whose PR branch was deleted on its remote (PR merged, branch auto-deleted). After the `--prune` fetch its ref stops resolving, and that path is untested. Suggested legs: (1) delete such a sibling's branch before the candidate's accept, then assert it is left out with a stderr line, the candidate is checked against the rest, and nothing is refused; (2) give the candidate a cut of None and assert the "could not complete" refusal.

- NEEDS-HUMAN [impl] — **`git apply --check` reads the shared worktree's ignored files, so a stale file there can drop a sibling (fail-open).** `_would_be` runs `git apply --check` (`integrate.py:926`) in the integration worktree after `_reset_tree` (`integrate.py:2580-2590`). That reset deliberately runs `clean -ffd` with no `-x`, so ignored files stay. Its docstring justifies this: "an ignored file never makes a checkout or merge refuse — git overwrites it". That holds for checkout and merge, but not for `git apply`, which this diff now runs in that tree. `git apply` refuses to create a file that already exists. I confirmed this in a probe repo: with `build/` ignored and a leftover `build/out.txt`, `git apply --check` of a patch that adds `build/out.txt` fails with "already exists in working directory" (exit 1), and passes once the file is gone.

  Concrete case: the between-waves re-gate builds in that worktree and leaves `build/x` (ignored), and sibling S's patch adds a force-tracked `build/x`. S raises `_Unbuildable` and is left out. But publish applies S in the primary checkout, where that file is absent, so S is pushed, and the fold merges it. The candidate was never checked against S, which is the #395 double-PR outcome this slice exists to stop. It also breaks the brief's rule that the three tests read "none of the worktree's health" (brief.md:79-80). The same leftover makes the candidate's own check fail on every retry, with a stderr cause ("does not apply onto origin/main") that is false. This is unlikely, since it needs a force-tracked file under an ignored path, but the fix is small: run `git apply --cached --check` after the detached checkout (the index then equals the ref, so only the ref and the patch are read), or clean with `-x` before this step only.

- Non-blocking: **each accept fetches once, with no retry.** `same_wave_clash` calls `_prepare_worktree` (`integrate.py:846`), which calls `_fetch(..., attempts=1)` (`integrate.py:2600`, `:2637`). This runs on every accept that has a sibling, so up to n−1 fetches per wave. A one-off fetch failure refuses the accept with a "could not complete" row. If the one extra session records nothing, the bundle is parked for the rest of the run. This matches the brief ("a failed fetch" refuses), but `_fetch` already has `attempts=2` for exactly the case where a concurrent `git fetch` in the same primary checkout fails once (#695). The primary checkout is not covered by the integration lock. Passing `attempts=2` here would cut spurious refusals.

- Non-blocking: **a last wave that splits gets a fold with no check.** `_SameWave` is decided at `flow.py:3886-3889`, before `_adopt_split_children` (`flow.py:3898`) can add waves. When the last wave splits, the fold at `flow.py:3947` then runs after it with `held_out`, but no accept in that wave was checked. The brief scopes this out as a follow-up (brief.md:39-41). The new docs paragraph still says, without exception, that in a wave the fold runs after, the conflict "is found at sign-off instead". One clause naming the exception would keep the docs accurate.

## Refutation attempts that did not land

- **Publish refactor.** `_checkout_base` (`publish.py:765`, used at `:262`) gives the same result as the old `wave_stacked and bool(wave_tip)` branch, and `cut_base` (`publish.py:777`) follows publish's order (Onto branch, then stack base, then `Stacks on` refusal). No behaviour change found.
- **Trial line start vs the fold's.** For a fresh first fold and for a continued line, the trial's `pre` matches the fold's. Ignoring the tip turns (a2) and (a3) red. The two only differ when an earlier wave's PR branch moved after its fold (the fold re-merges it before it sets `pre`). That is the "branch changed after its accept" case the fold still catches.
- **Re-offer loop.** A refused accept leaves the decision file, but the next pass's re-apply is stopped by C6 on the open row (`flow.py:205`), so the session count is not reset every pass. (h) pins this.
- **Tree faults read as the sibling's own.** Classifying the post-`--check` `apply` or the `commit` as `_Unbuildable` turns (e6) red. `_rev` returns None on any `rev-parse` failure (`integrate.py:219-224`), but a broken worktree fails `_reset_tree` first, so I found no realistic tree fault that reaches it.
- **Other routes and hazards.** No accept route skips `_apply_decision`: the only `signoff.record` call is at `flow.py:222`. `_unpark` runs `driver.run_issue`, which stops at UNPLANNED (`state.py:32`). The trial's blocking lock cannot deadlock with `_fold_lines`, which releases its lock before it returns.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_782 (same-wave conflict refused at accept)

Lens: bugs the patch introduces, plus reuse / simplification / efficiency. Advisory only.
Line numbers are on the patched target at `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/integrate.py:926` — the C2 carve-out's third test (`git apply --check <patch>` with no `--index`/`--cached`) reads the working tree, and the integration worktree keeps ignored files on purpose (`_reset_tree` runs `clean -ffd` with no `-x`, integrate.py:2580-2593, so re-gate build caches survive). If a sibling's patch creates a file at a path where an ignored leftover sits in that worktree, `--check` fails with "already exists in working directory". That raises `_Unbuildable`, and the sibling is dropped from the trial (integrate.py:922-925 of the diff) even though publish, which works in a different checkout, can still push it and the fold will merge it. So the candidate is accepted without being checked against that sibling. This is the "tree health read as the sibling's own fault" case the brief rules out (Definitions, *Trial partner*; leg e6). I reproduced it in scratch: with an ignored `build/gen.txt` present after `clean -ffd`, `git apply --check p.diff` gives rc=1 and `git apply --check --cached p.diff` gives rc=0. Suggested fix: run the check as `git apply --check --cached` (after the clean detached checkout, the index is exactly the ref's tree, so this tests only the patch against the ref). The real `git apply` that follows would then still fail on the leftover and raise a plain `IntegrationError`, which refuses the candidate (fail-closed). This is unlikely in practice (the patch has to add a file under an ignored path), but it is the one way the carve-out can grow past the three tests the brief allows.

- Reuse nit (no action needed to accept) — `template/src/pdca_harness/signoff.py:218-251` — `reopen_needs_human_item` repeats the row scan of `ensure_needs_human_item` (signoff.py:192-205): the same `_section_span(..., last=True)`, the same whitespace- and case-folded match, the same box prefixes. `flow._row_state` (flow.py:367) is a third copy of that match rule. One shared helper, e.g. "find the §6 row index and box for `item`", would keep the three from drifting apart. That matters here because the retry rule needs all three to agree on whether a row is "the same row".

## Checked and clean

- `publish._checkout_base` / `cut_base` (publish.py, diff hunk at :257 and :762): behaves the same as the inline code it replaces. `wave_stacked and bool(wave_tip)` matches `wave_mode != "merge" and wave_base and wave_tip`. The fallback ref and the fetched remote (`origin` when there is a stack branch, else `base_remote`) match publish's `steps`. The `Onto branch` ref matches `_publish_stacked`'s `base_ref` (publish.py:483-484).
- The `same_wave` condition at flow.py:3886-3889 matches the fold's non-dry `held_out` condition (flow.py:3947-3985): not the last wave, `do_publish`, stack mode, non-stub publisher. `pre` starts from `folded_tips[(repo, base)]` (same key shape as flow.py:2362/4001), else `<base_remote>/<base>`, like the fold's `start_ref`.
- Tree reset and error chaining in `same_wave_clash` / `_trial` / `_put_back_after`: every raising path after `pre` is read goes through `_put_back_after`. A `^C` is not replaced. A failed cleanup is chained with `from` to the first error.
- Re-offer bound: after the first refusal the open §6 row makes C6 block every later re-apply of the stale `accept`, so the refusal record's `offered` count is not reset by re-refusals. It reaches 1 after one session that ran, and `_parked` then takes the bundle out of `pending`. No spin.
- `test_flow_slice.py` stub of `same_wave_clash` (`create=True`, returns None) only keeps the existing non-dry slice tests off real git. It does not hide the new code path, which the new real-git suite drives through `flow_ids` → `_drive_wave`.

Nothing else found on either lens. The one [impl] item above is a narrow edge case, not a blocker to the design.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] Validation — fitness-to-purpose — Complete the required live GitHub stack-mode check and judge operator recovery suitability — sandbox authentication failed with HTTP 401, so current behavior evidence uses real local git with stubbed gh (`target/CONTRIBUTING.md:41`; `reviewer-live-preflight.log:1`; `target/docs/07-crosscutting.md:801`).
- [ ] **Two of the three "left out" causes have no test, and neither does the candidate's own missing cut.** `template/src/pdca_harness/integrate.py:826-835` (sibling or candidate with `cut_base` None) and `integrate.py:920-922` (sibling cut ref does not resolve) are never reached by any leg. I ran mutations against a scratch copy of the patched tree:
- [ ] **`git apply --check` reads the shared worktree's ignored files, so a stale file there can drop a sibling (fail-open).** `_would_be` runs `git apply --check` (`integrate.py:926`) in the integration worktree after `_reset_tree` (`integrate.py:2580-2590`). That reset deliberately runs `clean -ffd` with no `-x`, so ignored files stay. Its docstring justifies this: "an ignored file never makes a checkout or merge refuse — git overwrites it". That holds for checkout and merge, but not for `git apply`, which this diff now runs in that tree. `git apply` refuses to create a file that already exists. I confirmed this in a probe repo: with `build/` ignored and a leftover `build/out.txt`, `git apply --check` of a patch that adds `build/out.txt` fails with "already exists in working directory" (exit 1), and passes once the file is gone.
- [ ] `template/src/pdca_harness/integrate.py:926` — the C2 carve-out's third test (`git apply --check <patch>` with no `--index`/`--cached`) reads the working tree, and the integration worktree keeps ignored files on purpose (`_reset_tree` runs `clean -ffd` with no `-x`, integrate.py:2580-2593, so re-gate build caches survive). If a sibling's patch creates a file at a path where an ignored leftover sits in that worktree, `--check` fails with "already exists in working directory". That raises `_Unbuildable`, and the sibling is dropped from the trial (integrate.py:922-925 of the diff) even though publish, which works in a different checkout, can still push it and the fold will merge it. So the candidate is accepted without being checked against that sibling. This is the "tree health read as the sibling's own fault" case the brief rules out (Definitions, *Trial partner*; leg e6). I reproduced it in scratch: with an ignored `build/gen.txt` present after `clean -ffd`, `git apply --check p.diff` gives rc=1 and `git apply --check --cached p.diff` gives rc=0. Suggested fix: run the check as `git apply --check --cached` (after the clean detached checkout, the index is exactly the ref's tree, so this tests only the patch against the ref). The real `git apply` that follows would then still fail on the leftover and raise a plain `IntegrationError`, which refuses the candidate (fail-closed). This is unlikely in practice (the patch has to add a file under an ignored path), but it is the one way the carve-out can grow past the three tests the brief allows.
- [x] **A candidate with nothing to publish is unsaid, and the fail-closed rule would refuse it forever.** This covers a close-disposition bundle, one with an empty `patch.diff`, and one with no usable target. The target separates these states:
- [x] **The fail-closed rule only covers the trial. It says nothing about the bundle's own record files.** The rule at brief.md:369-372 is worded as "anything not listed that keeps the check from completing". The slice also adds three driver-written records that other paths read:
- [x] **A parked iterate-plan reached by a path other than `pdca flow` is unsaid.** Leg (i) records `iterate-plan` in §9 but does not archive B (brief.md:206-214). The target maps that §9 outcome to `ITERATE_PLAN`, not `AWAITING_SIGNOFF` (`state.py:26`, `:191`, `:386`), and `ITERATE_PLAN` is not in `HALTED` (`state.py:32`). So between runs a parked B looks like an ordinary iterate-plan bundle to every other entry point.
- [x] **The C2 carve-out can let a candidate through when the check itself is broken, and no test leg covers that.** The brief puts the same failure on both sides of the rule:
- [x] **(e5) can pass without testing the premise of the C2 ruling.** The ruling says a sibling left out "will never push" (brief:47-49). (e5) lets the test fake 10's failed publish with "the stub's `publish_fails` hook" (brief:186-188). That hook is not on the target: the reused `_publish_bundle` stub (test_flow_same_wave_conflict.py:131-142) always `return True` and publishes `self.changes[iid]` via `fx._publish`, never `patch.diff`. With the hook, the test asserts by fiat that "the trial dropped 10" matches "publish could not push 10". Leg (a4) checks that cut ref and tree match publish only for bundles that *do* build, never the failing case. Require the other option the brief already allows (the stub runs publish's real fetch/checkout/`git apply` on `patch.diff`), or add a negative (a4) case.
- [x] **The brief changes the tracker's scope but doesn't record it as superseded.** The tracker body (notes.json, Goal) says "The last wave, one-wave runs, **single-issue `flow`** … do not change". The brief makes the rule bind "a one-id `pdca flow <split-parent>` whose adopted children form several waves" (brief:22-23), with its own exit-code wording (rc 0 or 3, brief:381-383). The target supports the mechanics: docs/07-crosscutting.md:796-798, and `_adopt_split_children` at flow.py:3421. But `Supersedes:` (brief:430-437) and the planned tracker comment cover only the C2 narrowing. Two gaps follow:
- [x] **The change is bigger than its one-line Scope description.** Besides the accept-time refusal, Do will:
- [x] size backstop — this slice is behaving oversized: patch is 150 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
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
- Iteration delta (if iterating): Sign-off 2026-11-05: the core rule, the C2 carve-out, the C1 wording and the docs are accepted as built. The round-4 Plan findings are resolved in the brief (brief.md:565-581); the size backstop is overridden (carve-out was ruled into this slice at round 3, kept). Rebuild for two defects only, keep everything else: 1. integrate.py:926 — the carve-out's third test runs `git apply --check <patch>` against the integration worktree, which keeps ignored files (`_reset_tree` cleans without `-x`). A leftover ignored file at a path a sibling's patch creates makes `--check` fail, the sibling is read as unbuildable and dropped, and the candidate is accepted unchecked (fail-open). Run the check as `git apply --check --cached` after the detached checkout so only the ref and the patch are read; the real `apply` that follows keeps raising a plain IntegrationError (refuse) if the tree is dirty. Add a leg: an ignored leftover in the worktree at a path a sibling's patch adds; assert the sibling is still a partner and the candidate is checked against it. 2. Two of the three "left out" causes and the candidate's own missing cut have no test — mutation shows all 29 legs stay green when (a) a sibling with `cut_base` None (integrate.py:826-835) or an unresolvable cut ref (integrate.py:920-922) refuses instead of being left out, or (b) the candidate's own `cut_base` None is left out instead of raising. Add legs: a sibling (Onto branch) whose PR branch is deleted before the candidate's accept — after the prune fetch its ref does not resolve; assert it is left out with the stderr line, the candidate is checked against the rest, nothing refused; a sibling with no cut, same assertions; and the candidate with `cut_base` None, assert the "could not complete" refusal. Non-blocking, builder's call: `_prepare_worktree`'s fetch at integrate.py:2600 uses attempts=1 on a path that now runs on every accept with a sibling; attempts=2 (as #695) would cut spurious refusals.
- By / date: Eduard Ralph / 2026-11-02

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
