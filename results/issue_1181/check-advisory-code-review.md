# Advisory code review - issue 1181 (doctor secret-guard hints, printable paths)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency.
Grounded on `$PDCA_TARGET` (patched tree). **No correctness defects found. There are no NEEDS-HUMAN items.**

## Correctness - clean

- `template/src/pdca_harness/doctor.py:859`: the `core.hooksPath` hint escapes the `str` `hooks_path` as it is held. It is not re-parsed through `Path(...)`, so `./hooks/` keeps its form. `os.fsencode(str)` uses surrogateescape, so a lone surrogate cannot raise here. The same sentence and status (`WARN`) are kept.
- `template/src/pdca_harness/doctor.py:871`: the symlinked-artifact hint escapes the `Path` `d`. `d` is built with `os.fsdecode` at `:840`, so a non-UTF-8 byte round-trips to `\xNN`. This is the same treatment as the peer worktree finding at `:844`.
- `template/src/pdca_harness/doctor.py:884-886`: the pre-commit hint escapes `exe` for both `on PATH` (raw `shutil.which`) and `recorded`, which is already decoded with `errors="replace"` at `:880`. U+FFFD is printable, so it is kept. Splitting the f-string so that only the parts with substitutions are f-strings does not change the output.
- `template/src/pdca_harness/doctor.py:654`: widening the type to `Path | str` changes only the type hint, which the brief allows. The function body is unchanged, and the existing caller at `:844` is unaffected.
- No raw control, bidi or non-ASCII character remains anywhere in `patch.diff`. The Trojan Source finding from iteration 1 (a raw U+202E in a test literal) is fixed: `template/tests/test_doctor.py:1448` now writes it as `\u202e`.
- The tests can fail, and they do exercise the fix. `gate-logs/C4-verify.log` shows all 8 control and non-UTF-8 subtests red on the pre-fix base: 3 `:870`, 2 `:858`, 2 `on PATH`, and 1 `recorded`. The 4 no-escape and U+FFFD cells pass on both sides, which makes them the byte-identity guards. That includes `./hooks/` at `test_doctor.py:1447`. The assertions are full-string `assertEqual`, not `assertIn`, so a wording drift would also go red.
- `template/tests/test_doctor.py:1417-1424`: `_name_or_skip` calls `skipTest` inside `subTest`. This skips only that subtest, so one refused name cannot hide the other cells. Probe directories live under `self.tmp`, which `addCleanup` removes. The leftover `.venv*` directories from earlier iterations of the on-PATH test, `:1469`, are not on PATH in later iterations, so they cannot change which `exe` is named.

## Reuse / simplification (optional, not blocking)

- `template/tests/test_doctor.py:1417-1424` (`_name_or_skip`) is a general version of the inline probe-and-skip in the existing `test_a_git_directory_name_that_is_not_utf8_is_named_printably` (`:1266-1271`). `_assert_printable` (`:1413-1415`) covers the hand-written `hint.encode("utf-8")` at `:1275`. That existing test could use both helpers. This is optional because the patch did not touch that test, and the rubric keeps out-of-scope tidying out of this PR.
- No duplicated production logic. All three call sites reuse the existing `_printable_path` helper as the brief directs, and no new escaping code was added.

<!-- pdca:leaf-complete -->
