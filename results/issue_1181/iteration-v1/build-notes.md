# Build notes — issue 1181 / doctor-secret-guard-hints-printable-paths

Target: eduralph/pdca-harness @ main (worktree base bb9d9ec). Line numbers below are
`origin/main` (bb9d9ec) unless marked "post-patch".

## Change (patch.diff)

`template/src/pdca_harness/doctor.py`
- `:654` `_printable_path(path: Path)` → `Path | str`. This changes only the type hint and the docstring. The body
  (`:659-661`) is unchanged, because `os.fsencode` already accepts a `str`. The docstring now
  says that a `str` is escaped as written and is never re-parsed as a `Path`.
- `:858` → `core.hooksPath ({_printable_path(hooks_path)}) …`, which escapes the `str` as held
  (`./hooks/` stays `./hooks/`; there is no `Path(hooks_path)` re-parse).
- `:870` → `… in {_printable_path(d)} is a symlink; …`, which escapes the `Path` `d` built at
  `:838` with `os.fsdecode`, so a non-UTF-8 byte comes out as `\xNN`.
- `:883` → `the pre-commit {which} ({_printable_path(exe)}) …`, which covers both the
  `on PATH` (`shutil.which`, so a surrogate-escaped bad byte comes out as `\xNN`) and the
  `recorded` value (already decoded with `errors="replace"` at `:880`, so U+FFFD is kept as
  it is).
  To stay inside the line width, the f-string at `:858-859` and `:883-884` was re-wrapped.
  The sentence text is byte-identical apart from the escaped name. The tests assert the full
  hint string, which proves this.

This mirrors the peer call site `doctor.py:843` (`map(_printable_path, diverging)`).
Nothing else changed: there is no caller or return-contract change, and the `:898` dry-activation
text and the `:964` row label are untouched, as the brief scopes.

## Test (template/tests/test_doctor.py, appended to `SecretGuard`, post-patch `:1408-1488`)

- `test_a_symlinked_artifact_names_the_git_directory_printably` (hint `:870`). It uses `_bare()`
  with the names `bare.git` (identity), `bare.git\x1b[2K`, `bare.git\r` and `bare\xe9.git`
  (non-UTF-8, skipped if the file system refuses it). Then activate, replace the runner with a
  symlink (as `test_a_symlinked_artifact_warns` does) and assert the exact hint.
- `test_a_relative_hooks_path_is_named_printably_and_as_written` (hint `:858`). It uses
  `./hooks/` (must print `./hooks/`, the byte-identity cell the brief requires), plus
  `rel\x1b[2Khooks` and `rel‮hooks` (a bidi format character).
- `test_a_pre_commit_on_path_in_the_clone_is_named_printably` (hint `:883`, `on PATH`). It uses
  `.venv` (identity), `.venv\x1b[2K` and `.venv\xe9` (shows as `\xe9`).
- `test_a_recorded_pre_commit_in_the_clone_is_named_printably` (hint `:883`, `recorded`).
  It writes `secret-guard-pre-commit` directly with `tool`, `tool\x1b[2K` and `tool\xe9`
  (shows as U+FFFD, left as it is).
Each cell asserts `status == WARN`, the full exact hint, `hint.isprintable()` and that
`hint.encode("utf-8")` does not raise.

## Red→green (project runner: `engine/scripts/run-verify.sh`, C4)

I ran it with `PDCA_BUNDLE=$PDCA_DO_OUTPUT` (it reads only `patch.diff` from there) and the
driver's `PDCA_WORKTREE`. Output:
- green leg: `Ran 92 tests … OK`
- red leg (production hunks reverted, tests kept): `FAILED (failures=8)`. These are exactly the 8
  escaping cells: git dir ESC/CR/\xe9, hooksPath ESC/U+202E, on-PATH ESC/\xe9 and
  recorded ESC. The identity cells (`bare.git`, `./hooks/`, `.venv`, `tool`) and the
  recorded-U+FFFD cell pass on both legs, which shows that byte-identity holds and that the
  re-wrap did not change the wording.
- `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. No cell was skipped (ext4/tmpfs
  accepts every name).

Other suites that import the changed code: only `tests.test_builder_sandbox_claude` references
`secret_guard_status`, and it mocks it at `:1949`. That suite passes (`Ran 105 … OK (skipped=3)`).

## Refuting my own test

- **(a) Genuine red?** Yes. The C4 red leg reverts only the `doctor.py` hunks, and the 8 escaping cells
  fail with the raw byte in the hint (for example `…/bare.git\x1b[2K is a symlink` against the expected
  `…\\x1b[2K`). This is the import-safe path: the tests use no symbol the patch adds.
- **(b) Production path?** Yes. Every cell calls `doctor.secret_guard_status(self.clone)` on a real
  git clone that was activated by the real `template/.secret-guard/activate.sh`. Nothing is mocked
  apart from PATH ordering, which is the existing fixture's approach.
- **(c) Fixture includes the fault?** Yes. The hostile name is really on disk and is really reached by doctor:
  the bare git directory is created with ESC/CR/0xE9 in its name and Git prints it back through
  `rev-parse --git-common-dir`. `core.hooksPath` is set through `git config`. The pre-commit lives
  in a real directory inside the clone that is first on PATH, and the recorded file holds the raw bytes.

## Ruled out / notes

- `Path(hooks_path)` / `Path(exe)` before escaping: ruled out by the brief, because `./hooks/` would become
  `hooks`. The identity cell guards this.
- A `str`-specific helper: not needed. `os.fsencode(str)` gives the same bytes (surrogateescape)
  as for the equivalent `Path`. This needs a type-hint change only, which the brief allows.
- A CR inside `core.hooksPath` is turned into `\n` by `_git_raw`'s text-mode read (`:643`), and
  then escaped as `\n`. That is still printable, but it is a read defect, the same family as the
  out-of-scope non-UTF-8 crash. The test uses ESC/U+202E for `:858` for this reason.
- Commit hooks: the target's `.pre-commit-config.yaml` configures only `forbid-machine-local-files`
  (which matches neither path) and gitleaks. No Python formatter is configured. `pre-commit run`
  could not fetch the gitleaks hook repo in this sandbox (proxy refused github.com). I ran the
  installed `gitleaks stdin` over the diff directly instead, and it reported "no leaks found".
  `git diff --check` is clean.
- Housekeeping: a stray copy of `test_doctor.py` sits at the root of the Do output directory (a
  `cp` slip). The real artifact is `template/tests/test_doctor.py`. The driver copies only the
  named artifacts, and I did not delete the stray copy, per the no-`rm` rule.
- Follow-up for the human (out of scope here, as the brief says): a non-UTF-8 `core.hooksPath` crashes
  `_git_raw` at `:849` (strict decode). This overlaps #1182.
