# Advisory code review — issue #934

Lens: bugs this patch adds, plus reuse and simplification. I found no correctness bug in the diff and nothing that needs a human. The gates agree: C4 shows the new tests red before the fix and green after (`gate-logs/C4-verify.log`, 34 failures pre-fix), and T3 runs the full driver suite green (`gate-logs/T3-suite.log`, 2958 tests OK), so the plan-review site's existing #526 tests in `tests/test_plan_advisory.py` still pass.

What I checked, all of it fine:

- `template/src/pdca_harness/leaves.py:767-770`: the per-attempt `reset()` runs before every attempt, including the first. When `on_event` is absent, `getattr(None, "reset", None)` safely gives `None`. The only other retry caller, Do (`leaves.py:2557`), passes no `on_event`, so its behaviour does not change. The harvest's `explain` runs after the loop (`leaves.py:926-937`), so the probe it reads holds the final attempt's events only. That is what the brief asks for.
- `leaves.py:4208-4228`: the order is dead-Bash first, then the turn guard, then the refusal regex. This matches the brief: dead Bash wins whatever the exit code, and a failed run with any `assistant` event is never read as a refusal. The turn guard also closes the round-2 hole (a leaf's own `result` text that opens with the refusal phrase). The test rows at `tests/test_driver_slice.py:542-545` pin that case for both a Read-only run and a text-only run.
- `leaves.py:4102-4103` / `:4174`: `group(1)` drops the `Exit code N` line from the quoted evidence. `\A…\n?\Z` used with `.search` matches the whole-result rule exactly. `_tool_result_text` (`leaves.py:4099-4106`) joins list-shaped content with `\n`, so the regex still sees the same shape.
- The plan-review site (`leaves.py:4278-4299`) now shares the one account, and its post-harvest `_note_bash_unavailable` reads the reset probe, so it too sees the final attempt only. That is consistent.
- Tests: every leg runs the real site entry point with a stand-in CLI. Each defence (turn rule, line anchor, start and end anchors of the whole-result shape, `Exit code` line present or absent, `bwrap:` vs `apply-seccomp:`) has a row that only it decides. That answers the round-1 finding. The criterion-5 test (`tests/test_driver_slice.py:600-624`) mocks `_invoke` and checks that the probe is empty at the start of each of the three attempts.

Minor notes. None of these blocks anything, and none needs a human:

- `leaves.py:4221` (low): the turn guard only works for claude-shaped streams. A codex Check reviewer or advisory leaf never emits `type: "assistant"`, so `bash.turns` stays 0, and every failed codex run goes on to the refusal regex over its stderr tail. On `main` the Check sites never read that regex for any family. The risk is small, because the anchor demands the phrase open a line and codex has no `_terminal_error` report (`progress.py:663-664`), so only codex's own stderr is read. Still, the "never on the leaf's own words" protection does not hold for non-claude families. If someone wants it tight, they could skip the refusal read when `families.resolve(leaf.family).stream_format != "claude-stream-json"`. I am noting this, not routing it back to Do: the brief scopes the defect to claude leaves.
- `leaves.py:4211-4217` (simplification): the two `dead` branches build almost the same message, and only the opening clause differs (`empty_reason` vs "the leaf failed"). One branch with a chosen prefix would remove the duplicated sentence. Cosmetic.
- `leaves.py:767` (style): the reset is duck-typed (any `on_event` with a `reset` attribute gets it called). Today only `_BashSandboxProbe` is passed, so this is correct. The comment at `:764-766` says what the hook is for.

<!-- pdca:leaf-complete -->
