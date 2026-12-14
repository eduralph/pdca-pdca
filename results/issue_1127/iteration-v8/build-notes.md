# Build notes — issue 1127 / flow-hold-publish-of-do-named-sibling

Target: `eduralph/pdca-harness @ main` (bb9d9ec). Line numbers below are `main:` (where a
hunk lands on bb9d9ec) or `new:` (the patched file). `hold.py` is a new file.

## What the change is

From the moment a Do of a `pdca flow` run names a bundle B (#1038's `_siblings_changed`,
or the root as not checked), that run holds B: it reads, writes and decides nothing more
from B, holds what it scheduled to build on or beside B, prints one hold line per hold, and
reports each hold in `holds`. The record of names is a new module, `hold.py`. It is held in
a `ContextVar` that exists for exactly one run. The run reaches a bundle in a small number
of ways, and each one asks the record once. No call site in `_drive_wave`,
`_drive_and_act`, `flow_ids` or the beat sweeps carries a hold check.

Production delta: `hold.py` +497 (new), `flow.py` +55/−11, `leaves.py` +14/−8,
`publish.py` +9/−7, `state.py` +16/−3, `waves.py` +15/−5. Docs: `docs/04-do.md` +24/−2,
`docs/design/architecture/06-runtime-view.md` +2/−1, `08-crosscutting-concepts.md` +1/−1.
Test: `template/tests/test_flow_forged_sibling_publish.py`, 1186 lines, 40 cells.

## Every place the hold is consulted, and why each is the one place for its class of access

1. **Delivery of names — `leaves._after_builder`** (main `leaves.py:7099-7126`; new
   `:7129-7131`, `hold.named(d, strayed)`). Every way a Do ends goes through this function
   before the beat that ran it returns: copy-in refusal, `_RetryHalt`, a builder that raised,
   a builder that returned failure. Its docstring already says it never raises and runs
   "however it ended". So it is the one place where #1038's names exist on every path. It
   only records; nothing is printed or pruned here. `hold.named` never raises. A name it
   cannot place, or cannot record at all, holds every bundle but A (fail closed,
   `hold.py:158-174`, `:404-415`).
2. **The naming moment — `flow._advance_one`** (main `flow.py:946-953`; new `:971`,
   `hold.begin()` after `_isolate`). This is the return the brief defines as the naming
   moment. It is the only caller that runs a Do inside a flow run: its two callers are the
   serial sweep (`new:1008`) and a pooled lane (`new:1063`). `begin()` prints the hold
   lines and prunes the schedule. A backstop `begin()` in `scoped` covers names a Do left
   outside a beat.
3. **A decision about a bundle — `state.state`** (main `state.py:503-541`; new `:506-514`).
   Every in-run decision reads a bundle's state first. That includes the sweeps' `_running`
   (new `flow.py:975-978`), the sign-off `pending` lists, settle, queue, `promotion_candidates`,
   drift and `_offered_by_seeds`. A held bundle reads `state.HELD` (new `state.py:33-35`,
   in `HALTED`, not in `TERMINAL`) and nothing of it is opened. `hold.read` keeps the last
   state read before the naming, for `results`.
