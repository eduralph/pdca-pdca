# Brief — issue 1127 / flow-hold-publish-of-do-named-sibling

> The Plan artifact (docs 02 §PLAN). Human-authored. Do reads ONLY this file.
> The field labels below are parsed by the driver — keep the `- **Label:** value`
> shape. The success criterion is the load-bearing field: it is the sentence
> Check tests "did this work" against.

- **Slug:** flow-hold-publish-of-do-named-sibling
- **Defect:** An unattended `pdca flow` can refuse a forging Do and then publish the
  sibling bundle that same Do forged, in the same run.

  #1038 (commit 90cac18, PR #1125) makes a Do whose builder ran unconfined compare
  everything under the bundle root, outside its own bundle, with a record taken at
  launch. `_siblings_changed` (`template/src/pdca_harness/leaves.py:7012-7088` on
  `origin/main` bb9d9ec) prints one stderr line per changed bundle, saying "Its state
  must not be trusted", and returns those paths. If the root could not be checked, it
  returns the bundle root itself (`:7046-7052`). The paths reach only a local refusal
  string (`_siblings_said`, `:7091-7096`, used at `:7605-7612` and in the `_RetryHalt`
  handler at `:7548-7560`). `DoRefused` (`:3305-3312`) carries only the printed line.
  Nothing in `flow.py`, `driver.py` or `publish.py` reads them. `git grep` for
  `strayed|_siblings|DoRefused|must not be trusted` in those files finds no consumer.

  As docs/04-do.md:1045-1047 says, nothing in the named bundle is undone, so a forged
  set (patch.diff, passing `check-gates.json`, accepted `SUMMARY.md`) still reads
  `COMPLETE`. The wave loop in `_drive_and_act` takes every runnable bundle of the
  wave that reads COMPLETE (`flow.py:4876-4877`). It drafts and T4-gates its texts with
  the publisher leaf (`:4892-4903`) and publishes it (`_publish_bundle`, `:4909`,
  `:1078-1114`, then `publish.publish`). `publish.publish` checks only
  `state.state(d) == COMPLETE` (`publish.py:158-163`). The bundle is then folded or
  merged as accepted work (`:4916-4986`). So a draft PR is opened for work no Do built,
  no gate ran on and no human accepted. This is ADR-0017 `sev:critical` ("unevidenced
  sign-off"). The issue's line refs (`flow.py:4830-4834`) predate later edits; the
  lines above are current on bb9d9ec.
- **Success criterion:** In a `flow` run, when the Do of bundle A, run by the run
  itself, names bundle B as changed outside A's bundle, the run does not publish B.
  Specifically, the run does not call `publish.publish`, `publish.draft_texts`, the
  publisher leaf or the wave fold/merge on B. Instead the run holds B and prints on
  stderr one line that names B as not published this run. The line says why: the Do
  of A named it changed, so its state must not be trusted. It also says what to do:
  check it by hand, then `pdca publish <B>`. It also says plainly that the hold lasts
  only for this run: a later `pdca flow` or `pdca publish` will see B as COMPLETE and
  publish it, so B must be checked before either is run.

  A new test file, `template/tests/test_flow_forged_sibling_publish.py`, drives
  `flow.flow_ids` offline under the stub publisher. A's Do is a faked unconfined
  builder (the `generic` family). The criterion holds only when **every** one of these
  required cells passes:
  - **(a) Refused at copy-in, B in the same wave (the primary cell).** A plants a
    forged COMPLETE set into B. B is never passed to `publish.publish` or
    `publish.draft_texts`, and the stderr hold line for B appears, including its
    this-run-only wording.
  - **(b) Refused before a retry (`_RetryHalt`).** A's first attempt plants into B and
    no retry is spawned. B is held, as in (a).
  - **(c) The builder failed after planting.** There are two sub-cells. In one, the
    faked builder raises. In the other, it returns a failure. In both, B is held, as
    in (a). Today the names are lost on both paths: `redirects` is set in the
    `finally` at `leaves.py:7541`, but the builder's error goes on through
    `:7590-7600` or `raise err` at `:7642` without them. So this cell needs its own
    plumbing and cannot go green from a `flow.py` filter alone.
  - **(d) The bundle root was named "not checked".** Every other bundle of the run that
    has not been published yet is held. Use the root case fixtures in
    `WhatCannotBeCheckedAfterwards`.
  - **(e) B is in a later wave than A.** For example, B is a `Conflicts with` partner
    of A, so it lands one wave after A. B is held when its wave reaches publish.
  - **(f) A dependent of B is held.** C declares `Depends on: B`. C's Do is never run,
    C is never published, and stderr names C as held because of B. Assert this
    under the stub publisher. The Do-named hold must not be gated on `not dry`. The
    `held_unpushed` reach (#593) is filled only when `not dry` (`flow.py:4936`,
    `:4962`), so it cannot stand in for this cell.
  - **(g) Control.** A's builder stays inside its own bundle. Bundle B' has a COMPLETE
    set that the fixture plants **before the run starts**. No Do of the run named B'.
    B' is still published, as it is today. This control is deliberately byte-identical
    to the forged set. The fix must tell the two apart only by whether a Do of this
    run named the bundle, never by how its COMPLETE files look or how they got there.
    Do must not take a shortcut that keys the hold on anything else.
- **Falsifiability:** RED is reproducible offline on the C4 gate. The new test module
  is classified as a test (`template/tests/*.py`). `run-verify.sh` reverts only the
  production hunks (`flow.py`, `leaves.py`, and any other production file touched) and
  runs `tests.test_flow_forged_sibling_publish` from `template/` with
  `PYTHONPATH=src`. With the fix reverted, B reads COMPLETE after A's Do and is in
  `complete` at `flow.py:4876`, so `publish.publish` is called with B (stub publisher,
  `dry_run=True`, still called; `flow.py:1093-1096`) and the assertion goes red.
  Cells (b)-(f) go red the same way: with the fix reverted, nothing reads the names, so
  B (and in (d) every other bundle, in (f) C) is driven or published. Cell (g) is the
  control. It is green in both phases by design.

  One trap must be avoided. The module must import ONLY symbols that exist on `main`.
  Reach anything new through `getattr`, as `test_unconfined_sibling_bundles.py:61`
  does for `DoRefused`. Otherwise the red leg fails to IMPORT and the gate reports
  `PDCA-UNVERIFIABLE` (`run-verify.sh`, LOAD_FAILED) instead of a red.

  At Plan the red was established by code reading, not executed. No consumer exists
  (grep above), and the publish selection at `:4876-4880` is by on-disk state only.
  The fixture needs are all met offline. The faked unconfined builder is the existing
  fixture in `test_unconfined_sibling_bundles.py` (it monkeypatches
  `leaves._invoke_leaf_resilient`, uses the `generic` family, and needs no model CLI).
  The flow-over-a-batch setup has many offline peers (`test_flow_same_wave_conflict.py`,
  `test_flow_conflict_partner_hold.py`). Do must confirm the red leg actually executes
  the publish call. If the first attempt cannot reach publish offline, that is a §6
  item, not a reason to weaken the assertion.
- **Invariant to restore:** In a flow run, publication is a consequence of evidence
  that run can vouch for. No bundle that a Do in that run reported as changed by an
  unconfined builder, or that lies under a bundle root that Do reported as not
  checked, is published, drafted, folded or merged by that run. Each such bundle is
  held with its reason, and so are its dependents and `Conflicts with` partners, as an
  unpushed bundle's are (#593). Source: #1038's own contract, docs/04-do.md:987-1001
  and `leaves.py:7083-7087` ("Its state must not be trusted: check it by hand"). The
  harness's STOP discipline (CLAUDE.md "Check sign-off (human) — not the model's to
  perform") also applies: a draft PR follows only from an accepted sign-off. Self-test:
  this cannot be met by guarding `publish.publish` for one bundle. It spans the
  draft-texts pre-pass, the publish call, the fold/merge boundary and the
  dependent/partner holds.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Ordering note:** Independent of 1181 and 1182, which touch only
  `doctor.py` / `test_doctor.py`, with no shared files. Main only: the #1038 refusal
  this builds on is in `release/0.60` (v0.60.0-rc1/rc2) and `main`, not in
  `release/0.59`. So the defect as filed does not reproduce on the maintained line's
  tag v0.59.1 (INTEGRATION §2 maintenance rule). Filed against Milestone 0.61.0, and
  it is not a candidate regression. Not oversized: one invariant, two production
  files plus docs. Stays whole.
- **Surfaces:** data
- **Difficulty:** high — crosses `leaves.py` (the Do must make the names it found
  available to the run, from every way a Do can end) and `flow.py`'s wave loop (the
  draft/T4 pre-pass, publish, the stack fold / merge boundary, and the `_runnable`
  holds for dependents and partners), under lanes (threads). A reviewer must hold the
  fold/hold interactions in view.
