# Build notes — issue 934, iteration 3 (check-sites-file-vendor-sandbox-refusal-as-sandbox-empty)

Target: `eduralph/pdca-harness @ main`, worktree base `a36826c` (the wave's integration tip,
`pdca-integration/main-r940f92e39f76`). Line numbers are on the PATCHED tree in
`$PDCA_WORKTREE` unless marked "base".

This iteration starts from the round-2 patch (`iteration-v2/patch.diff`, applied cleanly to
the same base) and changes only what the round-2 finding needs, plus the tests for it.

## What the carry-forward asked, and what changed

The round-2 adversary found a misfiling the patch introduced at the two Check sites: a
failed leaf that made **no Bash call** was filed `sandbox-empty` when its **own closing
text** opened with the refusal phrase. Their repro: a `Read` call and its result, then
`{"type":"result","subtype":"success","is_error":true,"result":"Sandbox required but
unavailable: is how the fixture reads; the patch handles it."}`, exit 1.

Why it happened: on a failed run, `err.output` ends with the stream report on its own line
(`progress.py:401-402`). That line is the `result` event's `errors` entry when there is one,
but otherwise the `result` string (`progress._claude_result_texts`, `progress.py:738-750`),
and the leaf writes that string. So the line anchor only checked how the leaf chose to start
its message. The round-2 guard skipped the refusal read only when a **Bash** result existed.

I reproduced it before changing production code: the two new rows below failed on the
round-2 code at all three sites (`'sandbox-empty' != 'human-empty'`, 6 subtests), plus the
criterion (5) test once it also checks `turns`.

### The production change (`template/src/pdca_harness/leaves.py`)

- `_BashSandboxProbe` now also counts `turns`: every `assistant` event in the attempt's
  stream (`:4132`, counted at `:4148-4149`, documented at `:4120-4125`). That covers the
  model's replies, every tool call (each rides in an `assistant` event), and any API error
  the CLI reports in place of a reply. `reset()` zeroes it with the rest (`:4143`).
- `_sandbox_account`, failed-run branch: the round-2 test `if bash.ran or bash.errors`
  becomes `if bash.turns` (`:4218-4222`). The order is unchanged: dead Bash first (`:4215`),
  then this, then the refusal read.
- Comments brought in line: the `_SANDBOX_REFUSAL_RE` comment now says the report line can be
  the leaf's own text, so the anchor alone cannot tell whose line it is (`:4076-4084`; the
  adversary pointed out the old wording left out `result`). The `_sandbox_account` docstring
  bullet now states the turn rule and why (`:4199-4204`).

Why "any turn" is the right rule: the observed refusal happens before the CLI asks the model
anything. The fixture is one `result` event with `num_turns: 0` and no `assistant` event
(`template/tests/fixtures/claude_sandbox_refused.stream.jsonl`; README `:315-319`: "Exit 1
before any API call"). The `❌ Sandbox Error:` form is also a startup message. So a run with
a turn was not refused, and once there was a turn the report line can hold leaf text. With no
turn there is no leaf text to read. This is the brief's own reason ("a CLI that refused to
start made no tool call", Scope) applied to every turn, not just Bash ones. The v2 code
reviewer had flagged the same gap from the other side: a Bash `tool_use` with no result yet
(leaf killed mid-call) still reached the refusal read. It no longer does.

The brief's rule "return `None` when any Bash tool result exists (`bash.ran or bash.errors`)"
still holds. It is now a special case of the turn rule, not a separate test: the probe counts
a Bash result only when it already saw that call's `tool_use` id (`:4155-4163`), and a
`tool_use` only arrives inside an `assistant` event in the same attempt. I did not keep both
tests. See "Alternatives" for why.

### Test changes (`template/tests/test_driver_slice.py`, class `CheckLeafSandboxRefusal` `:1242`)

`_not_refusals` (`:1417`):
- New: `a Read, no Bash call, then a result opening with the phrase (turn rule only)`
  (`:1479`). The adversary's repro, byte for byte (`own_words` `:1445`).
- New: `text only, no tool call, then a result opening with the phrase (turn rule only)`
  (`:1481`). An `assistant` text event whose text is the same `result` string, as the CLI
  writes it. This pins "any `assistant` event", not just "any tool call".
- New: `no turn, a result quoting the refusal mid-line (line anchor only; synthetic)`
  (`:1483`). Once the turn rule existed, the round-2 "line anchor only" row (a Read, then a
  mid-line quote) was decided by two rules again. This row has no `assistant` event, so only
  the anchor can file it correctly. Synthetic, labelled as such: a real `result` string with
  no turn would be empty.
- Removed: `no Bash call, a Read, then a result quoting the refusal (line anchor only)`. Its
  label became false, and the two rows above split what it tested.
- Relabelled: the two `(a)`/`(b)` "…then the CLI's own refusal" rows now say "(turn rule
  only)" (`:1473`, `:1477`). Each still pins one half of the old `ran`/`errors` test.