4. **A step on one bundle — `flow._isolate`** (main `flow.py:54-73`; new `:68-69`). Every
   per-bundle step of the wave driver runs inside it: the Plan pre-pass, beats,
   auto-iterate, settle, the recorded-decision apply and the same-wave paths. A held bundle
   gets `None` (`_isolate`'s existing "skipped" answer) and nothing runs.
5. **The lists the run iterates — its schedule** (`hold.schedule(...)`, one statement at new
   `flow.py:4727-4731`, after main `:4689`; `@hold.drives` on `_drive_wave`, new `:4172`).
   When a hold begins, each held bundle is removed in place from the drive set, every wave,
   the wave being driven, `accepted`, `finished` and `adopt_seeds` (`hold.py:306-316`). So
   whatever a later loop over those lists does — same-wave check, publish, draft, fold, the
   late-rewrite check (`_report_late_rewrites` → `integrate.rewritten_carried` iterates
   `accepted`), the end-of-run sweep (`_sweep_quietly(cfg, bundles)`), carry or adoption —
   it never meets B, and needs no check of its own. In-place pruning is safe while a loop
   runs: `begin()` is only reached from `_advance_one`, whose callers iterate copies
   (`_build_all(cfg, [d for d in wave …])`, `flow.py:4228`; pooled `eligible` / `by_slot`).
   It removes members of each wave, never a wave from `wave_list`.
6. **An edge read off a brief — `waves.conflict_map`** (main `waves.py:319-336`; new
   `:333-341`). This is the one place a `Conflicts with` edge is read. For a held bundle it
   uses the edges the run scheduled with (`hold.scheduled_conflicts`), never the held brief
   as it reads now. Where the run never read them, the answer is every bundle of the batch
   (`hold.ANY`). Prerequisite edges are captured once per wave, before the wave can name
   anything (`Run.capture` via `@hold.drives`). That is what (f) and (j) use to hold
   dependents.
7. **A lineage edge — `flow._child`** (new `flow.py:3573-3579`). A split lineage resolves a
   child id with `cfg.bundle(cid)` at three walks: `_adoptable` (main `:3784`),
   `_warn_stranded_split_children` (main `:4382`) and `_offered_by_seeds` (main `:4451`).
   `_child` replaces that one resolution, so no walk adopts, walks through, reads or names a
   held child.
8. **A scan of the whole root that reads files without asking the state —
   `hold.unheld`** (`hold.py:377-383`). These scans read every bundle's files directly, so
   point 3 does not cover them:
   - publish's merge-mode producer check `_batch_branch_producer` (main `publish.py:1165`);
   - none mode's producer check `_branch_producer` (main `:1290`);
   - stack mode's `_others_build_on` (main `:1311`);
   - a Plan session's `_brief_snapshot` / `_fresh_plan_briefs` (main `leaves.py:10506`,
     `:10524`);
   - Plan's fallback `_known_targets` (main `leaves.py:1668-1669`).

   A held bundle is skipped there exactly as an unreadable record or brief already is
   (each docstring says so). Today's code has no shared root enumeration, so this is one
   filter definition applied at each scan. I checked every other `bundle_root.glob` in the
   package:
   - `gates.py:189`, `drift.py:110`, `queue.py:35`, `leaves.py:1960` are state-first
     (point 3);
   - `act.py:92` is behind the Act hold (point 9);
   - `flow.py:5227` (`_bundle_dirs`), `handoff.py:305` (unregistered batch planner only,
     `handoff.py:489-494`) and `leaves.py:2117` (`_warn_unseeded_briefs`, CSV path,
     existence only) run before any naming or outside a flow run;
   - `cleanup.py:602` and `cli.py:1053/1086/1144` are other commands.
9. **Act — `flow._maybe_run_act`** (main `flow.py:826-844`; new `:844-851`). Act and its
   cadence check (`act.act_due`) read every frozen bundle as it stands
   (`act.frozen_bundles`). While the run holds anything, neither runs, and one line says
   so and names `pdca act`.
10. **Lanes.** Each lane runs in `contextvars.copy_context().run` (new `flow.py:1071-1074`),
    so a lane's Do records into the run's record. A pooled lane also asks `_running(d)`
    before each beat (new `:1061-1063`), as the serial sweep already does
    (`flow.py:1008`). That is not a hold check: it is the sweep's own "still running"
    predicate. It closes cell (m1)'s leak (main `flow.py:1042` → `driver.py:131`), where a
    beat queued behind A on A's slot ran after the naming.
