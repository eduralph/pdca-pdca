# Build notes — issue 1149 / doctor-worktree-hookspath-v11-rule

Target: eduralph/pdca-harness @ main (worktree HEAD 24f0f38). Line numbers below are post-patch
in `$PDCA_WORKTREE` unless marked "pre".

## Change

- `template/src/pdca_harness/doctor.py:719-727` — new `_hooks_path_at(repo, *git_dir)`. It
  mirrors the guard's `get_hooks_path` (`template/.secret-guard/activate.sh:150-155`):
  - "set" means `config --get` exited 0. A non-zero exit means unset (`activate.sh:159`, `:196`).
  - The value comes from `config --path` with exactly one trailing `\n` removed and nothing
    else stripped.
  - If `--path` fails, the value is `""` (the guard's `|| hpv=""`, `:197`).
  
  It is built on `_git_raw` (`:640-643`), and the git dir is passed as `git -C repo --git-dir=<a>`.
- `doctor.py:730-756` — new `_worktree_divergence(repo, common)`. It replaces
  `_worktree_overrides` (pre `:718-731`) and mirrors `activate.sh:186-209`:
  - **Main entry:** bare detection reads the first record of
    `worktree list --porcelain -z`, as the guard's awk does at `:186-187`. The common dir is
    included unless the main entry is bare.
  - **Linked entries:** `iterdir()` of `<common>/worktrees`, which includes `.x` and `..x`
    names (the guard's three globs at `:191`). An entry is kept only if `gitdir` is a file.
  - **Comparison:** the same truth table as `:195-202`.
  - **Empty reference:** if R is set but empty or unreadable, it returns `[]`. The guard dies
    before the loop then (`:163-168`), and the existing empty-path check (`doctor.py:832-834`)
    reports the row.
- `doctor.py:823-829` — the call site (pre `:799-803`). It stays in the same position, before
  the empty/relative checks. The new hint follows the guard's refusal text (`activate.sh:203-207`):
  - it names each git dir;
  - it says "write core.hooksPath identically in every worktree (same absolute path, no
    trailing slash difference), or unset it everywhere";
  - it ends with `then {again}`.
- `doctor.py:625-629` — the comment that said doctor "does not re-implement the guard's
  rules" now says it mirrors this one rule, and explains why: the dry-run copy has no worktrees.

## Tests (`template/tests/test_doctor.py`)

| Brief # | Test | Line | Pre-fix | Post-fix |
|---|---|---|---|---|
| 1 | `test_a_gitdir_include_in_a_worktree_warns` | :1187 | FAIL `'OK' != 'WARN'` | pass |
| 2 | `test_an_onbranch_include_in_a_worktree_warns` | :1194 | FAIL `'OK' != 'WARN'` | pass |
| 3 | `test_a_dot_prefixed_worktree_git_dir_is_checked` | :1200 | FAIL `'OK' != 'WARN'` | pass |
| 4 | `test_a_trailing_slash_difference_warns` | :1209 | FAIL `'OK' != 'WARN'` | pass |
| 5 | `test_a_worktree_value_that_cannot_be_expanded_warns` | :1222 | FAIL `'OK' != 'WARN'` | pass |
| 6 | `test_a_worktree_hooks_path_override_warns` | :1158 | FAIL on hint wording only | pass |
| 7 | `test_a_bare_repository_directory_is_never_named` | :1228 | pass | pass |
| 8 | rest of file (84 tests total) | | pass | pass |

Notes on the tests:
- **Test 6** still returns WARN before the fix. Its old hint text was replaced as the brief
  asks, so the new wording assertion fails on the old code. That is expected, not a
  regression.
- **Shared assertions:** every red test asserts WARN, the new wording, and
  `<resolved clone>/.git/worktrees/<name>` (`_assert_names`, :1171).
- **Test 4** also asserts OK after `worktree add` and before the include. That covers the
  "R = X, W inherits X → no finding" cell.
- **Test 7** re-runs activation after the bare-only include and asserts that it exits 0. The
  fixture therefore proves the guard accepts this clone and doctor agrees.

Fixture deviations from the brief:
- In test 3, `git worktree add <tmp>/.topic -b .topic` fails, because `.topic` is not a valid
  branch name. The branch is named `topic`, and the dir is still renamed `-topic` → `.topic`
  as the brief says.
- In test 7, the upstream default branch is `main`, not `master`, because the `_git` helper
  sets `init.defaultBranch=main`. The test therefore uses `origin/main`.

Runner: C4's command from the brief, `cd template && PYTHONPATH=src python3 -m unittest
tests.test_doctor`, wrapped in `timeout 600`. I could not use `engine/scripts/run-verify.sh`
directly because it needs `$PDCA_BUNDLE`. I also ran `tests.test_builder_sandbox_claude`, which
mocks `secret_guard_status` (189 tests, OK). No other suite references the removed
`_worktree_overrides` or the old hint text (I grepped the repo).

## Refutation (forced)

- **(a) Genuine red?** Yes. I reverted only `doctor.py` with `git checkout` and re-ran:
  `FAILED (failures=6)`. Tests 1–5 fail with `'OK' != 'WARN'`, which is the defect itself.
  Test 6 fails on the new wording. I re-applied the fix and got 84/84 OK.
- **(b) Production path?** Yes. Every test calls only `doctor.secret_guard_status` and
  imports no new helper, so the red leg is a real FAIL and not an import ERROR / 77. The
  tests activate with the real `template/.secret-guard/activate.sh`, as the fixture does.
- **(c) Fixture includes the fault?** Yes. Each red fixture is a real linked worktree whose
  effective `core.hooksPath`, read by git through that worktree's own git dir, differs. The
  sources are a real `includeIf gitdir:` / `onbranch:`, a renamed `.topic` git dir, a
  trailing-slash value, and an unexpandable `~nosuchuserzz/h`. Nothing is mocked. Test 7 uses
  a real bare clone with a real worktree.

## Ruled out

- **Reusing `_repo_worktrees` (`doctor.py:687-696`) to enumerate.** It yields checkout paths.
  The guard reads through git directories, so a moved or missing checkout whose
  `worktrees/<name>/gitdir` still exists would be missed. Enumerating `<common>/worktrees`
  matches the guard.
- **Normalising or resolving paths.** Out of scope. v11 compares literally on purpose.
- **Checking R's embedded newline.** Out of scope per the brief (a follow-up candidate).

## Commit-readiness

- The target has no formatter or linter hooks. `.pre-commit-config.yaml` contains only the
  machine-local-file filter and gitleaks.
- `gitleaks stdin` on the diff: no leaks. `git diff --check`: clean.
- No added line exceeds 100 columns.
- `template/` only. No `pdca.toml` key, workflow or rendered doc changed, so there is no
  template/render step to keep in step.
