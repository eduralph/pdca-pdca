# Adversarial review — #934 (Check sites file a vendor sandbox that could not start as `sandbox-empty`)

Verdict: one concrete failing case found (below). Every other attempt to refute the fix failed; they are listed after it.

## Refutation that landed

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:4200-4206`: a leaf that made **no Bash call** is still filed `sandbox-empty` on its **own prose**, when that prose opens with the refusal phrase. Repro, run through the real site entry points with the test class's own `_run_site` harness: a stream with one `Read` tool_use/tool_result, then `{"type":"result","subtype":"success","is_error":true,"result":"Sandbox required but unavailable: is how the fixture reads; the patch handles it."}`, rc 1 → `sandbox-empty` at review, advisory **and** plan-review. On `main` the two Check sites file this `human-empty`, so for them it is a new misfiling. Why: `progress._claude_result_texts` (`progress.py:747`) feeds the leaf-written `result` string into the report, and `_report_line` (`progress.py:762`) flattens it onto its own line under the header (`progress.py:402`). So the "must OPEN a line" anchor (`leaves.py:4083-4085`) only checks whether the `result` string *starts* with the phrase, and the leaf controls that. The comment at `leaves.py:4077-4080` says only the `errors` entry lands on that line; it leaves out `result`. The test's `_QUOTING_RESULT` (`template/tests/test_driver_slice.py:1326`) only quotes mid-sentence, so this shape is untested. It breaks the brief's invariant ("on the vendor's own evidence"). The docstring's own reasoning (`leaves.py:4185-4186`: "the CLI refuses before any turn, so a run that made a tool call was not refused") covers *any* tool call or assistant turn, but the guard at `:4200` counts only Bash results. Builder-level fix: have `_BashSandboxProbe` also record whether the attempt had any `assistant` event or any `tool_use`, and skip the refusal read when it did. The observed refusal (`tests/fixtures/claude_sandbox_refused.stream.jsonl`) has only a `result` event, so the fixtures still pass. Add the row above to `_not_refusals` (`test_driver_slice.py:1411`). Likelihood is low: it needs a non-zero exit with leaf prose as the `result`, which is the same shape the brief's case (a) and `_QUOTING_RESULT` already assume. The impact is the exact misdirection #934 exists to stop: "fix the host" on a healthy host.

## Attempts that did not refute

- **Red→green evidence holds.** I re-ran `CheckLeafSandboxRefusal` on the patched target: 3/3 pass. The red leg (`gate-logs/C4-verify.log`) has 30 failures, all `AssertionError` on `leaf_status`, none from imports: 18 Check-site refusal rows, 11 plan-review rows that `main` gets wrong, and the per-attempt reset test. No Check-site not-refusal row fails on `main`, as criterion (3) requires. `tests.test_plan_advisory` and `tests.test_attempt_harvest` stay green (56 tests).
- **Production path, not a copy.** The tests call the real `_run_review_sandboxed` / `_run_advisory_sandboxed` / `_run_plan_advisory_sandboxed` (`leaves.py:3296`, `:3721`, `:4211`). A stand-in `claude` binary replays the pinned fixture bytes, and only `leaves.time.sleep` is stubbed. The C5 row's "pass" in `check-gates.json` is vacuous ("patch adds no new test file — nothing to assert"), so the production-path claim rests on reading the tests, which I did. It does not rest on that gate.
- **Mutation testing (scratch copy): 15 mutants, all killed.** Each of these turns at least one row red:
  - dropping the any-Bash rule;
  - un-anchoring the refusal regex;
  - dropping `Error: `, `❌ ` or the leading-whitespace allowance;
  - dropping `\A`, `\Z`, the optional `Exit code` line or the optional newline from `_SANDBOX_HELPER_ERROR_RE`;
  - `group(1)`→`group(0)`;
  - removing the `reset()` call (`leaves.py:769-770`);
  - checking dead Bash *after* the any-Bash rule;
  - removing `on_event=bash` at either Check site;
  - removing `explain=` at the advisory site.

  The iteration-1 finding ("each defence untested on its own") is fixed.
- **Final-attempt-only.** `reset()` runs before every attempt (`leaves.py:767-770`), and the refusal is read from the last exception's output only, so both evidence channels judge the final attempt. I looked for a race where the previous attempt's drain thread calls `on_event` after `reset()`: `progress.py:389` joins with a 5 s timeout. I could not build a concrete case, because the stream close that follows blocks on the reader.
- **Non-claude families** now get the account at the Check sites. The probe understands only claude's stream, so for codex/gemini only the line-anchored regex stands between a failure and `sandbox-empty`. I found no concrete misfiling. `codex exec --json` puts command output inside JSON on stdout, not at line starts on stderr. As I recall, codex's own sandbox errors print as lowercase `sandbox error:` and so would not match; I did not verify that against a codex binary here.
- **Shapes the exact rules reject** fall back to today's class, never to `sandbox-empty`. All three were tested through the real sites:
  - a dead result with two trailing newlines → `human-empty`;
  - a dead call plus a permission-denied Bash result → `human-empty`;
  - an ANSI-coloured stderr refusal with no stream → `infra-empty`, retried 3×.

  That last one is a small regression at the plan site, because the old `^.*…` regex matched it. It needs both a colour-forcing env and a missing stream, though, and the observed refusal always carries the stream's `errors` entry, so I don't score it.
- **Wording, not a defect.** At the Check sites the §6 bullet still reads "re-run it" / "re-run the Check reviewer" (`template/src/pdca_harness/assemble.py:226-228`), while the sandbox block above it says a plain re-run fails the same way. The plan site swaps in "make the host able to start the sandbox" (`leaves.py:4320-4321`). The row's leaf-status label already says "fix the host, then re-run", and assemble matches the bullet strings exactly (#409), so leaving them alone is defensible.

<!-- pdca:leaf-complete -->
