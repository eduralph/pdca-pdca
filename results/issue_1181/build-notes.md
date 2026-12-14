# Build notes - issue 1181 / doctor-secret-guard-hints-printable-paths (iteration 2)

Target: eduralph/pdca-harness @ main, base `origin/main` bb9d9ec
(`bb9d9ecdb3455c0587c970f115e69f933bbef0bb`, the worktree HEAD). Production line numbers
below are on that base unless marked "post-patch".

## Iteration 1 carry-forward - what was wrong and how it is addressed

The finding: `template/tests/test_doctor.py:1444` (v1) held a raw U+202E RIGHT-TO-LEFT
OVERRIDE inside the literal `"rel<RLO>hooks"`. That is the Trojan Source pattern, the very
kind of character the fix escapes. The advisory review also named a raw U+FFFD in
`"tool<U+FFFD>"` (v1 `:1481`) as the same kind of nit.

Root cause, found while rebuilding: the tool layer that carries an edit into the file
decodes a backslash-u-hex sequence in the edit text as a JSON escape. I typed the
six-character ASCII escape for U+202E, and the file received the raw character. Backslash-x,
backslash-r and a doubled backslash came through literally. Only backslash-u-hex was decoded,
and it produced both raw characters again in this iteration's first draft, at the same two
places. I fixed them with a byte-level rewrite that builds the backslash from `chr(92)`, so no
backslash-u text passes through a tool parameter. I then verified the file bytes, not the
editor view:

- `git diff | grep '^+' | grep -cP '[^\x00-\x7F]'` gives 0: every added line is pure ASCII.
- `git diff | grep '^+' | grep -cP '[\x00-\x08\x0b-\x1f\x7f]'` gives 0: no raw control byte.
- Both touched files, scanned whole for a category Cf, Cs or Co character, U+FFFD, or a
  Cc other than LF and TAB: 0 in `template/src/pdca_harness/doctor.py`, 0 in
  `template/tests/test_doctor.py`.
- `grep -cP '[^\x00-\x7F]' patch.diff` gives 0.

The two test values now read, in source, as the ASCII escapes for U+202E
(`test_doctor.py:1448`, post-patch) and U+FFFD (`:1486`, post-patch). The runtime values are
unchanged from v1, so the cases test the same thing.

Process note for Act, not build work: any builder that types a backslash-u escape into a
test can reproduce this silently. A cheap guard would be a gate row that fails a patch whose
added lines carry a bidi or format character (Cf) or U+FFFD.

### A second leak of the same kind, closed while here

v1's red leg wrote raw `ESC[2K` into the C4 gate log twice
(`iteration-v1/gate-logs/C4-verify.log:66` and `:100`). `assertEqual` on two strings prints
an ndiff of the raw lines, so reading that log with `cat` in a terminal runs the
erase-line sequence. Each new cell now asserts printability (`self.assertTrue(hint.isprintable(),
repr(hint))`) *before* the exact-string comparison, and the status assertion carries
`repr(hint)` as its message. The red leg now fails first with a repr-escaped message. The
new C4 log has 0 raw control bytes (it had 2), and the green leg asserts the same two facts
as before.

I also made one small robustness change: `_name_or_skip` probes with
`mkdir(exist_ok=True)`, so a name probed twice cannot be mistaken for a refusing file system
and skipped.

## The change (production) - `template/src/pdca_harness/doctor.py`

Mirrors the peer call site `doctor.py:842-846`, which inserts its names through
`_printable_path` (`:843`).

1. `:654-658`, `_printable_path`: the type hint `Path` becomes `Path | str`, and one
   docstring sentence says a `str` is escaped as written, never re-parsed as a `Path`. The
   body (`:659-661`) is unchanged. `os.fsencode` already accepts a `str`, so the brief's
   allowed type-hint-only change is all that is needed.