- The docstring (`:1418-1430`) lists which row isolates which rule.

`_refusals` (`:1370`):
- New: `retried: an earlier attempt took turns, the final one was refused` (`:1411`).
  Attempt 1 runs Bash and dies of an overload (transient, retried); attempt 2 is the observed
  refusal on both channels. Without the per-attempt reset of `turns`, attempt 1's turns would
  hide attempt 2's refusal. It pins the reset at site level for the field this round adds.

Criterion (5) test (`:1537`): the per-attempt snapshot now includes `turns` (`:1545`), and the
end state must be the last attempt's alone: one turn, one dead call (`:1560`). It reads
`turns` through `getattr(..., None)` so the red leg fails on the assertion, not on an
`AttributeError` swallowed by the retry loop.

Class docstring (`:1243-1251`): "a synthetic stream where the brief names one" became "events
built inline in the CLI's own shapes where no observed bytes exist". Some synthetic rows are
not named in the brief, so the old wording was not accurate.

### Fixture README (`template/tests/fixtures/README.md:334-343`)

One sentence replaced: "A failed run that got any Bash result is never read as a refusal"
became the turn rule and its reason. No fixture file was added; every new row is built inline.

## Red→green evidence

C4, the project's own gate, on the final `patch.diff` (run from the instance root as
`PDCA_BUNDLE=… PDCA_WORKTREE=… ./engine/scripts/run-verify.sh`):

- Green leg: `Ran 87 tests … OK`.
- Red leg (production hunks of `leaves.py` reverted; tests and README kept):
  `Ran 87 tests … FAILED (failures=34)`, 0 errors, so the module imports fine on base.
- `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`, exit 0.
- Afterwards the worktree diff was byte-identical to `patch.diff` (`cmp`).

The 34 red-leg failures:
- 20 = all 10 refusal rows × the 2 Check sites: `'human-empty' != 'sandbox-empty'` (14) and
  `'infra-empty' != 'sandbox-empty'` (6, the three stderr-only rows `main` files transient).
  This is the defect in the brief.
- 1 = the criterion (5) test: `[(None, 0, [], set()), (None, 0, ['Exit code 1\nbwrap:
  attempt 0'], {'t0'}), …]`, state piling up across attempts.
- 2 = plan-review refusal rows `main` gets wrong: dead Bash with exit 1, and the retried
  ran→dead row.
- 11 = plan-review not-refusal rows `main` over-matches (`'sandbox-empty' != 'human-empty'`):
  (a), (a) own-refusal, (b), (b) own-refusal, the Read row, the text-only row, the no-turn
  mid-line row, (c) exit 0, (c) opens-with, (c) ends-with, (d) dead→no call. Criterion (4)
  asks for this tightening at the plan-review site.
- Green on base, as the falsifiability note requires: all 15 not-refusal rows at both Check
  sites. (`main` has no account at the Check sites, so each of these is `human-empty` there.)

Other runs on the patched tree:
- Full offline driver suite (`cd template && PYTHONPATH=src python3 -m unittest discover -s
  tests`, the runner `docs/INTEGRATION.md` §3 names, under `timeout`): `Ran 2958 tests in
  164.369s, OK (skipped=2)`. This ran before the last edit, which only rewords the class
  docstring.
- On the final tree: `test_driver_slice`, `test_plan_advisory` (its #526 tests `:257`,
  `:279`, `:291`, `:309` included), `test_attempt_harvest`, `test_attempt_ownership`,
  `test_build_error_log`, `test_builder_retry`, `test_leaf_memory_log`,
  `test_leaf_resilience`, `test_reviewer_target_git`, `test_terminal_error_classification`,
  `test_terminal_error_retention`: `Ran 302 tests … OK`.
- Not run by me: the root `tests/` suites (template render + copier update) and the T2 docs
  gate. T2 reads only `docs/**/*.md` and the vendored spec, never
  `template/tests/fixtures/README.md`. The T3 and T2 gates run both.

## Mutation sweep (each rule removed alone, final tree)

