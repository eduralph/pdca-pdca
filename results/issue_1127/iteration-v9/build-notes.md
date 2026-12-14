# Build notes — issue 1127, iteration 9 (Do)

Target: `eduralph/pdca-harness` @ `main` (bb9d9ec). Paths below are under the repo root;
`path:line` is in the patched tree, with the base (bb9d9ec) line in brackets where a line
was edited rather than added. The test is
`template/tests/test_flow_forged_sibling_publish.py` (cited as `test:<line>`).

v9 keeps v8's design, as the carry-forward asks: `hold.py` is the run's one record and the
one answer to "may this run reach that bundle?", and the run reaches bundles only through
gates that ask it. v8's patch was applied first, then changed. Nothing was re-planned or
split.

## The carry-forward items, one by one

1. **Root case failed open (CRITICAL).** `Run._cause` (hold.py:154-162) now holds a key
   whenever a Do *other than that bundle's own* named the root: `if self._everyone - {key}`
   (hold.py:160). v8's `key not in self._everyone` excused every Do that named the root, so
   two such Dos excused each other. A root naming that arrives after an earlier one bumps a
   generation counter (`_news`, hold.py:225-227). `begin()` (hold.py:263-282) runs whenever
   that counter moved, so a later naming gets its own begin. Lines are tracked per key
   (`_begun`, and `_said` for stop lines, hold.py:128-129, :357-373), so each newly held
   bundle gets its line. That includes a namer that first got a stop line and is held only
   later, by the other Do's root naming. `_prune()` (hold.py:391-400) then takes the newly
   held bundles off every schedule list.
   New lanes=2 root cell: `TheRootNotCheckedByTwoDos` (test:764-818). Two concurrent Dos
   both name the root (event-ordered, so both records predate the swap). It asserts:
   holds 1, 2, 3 all `not checked`; each hold line names the *other* Do; nothing drafted,
   published or folded; both results PLANNED; rc 1; neither namer driven again.
2. **Never re-drive a namer.** The namer is *stopped* at the naming itself.
   `Run.name()` puts it in `_stopped` (hold.py:225-226), inside `leaves._after_builder`
   (leaves.py:7133-7134), before the beat returns. From then on `_why()` answers `STOPPED`
   (hold.py:164-169), so `hold.held()` answers it, and `state.state` reads `HELD`
   (state.py:510). That makes `_running` false (flow.py:975-978, unchanged) and `_isolate`
   takes no step on it (flow.py:68). `_prune` takes it off the schedule. `report()` gives it
   the state read before the Do (hold.py:412-413). It is not in `holds`: the brief says A is
   never "named". It gets a stop line of its own (`_stop_line`, hold.py:465-477).
   The no-progress check in `_drive_wave` is now keyed by name (flow.py:4222 [4184],
   flow.py:4282 [4244]). A wave list shortened by pruning is therefore no longer "progress",
   so it does not buy another pass.
   Fixture changes:
   - Every planting builder writes different bytes on every launch (`_fresh`/`_gates`,
     test:93-100; `_forge`, `_note`, `_awaiting`, `_complete`, `_swap`, the brief rewrites,
     the `publish.json` plants).
   - The (Z) builder-frame exemption is gone. Only #1038's walk frames are exempt
     (`exempt_frame`, test:137-143).
   - `assert_namers_stopped` (test:492-504) checks a timeline (`launch`/`advance`/`named`).
     No bundle whose Do named something is advanced, or has its builder launched, after
     that naming. It runs in every cell that names something: via `assert_no_access`, and
     directly in the lanes=2 cells.
3. **A's refusal effective to the end of the run.** `results[A]` is the state read before
   the Do (`_last`, hold.py:229-235). A is never driven again, so no later beat can make it
   COMPLETE: rc 1 by construction (cli.py:801). `ARefusedDoStaysRefused` (test:1364-1403)
   has two cells:
   - A plants only on its first launch, so a second launch would succeed. Asserts: one
     launch; `results == {"1": PLANNED}`; `holds == {"2": "named by issue_1"}`; rc 1 under
     the batch rule and under the single-id rule (`ok` with AWAITING_SIGNOFF).
   - A plants on every launch: it is launched once, and the others still reach COMPLETE.
4. **Base guards fail closed.** `HeldProducer` / `held_base_refusal` (publish.py:1168-1189).
   While the run holds any bundle, `_batch_branch_producer` (publish.py:1192-1198) and
   `_branch_producer` (publish.py:1327-1328) answer with the refusal before reading any
   record. `_merge_base_refusal` (publish.py:1136-1137), `_none_base_refusal`
   (publish.py:1219-1220) and `merge._target_base` (merge.py:771-773) refuse, naming the
   hold. `HeldProducer` is a non-empty `str`, so a caller that only asks "did someone
   produce it?" refuses too.
   Cells (r) (test:1327-1357): C's publish is refused with "this run holds issue_2"; the
   forged-record refusal text is absent, so no decision was taken from B's record; B is
   never published; (Z) holds.