2. `:858-859`, the relative or through-a-work-tree hint: `{hooks_path}` becomes
   `{_printable_path(hooks_path)}`. It takes the `str` as read at `:850`, not `hp`
   (`Path(hooks_path)`, `:855`), which would print `./hooks/` as `hooks`. The f-string is
   re-wrapped because the call adds 17 characters.
3. `:870`, the symlinked-artifact hint: `{d}` becomes `{_printable_path(d)}`, the `Path`
   built with `os.fsdecode` at `:838`.
4. `:883-884`, the pre-commit-in-a-checkout hint: `{exe}` becomes `{_printable_path(exe)}`,
   the `str` from `shutil.which` (`:875`) or the `recorded` file (`:880`). Re-wrapped onto
   three lines.

The production hunks are byte-identical to v1's (blob `dcb8c89`); C2 to C5 had passed them.
Wording check: I evaluated the old and new hint expressions from the AST, with
`_printable_path` as identity on plain values. All three sentences are SAME, so the
re-wrapping changes no text.

Invariant check (post-patch), over every interpolation in a `secret_guard_status` hint:

- `again`, `GUARD_ACTIVATE` and `which` are constants.
- `links` (`:871`) and `differ` (`:908`) are drawn from the fixed `_GUARD_ARTIFACTS` /
  `"hooks"` tuples.
- `diverging` (`:843`), `d` (`:871`), `hooks_path` (`:859`) and `exe` (`:884`) all go
  through `_printable_path`.
- The only raw value left is `dry` at `:900` (base `:898`), activation's stderr, which the
  brief puts out of scope.

Lone surrogates: `_printable_path` raises only for a surrogate outside U+DC80-U+DCFF, and
none of the three can hold one:

- `hooks_path` comes from a strict decode in `_git_raw` (`:641-644`).
- `recorded` is decoded with `errors="replace"` (`:880`).
- `d` (`:838`) and `on_path` (from `os.environ`) hold only surrogateescape surrogates.

## The test - `template/tests/test_doctor.py` (appended to `SecretGuard`, post-patch `:1408-1493`)

- `_assert_printable` (`:1413-1415`) checks that `hint.isprintable()` holds and that
  `hint.encode("utf-8")` does not raise: the criterion's two facts.
- `_name_or_skip` (`:1417-1424`) creates the name on disk or calls `skipTest`. This mirrors
  `test_a_git_directory_name_that_is_not_utf8_is_named_printably` (`:1264-1275`).
- `test_a_symlinked_artifact_names_the_git_directory_printably` (`:1426-1441`) covers
  `:870`. It builds a bare repo for each case with `_bare(self.tmp.resolve() / str(i),
  name)`, as the peer `test_the_linked_worktrees_of_a_bare_repository_are_compared`
  (`:1304-1317`) does, then turns the runner into a symlink, as
  `test_a_symlinked_artifact_warns` (`:1100-1106`) does. Cases: `bare.git` (byte-identical),
  `bare.git` + ESC `[2K` (shown escaped as `\x1b`), `bare.git` + CR (`\r`), and `bare` + byte
  0xE9 + `.git` (`\xe9`, the non-UTF-8 case).
- `test_a_relative_hooks_path_is_named_printably_and_as_written` (`:1443-1456`) covers
  `:858`. Cases: `./hooks/`, which must print as `./hooks/` (the byte-identity cell the brief
  requires; `_printable_path(hp)` would print `hooks` and fail it), `rel` + ESC `[2Khooks`,
  and `rel` + U+202E + `hooks` (a format character, shown as its escape).
- `test_a_pre_commit_on_path_in_the_clone_is_named_printably` (`:1463-1478`) covers `:883`
  for the `on PATH` source. It puts a directory first on PATH, as
  `test_a_pre_commit_inside_the_clone_is_rejected` (`:1359-1365`) does. Cases: `.venv`,
  `.venv` + ESC `[2K`, and `.venv` + byte 0xE9 (`\xe9`).
