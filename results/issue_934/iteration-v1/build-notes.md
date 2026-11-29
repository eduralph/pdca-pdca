# Build notes — issue 934 (check-sites-file-vendor-sandbox-refusal-as-sandbox-empty)

Target: `eduralph/pdca-harness @ main`, worktree base `a36826c` (the wave's integration tip,
`pdca-integration/main-r940f92e39f76`). Line numbers below are on the PATCHED tree in
`$PDCA_WORKTREE` unless marked "base".

## What changed and why

The invariant: a leaf whose vendor sandbox could not start is filed `sandbox-empty` at
every site that spawns a sandboxed leaf, on the vendor's own evidence, and never when a Bash
call reached a result. Before this patch, only the plan-review site read that evidence.
The two Check sites passed no `explain=` and no `on_event=`, so they filed the same host
fault as `human-empty` (substantive) or `infra-empty` (transient). The red leg shows
exactly that (see below).

1. **One shared account**: `_sandbox_account(bash, empty_reason)`,
   `template/src/pdca_harness/leaves.py:4170`. This is the plan-review closure
   (base `leaves.py:4180-4197`) moved to module level and fixed. All three sites now build
   it on their own probe:
   - Check reviewer: probe `:3352`, `explain=` `:3359`, `on_event=bash` `:3370`.
   - Check advisory: probe `:3756`, `explain=` `:3762`, `on_event=bash` `:3769`.
   - Plan review: `explain=` `:4268`; its local closure is gone. Its post-harvest
     `_note_bash_unavailable` (`:4275`) is unchanged and was NOT added to the Check sites
     (out of scope per the brief).
   - `empty_reason` is a parameter so each site keeps its own wording ("reviewer produced no
     check-review.md" vs "produced no artifact"). Each site defines the string once and
     passes it to both `_LeafHarvest(empty_reason=…)` and the account.
2. **Order on the failed-run branch** (`:4196-4206`; the probe is read once at `:4190`):
   dead-at-startup Bash first, so the
   Ubuntu 24.04 case (CLI exits non-zero after every Bash call was refused) is
   `sandbox-empty`. Then `bash.ran or bash.errors` returns `None`, because a CLI that refused
   to start made no tool call. Only after that is the refusal line read from `err.output`,
   and still not for a `startup` failure (same gate as before).
3. **Whole-result helper rule**: `_SANDBOX_HELPER_ERROR_RE` (`:4069`) is now
   `\A(?:Exit code \d+\n)?((?:apply-seccomp|bwrap): [^\n]+)\n?\Z`, which is the brief's
   criterion (2) shape plus a capture group, so the evidence quoted is still just the helper
   line (`sandbox_start_failure` uses `group(1)`, `:4160`). The base regex was
   `^…$` with `re.MULTILINE` (base `:4052`), which matched such a line anywhere in a longer
   result.
4. **Anchored refusal rule**: `_SANDBOX_REFUSAL_RE` (`:4083`) is now
   `^[ \t]*(?:Error: |❌ )?(?:[Ss]andbox required but unavailable|Sandbox Error:).*$`
   (MULTILINE). Base was `^.*(…).*$` (base `:4059-4060`), which matched a phrase quoted
   mid-line. The "fixed prefix the harness's report rendering puts before a result error":
   `progress.py:401-402` writes `----- leaf stream report -----\n<text>\n`, so the
   `result` error text always starts its own line. A line-start anchor therefore covers that
   channel with no extra alternative. The stream-only test row runs through the real drain
   and pins this: if the rendering ever put a prefix on the same line, that row would go red.
5. **Per-attempt probe**: `_BashSandboxProbe.reset()` (`:4126`) clears `_bash_ids`, `ran` and
   `errors`. `_invoke_leaf_resilient` looks up `reset` on `kw["on_event"]` once (`:767`) and
   calls it at the top of every attempt (`:769-770`). The check is duck-typed
   (`getattr(..., "reset", None)` + `callable`), so a plain-function `on_event` and the
   no-`on_event` callers behave exactly as before. Today only these three sites pass
   `on_event`.
6. Doc accuracy: the `_LeafHarvest.__init__` comment (`:905-908`) said only the plan reviewer
   had an `explain`; it now names the shared helper. `template/tests/fixtures/README.md:333-341`
   gets one short paragraph on the tightened shapes. No new fixture file is added (synthetic
   events are built inline in the test), so no new README table row.

## Test — `template/tests/test_driver_slice.py:1242` `CheckLeafSandboxRefusal` (end of file)

The test drives the REAL entry points (`_run_review_sandboxed`, `_run_advisory_sandboxed`,
`_run_plan_advisory_sandboxed`) with a stand-in `claude`: a Python interpreter in the
leaf's argv that replays bytes per attempt from a JSON plan and counts its own invocations.
So the production spawn, stream drain, transient classification, retry loop, harvest and
placeholder writer all run. The class is read from the placeholder the bundle actually
holds (`assemble.leaf_status`). Only `leaves.time` is swapped, for a delegating object whose
`sleep` is a no-op (the same pattern as `test_attempt_harvest._NoBackoff`), so the backoff
costs no wall time. Imports: only names `test_driver_slice.py` already imports. Nothing was
added at the top of the file, to avoid conflicts with #935.

- `test_a_check_leaf_its_sandbox_refused_is_filed_as_sandbox_infra` (`:1457`), at both Check
  sites:
  - Refusals (criteria 1, 2): pinned refused fixture in three ways (both channels, stderr
    only, the result's `errors` only); synthetic `❌ Sandbox Error: …` on stderr; observed
    `claude_sandbox_cannot_start` replayed with exit 0 and with exit 1; retried leaf where
    attempt 1 ran Bash and died on a vendor `overloaded` report, then attempt 2 is dead at
    startup.
  - `not_refusals` table (criterion 3): (a) Bash ran OK, then an `is_error` result quoting
    all three refusal forms mid-line, rc 1; (b) Bash `Exit code 1\nFAILED (failures=3)`, then
    the same result; (c) a `bwrap:` line inside a longer Bash result, rc 0 and rc 1, plus a
    result that OPENS with a `bwrap:` line and goes on (the edge v6 missed: it had no `\Z`);
    (d) retried: refused, then ran Bash; dead, then ran Bash; dead, then no Bash call at all.
    All must be `human-empty`, which is what `main` files for every row.
  - Every row also asserts how many attempts the stand-in actually served (1, 2 or 3). A row
    whose retry did not happen, or whose fault was never replayed, cannot pass by accident.
- `test_the_plan_review_site_reads_the_same_account` (`:1465`), criterion 4: the same two
  tables through the plan-review site. The existing `tests/test_plan_advisory.py:257/279/291/309`
  sandbox tests stay green (run with the full suite).
- `test_a_probe_passed_as_on_event_starts_each_attempt_empty` (`:1472`), criterion 5:
  `_invoke` is patched to record the probe's state at the start of each attempt, feed it one
  dead-Bash call, then raise a transient `LeafError`. The test asserts all 3 attempts start
  at `(0, [])` and that only the last attempt's error remains.

### The red→green evidence (C4 gate, `engine/scripts/run-verify.sh`, run twice, final patch)

Green leg: `Ran 87 tests … OK`. Red leg (production hunks reverted): `Ran 87 tests …
FAILED (failures=22)`, 0 errors, so the module imports fine on base. Result:
`PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. The 22 failures break down as
follows (assertion text from the log):

- 14 = all 7 refusal rows × 2 Check sites. On base: 12 × `'human-empty' != 'sandbox-empty'`
  and 4 × `'infra-empty' != 'sandbox-empty'`; the 4 are the stderr-only and `❌` rows, which
  base files as transient. This is the defect as the brief states it.
- 1 = per-attempt probe: `[(0, []), (0, ['Exit code 1\nbwrap: attempt 0']), …]`, so state
  piled up across attempts.
- 2 = plan-review refusal rows that base got wrong (dead Bash with exit 1; retried
  ran→dead). Base already handled the other 5 refusal rows at this site.
- 5 = plan-review not-refusal rows that base OVER-matched (`'sandbox-empty' != 'human-empty'`):
  (a), (b), (c) rc 0, (c) bwrap-first, (d) dead→no call. This is criterion (4)'s deliberate
  tightening.
- Green on base, as the falsifiability note requires: every Check-site not-refusal row. At
  the plan-review site, (c) rc 1, (d) refused→ran and (d) dead→ran.

Full offline suite on the patched tree (`cd template && PYTHONPATH=src python3 -m unittest
discover -s tests`, the runner INTEGRATION.md §3 names): `Ran 2958 tests … OK (skipped=2)`.
I did NOT run the root `tests/` suites (template render + copier update); the T3 gate runs
them.

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes.** The C4 gate reverted the production hunks of `leaves.py` (tests
  and the fixture README kept) and re-ran the module: 22 assertion failures, 0 import
  errors, as broken down above. I ran it twice, the second time on the final patch.
- **(b) Production path? Yes.** Nothing in the classification path is mocked. The three site
  functions, `_LeafHarvest.run`, `_invoke_leaf_resilient`, `_invoke`,
  `progress.run_with_heartbeat` (real subprocess, real stream drain, real
  transient/substantive verdict), `_sandbox_account` and the real placeholder writers all
  run. Swapped out: `leaves.time.sleep` (backoff only). In criterion 5's unit test, `_invoke`
  itself is replaced, because the brief asks for a unit test on `_invoke_leaf_resilient`.
  The probe and the retry loop there are production code.
- **(c) Fixture includes the fault? Yes.** The positive rows replay the OBSERVED vendor bytes
  (`claude_sandbox_refused.*`, `claude_sandbox_cannot_start.stream.jsonl`) through a real
  spawn. The retry rows really retry: the served-attempt count is asserted (2, or 3 for the
  stderr-only and `❌` rows). The not-refusal rows contain the very text the old regexes
  matched: a mid-line quote of all three refusal forms, and a `bwrap:` line inside a result.
  Base's plan-review site over-matched them (5 red rows), which proves the fault is present
  in those fixtures rather than curated out.

## Alternatives considered / ruled out

- **Copy the closure into each Check site** (≈ 2 × 18 lines). Rejected by the brief and by
  #541's single-owner rule: the plan site would then keep the old loose rules, and the
  three copies could drift apart.
- **`reset` via a new `on_attempt=` kwarg** (the v6 shape: `new_attempt` threaded through
  `.run(…, on_attempt=bash.new_attempt)` at three sites). Rejected because the brief names
  the mechanism ("`_invoke_leaf_resilient` calls `reset()` on its `on_event` hook"). Duck
  typing on `on_event` also cannot be forgotten at a site: the probe is the hook, so passing
  it is enough. The cost is the same 3 lines in `_invoke_leaf_resilient` either way, and it
  saves 3 call-site kwargs.
- **Gating the Check-site account on `family == "claude"`.** Not done; the plan site never
  gated it, and the brief says to build the probe unconditionally. Risk: a codex Check
  leaf's events never match the probe (different event `type`s), so only the refusal regex
  can fire for it, and only on a line that OPENS with the claude CLI's exact phrases. A
  codex failure whose stderr starts a line with `Sandbox Error:` would be filed
  `sandbox-empty`. I judge this unlikely, and it is noted here for the human.
- **Allowing negative `Exit code -N`** in the helper rule (v6 had `-?\d+`). Not done; the
  brief's shape is `\d+` and the observed bytes are `Exit code 1`.

## Notes for sign-off

- The plan-review site's classification gets stricter (criterion 4). On a host where its
  Bash results carried a `bwrap:` line among other output, or its failing run's output
  quoted the refusal mid-line, it used to say `sandbox-empty` and now says `human-empty`.
  That change is intended.
- Housekeeping: my first C4 run wrote its log to `/tmp/pdca-934-c4.log`, outside the
  harness roots. I noticed after the fact; the second run kept output in the pipe. I did not
  delete the file (cleanup belongs to the harness).
- Commit-readiness: the target has no pre-commit config, no installed hooks and no
  formatter or linter config (`ls .git/hooks`, no `.pre-commit-config.yaml`, no ruff or
  black settings). `git diff --check` is clean, and every added line is ≤ 96 columns,
  matching the file's habit.
- A copy of the patched test file is in this bundle as `test_driver_slice.py`. The
  authoritative copy is the one inside `patch.diff`.
