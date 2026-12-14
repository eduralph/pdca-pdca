# Build notes — #1127, attempt 10 (iterate-do on v9)

Target `eduralph/pdca-harness @ main`, base `bb9d9ec`. Paths below are on the target with this
patch applied (`template/src/pdca_harness/…` shortened to the file name).

The v9 design is kept as it was asked: one choke point, `hold.py`, a run-scoped record in a
`contextvars.ContextVar`. Nothing was re-planned or split. `flow.py` moves by one decorator
line over v9 (+60/−13 against `main`; v9 was +59/−13; the v7 bar is +568/−56).

## The iteration-9 carry-forward, item by item

### MUST 1 — decide the dependent/partner hold when asked, from the scheduled edges

v9 worked out, at the naming, which other bundles were held with the named one, and kept
that set (`_held`/`_how`, refreshed by `_close` at each generation of names). v10 keeps no
such set. `Run._cause` (hold.py:170-180) answers each time it is asked:

- `named by issue_<A>` for a key in `_named`;
- `not checked` while some *other* Do named the root (hold.py:177);
- otherwise `Run._with` (hold.py:182-207), worked out over `Run._edges`. That is each scheduled
  bundle's `(prerequisite ids, Conflicts with ids)`, read once when the run schedules it
  (`Run.capture`, hold.py:289-312). Prerequisites are held transitively through any held
  bundle (hold.py:196-200, recursion guarded by `seen`). Partners are held only beside a
  *named* bundle, with the edge declared in either brief (hold.py:201-206). A stopped namer
  is never held-with (hold.py:190).

Edges are captured where the scheduler reads them, so a bundle that joins the schedule
later is covered without a new call site:

- `waves.compute_waves` → `hold.capture(bundles)` (waves.py:392). Every levelling goes
  through it: the initial schedule, and each reschedule's `compute_waves`.
- `waves.partition_schedulable` → `hold.capture(bundles)` (waves.py:508). The split-adoption
  reschedule (`flow._reschedule`, flow.py:3894) and the resume sweep (flow.py:5267) go
  through it. This is where a split child adopted after the naming gets its edges.
- `hold.schedule` (hold.py:607-621) and `@hold.drives` (hold.py:624-642) capture any
  member still without edges, as a backstop. Each costs nothing for a captured key
  (hold.py:298, a dict lookup).
- `capture` reads a brief outside the lock. If the bundle was named during that read, what
  it read is no evidence, so its edges are recorded as unknown (hold.py:308-309, fail
  closed). In today's flow no capture runs while a Do does, so this is defensive.

Not done: re-running `_close` (or any hold call) at split adoption. `_adopt_split_children`
is unchanged by v10.

Cells:

- **Item 3, adopted after the naming** (`AChildAdoptedAfterTheNaming`, test:984-1017).
  P=7 splits mid-run through Entry B (first sign-off writes `iterate-plan`; the re-plan
  calls the production `split.accept`). The child gets an edge to the named B=2,
  appended to its brief after `split.accept`, because `split._validate_ordering` takes
  sibling labels only.
  - `Conflicts with: 2`: the child is adopted into wave 1 (the cell asserts the adoption
    line). It is held at that wave's admission by `@hold.drives` on `_runnable`
    (flow.py:1154, the one `flow.py` line v10 adds).
  - `Depends on: 2` / `Stacks on: 2`: `partition_schedulable` itself holds the child (B
    reads `HELD`, not `COMPLETE`, waves.py:529-531). The child gets its own line and
    `holds` entry from its captured edges (`_reached` includes `_edges`, hold.py:236-240;
    `report`, hold.py:416-439).
- **Item 4, accepted in an earlier wave** (`ADependentAcceptedInAnEarlierWave`,
  test:1021-1060). B=10 is pushed in wave 0. C=15 (`Depends on` / `Stacks on` /
  `Conflicts with: 10`) is accepted and pushed in wave 1. A=20's Do names B in wave 2.
  D=25 and E=30 follow, so two stack folds come after the naming.
  - C leaves `accepted` at the naming beat's return (`hold.begin` at flow.py:971 →
    `_prune`, hold.py:400-412; `accepted` is registered at flow.py:4733), so it is in no
    later fold.
  - Its line says "pushed earlier in this run, stands" (`_stands`, hold.py:483-486).
  - `holds["15"] == "held with issue_10"`, and `results["15"]` is `COMPLETE`, read before
    the naming.
  - Control: D is folded after the naming.
