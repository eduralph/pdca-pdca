# Build notes — issue 1040 / settled-round gate rows

Target: `eduralph/pdca-harness` @ `main` = `origin/main` @ `ff0cedb` (the worktree's HEAD).
`S` = `template/src/pdca_harness`. Line numbers below are on the PATCHED tree unless they say
"base". Built to the brief's design proposal (the brief is the planning artifact; the
wyrd-pdca `settle.py` prototype was not opened — the brief calls it reference-only, and every
anchor was re-derived from upstream).

## What the change does, by surface

**Row key + Pass A (`S/gates.py`)**
- `row_rounds(chk, cfg)` — `S/gates.py:244`. Reads `rounds` where the row is consumed (rows
  stay raw dicts, base `S/config.py:607`). `"every"`/absent → every; `"settled"`
  (case-insensitive, trimmed) → settled. Anything else, a non-string, or a settled row whose
  `id` is empty or shared with another `[[gates.checks]]`/`host_ci` row → `"every"` plus a
  stderr line naming the row. Fails toward running more, mirroring `confirm_gating_fail`'s
  loud fallback (base `S/config.py:620-624`). It is evaluated for every applicable row on
  every `_run_checks`, deferring or not (`S/gates.py:581-583`, the read before the `and`), so a typo warns in `pdca gates`
  too, not only in the flow that would have deferred it.
- `_run_checks(..., defer_settled=False)` — `S/gates.py:520`; the deferral branch at
  `S/gates.py:583-587` records `_pending_row(chk)` (`S/gates.py:274`) instead of `_run_one`.
  Built the way the synthetic host-CI `unverifiable` row is (base `S/gates.py:426-436`), with
  the row's own check label / rule_id / gating / element so Pass B can splice in place. It sits
  after the `target` skip, so a target-skipped row stays skipped and is never `pending`;
  `host_ci` rows are untouched (never deferred).
- `run_gates` passes `defer_settled=cfg.defer_settled_rows` — `S/gates.py:232-234`. It is the
  ONLY caller that does: `run_gates_dry` (revalidate), `run_working_tree`, `run_integration`
  and publish's re-gate never defer by construction (default `False`). `pdca gates <id>`
  calls `run_gates` with a loaded cfg, where the flag is always False.
- `_finalize` — `S/gates.py:1127`: a GATING `pending` rolls up as `unverifiable`, never `pass`;
  advisory `pending` changes nothing. `fail` still outranks it.
- `render_md` — `S/gates.py:1218`: a pending row's Result cell reads
  `NOT RUN — scheduled for the settled round (expected; not a finding)` (`PENDING_RENDERED`).
- `_mismatch_row` — `S/gates.py:512`: the worktree-mismatch row was built inline at base
  `S/gates.py:386-390`; Pass B needs the identical row, so it is one helper used by both
  (`_run_checks` behaviour unchanged, byte-identical row).

