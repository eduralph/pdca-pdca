# Build notes — issue 934, iteration 2 (check-sites-file-vendor-sandbox-refusal-as-sandbox-empty)

Target: `eduralph/pdca-harness @ main`, worktree base `a36826c` (the wave's integration tip,
`pdca-integration/main-r940f92e39f76`). Line numbers are on the PATCHED tree in
`$PDCA_WORKTREE` unless marked "base".

## What the carry-forward asked, and what changed

The round-1 adversary found that two defences could each be deleted without any test going
red: the line anchor in `_SANDBOX_REFUSAL_RE` and the "a failed run with any Bash result is
not a refusal" rule. It also found that dropping `\A` from `_SANDBOX_HELPER_ERROR_RE`
survived. The cause: the brief's rows (a) and (b) contain both a Bash result and a mid-line
quote, so two rules answer them at once.

I did not just add the three rows the adversary proposed. I first re-applied the v1 patch
and ran a mutation sweep: 27 single-rule removals of what this patch adds, plus one
pre-existing rule. Each mutation edits the `leaves.py` source in memory, loads it in a fresh
interpreter as `pdca_harness.leaves`, and runs `CheckLeafSandboxRefusal`. No files were
written. On the v1 tests, 11 mutations survived, not 3:

| Mutation (one rule removed) | v1 tests | now | Row that catches it now |
|---|---|---|---|
| M1a refusal regex back to main's unanchored `^.*(…).*$` | survives | caught | no Bash call, a Read, then a result quoting the refusal |
| M1d drop leading whitespace `[ \t]*` | survives | caught | refused, on an indented line (synthetic) |
| M2a delete the any-Bash-result rule | survives | caught | (a) and (b) "…then the CLI's own refusal" |
| M2b keep only `bash.ran` | survives | caught | (b) Bash exited 1, then the CLI's own refusal |
| M2c keep only `bash.errors` | survives | caught | (a) Bash exited 0, then the CLI's own refusal |
| M4a helper regex without `\A` | survives | caught | (c) a result that ends with a bwrap: line |
| M4c `Exit code` line required | survives | caught | every Bash call dead, a bare bwrap: line and a newline |
| M4d no trailing newline allowed | survives | caught | same row |
| M4e drop the `bwrap` prefix | survives | caught | same row |
| M5 evidence quotes `group(0)` (adds the `Exit code 1` line) | survives | caught | the dead-Bash rows now check the exact quoted line |
| M6d `reset()` keeps the call-id set | survives | caught | the criterion (5) test now checks the id set too |
| M10 drop the `_FAIL_STARTUP` gate (pre-existing) | survives | survives | none; it can't change behaviour, see below |

One more check, run once on the final tree after the sweep: dropping `re.MULTILINE` from
the refusal regex (so a refusal must open the whole output, not a line) fails 9 subtests,
including "refused, the result's errors only" at all three sites. So the report's own line
is pinned as well.

Already caught in v1 and still caught: `Error: ` and `❌ ` prefixes (M1b/M1c), dead check
before the any-Bash rule (M3), `\Z` (M4b), helper regex back to main (M4f), each part of the
reset (M6a-c), the probe and `explain=` wiring at each of the three sites (M7a-e), and both
dead-Bash branches (M8/M9). Each one fails at least one row at every site it applies to.

M10 cannot be caught. `_failure_class` returns `startup` only for an `OSError`
(`leaves.py:3417-3418`), and an `OSError` has no `output`, so
`_sandbox_refusal(getattr(err, "output", ""))` (`leaves.py:4202`) reads `""` with or without
the gate. That gate came over unchanged from the plan-review closure (base `:4186-4187`).

### Test changes (`template/tests/test_driver_slice.py`, class `CheckLeafSandboxRefusal` `:1242`)