- **Item 5, root-case bundles outside the ids** (`TheRootNotChecked._root`, test:739-785).
  U=99 (active) and V=98 (`completed/`) are not in the run. While a root naming holds,
  `_reach` (hold.py:351-360) lists the root and `completed/` (`_listing`, hold.py:448-458).
  These are two directory listings; nothing of a bundle is opened. Each `issue_*` key gets
  a line and a `holds` entry, and `report` re-lists at the end (hold.py:425) for a bundle
  made after the naming.

### MUST 2 — a named key outside the run has no partners

`_with` reads a named key's edges as `self._edges.get(n, _UNSCHEDULED)` (hold.py:202, with
`_UNSCHEDULED = ([], [])` at hold.py:86). None, "unknown", is now only recorded by
`capture` for a *scheduled* bundle whose brief raised when read (hold.py:305-306). Cell (j)
gains U=4 (`Conflicts with: 1`), unrelated to the named B=2 outside the run
(test:1237-1261). U is built, published, `COMPLETE`, has no hold line and no `holds` entry.
In all five variants, archived B included, v9 never built it: B, unscheduled, read as
"unknown partners" there (differential below).

### MUST 3 — the CLI reporter opens no held bundle's files

`cli._report_entry` (cli.py:808-825) no longer lists §6 for a bundle whose `holds` value is
one of `hold.py`'s causes (`hold.is_cause`, hold.py:124-128). `_report_single` passes each
id's `holds` value (cli.py:858-861). The record itself cannot be asked there, because it is
gone once `flow_ids` returns (`scoped`, hold.py:660-680), so the `holds` value is the run's
answer. The state is no signal either: `results` carries the state read before the hold,
e.g. `AWAITING_SIGNOFF`.

Cell `TheCliReportOfAHeldBundle` (test:1647-1680) runs `pdca flow 7` through `cli._flow`
(`run_cli`, test:409-423). (Z) stays armed until `cli._flow` returns, so the report and
the claim scope's release are inside it. P=7 is a split parent whose children A=1 and B=2
are adopted; B waits for sign-off. A's builder plants `- [ ] FORGED by issue_1` in B's §6,
and A's Do names B. On v9 the report printed the planted item.

### SHOULD — end-of-run conflict advice uses the scheduled edges

`integrate._prerequisites` (integrate.py:3083-3090) now calls
`waves.declared_deps(bp, missing=[])` (waves.py:54-74). For a held bundle the scheduled
prerequisites answer before anything asks whether its brief exists (waves.py:69-71).
`missing` is the old "no brief → none" answer, for any other bundle (waves.py:72-73).
Cell `test_its_own_prerequisite_is_the_one_it_was_scheduled_with` (test:1611-1644):
B=10 (`Depends on: 12`) is held out of the fold for a clash with X=12. A's Do deletes B's
brief and names B. The advice still says "issue_12 is issue_10's own prerequisite"; on
v9 it proposed `Conflicts with: 12`.

### Kept from v8/v9 (each still pinned by its v9 cell, all green)

- Root fail-open fixed (hold.py:177, d2).
- Namer never re-driven: STOPPED, `_with` excludes it (s, every cell's
  `assert_namers_stopped`).
- Refusal keeps rc 1: results take `_last` (s).
- Base guards fail closed (r).
- Holds and lines cover every held key (all).
- Conflict report reads no held brief (t).
- Sweep leaves held lanes (u).
- P3s: removal by identity (hold.py:655); one realpath (hold.py:228).

## Every place the hold is consulted, and why each is the one place for its class