- `test_a_recorded_pre_commit_in_the_clone_is_named_printably` (`:1480-1493`) covers `:883`
  for the `recorded` source. Cases: `tool`, `tool` + ESC `[2K`, and `tool` + byte 0xE9, which
  is already U+FFFD and stays as it is.

Every cell asserts the whole hint string: the same `WARN`, the same sentence, only the name
escaped.

Mapping to the brief's Cases:

- Control or format character, escaped, in all three hints: ESC in all four tests, CR at
  `:870`, U+202E at `:858`.
- Nothing to escape, byte for byte: the first case in each test, including `./hooks/`.
- Non-UTF-8 byte at the git directory and the `on PATH` pre-commit: `\xNN`.
- Non-UTF-8 byte at `recorded`: U+FFFD, kept.
- Non-UTF-8 `core.hooksPath`: out of scope (it crashes at `:849`), not tested.

## Red -> green (the project's C4 runner)

Command, from the instance root:
`PDCA_BUNDLE=$PDCA_DO_OUTPUT PDCA_WORKTREE=$PDCA_WORKTREE timeout 1500 ./engine/scripts/run-verify.sh`.
This is the configured gate cmd (`pdca.toml` C4-verify); `$PDCA_BUNDLE` points at my output
directory, which holds `patch.diff`.

- Green leg, with the fix: `Ran 92 tests ... OK`, with no `skipped=`, so every subcase ran.
- Red leg, with only the production hunks reverted
  (`git apply -R --exclude=tests/* --exclude=template/tests/*`): `Ran 92 tests ... FAILED
  (failures=8)`. The 8 are exactly the subcases expected to leak:
  - `on PATH` with ESC, and with 0xE9 (which leaked as `\udce9`, a lone surrogate);
  - `recorded` with ESC;
  - `hooksPath` with ESC, and with U+202E;
  - git directory with ESC, with CR, and with 0xE9 (leaked as `\udce9`).
- `PDCA-EVIDENCE: C4 PASS - red without the fix, green with it`. The worktree was restored
  to base plus the full patch afterwards.
- The patch applies cleanly to a pristine `git archive` of bb9d9ec, and the result is
  byte-identical to the worktree.

## Self-refutation (forced)

- **(a) Genuine red? Yes.** The C4 runner reverted the production hunks and re-ran: 8
  failing subtests, each at `_assert_printable`, with the raw character visible in the
  repr-escaped message. The cases with nothing to escape stay green on both legs, as they
  must.
- **(b) Production path? Yes.** Every cell calls `doctor.secret_guard_status`
  (`doctor.py:816`) through `SecretGuard._status` (`test_doctor.py:1042-1043`), on real git
  clones activated by the real `template/.secret-guard/activate.sh` (`:994`, `:1026-1040`).
  Nothing in the code under test is mocked. The only patch is the PATH environment variable,
  as the peer test at `:1364` does.
- **(c) Fixture includes the fault? Yes.** The hostile names exist for real:
  - directories named with ESC, CR and byte 0xE9 are created on disk, with real bare
    repositories under them;
  - `core.hooksPath` is written through `git config` with ESC and U+202E;
  - the runner is a real symlink, the PATH entry is a real directory inside the clone, and
    the recorded file holds the raw bytes.

  No subcase was skipped on this host (ext4/tmpfs accept the names).

## Ruled out

- **`_printable_path(hp)` or `_printable_path(Path(hooks_path))`.** This normalizes
  (`Path("./hooks/")` gives `hooks`, `Path("a//b")` gives `a/b`) and breaks the brief's
  byte-identity clause. The `./hooks/` cell would catch it.
- **Escaping at the sink, `r.row(..., _printable_path(status[1]))` in `run()` (`:965`).**
  It is a one-line diff, but the hint *returned by* `secret_guard_status` stays raw. The
  invariant is a property of the returned hints, and the brief's criterion is checked on
  them. It would also escape the out-of-scope `:898` text. Rejected because it does not
  restore the invariant, not on cost.