- `_refusals` (`:1369`) gains two synthetic rows. Each one pins a form the brief allows that
  no observed fixture uses:
  - `refused, on an indented line` (`:1397`): stderr `  Sandbox required but unavailable: …`.
    The brief says the phrase may open a line "optionally after leading whitespace".
  - `every Bash call dead, a bare bwrap: line and a newline` (`:1404`): the whole Bash result
    is `bwrap: setting up uid map: Permission denied\n`. That is the brief's grammar with the
    optional parts the other way round: no `Exit code` line, the `bwrap:` prefix, and the
    allowed trailing newline.
  - The dead-Bash rows' evidence is now `could not start: apply-seccomp: write
    /proc/self/setgroups` (`:1381`). So the placeholder must quote the helper line itself,
    as `main` did at the plan-review site, not `Exit code 1 apply-seccomp: …`.
- `_not_refusals` (`:1411`) gains four rows, each decided by exactly one rule:
  - `(a) … then the CLI's own refusal (any-Bash rule only)` (`:1454`) and `(b) …` (`:1458`):
    the brief's (a)/(b) Bash prefix, followed by the OBSERVED refused `result` event
    (`claude_sandbox_refused.stream.jsonl`, whose `errors` entry opens the line). The anchor
    lets that line through, so only the any-Bash rule can say "not a refusal". (a) pins the
    `bash.ran` half, (b) the `bash.errors` half.
  - `no Bash call, a Read, then a result quoting the refusal (line anchor only)` (`:1460`):
    the leaf reads the repo's refusal fixture with Read (not Bash), then its failed result
    quotes the phrase mid-line. The probe has no Bash result, so only the anchor decides.
  - `(c) a result that ends with a bwrap: line (start anchor only)` (`:1468`): `Exit code
    1\nrunning test_box\nbwrap: setting up uid map: Permission denied`. This is the
    adversary's row 3. The existing "opens with a bwrap: line and goes on" row (`:1466`) is
    its mirror for `\Z`.
- The docstring of `_not_refusals` says why (a)/(b) alone could not catch a missing rule.
- Criterion (5) (`:1514`): the per-attempt snapshot now includes the probe's call-id set
  (`:1522`, `:1534`), so "starts each attempt empty" covers all three fields `reset()`
  clears. This reads the private `_bash_ids`. I judged that acceptable because the test
  already drives `leaves._BashSandboxProbe` and `leaves._invoke_leaf_resilient` directly.
- `_bash_result` became `_tool_result`, and `_bash_call` now delegates to a new `_tool_use`
  (`:1298-1311`). The anchor-only row needs a Read call and a Read result. A helper named
  `_bash_result` building a Read result would describe it wrongly.

### Production changes since v1 (small)

- `_sandbox_account(bash, empty_reason)` (`leaves.py:4170`): `empty_reason` is now required.
  The v1 default `"produced no artifact"` was never used; all three callers pass it
  (`:3359`, `:3762`, `:4269`). The code reviewer suggested this. A future site can no
  longer get another site's wording by leaving it out.
- Comment accuracy only: the `_SANDBOX_HELPER_ERROR_RE` comment (`leaves.py:4063-4068`) and
  the fixtures README paragraph (`template/tests/fixtures/README.md:336-341`) now mention
  the trailing newline the regex allows. The README also says the class replays the files
  above plus one synthetic case per rule.

## The fix itself (unchanged from v1 apart from the two items above)

The rule to restore: a leaf whose vendor sandbox could not start is filed `sandbox-empty`
at every site that spawns a sandboxed leaf, on the vendor's own evidence, and never when a
Bash call returned a result (`_FAIL_SANDBOX`, `leaves.py:3385-3390`, base `:3374-3379`).

1. **One shared account**: `_sandbox_account` (`leaves.py:4170-4208`), the plan-review
   closure (base `:4180-4197`) moved to module level and tightened. All three sites build
   it on their own probe, which is also the run's `on_event`:
   - Check reviewer: probe `:3352`, `explain=` `:3359`, `on_event=bash` `:3370`
     (base `:3343-3360` passed neither).
   - Check advisory: probe `:3756`, `explain=` `:3762`, `on_event=bash` `:3769`
     (base `:3744-3755` passed neither).
   - Plan review: `explain=` `:4269`, `on_event=bash` `:4275` (unchanged). Its post-harvest
     `_note_bash_unavailable` (`:4276-4278`) is unchanged and was NOT added to the Check
     sites (out of scope per the brief).
2. **Order on the failed-run branch** (`:4197-4207`): every Bash call dead at startup comes
   first, which covers the Ubuntu 24.04 case where the CLI exits non-zero. Then any Bash
   result means `None` (`:4200`). Only after that is the refusal line read from
   `err.output`, as before not for a `startup` failure.
3. **Whole-result helper rule**: `_SANDBOX_HELPER_ERROR_RE` (`:4069-4070`) is
   `\A(?:Exit code \d+\n)?((?:apply-seccomp|bwrap): [^\n]+)\n?\Z`. That is the brief's
   criterion (2) shape plus a capture group, so the evidence is the helper line alone
   (`group(1)`, `:4160`). Base was `^…$` with `re.MULTILINE` (base `:4052`), which matched
   such a line anywhere in a longer result.