| Class of access | The one place | Why this one |
|---|---|---|
| A bundle's state | `state.state` → `hold.held` (state.py:510-511), `hold.read` (state.py:513) | Every decision reads a bundle's state first, and a root scan asks state before anything else. `HELD` opens nothing. |
| One step on one bundle | `flow._isolate` (flow.py:68) | Every per-bundle step of the driver (beat, settle, sign-off, draft, publish, adoption read) goes through `_isolate`. |
| The run's schedule (drive set, waves, accepted, finished, adoption seeds) | `hold.schedule` registration (flow.py:4733). Pruning on `hold.begin` at the beat's return (flow.py:971), and on `@hold.drives` around `_runnable` (flow.py:1154) and `_drive_wave` (flow.py:4173) | Every loop of the run walks one of these lists. Pruning each in place means no loop meets a held bundle, whatever it reads. `_runnable` is where a wave is first judged, before `_bundle_bases`/`_point_at_integration` write into its bundles. `_drive_wave` keeps the live wave registered while a hold begins mid-wave. Both are decorators on the function, not checks inside `_drive_and_act`. |
| Edges, for leveling, admission and advice | `waves.declared_deps` (waves.py:69) and `waves.conflict_map` (waves.py:344) | The only readers of prerequisite and `Conflicts with` edges. A held bundle's edges are the scheduled ones. |
| Edge capture | `waves.compute_waves` (waves.py:392), `waves.partition_schedulable` (waves.py:508) | Every schedule — initial, adoption reschedule, resume sweep — is computed through these two. |
| A lineage child | `flow._child` (flow.py:3574-3580), used at flow.py:3818, 4421, 4490 | The one way a lineage walk reaches a child. |
| A publish record | `publish._publish_record` (publish.py:774), `merged._publish_record` (merged.py:309) | Every reader of another bundle's branch/PR goes through one of the two. |
| Root scans that read files without asking state | `leaves._known_targets` (leaves.py:1668), `_brief_snapshot` / `_fresh_plan_briefs` (leaves.py:10511, 10529) | They glob the root and read briefs directly. |
| Base guards (#411, #927) | `publish.held_base_refusal` (publish.py:1175) from `_batch_branch_producer` / `_branch_producer` (publish.py:1197, 1327); `HeldProducer` handled at publish.py:1136, 1219 and merge.py:772 | They judge a base by every bundle's record. While anything is held they refuse, fail closed. |
| End-of-run sweep | `sweep._held_lane` (sweep.py:231-250) | The sweep reads the lane's owner stamp, not the bundle. |
| Act and its cadence | `flow._maybe_run_act` (flow.py:844-850) | Act reads every frozen bundle as it stands. |
| The naming | `leaves._after_builder` → `hold.named` (leaves.py:7133) | Every way a Do ends passes through it. |
| The CLI report after the run | `cli._report_entry` (cli.py:823), via the `holds` value | The record is gone by then. |
| Conflict advice | `integrate._prerequisites` → `declared_deps(…, missing=[])` (integrate.py:3089-3090) | Its one reader of a held-out bundle's edges. |

No hold check sits at an individual call site in `_drive_wave`, `_drive_and_act`,
`flow_ids` or the beat sweeps. `_drive_and_act` only registers the schedule (flow.py:4733).
The pooled lane asks the serial sweep's existing `_running(d)` (flow.py:1063), not the
hold.

`Config` holds nothing: v7's `cfg.do_named` stays gone. The record is the context
variable (hold.py:88). Lanes run in `contextvars.copy_context().run` (flow.py:1073-1074).

## Alternatives ruled out (costs shown)

1. **Re-run `_close` (or `hold.begin`) at split adoption.** Forbidden by the carry-forward.
   It would be one more call, in `_adopt_split_children` after flow.py:4110. It would still
   miss item 4 (an accepted bundle is not adopted) and item 5 (out-of-run root bundles).
2. **Record edges inside `waves.declared_deps` on every read.** `declared_deps` has 10 call
   sites (`git grep -n "declared_deps(" template/src`). Among them, `publish._others_build_on`
   (publish.py:1355) reads every bundle under the root, and flow.py:2730/2747 read the
   finished ids. Recording there would give out-of-run bundles "scheduled" edges, which is
   the MUST 2 bug in another form: a bundle outside the run with `Conflicts with: <named>`
   would be held. Avoiding it would take a "scheduling" flag threaded through the three
   scheduler callers. That is three signature changes plus the flag check (≈8 lines),
   against the two one-line `hold.capture(bundles)` calls taken.
3. **Hold a `Conflicts with` child by an explicit check in `_adopt_split_children` or
   `_reschedule`.** That is a per-site check (review bar). It is also unnecessary: the
   child's edges are captured by `partition_schedulable`, and `@hold.drives` on `_runnable`
   prunes it at the next wave's admission.
4. **CLI: skip §6 when `results[iid] == HELD`.** That is wrong. `results` carries the state
   read before the hold (`AWAITING_SIGNOFF` in the cell), so it would still open the
   SUMMARY.
5. **Refresh a scheduled bundle's edges at every capture.** Not taken. "The edges the run
   scheduled with" are the ones first levelled by. A held bundle's edges must stay frozen,
   and `capture` already skips held keys (hold.py:298). Boundary, for the human: a mid-run
   re-plan that adds an edge to a held bundle is not re-read. The run's own prerequisite
   check still reads that prerequisite as `HELD`, so nothing builds on it.

## Test changes in v10 (besides the new cells)

- `run_flow`'s fakes moved into `_enter` (test:377-392), shared with `run_cli`.
- `split_mid_run` (test:425-470) drives Entry B with the production `split.accept`.
- `late_folds` records each fold after the naming (test:302, 519).
- `held_with_line` matches the held-with line exactly (test:598-603). This keeps it apart
  from `_report_held`'s own "held this run" line.
- `_push` (test:488-515) now cuts a branch from the stack-base tip the run recorded
  (`publish.STACK_BASE_TIP_FILE`), falling back to `main`, as a real publish does. Before
  this, a wave ≥1 bundle the run had stacked could not be used as a later base: A's base
  build refused its cut point before A's Do could run. The cells that published a wave ≥1
  bundle did so only in the last wave, so none is affected; all 55 pass.
- Only symbols on `main` are used: checked by `git grep` at bb9d9ec for
  `STACK_BASE_TIP_FILE`, `PROPOSAL`, `accept`, `do_plan`, `run_signoff_batch`, `_flow`,
  `LINEAGE`, `CLOSE_MARKER`, `SIGNOFF_DECISION`. With production reverted, every cell
  loads and fails on an assertion or on `main`'s own exception.

## Self-refutation (forced)

- **(a) Genuine red? Yes.**
  - C4 through the project's runner (`engine/scripts/run-verify.sh`, `PDCA_BUNDLE` = this
    output dir): green leg `Ran 55 tests … OK`; red leg, production reverted,
    `Ran 55 tests … FAILED (failures=50, errors=4)`; `PDCA-EVIDENCE: C4 PASS`.
  - The one cell green on `main` is the control (g), `ControlBuiltByTheRun`, which by
    design names nothing.
  - The 4 errors are `main` raising out of `flow_ids` on the named bundle's garbled or
    deleted brief (`UnicodeDecodeError`, `IsADirectoryError` ×2, `FileNotFoundError`) —
    the defect itself.
  - Differential against v9's production, with the v10 test file: exactly the 16
    new/changed cells fail, each on its intended assertion, and the other 39 pass.
    - Split `Conflicts with` child built.
    - `Depends on`/`Stacks on` children have no held-with line.
    - C=15 in a post-naming fold (×3).
    - U=4 never built (×5).
    - Planted §6 item printed.
    - Advice proposes `Conflicts with`.
    - 98 has no `holds` entry (×3).
  - The worktree was restored byte-identical (`git diff | cmp - patch.diff`).
