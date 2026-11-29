# Advisory code review — #934 (correctness + reuse lenses)

I found no correctness bugs that block the patch. It covers the brief's criteria (1)–(5). The gates agree: C4 is red without the fix and green with it (22 failures pre-fix), and T3 passes (2958 tests OK). Below are a few small notes. None needs a human decision.

**Correctness**

- `template/src/pdca_harness/leaves.py:767-771`: the reset is right. `reset` is looked up once, from `kw["on_event"]`, and called before every attempt, attempt 1 included (harmless there). The only stateful `on_event` in the tree is `_BashSandboxProbe` (I grepped every `on_event` use), so no other caller's behaviour changes. A side effect that helps: the plan-review site's post-harvest `_note_bash_unavailable` check (`leaves.py:4275`) now also reads only the final attempt. That matches the brief's "final attempt only" rule.
- `template/src/pdca_harness/leaves.py:4188-4207`: the order is right. On a failed run, `sandbox_start_failure()` is checked first. Then `bash.ran or bash.errors` returns `None`. Only after that is the refusal text read. That is the order the brief's scope asks for. At the plan-review site, a failed run with every Bash call dead used to return `None`; it now returns `_FAIL_SANDBOX`. That change is intended (criteria 2 and 4).
- `template/src/pdca_harness/leaves.py:4083-4085` with `progress.py:402` and `progress.py:753`: the anchored refusal regex still matches the `result` channel. That works only because `_report_line` flattens whitespace and the report is written on its own line under `_TERMINAL_REPORT_HEADER`, so the line starts with the `errors` entry. One edge is left open: a failed run that made no Bash call, has no `errors` list, and whose `result` string *starts* with the refusal phrase would still count as a refusal. That needs a leaf that never ran Bash and opens its closing message with the vendor's exact words. I judge it unlikely and within the brief's rules, so this is a note, not a finding.
- `template/tests/test_driver_slice.py:1472-1493`: the criterion (5) test is real. It mocks `_invoke`, records the probe's state when each attempt starts, and checks that all three attempts start at `(0, [])` and that only the last attempt's error is left. A broken reset would fail this test.

**Reuse / simplification**

- `template/src/pdca_harness/leaves.py:4170`: the default `empty_reason="produced no artifact"` on `_sandbox_account` is never used, because all three callers (`:3359`, `:3762`, `:4268`) pass it. Making the argument required would stop a future site from quietly getting the wrong wording. This is a small nit and does not need a round trip.
- `template/src/pdca_harness/leaves.py:4170-4209`: the plan-review closure was moved into one shared helper, not copied, as the brief asked. All three sites now build `_BashSandboxProbe()` + `_sandbox_account(bash, empty)` + `on_event=bash` the same way. I found nothing else to factor out.
- `template/tests/fixtures/README.md:336-341`: no fixture was added. The new cases use synthetic events built inside the test, and the README says so. That matches the brief's "add rows for any new fixture" rule.

<!-- pdca:leaf-complete -->