11. **The run's scope and report — `@hold.scoped`** on `flow_ids` (new `flow.py:5311`),
    `flow_batch` (new `:5176`) and, as a backstop, `_drive_and_act` (new `:4503`). It is
    re-entrant: the outermost call owns the record, and inner calls share it
    (`hold.py:477-497`). It sits on the two entry points because both read every bundle's
    state before `_drive_and_act` (new `flow.py:5410`, `:5228-5231`). For a B whose next read
    falls after the naming (a later-wave B, cell (e)), that read is the "state last read
    before the naming" for `results`. At return, `report` writes `results[B]` = that state
    (never re-read) and `holds[B]` = the cause, last. So no `unpushed`, `no-pr`, `rewritten`
    or `unchecked` value replaces it. The report never raises out of the run.

Hold strings (documented in `docs/04-do.md`): `named by issue_<A>`, `not checked`,
`held with issue_<B>`. Exit code: A's result stays not-ok, so `cli._results_rc` is 1.
Cells (a), (k) and (d3) assert `_results_rc(...) == 1`.

## Why a `ContextVar`, not v7's `cfg.do_named`

The brief asks for a record that lives exactly as long as the run, that only the run's code
reaches, and that is not on `Config` or on anything shared with another run.

- **Lifetime.** `scoped` sets the variable at the outermost entry and resets its token in
  `finally` (`hold.py:488-493`). The record is gone when the run returns or raises.
- **Isolation.** A callback stored on `Config` outlives the run unless every exit path
  clears it. `Config` is also handed to everything the process does next: the CLI builds one
  per command, and tests reuse one `self.cfg` across runs. Two runs sharing one `Config`
  would see each other's names.
- **Lanes.** A `ContextVar` is per-thread, so a second run in another thread has its own
  record. The run's lanes get a copy of its context and share the same `Run` object, which
  is guarded by an `RLock` (`hold.py:95`).
- **Python versions.** Threads start with an empty context on 3.11–3.13, and on 3.14 GIL
  builds unless `-X thread_inherit_context` is set. Hence the explicit copy at
  `flow.py:1073`. Verified by running the module under 3.11.15, 3.12.15 and 3.14.4; m1/m2
  exercise the lanes.
- **Outside a run** every hold function answers "not held" and records nothing. So
  `pdca publish`, `pdca plan`, `pdca act` and `flow.flow()` behave exactly as before.

## Rejected alternatives, with their cost

- **v7's shape**: per-site filters at the call sites, plus `cfg.do_named`. Its `flow.py`
  delta was +568/−56 (brief). This patch's is +55/−11. The record is on `Config`, which the
  brief rules out.