- **(b) Production path? Yes.** The cells drive `flow.flow_ids` and, in one, `cli._flow`
  as typed, with the real `hold`, `waves`, `flow`, `state`, `split.accept`, `publish`
  guards and sweep. Faked:
  - the builder spawn (`leaves._invoke_leaf_resilient`, so a Do can plant);
  - the stub leaves;
  - offline stand-ins for `publish.publish` / `draft_texts` / `_fold_lines` in
    command-mode cells, which push only to a temp bare `origin.git`.

  No hold logic is reimplemented in the test. Holds and lines are matched as text.
- **(c) Fixture includes the fault? Yes.**
  - Every cell asserts that a Do named something (`assert_no_access` /
    `assert_namers_stopped` fail on "the fixture lost the fault"), and most assert
    `named_at`.
  - The split cells assert that the split happened (child brief present, parent marked
    `split`), and for `Conflicts with` that the child was adopted.
  - (w) asserts that folds followed the naming.
  - (j) asserts that U was built.
  - The CLI cell asserts that B was `AWAITING_SIGNOFF` before the run and is reported so.
  - The forged bytes are new on every launch.

## Commit-readiness

- The target's hooks (`.pre-commit-config.yaml`: `forbid-machine-local-files`, gitleaks)
  have no formatter.
