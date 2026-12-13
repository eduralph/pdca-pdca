# Build notes — issue 1149 / doctor-worktree-hookspath-v11-rule (iteration 2)

Target: eduralph/pdca-harness @ `main`, worktree HEAD `24f0f38`. Lines marked "main" are from
the unpatched file. All other lines are post-patch, in `$PDCA_WORKTREE`.

## The carry-forward, and what this attempt changes

Iteration 1 failed at C5 with one finding: v11 names the linked git directory when its value
ends in a carriage return, and when its value is not UTF-8. Doctor reported `OK` in the first
case and raised `UnicodeDecodeError` in the second.

The cause was the read itself. v1 built its reads on `_git_raw`, which runs git with
`text=True` (`template/src/pdca_harness/doctor.py:643`, main `:642`). Python's text mode does
two things to the output:
- It translates universal newlines, so `…\r\n` becomes `…\n`. After the one newline is removed,
  the CR is gone and W equals R.
- It decodes strictly as UTF-8, so a `\xff` byte raises.

The guard is a shell script, so it compares raw bytes: `get_hooks_path` keeps the `\r`
(`template/.secret-guard/activate.sh:152-155`), and `[ "$hpv" = "$hooks_path" ]` compares the
bytes (`activate.sh:198`).

This attempt reads every value the finding compares as bytes, through a new `_git_bytes`
(`doctor.py:647-651`, `capture_output=True` and no `text`). It removes exactly one trailing
`b"\n"` and nothing else (`doctor.py:733`), and compares bytes (`doctor.py:759`). The two
carry-forward cases are now named tests (`:1243`, `:1252`). A mutation run shows they bind:
I swapped `_git_bytes` for a text-mode read, which is v1's behaviour, and those exact two tests
failed. The CR test got `'OK' != 'WARN'`, and the non-UTF-8 test raised
`UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff`. With the bytes read restored, all
tests are green again.

The rest of v1's structure (enumeration, bare detection, truth table, hint) was not part of the
finding. I kept it, re-derived it from `activate.sh:186-209`, and covered more of it with tests
(below).

## Change (`template/src/pdca_harness/doctor.py`)

- `:647-651` — new `_git_bytes(repo, *args)`: returns git's stdout as bytes, or `None` on a
  non-zero exit. It is a sibling of `_git_raw` (`:641-644`, unchanged).
- `:726-733` — new `_hooks_path_at(repo, *git_dir)`, which mirrors `get_hooks_path`
  (`activate.sh:150-155`):
  - It returns `None` (unset) when `config --get` fails. Any non-zero exit counts, as at
    `activate.sh:159` and `:196`.
  - Otherwise it returns the bytes of `config --path` minus exactly one `\n`
    (`removesuffix(b"\n")`).
  - It returns `b""` when `--path` fails, the guard's `|| hpv=""` (`:197`).
- `:736-759` — new `_worktree_divergence(repo, common)`. It replaces `_worktree_overrides`
  (main `:718-731`, the v10 rule that only ran with `extensions.worktreeConfig`). It mirrors
  `activate.sh:186-209`:
  - **Reference R.** R is read at `repo` without `.strip()` (`:745`). If R is `b""` (set but
    empty, or `--path` fails), the function returns `[]` (`:746-747`). The guard dies before its
    loop in both cases (`activate.sh:161`, `:167-168`), and the row's existing empty-path WARN
    reports it (`doctor.py:838-841`).
  - **Bare detection** (`:748-750`). It reads the main worktree's record the way the guard's
    pipeline does (`tr '\000' '\n' | awk '/^$/ { exit } /^bare$/'`): NUL becomes newline, the
    record is cut at the first empty line, and it looks for a line that is exactly `bare`. It
    reads bytes, so a non-UTF-8 worktree path in the listing cannot raise. A failed
    `worktree list` counts as not bare, as the awk's `END` does, so doctor checks more, never
    less.
  - **Enumeration** (`:751-756`). The common directory is included unless the repository is
    bare. Then every entry of `<common>/worktrees` with a `gitdir` file is included.
    `iterdir()` yields every name except `.` and `..`. That is the union of the guard's
    `*`, `.[!.]*` and `..?*` globs (`activate.sh:191`). `os.path.isfile` matches `[ -f ]`: it
    follows symlinks, and any `OSError` counts as false. I used it instead of `Path.is_file()`,
    because on Python 3.12, which CI runs, `Path.is_file()` re-raises `PermissionError`. An
    unreadable `worktrees/` gives `[]`; the guard's globs match nothing there either.
  - **Comparison** (`:757-759`). R is never `b""` at that point, so the guard's three-way test
    (`activate.sh:195-201`: W unset → same iff R unset; W set → same iff R set, W non-empty and
    W == R) reduces to `W != R`, where `None` means unset. I checked every cell: if R is `None`,
    `None == None` is the only match. If R is non-empty, `None` and `b""` both differ from it,
    and a set W matches only when its bytes are equal.
