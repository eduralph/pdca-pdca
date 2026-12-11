# Plan advisory — plan cases (coverage) — issue 1040 / settled-round-gate-rows

I looked at these inputs: the row declaration (absent, every, settled, typo, non-string, empty or duplicate id); the gate tree (lane, overflow, isolation off, no resolvable target, busy, unbuildable); the round outcome (rebuild, decline, budget spent); the bundle state when Pass B would run (CHECKED, AWAITING_SIGNOFF, §9 already set); `patch.diff` (equals the snapshot, changed, unreadable); the marker (present, absent); the entry point (`flow`, wave, `run`, `signoff`, `cleanup`, `gates`, re-gates); `cfg.auto_iterate` (on, off, flipped between a crash and resume); the drive claim (free, held); and the config between the passes (row removed, changed to every, target changed).

The brief covers most of these cells, and it states a default rule (brief line 149: "a row whose scheduling can't be read runs (`every`). Any `pending` row, marker, or snapshot mismatch present at AWAITING_SIGNOFF refuses accept"). That rule fails closed, but it only covers two cases: reading the declaration, and accept at AWAITING_SIGNOFF. The cells below fall outside both.

- NEEDS-HUMAN — **No patched tree (isolation off, or a target that can't be resolved) is a cell the brief doesn't cover, and the legs depend on it.**
  - The brief says Pass A "builds the gate tree from **that commit + that snapshot**, by passing both into `worktree.for_gate`" and records `{base commit, sha256}` (lines 104-108). Pass B "rebuilds from the recorded commit" (line 110), and "Tree cannot be built … every pending row becomes `unverifiable`" (line 112).
  - The code treats "no tree" as a normal state, not an error:
    - `for_gate` returns `(None, None)` when `not cfg.worktree` (`template/src/pdca_harness/worktree.py:1534-1535`);
    - it does the same when `_target` is None (`:1536-1538`). That happens when the target can't be resolved or isn't a git checkout (`worktree.py:763-771`);
    - `_run_checks` then runs the rows in the primary checkout with `wt = None` (`gates.py:378-391`). Only `host_ci` rows treat that as `unverifiable` (`gates.py:416-427`).
  - The brief never says, for this state:
    - whether Pass A defers at all;
    - what "base commit" is recorded;
    - whether Pass B runs in the primary checkout (no pin), or counts as "tree cannot be built" and goes `unverifiable`.
  - Legs (a)–(g) and (i) use a stub, non-git target. Only (h) asks for a real git lane. So the answer decides whether (a) can read counter = 1 at all: an `unverifiable` settled row never runs its `cmd`. Do will pick a policy here.
  - Suggest one sentence. Either "no patched tree ⇒ no deferral (row runs `every`)", or "no tree ⇒ Pass B runs in the primary checkout as today, with only the snapshot pinned". Then say which legs run in which mode.

- NEEDS-HUMAN — **A bundle whose §9 is already set before Pass B is not covered, and it gets past the "unwaivable" refusal.**
  - `state.state` derives COMPLETE from the §9 outcome token alone (`template/src/pdca_harness/state.py:515-522`). `accept_blockers` is consulted only on `_apply_decision` and `cli._signoff` (`flow.py:205`, `cli.py:1551`).
  - The brief gates Pass B on "if the bundle is AWAITING_SIGNOFF" (line 124), and the `pdca run` backstop on "`driver.run_issue` returns AWAITING_SIGNOFF" (line 133).
  - So suppose a human, or a decision already recorded in the bundle, fills §9 `Outcome:` between Pass A's assembly and Pass B. The bundle reads COMPLETE with `pending` rows. Pass B is skipped, the backstop is skipped, and `accept_blockers` is never called.
  - The reverse case is also unsaid. If Pass B does run, its re-assembly rewrites an empty §9 (`assemble.py:650-662`), which silently undoes a recorded decision.
  - The brief's "an out-of-band edit … is overwritten by the re-assembly" (line 138) covers §1–8 prose, not a set §9.
  - Suggest saying what happens when the §9 token is present while `pending` rows or the marker exist: refuse, or treat it as not set. Also scope the Goal's word "unwaivable" to the two accept paths it actually guards.

- NEEDS-HUMAN — **Snapshot mismatch with no `pending` row and no marker has no §6 item, no remedy, and no backstop.**
  - Leg (d′) and line 142 make a recorded digest ≠ `merged.patch_hash(d)` an unwaivable refusal. But §6 items are listed only "per `pending` row and for the marker" (line 144).
  - The `cli._run` backstop fires only "with `pending` rows or the marker" (lines 133-136). So `pdca run <id>` returns 0, and accept stays refused forever with nothing in §6 explaining why or what to run.
  - The brief doesn't say whether the remedy is: re-settling against the new bytes, iterate-do, or a §6 item that names the mismatch and the command.
  - Suggest adding one line for this state: what §6 shows, what `pdca run` does (re-settle, or exit non-zero naming the mismatch), and which leg asserts it.

- NEEDS-HUMAN — **Resuming leftover `pending` rows or a marker when `cfg.auto_iterate` is now off is not covered.**
  - "Who defers" is gated on `cfg.auto_iterate` (line 85). "Resume … from the next flow pass" (lines 131, 194) is not.
  - In the wave, the brief places Pass B "after the auto-iterate block at `S/flow.py:4178-4182`". That block is itself wrapped in `if cfg.auto_iterate:` (`template/src/pdca_harness/flow.py:4178`).
  - Suppose a crashed deferring flow is resumed with `[driver].auto_iterate = false` or `PDCA_AUTO_ITERATE` unset. Then whether `pdca flow` settles the bundle, or routes it straight to `queue.awaiting_signoff` / the sign-off session (`flow.py:4185`) where accept is refused, depends on where Do puts the call.
  - Leg (e′) only asserts that such a flow doesn't *defer*, not that it *settles* what is already pending.
  - Suggest stating that settling (Pass B / Resume) runs whenever `pending` rows or the marker exist at AWAITING_SIGNOFF, whatever `cfg.auto_iterate` is. Or, if that's the intent, state that only `pdca run` settles in that case.

All other cells I checked are covered by a named leg, listed as out of scope, or have a stated rule:
- the row-declaration variants;
- config changed between the passes;
- busy lane, unbuildable tree or commit gone;
- the budget spent with a settled gating fail;
- `publish`-deferrable rows;
- `host_ci`;
- the drive claim held or free;
- reject or discontinue freezing a `pending` row;
- the CHECKED trap-door resume (`driver.py:115-127`), which recovers into the ordinary decision order;
- the non-deferring entry points.
<!-- pdca:leaf-complete -->