5. **`holds` and the lines cover every held key.** `report()` (hold.py:404-424) walks
   `_reached()` (hold.py:191-193):
   - schedule members and existing prerequisites (`_reach`, a stat only, hold.py:307-316);
   - `_named`, `_held` and `_begun`;
   - every id in `results` (hold.py:414-417).
   `_lines()` runs once more at report time, as a backstop. When `begin()` falls back, it
   adds the `""` sentinel, so every key is held, then reaches, lines and prunes best-effort
   (hold.py:274-281).
6. **End-of-run conflict report.** `_own_prereqs` → `integrate._prerequisites` →
   `waves.declared_deps`. That is the one prerequisite reader, and it is now hold-aware
   (waves.py:54-71, via `hold.scheduled_deps(bp)`, hold.py:516-534). For a held bundle it
   answers the prerequisites the run scheduled with, and opens nothing.
   Cell (t) `TheEndOfRunConflictReport` (test:1405-1430): the fold stand-in holds B=10 out
   in wave 0, and A=20 names B in wave 1. The end-of-run "issue_10 was held out of this
   run's integration line" is still printed, (Z) records no open of B's brief, and
   `holds["10"] == "named by issue_20"`.
7. **End-of-run sweep.** `_held_lane` (sweep.py:231-250) and its guard in the lane loop
   (sweep.py:371-374, after the registration check at base :349). While the run holds
   anything, the sweep leaves a lane, with a `sweep: left <lane> (...)` line, when its owner
   stamp names a held or stopped bundle, or the owner cannot be told. The owner stamp is
   `worktree.owner_of`, a sidecar beside the lane and outside every bundle. Left for
   `pdca sweep`.
   Cell (u) `TheEndOfRunSweep` (test:1433-1458): a real registered lane, owned by held
   issue_2, keeps its untracked artifact. A control lane owned by issue_3 is cleaned.
8. **P3s.**
   - `_driving` entries are removed by identity (hold.py:603-617).
   - `Run.cause` computes `realpath(p)` once (hold.py:183). It computes the root's current
     realpath only when `p` is not under the root as it resolved at the start
     (hold.py:184-186).

## Found while building it (beyond the carry-forward)

- **A held `Stacks on` parent's `publish.json` was opened at the end of the run.** The
  path: a stacked child accepted *before* the naming →
  `_check_no_pr`/`_no_pr` → `publish.pr_target`/`_stacks_on_branch` →
  `_publish_record(parent)`. Proven reachable before any fix: the new cell
  `test_a_child_accepted_before_the_naming_reads_nothing_of_it` (test:1138-1150) recorded
  two `open` events on `issue_10/publish.json`. v8 has the same gap.
  Fixed where every such read goes through: `publish._publish_record` (publish.py:770-782)
  and its copy `merged._publish_record` (merged.py:305-317) answer None for a held bundle.
  What None means to each caller that can reach a held bundle:
  - `merged` readers: a held prerequisite reads as not merged, which fails closed.
  - `_stacks_on_branch`: no chain branch.
  - The base guards never reach their loops while holding.
  - The other commands (`drift`, `cleanup`, `revert`) run outside a flow run and are
    unchanged.
- **A held bundle reached through the root a link now leads to.** `cause()` matched only
  the lexical root and the root's realpath at the start of the run, so after a root swap
  `results-moved/issue_2` answered "not held". It now also tries where the root resolves
  now (hold.py:183-187). Cell `test_a_held_bundle_asked_for_where_the_swapped_root_now_leads`
  (test:697-703): `state.state` asked through that path reads HELD and opens nothing. (Z)
  now also watches the root as it resolves at the naming (test `_arm`).
- **The namer's own failed-Do report blamed its builder.** It read "the bundle reads HELD
  only because of what the builder did", which is wrong for a state that is read off no
  file. There is now a HELD branch in `_report_failed_do` (leaves.py:4413-4416 [4412]).
  `assert_stopped` (test:520-531) checks that the old wording is absent.
- **My own regression, caught by T3.** v9's first `declared_deps` change computed
  `bp.parent` unconditionally, so `size-calibrate`'s `sizing.AprioriBrief` (which refuses
  `.parent`, template/scripts/size-calibrate:329) raised. That was 19 errors in
  `test_size_calibrate` / `test_sizing_split_child`. `hold.scheduled_deps` now takes the
  brief and touches it only when a run is active and the brief is a real path
  (hold.py:516-534). An `AprioriBrief` holds text that was already read and opens nothing.