Each mutant edits the `leaves.py` source in memory, loads it in a fresh interpreter as
`pdca_harness.leaves`, and runs `CheckLeafSandboxRefusal`. No files were written. 34 mutants;
33 caught. Caught means at least one subtest fails; the row named is one that catches it.

| Mutant | Result | A row that catches it |
|---|---|---|
| M1a refusal regex back to `main`'s unanchored form | caught (3) | no turn, mid-line quote |
| M1b drop `Error: ` | caught (9) | refused, both channels / stderr only |
| M1c drop `❌ ` | caught (3) | the `❌ Sandbox Error` row |
| M1d drop leading whitespace | caught (3) | refused, on an indented line |
| M1e drop `re.MULTILINE` | caught (12) | refused, both channels / stderr only / errors only |
| M2a delete the turn rule | caught (12) | (a)/(b) "…then the CLI's own refusal" |
| M2b turn rule → round 2's `bash.ran or bash.errors` | caught (6) | the Read row, the text-only row |
| M2c turn rule → `bash.ran` only | caught (9) | (b) own refusal, the Read row |
| M2d turn rule → `bash.errors` only | caught (9) | (a) own refusal, the Read row |
| M2e count only `assistant` events that hold a `tool_use` | caught (3) | the text-only row |
| M2f turn rule → "any Bash call seen" | caught (6) | the Read row, the text-only row |
| M3 turn rule before the dead-Bash check | caught (3) | dead Bash, CLI exits 1 |
| M4a–M4f whole-result helper rule (`\A`, `\Z`, optional `Exit code`, optional newline, `bwrap`, back to `main`) | each caught (3–12) | the (c) rows, the bare-`bwrap:` row |
| M5 evidence `group(0)` | caught (9) | the dead-Bash rows (exact quoted line) |
| M6a no reset call / M6f reset once before the loop | caught (10) | the two "retried" refusal rows |
| M6b reset keeps the call ids | caught (1) | criterion (5) test only |
| M6c / M6d / M6e reset keeps `ran` / `errors` / `turns` | caught (3 / 4 / 4) | retried rows, criterion (5) |
| M7a–M7e drop `on_event=bash` or `explain=` at a site | each caught (8–10) | that site's refusal / dead rows |
| M8 / M9 drop either dead-Bash branch | caught (9 / 3) | dead Bash, exit 0 / exit 1 |
| M10 drop the `startup` gate | **survives** | none possible, see below |

M10 cannot be caught. `_failure_class` returns `startup` only for an `OSError`
(`leaves.py:3417-3418`), and an `OSError` has no `output`, so the refusal read gets `""` with
or without the gate. The gate is unchanged from `main`'s plan-review closure (base
`:4186-4187`). M6b is caught only by the criterion (5) unit test. A stale call id can only
matter if a later attempt returns a result for an earlier attempt's call id, and ids are
unique per call, so no site-level row can show it.

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes.** The C4 gate reverted the production hunks and re-ran the module:
  34 assertion failures, 0 import errors (breakdown above). For this round's change
  specifically, the two new turn-rule rows failed on the round-2 code at all three sites
  before I touched production, and every rule this round adds or keeps fails a row when
  removed alone (sweep above).
- **(b) Production path? Yes.** The rows call the real `_run_review_sandboxed`,
  `_run_advisory_sandboxed` and `_run_plan_advisory_sandboxed` (`test_driver_slice.py:1334`,
  `_run_site`). That runs the real spawn, stream drain (`progress.run_with_heartbeat`, which
  calls the probe as `on_event`), the transient/substantive verdict, the retry loop, the
  harvest, `_sandbox_account` and the placeholder writers. Only two things are replaced: the
  `claude` binary, by a Python stand-in that replays bytes per attempt, and
  `leaves.time.sleep` (backoff only). The criterion (5) test replaces `_invoke` itself,
  because the brief asks for a unit test on `_invoke_leaf_resilient`; the probe and the
  retry loop there are production code.
- **(c) Fixture includes the fault? Yes.** The new not-refusal rows carry exactly the text
  the old rules misread: the adversary's own bytes (a Read, then a `result` that opens with
  the refusal phrase), the same text after a text-only turn, and a mid-line quote with no
  turn. The round-2 code filed the first two `sandbox-empty`, and `main`'s plan-review site
  filed all three that way (red leg above), so the fault is in the fixtures, not curated
  out. The positive rows still replay the observed vendor bytes
  (`claude_sandbox_refused.*`, `claude_sandbox_cannot_start.stream.jsonl`) through a real
  spawn, and retried rows assert how many attempts the stand-in served (1, 2 or 3).

## Alternatives considered