- **Wrapping the whole function**, by renaming it `_secret_guard_status` and adding a
  4-line wrapper that applies the rule to every returned hint. About 5 lines against this
  patch's 9+/7-. It restores the property for every hint, but it also rewrites the `:898`
  dry-activation text, which the brief explicitly fences out ("activation's own stderr line,
  not a name doctor inserts"). It also applies a path escaper to prose. The brief pins the
  rule to "the original value as doctor holds it", per name, mirroring `:842-846`. Rejected
  on the brief's scope fence. If the human wants `:898` covered too, this is the cheaper
  shape for that follow-up.
- **A second escaper for `str`.** It would duplicate `_printable_path`, whose
  `os.fsencode` accepts a `str` already.

## Other suites and commit-readiness

- `./engine/scripts/run-suite.sh` (T3, the project's runner, under `timeout 3300`):
  - Offline driver suite (`template/tests`, every module that imports or mocks `doctor`:
    test_doctor, test_builder_sandbox_claude, test_leaf_sandbox_install, test_sizing,
    test_dependency_guard, test_external_dependency_section6, test_plan_advisory,
    test_split): 3973 ran; failures=1, errors=1, skipped=19. Both problems come from this
    sandbox, and both are identical on base. I re-ran the same runner with only the
    production hunks reverted (the C4 script's `git apply -R --exclude=...`, restored by a
    trap and verified byte-identical afterwards). Base gives failures=9, errors=1: the same
    two, plus exactly the 8 new red subcases. A sorted diff of the FAIL/ERROR lists differs
    by those 8 lines only.
    1. `test_leaf_workspace_admission...test_publisher_gh_finds_no_login_in_the_os_keyring_either`
       (`:1205`): the test's own fixture `_FakeSessionBus` (`:776`) cannot create an AF_UNIX
       socket here (`PermissionError: [Errno 1] Operation not permitted`). That happens
       before any production code runs, and the module does not import doctor.
    2. `test_leaf_sandbox_install.DoctorNestedUserns.test_real_installed_copy_nests`
       (`:1299`): inside this sandbox, the leaf rule does not trust the host's installed
       `/usr/local/lib/pdca-harness/sandbox-bin/bwrap`. v1's review recorded the same
       failure, identical before the fix.
  - Root template suite: 56 ran, 3 errors, all from this sandbox, not the patch.
    `test_render_and_run`, `test_render_cli_name` and `test_update_compat` copy the
    worktree's whole working tree, and `shutil.copytree` hits the sandbox's unreadable
    placeholder files (`.mcp.json`, `.claude/*`: `[Errno 13] Permission denied`) before any
    template code runs. That would happen on base too. These tests do not exercise doctor's
    hints. The driver's T3 gate re-runs them outside this sandbox at Check (v1's T3 had 61
    root tests passing).
- Target commit hooks (`.pre-commit-config.yaml`): `forbid-machine-local-files` and gitleaks
  (twice). There is no formatter or linter, and no workflow runs mypy, ruff, flake8 or black.
  - The forbid pattern matches neither touched path.
  - `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` (the staged-blob hook's
    own invocation) reports "no leaks found" on both files and on `patch.diff`. The local
    gitleaks is 8.21.2; the hook pins v8.30.1. A full `pre-commit run` was not possible
    here, because it would write its cache under `~/.cache` and build the pinned hook,
    both outside my writable roots.
- `git diff --check`: clean. The longest added line is 99 characters; base files already
  reach 105 and 111.

## For the human at sign-off

- Still deferred, as the brief says: the non-UTF-8 `core.hooksPath` crash in `_git_raw`
  (`:641-644`, read at `:849`). It is a read defect, it overlaps #1182, and it is for the
  human to file.
- The `:898` dry-activation text and the `:964` row label are unchanged, by the brief's
  scope.
- No external dependency beyond the brief's (none) was needed. The fix built and ran
  offline.