4. **Anchored refusal rule**: `_SANDBOX_REFUSAL_RE` (`:4083-4085`) is
   `^[ \t]*(?:Error: |❌ )?(?:[Ss]andbox required but unavailable|Sandbox Error:).*$`
   (MULTILINE). Base was `^.*(…).*$` (base `:4059-4060`). The brief's "fixed prefix the
   harness's report rendering puts before a `result` error" needs no extra alternative:
   `progress.py:401-402` writes `----- leaf stream report -----\n<text>\n`, so the report
   text always starts its own line. `_report_line` (`progress.py:753-768`) takes the
   `errors` entry first (`progress.py:743-746`). The stream-only refusal row runs through the
   real drain, so a rendering change that put a prefix on that line would turn it red.
5. **Per-attempt probe**: `_BashSandboxProbe.reset()` (`:4126-4133`). `_invoke_leaf_resilient`
   looks up `reset` on `kw["on_event"]` once (`:767`) and calls it at the top of every
   attempt (`:769-770`, base loop `:764`). The lookup is duck-typed, so callers with no
   `on_event`, or a plain function, behave as before.
6. The `_LeafHarvest.__init__` comment (`:903-907`) no longer says only the plan reviewer
   has an `explain`.

## Red→green evidence

C4, the project's own gate script, run on the final `patch.diff`
(`PDCA_BUNDLE=… PDCA_WORKTREE=… ./engine/scripts/run-verify.sh` from the instance root):

- Green leg: `Ran 87 tests … OK`.
- Red leg (production hunks of `leaves.py` reverted; tests and fixture README kept):
  `Ran 87 tests … FAILED (failures=30)`, 0 errors, so the module imports fine on base.
