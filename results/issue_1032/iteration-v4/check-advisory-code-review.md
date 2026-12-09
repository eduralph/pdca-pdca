# Advisory code review: correctness and reuse (issue #1032, iteration 4)

I checked these against the patched target. Points that hold up:
- the retry `.env` re-scan (`nonlocal unconfined`) does feed `_after_builder`'s one line;
- `drop_env` reaches `_invoke` through `**kw`;
- `_dotenv_sandbox_key` never raises and never blocks on a FIFO;
- the NUL / `ValueError` path is handled;
- the pin stays off when the argv has an off signal.

Nothing was found on the reuse lens beyond the note below. The findings:

- NEEDS-HUMAN [impl] — The patch handles a Windows environment, where a variable's name has no case, in only one of its three places. The `.env` scan reads keys in any case on Windows (`template/src/pdca_harness/leaves.py:6039-6047`, `_env_names_any_case`). The launch env does not:
  - the pin reads only the exact key `GEMINI_SANDBOX` (`template/src/pdca_harness/leaves.py:5972`);
  - the drop removes only the exact key `SANDBOX` (`template/src/pdca_harness/leaves.py:5975`), and `_inherited_env` compares names exactly.

  Take a Cygwin or MSYS2 Python, which the docs added in this patch say the driver supports. There `os.environ` can hold `sandbox=1` or `gemini_sandbox=false` as written. Neither key is dropped or overridden, and no line is printed. A Windows child would then see `SANDBOX` set (so no sandbox), or two spellings of `GEMINI_SANDBOX`. This is the same hole the `.env` change closed, left open for inherited env. Fix: when `_env_names_any_case()`, match the drop and the inherited read without regard to case. Add a cell alongside `test_a_dotenv_key_in_another_case_prints_the_line_where_case_does_not` that sets `PATHEXT` and a lower-case `sandbox=1` in `os.environ`, then asserts the effective env holds no key that matches `sandbox` in any case. This only matters on Windows-like hosts, so it is low severity (P3).
- `template/src/pdca_harness/families.py:429` — `--includeDirectories`, the camel-case spelling, is read in production. No test exercises it: every widening cell uses `--include-directories`. Adding one subTest row to `test_an_operator_grant_of_the_instance_root_prints_the_line` would let that spelling's handling fail if it broke. Not tagged NEEDS-HUMAN, because it is a small test gap only.
- The frozen T3 reds (`gate-logs/T3-suite.log:83`, `:2107`, `:5914`) are `test_render_then_slice` and the claude publisher-PATH check. Neither touches gemini, and both match the earlier rounds' unrelated reds, so this patch has no finding there.
<!-- pdca:leaf-complete -->