## Every place the hold is consulted, and why each is the one place for its class

| # | Site | Class of access | Why there |
|---|------|-----------------|-----------|
| 1 | `state.state` (state.py:506-514) | a bundle's state | Every decision reads state first, and root scans read it before anything else of a bundle. Held → `HELD`, nothing opened. |
| 2 | `flow._isolate` (flow.py:68) | a step on one bundle | The one wrapper every per-bundle step goes through. |
| 3 | `hold.schedule` (flow.py:4729-4733, the call at :4732), `@hold.drives` (flow.py:4172), `hold.begin` (flow.py:971) | the run's schedule lists | Registered once. At the naming moment held/stopped bundles are pruned in place, so no loop over those lists meets them again, whatever the loop reads. |
| 4 | `flow._child` (flow.py:3573-3580) | split lineage walks | The one way a walk reaches a child (`_adoptable`, `_warn_stranded_split_children`, `_offered_by_seeds`). |
| 5 | `waves.conflict_map` (waves.py:327-354, the hold at :341-347) | `Conflicts with` edges | The one reader of that field. |
| 6 | `waves.declared_deps` (waves.py:54-71) | prerequisite edges | The one reader of the three prerequisite fields. |
| 7 | `publish._publish_record` (publish.py:770-782), `merged._publish_record` (merged.py:305-317) | another bundle's publish record | The two record readers. |
| 8 | `publish._batch_branch_producer` / `_branch_producer` via `held_base_refusal` (publish.py:1175-1198, :1327-1328) | the base guards' whole-root record scans | These must *refuse*, not skip: an absent record would let a publish through. |
| 9 | `hold.unheld` in `leaves._known_targets` (leaves.py:1668), `_brief_snapshot` (leaves.py:10511), `_fresh_plan_briefs` (leaves.py:10529) | Plan's root scans that read briefs without asking state | The only scans of that shape. |
| 10 | `sweep._held_lane` (sweep.py:231-250, :371-374) | lane worktrees | The sweep reads no bundle; it judges a lane by its owner stamp. |
| 11 | `flow._maybe_run_act` (flow.py:844-851) | Act and its cadence | They read `act.frozen_bundles` over the whole root. |
| 12 | `leaves._after_builder` → `hold.named` (leaves.py:7133-7134) | recording | Every way a Do ends passes through here, before the beat returns. |
| 13 | `leaves._report_failed_do` HELD branch (leaves.py:4413-4416) | wording only | Reads the state the gate answered. |

Two lane changes are structural, not hold checks:
- lanes run under `contextvars.copy_context().run` (flow.py:1071-1075);
- the pooled lane asks `_running(d)` before `_advance_one` (flow.py:1061-1063). That is
  the serial sweep's own existing condition (flow.py:1008), not a hold check.

No hold check sits at a call site in `_drive_wave`, `_drive_and_act`, `flow_ids` or the beat
sweeps.

flow.py delta: **+59/−13**, against v7's +568/−56.

## What I ruled out, and what each would have cost

- **Stopping the namer at the beat's return (`begin`) instead of at the naming.** Rejected.
  The namer's own failure path reads its state after a builder that may have planted
  Check/sign-off files into its own bundle. With the stop starting later, `_last[A]` would
  take that read, and a planted COMPLETE would lower rc to 0 or 3. Stopping at `name()`
  pins `_last[A]` to the state before the Do. Cost of the chosen way: the namer's own
  report reads HELD, which needs one wording branch (leaves.py, +5/−1).
- **Putting the namer in `holds`.** Rejected. The brief says A is never named, and limits
  `holds` causes to `named by` / `not checked` / `held with`. The namer gets a stop line
  instead, and its pre-Do state in `results`.
- **Base guards that skip held bundles (v8).** Rejected by the carry-forward: an absent
  record answers "no producer" and lets the publish through.
- **Holding dependents that were accepted before the naming** (to keep their end-of-run
  check from reading a held parent). Rejected. The brief's reach mirrors `_runnable`
  (bundles not built yet), and the carry-forward keeps v8's design. It would also add a
  second prune target in `_close` (accepted/finished, ~10 lines). Its end-of-run no-PR and
  late-rewrite checks would then silently skip work the brief says "stands". The record
  gate (2 lines per reader, 2 readers) closes the read without changing what was accepted.
- **A per-site `held` check in `_stacks_on_branch` / `_publish_cmd`.** Rejected: that is the
  per-call-site pattern the review bar names. The record readers cover every reader, a
  future one included.
- **EAFP in `integrate._prerequisites`, to drop its `bp.exists()` stat.** Rejected: it
  changes behaviour for a brief that is a directory, a loop or not-a-dir. A stat raises no
  audit event, and the brief lists existence checks as an accepted limit.

