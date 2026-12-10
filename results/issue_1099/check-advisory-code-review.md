# Advisory code review — issue #1099 (gemini `--include-directories` widening)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Grounded on `$PDCA_TARGET` (patched tree). I re-ran `tests.test_builder_sandbox_gemini_include_dirs` and `tests.test_builder_sandbox_gemini` there: 35 tests, all OK.

**Verdict: I found no correctness defect in this diff, and nothing needs a human.** The three items below are low-severity notes that don't block.

What I checked:
- **Driver-grant exemption.** The exemption goes by argv position, using `_spawn_argv_at`'s `at`, measured before the stream argv and the seed separator are added. It holds when an operator `-p x` comes before the grants, when a later operator value names `/d`, and after an operator `--` (`template/src/pdca_harness/leaves.py:232-249`, `template/src/pdca_harness/families.py:674`).
- **Lone-empty `coerceCommaSeparated` case.** It is decided over all values, the driver's included, before the driver's values are filtered out (`families.py:676-677`).
- **Quote stripping.** Quotes come off `=` values only, matching yargs-parser `eatArray`/`processValue` for array input (`families.py:670-672`).
- **Fail-closed branches.** A value that is not a string, a value starting with `-`, a Windows-like host, a relative value under `--worktree`, a path holding `%`, and a `realpath` error each add a line and never drop the value (`leaves.py:5995-6023`).
- **Env and home lookup.** `_gemini_widened` reads `os.environ` overlaid with `env` before `_gemini_sandbox_env` mutates `env`. The change only affects sandbox keys, so the `HOME`, `GEMINI_CLI_HOME` and `PATHEXT` lookups are unaffected (`leaves.py:5946-5948`, `:5985-5988`).
- **Gate failures.** The T3 failures (`gate-logs/T3-suite.log:83`, `:2106`, `:5913`) are the publisher-PATH and transient-529 cases from earlier rounds. They are not in code this diff touches.
- **Template copy of the docs.** `docs/04-do.md` has no `template/` copy, so the template-in-step rule doesn't apply.

Findings (advisory, none gating):

- `template/src/pdca_harness/families.py:674`: simplification. `at` counts from `argv[1:]` while `own` counts from the full argv, so the containment test needs `+ 1` on both ends. It is correct and the reader cells cover it. Still, two frames of reference in a security check are fragile. Converting `own` to the `words` frame once at the top of `gemini_include_dirs` (`own = range(own.start - 1, own.stop - 1)`) would remove the scattered offset. This is a nit, so no NEEDS-HUMAN tag.
- `template/tests/test_builder_sandbox_gemini_include_dirs.py:276`: weak assertion. For the `` `/` `` cell, `_named(Path("/"))` is the string `"/"` with its quotes, which would also match a line that only names some other quoted path ending in `/`. The cell still fails without the fix, because it asserts exactly one line, so it does not need to be fixed. A tighter check would assert `reaches "/",` in the line. Nit.
- `template/src/pdca_harness/families.py:665`: efficiency. `gemini_include_dirs` parses the same argv again after `gemini_argv_unconfined` has parsed it (`families.py:589`). This runs once per Do on a short argv, so the cost is negligible. Passing the `sets` through isn't worth widening the API. No action.

<!-- pdca:leaf-complete -->