- **Keep `bash.ran or bash.errors` and add `or bash.turns`.** Same line count. Rejected
  because the first half can never decide anything: every counted Bash result implies a turn
  (see above). A mutation sweep shows it as a surviving mutant, which is the exact shape the
  round-1 finding asked me to remove ("a defence no test can isolate"). One test, documented
  as covering both, is clearer.
- **Read the refusal only from vendor-written channels instead** (stderr before the report
  banner, plus a `result` event's `errors` list captured by the probe, never its `result`
  string). Sketch, about 12 lines:
  ```python
  # probe.__call__:
  if ev.get("type") == "result" and isinstance(ev.get("errors"), list):
      self.cli_errors = [e for e in ev["errors"] if isinstance(e, str)]
  # account:
  stderr = (getattr(err, "output", "") or "").split(progress._TERMINAL_REPORT_HEADER, 1)[0]
  refusal = _sandbox_refusal("\n".join([stderr, *bash.cli_errors]))
  ```
  plus a reset line and docs. Not much bigger, and it also removes the cause. Rejected for
  two reasons. It makes `leaves.py` parse `progress.py`'s output layout by its banner string,
  a second reader of a format one module owns. And its extra precision only helps a run that
  took a turn AND carries a genuine refusal, which the CLI does not produce (the refusal
  comes before any turn). The brief also expects the stream refusal to be read as it reaches
  `err.output` through #506's report (Success criterion (1)), which the turn rule keeps.
- **Gate the Check-site account on `family == "claude"`.** Still ruled out, as in round 2:
  the plan-review site never did, and the brief does not ask for it. See residual risks.
- From earlier rounds, still ruled out: copying the closure into each Check site; an
  `on_attempt=` keyword threaded through three call sites (the brief names `reset()` on the
  `on_event` hook).

## Residual risks (not defects, within the brief's rules)

- **Non-claude families.** A codex or other stream's events never have `type: "assistant"`,
  so `turns` stays 0 and only the line anchor stands between a failed run and
  `sandbox-empty`. For codex, `err.output` is only its stderr tail (progress keeps no report
  line for non-claude formats, `progress.py:663-664`), and the round-2 adversary found no
  concrete misfiling. A stream-less family whose CLI prints the model's text to stderr, with
  a line that opens with the claude CLI's exact phrase, would still be misfiled. Same as
  `main` at the plan-review site.
- **A future CLI that refuses after a turn.** If a later claude CLI checked the sandbox
  lazily and refused mid-session, the turn rule would file that run under its generic class
  (`human-empty` / `infra-empty`), never under a wrong `sandbox-empty`. The observed CLI
  (2.1.277) refuses before any API call.
- **The whole-result helper rule rests on one observed fixture** (claude-code 2.1.277). A
  future CLI that adds a second line after the helper line would fall back to `human-empty`,
  never to a wrong `sandbox-empty`. Unchanged from round 2.

## Deferred findings (held for the human, not build work)

Per the carry-forward, the findings in `deferred-findings.json` were not addressed here. One
is about this patch's behaviour, not the brief: at the Check sites the `sandbox-empty` prose
says the harness seeded a fail-closed sandbox (`leaves.py:3491-3499`, base `:3480-3488`;
`assemble.py:191-192`),
but `_seed_sandbox_settings` writes `enabled` / `failIfUnavailable` there only when
`[leaves.sandbox] unsandboxed_commands` is set (default empty). The class is right; the
wording can claim a seed that did not happen. Seeding is #935/#936's scope, so I left it.

## Commit-readiness and housekeeping

- The target has no pre-commit config, no installed git hooks (`.git/hooks` holds only
  `*.sample`; no `core.hooksPath`), and no formatter or linter config (no `pyproject.toml`,
  `setup.cfg`, `tox.ini`, `.flake8` or ruff file at the root or in `template/`). CI has no
  lint step. CONTRIBUTING.md asks only for a DCO sign-off, which publish adds.
  `git diff --check` is clean. No added line is over 96 columns, matching the file's habit.
- Files I wrote: the three patched files in the worktree; `patch.diff`,
  `test_driver_slice.py` (a copy of the patched test; the copy in `patch.diff` is the one
  that counts) and this file in the bundle. One slip: I redirected one C4 run's log to
  `/tmp/claude-1000/c4-934-v3.log`, the tool's own session temp directory, which is outside
  the two roots I was given. I did not delete it (cleanup is the harness's). The final C4
  run printed straight to the console instead.
- The mutation sweep ran in memory through `python3 -` with a heredoc, writing no files.
