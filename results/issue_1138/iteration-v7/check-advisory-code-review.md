# Advisory code review — issue 1138 / builder-permission-mode-auto

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Grounded on `$PDCA_TARGET` (pre-fix base `479b82f` with the patch applied). Advisory only.

**Verdict: no correctness defects on either lens. No NEEDS-HUMAN items.**

## Checked and found sound

- `template/src/pdca_harness/leaves.py:5479`: the only production change adds `"auto"` to a frozenset. The screen loop at `leaves.py:5581-5585` still compares every `--permission-mode` value exactly (`_option_values`), so `Auto`, `AUTO`, `autopilot` and `auto` alongside `bypassPermissions` (in either order) still refuse. The refusal line prints the sorted set, so it now lists `auto` without any wording change. It still fails closed.
- `template/tests/test_builder_sandbox_claude.py:1673-1709`: the new cells use only existing helpers (`_launched`, `_route`, `TEMPLATE_ARGV`, `UNCONFINED`), so the C4 red leg loads and then fails on assertions. `gate-logs/C4-verify.log:19-194` shows all 10 new cells red without the fix and green with it. `_assert_launched_seeded` checks that the launched argv equals the routed argv, so the variant and rung cells prove the routed leaf ran rather than `[leaves.builder]`. `:1706` resets `builder_variants` and `builder_escalation` before each `_route`, so no subtest carries the previous one's config. Every refused case (`:1613-1620`) gets a fresh `_bundle()`.
- `test_builder_sandbox_claude.py:2049-2075` (criterion d): the section is split exactly as at `:1986`. The heading must appear as its own line (`\n####…\n`) and exactly once, so the split is not a substring match (rubric: hand-written Markdown parsing). The accepted-mode phrase is checked only before the heading, and the subsection strings only after it.
- The docs 04 recipe (`docs/04-do.md:1202-1325`) matches the source on every point it relies on:
  - `Config.load()` and `cfg.bundle()`: `config.py:596`, `:542`.
  - `driver.advance(d, cfg)` does one beat, while `run_issue` loops: `driver.py:38`, `:197-199`.
  - The missing-`patch.diff` line names the output dir: `leaves.py:4317`.
  - The `.pdca-do` and `.pdca-wt` names: `leaves.py:3288`, `worktree.py:783`.
  - An instance's absolute `Edit(//…)` deny rule and its `Bash(...)` ask rule reach the seed unchanged: `leaves.py:5937-5942`, `_anchored_rule` at `:5831` and `:5828`, merged at `:6206-6210`.
  - The `blockWritesOutsideWorkingDirectories` setting: `leaves.py:6211`.
  - The transcript folder naming: `leaves.py:8227-8236`.
- Gates: T2 docs and host-CI docs are clean, so the new `#checking-a-permission-mode-by-hand` anchor resolves. T3 is green (`gate-logs/T3-suite.log`: 3913 tests OK).

## Minor notes (P3, not NEEDS-HUMAN)

- `template/tests/test_builder_sandbox_claude.py:2069-2075`: the second `assertIn` loop pins exact prose phrases such as `"holds on either the deny rules' words or the block's"` and `"only the sandbox can refuse it"`. These go beyond criterion (d) and guard the round-5 and round-6 doc fixes. That is a deliberate choice, but it makes the test brittle: rewording that sentence in docs 04 fails the test even if the meaning stays the same. You could keep only the identifier-like tokens (`` `_BUILDER_PERMISSION_MODES` ``, `driver.advance(`, `` `permissions.blockWritesOutsideWorkingDirectories` ``, `print(open('<path>').read())`). Optional.
- `docs/04-do.md:1263-1272`: the recipe's one-liner calls `driver.advance` directly. At PLANNED that first runs `plan_policy.evaluate(..., before_do=True)` (`driver.py:51-58`), which includes the paid sizer, and a blocking reason raises `PolicyHold` as a traceback instead of starting Do. `pdca run` would be held by the same check, but `run_issue` catches the `PolicyHold` (`driver.py:200`) and reports it cleanly. Still, one sentence ("if the bundle is held before Do, clear the hold first; no builder ran") would save an operator from misreading the traceback as a probe result. Optional.
- `template/src/pdca_harness/leaves.py:5474-5478` and `docs/04-do.md:1152-1154`: both say in the past tense that `auto` "joined on the one recorded for #1138" / "was checked by hand". That only becomes true once the sign-off run is recorded. The brief prescribes this wording, and sign-off already routes a leaking or inconclusive run to `iterate-plan`, so this is not a code defect. It is listed only so the record shows the text depends on the sign-off evidence.

<!-- pdca:leaf-complete -->
