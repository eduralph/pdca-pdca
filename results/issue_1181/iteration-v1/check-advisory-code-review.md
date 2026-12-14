# Advisory code review — issue 1181 (doctor-secret-guard-hints-printable-paths)

Lenses: correctness bugs the patch introduces, and reuse, simplification and efficiency. Every line cited below is on the patched target at `$PDCA_TARGET`.

## Correctness — production (`template/src/pdca_harness/doctor.py`)

No defects found.

- `template/src/pdca_harness/doctor.py:859`, `:871` and `:884`: all three hints now insert the name through the existing `_printable_path` (`:654`). That mirrors the peer call site at `:844`, so no new helper is duplicated. The function gets each value as doctor holds it:
  - `:859` gets the `str` `hooks_path`. It is not passed through `Path(...)` first, so `./hooks/` is not normalized.
  - `:871` gets the `Path` `d`.
  - `:884` gets the `str` `exe`.
- `_printable_path` cannot gain a new crash path on these inputs. Its `os.fsencode` would only raise on a lone surrogate outside U+DC80–U+DCFF, and none of these values can hold one:
  - `hooks_path` comes from a strict `text=True` decode (`:641-644`), so it holds no surrogates.
  - `recorded` is decoded with `errors="replace"` (`:880`), so it holds no surrogates.
  - `d` (`:838`) and `on_path` (from `os.environ`) only ever hold surrogateescape surrogates, which are in that range.
- The rest of each hint is unchanged: the same `WARN`, and the same sentence. The `:884` f-string was split across lines differently, but the wording is identical. The existing assertions still match, and the new tests check the full strings.
- The widened signature `Path | str` (`:654`) changes only the type hint, as the brief allows. The docstring now states that a `str` is never re-parsed as a `Path`.

## Correctness — tests (`template/tests/test_doctor.py`)

- NEEDS-HUMAN [impl] — `template/tests/test_doctor.py:1444` has a raw U+202E (RIGHT-TO-LEFT OVERRIDE) inside the string literal `"rel‮hooks"`. This is the Trojan Source pattern, the very kind of character this fix escapes.
  - It reorders how the rest of that source line displays in editors and in the GitHub diff view, which marks the file as containing bidirectional Unicode.
  - A reviewer therefore cannot read the case as written. Write it as `"rel‮hooks"`; the value under test stays the same.
  - In the same way, `:1481` has a raw U+FFFD in `"tool�"`. It is harmless but invisible, and `"tool�"` would say what it means.
  - Severity: P3, a test-readability and conformance nit. It does not change behaviour.
- The four new tests can fail, and they did fail before the fix. `gate-logs/C4-verify.log` shows 8 subtest failures with the fix reverted, including a raw `\r` and a `\udce9` reaching the hint, and a pass with the fix (C4 PASS).
- Each test also includes a case with nothing to escape (`bare.git`, `./hooks/`, `.venv`, `tool`). These pin byte-identical output, which the success criterion requires.
- Subtest isolation looks sound:
  - `test_a_symlinked_artifact_names_the_git_directory_printably` (`:1423`) builds a new `_bare` under `self.tmp.resolve()/i` for each case.
  - `_name_or_skip` (`:1414`) probes with a distinct name each time, and `skipTest` inside `subTest` skips only that case.
  - `test_a_pre_commit_on_path_in_the_clone_is_named_printably` (`:1459`) puts a new directory first on PATH for each case, so `shutil.which` finds the intended copy. The directories left from earlier cases are untracked and do not affect the result.
- The tests run in the suite CI already runs for `test_doctor`, so the rubric's "tests CI does not run" class does not apply (T3-suite: root suite OK).

## Reuse / simplification / efficiency

Nothing to raise.
- The fix reuses `_printable_path` rather than adding a second escaper.
- `_assert_printable` (`:1410`) factors out the `isprintable` and `encode("utf-8")` checks. Before, the existing peer test wrote that check inline (`:1275`), so this is a small improvement rather than a duplicate.
- Nothing runs in a hot path. The escaping happens only on a WARN return.

## Rubric classes touched

The patch does not touch any of these surfaces:
- bundle, branch, worktree or tracker state
- locks
- Markdown parsing
- workflows
- `template/` versus rendered-output parity, since the change is inside `template/` itself

So no partial-state, persistence-order or stale-state findings apply.

Aside from the P3 test-source nit above, the diff is clean on both lenses.

<!-- pdca:leaf-complete -->
