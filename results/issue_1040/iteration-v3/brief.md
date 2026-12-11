# Design proposal — issue 1040 / settled-round-gate-rows

> Plan artifact (design-proposal form). Upstreams the getwyrd/wyrd-pdca prototype
> (wyrd-pdca#302, merged in wyrd-pdca PR #308: commits `4db16d5` "gates: run a settled row
> once, on the round that goes to the human" + `ec32849` "settle: resumable Pass B") into
> eduralph/pdca-harness. The prototype is the reference design. It is NOT a patch to copy:
> upstream `main` has moved on since (#1060 three-valued `overall`, #409 deferral ledger,
> #369 CHECKED trap-door, the wave path), and the red-leg constraint under **Test file**
> rules out the prototype's own test shape. Every anchor below is on
> `eduralph/pdca-harness` `origin/main` @ `ff0cedb`; `S` = `template/src/pdca_harness`.

- **Slug:** settled-round-gate-rows
- **Kind:** enhancement (design proposal)
- **Goal:** A `[[gates.checks]]` row may declare `rounds = "settled"`. The default is `"every"`, so nothing changes until a row opts in. In a flow that may auto-iterate, a settled row is not run on a Check round the loop rebuilds. It runs exactly once per hand-over, on the round that stops for the human, before that round's SUMMARY is final. No bundle reaches the human (AWAITING_SIGNOFF offered to sign-off) unless every row, gating or not, has run on that exact patch. As a backstop, accept is refused while `check-gates.json` holds a `pending` row or Pass B's resume marker exists. That refusal cannot be waived: ticking the §6 item does not clear it (owner, #1040 comment 2: "Assembly must refuse to hand over a SUMMARY that still holds a `pending` row").
- **Success criterion:** In the offline driver suite, with `auto_iterate = true`, `max_auto_iters >= 2`, the size backstop off (`cfg.size_signal = {"rounds": 0}`, as `template/tests/test_autoiterate.py:619` does), a clean stub review, a **gating** row that fails on rounds 1 and 2 and passes on round 3, and an **advisory** row declared `rounds = "settled"`:
  - **(a) Wave path.** Driven by `flow._drive_wave`, the path `pdca flow <id>` takes through `flow.flow_ids` (`S/cli.py:672`, #468), the bundle auto-iterates twice. The settled row runs **exactly once** in total, on round 3. Pre-fix it runs 3 times.
  - **(a′) Single-bundle loop.** The same scenario driven by `flow.flow(cfg, "<id>", …)` also runs the settled row exactly once. Here rounds 2 and 3 are Checked *inside* `_apply_decision → driver.run_issue` (`S/flow.py:253`), not at `S/flow.py:888`. This leg catches a deferral that is set only around the first Check.
  - **(b)** The archived `iteration-v1/` and `iteration-v2/` `check-gates.json` record the settled row with `result = "pending"` and a non-empty reason in `path_line`. Never `pass`, and never the #401 `deferred`.
  - **(c)** Round 3's handed-over `check-gates.json` and SUMMARY contain no `pending` row.
  - **(d) Unwaivable refusal.** Take a bundle at AWAITING_SIGNOFF whose `check-gates.json` still holds a `pending` row. It gets a §6 NEEDS-HUMAN item naming that row. `flow.accept_blockers` still returns a blocker naming that row after **every** §6 row in `SUMMARY.md` is rewritten `- [x]`.
  - **(e) `pdca run` never defers.** `driver.run_issue` on a fresh PLANNED bundle with `cfg.auto_iterate = True` runs the settled row exactly once (counter = 1) and leaves no `pending` row. This separates "the flow defers" from "`cfg.auto_iterate` defers". `cfg.auto_iterate` is also set by `[driver].auto_iterate` / `PDCA_AUTO_ITERATE` (`S/config.py:759-762`), which plain `pdca run` reads.
  - **(f) Roll-up.** `gates._finalize` over rows that include a **gating** `pending` row returns `overall = "unverifiable"`. An **advisory** `pending` row leaves `overall` unchanged.
  - **(g) Fail-closed declaration.** In scenario (a), a row declared `rounds = "setled"` (typo) runs on every round (counter = 3), and stderr names the row id.
  - **(h) Resume.** Two cases, both with `check-settle.inprogress` present at AWAITING_SIGNOFF and `"check-settle.inprogress" in state.DOWNSTREAM_OF_BRIEF`:
    - **(h1)** The rows are still `pending` (a death while they ran). `driver.run_issue` runs them, removes the marker and leaves no `pending` row.
    - **(h2)** The rows are already spliced (a death after they ran). `driver.run_issue` does not run them again (the counter is unchanged), re-assembles and removes the marker.
  - **(i) Reviewer re-run.** In scenario (a), the advisory settled row is made to fail. `leaves.run_review` (counted through `mock.patch.object`) is then called once more on round 3, after Pass B. When the settled row passes, it is not called again.

  All legs are asserted by **Test file**, and the test is red without the production change. Reviewer-only surface (no test leg): the `host_ci` exclusion, which needs a CI host config; keeping `gate-logs/` across Pass B; the SUMMARY-edited-during-Pass-B hold; the `render_md` wording for `pending`.
- **Falsifiability:** RED is reachable offline. Use the pure-stdlib offline driver suite (`cd template && PYTHONPATH=src python3 -m unittest tests.test_settled_rounds`) with stub leaves and gate rows whose `cmd` appends to a counter file under the test's tmpdir. This is how `test_autoiterate.py` already drives gate rows (`_PASS`/`_FAIL` at `template/tests/test_autoiterate.py:42-44`). Drive the wave path as `test_repeated_auto_iterations_count_as_progress_not_a_stuck_wave` does (`template/tests/test_autoiterate.py:607-645`).

  Sequencing note: #371 confirm-once re-runs a **failed gating** row once per Check (`S/gates.py:203,351`). The gating row's fail/fail/pass sequence must account for that, for example by keying on round rather than raw invocation count. The settled row is advisory, so its counter is not doubled.

  Pre-fix, `rounds` is an unknown key that `gates._run_checks` (`S/gates.py:402-410`) ignores:
  - (a) and (a′) read 3, not 1;
  - (b) finds `pass`;
  - (d) finds no blocker;
  - (f) returns `pass`, because `_finalize` rolls an unknown gating result up as `pass` (`S/gates.py:944-946`);
  - (g) emits no warning;
  - (h) leaves the row `pending`, because `run_issue` returns at once at a halted state (`S/driver.py:197`);
  - (i) calls the review once per round, never after a Pass B.

  (c) and (e) pass pre-fix. They are the guard legs.

  The C4 gate (`template/engine/scripts/run-verify.sh`) reverts only the production hunks and keeps the test. The module must therefore still **import** with the fix reverted (see Test file). No Docker, no network, no topology.
- **Repo + branch target:** eduralph/pdca-harness @ `main`. This is an enhancement, not a maintenance fix (INTEGRATION §2). Milestone 0.61.1.
- **Ordering note:** Single-issue batch. Companions #1041 (round delta to rows) and #1042 (changed paths to rows) also edit `S/gates.py`, but they are not in this batch. Whichever lands second rebases. #1042 is the companion that makes a *gating* correctness row worth declaring settled (comment 2 on #1040).
- **Surfaces:** data
- **Difficulty:** high. The change touches Check's control flow across `gates.py`, `driver.py`, `flow.py` (two auto-iterate call sites: the single-bundle loop and the wave path), `assemble.py`, `config.py`/`cli.py`, `state.py`, and two docs pages. It adds a second gate pass and a re-decision to the auto-iterate loop, and an interrupted-pass recovery. A reviewer must hold the C6 accept-guard, the auto-iterate budget and the #369 trap-door in view at once.
- **External dependencies:** none
- **Test file:** `template/tests/test_settled_rounds.py` (new; offline driver suite).
  - **Red-leg constraint (load-bearing):** the module must import **only pre-existing** `pdca_harness` names at module level: `assemble`, `driver`, `flow`, `gates`, `leaves`, `state`, `config.Config`/`LeafConfig`. Refer to the new result and reason as string literals (`"pending"`, `"settled"`). Do not import a new module or constant (for example a `settle` module) at the top of the test. If the test imports a symbol the patch adds, run-verify's red leg cannot import the module and records `PDCA-UNVERIFIABLE (77)`, not a red. The import-failure rule is in `template/engine/scripts/run-verify.sh:52-83`, where "nothing ran" maps to exit 77 (`:63`, `:67`) and the comment at `:74` names a test that "calls a symbol the reverted fix added". That outcome makes C4 a §6 item, not proof. The resume-marker filename is therefore fixed by this brief as the literal `check-settle.inprogress`, so the test can name it.
  - Reach the behaviour through existing entry points:
    - `flow._drive_wave(cfg, [d], by=…, today=…, max_passes=…)`, as `template/tests/test_autoiterate.py:607-645` does. This is the path `pdca flow <id>` takes.
    - `flow.flow(cfg, "<id>", today=…)`, as `template/tests/test_flow_slice.py:71` does.
    - `driver.run_issue`, `gates._finalize`, `assemble.assemble_summary` and `flow.accept_blockers`.
    - Count reviewer calls with `mock.patch.object(leaves, "run_review", …)`, as `:636` does.
  - **Implied requirement:** the deferral must engage when `flow._drive_wave` / `flow.flow` run with `cfg.auto_iterate = True`, not only when `cli._flow_claimed` sets a flag. It must **not** engage when `driver.run_issue` is called directly with `cfg.auto_iterate = True` (leg (e)). See Design §3.
- **Citations expected:** Do must cite `path:line` on `origin/main` for every change.
  - **Peer callsites to mirror:**
    - Build a `pending` row the way `_run_checks` builds the synthetic `unverifiable` host-CI row with `_row(...)` (`S/gates.py:426-436`).
    - Route the leaked-pending §6 item exactly as the `unverifiable` rows are routed: `NeedsHumanItem(t, HUMAN, no_verdict=True)` (`S/assemble.py:425`; producer `_unverifiable_items`, `S/assemble.py:728`).
    - For an invalid `rounds` value, warn loudly and fall back to the safe side, as `confirm_gating_fail` does (`S/config.py:620-624`). Here the safe side is `"every"`.
    - Add the unwaivable refusal inside `flow.accept_blockers` (`S/flow.py:257-280`). It is already the one C6 read both accept paths take (its docstring: `_apply_decision` and `cli._signoff`). Mirror how it already injects the unreadable-ledger problem *before* reading §6, but return the blocker directly, not as a tickable §6 row.
    - Pass B's gate run keeps `confirm=True`, as `run_gates` passes it (`S/gates.py:202-203`).
  - **Prototype for the two-pass shape:** wyrd-pdca `src/pdca_harness/settle.py` at `ec32849`. It is reference only; re-derive against upstream anchors.
- **Prior-art check (triage cycles):** searched by affected path.
  - Merged history: `git -C ../pdca-harness log --oneline origin/main -n 6 -- template/src/pdca_harness/gates.py template/src/pdca_harness/driver.py` shows `2bd8427`, `615c11f`, `355b4ee`, `b21f248`, `09632f3`, `1bc12a5`. None adds row scheduling.
  - `git -C ../pdca-harness grep -n 'settled\|rounds' origin/main -- …/gates.py …/config.py` has no `rounds` key.
  - `git log --all --grep` for `1040` / `settled round` finds nothing relevant.
  - Open PRs (`gh pr list -R eduralph/pdca-harness`): none.
  - Closed-unmerged PRs touching gates/flow/driver/assemble/config/cli/state.py: 983, 975, 967, 649, 648, 639, 638, 600, 599, 598. None concerns per-round row scheduling. 600, 599 and 598 are #401/#371/#409 neighbours whose merged successors this design composes with.
  - Downstream: getwyrd/wyrd-pdca#302 is CLOSED, implemented in wyrd-pdca PR #308 (merged 2026-12-04). That is the design this brief upstreams.
  - Result: not done upstream, not in flight.
- **Supersedes:** two lines of the #1040 issue body.
  - **(1)** "Only **non-gating** rows may declare `"settled"` … Refuse the config otherwise" and Done-when "A gating row declared `"settled"` is refused at config load". The owner reversed this in the #1040 comment of 2026-12-04 (issuecomment-7422814902): "Refusing `rounds = "settled"` on gating rows is too strict … The safe invariant … is **no bundle is handed to the human without every gating row having run on that exact patch**." A gating row MAY be settled.
  - **(2)** "records the row as `deferred`". It is recorded as `pending` instead, because `deferred` already means the #401 hand-off to the publish re-gate (`S/gates.py:840 _deferrable`; `S/size_signal.py:158,162` treat it as settled). Reusing it would let §6/size-signal read a never-run row as a settled one.
  - Before publish, the publisher annotates #1040 with a tracker comment recording (2) and pointing at comment 2 for (1).
- **Disposition hint:** new-feature
- **Cases:**
  - Entry path:
    - A flow with auto-iterate on defers settled rows on **every** Pass A it drives, not only the first:
      - in the wave path (`_drive_wave`, `S/flow.py:4124`; `pdca flow` reaches it via `flow_ids`), every Check runs through `_build_all → _advance_one → driver.advance` (`S/flow.py:4171`, `:939`);
      - in the single-bundle loop (`flow.flow`, `S/flow.py:848`), the first Check runs through `driver.run_issue` at `:888`, and every rebuilt round's Check through `_apply_decision → driver.run_issue` at `:253`.
    - A flow with auto-iterate off, `pdca run` (`driver.run_issue` called outside a deferring flow, **even with `cfg.auto_iterate = True` from `pdca.toml`/env**), `pdca gates`, `revalidate`'s `run_gates_dry` (`S/gates.py:272`), the publish re-gate and the integration re-gate (`worktree_override`) never defer.
  - Row declaration:
    - `rounds` absent or `"every"` behaves as today.
    - `"settled"` (case-insensitive, trimmed) defers.
    - Any other value, or a non-string, is treated as `"every"` with a stderr warning naming the row id. That is fail closed: a typo makes a row run more, never less.
    - A `"settled"` row whose `id` is empty, or shared with another configured row, cannot be keyed for the Pass B splice. `id` is neither required nor uniquified: `S/config.py:607` keeps raw dicts, and rows take `rule_id=chk.get("id", "")`. Such a row is treated as `"every"`, with a stderr warning.
  - Gating: a gating settled row and an advisory settled row both defer. See Supersedes (1).
  - Row kind:
    - `scope = "repo"` and `"bundle"` rows: deferral applies to any `[[gates.checks]]` row that would run for the bundle.
    - `[gates] host_ci` rows are never deferred (out of scope).
    - A row skipped by `target` stays skipped. It is never recorded `pending`.
  - Pass A outcome (auto-iterate decides on Pass A's §6, today's `_maybe_auto_iterate`, `S/flow.py:726`):
    - It rebuilds. The pending rows never run, and the attempt archives with them `pending`.
    - It does not rebuild: no IMPL item, budget spent, size backstop, a recorded sign-off decision, an unreadable ledger, or a state that is not AWAITING_SIGNOFF. Pass B runs if the bundle is at AWAITING_SIGNOFF with pending rows.
  - Pass B outcome:
    - All settled rows `pass` (or `deferred`, see below): re-assemble, re-decide once (it will not rebuild), hand over.
    - Any settled row is `fail` or `unverifiable` (timeout included): re-run the **reviewer leaf only** (not the advisory pool) so it reads the new evidence. Then size backstop, re-assemble, re-decide once.
    - Pass B runs with `confirm=True`, as Pass A does. A gating settled `fail` gets the same #371 confirm re-run as an `every` row.
    - A settled row that is also publish-deferrable (`S/gates.py:840 _deferrable`) may return the #401 `deferred` in Pass B. That is handled exactly as on an `every` row: owed to the publish re-gate, and treated like `pass` for the reviewer re-run trigger. It is not new evidence about the patch.
    - **No fresh row for a pending id.** Every pending id ends Pass B resolved, so `run_issue` never re-enters Pass B for the same row:
      - The tree cannot be reconstructed, or the lane is busy, so `_run_checks` returns only the gating `worktree-mismatch` fail row (`S/gates.py:380-391`). That row is spliced in, as Pass A would record it: a gating IMPL fail, which rebuilds within budget. Every pending row becomes `unverifiable`, with the reconstruction error as its reason.
      - A pending id matches no configured row at Pass B time (the row was removed or renamed between Pass A and a resume). It becomes `unverifiable` with the reason "row no longer configured".
      - A pending id whose row is still configured but now reads `"every"`, or has a changed `target`, is run as configured now. A `target` skip records `none`, as today.
    - A gating settled `fail` is an IMPL item (`_failed_gating_items`, `S/assemble.py:777`), so it rebuilds within budget. With the budget spent, it is handed to the human as a failed gating row (C6 blocks accept as today).
    - A settled `unverifiable` is a §6 no-verdict HUMAN item, as today.
  - Interruption:
    - **Between Pass A and Pass B:** the bundle sits at AWAITING_SIGNOFF with `pending` rows. §6 carries a no-verdict item per pending row. `accept_blockers` refuses accept whether or not that item is ticked. The next `pdca run`, or the next flow pass, settles it.
    - **The marker.** The marker `check-settle.inprogress` is written before Pass B's rows run and removed only after assembly. It is listed in `state.DOWNSTREAM_OF_BRIEF` (`S/state.py:143`) so an iterate archives it. While it exists, §6 carries a no-verdict item and `accept_blockers` refuses accept, ticked or not.
    - **The splice is all-or-nothing.** Fresh rows replace the `pending` rows in one `_finalize` write after **all** of Pass B's rows have run.
    - **Inside Pass B, while its rows run** (the likeliest death, since these are the slow rows): the marker is present and every settled row is still `pending`. Resume **re-runs every row still `pending`**, then continues as below.
    - **Inside Pass B, after the splice but before re-review/assembly finished:** the marker is present and no row is `pending`. Resume skips the paid gates. It re-reviews only if a settled row is non-green and `check-review.md` predates `check-gates.json`. Then it re-assembles and removes the marker.
  - The human during the hand-over window:
    - **A tick does not waive it.** The refusal in `accept_blockers` reads `check-gates.json` and the marker, not the §6 tick. Accept therefore cannot pass over a `pending` row or an unfinished Pass B, as the owner's comment requires. The §6 item is there to tell the human why, and what to run.
    - **SUMMARY edited during Pass B.** A tick or a §9 decision can be recorded while the rows run for hours, and `assemble_summary` rewrites `SUMMARY.md` unconditionally (`S/assemble.py:662`). Before re-assembling, Pass B re-checks two things: that the bundle is still AWAITING_SIGNOFF, and that `SUMMARY.md` is byte-identical to what Pass A wrote. If either changed, Pass B keeps the spliced `check-gates.json`, does **not** re-assemble, leaves the marker (so accept stays refused) and prints to stderr that `pdca run <id>` re-assembles. Running it is the human's explicit choice to overwrite.
    - **Frozen records.** A `pending` row can only reach a frozen bundle through reject/discontinue, because accept is refused. On such a record, `revalidate` reports `pending → <result>` as a change (`S/revalidate.py:45-63`). That is correct, because the row never ran. `promotion_candidates` reads `pending` as not run (`S/gates.py:151-158`, `_check_result`), which is also correct. Neither reader changes.
  - Close-disposition and dependency-halted bundles (`run_close_gates`) never defer and never have `pending`.
  - `overall` (`S/gates.py:935 _finalize`, #1060 three-valued):
    - A **gating** `pending` row never rolls up as `pass`. It rolls up as `unverifiable`, the existing no-verdict value (no new `overall` value for readers at `S/cli.py:1212`, `S/flow.py:2270`, `S/revalidate.py:70`).
    - An advisory `pending` row does not affect `overall`.
  - Archived rounds holding `pending`: `size_signal` already counts an unknown result as slice churn (`S/size_signal.py:158`, fail-safe). That is unchanged and out of scope.
  - **Fail-closed rule for everything not listed:** a row whose scheduling cannot be read runs (`"every"`). Any `pending` row or unfinished-Pass-B marker present at AWAITING_SIGNOFF is a §6 no-verdict NEEDS-HUMAN item, and `accept_blockers` refuses accept on it unwaivably. `driver.run_issue` settles it: every pending id ends resolved (run, or `unverifiable` with a reason), so it never loops.

## Motivation

Every gate row runs on every auto-iterate round. A round the loop will rebuild still pays for the slowest advisory rows, whose verdict cannot change the rebuild decision.

On getwyrd/wyrd-pdca, C5-mutants cost 412–590 s per round on issue_937 and issue_927. On issue_1083 it cost 6,318 s and then hit a 7,200 s timeout (`unverifiable`), which was 2 h of a ~3 h 40 m round with no verdict. The monthly median for C5-mutants grew from 80 s (2026-08, 123k `.rs` lines) to 629 s (2026-11, ~240k). The cost is structural, and it grows with the target.

The prototype has run on wyrd-pdca since 2026-12-04. The user's current priority is landing wyrd-pdca's harness changes in pdca-harness.

## Design

1. **Row key.** `rounds = "every" | "settled"` on a `[[gates.checks]]` entry, default `"every"`. It is read from the row dict where the row is consumed, alongside `gating`/`scope`; `config.py:607` keeps rows as dicts. An invalid value warns and reads `"every"` (Cases).
2. **Pass A (in Check, `driver.advance` BUILT branch, `S/driver.py:104-115`).** When deferral is on, `gates.run_gates` (`S/gates.py:194`) / `_run_checks` (`S/gates.py:348`) record each applicable settled row as a `_row(...)` with `result = "pending"`, `path_line` = a reason such as `deferred to the settled round (rounds = "settled")`, and the row's own `rule_id`/`gating`/`element`, instead of running it. The size backstop, reviewer, advisory leaves and assembly run as today.
   - **The reviewer must not read `pending` as a defect.** The reviewer runs on Pass A against a matrix holding `pending` rows. A gate-element finding about a row that "never ran" would be classified IMPL (`S/assemble.py:777-797`). That would trigger a rebuild every round, spend the budget and never reach Pass B.
   - So `render_md` (`S/gates.py:1017`) renders a `pending` row as `NOT RUN — scheduled for the settled round (expected; not a finding)`, never as pass or fail. If the reviewer prompt enumerates gate result values, it gets the same one line.
   - `_failed_gating_items` already selects only `result == "fail"` (`S/assemble.py:796`), so a `pending` row is never an IMPL item by itself. Keep it that way.
3. **Who defers.** Only a flow that may auto-iterate, and for **every** Check that flow drives, not just the first.
   - Set deferral for the whole of `flow.flow`'s loop and the whole of `_drive_wave`'s pass. That covers `driver.run_issue` at `S/flow.py:888`, the rebuild-and-re-Check inside `_apply_decision → driver.run_issue` (`S/flow.py:253`), and `_build_all → _advance_one → driver.advance` (`S/flow.py:4171`, `:939`).
   - Do not set it solely in `cli._flow_claimed` (`S/cli.py:601`).
   - **Do not key it on `cfg.auto_iterate` alone.** `[driver].auto_iterate` and `PDCA_AUTO_ITERATE` set that too (`S/config.py:759-762`), and plain `pdca run` (`S/cli.py:555`) reads them. `driver.run_issue` called outside a deferring flow never defers, whatever `cfg.auto_iterate` says. Leg (e) pins this.
   - The mechanism (a runtime-only Config attribute, a parameter, a context) is Do's choice. It must not be a `pdca.toml` key, and it must satisfy the Test-file constraint.
4. **Decision, then Pass B (in the flow).**
   - Single-bundle loop: after the `_maybe_auto_iterate` call at `S/flow.py:892` declines.
   - Wave path: after the auto-iterate loop at `S/flow.py:4178-4182`, for each wave bundle, before the sign-off queue is read.

   At both sites, first decide auto-iterate on Pass A's SUMMARY with the existing `_maybe_auto_iterate`. If it rebuilds, stop. Otherwise, if the bundle is at AWAITING_SIGNOFF with pending rows, run Pass B:
   - write the resume marker `check-settle.inprogress`;
   - run **only** the still-`pending` rule ids, with `confirm=True`, on the same reconstructed tree (`worktree.for_gate`, as `_run_checks` already does). A pending id that cannot produce a fresh row resolves per Cases (Pass B outcome), never left `pending`;
   - do **not** clear `gate-logs/` (Pass A's logs stay; `S/gates.py:399` clears them today);
   - skip `host_ci` rows;
   - after **all** rows ran, splice the fresh rows over the `pending` rows in `check-gates.json`/`.md` with one `_finalize` write (all-or-nothing);
   - if any settled row is `fail`/`unverifiable`, re-run the reviewer leaf;
   - run `driver._size_backstop`;
   - re-check state and SUMMARY per Cases (SUMMARY edited during Pass B). If unchanged, re-assemble and remove the marker. If changed, hold;
   - call `_maybe_auto_iterate` **once** more.

   In the wave path, Pass B runs inside the existing per-bundle `_isolate(...)` wrapper, so a raise does not kill the sweep.
5. **Backstop in `driver.run_issue` (`S/driver.py:187-204`).** When not deferring and the bundle halts at AWAITING_SIGNOFF with pending rows or a resume marker, run or resume Pass B before returning. Resume rules are in Cases (Interruption). This is how `pdca run` settles a leaked pending row. Resolution is total (Cases, Pass B outcome), so a second `pdca run` finds nothing to do.
6. **Assembly (`S/assemble.py:389 collect_needs_human`) and the accept guard.**
   - Each `pending` row becomes `NeedsHumanItem("<check> NEVER RAN — deferred to the settled round …; `pdca run <id>` runs it", HUMAN, no_verdict=True)`.
   - A present resume marker gives one more such item.
   - `no_verdict` keeps them out of the #409 deferral ledger.
   - `_unverifiable_items` does not pick up `pending`.
   - **The §6 items explain; they do not guard.** `flow.accept_blockers` (`S/flow.py:257-280`) also reads `check-gates.json` and the marker directly. It returns one blocker per `pending` row, plus one for the marker, **independent of any §6 tick**. A tick therefore cannot waive the owner's hand-over invariant. Both accept paths (`_apply_decision`, `cli._signoff`) already go through `accept_blockers`.
7. **`overall`** per Cases: a gating `pending` row rolls up as `unverifiable`, never `pass`.
8. **Docs.**
   - Add a `rounds` row to the gate-row key table in `docs/09-configuration-reference.md:220-232`.
   - Add a short paragraph in `docs/05-check.md` near the per-row wall-clock text (`:550`) covering the two passes and the hand-over invariant.
   - Add a commented example in `template/pdca.toml.jinja` near the `at_publish` note (`:1183`) is optional. No shipped row opts in.

## Alternatives considered

- **Refuse `"settled"` on gating rows** (the issue's first draft). It is simpler, but it saves nothing for a slow *gating* correctness row, which is the #1042 case. The hand-over invariant is what actually needs protecting, and the two-pass check gives it. See Supersedes.
- **Record skipped rows as `deferred`.** Collides with #401's meaning: settled by a later publish re-gate, which `size_signal` treats as settled. Rejected.
- **Hand settled-row evidence to the human without re-reviewing.** Cheaper, but the reviewer's verdict would predate evidence such as surviving mutants, and the human would weigh two unreconciled records. The prototype re-runs the reviewer only when a settled row is not green (about 5–10 min, only then). Adopted.
- **Run settled rows in the background during the next build.** Overlaps cost but complicates lanes and evidence ownership. Out of scope.

## Impact & compatibility

- Default `"every"` means no behaviour change for any instance until a row opts in. `copier update` is unaffected: there is no new template question and no shipped row changes.
- New gate result value `pending`. It only exists between Pass A and Pass B in a deferring flow, and the §6 backstop catches a leak. Readers that whitelist results (`size_signal`) already treat unknown values fail-safe.
- Wave path: Pass B runs per bundle, serially, after `_build_all`. A wave with several hand-over bundles pays their settled rows one after another, outside the lanes. That is still strictly less than paying them on every round. Parallelising Pass B is out of scope.
- Scope / out of scope:
  - **In:** the `rounds` key; two-pass Check under auto-iterate (both flow call sites); the resumable Pass B; the `pending` result and its §6/`overall`/`render_md` handling; the unwaivable `accept_blockers` refusal; the `run_issue` backstop; docs; the test file.
  - **Out:** opting any row in, in the template's shipped `pdca.toml.jinja` or in this pdca-pdca instance's `pdca.toml` (a separate instance PR); `host_ci` rows; #1041/#1042 (round delta / changed paths); #645 (mutant-timeout size signal); #406 (gate-duration trends); wyrd-pdca's other PR #308 work (concurrent Check leaves #309, logic-byte size budget, cycle-cost index, mutants tunables); parallel Pass B.

## Open questions

- None blocking. The prototype settled the reviewer re-run question (re-run the reviewer only, and only on a non-green settled row). If the maintainer prefers a different `overall` value than `unverifiable` for a gating `pending` row, that is a one-line change, and Cases fixes the requirement ("never `pass`").

## Plan-review responses (revision pass, #301)

Plan-review response: *plan-reviewer — criterion (a) misses a first-Check-only deferral.* Revised. Legs (a) and (a′) now use 3 rounds and both entry paths. Design §3 names the `_apply_decision → driver.run_issue` path (`S/flow.py:253`) and the wave `_advance_one` path (`S/flow.py:939`).

Plan-review response: *plan-reviewer — leg (e) must run with `cfg.auto_iterate = True`.* Revised. Leg (e) now does, and Design §3 forbids keying deferral on `cfg.auto_iterate` alone.

Plan-review response: *plan-reviewer and plan-cases — a tick waives the invariant.* Revised to the owner's stronger wording. `accept_blockers` now refuses on a `pending` row or the marker regardless of ticks (Goal, Design §6, leg (d)).

Plan-review response: *plan-reviewer — scope with no red leg.* Revised:
- legs (f) `overall`, (g) invalid `rounds`, (h) resume and `DOWNSTREAM_OF_BRIEF`, and (i) the reviewer re-run were added;
- the wave path is now leg (a);
- `host_ci`, `gate-logs/` retention, the SUMMARY-edited hold and `render_md` wording are named as reviewer-only surface.

Plan-review response: *plan-reviewer — split into (1) settled rows and (2) resume/backstop.* The brief stands as one slice. Now that the accept refusal cannot be waived, a leaked `pending` row can only be cleared by the `run_issue` backstop, so (1) without it would strand such a bundle with no way to accept. The marker adds one file and one resume branch on top of the backstop. Difficulty stays `high`. The human can still split at this beat (`pdca split 1040`) if they disagree.

Plan-review response: *plan-reviewer — the `LOAD_FAILED` citation.* Fixed to `template/engine/scripts/run-verify.sh:52-83`.

Plan-review response: *plan-reviewer — the reviewer reads `pending` rows on Pass A.* Revised. Design §2 now covers the `render_md` wording and the reviewer prompt line, and confirms that `_failed_gating_items` ignores `pending`.

Plan-review response: *plan-cases — no fresh row for a pending id / empty or duplicate id / config changed.* Revised. Cases → Row declaration and Pass B outcome now state the rules:
- a settled row with an empty or duplicate id reads `"every"`;
- for a worktree mismatch, the mismatch row is spliced in and the pending rows become `unverifiable`;
- a removed row becomes `unverifiable`;
- resolution is total, so `run_issue` never re-enters.

Plan-review response: *plan-cases — interruption while the rows run.* Revised. The splice is all-or-nothing, and resume re-runs every row still `pending` (leg (h1)).

Plan-review response: *plan-cases — the human during the hand-over window.* Revised:
- ticks no longer waive the refusal;
- Pass B holds rather than overwrite a SUMMARY edited during it;
- `revalidate`/`promotion_candidates` on a frozen `pending` row are named as correct and unchanged.

Plan-review response: *plan-cases — confirm-once and `deferred` in Pass B.* Revised. Pass B uses `confirm=True`, and `deferred` is handled as on an `every` row and counts as green for the reviewer re-run.

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a
draft PR MAY happen during the cycle (useful for CI feedback). The PR MUST NOT be
marked ready before sign-off accepts.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Require both passes to attest one tree — on a real Git worktree, advancing the base ref between passes combined mutually exclusive gate passes into an all-green record with no accept blocker (template/src/pdca_harness/gates.py:335, template/src/pdca_harness/gates.py:367, template/src/pdca_harness/worktree.py:995).; T5 Judgment — Withhold sign-off until Pass B completes — after an injected I/O failure, the wave opened sign-off with a row still pending, and both flow paths opened it on an edited, stale SUMMARY after Pass B held. Accept itself remained blocked (template/src/pdca_harness/flow.py:848, template/src/pdca_harness/flow.py:937, template/src/pdca_harness/flow.py:4251).; **A `pdca run` during a live flow's Pass B starts a second Pass B and removes the live run's marker.**; **Leg (e) cannot fail on the regression it exists to catch.** Brief Design §3 says "Do not key it on `cfg.auto_iterate` alone … Leg (e) pins this."; **The re-decision after Pass B has no test.**; **The advisory pool is not told that `pending` is expected.**. Deferred, not addressed here: 14 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Require both passes to attest one patch — replacing patch.diff during Pass A let mutually exclusive gates both pass on real Git worktrees and the wave reach COMPLETE with no accept blocker. The production-import check passes but does not cover this timing (template/src/pdca_harness/gates.py:292–297, template/src/pdca_harness/gates.py:637–655, gate-logs/C5-prod-path.log:10).; T5 Judgment — Make the recovery boundary distinguish finished writes from unfinished work — an interruption after the final SUMMARY write stranded a clean round in HELD without any human edit, and an interruption after a completed fresh review paid for it again (template/src/pdca_harness/driver.py:425–450, template/tests/test_settled_rounds.py:504–524).; **The tree is recorded after earlier rows have run, so a row that moves `$PDCA_WORKTREE`'s HEAD blocks the settled row on every round.**; **In `flow.flow`, `_isolate` around `_settle_round` also catches a crash during the rebuild after Pass B. The loop then opens a sign-off session on a bundle that has no SUMMARY.md.**; **Two places that say "ready to accept" still read only §6, not `settle_blockers`.** Severity: P3.. Deferred, not addressed here: 13 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 3 — carry-forward (from the previous attempt)
- Sign-off rationale: Re-plan to revise the design, not because of size. The production change is ~51 KB (~355 code lines); 158 KB is tests, comments and diff context. Why rejected: three rounds rebuilt on the same race-condition class between Pass A and Pass B: base moved (r1), patch.diff replaced during Pass A (r2), patch.diff replaced during Pass B and SUMMARY edit overwritten during the final render (r3). Each "detect it" guard exposed the next gap; production logic grew 29 -> 41 -> 51 KB, mostly driver.py marker/hold/attestation code. What to change in the brief: decide pin vs detect (round-3 adversary P2). Pin Pass B to Pass A's recorded base commit and a snapshot/digest of patch.diff, so both passes attest one tree by construction, instead of detect-and-rebuild (see the ADR-0023 pinned-base overlap). Re-specify the SUMMARY-edited-during-Pass-B hold and the final-write race in light of that. Consider cutting the reviewer re-run (follow-on B, leg (i)) into its own issue via pdca split; the core plus the marker may stay one slice once pinning removes most of the race handling.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Re-plan to revise the design, not because of size. The production change is ~51 KB (~355 code lines); 158 KB is tests, comments and diff context.
  Why rejected: three rounds rebuilt on the same race-condition class between Pass A and Pass B: base moved (r1), patch.diff replaced during Pass A (r2), patch.diff replaced during Pass B and SUMMARY edit overwritten during the final render (r3). Each "detect it" guard exposed the next gap; production logic grew 29 -> 41 -> 51 KB, mostly driver.py marker/hold/attestation code.
  What to change in the brief: decide pin vs detect (round-3 adversary P2). Pin Pass B to Pass A's recorded base commit and a snapshot/digest of patch.diff, so both passes attest one tree by construction, instead of detect-and-rebuild (see the ADR-0023 pinned-base overlap). Re-specify the SUMMARY-edited-during-Pass-B hold and the final-write race in light of that. Consider cutting the reviewer re-run (follow-on B, leg (i)) into its own issue via pdca split; the core plus the marker may stay one slice once pinning removes most of the race handling.
- Full previous attempt preserved in `iteration-v3/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