- **Guard `publish.publish` / `draft_texts` only** (the reporter's literal ask). About 6
  lines (estimate). It leaves build, sign-off, settle, iterate, fold, Act, sweep and report reading B.
  Cells (h1)-(h7), (k), (l), (m) and (n) stay red (reasoned from what each cell asserts,
  not run). The brief's self-test predicts that it fails (Z) and (n).
- **A production audit hook that refuses opens under a held path.** About 40 lines
  (estimate) plus a defined answer for every caller's `except OSError`. Rejected for three reasons:
  - an audit hook cannot be removed, so it would outlive the run in the process;
  - it turns reads into exceptions at arbitrary points, so fail-open or fail-closed would
    depend on each caller's error handling;
  - it does not see `exists()` / `stat()`, which decide PLANNED / BUILT / CHECKED
    (`state.py:515-534`).
- **A `Path` subclass for `cfg.bundle_root` whose `glob` skips held bundles.** This puts run
  state behind `Config`. It needs two subclassing shapes, 3.11's `_flavour` and 3.12+'s
  `with_segments`. Every `cfg.bundle(...)` and every `/` join would then return the
  subclass. Sketch: about 30 lines (estimate) plus a `Config` change, and the
  code is version-dependent.
- **Re-read B's state for `results` at the end**: 1 line, `results[B] = state._state(B)`.
  The brief forbids it ("not re-read"), and it would open B after the naming, which fails
  (Z).
- **`_close` over later waves only** (my first cut). It missed a dependent in the *naming*
  wave of a B pushed earlier (B=10 in wave 0; A=20 and D=25 `Depends on: 10` share wave 1).
  The new cell `PushedEarlierNamedLater.test_a_dependent_in_the_naming_wave_is_held_too`
  goes red with the later-only rule: D is built. `_ahead` (`hold.py:230-236`) adds the
  wave being driven. Consequence: the naming Do's own bundle is held as B's partner when
  it `Conflicts with` B (see §6 below).

## Self-refutation (forced)

**(a) Genuine red? Yes.** I reverted the fix exactly as C4 does
(`git apply -R --exclude=tests/* --exclude=template/tests/*` of `patch.diff`) and ran
`PYTHONPATH=src python -m unittest tests.test_flow_forged_sibling_publish` from
`template/`:

- reverted: `Ran 40 … FAILED (failures=36, errors=3)`; only (g), the control, is green.
- re-applied: `Ran 40 … OK`.

The three ERRORs are the run itself aborting on main, which is the cell's failure, not a
test bug:
- (i)×2: `IsADirectoryError` / `UnicodeDecodeError` out of `state.py:528` →
  `brief.is_placeholder`;
- (n): `IsADirectoryError` out of `integrate.unpublished` → `_targeted` reading B's brief.

Further checks:
- **Step assertions alone.** With the generic assertions stubbed out ((Z), hold line,
  never-published), 37/40 cells stay red on main. The three green ones:
  - (g), by design;
  - (q), whose fault is a read that only (Z) can see;
  - (o), whose own step assertions (D is published) hold on main too; it goes red through
    B being published.
- **Partial reverts.**
  - `hold.unheld` made identity: (q) and both (r) cells go red. In (r), C's publish is
    refused on B's forged record ("the branch issue_2 published / produced"): a decision
    taken from B.
  - `_ahead` back to later-only: the naming-wave dependent cell goes red.
- **(m2) was rewritten after it passed on main.** In its first fixture B's in-flight beat
  was B's own Do. #1038 itself refused that Do, because A's refusal writes
  `build.error.log` into A while B's builder runs, so the run skipped B either way. B's
  in-flight beat is now its Check (B starts BUILT, gated inside `gates.run_gates` across
  the naming). On main the next round assembles B and offers it for sign-off: red.
- **(e) was strengthened.** A forged-COMPLETE B is never built on main either, so
  "not built" was vacuous. A now rewrites B's brief (B stays PLANNED), so on main B is
  built when its wave comes, and published.

**(b) Production path? Yes.** Every cell drives `flow.flow_ids` (`run_flow`). Only the Do
builder spawn is faked (`leaves._invoke_leaf_resilient`, a child process for real). In (b)
the faked part is `leaves._invoke`, so the real retry wrapper and `_RetryHalt` run. Gates,
stub reviewer, stub sign-off, assembly, state, waves, the stub publisher's real
`publish.publish` dry run (incl. merge/none-mode guards, cell r), the real `_fold_lines`,
Plan (`leaves.do_plan`, cell q), settle, auto-iterate, adoption and lineage are
production. As the brief allows, `publish.publish` / `draft_texts` / `_fold_lines` are
offline stand-ins only in the command-mode cells (h6, k, k2, d3, n). There the stand-in
publish pushes a real branch with a real `cut_from` to the local `origin.git`, so the next
wave's own base is really built from it. The stand-in fold returns the heads it carried, so
the late-rewrite check really runs (asserted in (k)).

**(c) Fixture includes the fault? Yes.**
- **Naming.** Each naming is produced by the real detector. The faked builder plants into B
  between #1038's launch record and its after-check, and the real `_siblings_changed`
  names it. No cell injects a naming: the wrapper around `_siblings_changed` only records.
- **Root cases** use real faults, re-created from `WhatCannotBeCheckedAfterwards`
  (`test_unconfined_sibling_bundles.py:636-665`). Those are inline closures there, not
  importable helpers. The faults: the root renamed with a link left in its place; a
  sibling listing cut short with EIO through `os.scandir` once the builder stopped.
- **Lanes.** In (m1) and (m2), B is really queued or really in flight when A's Do ends.
- **(Z).** The audit hook is armed from the first naming to the return of `flow_ids`. The
  tree snapshot is taken at the naming.
- **One exemption beyond the brief's.** Frames of the faked builder itself
  (`_Builder.__call__`, cell (b)'s `spawn`) are exempt, like #1038's walk. A real builder
  is a child process whose file access raises no event in the driver. Here it runs
  in-process, and on A's re-run in a later pass it plants again, which is the fault and
  not the run's own read.

## Verification run

- New module: 40/40 OK on Python 3.14.4 (instance venv), 3.11.15 and 3.12.15 (uv-cached
  interpreters); compile check of every changed file under 3.11. Six repeated runs of the
  final module on 3.14 were all OK (threads in m1/m2).
- Full offline suite from `template/` (`PYTHONPATH=src python -m unittest discover -s
  tests`): `Ran 4009 … FAILED (failures=1, errors=1, skipped=19)`, on 3.14.4 and on
  3.12.15 (CI's version) alike. Both failures fail identically with the fix reverted, so
  they come from the environment:
  - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`:
    `PermissionError` creating a socket in this sandbox;
  - `test_leaf_sandbox_install…test_real_installed_copy_nests`: this host's
    `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` is not trusted by the leaf rule.
- The docs-reading tests (`test_builder_sandbox_*`, which read `docs/04-do.md`) pass.
- Commit hooks: `.pre-commit-config.yaml` runs `forbid-machine-local-files` and `gitleaks`
  only. There is no formatter or linter config. The patch adds no machine-local file and no
  secret. Lines are kept under 100 columns, matching the code around them.

## §6 — for the human at sign-off

- **Act and its cadence are held while the run holds anything (cell l), and the end-of-run
  sweep leaves a held bundle's worktree for `pdca sweep`.** Both go beyond the reporter's
  ask. They were decided at Plan; the brief asks sign-off to confirm them explicitly.
- **The naming Do's own bundle can be held as a partner.** When A `Conflicts with` the
  bundle it named (or the reverse), A is held with B (`held with issue_<B>`). Its refused Do
  is then not re-run in later passes of this run. This follows "everything the run
  scheduled to build on it or beside it", but it is a visible change; please confirm.
- **`flow.py` delta is +55/−11**, well under v7's +568/−56: no §6 item on that bar.
- **New cells beyond (a)-(p)**, each red on main:
  - (q) a Plan session after the naming;
  - (r)×2 merge/none-mode publish guards;
  - (k2) a dependent in the naming wave.
- **`_others_build_on` has no offline cell.** It sits after the dry-run return
  (`publish.py:371` vs `:408`), so no stub-publisher cell reaches it. It is covered by the
  same `hold.unheld` filter as the two producer scans that (r) does test.
- **Pre-existing, unchanged: A's refused Do runs again on each pass of its wave** (each run
  is a paid builder call in production). Counted with the fix vs main on the same cells:
  - (a) 2 vs 2, (e) 1 vs 1, (f) 2 vs 2, (r) 5 vs 5;
  - (h4) 2 with the fix vs 20 on main, because main keeps re-driving the forged sign-off
    loop.

  Not addressed here; a possible follow-up.
- **`state.HELD` is a new state value**, returned only inside a flow run that holds the
  bundle. It is in `HALTED` and not in `TERMINAL`. `cli.py:1091` (the only state-indexed
  lookup) guards membership, and it runs outside a flow run anyway.
- **What the hold cannot cover**, as the brief accepts: anything after the run (no marker on
  disk); and a beat of B already in flight in another lane at the naming (it may finish and
  write; cell m2).

No external dependency was needed beyond what the brief lists (none); no NEEDS-HUMAN marker.
