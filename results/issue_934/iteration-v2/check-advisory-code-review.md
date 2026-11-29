# Advisory code review — issue #934

No correctness bug found in this diff, and nothing needs a human decision. The gate logs agree: C4 is red without the fix (30 failures across the new class, `gate-logs/C4-verify.log`) and green with it, and T3 is green. Below are small notes, none blocking.

## Correctness

- `template/src/pdca_harness/leaves.py:767-770` — the reset runs before every attempt, including the first. It uses duck typing (`getattr(on_event, "reset")`), so a plain function or lambda hook is left alone. No current caller passes a hook with an unrelated `reset`, and each site makes its own probe (`:3352`, `:3756`, `:4257`), so parallel advisory leaves share no state. Checked, no bug.
- `template/src/pdca_harness/leaves.py:4102-4103` + `progress.py:402` — I checked the "stream only" refusal channel. `_report_line` flattens the report's whitespace into one line under `_TERMINAL_REPORT_HEADER`, so the `errors` entry opens its own line and the anchored `_SANDBOX_REFUSAL_RE` (`leaves.py:4083-4085`) still matches it. Because of that same flattening, a multi-line `result` that quotes the phrase can only match if the phrase opens the whole report. So the anchor is stricter than its comment suggests, not looser. No bug.
- `template/src/pdca_harness/leaves.py:4185-4186, 4200` — small mismatch between docstring and code. The docstring says "a run that made a tool call was not refused", but the guard checks only Bash *results* (`bash.ran or bash.errors`). A Bash `tool_use` with no result yet (the leaf was killed mid-call) still falls through to the refusal regex. This matches the brief's wording (`bash.ran or bash.errors`), and that case would also need a line that opens with the refusal phrase, so it is unlikely to matter. Either reword the docstring to "any Bash result", or also treat a seen Bash id as "not refused".
- `template/src/pdca_harness/leaves.py:4191, 4197-4199` — the dead-Bash check comes before every other failure class on the failed-run branch, as the brief asks. As a result, a run where every Bash call died at sandbox startup and the leaf *then* died of a spent usage limit, a signal or the harness timeout is now filed `sandbox-empty` instead of substantive. That is defensible (the host still has to be fixed first), but it changes the plan-review site too, and no test covers it. Recorded for the reader; not a defect.

## Reuse / simplification

- `template/src/pdca_harness/leaves.py:4193-4199` — the two dead-Bash messages differ only in their opening clause (`{empty_reason}` vs `"the leaf failed"`). One `if dead:` before the `err is None` split, choosing the prefix, would remove the near-duplicate f-string.
- `template/src/pdca_harness/leaves.py:3354-3359`, `:3757-3761`, `:4264-4269` — each site now builds a local `empty` only to pass the same string to both `_LeafHarvest(empty_reason=…)` and `_sandbox_account(…, empty)`. `_LeafHarvest` already holds `_empty_reason`, so it could pass it to `explain` and drop the second argument. This is minor, and the current form keeps `explain`'s signature unchanged, so leaving it is fine.

## Tests

- `template/tests/test_driver_slice.py:1242-1535` (new `CheckLeafSandboxRefusal`) — the tests run the real site entry points against a stand-in CLI. Each anchor or guard has a case that only it decides (the `Error: `/`❌ `/whitespace prefixes, the any-Bash-result guard, the start and end anchors, and both directions of retry ordering), which answers the iteration-1 carry-forward. The criterion (5) test (`:1514-1535`) asserts empty state at the start of each attempt and that only the last attempt's errors survive. No weak or missing assertion found.
<!-- pdca:leaf-complete -->