## Self-refutation (recorded, forced)

- **(a) Genuine red? Yes.** The project's C4 runner (`engine/scripts/run-verify.sh`) reverts
  the production hunks and re-runs the module. Result: **46 of 47 cells fail** (43 failures,
  3 errors); `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  - The 3 errors are the defect itself. Without the fix the run opens the named bundle's
    undecodable or directory brief, and the exception escapes `flow_ids`: cells (i) and (n).
  - The one green on the red leg is the (g) control, which must pass without the fix.
  - Differential against **v8's** production code (same runner, v9 test, v8 hunks swapped
    in, then swapped back and byte-compared with `patch.diff`): 35 of the then-46 cells
    fail. Among them is every new carry-forward cell: two-Do root (d2), refused-Do-stays-
    refused (s ×2), base guards (r ×2), conflict report (t), sweep lane (u), and the
    swapped-root target, plus most v8 cells, now that the builder exemption is gone and
    plants differ per launch.
- **(b) Production path? Yes.** Every cell drives the production `flow.flow_ids`. Faked
  are only: the builder spawn (`leaves._invoke_leaf_resilient`, or `leaves._invoke` under
  the real retry wrapper in (b)), the stub leaves, and, in command-mode cells, the
  publish/draft/fold stand-ins. Everything else runs as shipped: the hold record, the state
  gate, schedule pruning, `_isolate`, the conflict map, `declared_deps`, the record
  readers, the base guards (the real `publish.publish` in the (r) cells), Act gating, and
  the sweep (real `sweep.sweep` over real `git worktree add` lanes in (u)).
- **(c) Fixture includes the fault? Yes.**
  - The forging builder really writes into the sibling, with new bytes on every launch.
  - #1038's real `_siblings_changed` detects it: the test wrapper calls the real one and
    only records.
  - The root cells really rename the root and leave a link; the cut-short cell makes the
    real walk fail.
  - The two-Do cell really runs two lanes at once.
  - (Z) is armed on the paths actually named and on the root as it really resolves. No
    fixture leaves the named bundle out.

## Verification run

- C4 (`run-verify.sh`, from the instance root, `PDCA_BUNDLE` = this output dir): green
  47/47 OK; red 46/47 fail; **C4 PASS**.
- T3 (`run-suite.sh`) on the final tree:
  - **Driver suite:** 4016 tests, 1 failure and 1 error, the same environmental baseline v8
    recorded: `test_leaf_workspace_admission…keyring` (the sandbox denies the AF_UNIX
    socket, `PermissionError`) and `test_leaf_sandbox_install…real_installed_copy_nests`
    (the host's `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` is not trusted).
  - **Root suite:** 3 errors, also environmental. The render/update-compat tests copy the
    whole working tree, and this sandbox's unreadable placeholders (`.mcp.json`,
    `.claude/*`, untracked and not in the patch) fail that copy with `PermissionError`.
  - The earlier T3 run's 19 `size_calibrate` errors were mine (see above) and are gone.
- `patch.diff` applies cleanly to bb9d9ec (`git apply --cached --check` on a throwaway
  index), and byte-matches the worktree.
- Commit hooks (`.pre-commit-config.yaml`: `forbid-machine-local-files`, `gitleaks`; no
  formatter is configured):
  - gitleaks (`gitleaks stdin --redact --ignore-gitleaks-allow`, as the staged-blob hook
    runs it) over every changed file: clean.
  - No path in the patch matches the machine-local-files rule.
  - Lines are under 100 columns. The one exception is an existing Markdown table row in
    08-crosscutting-concepts.md, which was already long.

## For sign-off (§6)

- **Act/cadence held, and the end-of-run sweep:** the brief's review bar asks for explicit
  confirmation. The sweep now also leaves a lane whose owner stamp cannot be read while the
  run holds anything (fail closed).
- **The namer is stopped:** it is not driven again in the run, its result is the state
  before its Do, and it has its own line. Re-running it is `pdca flow <A>` once the named
  bundles are checked by hand.
- **Merge/none modes refuse every publish after a naming in that run**, naming the hold.
  This is fail closed, by the carry-forward's choice. `pdca publish <id>` after checking by
  hand re-judges the base.
- **A held bundle's publish record is absent to the run.** So the end-of-run no-PR advice
  for an earlier-accepted child of a held `Stacks on` parent says no record of the parent
  names a branch.
- **Residual, accepted by the brief:** `exists()`/`stat()` raise no audit event and remain
  in a few places (`integrate._prerequisites`, `cfg.find_bundle`, `hold._reach`'s
  `lexists` of a prerequisite). None of them opens the bundle.
- **No NEEDS-HUMAN external dependency.** Everything ran offline with the instance venv,
  git, `pre-commit` and `gitleaks`.