- Every added code and prose line is ≤ 100 columns. The one exception is the
  `08-crosscutting-concepts.md` table row this patch extends: a Markdown table row cannot
  wrap, and it was already 467 columns on `main` (558 now).
- `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow`, as the staged-blob hook
  runs it, is clean (rc 0) over each of the 15 changed files, over `patch.diff` and over
  these notes.
- No changed path matches `forbid-machine-local-files`.
- The patch applies to bb9d9ec: `git apply --cached --check` against a temporary index
  read from bb9d9ec.
- No placeholder (`.claude/*`, `.mcp.json`) is in it. `hold.py` and the test are
  intent-to-add in the worktree, so `git diff` carries them.

## Gates run (final state)

All through the project's own wrappers (pdca.toml rows), `PDCA_WORKTREE` = this worktree.

- **C4** (`run-verify.sh`): PASS, as in (a). Run twice, before and after the last
  `hold.py` edit (the capture re-check); same counts.
- **T2** (`run-docs-check.sh`): docs lint clean, site render + link audit clean.
- **C5** (`run-prod-path.py`, advisory): the added driver-suite test imports `pdca_harness`.
- **T3** (`run-suite.sh`): driver suite `Ran 4024 tests … FAILED (failures=1, errors=1,
  skipped=19)`; root suite `Ran 56 tests … FAILED (errors=3)`. All five are this sandbox,
  not the patch:
  - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`:
    `PermissionError: [Errno 1] Operation not permitted` creating an `AF_UNIX` socket.
  - `test_leaf_sandbox_install…test_real_installed_copy_nests`: the host's
    `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` is not trusted by the leaf rule.
  - Both fail identically with the production change reverted (run, then the worktree
    restored byte-identical).
  - Root suite `test_render_then_slice`, `test_namespaced_cli_name_…`,
    `UpdateCompat.setUpClass`: `Permission denied` copying the worktree's `.mcp.json`, a
    sandbox placeholder.
  - Every other test passes, including `test_flow_adopt_split` and `test_waves`
    (`waves`/`flow`/`cli` all changed).

## For sign-off (§6 candidates — no external dependency is missing)

- Review bar: holding Act and its cadence (l), and the end-of-run sweep (u), go beyond the
  reporter's ask. They were decided at Plan; sign-off confirms them explicitly.
- `flow.py` delta +60/−13, well under v7's +568/−56: not a §6 item, reported for the bar.
- While the run holds anything, merge and none modes' base guards refuse every publish they
  judge (fail closed, naming the hold). That is broad by design (v8 carry-forward).
- A root named as not checked prints one line per bundle under the root, in the run or
  not. On a large instance that is many lines; each is also a `holds` entry.
- A `Conflicts with` split child adopted after the naming is first announced as adopted
  ("split → adopted children … into wave k"), then held at that wave's admission, with its
  own line after. A `Depends on`/`Stacks on` one gets `_report_held`'s "held this run" line
  and this hold's line. Each has a `holds` entry, though a child the reschedule held is not
  in `results` (as on `main`).
- Edge refresh boundary (alternative 5): a mid-run re-plan's new edge to a held bundle is
  not re-read.
- One read, accepted as residual: at the top of the wave a held-with split child was
  adopted into, `_base_plans(cfg, wave, …)` (flow.py:4794, run only with per-bundle bases)
  reads that child's brief (its target and prerequisites) before `_runnable`'s
  `@hold.drives` prunes it. Nothing is written. `_bundle_bases` and `_point_at_integration`
  take the pruned `runnable` (flow.py:4873, 4893). The child is not named, so its files are
  the run's own. A third `@hold.drives` on `_base_plans` would close it for one more
  decorator line; not taken, to keep the schedule's pruning at the wave's admission and
  its drive.