- `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- Afterwards the worktree diff was byte-identical to `patch.diff` (`cmp`).

The 30 red-leg failures, from the log:

- 18 = all 9 refusal rows × 2 Check sites: `'human-empty' != 'sandbox-empty'` (12) and
  `'infra-empty' != 'sandbox-empty'` (6, the three stderr-only rows that base files as
  transient). This is the defect the brief describes.
- 1 = the criterion (5) test: `[(0, [], set()), (0, ['Exit code 1\nbwrap: attempt 0'],
  {'t0'}), …]`, so state piled up across attempts.
- 2 = plan-review refusal rows that base got wrong: dead Bash with exit 1, and the retried
  ran→dead row.
- 9 = plan-review not-refusal rows that base over-matched (`'sandbox-empty' !=
  'human-empty'`): (a), (a) own-refusal, (b), (b) own-refusal, the Read/anchor-only row,
  (c) rc 0, (c) opens-with, (c) ends-with, (d) dead→no call. This is criterion (4)'s
  intended tightening.
- Green on base, as the falsifiability note requires: all 13 not-refusal rows at both Check
  sites. "Case (3) must stay green pre- and post-fix" holds at the Check sites. At the
  plan-review site it can't hold for rows that `main` over-matched, because criterion (4)
  asks for exactly that change there.

Other runs on the patched tree:

- Full offline driver suite (`cd template && PYTHONPATH=src python3 -m unittest discover -s
  tests`, the runner INTEGRATION.md §3 names, under `timeout`): `Ran 2958 tests … OK
  (skipped=2)`. This ran before the two comment-only edits above.
- On the final tree: `test_driver_slice`, `test_plan_advisory` (its #526 tests
  `:257/279/291/309` included), `test_attempt_harvest`, `test_attempt_ownership`,
  `test_build_error_log`, `test_builder_retry`, `test_leaf_memory_log`,
  `test_leaf_resilience`, `test_reviewer_target_git`, `test_terminal_error_classification`,
  `test_terminal_error_retention`: `Ran 302 tests … OK`.
- The final mutation sweep (table above) also ran on the final tree.
- Not run by me: the root `tests/` suites (template render + copier update) and the T2
  docs gate. T2's linter and renderer only read `docs/**/*.md` and the vendored spec
  (`docs/publishing/tools/lint_docs.py:75,81`, `render_site.py:312`), so they never read
  `template/tests/fixtures/README.md`. The T3 and T2 gates will run both.

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes.** The C4 gate reverted the production hunks and re-ran the module:
  30 assertion failures, 0 import errors, broken down above. Separately, every rule this
  patch adds fails at least one row when removed alone (mutation table).
- **(b) Production path? Yes.** The rows call the real `_run_review_sandboxed`,
  `_run_advisory_sandboxed` and `_run_plan_advisory_sandboxed`
  (`test_driver_slice.py:1352-1360`). That runs the real spawn, stream drain
  (`progress.run_with_heartbeat`), transient/substantive verdict, retry loop, harvest,
  `_sandbox_account` and placeholder writers. Two things are swapped out: the `claude`
  binary, replaced by a Python stand-in that replays bytes per attempt, and
  `leaves.time.sleep` (backoff only). The criterion (5) test replaces `_invoke` itself,
  because the brief asks for a unit test on `_invoke_leaf_resilient`. The probe and the
  retry loop there are production code. I chose site-level rows over a direct unit test
  of `_sandbox_account` with a hand-made `output`. The anchor only works because of how
  the real drain lays out the report line, and a hand-made `output` would test a stand-in
  for that layout.
- **(c) Fixture includes the fault? Yes.** The positive rows replay the OBSERVED vendor
  bytes (`claude_sandbox_refused.*`, `claude_sandbox_cannot_start.stream.jsonl`) through a
  real spawn. The two new synthetic positives are labelled as such and only pin forms the
  brief's grammar allows. Retry rows assert how many attempts the stand-in served (1, 2 or
  3), so a retry that never happened can't pass. The new not-refusal rows carry the exact
  text the removed rules would match: the observed refusal line after a Bash result, a
  mid-line quote with no Bash result, and a helper line ending a longer result. Base's
  plan-review site over-matched all of them (red leg above), so the fault is present in
  those fixtures, not curated out.

## Alternatives considered / ruled out

- **Only the adversary's three rows.** That closes M1a, M2a and M4a. It leaves M2b and M2c
  (half of the any-Bash rule), M1d, M4c-e, M5 and M6d open. Each of those is a rule the
  brief states or an evidence line `main` produced. The extra cost is 3 more rows, a
  one-line evidence-string change and one extra field in the criterion (5) snapshot. Class
  runtime went from 2.5 s to 3.8 s.
- **One test method per rule** instead of rows. Rejected: the brief names one test with a
  `not_refusals` table. Rows run every rule at all three sites through the existing
  `_assert_*` loops. Separate methods would re-implement that site loop per rule (about 6
  lines × 7 rules) for no extra coverage.
- **A synthetic `result` event for the any-Bash rows** instead of the observed refused
  event. Rejected: reusing the observed bytes shows that the same evidence that IS a
  refusal at `:1392-1393` ("refused, the result's errors only") is not one once a Bash
  result came before it, and only the any-Bash rule makes that difference. The fixture's
  `num_turns: 0` is inconsistent with a prior Bash call. That is the point: the CLI cannot
  emit this after a tool call, so any such output is not a startup refusal.
- From v1, still ruled out: copying the closure into each Check site (the plan site would
  keep the loose rules, and three copies can drift); an `on_attempt=` kwarg threaded
  through three call sites (the brief names `reset()` on the `on_event` hook); gating the
  Check-site account on `family == "claude"` (the plan site never did). Risk of that last
  one, for the human: a codex Check leaf never matches the probe (different event
  `type`s), so only the refusal regex can fire for it, and only on a line that opens with
  the claude CLI's exact phrases.

## Residual risks (not defects, within the brief's rules)

- A failed run with no Bash result whose `result` text OPENS with the refusal phrase still
  counts as a refusal. The code reviewer noted this. The brief's rule ("the phrase must
  OPEN a line") allows it; it needs a leaf that never ran Bash to start its closing message
  with the vendor's exact words.
- The whole-result rule rests on one observed fixture (claude-code 2.1.277). A future CLI
  that adds a second line after the helper line would fall back to `human-empty`, never to
  a wrong `sandbox-empty`.

## Deferred findings (held for the human, not build work)

Per the carry-forward, 8 round-1 findings sit in `deferred-findings.json` and were not
addressed here. One is about this patch's behaviour rather than the brief: the Check-site
`sandbox-empty` prose says the harness seeded a fail-closed sandbox (`leaves.py:3491-3499`;
`assemble.py:191`). At the Check sites, `_seed_sandbox_settings` writes
`enabled`/`failIfUnavailable` only when `[leaves.sandbox] unsandboxed_commands` is set
(`leaves.py:3179-3194`, default empty `config.py:233`). So with an ambient
`sandbox.enabled: true` from the operator's own settings, the class is right but the
wording claims a seed that did not happen. The brief leaves seeding to #935/#936, so I did
not change that prose.

## Commit-readiness and housekeeping

- The target has no pre-commit config, no installed git hooks (`.git/hooks` holds only
  `*.sample`; no `core.hooksPath`) and no formatter or linter config (no
  `pyproject.toml`, `setup.cfg`, `tox.ini`, `.flake8` or ruff file). CONTRIBUTING.md asks
  only for a DCO sign-off, which publish adds. `git diff --check` is clean. No added line is
  over 96 columns, matching the file's habit.
- The mutation sweeps ran in memory (no scratch files). The only files I wrote are inside
  the worktree (the three patched files) and in this bundle (`patch.diff`,
  `test_driver_slice.py`, `build-notes.md`). The C4 run left the worktree byte-identical
  to `patch.diff`.
- `test_driver_slice.py` in this bundle is a copy of the patched test file. The copy inside
  `patch.diff` is the authoritative one.
