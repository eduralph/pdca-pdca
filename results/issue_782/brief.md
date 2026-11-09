- **Slug:** same-wave-conflict-refused-at-accept
- **Kind:** enhancement
- **Tracker:** eduralph/pdca-harness#782 (child of #395; `refs #395`)
- **Planning history:** fourth Plan of this bundle. Rounds 1–3 built this brief's design;
  round 3 (`results/issue_782/iteration-v3/`) was reviewed clean on every gate (C1–C5,
  T1–T5 PASS, no implementation defect) and sent back to Plan on 2026-11-04 with three
  rulings only (`iteration-v3/SUMMARY.md` §9): a C2 carve-out, a C1 deferral with a message
  fix, and one docs/docstring sentence. Everything else — the core refusal, the retry rule,
  the re-offer bound, the park — stands as built. Do starts from
  `results/issue_782/iteration-v3/patch.diff` (Do MAY open it; it is the reviewed-clean
  implementation on this same base, 565b373) and makes the amendments marked **(NEW)** below.
- **Goal:** In a `pdca flow` run in stack mode, in a wave the fold runs after
  (`k < len(wave_list) - 1`, `do_publish`, publisher not `stub`, not a dry run — the
  condition of the fold's non-dry `held_out`, flow.py:3470-3510), a bundle is not accepted
  if its branch would textually conflict with an already-accepted bundle of its own wave,
  judged by the fold's own #674 rule (`integrate._held_by`) in the fold's order. Nor is it
  accepted when that check cannot complete — except that a sibling publish will never push
  (its would-be commit cannot be built) is simply not a partner **(NEW, C2 2026-11-04)**.
  The driver refuses such an accept the way C6 refuses one today: the bundle stays
  AWAITING_SIGNOFF with an open §6 row. Siblings are accepted and published as before. The
  rule binds every `_drive_and_act` wave that meets the condition — a multi-id
  `pdca flow <ids>`, a `--from-csv` sweep, and a one-id `pdca flow <split-parent>` whose
  adopted children form several waves (it folds between them, docs/07-crosscutting.md:796-798;
  the tracker body's "single-issue `flow` … do not change" is narrowed to the no-adoption
  one-id run — see `Supersedes:`). What does NOT change: the last wave of any run, a run with
  one wave (a one-id run with no adoption included), `--no-publish`, merge mode, dry runs,
  and the standalone `pdca signoff --accept`. Partial fix of #395.
- **Defect:** the #395 report: a 13-issue pdca-pdca batch whose wave 0 published four
  draft PRs that conflicted pairwise (all touched `config.py`, no `Conflicts with`
  declared); the fold then stopped the run with nine bundles unbuilt. Since #674 the fold
  holds the conflicting bundle instead of stopping, but only after both PRs are open.
- **Rulings (binding):** recorded in the parent's re-planned brief,
  `results/issue_395/brief.md:9-21` (2026-10-23 v9 sign-off, 2026-10-25, 2026-10-27 Plan),
  and in this bundle's round-3 sign-off, `results/issue_782/iteration-v3/SUMMARY.md` §9
  (2026-11-04).
  - 2026-10-25: every accepted bundle ends in a PR. Do NOT rebuild the iteration-1..5
    "hold after accept" design (`conflict-hold.json`, a COMPLETE bundle with no PR).
  - 2026-10-23: "a conflict" = the accepted siblings plus the candidate, folded in name
    order, make the fold hold more bundles than the accepted siblings alone. The
    conflict-row override loophole is accepted. The split-during-last-wave case is a
    follow-up.
  - 2026-10-27, check-failure policy: when the check cannot complete (it cannot run, or it
    breaks the shared integration worktree), the accept is REFUSED. A tick on that row
    means "retry the check", never "publish anyway": the next accept runs the check again,
    and if it fails again the row is re-opened unticked. There is NO shared-path fallback.
    Row keys never include the free-text error cause.
  - **2026-11-04, C2 carve-out (NEW):** a same-wave sibling whose would-be commit cannot be
    built (its `patch.diff` no longer applies onto the ref publish cuts its branch from) is
    not a trial partner — publish will never push it and the fold will never merge it — so
    it is left out of the trial and the candidate is checked against the remaining
    siblings. This narrows the 2026-10-27 rule for a failure that is the SIBLING's own; it
    is not the shared-path fallback that rule forbids (a sibling that IS buildable is a
    partner whether or not it shares a file with the candidate). The candidate's OWN
    would-be commit failing to build is still "cannot complete → refused".
  - **2026-11-04, C1 deferral (NEW):** the stale same-wave row that stays open after a
    partner's publish fails is left to the 0.62 follow-up (a driver-owned accept-check
    record, refs #712; `iteration-v3/SUMMARY.md` §10). This slice changes nothing there
    beyond its own messages: the row, the step and the parked line must not point the human
    at a PR of the partner that may not exist.
  - **2026-11-04, docs/docstring (NEW):** "the bundle accepted first is kept" is true only
    until an override: the sentence (docs/07-crosscutting.md and the `same_wave_clash`
    docstring) gains "unless an earlier override already has the fold holding a bundle of
    the wave". Count rule unchanged.
- **Definitions (binding for Do and Check):**
  - *Already-accepted sibling* of a candidate = a bundle of the SAME `_drive_wave` call's
    `wave` (the wave's `runnable`, flow.py:3092 ff.) that resolves to the candidate's
    `(repo, base)` target (`integrate._fold_candidates`, integrate.py:245) and is COMPLETE at
    the moment the candidate's accept is applied (`flow._apply_decision`). Nothing else. A
    finished id the pre-wave carry put on the line (`_carry_finished`, flow.py:1797, called
    at :3271-3274; a COMPLETE id named in the run is skipped by `flow_ids`, :3763 ff., and
    never enters `runnable`) is part of `pre`, so a conflict with it is a #747 line conflict
    — out of scope and still caught only at the fold. `held_unpushed` / `held_conflict` are
    filled after the wave (flow.py:3486-3493, :3503-3510), so they never name a same-wave
    bundle and are not a filter here.
  - *Trial partner* **(NEW)** = an already-accepted sibling whose would-be commit CAN be
    built. A sibling publish will never push is left out of the trial, named on stderr with
    why (the stderr line is the only record; no row, no refusal), and the candidate is
    checked against the remaining partners; with none left, the accept needs no trial.
    "Publish will never push it" is decided by exactly three tests, each a read of the
    sibling's own inputs and none of the worktree's health **(revised, plan review r4)**:
    (1) `publish.cut_base` gives it no cut (no usable target, a `Stacks on` prerequisite
    with no published branch); (2) after the fetch, its cut ref does not resolve to a
    commit (`git rev-parse --verify <ref>^{commit}` fails — the `Onto branch` PR branch or
    the recorded line tip is gone); (3) on a clean checkout of that ref, `git apply --check
    <its patch.diff>` rejects (the same patch publish would `git apply`, publish.py:302-303).
    Every other failure while building a sibling's commit — the `checkout --detach` of a ref
    that resolves, the `apply` after a passing `--check`, `add`, `commit`, reading HEAD — is
    the tree's or the check's, not the sibling's, and refuses the candidate as "could not
    complete" (an index lock or a half-reset tree must never read as "the sibling can't be
    built", which would drop every sibling and accept the candidate unchecked). So do the
    failures outside any one sibling's build: the lock, the fetch, starting the line branch,
    reading `pre`, a merge that fails with no conflicting path, a tree that cannot be put
    back.
  - *Candidate with nothing to publish* **(stated, plan review r4)** = a candidate that is
    not an `integrate._fold_candidates` member (no `patch.diff`, an empty one, a
    close-disposition bundle with only `state.CLOSE_MARKER`, no usable target —
    integrate.py:194-197, :245-253, :344-352). The fold never merges it, so it can be in no
    same-wave conflict: it has no siblings, no trial runs, and its accept goes on as today.
    (The round-3 code already does this: `_same_wave_siblings` returns `[]` when
    `_fold_candidates([d])` is empty. The fail-closed rule below is about a check that RAN
    and did not complete; it does not apply to a candidate for which no check is owed.)
  - *`pre`* (the trial's merge target) = exactly what the fold would merge onto for that
    target when this wave ends: the run's integration line for the candidate's target at
    the tip the run last pushed (`integ[target]` / `folded_tips[target]`, flow.py:3199,
    :3524-3527 — seeded by the carry or by an earlier wave's fold), or
    `<base_remote>/<base>` when the run has no line for that target yet (wave 0 with no
    carry). `_drive_and_act` (:3092) holds `integ` / `folded_tips` and hands `_drive_wave`
    (:2830) what it needs to compute `pre` per target, for both accept routes. Whether a
    bundle was built on a base of its own (#727, `_base_plans` / `_bundle_bases`,
    flow.py:1164, :1186) does not change `pre`: the fold merges onto the line either way.
  - *Conflict* = `integrate._held_by`'s rule (integrate.py:1855-1881), no more: the
    candidate's would-be commit merges cleanly onto `pre` alone but NOT onto `pre` plus the
    trial partners merged in name order. Only `_held_by` holds count toward the 2026-10-23
    hold count — never `_held_by_line` (#747, :1882). A candidate whose would-be commit does
    not merge onto `pre` alone is NOT a same-wave conflict: it is accepted, and the fold's
    existing behaviour for it (a #747 hold, or the `IntegrationError` stop, flow.py:3511-3518)
    is unchanged.
  - *Would-be commit* of a bundle = its `patch.diff` applied on the ref publish cuts its
    branch from (publish's `checkout_base`, publish.py:257-265; an `Onto branch` bundle's PR
    branch, `_publish_stacked` :472) — built locally in the fold's shared integration
    worktree for the target, under the fold's lock (`integrate.integ_lock`, integrate.py:308,
    entered on a `contextlib.ExitStack` as `_fold_lines` does, flow.py:1325), never pushed;
    the tree is reset on every exit path.
- **Success criterion:** on the real-git `StackFoldGit` fixture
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
- **Falsifiability:** RED on `StackFoldGit`. Today `_apply_decision` (flow.py:134-213) only
  checks C6 (flow.py:176-179), so in (a) both bundles reach COMPLETE, the publish loop
  (flow.py:3426-3456) pushes both and calls `gh pr create` twice before the fold
  (flow.py:3503-3510) holds B. `test_signoff_orphan.py:130-240` shows how to drive the
  real `_drive_wave`. Do NOT copy `test_flow_same_wave_conflict.py:119-129`, which stubs
  `_drive_wave` and accepts with `sb._accept` — every leg would pass on both sides. Legs
  (e)–(e4), (h)–(h3), (i), (i2), (k) are red because the row, the retry rule, the
  re-offer bound and the park do not exist on `main`. (e5) is red against the round-3 patch
  too (there 11 and 12 are refused "could not complete") and green on `main` (where 11/12
  publish) — it is the leg that proves the carve-out; its red for C4 comes from the
  feature's absence on `main` only indirectly (on `main` no stderr line names 10 as left
  out), so assert that line. (k) run 2's "no PR wording" and (D) are the amendments' own
  red against the round-3 patch (`iteration-v3/patch.diff` writes "once issue_10's PR has
  merged"). (e6) is red on `main` (nothing refuses) and green on the round-3 patch (it
  refuses every failure): it exists to keep the carve-out from widening, and must stay green
  once (e5) is.
- **Invariant to restore:** in a `pdca flow` run, an accepted (COMPLETE) bundle is one the
  run can publish without a same-wave textual conflict, and an accept is never granted on
  a check that did not complete. Sources: the 2026-10-25 ruling; project CLAUDE.md ("On an
  accept, publish … the driver opens a draft PR"); the C6 accept-guard. Binds every accept
  route of a flow run (pre-apply flow.py:2900-2905, post-session apply :2913-2915, both via
  `_apply_decision`). A sibling the run can never publish is outside "what the run can
  publish", which is why the C2 carve-out does not breach it.
- **Design pointers:**
  - Start from `results/issue_782/iteration-v3/patch.diff` (reviewed clean on 565b373).
    Its shape: `integrate.same_wave_clash` / `_would_be` / `_wave_holds` / `_back_on` /
    `_put_back_after`; `flow._same_wave_refused` and its `_refuse_conflict` /
    `_refuse_unchecked` / `_write_refusal` / `_parked` / `_park_replan` / `_unpark` /
    `_replan_unparked` / `_same_wave_starts` / `_report_same_wave`; `publish.cut_base` +
    `_checkout_base` (shared with `publish`); `signoff.reopen_needs_human_item`;
    `state.SAME_WAVE_REFUSAL` (in `DOWNSTREAM_OF_BRIEF`) and `state.SAME_WAVE_PARKED` (not);
    the `test_flow_slice.py` stub of `same_wave_clash`. Re-apply it, then amend. Names are
    Do's to keep or change.
  - **C2 amendment:** in `same_wave_clash`, a sibling is dropped from `order` — with a
    stderr line naming it and why, before the `alone` / `held` folds — on exactly the three
    sibling-own tests of the Definitions: `cut_base` None; `git rev-parse --verify
    <ref>^{commit}` fails after the fetch; `git apply --check` rejects on the clean checkout
    of that ref. Put the `rev-parse` and the `apply --check` into `_would_be` (or a probe
    before it) as steps of their own, so a failure of the `checkout --detach`, the real
    `apply`, `add`, `commit` or the HEAD read keeps raising `IntegrationError` — for a
    sibling and for the candidate alike — and reaches `_refuse_unchecked`. The candidate's
    own `cut_base` None / unresolvable ref / rejected `--check` also still raises. Any
    failure outside one sibling's own build (lock, fetch, `checkout -B`, `pre`, `_merge`
    with no conflicting path, `_back_on`) still raises. With no partner left, return None
    without a trial. A candidate `_fold_candidates` does not carry never gets here
    (`_same_wave_siblings` → `[]`); keep that guard.
    `_same_wave_siblings` stays as is (it picks COMPLETE same-target siblings; the
    buildability filter belongs with the build, where the cut ref is known).
  - **C1 amendment:** `_same_wave_conflict_row`, the `step` in `_refuse_conflict`, and
    `_merged` — drop the "PR has merged" wording (see Messages). `_report_same_wave`
    reprints the stored `step`, so fixing the stored text fixes the parked line; a record
    written by an earlier run with the old wording is out of scope (no migration).
  - **Docs amendment:** docs/07-crosscutting.md's inserted same-wave paragraph (round-3 patch
    adds it after :790) and the `same_wave_clash` docstring, per (D); the paragraph also
    gets one sentence for the carve-out: a sibling whose patch no longer applies where
    publish would cut it is left out of the check (named on stderr) and is held as unpushed
    at the fold as today.
  - Accept path: `flow._apply_decision` (flow.py:134, C6 refusal :176-179 returning
    `"blocked"`), `flow.accept_blockers` (:215), the two routes in `flow._drive_wave`
    (:2830; pre-apply :2900-2905, post-session :2913-2915). `_drive_wave` is called from
    `_drive_and_act` (:3092), which knows `k`, `wave_list`, `do_publish`, `integ` and
    `folded_tips`.
  - Row: `signoff.ensure_needs_human_item` (`signoff.py:177`), as `accept_blockers` uses
    for the unreadable-ledger row (flow.py:215-238). Key each row by kind + partner(s) +
    file(s) for a detected conflict, and by kind alone for a check failure. Re-opening a
    ticked row (e2/e4) is the ONE deliberate exception to "a tick is final clearance" (C6),
    used only for this feature's check-failure row after a refused retry; its docstring says
    so.
  - Park (leg i): a marker in the bundle's files (not in `state.DOWNSTREAM_OF_BRIEF`),
    honoured by `_apply_decision` (:210-211) and by `_build_all` / the stuck check in
    `_drive_wave`. It binds only while the bundle is ITERATE_PLAN (`state.py:26`, `:191`,
    `:386`); its contents are never read (presence is the marker). It is removed by the
    next `pdca flow` run that takes the bundle on, before that run's Plan pre-pass and wave
    layout: once the run's re-open leaves the bundle UNPLANNED, or at once when the bundle
    is no longer ITERATE_PLAN (its iterate-plan was applied another way in between — see
    Cases, "Record files").
  - Rule to mirror, not reinvent: `integrate.fold` with `held_out` / `wave`
    (`integrate.py:355`, contract :473-475, hold :647-669), `integrate._held_by` (:1855),
    `integrate._trial` (:2165), `_fold_candidates` (:245), `integ_lock` (:308).
  - "Offered once" marker: lives in the bundle's files, is reset (not deleted) at wave
    start of each run, starts over when the bundle is rebuilt (i2), and does not change the
    plain C6 path.
  - Do NOT carry over `results/issue_395/iteration-v5/patch.diff`'s `conflict-hold.json` /
    `held_conflict` code, or `iteration-v9`'s shared-path fallback (`same_wave_overlap`)
    and its tick-means-publish handling of check failures.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Reproduction:** n/a (new behaviour); leg (a) shows today's double publish; leg (e5)
  shows the round-3 regression the carve-out removes.
- **Repro instruction:** on `main` (565b373), `cd template && PYTHONPATH=src python3 -m
  unittest tests.test_flow_same_wave_accept_trial` with the test file in place: (a) fails
  because both of the conflicting pair reach COMPLETE and `gh pr create` is called twice;
  with `iteration-v3/patch.diff` applied, (e5) fails because 11 and 12 end AWAITING_SIGNOFF
  with a "could not complete" row naming no cause while stderr says "issue_10's would-be
  commit could not be built".
- **Cases:**
  - Run shape: last wave / one wave / `--no-publish` / merge mode / dry run / standalone
    `pdca signoff --accept` → no check, as today (legs g; Goal). Stack-mode non-final wave
    with publish on (multi-id, `--from-csv`, one-id over a split parent) → checked.
  - Accepted siblings on the candidate's target: none → no check, accepted (e). One or
    more → each is a partner iff its would-be commit builds (Definitions).
  - A sibling that is no partner — `cut_base` None, cut ref does not resolve, `git apply
    --check` rejects on the clean checkout of the ref → left out, stderr names it, candidate
    checked against the rest (e5, e5b); at the fold it is `held_unpushed` as today. Any
    other failure building a sibling's commit → refused "could not complete" (e6). A sibling
    built on a base of its own (#727) or an `Onto branch` sibling → built where publish cuts
    it (a4).
  - A candidate the fold does not carry (no / empty `patch.diff`, close marker, no usable
    target) → no siblings, no trial, accepted as today (Definitions). No required leg; Do
    MAY add an assertion to (e) with an empty-`patch.diff` candidate accepted after A on the
    same target (`same_wave_clash` not called, no row).
  - The candidate's own would-be commit: `cut_base` None or does not build → refused
    "could not complete" (e); the way out is a tick (retry) or iterate-do (rebuild on the
    moved base), both of which already work (e2, i2).
  - Trial: no new hold → accepted (b); new hold → refused with partners + files (a, a2, c);
    row ticked → accepted, the fold holds one (d). Conflict with `pre` alone → not this
    feature's (a3). The hold count is `_held_by` only; an override already holding a bundle
    is the accepted loophole (D).
  - Check infrastructure fails (lock, fetch, line start, `pre`, merge with no conflicting
    path, tree not put back) → refused "could not complete", row keyed by kind alone, tick
    = retry, re-opened on a failed retry, run not stopped at accept, fold's stop unchanged
    (e, e2, e3, e4).
  - After a refusal, the session: writes nothing → one more session, then parked (h, h2,
    h3); `accept` with the row open → C6 refuses (today); tick + `accept` → check again (d,
    e2); `iterate-plan` → parked to the next run, re-planned first there, re-open failure
    keeps it parked (i); `iterate-do` → rebuilt this run, fresh count (i2); `discontinue` →
    DISCONTINUED (i2). Standalone `pdca signoff --iterate-plan` → fresh session on re-run (j).
  - The partner's publish fails after the refusal → the refused bundle's row stays open
    and stale (0.62 follow-up, #712); re-run with a plain accept → C6 refuses, one session,
    parked, no PR wording; tick + accept → no sibling, published (k).
  - SUMMARY reassembled → row gone, next accept checks again (f).
  - **Record files (stated, plan review r4):** the refusal record
    (`state.SAME_WAVE_REFUSAL`, in `DOWNSTREAM_OF_BRIEF`) is archived with the attempt. One
    that is missing, unreadable or malformed (not a dict with string `row` / `why` / `step`
    and an int `offered`) reads as ABSENT: no park — the bundle is offered a session every
    pass like a plain C6 refusal — and the next accept runs the check again; one that cannot
    be written is the same case. One an earlier run wrote with the old "PR has merged" step
    reads fine and is reprinted as it is (no migration; out of scope). The "offered" count
    lives in that record (`offered`), so it fails the same way. The park marker
    (`state.SAME_WAVE_PARKED`, not in `DOWNSTREAM_OF_BRIEF`) outlives the run; an unreadable
    marker is a present marker; its lifecycle is the Design pointer above.
  - **A parked bundle reached outside `pdca flow` (stated, plan review r4):** the park holds
    only while B is ITERATE_PLAN. `pdca run B` or `pdca signoff B --iterate-plan` by hand
    re-opens B as today (ITERATE_PLAN is not in `HALTED`, state.py:32): B is then no longer
    ITERATE_PLAN, so the next flow run that takes B on just removes the marker and treats B
    as today — if B reaches it AWAITING_SIGNOFF, B is offered a session as in (h3)/(j); it
    is NOT parked again. A later flow run that does not drive B leaves B and its marker
    alone. `pdca signoff B --accept` on a parked B is the standalone path (out of scope,
    today's behaviour): C6 refuses on B's still-open row; with the row ticked, `signoff.record`
    overwrites §9 and B is accepted and published standalone, and the stale marker is removed
    by the next flow run that takes B on. No leg; these are the round-3 `_unpark` rules
    (a marker on a non-ITERATE_PLAN bundle is unlinked and the bundle is not re-opened).
  - A finished id on the line via the carry → part of `pre`, never a sibling (#747, out of
    scope). Row keys never carry the error cause (e4).
  - **Fail-closed rule:** anything not listed that keeps the check from completing refuses
    the candidate with the "could not complete" row; nothing is accepted on a check that did
    not complete, and a sibling is left out of a trial ONLY for the three sibling-own tests
    listed above (never for a failed `checkout` / `apply` / `commit` step as such). The rule
    governs a check that is owed — a candidate with siblings; a candidate the fold does not
    carry owes none.
- **Scope (one logical fix) / out of scope:** the accept-time same-wave refusal in a flow
  run's stack-mode non-final waves, every accept route in `_drive_wave`, the `pre`
  plumbing from `_drive_and_act`, the check-failure policy with the C2 carve-out, the
  tick-reopening row writer in `signoff.py`, the bounded re-offer, the parked iterate-plan
  (not iterate-do) — including its cross-run half: the `apply_now=False` branch in
  `_apply_decision` (flow.py:210-211) and the next run's unpark-and-re-plan before its Plan
  pre-pass, `_build_all` (flow.py:526) and wave layout — the extraction of
  `publish.cut_base` + `_checkout_base` out of `publish.publish` (publish.py:257-265) so
  the trial and publish share ONE cut rule (a refactor of publish's production path; no
  behaviour change to publish, pinned by (a4)/(a4-neg)), the message wording (C1), and
  `docs/07-crosscutting.md` (same-wave
  paragraph :777-790 gets the refusal, the override with its loophole sentence (D), the
  retry-only check-failure rule, the carve-out, the park, and the fact that a
  line-plus-sibling conflict, #747 `_held_by_line`, is still caught only at the fold;
  exit-code paragraph :792-803 says a refused bundle is unfinished — exit 1 in a multi-id
  run; in a one-id run over a split parent AWAITING_SIGNOFF counts as finished, cli.py:798,
  so the exit code there is 0 or 3 and the row plus the stderr line are the signal). /
  Out of scope: retiring or re-checking a stale row whose partner is no longer a sibling
  (the 0.62 driver-owned accept-check record, refs #712); `cli._signoff` decision cleanup
  (780, merged) and `waves.diff_files` (781, merged); the last wave and one-wave runs;
  re-sequencing a refused bundle within the run and writing `Conflicts with`
  automatically; #747 line-work conflicts (including a finished id the carry put on the
  line, and a candidate that conflicts with `pre` alone); the issue's layer 1 (Plan-exit
  advisory); the standalone `pdca signoff --accept`; merge mode; `_audit_wave_overlap`
  (flow.py:1969); documenting "accepted ⇒ PR" with its two existing exceptions; a dedicated
  test leg for the one-id split-parent shape (same `_drive_and_act` code path; its exit code
  is cli.py:798's existing one-id rule — AWAITING_SIGNOFF counts as finished there, pinned
  on `main` — not a rule this slice adds; Do MAY add the leg if the fixture drives a split
  parent cheaply); migrating a refusal record an
  earlier run wrote with the old PR wording; caching sibling would-be commits across accepts
  (the O(n²) note of the round-3 code review).
- **External dependencies:** none
- **Test file:** `template/tests/test_flow_same_wave_accept_trial.py` (new on `main`; the
  round-3 version is `results/issue_782/test_flow_same_wave_accept_trial.py`, identical to
  the one in `iteration-v3/patch.diff` — start from it). Import modules only
  (`from pdca_harness import assemble, autoiterate, cli, flow, integrate, leaves, publish,
  signoff, state`), so the red leg imports and fails on assertions
  (`engine/scripts/run-verify.sh:222-247`: a module that fails to import on the red leg is
  UNVERIFIABLE, not red). Load the fixture by path as `test_flow_same_wave_conflict.py:36-39`
  does; reuse its `_edit` (:45-49), `gh` stub (:108-117) and `_publish_bundle` /
  `publish.draft_texts` stubs (:131-157). Drive each run through `flow.flow_ids` (as
  `cli._flow` does, cli.py:667) with a `holds` dict. Stub `flow._build_all`; do not stub
  `flow._drive_wave`. `test_flow_slice.py:1335-1370` keeps its `same_wave_clash` stub.
- **Citations expected:** Do cites path:line on the target branch for every change. The
  composition to mirror: the trial = `integrate.fold`'s `held_out` branch
  (integrate.py:647-669) on `_held_by` (:1855); the would-be commit = publish's own steps
  (publish.py:302-303) on its `checkout_base` (:257-265); the lock = `_fold_lines`
  (flow.py:1325); the row = `accept_blockers`'s unreadable-ledger row (flow.py:215-238);
  the unpushed hold the carve-out defers to = flow.py:3486-3493.
- **Difficulty:** high
- **Conflicts with:** 843, 844, 740, 840, 893, 894
- **Ordering note:** `Depends on: 780` records a real dependency: the recovery text this
  bundle writes (the row's step, the docs) points the human at `pdca signoff <id>
  --iterate-plan`, which is only safe because 780 makes `cli._signoff` delete the stale
  `signoff-decision`; leg (j) checks it. 780 is COMPLETE and MERGED (PR #848, on
  `origin/main` 333990e), so the edge is satisfied: `check_dep_graph` accepts a COMPLETE
  out-of-batch prerequisite and `_runnable` releases this bundle through
  `merged.merged_into` (#647). 781 (`waves.diff_files`, PR #847) is merged too and is not
  a dependency.
  `Conflicts with`: 843 and 844 (464's children) edit the wave/publish/fold block
  (flow.py:3092-3535) and `docs/07-crosscutting.md`'s wave_mode section; 740 rewrites
  `docs/07-crosscutting.md`'s stop/hold wording (:687-803); 840 edits the merge branch at
  the same wave boundary and declares 782 back; 893 and 894 are 654's split children (654
  itself is COMPLETE-by-split and is no longer a schedulable partner) — both change
  `integrate.fold` / `_fold_lines` and declare 782 back. None is a build-on dependency; all
  are PLANNED, so each pair lands in different waves of any batch that holds both.
- **Supersedes:** the 2026-10-27 check-failure ruling as recorded in the #782 tracker body
  ("Nor is it accepted when that check cannot complete … There is NO shared-path
  fallback") and in `results/issue_395/brief.md:16-21`, narrowed by the 2026-11-04 C2
  ruling: a sibling whose would-be commit cannot be built is not a partner, so its failure
  does not make the candidate's check "incomplete". Recorded at
  `results/issue_782/iteration-v3/SUMMARY.md` §9 (Eduard Ralph, 2026-11-04). Also the
  tracker body's Goal sentence "single-issue `flow` … do[es] not change": narrowed to a
  one-id run with no adoption. A one-id `pdca flow <split-parent>` whose adopted children
  form several waves runs the same `_drive_and_act` waves and folds between them
  (`_adopt_split_children`, flow.py:3421; docs/07-crosscutting.md:796-798), so it IS
  checked; ruled at the round-1/2 plan review of this bundle (Plan-review response below),
  carried in the round-3 brief that was signed off clean on 2026-11-04. Before publish, a
  comment on #782 quoting both narrowings annotates the tracker body (publish's
  tracker-comment is the place; the body itself is not rewritten).
- **Disposition hint:** new-feature
- **Prior-art check:** by affected path on `origin/main` (565b373, fetched 2026-11-04):
  `git -C ../pdca-harness log --oneline origin/main -n 6 -- <path>` —
  flow.py: cb632fc, ae429de, 5f67c51, ddf062e, 971138f, bd1d805; integrate.py: ae429de,
  2ed41bf, 5f67c51, ddf062e, ef4dcd2, 96a3797; publish.py: ae429de, 2f54714, 96a3797,
  77ce66a, c1f2306, b21f248; signoff.py: 297d00e, 1bc12a5, fd904bb, 15e7831, 2407965,
  c6784ec; state.py: 25c73cd, 1bc12a5, 5ced9bd, 7ab824f, 0881af9, a5a4d25;
  docs/07-crosscutting.md: cb632fc, ae429de, 25c73cd, 97ecadb, 0907a91, f4a80f9;
  test_flow_slice.py: c0530b4, 89c2017, 1b6831b, 4b54cbe, b21f248, 4814b3d;
  test_flow_same_wave_conflict.py: d51849a (#747), 89c2017 (#727), 0c263a9 (#674);
  test_flow_same_wave_accept_trial.py: no history. None checks a conflict before accept;
  #674/#747 hold at the fold after publish. Closed-unmerged PRs touching any of those paths
  (the INTEGRATION §5 command): 649, 648, 639, 638, 637, 600, 599, 598 — carry, merge-mode,
  integration-branch and auto-iterate work, none an accept-time check. Open PRs touching
  flow/integrate/publish/signoff: none. Parent #395 iterations 1–9 and this bundle's rounds
  1–3 are the prior attempts (1–5 rejected design; 395 v6–v9 and 782 r1–r3 this design;
  r3 reviewed clean, re-planned for the three rulings above). This answers the two T5
  items deferred from round 3 (`deferred-findings.json`).
- **Depends on:** 780

Plan-review response (rounds 1–2, kept): findings addressed in place — rulings provenance
cited; `holds` defined; the `_build_all` stub writes `patch.diff` from the same `changes`;
"already-accepted sibling" is the same `_drive_wave` wave only; runs go through `flow_ids`;
`pre` defined as the line tip; legs (a2)/(a3)/(a4) added; `Depends on: 780` kept (merged);
Conflicts note explains 843/844; leg (i) names the new `_apply_decision` branch, (i2) rules
iterate-do; the one-id split-parent shape is in scope with its exit rule; the tick-reopening
writer is named; the "two batches" claim replaced by the #395 report.

Plan round 4 (2026-11-04, this re-plan): round 3 reviewed clean; brief amended for the §9
rulings — (e) narrowed to the candidate's own / the check's failures, (e5)/(e5b) added for
the C2 carve-out, (k) re-ruled per C1 with the no-PR wording, (D) added, every `path:line`
re-resolved on 565b373 (the target moved ~400 lines in `flow.py` since round 2), `Cases:`,
`Supersedes:`, `Repro instruction:` added, `Conflicts with` 654 → its children 893, 894.

Plan-review response (round 4, 2026-11-05 — findings in `plan-advisory-plan-reviewer.md` and
`plan-advisory-plan-cases.md`): revised in place — (1) the C2 carve-out's sibling-own causes
are now three deterministic tests (`cut_base` None; `rev-parse --verify` fails; `apply --check`
rejects on a clean checkout of the ref), every other build failure refuses, and leg (e6)
injects a tree fault during a sibling's build and asserts refusal; (2) (e5) must fail 10's
publish through publish's own `checkout -B` + `git apply`, and (a4-neg) ties the trial's
"left out" to that same failing step; (3) the one-id split-parent shape is recorded under
`Supersedes:` with its ruling source, and the tracker comment quotes it — no new leg, because
its exit code is cli.py:798's existing pinned rule; (4) Scope now names the `publish.cut_base`
extraction, the `apply_now=False` branch and the cross-run unpark explicitly so the sign-off
can decide whether any belongs in a follow-up — the brief stands on keeping them: each was
ruled in rounds 1–3 and reviewed clean, and the trial cannot share publish's cut rule without
the extraction; (5) a candidate the fold does not carry owes no check (Definitions, Cases);
(6) the refusal record / offered count / park marker each have a stated failure policy
(Cases, "Record files"); (7) a parked bundle reached by `pdca run`, `pdca signoff
--iterate-plan` or `pdca signoff --accept` is stated (Cases) — the park binds only while the
bundle is ITERATE_PLAN, as the round-3 `_unpark` already does.

## Iteration 4 — carry-forward (from the previous attempt)
- Sign-off rationale: Sign-off 2026-11-05: the core rule, the C2 carve-out, the C1 wording and the docs are accepted as built. The round-4 Plan findings are resolved in the brief (brief.md:565-581); the size backstop is overridden (carve-out was ruled into this slice at round 3, kept). Rebuild for two defects only, keep everything else: 1. integrate.py:926 — the carve-out's third test runs `git apply --check <patch>` against the integration worktree, which keeps ignored files (`_reset_tree` cleans without `-x`). A leftover ignored file at a path a sibling's patch creates makes `--check` fail, the sibling is read as unbuildable and dropped, and the candidate is accepted unchecked (fail-open). Run the check as `git apply --check --cached` after the detached checkout so only the ref and the patch are read; the real `apply` that follows keeps raising a plain IntegrationError (refuse) if the tree is dirty. Add a leg: an ignored leftover in the worktree at a path a sibling's patch adds; assert the sibling is still a partner and the candidate is checked against it. 2. Two of the three "left out" causes and the candidate's own missing cut have no test — mutation shows all 29 legs stay green when (a) a sibling with `cut_base` None (integrate.py:826-835) or an unresolvable cut ref (integrate.py:920-922) refuses instead of being left out, or (b) the candidate's own `cut_base` None is left out instead of raising. Add legs: a sibling (Onto branch) whose PR branch is deleted before the candidate's accept — after the prune fetch its ref does not resolve; assert it is left out with the stderr line, the candidate is checked against the rest, nothing refused; a sibling with no cut, same assertions; and the candidate with `cut_base` None, assert the "could not complete" refusal. Non-blocking, builder's call: `_prepare_worktree`'s fetch at integrate.py:2600 uses attempts=1 on a path that now runs on every accept with a sibling; attempts=2 (as #695) would cut spurious refusals.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Sign-off 2026-11-05: the core rule, the C2 carve-out, the C1 wording and the docs are accepted as built. The round-4 Plan findings are resolved in the brief (brief.md:565-581); the size backstop is overridden (carve-out was ruled into this slice at round 3, kept). Rebuild for two defects only, keep everything else:
  1. integrate.py:926 — the carve-out's third test runs `git apply --check <patch>` against the integration worktree, which keeps ignored files (`_reset_tree` cleans without `-x`). A leftover ignored file at a path a sibling's patch creates makes `--check` fail, the sibling is read as unbuildable and dropped, and the candidate is accepted unchecked (fail-open). Run the check as `git apply --check --cached` after the detached checkout so only the ref and the patch are read; the real `apply` that follows keeps raising a plain IntegrationError (refuse) if the tree is dirty. Add a leg: an ignored leftover in the worktree at a path a sibling's patch adds; assert the sibling is still a partner and the candidate is checked against it.
  2. Two of the three "left out" causes and the candidate's own missing cut have no test — mutation shows all 29 legs stay green when (a) a sibling with `cut_base` None (integrate.py:826-835) or an unresolvable cut ref (integrate.py:920-922) refuses instead of being left out, or (b) the candidate's own `cut_base` None is left out instead of raising. Add legs: a sibling (Onto branch) whose PR branch is deleted before the candidate's accept — after the prune fetch its ref does not resolve; assert it is left out with the stderr line, the candidate is checked against the rest, nothing refused; a sibling with no cut, same assertions; and the candidate with `cut_base` None, assert the "could not complete" refusal.
  Non-blocking, builder's call: `_prepare_worktree`'s fetch at integrate.py:2600 uses attempts=1 on a path that now runs on every accept with a sibling; attempts=2 (as #695) would cut spurious refusals.
- Full previous attempt preserved in `iteration-v4/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 5 — carry-forward (from the previous attempt)
- Sign-off rationale: Sign-off 2026-11-05 (round 5): the two round-4 defects are fixed as asked (`--cached` check, the "left out" legs); the core rule, carve-out, wording, docs and the fetch retry stand as built. Size backstop overridden again (168 KB; carve-out was ruled into this slice at round 3). Rebuild for ONE defect, found by the adversary and confirmed in code, keep everything else: 1. The check poisons its own worktree. `_would_be` (integrate.py:929-945) runs a real `git apply` of a sibling's patch in the shared integration worktree; when that patch adds a file `.gitignore` covers, `git add --all` skips it and `_reset_tree` (`clean -ffd`, no `-x`, integrate.py:2589-2602) leaves it on disk — both in `_back_on` and at the top of the next `_would_be`. The next check that builds the same sibling passes `--check --cached`, then fails at the real `apply` ("already exists in working directory") and refuses the candidate "could not complete" — a candidate that shares no file with anyone. A tick does not help; the human must delete the file by hand and the next check creates it again. Fix: after each would-be commit is built (and on the error path), remove exactly the paths the patch adds, ignored ones included — e.g. `git clean -ffdx -- <paths>` from the patch's new-file entries (or `git apply --summary`) — not a blanket `-x`, so the re-gate keeps its build caches. Add a leg with no leftover planted: `.gitignore` = `*.log`; wave 0 = 10 (edits shared.txt line 2 + adds ten.log), 11 (eleven.txt), 12 (twelve.txt); wave 1 = 20 `Depends on: 12`; all three accept in name order; assert 11 AND 12 are accepted and published with no row, 20 builds, and the worktree holds no ten.log after the run. The existing ignored-leftover leg (test :1085-1150) must keep passing: a leftover that is NOT the check's own still refuses on the real apply (fail-closed). 2. Same step, message: `_git` drops git's stderr (integrate.py:213-216), so the "could not be built" cause reads only "`git apply` failed onto <ref>, though `git apply --check` passed". Pass git's stderr for that one apply step into the `failed(...)` cause (integrate.py:921) so stderr names the file. The cause reaches stderr only, never the row key (e4 one-row rule unchanged). 3. `_reset_tree`'s docstring (integrate.py:2594) says "an ignored file never makes a checkout or merge refuse" — now incomplete, since this patch adds a `git apply` in that tree where an ignored file does block. Amend the sentence. Non-blocking, builder's call (code review): print the sibling "left out" lines after `_prepare_worktree` succeeds, or say "will be checked", so they do not read as contradicting a later "could not complete" line in the same run.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Sign-off 2026-11-05 (round 5): the two round-4 defects are fixed as asked (`--cached` check, the "left out" legs); the core rule, carve-out, wording, docs and the fetch retry stand as built. Size backstop overridden again (168 KB; carve-out was ruled into this slice at round 3). Rebuild for ONE defect, found by the adversary and confirmed in code, keep everything else:
  1. The check poisons its own worktree. `_would_be` (integrate.py:929-945) runs a real `git apply` of a sibling's patch in the shared integration worktree; when that patch adds a file `.gitignore` covers, `git add --all` skips it and `_reset_tree` (`clean -ffd`, no `-x`, integrate.py:2589-2602) leaves it on disk — both in `_back_on` and at the top of the next `_would_be`. The next check that builds the same sibling passes `--check --cached`, then fails at the real `apply` ("already exists in working directory") and refuses the candidate "could not complete" — a candidate that shares no file with anyone. A tick does not help; the human must delete the file by hand and the next check creates it again. Fix: after each would-be commit is built (and on the error path), remove exactly the paths the patch adds, ignored ones included — e.g. `git clean -ffdx -- <paths>` from the patch's new-file entries (or `git apply --summary`) — not a blanket `-x`, so the re-gate keeps its build caches. Add a leg with no leftover planted: `.gitignore` = `*.log`; wave 0 = 10 (edits shared.txt line 2 + adds ten.log), 11 (eleven.txt), 12 (twelve.txt); wave 1 = 20 `Depends on: 12`; all three accept in name order; assert 11 AND 12 are accepted and published with no row, 20 builds, and the worktree holds no ten.log after the run. The existing ignored-leftover leg (test :1085-1150) must keep passing: a leftover that is NOT the check's own still refuses on the real apply (fail-closed).
  2. Same step, message: `_git` drops git's stderr (integrate.py:213-216), so the "could not be built" cause reads only "`git apply` failed onto <ref>, though `git apply --check` passed". Pass git's stderr for that one apply step into the `failed(...)` cause (integrate.py:921) so stderr names the file. The cause reaches stderr only, never the row key (e4 one-row rule unchanged).
  3. `_reset_tree`'s docstring (integrate.py:2594) says "an ignored file never makes a checkout or merge refuse" — now incomplete, since this patch adds a `git apply` in that tree where an ignored file does block. Amend the sentence.
  Non-blocking, builder's call (code review): print the sibling "left out" lines after `_prepare_worktree` succeeds, or say "will be checked", so they do not read as contradicting a later "could not complete" line in the same run.
- Full previous attempt preserved in `iteration-v5/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