- `:827-833` — the call site (main `:799-803`). It is in the same position, before the
  empty/relative checks, as Scope asks. The new hint follows the guard's refusal
  (`activate.sh:203-207`). It names each git directory and says: write `core.hooksPath`
  identically in every worktree (same absolute path, no trailing slash difference), or unset
  it everywhere, then `{again}`.
- `:628-629` — the comment that described the old scope ("Doctor does not re-implement the
  guard's rules") now names the one exception and gives the reason: the dry copy has no
  worktrees.

## Deviation from the brief: one new git helper

Scope says "`_git_raw` (`doctor.py:640-643`) is enough for this; no new git helper." That held
for the exit-status part: `None` on a non-zero exit is all the set/unset rule needs. It does
not hold for the value. The carry-forward finding points at `_git_raw`'s own line (`:643`):
text mode cannot return Git's literal bytes, and `subprocess.run(text=True)` always translates
newlines, whatever `errors=` is set to. So some bytes read is needed. These are the options,
with their costs:

| Option | Cost (concrete) | Why not |
|---|---|---|
| **Chosen:** sibling `_git_bytes` | +7 lines (`:647-651` plus 2 blank lines) | — |
| A `text: bool` keyword on `_git_raw` | 3 changed lines, but the annotated return becomes `str \| bytes \| None` for its 9 existing callers (`:664`, `:697`, `:808`, `:811`, `:814`, `:818`, `:836`, `:837`, `:875`). Each of them does `str` work on the result. Accurate typing needs two `@overload` stubs plus a `Literal` import, about +8 lines | Weakens the type of every existing caller to serve one new one |
| Inline `subprocess.run` in the finding | About the same line count, but 3 copies of `["git", "-C", str(repo), …]` plus the return-code check (the `--get` and `--path` reads, and `worktree list`) | Duplicates `_git_raw`'s body three times |

`_git_raw` and its 9 callers are unchanged.

## Tests (`template/tests/test_doctor.py`)

Every test reaches the behaviour only through `doctor.secret_guard_status` (`_status`,
`:1040-1041`). No test imports a new symbol, so the red leg is a real FAIL, not an import ERROR
or a 77 (the brief's Falsifiability). Each red test uses `_assert_names(name)` (`:1175-1182`),
which asserts four things:
- `WARN`;
- the new wording;
- `<resolved clone>/.git/worktrees/<name>` in the hint;
- that the real v11 guard, run again in the same clone, refuses and names the same git directory.

The last point comes from `_activate(refused=True)`, `:1026-1038`. That helper used to only
assert exit 0. It now takes an optional `refused` flag and returns the guard's output. Existing
callers are unaffected. This proves the invariant ("every git directory the guard names, doctor
names too") on each fixture. It also proves the fixture really contains the fault: if the
fixture did not trip v11, the test would fail even with a correct doctor.

| Brief # | Test | Line | main (red leg) | patched |
|---|---|---|---|---|
| 1 | `test_a_gitdir_include_in_a_worktree_warns` (also: checkout deleted, still named, `:1209`) | `:1204` | FAIL `'OK' != 'WARN'` | pass |
| 2 | `test_an_onbranch_include_in_a_worktree_warns` | `:1212` | FAIL `'OK' != 'WARN'` | pass |
| 3 | `test_a_dot_prefixed_worktree_git_dir_is_checked` | `:1218` | FAIL `'OK' != 'WARN'` | pass |
| 4 | `test_a_trailing_slash_difference_warns` (also: R=X/W inherits → OK; a `worktrees/stray` with no `gitdir` → OK, `:1232-1233`) | `:1228` | FAIL `'OK' != 'WARN'` | pass |
| 5 | `test_a_worktree_value_that_cannot_be_expanded_warns` | `:1237` | FAIL `'OK' != 'WARN'` | pass |
| CF | `test_a_carriage_return_ending_the_worktree_value_warns` | `:1243` | FAIL `'OK' != 'WARN'` | pass |
| CF | `test_a_worktree_value_that_is_not_utf8_warns` | `:1252` | FAIL `'OK' != 'WARN'` | pass |
| 6 | `test_a_worktree_hooks_path_override_warns` (hint updated) | `:1164` | FAIL on wording only (main still WARNs) | pass |
| 7 | `test_a_bare_repository_directory_is_never_named` | `:1260` | pass | pass |
| 8 | the rest of the file (86 tests in total) | | pass | pass |

Notes:
- **Test 6.** The brief says "green before and after (it already WARNs)" and also "update its
  asserted hint text to the new wording". Both cannot hold. On main the status is WARN, but the
  hint has the old wording, so the updated assertion fails there. I followed the explicit
  instruction to update the hint text.
- **Test 7** checks that its fixture works, which the iteration-1 advisory code review asked for:
  - git reads the included value through `bare.git`, and nothing through `bare.git/worktrees/wt`
    (`:1273-1276`);
  - the real guard still accepts the clone (`_activate()`, `:1277`);
  - doctor stays `OK`.
- **Fixture deviations.**
  - Test 3's branch is `topic`, because `.topic` is not a valid branch name. The `-topic` →
    `.topic` rename and the `.git` rewrite follow the brief, and `git status` in the worktree
    proves git still accepts it (`:1224`).
  - Test 7 uses `origin/main`, not `master`, because the suite's `_git` sets
    `init.defaultBranch=main`.
- **CR fixture** (`:1243-1250`). The include file holds `hooksPath = "<ext>\r"`, quoted so the
  CR is part of the value. Git (2.53) returns `<ext>\r\n` for it. The guard refuses this clone;
  the test asserts that through `_assert_names`.

### Mutation checks (each a temporary edit, reverted; the final tree equals `patch.diff`)

| Mutant | Caught by |
|---|---|
| `_git_bytes` decodes as text (v1's behaviour) | CR test (`'OK' != 'WARN'`), non-UTF-8 test (`UnicodeDecodeError`) |
| dot-prefixed names skipped | `test_a_dot_prefixed_worktree_git_dir_is_checked` |
| no `gitdir`-file filter | `test_a_trailing_slash_difference_warns` (stray entry → WARN instead of OK) |
| bare main worktree not skipped | `test_a_bare_repository_directory_is_never_named` |

## Runs

- **C4.** I ran the configured gate itself, `./engine/scripts/run-verify.sh` from the instance
  root, under `timeout 600`, with `PDCA_BUNDLE` pointed at my output directory (the script only
  reads `patch.diff` from there) and `PDCA_WORKTREE` set. Result:
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  - Green leg: `Ran 86 tests … OK`.
  - Red leg: `Ran 86 tests … FAILED (failures=8)`, 0 errors. Seven of the failures are
    `'OK' != 'WARN'`; the eighth is test 6 on wording.
  - The gate restored the worktree, and `git diff` still equals `patch.diff` byte for byte.
- **Every suite that imports or mocks `doctor`** (the rubric's "tests CI does not run"):
  `test_doctor`, `test_builder_dependency_halt`, `test_builder_sandbox_claude`,
  `test_dependency_guard`, `test_external_dependency_section6`, `test_handoff`,
  `test_handoff_reap`, `test_leaf_sandbox_install`, `test_plan_advisory`, `test_sizing` and
  `test_split`. Result: 597 tests, 596 pass. The one failure is environmental:
  `test_leaf_sandbox_install.DoctorNestedUserns.test_real_installed_copy_nests`
  (`template/tests/test_leaf_sandbox_install.py:1299`). In this sandbox the root-owned
  `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` reads as UID 65534 (`stat`: `65534 nobody`),
  and the leaf trust rule needs UID 0. That code is `leaves.sandbox_bin_dir`, which this patch
  does not touch. The iteration-1 review hit the same failure with and without the fix.
- **T3.** I ran `./engine/scripts/run-suite.sh` (both suites) under `timeout 1500`. Every
  failure in it comes from this sandbox, not from the patch:
  - **Driver suite.** 3,967 tests: 1 failure, 1 error, 19 skips. The failure is the `bwrap`
    cell above. The error is
    `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_gh_finds_no_login_in_the_os_keyring_either`,
    which gets `PermissionError: [Errno 1] Operation not permitted` from `socket.socket` because
    the sandbox forbids that socket. I reverted the production hunks, re-ran both tests, and
    got the same failure and the same error on the base code. Then I restored the patch, and
    `git diff` again equals `patch.diff`. Everything else passes, including all 86
    `test_doctor` tests.
  - **Root suite** (render and update-compat). 3 errors (`test_render_then_slice`,
    `test_namespaced_cli_name_reaches_every_rendered_command`, `test_update_compat`
    setUpClass). All three have the same cause: `shutil.copytree` of the working tree hits
    `Permission denied` on the sandbox's own placeholder files in the worktree (`.mcp.json`,
    `.claude/*`). I must not touch those, and they are not part of the patch. The driver runs
    T3 at Check outside this sandbox; iteration 1's run there passed the root suite (61 tests).
    Because `test_render_then_slice` runs the rendered instance's own `tests/` with a stripped
    environment (`PYTHONPATH=src`, `PATH=/usr/bin:/bin`, no `HOME`;
    `tests/test_render_and_run.py:79-87`), I ran `tests.test_doctor` from `template/` under
    `env -i PYTHONPATH=src PATH=/usr/bin:/bin`. Result: 86/86 OK.
- **Python version.** Only 3.14 is installed here. CI runs 3.12, and doctor's minimum is 3.11.
  Both changed files parse with `ast.parse(..., feature_version=(3, 11))`. The newest APIs they
  use are `bytes.removesuffix` (3.9) and `os.fsencode` on a `Path`, and no f-string nests its
  own quote type.

## Refutation (forced)

- **(a) Genuine red?** Yes. The C4 gate reverted only the production hunks (`doctor.py`) and
  re-ran the file: `FAILED (failures=8)`, and every failure was an assertion, not an error.
  Seven red tests get `('OK', '')` from `secret_guard_status`, which is the defect itself. I
  also reverted to v1's text-mode read specifically (mutation table): the two carry-forward
  tests went red again with v1's exact symptoms. With the fix, 86/86 pass.
- **(b) Production path?** Yes. Every test calls only the production
  `doctor.secret_guard_status`, imported from `pdca_harness` (`test_doctor.py:17`). Nothing is
  mocked on the path under test. The fixtures run the real `template/.secret-guard/activate.sh`
  (`GUARD_SCRIPT`, `:994`) for activation, and also as the cross-check that v11 refuses.
- **(c) Fixture includes the fault?** Yes. Each red fixture is a real linked worktree whose
  effective `core.hooksPath`, as git reads it through that worktree's own git directory,
  differs from the main checkout's. The sources are a real `includeIf "gitdir:"` /
  `"onbranch:"` include, a renamed `.topic` git directory, a trailing slash, an unexpandable
  `~nosuchuserzz/h`, a quoted trailing CR, and a `\xff` byte. `_assert_names` re-runs the real
  guard on each one and requires it to refuse and name that git directory, so no fixture can
  quietly lack the fault. Test 1 also deletes the checkout and still requires both doctor and
  the guard to name it.

## Out of scope: follow-up candidates (not fixed here; rubric: out-of-scope findings get an issue)

1. **A reference value with an embedded newline.** The guard refuses it (`activate.sh:163-166`);
   doctor does not check it. The brief excludes this explicitly.
2. **The row's later checks still read R in text mode with `.strip()`** (`doctor.py:836-837`,
   unchanged per Scope). By code reading, not run:
   - an R that ends in a quoted CR is checked as if the CR were not there;
   - an R that is not valid UTF-8 raises `UnicodeDecodeError` at `:837`. This happens only when
     no worktree diverges, because otherwise the new finding returns first. It is a
     pre-existing behaviour on main.
3. **Non-UTF-8 paths elsewhere in the row.** By code reading, not run:
   - `_repo_worktrees` (`:697`) and the `--git-common-dir` read (`:808`) decode paths as strict
     text, so on main an activated clone with a non-UTF-8 worktree or clone path already raises
     there.
   - With this patch, if such a worktree also diverges, its git-dir name reaches the hint as a
     surrogate-escaped `str`. `print` on a strict UTF-8 stdout (`doctor.py:64`) cannot encode
     that. This is the same clone that already crashes on main, so it is not a new failure for
     a clone that worked before. A shared fix would make doctor's path reads and output
     bytes-safe; that fits a follow-up better than this slice.

## Commit-readiness (target hooks)

- The target's `.pre-commit-config.yaml` has only the machine-local-file filter and gitleaks
  (two hooks). It has no formatter or linter, and CI has no type checker.
- I ran `gitleaks stdin --ignore-gitleaks-allow` with the guard's own policy
  (`<common>/secret-guard-gitleaks.toml`, the staged-blob hook's invocation) on both changed
  files and on `patch.diff`: "no leaks found" each time. Neither path matches the
  machine-local filter.
- `git diff --check` is clean, and no added line is over 100 columns.
- The change is under `template/` only. `doctor.py` and `test_doctor.py` exist only there, and
  no `pdca.toml` key, workflow or rendered doc changed, so there is no template/render pair to
  keep in step. Nothing else in the repository references `_worktree_overrides` or the old hint
  text (grepped).
- The untracked `.claude/*` and `.mcp.json` in the worktree are sandbox placeholders. They are
  not in `patch.diff` and must not be staged.
