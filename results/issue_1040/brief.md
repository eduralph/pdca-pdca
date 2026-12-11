# Design proposal — issue 1040 / settled-round-gate-rows (re-plan after iteration-v3)

> Plan artifact (design-proposal form). Re-planned on 2026-12-11 after three Do rounds were
> rebuilt on the same race class between Pass A and Pass B (see **Re-plan delta**). The new
> design **pins** Pass B to the exact tree Pass A attested instead of **detecting** drift. It
> drops the SUMMARY-edit hold and the phased marker, and it cuts the reviewer re-run. The
> getwyrd/wyrd-pdca prototype (wyrd-pdca PR #308, commits `4db16d5` and `ec32849`) is
> background only; do not copy it. Every anchor below is on `eduralph/pdca-harness`
> `origin/main` @ `ff0cedb`; `S` = `template/src/pdca_harness`.

- **Slug:** settled-round-gate-rows
- **Kind:** enhancement (design proposal)
- **Goal:** A `[[gates.checks]]` row may declare `rounds = "settled"`. The default is `"every"`, so nothing changes until a row opts in. In a wave-driven flow (`pdca flow`, `flow._drive_wave`) that auto-iterates, a settled row is not run on a Check round the loop rebuilds. It runs once, on the round that stops for the human, against **the same pinned tree** that round's other rows ran on, before that round's SUMMARY is final. The pinned tree is the `patch.diff` snapshot, plus (where the lane exists) the base commit, plus (for the per-fix verifier row) the commit its base ref resolved to. The owner's invariant (#1040 comment 2) is that no bundle is handed to the human without every row, gating or not, having run on that exact patch. It is enforced where accept is decided: `flow.accept_blockers`, which both accept paths (`flow._apply_decision` and `cli._signoff`) take. On those two paths accept is refused, and a §6 tick cannot waive it, while any of these holds:
  - a row is still `pending`;
  - the settled-round marker exists;
  - the current `patch.diff` is not the snapshot the rows attested.

  A §9 outcome hand-written into `SUMMARY.md` bypasses these two paths, exactly as it bypasses every C6 guard today (`S/state.py:515-522` derives the state from the token alone). That is pre-existing and out of scope (see Cases, A §9 already set).
- **Success criterion:** In the offline driver suite, with `auto_iterate = true`, `max_auto_iters >= 2`, the size backstop off (`cfg.size_signal = {"rounds": 0}`, as `template/tests/test_autoiterate.py:619` does) and a clean stub review, the base scenario has a **gating** `every` row that fails on rounds 1 and 2 and passes on round 3, plus an **advisory** row declared `rounds = "settled"` whose `cmd` appends to a counter file. It passes if:
  - **(a) Wave path.** `flow._drive_wave(cfg, [d], …)` (the path `pdca flow <id>` takes via `flow.flow_ids`, `S/cli.py:672`) auto-iterates twice, and the settled row runs **exactly once** in total, on round 3. Pre-fix: 3.
  - **(a′) The single-bundle library loop never defers (guard).** The same scenario through `flow.flow(cfg, "<id>", …)` runs the settled row on every round (counter = 3), and no archived or current `check-gates.json` holds a `pending` row. `flow.flow` is not a CLI route (`S/flow.py:861-874`, #468), so it is left on today's path.
  - **(b)** The archived `iteration-v1/` and `iteration-v2/` `check-gates.json` record the settled row with `result = "pending"` and a non-empty `path_line` reason. It is never `pass`, and never the #401 `deferred`.
  - **(c)** The handed-over `check-gates.json` holds no `pending` row. `check-settle.patch` exists, byte-identical to `patch.diff`, and `check-settle.inprogress` does not exist.
  - **(d) Unwaivable refusal.** A bundle at AWAITING_SIGNOFF whose `check-gates.json` holds a `pending` row has a §6 item naming that row. `flow.accept_blockers(d)` still returns a blocker naming it after every §6 row in `SUMMARY.md` is rewritten `- [x]`. The same holds with no `pending` row but `check-settle.inprogress` present.
  - **(d′) The hand-over is bound to the attested bytes.** In scenario (a), after the hand-over (stub sign-off records nothing), overwrite `patch.diff` with different bytes. No row is `pending` and no marker exists. Then:
    - after ticking every §6 row, `flow.accept_blockers(d)` is non-empty and names the mismatch;
    - `SUMMARY.md` §6 holds an open item naming the mismatch and the remedy;
    - `cli._run(cfg, "<id>")` returns non-zero and names the mismatch, and the settled counter is unchanged;
    - an accept recorded through the wave's stub sign-off does not reach COMPLETE;
    - after copying `check-settle.patch` back over `patch.diff` and ticking every §6 row, `flow.accept_blockers(d)` is empty.
  - **(e) `pdca run` / a direct `run_issue` never defers.** `driver.run_issue` on a fresh PLANNED bundle with `cfg.auto_iterate = True` gives a settled counter of 1, no `pending` row and no `check-settle.*` file. The stub reviewer, which records what it sees, finds no `pending` row in `check-gates.json` when it is called. `cfg.auto_iterate` is also set from `[driver].auto_iterate` / `PDCA_AUTO_ITERATE` (`S/config.py:760-762`), which plain `pdca run` reads.
  - **(e′) A wave with auto-iterate off never defers.** `flow._drive_wave` with `cfg.auto_iterate = False` on a fresh bundle gives a counter of 1, and the stub reviewer sees no `pending` row.
  - **(f) Roll-up.** `gates._finalize` over rows that include a **gating** `pending` row returns `overall = "unverifiable"`. An **advisory** `pending` row leaves `overall` as it would be without it.
  - **(g) Fail-closed declaration.** In scenario (a), a row declared `rounds = "setled"` (typo) runs every round (counter = 3), and stderr names the row's id.
  - **(h) Pinned base (real git lane).** Two rounds with `[driver].worktree` on over a real git target, driven through `flow._drive_wave`. The gating row fails on round 1. On round 2 it passes, and while it runs during Pass A it **advances the target's base ref** with an unrelated commit and records `git -C "$PDCA_WORKTREE" rev-parse HEAD`. The settled row also declares `verifies_base = true` (`S/gates.py:486-508`). It records the same HEAD, plus the value of whichever base variable it was handed (`PDCA_BASE` / `PDCA_VERIFY_BASE` / `PDCA_BRIEF_BASE`). Expected results:
    - the settled row runs exactly once;
    - no `worktree-mismatch` row is recorded;
    - auto-iterate fires exactly once (round 1 only);
    - the HEAD the settled row saw equals the HEAD the gating row saw on round 2;
    - the base variable the settled row saw is a commit id, not a ref. It equals the commit `rev-parse` gave for the brief's base before the advance, and it is not the advanced commit.
  - **(i) Resume and the `pdca run` backstop**, via `cli._run(cfg, "<id>")` on a bundle at AWAITING_SIGNOFF left by an interrupted deferring flow:
    - **(i1)** Rows still `pending`, with or without the marker: they run once, then no `pending` row remains, the marker is gone, and the exit is 0.
    - **(i2)** The marker is present and no row is `pending` (death after the splice): the counter is unchanged, SUMMARY is re-assembled, and the marker is removed.
    - **(i3)** Another live run holds the bundle's drive claim (`drive_claim.run(cfg)` + `.take(d)`, held by the test): nothing runs, the `pending` row stays, and `cli._run` returns non-zero naming the claim.
    - **(i4) The wave settles whatever `cfg.auto_iterate` says.** The bundle from (i1), driven through `flow._drive_wave` with `cfg.auto_iterate = False`: the settled row runs once, no `pending` row remains, the marker is gone, and the stub sign-off is called for the bundle only after that.
    - In both (i1) and (i2), `"check-settle.inprogress"` and `"check-settle.patch"` are in `state.DOWNSTREAM_OF_BRIEF`.
  - **(j) A Pass B that raises does not reach the human.** In scenario (a), with the gating row passing on round 1 (no auto-iterate), patch `gates._run_one` to raise `RuntimeError` for the settled row's id only. This is an existing attribute; do not patch a new symbol. Expected results:
    - `_drive_wave` returns;
    - the stub `run_signoff_batch` is never handed that bundle;
    - `check-gates.json` still holds the settled row `pending`;
    - stderr names the bundle and `pdca run <id>`;
    - the patched `_run_one` raised exactly once for the settled id, so Pass B was not retried within the run.

  **Tree mode per leg.** Legs (a)–(g), (i) and (j) use the stub non-git target, as `test_autoiterate.py` does. There `worktree.for_gate` returns `(None, None)` (`S/worktree.py:1538-1542`), so they exercise the **no patched tree** mode (Cases). Leg (h) is the only real-git-lane leg.

  All legs are asserted by **Test file**, which is red without the production change. (a′), (e) and (e′) are guard legs and pass pre-fix. Reviewer-only surface (no test leg): the `render_md` / reviewer-prompt wording for `pending`, keeping `gate-logs/` across Pass B, `host_ci` exclusion, the overflow-tree pin, and the SUMMARY note that the review predates the settled evidence.
- **Falsifiability:** RED is reachable offline with the pure-stdlib driver suite (`cd template && PYTHONPATH=src python3 -m unittest tests.test_settled_rounds`). It uses stub leaves and gate rows whose `cmd` appends to a counter file under the test's tmpdir, the way `test_autoiterate.py` drives rows (`_PASS`/`_FAIL`, `template/tests/test_autoiterate.py:42-44`). The wave path is driven as `test_repeated_auto_iterations_count_as_progress_not_a_stuck_wave` does (`template/tests/test_autoiterate.py:607-645`).

  Leg (h) needs a real `git init` target with `cfg.worktree` on. `worktree.for_gate` reconstructs the lane from base + `patch.diff` even when stub Do skips `worktree.ensure`. iteration-v3's suite drove real git lanes offline the same way, so no Docker or network is needed.

  #371 confirm-once re-runs a failed **gating** row once per Check (`S/gates.py:203`). Key the gating row's fail/fail/pass on the round (for example a round file the test advances), not on its raw invocation count.

  Pre-fix, `rounds` is an unknown key that `gates._run_checks` ignores (`S/gates.py:348-410`):
  - (a) and (h) read 3 and 2;
  - (b) finds `pass`;
  - (c) finds no `check-settle.patch`;
  - (d) and (d′) find no blocker, and `cli._run` returns 0 in (d′);
  - (f) returns `pass`, since `_finalize` rolls up only `fail`/`unverifiable` (`S/gates.py:943-946`);
  - (g) emits no warning;
  - (h) also sees the symbolic `<remote>/<branch>` ref (`S/gates.py:568-581`), not a commit id;
  - (i1) and (i3) exit 0 with the row still `pending`, because `driver.run_issue` returns at once from a halted state (the loop at `S/driver.py:197`) and `cli._run` returns 0 at AWAITING_SIGNOFF (`S/cli.py:564-570`);
  - (i2) leaves the marker in place;
  - (i4) hands the bundle to sign-off with the row still `pending`;
  - (j) finds no `check-gates.json`, because the raise happens in Pass A, under `_build_all`'s isolation.

  The C4 gate (`engine/scripts/run-verify.sh`, row `C4-verify`) reverts only the production hunks and keeps the new test file. iteration-v3's `gate-logs/C4-verify.log` shows exactly that shape, red 36/40 → green. So the test must still **import** with the fix reverted (see Test file).
- **Repo + branch target:** eduralph/pdca-harness @ `main`. It is an enhancement, not a maintenance fix (INTEGRATION §2). Milestone 0.61.1.
- **Ordering note:** A single-issue batch. Companions #1041 (round delta to rows) and #1042 (changed paths to rows) also edit `S/gates.py`. Neither is in this batch; whichever lands second rebases. #946 (ADR-0023 per-bundle `base_sha` pin, Proposed, open) overlaps: this slice pins only **within one Check round** (Pass A → Pass B), using a commit Pass A resolves itself. It must not introduce a bundle-level `base_sha` record or change Do's base, so #946 can later replace the source of the pinned commit without undoing this slice.
- **Surfaces:** data
- **Difficulty:** high. The change touches Check's control flow across `gates.py`, `worktree.py` (base/patch override), `driver.py`, `flow.py` (the wave driver only, plus `accept_blockers`), `assemble.py`, `cli.py` (`_run` backstop), `state.py`, `leaves.py` (one prompt line) and two docs pages. A reviewer must hold the C6 accept guard, the auto-iterate budget, the #296 fail-closed tree reconstruction and the drive claim in view at once.
- **External dependencies:** none. Git is part of the base toolchain, already required by the C4 gate and the existing worktree suites.
- **Scope:** One logical change: two-pass Check scheduling for `rounds = "settled"` rows, pinned to one tree. In scope:
  - the `rounds` key;
  - Pass A deferral as `pending` and Pass B in the wave driver (`_drive_wave`) only;
  - the within-round tree pin (`check-settle.patch`, the lane's base commit, and the verifier row's base commit);
  - `pending` in `_finalize`, `render_md`, §6 and the reviewer prompt;
  - the unwaivable `accept_blockers` refusal (pending / marker / patch ≠ snapshot);
  - the single-state resume marker;
  - the claim-guarded `pdca run` backstop;
  - docs;
  - the test file.

  / out of scope:
  - re-running the reviewer after a non-green Pass B (cut at re-plan; a later issue);
  - any "SUMMARY edited during Pass B" hold;
  - re-running the size backstop in Pass B;
  - a bundle-level `base_sha` (#946);
  - opting any row in, in `template/pdca.toml.jinja` or this instance's `pdca.toml`;
  - `[gates] host_ci` rows;
  - #1041 / #1042 / #645 / #406;
  - parallel Pass B;
  - `pdca status` / `pdca queue` labels;
  - settling from `pdca signoff` or `pdca cleanup` (they call `run_issue`; the backstop lives in `cli._run` only);
  - deferral or settling in `flow.flow` (not a CLI route, `S/flow.py:861-874`; it stays on today's every-round path);
  - guarding a §9 outcome hand-written into `SUMMARY.md` (pre-existing C6 bypass; `S/state.py:515-522`).
- **Cases:**
  - **Who defers.** Only `_drive_wave`'s passes, and only with `cfg.auto_iterate` on. Deferral covers the Check they drive: `_build_all → _advance_one → driver.advance` at `S/flow.py:939`.

    The following never defer, whatever `cfg.auto_iterate` says:
    - `flow.flow`, the single-bundle library loop. It is not a CLI route (`S/flow.py:861-874`, #468), and a second Pass B there would be the divergence #468 removed. Leg (a′) pins this;
    - a direct `driver.run_issue` / `pdca run`;
    - `pdca gates`;
    - `run_gates_dry` (`S/gates.py:272`);
    - the publish re-gate and the integration re-gate (`worktree_override`);
    - `run_close_gates` (`S/gates.py:217`).

    The mechanism is Do's choice: a runtime-only Config attribute scoped with `try/finally`, a parameter, or a context. It must not be a `pdca.toml` key, and it must satisfy the Test-file constraint.
  - **Row declaration.**
    - `rounds` absent or `"every"`: as today.
    - `"settled"` (trimmed, case-insensitive): defers.
    - Any other value or a non-string: `"every"`, with a stderr warning naming the row id.
    - A `"settled"` row whose `id` is empty or shared with another configured row: `"every"`, with a warning, because Pass B keys on `rule_id`. `S/config.py:607` keeps rows as raw dicts and does not require or uniquify `id`.
  - **Gating.** Gating and advisory rows may both be settled. See Supersedes (1).
  - **Pass A pins the tree, only when it defers ≥1 row.**
    - It copies the `patch.diff` bytes to `check-settle.patch` and builds the gate tree from that snapshot.
    - **Lane base.** Pass A does not `rev-parse` the base separately or early. `rebuild_for_gate` already resolves `base_ref` to a commit on both branches: after the create-branch fetch (`S/worktree.py:1006-1011`), and on the reuse branch. It returns that commit to its caller, and Pass A records it. So a deferring Pass A builds the same tree today's Pass A would, and the fetch order is unchanged. The snapshot and pin overrides are threaded through `worktree.for_gate` → `rebuild_for_gate` (`S/worktree.py:1511`, `:943`) and `_overflow_create` (`:1406`).
    - **Verifier base.** For a row where `gates._verifies_base(chk)` holds (`S/gates.py:486-508`), Pass A resolves the ladder ref that `_run_one` would export (`S/gates.py:568-581`) to a commit once, after the tree is built and before any row runs. It records the commit, and in the deferring round it exports **that commit id** in the same ladder variable, in Pass A and in Pass B. `run-verify.sh` resets to the value as-is (`template/engine/scripts/run-verify.sh:14-37`), and a commit id is a valid reset target. A ladder ref that does not resolve (for example, a non-git target) is exported as today's symbolic ref, and the docs say the pin does not cover it. A non-deferring round exports today's symbolic ref, byte for byte.
    - It records `{lane base commit or null, verifier base commit or null, sha256 of the snapshot}` in `check-gates.json`.
    - A Pass A that defers nothing is byte-for-byte today's path: no snapshot, no record key, symbolic verifier ref.
  - **No patched tree (isolation off, or a target that can't be resolved).** This is the `(None, None)` case (`S/worktree.py:1538-1542`), and it is a normal state, not a failure. Deferral still happens. Both passes run the rows in the primary checkout with `wt = None`, exactly as every round does today (`S/gates.py:391-392`). The lane base is recorded as `null`. Only the snapshot (plus the verifier pin, where its ref resolves) is pinned, and the accept refusal enforces the snapshot. It does **not** count as "tree cannot be built" and never turns pending rows `unverifiable`. Legs (a)–(g), (i) and (j) run in this mode.
  - **Pass B uses the pin and never re-reads a ref.** With a lane, it rebuilds from the recorded lane base commit + `check-settle.patch`, and the verifier row gets the recorded verifier commit. A base that moved between the passes, through a sibling's Do fetching into the shared primary, another run, or the human's `git fetch`, therefore no longer matters. **There is no drift check between the passes.** Where a lane exists they attest one tree by construction, and that includes the verifier's own reset.
  - **Pass B resolves every pending id**, so the backstop never loops:
    - **Tree cannot be built (lane mode only).** This covers a pinned commit no longer in the object store, a missing or unreadable snapshot, a busy lane, or a `WorktreeError`. The gating `worktree-mismatch` fail row is spliced as `_run_checks` records it today (`S/gates.py:380-391`), and every pending row becomes `unverifiable` with the reason.
    - **A pending id no longer configured:** `unverifiable`, with the reason "row no longer configured".
    - **A pending id now reading `"every"`, or with a changed `target`:** run as configured now. A `target` skip records `none` as today.
  - **Pass B row semantics.**
    - Only the pending ids run, with `confirm=True` (as `run_gates`, `S/gates.py:203`).
    - It does **not** clear `gate-logs/` (`S/gates.py:399` clears it today).
    - `host_ci` rows are never deferred, so they are never in Pass B.
    - A settled row that is publish-deferrable (`S/gates.py:840`) may come back `deferred`, which is handled as on an `every` row.
    - After **all** pending rows ran, they are spliced over the `pending` rows in one `_finalize` write (all-or-nothing).
  - **Decision order (wave driver).**
    1. Decide auto-iterate on Pass A's SUMMARY with the existing `_maybe_auto_iterate` (`S/flow.py:726`), inside the existing `if cfg.auto_iterate:` block (`S/flow.py:4178-4182`).
    2. If it rebuilds, the attempt archives with its `pending` rows, and that is all.
    3. **Settle step.** It sits after that block and **outside** its `if cfg.auto_iterate:`, per wave bundle, before `queue.awaiting_signoff` is read (`:4185`). For each bundle that is AWAITING_SIGNOFF and has `pending` rows or the marker:
       - run Pass B and re-assemble;
       - then, only if `cfg.auto_iterate` is on, decide **once** more with `apply_now=False`, setting `auto_iterated` if it fires.

       Deferring needs `cfg.auto_iterate`; settling does not. A bundle a crashed deferring flow left behind is settled even when it is resumed with auto-iterate off (leg (i4)).

    A gating settled `fail` is an IMPL item (`_failed_gating_items`, `S/assemble.py:777-797`), so it rebuilds within budget. With the budget spent, or with auto-iterate off, it reaches the human as a failed gating row, which C6 already blocks.
  - **A Pass B that raises (wave).** Pass B runs inside the per-bundle `_isolate(...)` (`S/flow.py:54`), which contains the error. The wave then:
    - records the bundle in a run-scoped "unsettled" set and does not retry its Pass B in this run;
    - filters every bundle that still has `pending` rows or the marker out of the `pending` list it builds from `queue.awaiting_signoff` (`:4185-4186`), so no sign-off session is opened for it;
    - names it on stderr with the error and `pdca run <id>` as the way to settle it.

    No new stuck-wave logic is needed. On the next pass, the unsettled bundle's state repeats. If nothing else in the wave progressed, the existing no-progress exit (`S/flow.py:4187-4200`) ends the wave and `_warn_abandoned` names it. It neither spins nor reaches the human. Leg (j) asserts this.
  - **The marker (single state, no phases, no digests).**
    - `check-settle.inprogress` is written when Pass B starts and removed after the final assembly.
    - Resume (the wave's settle step on a later `pdca flow`, whatever `cfg.auto_iterate` is, or `pdca run`): run whatever is still `pending`, then re-assemble, then remove the marker. Every step is idempotent, so a death anywhere just repeats the remaining steps.
    - `check-settle.inprogress` and `check-settle.patch` go in `state.DOWNSTREAM_OF_BRIEF` (`S/state.py:143`), so an iterate archives them.
  - **`pdca run` backstop (`cli._run`, `S/cli.py:550-571`).** After `driver.run_issue` returns AWAITING_SIGNOFF with `pending` rows or the marker, take the bundle's drive claim non-blocking (`drive_claim.run(cfg)` → `.take(d)`, as `cli._flow_claimed` does at `S/cli.py:615`).
    - If the claim is refused (a live flow holds it): print the refusal, settle nothing, return 1. This closes iteration-v1's "a `pdca run` during a live Pass B starts a second Pass B".
    - Otherwise settle, as in Resume.
    - Return 1 whenever the bundle is still unsettled afterwards.
    - **Snapshot mismatch with nothing pending and no marker** (`patch.diff` changed after hand-over): do not re-settle. Re-running only the settled rows would leave the `every` rows attesting the old bytes. Print the mismatch and the remedy, and return 1 (leg (d′)). It runs no rows, so it takes no claim.
    - `driver.run_issue` itself gains no backstop, so `pdca signoff` (`S/cli.py:1581`) and `pdca cleanup` never pay for settled rows.
  - **The human before hand-over.** The bundle is not handed over until Pass B finishes: the wave opens no sign-off session for an unsettled bundle (even when Pass B raised), and accept is refused regardless (Goal). SUMMARY.md is not final while rows are `pending` or the marker exists. An out-of-band edit made then is overwritten by the re-assembly, exactly as any Check re-assembly overwrites today (`S/assemble.py:662`). The docs say so. **No hold.**
  - **Accept refusal (`flow.accept_blockers`, `S/flow.py:257-280`).** This is the one C6 read both accept paths take, `_apply_decision` and `cli._signoff`. Before reading §6 it reads `check-gates.json` and the bundle files directly, and returns a blocker for:
    - each `pending` row;
    - an existing marker;
    - a recorded snapshot digest that does not equal `merged.patch_hash(d)` now, compared as `merged._is_this_patch` does (`S/merged.py:264`, `:296`). An unreadable patch never matches.

    None of these depends on a §6 tick. An unreadable `check-gates.json` while `check-settle.patch` exists also refuses (fail closed). §6 still carries a no-verdict item per `pending` row and for the marker, to tell the human why and what to run (`pdca run <id>`).

    A snapshot mismatch can arise after assembly, so §6 cannot carry it in advance. On a mismatch, `accept_blockers` adds an open §6 item the way it already adds the unreadable-ledger item (`signoff.ensure_needs_human_item`, `S/flow.py:276-279`). The item names the mismatch and the remedy: either copy `check-settle.patch` back over `patch.diff` (the bytes the rows attested), or `iterate-do` so the new bytes are Checked. Ticking that item clears nothing; the blocker is computed from the files.
  - **A §9 already set before the settle step.** Pass B and the backstop act only at AWAITING_SIGNOFF, so they never run once a §9 token is present. They never re-assemble over a recorded decision before Pass B, and a set §9 is never erased by this slice. No sign-off session is opened before settling, so a §9 token can appear at that point only through a hand-edit of `SUMMARY.md`. A hand-edited §9 already bypasses every C6 guard today (`S/state.py:515-522`), and this slice does not change that (out of scope). The bundle then freezes with its `pending` rows, like reject/discontinue (Frozen records). A hand-edit made **during** Pass B is overwritten by Pass B's re-assembly, as any out-of-band edit is (above).
  - **Reviewer on Pass A.** The reviewer reads a matrix holding `pending` rows. `render_md` (`S/gates.py:1017`) renders a `pending` row as `NOT RUN — scheduled for the settled round (expected; not a finding)`. The reviewer prompt gets one sentence beside the `deferred` sentence (`S/leaves.py:7833`) saying the same. Without that, a gate-element finding about a row that "never ran" becomes IMPL and rebuilds every round. `_failed_gating_items` keeps selecting `result == "fail"` only (`S/assemble.py:796`).
  - **After Pass B, the review predates the settled evidence.** When any settled row is non-green, the assembled SUMMARY says, in one line in §5, that the advisory review ran before those rows ran and did not see their result. There is no re-run (out of scope).
  - **`overall`** (`S/gates.py:935`, #1060): a gating `pending` row rolls up as `unverifiable` (no new value for readers), never `pass`. An advisory `pending` row does not affect it.
  - **Frozen records.** A `pending` row can reach a frozen bundle only by reject or discontinue, since accept is refused. `revalidate` and `promotion_candidates` read it as never run, which is correct and unchanged. `size_signal` counts an unknown gating result in archived rounds as churn (`S/size_signal.py:158`), which is fail-safe and unchanged.
  - **Fail closed for everything not listed:** a row whose scheduling can't be read runs (`"every"`). Any `pending` row, marker, or snapshot mismatch present at AWAITING_SIGNOFF refuses accept on both accept paths, and that refusal cannot be waived by a §6 tick. A bundle that still has `pending` rows or the marker is never offered to sign-off by the wave.
- **Test file:** `template/tests/test_settled_rounds.py` (new; offline driver suite).
  - **Red-leg constraint (load-bearing).** At module level, import **only pre-existing** names: `assemble`, `cli`, `drive_claim`, `driver`, `flow`, `gates`, `leaves`, `state`, `config.Config`/`LeafConfig`. Spell new values as string literals: `"pending"`, `"settled"`, `"check-settle.inprogress"`, `"check-settle.patch"`. If the test imports a symbol the patch adds, the red leg cannot import the module, and `run-verify.sh` records `PDCA-UNVERIFIABLE (77)` instead of a red (`template/engine/scripts/run-verify.sh:52-83`; "nothing ran" → 77).
  - Reach the behaviour only through existing entry points:
    - `flow._drive_wave` (as `template/tests/test_autoiterate.py:607-645`);
    - `flow.flow` (as `template/tests/test_flow_slice.py:71`; guard leg (a′) only);
    - `driver.run_issue`, `cli._run`, `gates._finalize` and `flow.accept_blockers`.
    - Stub the reviewer and the sign-off with `mock.patch.object(leaves, "run_review" | "run_signoff_batch", …)`, as `template/tests/test_autoiterate.py:634-636` does.
  - **Keep it to the legs.** One test per leg (a)–(j), plus shared helpers. Do not re-add tests for removed iteration-v3 machinery (phases, holds, review digests, torn writes). iteration-v3's suite was 1,015 lines of a 155 KB patch, and the size backstop fired on it.
- **Citations expected:** Do must cite `path:line` on `origin/main` for every change. Peer callsites to mirror:
  - **A `pending` row:** build it with `_row(...)` as `_run_checks` builds the host-CI `unverifiable` row (`S/gates.py:426-436`), keeping the row's own `rule_id`/`gating`/`element`.
  - **The §6 no-verdict item:** `NeedsHumanItem(t, HUMAN, no_verdict=True)` as `_unverifiable_items` is routed (`S/assemble.py:425`, producer `:728`). `_unverifiable_items` must not pick up `pending`.
  - **An invalid `rounds` value:** warn and fall back to the safe side, as `confirm_gating_fail` does (`S/config.py:620-624`). The safe side here is `"every"`.
  - **Patch identity:** `merged.patch_hash` / `merged._is_this_patch` (`S/merged.py:264-299`). Reuse them; do not add a third digest helper.
  - **Drive claim:** as `cli._flow_claimed` (`S/cli.py:592-620`).
  - **The §6 mismatch item:** as `accept_blockers` adds the unreadable-ledger item, `signoff.ensure_needs_human_item` (`S/flow.py:276-279`).
  - **The verifier ladder:** resolve the same ref `_run_one` picks (`S/gates.py:568-581`); do not re-derive it.
  - **The fail-closed tree:** `WorktreeError` → a synthetic gating `worktree-mismatch` row, as at `S/gates.py:380-391`.
- **Prior-art check (triage cycles):** searched by affected path on `origin/main` @ `ff0cedb` (fetched 2026-12-11).
  - `git -C ../pdca-harness log --oneline -4 origin/main -- S/worktree.py S/gates.py S/driver.py S/flow.py` → `56148e9`, `d8b89ec` (#1089 lane git restore), `2bd8427` (#1060 no-verdict roll-up), `9cf278e` (stack catch-up). None adds row scheduling or a within-round pin.
  - `git grep 'check-settle\|"settled"'` over `S/` finds nothing; the one `size_signal.py:15` "settled bundles" hit is unrelated prose.
  - `git grep base_sha` over `S/` finds nothing, so ADR-0023/#946 is not implemented.
  - Open PRs (`gh pr list -R eduralph/pdca-harness --state open`): none.
  - Closed PRs titled "settled": none.
  - Earlier closed-unmerged neighbours (iteration-v3 search: 983, 975, 967, 649, 648, 639, 638, 600, 599, 598) do not concern per-round scheduling.
  - Result: not done upstream, not in flight. #946 overlaps only in spirit; see Ordering note.
- **Supersedes:** two lines of the #1040 issue body.
  - **(1)** "Only **non-gating** rows may declare `"settled"` … Refuse the config otherwise", and the matching Done-when line. The owner reversed this in comment 2 (issuecomment-7422814902): the invariant is that **no bundle is handed to the human without every gating row having run on that exact patch**. A gating row MAY be settled.
  - **(2)** "records the row as `deferred`". It is recorded `pending` instead, because `deferred` already means #401's publish re-gate (`S/gates.py:840`) and `size_signal` treats it as settled (`S/size_signal.py:158,162`).
  - The publisher's tracker comment records (2), points at comment 2 for (1), and notes that the reviewer re-run was cut to a later issue.
- **Disposition hint:** new-feature

## Motivation

Every gate row runs on every auto-iterate round. A round the loop will rebuild still pays for the slowest advisory rows, whose verdict cannot change the rebuild decision.

On getwyrd/wyrd-pdca, C5-mutants cost 412–590 s per round on issue_937 and issue_927. On issue_1083 it took 6,318 s and then hit a 7,200 s timeout (`unverifiable`): 2 h of a ~3 h 40 m round, with no verdict. The monthly median grew from 80 s (2026-08, 123k `.rs` lines) to 629 s (2026-11, ~240k). The cost is structural and grows with the target.

## Design

1. **Row key.** `rounds = "every" | "settled"`, read from the row dict alongside `gating`/`scope`. Invalid values fall back to `"every"` (Cases).
2. **Pass A** (`driver.advance` BUILT branch, `S/driver.py:104-113`, when deferral is on):
   - pin the tree (Cases, Pass A pins the tree);
   - record each applicable settled row as a `pending` `_row(...)` with the reason in `path_line`;
   - run everything else as today.
3. **Decision, then Pass B, then one re-decision** in the wave driver (Cases, Decision order); the re-decision happens only with auto-iterate on. Pass B runs the pending ids on the pinned tree, splices once, re-assembles, and removes the marker.
4. **One guard.** `flow.accept_blockers` refuses unwaivably on `pending` / marker / snapshot mismatch. §6 items explain it.
5. **Resume** is the same three idempotent steps (run what's pending, re-assemble, remove the marker). They are reached from the next flow pass or from the claim-guarded `pdca run` backstop.
6. **Docs.**
   - Add a `rounds` row to the gate-row key table after `timeout_secs` (`docs/09-configuration-reference.md:228`).
   - Add a short paragraph in `docs/05-check.md` near the per-row wall clock (`:550`) covering:
     - the two passes;
     - the pinned tree, including that the verifier row is handed a commit id instead of a `<remote>/<branch>` ref in a deferring round, and that the pin does not cover a ref that doesn't resolve;
     - the no-patched-tree mode (isolation off), where only the snapshot is pinned;
     - that SUMMARY isn't final until Pass B;
     - that the review predates settled evidence;
     - `pdca run` as the way to settle a leaked `pending`.
   - A commented example near `template/pdca.toml.jinja:1183` is optional; no shipped row opts in.

## Alternatives considered

- **Detect drift between the passes and rebuild on a mismatch (iterations 1–3).** Rejected at re-plan. Every guard exposed the next window: the base moved, `patch.diff` was replaced during Pass A, then during Pass B, then the final write raced. Production logic grew from 29 to 41 to 51 KB. A base fetch that only moved `main` also cost a whole Do + Check and one auto-iterate (iteration-v3 adversary, P2). Pinning removes the window instead of watching it.
- **Pin via a bundle-level `base_sha` (ADR-0023 / #946).** That is the right long-term source, but #946 is open and changes Do, verify and publish. This slice pins within one round only and leaves #946 free to supply the commit later.
- **Hold re-assembly when SUMMARY was edited during Pass B.** Rejected. The bundle isn't handed over yet and accept is refused, so the hold protected a draft, and its digest and race handling were a large share of iteration-v3's driver code.
- **Re-run the reviewer after a non-green Pass B.** Cut to a later issue. The core still keeps the owner's invariant (every row ran on the exact patch), and the SUMMARY says the review predates that evidence.
- **Refuse `"settled"` on gating rows** (the issue's first draft), or **record skipped rows as `deferred`.** Both rejected; see Supersedes.

## Impact & compatibility

- With the default `"every"`, behaviour is unchanged for every instance until a row opts in. A Pass A that defers nothing takes today's exact path. `copier update` is unaffected: there is no new template question and no shipped row changes.
- There is a new gate result value, `pending`. It exists only between Pass A and Pass B, or after a crash, and the unwaivable refusal plus §6 cover the leak. Readers that whitelist results (`size_signal`) already treat unknown values as fail-safe.
- `rebuild_for_gate`, `for_gate` and `_overflow_create` gain optional base/patch overrides, and `rebuild_for_gate` reports the base commit it resolved. Their default callers are unchanged.
- In a deferring round only, the per-fix verifier row's base variable carries a commit id instead of a `<remote>/<branch>` ref. The shipped `run-verify.sh` resets to the value as-is, so it accepts either. An instance verify script that parses the remote out of the value would need updating, but only once that instance opts a row into `"settled"`. The docs say so.
- In the wave path, Pass B runs per bundle, serially, after `_build_all`, outside the lanes. That is still strictly less than paying on every round.

## Open questions

- None blocking. The human confirmed the redesign at re-plan (2026-12-11): pin over detect, no hold, a single-state marker, and the reviewer re-run out of scope (option ii, no split).

## Re-plan delta (what changed from iteration-v3's brief — do NOT re-attempt these)

- Removed:
  - between-pass drift detection (`_drift`, tree/patch attestation compare, the mismatch-on-base-move rebuild), replaced by a pinned commit + `check-settle.patch`;
  - the SUMMARY-edited-during-Pass-B hold and its digests;
  - the phased marker (OWED/RUNNING/SPLICED/REVIEWING/REVIEWED/ASSEMBLING/HELD);
  - the reviewer re-run, old leg (i);
  - the `run_issue` backstop, moved to `cli._run` and claim-guarded;
  - `_size_backstop` in Pass B;
  - `state.write_whole` / review-landed detection;
  - queue/status label changes.
- Added: leg (d′) (hand-over bound to the attested bytes), leg (e′) (auto-iterate off), leg (h) (pinned base across a real base move), leg (i3) (claim-guarded backstop), and the missing parsed `Scope:` field (iteration-v3's SUMMARY §1 rendered it empty).
- The full earlier attempts are preserved in `iteration-v1/`, `iteration-v2/` and `iteration-v3/`.

## Plan-review responses (revision pass, 2026-12-11)

I checked every finding against `origin/main` @ `ff0cedb`, and all of them hold.

- Plan-review response: (reviewer 1, verifier base not pinned) **Revised.** In a deferring round the verifier row is exported the commit its ladder ref resolved to, in both passes. See Cases, Pass A pins the tree. Leg (h) now asserts the env value. A ladder ref that doesn't resolve is explicitly not covered.
- Plan-review response: (reviewer 2, `flow.flow` second implementation) **Revised.** `flow.flow` never defers or settles, and it is out of scope. Leg (a′) is now a guard leg. The single-loop Pass B and re-decision are cut.
- Plan-review response: (reviewer 3, wave Pass B raising still hands over) **Revised.** Unsettled bundles are filtered from the sign-off queue, and a failed Pass B is not retried within the run. It is named with `pdca run <id>`, and the existing no-progress exit ends the wave. New leg (j).
- Plan-review response: (reviewer 4, fetch-before-resolve order) **Revised.** The lane pin is the commit `rebuild_for_gate` itself resolves, after its create-branch fetch. There is no separate early `rev-parse`.
- Plan-review response: (reviewer 5, Do surface size) **Brief stands on the split decision.** The human confirmed no split at re-plan. Accepting findings 1–2 shrinks the slice, because the single-loop half is gone. The verifier pin adds one resolve plus one env value.
- Plan-review response: (cases 1, no patched tree) **Revised.** With no patched tree, deferral still happens, both passes run in the primary checkout as today, and only the snapshot is pinned. This is never "tree cannot be built". The tree mode is stated per leg.
- Plan-review response: (cases 2, §9 already set) **Revised.** Pass B and the backstop never run once §9 is set, so they never erase a decision. "Unwaivable" is scoped to the two accept paths. A hand-edited §9 bypassing C6 is pre-existing and is listed out of scope.
- Plan-review response: (cases 3, mismatch with nothing pending) **Revised.** `accept_blockers` adds a §6 item naming the mismatch and the remedy: restore `check-settle.patch`, or iterate-do. `cli._run` returns 1 naming the mismatch without re-settling. Leg (d′) is extended to cover this.
- Plan-review response: (cases 4, resume with auto-iterate off) **Revised.** The wave's settle step sits outside `if cfg.auto_iterate:`. Deferring needs auto-iterate; settling does not. New leg (i4).

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a
draft PR MAY happen during the cycle (useful for CI feedback). The PR MUST NOT be
marked ready before sign-off accepts.

## Iteration 4 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 3): rebuilding for the implementation-level findings — C5 Causal adequacy — Bind the bytes actually consumed by both passes to the recorded patch — two real-Git probes produced green rows on different contents and the accept guard returned no blockers (`template/src/pdca_harness/gates.py:320`, `template/src/pdca_harness/gates.py:402`, `template/src/pdca_harness/gates.py:847`).; T5 Judgment — Make the Pass B ledger splice recoverable when interrupted mid-write — after injecting a partial write, both resume attempts failed with `JSONDecodeError` and left the marker in place (`template/src/pdca_harness/gates.py:1267`, `template/src/pdca_harness/driver.py:237`, `template/src/pdca_harness/assemble.py:577`).; **(P2) Pass B settles on whatever `patch.diff` holds now, not on the snapshot, and the prescribed remedy then lets accept through.**; **(P3) The base-ref contract changed, but the rendered template still states the old one.**; **(P3) The post-Pass-B auto-iterate re-decision has no test that can fail.** Replacing `flow.py:4223-4225` with `elif False:` leaves all 16 tests green.; `template/src/pdca_harness/gates.py:315-321`: Pass B checks only that `check-settle.patch` exists. It never checks that the snapshot still hashes to the `patch_sha256` Pass A recorded. If the snapshot alone is changed (by a leaf with Write, or by hand) while `patch.diff` is left as it was, Pass B rebuilds the lane from the changed bytes. `snapshot_mismatch` compares only `patch.diff` with the recorded digest, so accept would then pass over settled rows that ran on bytes the rest of the matrix never saw. A one-line fix closes this, in the same fail-closed spirit as the "snapshot missing" case: check `merged.patch_hash(d, SETTLE_PATCH) == pin.get("patch_sha256")` before `for_gate`, and raise `WorktreeError` on a mismatch. The risk is low, and the doctrine is fail-closed.; `template/src/pdca_harness/gates.py:235` with `:240-269`: `_settled_ids`, and so the warning for an invalid `rounds` value or a missing/shared `id`, runs only when `defer_settled` is true. A mistyped `rounds = "setled"` therefore stays silent under `pdca run`, `pdca gates` and an auto-iterate-off wave. The operator learns the row is not settled only from a deferring wave. `docs/09-configuration-reference.md:229` says plainly "Any other value … runs every round, with a warning". Either validate on every `run_gates` and discard the result when not deferring, or scope the docs line to deferring waves.; `template/src/pdca_harness/flow.py:4223-4225`: no test reaches the re-decision after Pass B, where a gating settled row fails in Pass B and auto-iterate fires on the settled SUMMARY. Every leg uses an advisory settled row (`template/tests/test_settled_rounds.py:131-132`). The only gating settled row is the hand-built one in leg (f), which never runs. The branch is short and mirrors the Pass A call, but it is the only path where a settled verdict turns into implementation work. A sub-case of leg (a) with `gating: True` on the settled row, failing once, would pin it. The brief did not require this leg, so this is optional.. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v4/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 5 — carry-forward (from the previous attempt)
- Sign-off rationale: Rejected at sign-off: the design (pin, not detect) is right and stays; the four [impl] gaps in the new "same bytes" guarantee must close before accept. Targeted fixes only — do not reopen the design, the scope, or the legs that already pass. 1. C5 — the Pass B verifier (and any row) must build from check-settle.patch, not re-read live patch.diff. A temporary edit to patch.diff during Pass B that is later restored must not let accept through (gates.py:879, :373). Add a leg: mutate patch.diff during Pass B, restore it, then assert accept is blocked or the verifier saw the snapshot bytes. 2. T5 — a manual `pdca gates` rerun must not erase the settled pin and so silently clear the snapshot-mismatch refusal. After a patch change plus a red `pdca gates`, the wave accept must stay blocked and must not reach COMPLETE on the stale SUMMARY (cli.py:1243, gates.py:247, flow.py:205). Either keep or carry the pin across a non-deferring rerun, or refuse accept when the ledger is newer than the SUMMARY or attests different bytes. Add a leg for it. 3. Test gap — leg (h): give the every-round gating row verifies_base and assert it receives the pinned commit (the `before` id), so that the mutant base_pin=None at gates.py:708 goes red. 4. gates.py:356/:385 (_mismatch_row): read the exception reason defensively, e.g. (str(e).splitlines() or [type(e).__name__])[0], in one shared place, so an empty-message OSError/ValueError cannot raise IndexError and leave the marker stuck. 5. Reuse — the final-round (Pass B) runner in gates.py:364-372 duplicates the per-row run of _run_checks (gates.py:703-708, :738-740): the _run_one kwargs and the overflow-teardown + hold.close() lifecycle. Pull this into one shared helper that both passes call, so a later change to Pass A cannot silently skip Pass B. Do it together with fix 1, which touches the same runner. 6. Efficiency — one settle_blockers(d) call parses check-gates.json up to three times and hashes patch.diff more than once (via pending_rows / snapshot_mismatch). Read the record once and pass it down. Not in scope this round: deferring only while auto-iterate budget remains. The human ruled at sign-off that the budget has no bearing on this issue; do not add it.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Rejected at sign-off: the design (pin, not detect) is right and stays; the four [impl] gaps in the new "same bytes" guarantee must close before accept. Targeted fixes only — do not reopen the design, the scope, or the legs that already pass.
  1. C5 — the Pass B verifier (and any row) must build from check-settle.patch, not re-read live patch.diff. A temporary edit to patch.diff during Pass B that is later restored must not let accept through (gates.py:879, :373). Add a leg: mutate patch.diff during Pass B, restore it, then assert accept is blocked or the verifier saw the snapshot bytes.
  2. T5 — a manual `pdca gates` rerun must not erase the settled pin and so silently clear the snapshot-mismatch refusal. After a patch change plus a red `pdca gates`, the wave accept must stay blocked and must not reach COMPLETE on the stale SUMMARY (cli.py:1243, gates.py:247, flow.py:205). Either keep or carry the pin across a non-deferring rerun, or refuse accept when the ledger is newer than the SUMMARY or attests different bytes. Add a leg for it.
  3. Test gap — leg (h): give the every-round gating row verifies_base and assert it receives the pinned commit (the `before` id), so that the mutant base_pin=None at gates.py:708 goes red.
  4. gates.py:356/:385 (_mismatch_row): read the exception reason defensively, e.g. (str(e).splitlines() or [type(e).__name__])[0], in one shared place, so an empty-message OSError/ValueError cannot raise IndexError and leave the marker stuck.
  5. Reuse — the final-round (Pass B) runner in gates.py:364-372 duplicates the per-row run of _run_checks (gates.py:703-708, :738-740): the _run_one kwargs and the overflow-teardown + hold.close() lifecycle. Pull this into one shared helper that both passes call, so a later change to Pass A cannot silently skip Pass B. Do it together with fix 1, which touches the same runner.
  6. Efficiency — one settle_blockers(d) call parses check-gates.json up to three times and hashes patch.diff more than once (via pending_rows / snapshot_mismatch). Read the record once and pass it down.
  Not in scope this round: deferring only while auto-iterate budget remains. The human ruled at sign-off that the budget has no bearing on this issue; do not add it.
- Full previous attempt preserved in `iteration-v5/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 6 — carry-forward (from the previous attempt)
- Sign-off rationale: Rejected at sign-off (round 6): the design (pin, not detect) and scope stay; round-5 fixes 1 and 3-6 are confirmed in place by code review — do not reopen them, the scope, or legs that already pass. Round-5 fix #2 is only partly closed. Targeted fixes only: 1. P2 (adversary, reproduced) — a non-deferring `pdca gates` that replaces a record holding `pending` rows must not clear the refusal: write SETTLE_MARKER (or equivalent) so unsettled() stays true, the wave filter (flow.py:4232) and the `pdca run` backstop (cli.py:589) re-assemble SUMMARY before hand-over, and accept stays refused until they do. Add a leg: ^C before driver.settle, then `pdca gates`, tick all §6, accept → must NOT reach COMPLETE; after `pdca run`, SUMMARY shows the settled verdict. 2. C5 (reviewer, real git) — same class: when the ledger is unreadable / has lost its pin and patch.diff changed, a red `pdca gates` must not rewrite the ledger pin-less and let `signoff --accept --no-publish` reach COMPLETE on the stale SUMMARY (gates.py:230/:235/:419, cli.py:1584). Keep accept blocked while a check-settle.patch snapshot survives without a matching pin. Add a leg. 3. Docs must match behaviour: docs/05-check.md:637-638 and docs/08-command-reference.md:286-288 ("pdca gates cannot clear a refusal") must be true after fixes 1-2 (or be narrowed). Add `pending` to the result vocabulary in template/PCDA/quality-cycle/04-validation-tooling.md:115 (roll-up: gating pending = unverifiable; refuses accept), as it does for `deferred`. 4. T5 test gap — leg (h) must assert the patched *contents* the Pass B row reads in its lane (not just HEAD / base ids), so building the lane with an empty patch goes red (test_settled_rounds.py:673/:687, gates.py:311). Optional P3 (code review): move the verify_pin block and rmtree inside `with rows_on:` (gates.py:643-652); have driver.settle read check-gates.json once. If this class reopens again next round, it goes to iterate-plan to split the manual-rerun / ledger-recovery handling out.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Rejected at sign-off (round 6): the design (pin, not detect) and scope stay; round-5 fixes 1 and 3-6 are confirmed in place by code review — do not reopen them, the scope, or legs that already pass. Round-5 fix #2 is only partly closed. Targeted fixes only:
  1. P2 (adversary, reproduced) — a non-deferring `pdca gates` that replaces a record holding `pending` rows must not clear the refusal: write SETTLE_MARKER (or equivalent) so unsettled() stays true, the wave filter (flow.py:4232) and the `pdca run` backstop (cli.py:589) re-assemble SUMMARY before hand-over, and accept stays refused until they do. Add a leg: ^C before driver.settle, then `pdca gates`, tick all §6, accept → must NOT reach COMPLETE; after `pdca run`, SUMMARY shows the settled verdict.
  2. C5 (reviewer, real git) — same class: when the ledger is unreadable / has lost its pin and patch.diff changed, a red `pdca gates` must not rewrite the ledger pin-less and let `signoff --accept --no-publish` reach COMPLETE on the stale SUMMARY (gates.py:230/:235/:419, cli.py:1584). Keep accept blocked while a check-settle.patch snapshot survives without a matching pin. Add a leg.
  3. Docs must match behaviour: docs/05-check.md:637-638 and docs/08-command-reference.md:286-288 ("pdca gates cannot clear a refusal") must be true after fixes 1-2 (or be narrowed). Add `pending` to the result vocabulary in template/PCDA/quality-cycle/04-validation-tooling.md:115 (roll-up: gating pending = unverifiable; refuses accept), as it does for `deferred`.
  4. T5 test gap — leg (h) must assert the patched *contents* the Pass B row reads in its lane (not just HEAD / base ids), so building the lane with an empty patch goes red (test_settled_rounds.py:673/:687, gates.py:311).
  Optional P3 (code review): move the verify_pin block and rmtree inside `with rows_on:` (gates.py:643-652); have driver.settle read check-gates.json once.
  If this class reopens again next round, it goes to iterate-plan to split the manual-rerun / ledger-recovery handling out.
- Full previous attempt preserved in `iteration-v6/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