- **Scope:** Make a flow run hold, and never publish, any bundle that a Do of that
  same run named as changed outside its own bundle (#1038), or every bundle under a
  root that Do named as not checked. Name each hold on stderr with its reason. Treat
  the held bundle as unaccepted for this run's fold/merge and dependent/partner holds.
  Add the test file. Update the #1038 limits text in `docs/04-do.md` (around
  `:1045-1047`) to say that a flow run holds such bundles from publish for that run
  only, and that a later `pdca flow` or `pdca publish` will publish them unless they are
  checked first.
  / out of scope: undoing or rewriting anything in the named bundle (#1038's rule:
  nothing is written there); persisting the hold across runs. A later run or a manual
  `pdca publish` still sees COMPLETE, and the human checks it by hand per
  docs/04-do.md. To make that gap visible, the hold line (criterion) and the
  `docs/04-do.md` amendment must both say that a later `pdca flow` will publish B. A
  persisted hold would be a follow-up issue: it needs a marker outside B, because
  #1038 writes nothing into B. A bundle the run already published in an earlier wave, before the
  forging Do ran (it cannot be unpublished; #1038's line already names it); bundles
  outside the run's drive set (the run never publishes them); the single-bundle
  library `flow.flow()` (`flow.py:861-935`), which publishes only the bundle it
  built, and that Do was refused; evidence provenance in general (#854); changing
  what `_siblings_changed` detects.
- **Cases:**
  - How A's Do ended:
    - (i) refused at copy-in (`leaves.py:7600-7625`): B held. **Criterion leg**, the
      primary test cell.
    - (ii) refused before a retry (`_RetryHalt`, `:7476-7486`, `:7543-7560`): B held.
      Same rule. **Required cell (b).** The retry fixture exists in
      `test_unconfined_sibling_bundles.py` as `BeforeARetry` (`:671`).
    - (iii) the builder failed or raised after planting (`AFailedBuilderThatPlanted`,
      `:710`). The names are printed, then the builder's own error goes on, and the
      names go no further (`:7590-7600`, `:7642`). B held. Same rule. **Required
      cell (c)**, which covers both the raise and the returned failure.
  - Where B sits in the run:
    - same wave as A: held. **Criterion leg (a).**
    - a later wave: held when that wave reaches publish. **Required cell (e).**
    - an earlier wave, already published: out of scope.
    - not in the run's drive set: out of scope (never published by the run).
  - What was named:
    - one bundle `issue_X` or an archived `completed/issue_X`: an archived one is
      terminal and never published; nothing extra.
    - the bundle root itself ("not checked", `leaves.py:7046-7052`): **every** bundle
      of the run not yet published is held for the rest of the run, with that reason.
      **Required cell (d).**
  - B's dependents and `Conflicts with` partners in this run: held, with the same reach
    as an unpushed bundle's (`_runnable`'s `held` / `unpushed`, #593). They are never
    built on a line that lacks B and never treated as having B's work. This hold
    applies in a dry run too. **Required cell (f)** covers the dependent.
  - Wave modes:
    - `stack`: B is not folded.
    - `merge`: B is not readied or merged.
    - `none`: B gets no PR, and the end-of-run no-PR report must not mask the hold
      reason.
  - `--no-publish`: nothing is published anyway. The hold line still names B, so the
    human knows not to publish it later.
  - `[driver].lanes` > 1: another lane's own legitimate write is named by #1038 too
    (docs/04-do.md:1048-1053). That bundle is held as well. This is accepted
    fail-closed behaviour; the line tells the human to check it and publish by hand.
  - Stub publisher (dry run): same hold. A dry run never "publishes" B either.
  - The forging Do's own bundle A: refused, so not COMPLETE and not published (as
    today).
  - Fail-closed rule: any Do outcome or bundle state not listed, where a Do of this
    run named a path under the bundle root as changed or not checked, holds every
    bundle under that path from this run's publish, draft, fold and merge, with a
    stderr line naming it and the reason. Never publish when it is unclear whether
    the bundle was named.
- **Repro instruction:** On `origin/main` (bb9d9ec), offline. Make an instance with
  two PLANNED bundles, `issue_1` and `issue_2`, in one wave (no dependency),
  `[leaves.builder]` in command mode with the `generic` family (unconfined), and the
  publisher stubbed. Fake A's builder, as in `test_unconfined_sibling_bundles.py`
  (`_Fake`, `:237`), to write its own outputs and also to plant into
  `results/issue_2/` a `patch.diff`, a passing `check-gates.json` and an accepted
  `SUMMARY.md` (the `GATES_PASS` / `ACCEPTED` constants at `:62-63`). Run
  `flow.flow_ids(cfg, ["1", "2"], …)` with `[driver].lanes = 1`. Observe that A's Do
  is refused with "must not be trusted" naming `issue_2`, and that
  `publish.publish(cfg, "2", dry_run=True, …)` is still called. Run from `template/`:
  `PYTHONPATH=src python3 -m unittest tests.test_flow_forged_sibling_publish`.
- **External dependencies:** none
- **Test file:** template/tests/test_flow_forged_sibling_publish.py (new file. The C4
  gate reverts production hunks and keeps it. It must import only `main` symbols so
  the red leg loads.)
- **Citations expected:** Do must cite path:line on `origin/main` for every change.
  Peer call sites to mirror:
  - The hold of an accepted bundle that pushed no branch this run (`held_unpushed`,
    `flow.py:4942-4948` merge mode and `:4962-4969` stack mode), and how `_runnable`
    holds its dependents and partners via `unpushed` / `held` (`flow.py:1130-1145`,
    the `held` docstring at `:1154-1158`). A Do-named bundle is held the same way
    and with the same reach, with its own reason.
  - The fixture to reuse: `template/tests/test_unconfined_sibling_bundles.py`
    (`REFUSED` via `getattr` `:61`, `GATES_PASS` / `ACCEPTED` `:62-63`, `_Fake` / `_Case` `:237-259`).
- **Prior-art check (triage cycles):** by path, on `origin/main` after fetch.
  `git log -- template/src/pdca_harness/flow.py`: latest b24e05b, 2bd8427, 9cf278e,
  b6c5a88, b2ee671, bbf13e3, with none touching Do-named siblings.
  `git log -- template/src/pdca_harness/leaves.py`: c63271a, 36cdf3a, b24e05b. #1038
  is 90cac18 (merged in #1125), which introduced the names and left the flow follow-up
  open (this issue). Open PRs touching `flow.py` / `publish.py` / `leaves.py`: none.
  Closed-unmerged PRs touching them: #1088 ([0.59] builder root/lane git), #983 / #975
  / #967 (remark-round merge), #649 / #648 / #639 / #638 (stack holds/lines), #600 /
  #599 / #598 (gates/auto-iterate). None hold a Do-named sibling from publish.
  `gh search issues forged`: #1127 (this), #1038 (closed, parent), #854 (open,
  evidence provenance: broader, not overlapping), #908 / #920 (closed, Do's own bundle).
- **Supersedes:** none. This extends #1038, it does not reverse it. docs/04-do.md:1045-1047
  ("Nothing is undone … a forged one can still read `COMPLETE`. Check each bundle named
  that way by hand") stays true and is amended in this patch to add that the run holds
  it from publish.
- **Disposition hint:** likely-fix

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a
draft PR MAY happen during the cycle (useful for CI feedback). The PR MUST NOT be
marked ready before sign-off accepts.

Plan-review response: (1) The criterion is widened, not the invariant narrowed. Cells
(b) `_RetryHalt`, (c) failed after planting (raised and returned), (d) root "not
checked", (e) later wave and (f) dependent held (under the stub publisher, not gated on
`not dry`) are now required alongside (a). So a `flow.py:4876` filter alone cannot turn
the criterion green. (c) needs plumbing from `leaves.py:7541` past `:7590`/`:7642`, which
the reviewer confirmed and I re-checked on bb9d9ec. (2) Persisting the hold across runs
stays out of scope: a marker would have to live outside B, because #1038 writes nothing
into B, and that is new data-model work. Instead the hold line (criterion) and the
docs/04-do.md amendment must say outright that a later `pdca flow` or `pdca publish` will
publish B. **The human should decide at sign-off whether to file a follow-up for a
persisted hold (P1 / sev:critical exposure on unattended re-runs).** (3) The control cell
(g) is now defined as a COMPLETE set planted before the run, deliberately byte-identical
to the forged set, so the hold must key only on "named by a Do of this run".

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — `docs/04-do.md:1050-1051` says "From then on the run does not build, draft, publish, fold or merge it". The comment at `flow.py:4746-4747` says it is "never built". Both are false for a bundle in the same wave. The hold is only taken at `flow.py:5044`, after `_drive_wave` (`:5028`) has driven the whole wave. Failing case: A's unconfined builder rewrites only `results/issue_2/brief.md`, so B is still PLANNED. #1038 names `issue_2`, and B's own Do is then spawned in that same wave from the forged brief (probe: `spawned == ['issue_1', 'issue_2']`). The hold line only comes after that. The fix is to word the docs and comment as "once that Do's wave has been driven", or to skip bundles that `do_named.covering()` hits inside the beat sweep.; `_hold_named` skips any bundle in `published` (`flow.py:4565`, docstring `:4561`), but `published` records a publish that was *attempted*: `published.add` at `flow.py:5084` runs even when the texts failed. `docs/04-do.md:1057-1058` exempts only a bundle "already published". Failing case: B is COMPLETE in wave 0 and its draft fails, so the run prints "NOT published this run; fix and run `pdca publish 2`". A (`Depends on: 2`, wave 1) then plants into B and #1038 names it. The run prints no hold line for B and records no `"untrusted"` hold (probe: `holds == {}`). The run's last word on B is its own advice to publish it. B is not re-published in this run, so this is a lost hold line and reason, not a publish (P3). The fix is to key the skip on actually pushed/published, and then keep `held_named` out of the `_fold_lines` list at `flow.py:5150`, since such a B is already in `accepted`.. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve known conflict holds when a reported bundle's brief changes — the focused check held the partner with the scheduled edge, then admitted it with the live map, allowing it to build without the work it was scheduled behind. `template/src/pdca_harness/waves.py:390`, `template/src/pdca_harness/flow.py:4954`, `template/src/pdca_harness/flow.py:1308`.; T5 Judgment — Exclude reported bundles from the post-build wave work — a reported AWAITING_SIGNOFF bundle still reached decision handling and a sign-off session in the focused check, and settled checks and sign-off can write into the bundle before the hold. `template/src/pdca_harness/flow.py:4264`, `template/src/pdca_harness/flow.py:4281`, `template/src/pdca_harness/flow.py:222`, `template/src/pdca_harness/driver.py:240`.; **A named bundle is still signed off, auto-iterated and settled in the same wave, and the run writes an accept into it (P2).** `_drive_wave` drops a named bundle only from `_build_all` (`template/src/pdca_harness/flow.py:4242-4243`). Three loops later in the same pass still walk the whole `wave`, all before `_hold_named` (`flow.py:5080`): the auto-iterate loop (`flow.py:4253-4256`), the settle loop (`flow.py:4264-4277`), and the sign-off `pending` list (`flow.py:4281-4283`), which is fed into `_apply_recorded_decision` / `run_signoff_batch` (`flow.py:4318-4340`). **Failing case, run as a probe on the patched tree:** A and B are in one wave. A's unconfined builder plants into B a `patch.diff`, a passing `check-gates.json`, a `SUMMARY.md` with `## 6. NEEDS-HUMAN` / `- (none)` and an empty §9 (so B reads AWAITING_SIGNOFF), and a `signoff-decision` file reading `accept`. The sign-off leaf is in command mode. The run opens no session. It prints `flow: issue_2 — applied the 'accept' sign-off decision already recorded in the bundle; no new session`. It writes `- Outcome: merged-wider` / `- By / date: T / 2026-12-13` into B's §9 through `signoff.record` (`flow.py:222`) and deletes the planted `signoff-decision` (`flow.py:242`). Only then does it print B's hold line, which says "must not be trusted… Check it by hand (what each named path is…)". B ends COMPLETE with a sign-off that names the operator and that this run wrote, so the next `pdca flow` / `pdca publish` publishes it. With the stub sign-off, `_stub_signoff` does the same with no planted file: it ticks every §6 box and records the accept. A planted `iterate-plan` reaches `driver.run_issue` (`flow.py:252-253`), which archives the named bundle's files. This contradicts the patch's own claims: "Such a bundle is driven no further in that wave" (`flow.py:4568`), "it is driven no further in this run" (`flow.py:4235`), and the brief's out-of-scope rule "nothing is written there". This is the round-1 finding class (the hold is taken only after `_drive_wave`), now closed for the build beat only. **Fix:** add `not _named_by_a_do(cfg, d)` to all three loops. Add a cell in which B reads AWAITING_SIGNOFF and carries a planted `signoff-decision`. It should assert that no decision is applied and that B's `SUMMARY.md` bytes do not change.; **A named bundle in the same wave is still put through the sign-off steps of `_drive_wave`.** The patch keeps a named bundle out of only `_build_all` (`template/src/pdca_harness/flow.py:4242-4243`), `_advance_one` (`flow.py:954-955`) and the `_warn_abandoned` lists (`flow.py:4301-4302`, `:4351`). Three later steps in the same pass still go over the whole `wave` / `names` without checking `_named_by_a_do`:. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 3 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 3): rebuilding for the implementation-level findings — C5 Causal adequacy — Exclude held bundles from the same-wave sign-off conflict check. In the non-stub stack path, the probe passed held issue 2 as an accepted sibling in issue 3's check, so a held patch can influence sign-off on unrelated work. (`template/src/pdca_harness/flow.py:320`, `template/src/pdca_harness/flow.py:341`, `template/src/pdca_harness/flow.py:5091`); T5 Judgment — Suppress recovery commands derived from held split records. The passing split test still printed `drive them with pdca flow 4`, directing the operator to act on the held parent's lineage. (`template/tests/test_flow_forged_sibling_publish.py:729`, `template/src/pdca_harness/flow.py:4485`, `template/src/pdca_harness/flow.py:5277`); **The same-wave accept check still counts a Do-named bundle as an accepted sibling. A legitimate bundle is refused because of it, and the run says B was "accepted".** `_same_wave_siblings` (`template/src/pdca_harness/flow.py:341-343`) takes every COMPLETE bundle of `same_wave.wave` and never calls `_named_by_a_do`. The patch filters `_drive_wave`'s own loops, but not this check, which those loops call for *another* bundle's accept (`flow.py:212`).; **A split record planted in a held bundle still sends the human to drive the children it names.** `_warn_stranded_split_children(cfg, bundles, adopt_seeds)` (`flow.py:5277`, walk at `:4439-4486`) reads the close marker and lineage of every bundle in the drive set, including those in `held_named`.. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v3/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 4 — carry-forward (from the previous attempt)
- Sign-off rationale: Human decision: re-plan as ONE slice — do NOT split (overrides the size-backstop's split recommendation). Why rejected (attempt 4, size backstop hit): the criterion covers publish/fold/merge + dependents, but every round Check finds another _drive_wave loop that still reaches the named bundle; the brief must name that surface itself. What to change in the brief: - Put "drive a named bundle no further in its wave" (build, auto-iterate, settle, sign-off offer/decision, same-wave accept check, split-child adoption) into the success criterion explicitly, with cells — not discovered by Check. - Fix the required rerun warning: a fresh `pdca flow` SKIPS already-COMPLETE bundles (explicit-id path checks for a missing PR; CSV sweep excludes them), so "a later pdca flow will publish B" is inaccurate. Re-state what a later flow / `pdca publish` actually does, and make the control cell (g) plant its COMPLETE set the way a real run would see it (not after the CLI terminal filter). - Add a required cell: a named bundle with an unreadable/garbled brief.md (or brief replaced by a directory) must not abort the run — the iter-4 patch made conflict_map run unconditionally at wave start (flow.py:5060) and crashes. - Decide in the brief (in-scope cell or explicit follow-up issue ref) for: in-run dependent of a Do-named OUT-of-run prerequisite (Depends on / Stacks on); end-of-run Act counting a held forged bundle as COMPLETE; a bundle pushed in an earlier wave and named later still feeding later stack folds via its publish.json.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Human decision: re-plan as ONE slice — do NOT split (overrides the size-backstop's split recommendation).
  Why rejected (attempt 4, size backstop hit): the criterion covers publish/fold/merge + dependents, but every round
  Check finds another _drive_wave loop that still reaches the named bundle; the brief must name that surface itself.
  What to change in the brief:
  - Put "drive a named bundle no further in its wave" (build, auto-iterate, settle, sign-off offer/decision,
    same-wave accept check, split-child adoption) into the success criterion explicitly, with cells — not discovered by Check.
  - Fix the required rerun warning: a fresh `pdca flow` SKIPS already-COMPLETE bundles (explicit-id path checks for a
    missing PR; CSV sweep excludes them), so "a later pdca flow will publish B" is inaccurate. Re-state what a later
    flow / `pdca publish` actually does, and make the control cell (g) plant its COMPLETE set the way a real run would
    see it (not after the CLI terminal filter).
  - Add a required cell: a named bundle with an unreadable/garbled brief.md (or brief replaced by a directory) must not
    abort the run — the iter-4 patch made conflict_map run unconditionally at wave start (flow.py:5060) and crashes.
  - Decide in the brief (in-scope cell or explicit follow-up issue ref) for: in-run dependent of a Do-named OUT-of-run
    prerequisite (Depends on / Stacks on); end-of-run Act counting a held forged bundle as COMPLETE; a bundle pushed in
    an earlier wave and named later still feeding later stack folds via its publish.json.
- Full previous attempt preserved in `iteration-v4/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