**Pass B gate run (`S/gates.py:293` `run_pending`)**
Runs only the rule ids still `pending`, on `worktree.for_gate(d, cfg, hold=hold)` (lane lock
held for the whole run, as `_run_checks` does), `confirm=True` as `run_gates`, with
`log_dir=gate-logs/` but WITHOUT the `rmtree` (Pass A's logs stay). Resolution is total, so
`run_issue` can never re-enter for the same id:
- configured once → run as configured now (so a row now reading `"every"` just runs; a
  `target` that no longer applies records `none`, gating False);
- configured zero / several times → `unverifiable` "row no longer configured" / "no longer
  unique";
- `WorktreeError` (mismatch / busy lane) → the gating `worktree-mismatch` fail row is spliced
  in (an IMPL item → rebuild within budget) and every pending row becomes `unverifiable` with
  the reconstruction error.
The splice is ONE `_finalize(write_to=d)` after every row ran — a death while the rows run
leaves every one `pending` for the resume.

**Pass B orchestration + resume + backstop (`S/driver.py`)**
- `settle(d, cfg)` — `S/driver.py:299`. Writes `check-settle.inprogress` (JSON
  `{phase, rows}`; readers only test existence, except a flow's skip of `phase == "held"`)
  BEFORE any row runs, runs `gates.run_pending`, re-runs `leaves.run_review` alone (not the
  advisory pool) iff a settled row is `fail`/`unverifiable` (`pass` and #401 `deferred` are
  not new evidence), `_size_backstop`, then — iff the bundle is still AWAITING_SIGNOFF and
  SUMMARY.md is byte-identical to the snapshot taken at Pass B start — re-assembles with
  `settling=True` and only THEN unlinks the marker. Otherwise it HOLDS: keeps the spliced
  json, rewrites the marker with `phase = "held"`, prints that `pdca run <id>` re-assembles.
  Resume (marker present, no pending row): skips the paid gates, re-reviews only when a
  settled row is non-green AND `check-review.md` predates `check-gates.json`, re-assembles,
  removes the marker.
- `run_issue` backstop — `S/driver.py:204-212`: when NOT `cfg.defer_settled_rows` and the
  bundle halted at AWAITING_SIGNOFF with a pending row or a marker → `settle`. This is how
  `pdca run` settles a leak and resumes an interrupted (or held) Pass B.
- `settle_blockers(d)` — `S/driver.py:268`: one blocker per `pending` row, one for the
  marker, one for an unreadable `check-gates.json` (fail closed — it cannot show that no
  row is pending). Read from files, never from §6.
- `settle_due(d, held_too=...)` — `S/driver.py:255`.

**Who defers (`S/config.py`, `S/flow.py`)**
- `Config.defer_settled_rows: bool = False` — `S/config.py:355-361`. A dataclass field (so it
  survives `dataclasses.replace`), runtime-only: `Config.load` never reads it, so it is not a
  `pdca.toml` key and not env-settable. NOT keyed on `cfg.auto_iterate` (which `pdca run` reads
  from `[driver].auto_iterate` / `PDCA_AUTO_ITERATE`, base `S/config.py:759-762`).
- `flow._settled_deferral(cfg)` — `S/flow.py:821`: a context manager that sets the flag to
  `prior or cfg.auto_iterate` and restores `prior` in `finally` (nesting-safe). Mutates the
  caller's cfg in place rather than copying it, so every callee — and any test that mutates
  `self.cfg` mid-run — keeps seeing the same object; worker threads of the pooled sweep read
  it after it is set and are joined before it is restored.
- `flow.flow` — the whole loop runs under it (`S/flow.py:926`), which covers the first Check
  at `driver.run_issue` (`S/flow.py:930`) AND every rebuilt round Checked inside
  `_apply_decision → driver.run_issue` (base `S/flow.py:253`). The loop body is unchanged
  except the new decision point at `S/flow.py:936-938`; the rest of the hunk is the
  re-indentation under `with`.
- `flow._drive_wave` — `S/flow.py:4213-4215` wraps the unchanged pass loop, now
  `_wave_passes` (`S/flow.py:4218`), under the same context manager: covers
  `_build_all → _advance_one → driver.advance` (base `S/flow.py:4171`, `:939`). A wrapper
  rather than re-indenting ~90 lines, so the loop's diff is only the new site.
- `flow._settle_round` — `S/flow.py:837`: at AWAITING_SIGNOFF with a settle due (held rounds
  excluded — a flow pass must not overwrite what a hold kept), `driver.settle`, then
  `_maybe_auto_iterate` ONCE more. Sites: single loop after `_maybe_auto_iterate` declines
  (`S/flow.py:936-938`); wave path after the auto-iterate loop, per bundle, inside the
  existing `_isolate` (`S/flow.py:4242-4249`), before `queue.awaiting_signoff` is read. Run
  whatever `cfg.auto_iterate` says, so a leaked row is settled before sign-off in a non-auto
  wave too (`_maybe_auto_iterate` is a no-op there).

**Accept guard (`S/flow.py:257` `accept_blockers`)**
Computes `driver.settle_blockers(d)` after the ledger injection and before reading §6, and
returns them prepended to `signoff.open_needs_human` (`S/flow.py:286-287`) — directly, not as
tickable rows. Both accept paths (`_apply_decision`, `cli._signoff`) already go through it;
the test drives both.

**Assembly (`S/assemble.py`)**
- `_pending_items` — `S/assemble.py:762`: one §6 item per pending row naming check + rule id
  and `pdca run <id>`, plus one for the marker (suppressed only for `settle`'s own
  re-assembly, `settling=True`, which unlinks the marker right after the write).
- Routed exactly like `_unverifiable_items` (base `S/assemble.py:425`):
  `NeedsHumanItem(t, HUMAN, no_verdict=True)` — `S/assemble.py:430-436`. HUMAN → never an
  auto-iterate trigger; no_verdict → never in the #409 ledger. `_unverifiable_items` and
  `_failed_gating_items` are untouched (both select on exact result values, so `pending` is
  neither).

**State (`S/state.py`)**: `SETTLE_MARKER = "check-settle.inprogress"` (`S/state.py:141`), in
`DOWNSTREAM_OF_BRIEF` (`S/state.py:191`) so an iterate archives it, and in `EVIDENCE_OWNERS` as
a Check artifact (`S/state.py:279`), so Do's bundle audit treats it like the other Check files.

**Reviewer**: `S/leaves.py:7837-7840` (`_REVIEW_PROMPT`) and
`template/agents/reviewer.md.jinja:76-79` — the same one line as `deferred` gets: a `pending`
row is `N/A`, not a FAIL, not NEEDS-HUMAN (Design §2: otherwise the reviewer reads "never
ran" as a gate-element defect → IMPL → rebuild every round → Pass B never comes).

**Docs / template**: `docs/09-configuration-reference.md:233` (`rounds` row),
`docs/05-check.md:584-602` (two passes + the hand-over invariant), and a commented
`SETTLED ROUNDS` block in `template/pdca.toml.jinja:1151-1161`, outside the `checks` array.
The rubric requires a new config key to appear in `template/pdca.toml.jinja`, so this block is
included, although the brief calls it optional. No shipped row opts in.

## Alternatives considered / ruled out

- **ContextVar or thread-local for the deferral.** Rejected: `_beat_sweep_pooled` advances
  bundles in worker threads, and a ContextVar set in the flow's thread is not seen by threads
  it spawns, so lanes > 1 would silently stop deferring. The cfg flag rides the object every
  callee already receives.
- **`dataclasses.replace(cfg, defer_settled_rows=True)` copy for the drive.** Rejected for
  behaviour preservation: any code or test that mutates `self.cfg` while a flow runs would stop
  being seen by the flow. The in-place set/restore leaves every other attribute identical.
- **Re-indenting `_drive_wave`'s loop under `with`.** Diff cost: the pass loop is base
  `S/flow.py:4162-4255`, 94 lines, all of which would show as changed. The wrapper costs
  9 added lines (`S/flow.py:4209-4220`) and leaves the loop byte-identical except the new
  site. For `flow.flow` the loop is 23 lines, so re-indenting it in place was clearer than a
  helper.
- **Removing the marker before re-assembly.** Rejected: a death between the unlink and the
  write would leave the Pass-A SUMMARY (whose §6 lacks a settled gating row's FAILED item)
  with no pending row and no marker, so `accept_blockers` would pass on a stale §6. Instead
  `assemble_summary(..., settling=True)` drops only the marker's own §6 row, then the unlink
  follows. A death between them keeps the marker, so accept stays refused and the resume
  re-assembles.
- **A separate `settle.py` module (prototype shape).** Its orchestration needs
  `driver._size_backstop`, and `driver.run_issue` needs it. That makes an import cycle, or a
  lazy import plus a copy of the size backstop. Pass B is Check-beat work, so it sits in
  `driver.py` next to `advance`, and its gate primitive is in `gates.py`.
- **Refusing `settled` on gating rows / recording `deferred`.** Superseded by the brief
  (owner comment; #401 collision).

## Known limits (reviewer-only surface per the brief)

- `host_ci` exclusion, `gate-logs/` retention across Pass B, the SUMMARY-edited hold and the
  `render_md` wording have no test leg (the brief names them reviewer-only).
- Wave Pass B runs serially after `_build_all`, outside any lane slot. `worktree.for_gate`
  therefore reconstructs base + patch.diff in the unsuffixed checkout (`worktree._wt_dir`,
  `S/worktree.py:786-791`, `lane.current()` is None), under its lane lock. That is the same
  path as any out-of-band gate read (`pdca gates <id>`, `pdca run`). A gate that names
  resources by `$PDCA_LANE` sees it unset there, as on the serial path. The brief accepts
  this: "outside the lanes"; parallel Pass B is out of scope.
- The settled-row messages say `pdca run <id>` literally, like the rest of `S/` (e.g. base
  `S/flow.py:918` "run `pdca publish …`"). An instance with a namespaced `cli_name` reads the
  generic name.

## Test — `template/tests/test_settled_rounds.py` (14 cases)

Imports only pre-existing names (`assemble, autoiterate, cli, driver, flow, gates, leaves,
state`, `Config`, `LeafConfig`). `"pending"`, `"settled"` and `"check-settle.inprogress"`
are string literals, so the module imports with the fix reverted and the red leg is a real
FAIL rather than run-verify's exit 77. Gate rows are REAL shell commands. The settled row
appends to a counter file under the test tmpdir, and the count is read off disk. The gating
row is `test -d "$PDCA_BUNDLE/iteration-v2"`, which is keyed on the round, so the #371 confirm
re-run (same tree) agrees with the first run.

Legs → tests: (a) `WavePath.test_settled_row_runs_once_on_the_round_handed_to_the_human`
(+ (b), (c) inside); (a′) `SingleBundleLoop…inside_apply_decision` (+ (b), (c));
(d) `UnwaivableRefusal` ×2 (pending row; marker) — every §6 row ticked, then
`accept_blockers`, `cli._signoff --accept` (rc 1) and `_apply_decision` accept ("blocked");
(e) `PdcaRunNeverDefers`; (f) `RollUp` ×3; (g) `WavePath.test_a_typo…`;
(h1)/(h2) `Resume` ×2 + the `DOWNSTREAM_OF_BRIEF` membership; (i) `WavePath` ×2 (the
reviewer call log records the settled row's run count at each call: `[0,0,0,1]` when it fails,
`[0,0,0]` when it passes — proves the 4th review came AFTER Pass B).

### Refuting my own test (forced)

- **(a) Genuine red?** Yes. I reverted the production hunks in the worktree with
  `git apply -R --exclude='tests/*' --exclude='template/tests/*'` (the same exclusion
  `run-verify.sh` uses) and re-ran it: `Ran 14 tests … FAILED (failures=11)`. All 11 are
  FAILs, not ERRORs, so the module loaded. The 3 that stay green are guard legs: (e) and the
  two `overall` guards (fail outranks pending; advisory pending is a no-op). As the brief
  predicts, (c) is embedded in tests that go red on their other assertions. Re-applied, it
  passes: `Ran 14 tests … OK`. The project's C4 gate (`engine/scripts/run-verify.sh`) result
  is recorded below.
- **(b) Production path?** Yes. The wave tests call `flow._drive_wave`, the function
  `pdca flow <id>` reaches through `flow_ids → _drive_and_act`. The loop test calls
  `flow.flow`. Leg (e) and the resume tests call `driver.run_issue`. The accept tests call
  `flow.accept_blockers`, `cli._signoff` and `flow._apply_decision`. The stub builder is the
  production stub-mode `leaves.do_build`. `gates.run_gates` runs real subprocesses, the real
  #371 confirm re-run and real archiving (`iteration-v1/`, `iteration-v2/` on disk). Only
  `leaves.run_review` / `run_signoff[_batch]` are patched, as the brief directs (`:636`
  pattern), because they are model leaves.
- **(c) Fixture includes the fault?** Yes. The fault is a settled row paid on a rebuilt round,
  and the fixture contains it: a gating row that genuinely fails rounds 1–2, so the loop
  really rebuilds twice (`autoiterate.count == 2` is asserted), plus a settled row with a real
  command. The resume fixtures contain the death states themselves: a marker with the row
  still `pending` (h1), and a marker with the rows spliced and a stale Pass-A SUMMARY (h2).
  The refusal fixture contains a `pending` row and the marker with every §6 box ticked.

## Suites

All through the instance's own gate wrappers (`engine/scripts/run-*.sh`, which carry the
project's interpreter and layout) with `PDCA_WORKTREE` = this worktree, except where noted.

- **C4 — `engine/scripts/run-verify.sh`** (with `PDCA_BUNDLE` = my output dir, which holds
  `patch.diff`): `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Green leg:
  `Ran 14 tests … OK`. Red leg (production hunks reverted, the test kept): `Ran 14 tests …
  FAILED (failures=11)`, all FAIL, no `_FailedTest`. The script restored the tree afterwards.
- **T2 — `engine/scripts/run-docs-check.sh`**: `docs lint clean, site render + link audit
  clean` (76 pages). The render fetches mermaid from `cdn.jsdelivr.net`, which this sandbox
  denies, so `MERMAID_JS` (a variable `render_site.py` supports) pointed at the real pinned
  `mermaid-11.4.1.min.js` that the primary checkout's `.cache/` already holds. That is the same
  artifact, read-only, not a stand-in. Also `.github/docs-check/docs_links.py`:
  `671 relative links in 82 Markdown files, 0 broken`.
- **T3 — `engine/scripts/run-suite.sh`**, offline driver suite (`template/tests`):
  `Ran 3924 tests … FAILED (failures=1, errors=1, skipped=18)`. Both failures come from the
  sandbox and fail IDENTICALLY on an unpatched clone of `ff0cedb` (verified by running the two
  tests there):
  - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`
    — `socket(AF_UNIX)` → `PermissionError: Operation not permitted`;
  - `test_leaf_sandbox_install…test_real_installed_copy_nests` — the host's installed
    `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` is not trusted by the leaf rule here.
- **T3 root suite** (render / update-compat). In the worktree, the first run hit EACCES in
  `shutil.copytree`: the sandbox's unreadable placeholder files (`.mcp.json`, `.claude/*`) sat
  in the tree, so the copy failed before any test logic ran. I re-ran the three affected
  modules in a clean clone of `ff0cedb` with this patch applied (`$TMPDIR/clean-1040`, the
  instance venv's python, so copier is present). `test_update_compat` (copier update over a
  prior release, which exercises the `pdca.toml.jinja` change) and `test_render_cli_name`
  passed: 6/7. `test_render_then_slice` rendered the template, and the rendered TOML was valid.
  The rendered project's own suite then failed on the two sandbox failures above plus
  `test_flow_slice…test_no_pdca_toml_is_clean_error_not_traceback`. That test is also
  environmental. The render test runs the rendered suite with `env={"PYTHONPATH": "src",
  "PATH": …}`, which drops `TMPDIR`. This sandbox's `/tmp` is read-only (`touch /tmp/x` →
  "Read-only file system"), so `tempfile.gettempdir()` falls back to the cwd, the rendered
  project, and a `pdca.toml` IS above the test's "no pdca.toml above" temp dir (verified:
  `env -i PATH=… python3 -c 'tempfile.gettempdir()'` prints the cwd). Nothing in the patch
  touches config loading or `pdca status`.
- **Re-run on the FINAL tree.** Two small `driver.py`/`gates.py` edits (the early return in
  `settle` when nothing is owed, and a comment) landed after the first T3 run had loaded its
  modules, so `run-suite.sh` was run again over the final worktree with nothing else running.
  This time the worktree copy succeeded and the root suite ran in full: `Ran 52 tests …
  FAILED (failures=1)`, only `test_render_then_slice`, whose rendered suite showed the same
  three failures. Driver suite: `Ran 3924 tests … FAILED (failures=1, errors=1)`, the same
  two sandbox failures.
- **Base comparison for `test_render_then_slice`**: run on an UNPATCHED clone of `ff0cedb`
  in the same sandbox: `FAIL`, with the rendered suite reporting `Ran 3910 tests …
  FAILED (failures=2, errors=1)`. That is the same three tests (3910 = 3924 minus this
  patch's 14). The failure is environmental and predates the patch.

**For the human:** on a host with a writable `/tmp` and AF_UNIX sockets permitted (CI), the
root `test_render_then_slice` and the two driver-suite sandbox failures are expected to pass.
I could not show that here. CI's `render-check` job is the authority.

## Commit-readiness

The target's commit hooks (`.pre-commit-config.yaml`) are the secret guard
(`forbid-machine-local-files`) and gitleaks. The patch touches no machine-local file and no
credential. The repo configures no formatter or linter. No added line exceeds 100 columns
(checked over the diff). The sandbox placeholders in the worktree (`.mcp.json`, `.claude/*`)
are NOT in `patch.diff`, which carries only the 12 paths listed by `git apply --numstat`.
