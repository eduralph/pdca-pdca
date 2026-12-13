# Advisory code review — issue 1149 (doctor worktree core.hooksPath, v11 rule)

Lenses: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Grounded on `$PDCA_TARGET` (pre-fix base 8bf9f3a with the patch applied). Gate evidence: C4 shows 8 tests red before the fix and 86/86 green after it (`gate-logs/C4-verify.log:19-136`). T3 passes.

## Correctness: no defects found

I checked `_worktree_divergence` (`template/src/pdca_harness/doctor.py:736-759`) line by line against the guard loop at `template/.secret-guard/activate.sh:186-209`:
- **Enumeration matches the guard.** Bare detection reads only the main record, as the awk does (`doctor.py:749-750` vs `activate.sh:186-187`). `iterdir()` returns every entry except `.` and `..`, which is the same set as the three globs (`*`, `.[!.]*`, `..?*`). `os.path.isfile(a/"gitdir")` follows symlinks the same way `[ -f ]` does (`doctor.py:755-756`).
- **The comparison matches the guard.** `_hooks_path_at` (`doctor.py:726-733`) returns None when `--get` fails, b"" when `--path` fails, and otherwise the bytes minus exactly one trailing `\n`. So `!= ref` covers all four of the guard's cases (`activate.sh:195-201`), because `ref == b""` returns early at `doctor.py:745-746`. That early return matches the guard stopping at `:167-168`. Reading bytes keeps the CR and non-UTF-8 cases from the iteration-1 finding.
- **Order is kept.** The finding still comes before the empty/relative checks (`doctor.py:827-833`). Some states make the guard die before its loop (relative R, R with an embedded newline). In those states doctor can report a divergence where the guard would report something else. That is "doctor may report more, never less", as the brief allows.
- **The tests can fail.** Each new test asserts WARN, names the `worktrees/<name>` git directory, and also asserts that real activation refuses and names the same directory (`template/tests/test_doctor.py:1175-1182`). That ties doctor to the guard instead of to a copy of it.

## Findings

- NEEDS-HUMAN [impl] — `template/tests/test_doctor.py:1260-1278`: the bare-repository test covers only half of the brief's bare case. The brief's Cases list says "its own directory is never reported; its linked worktrees are compared (new test)". The test checks that `bare.git` is never named, but never adds a divergence in the `worktrees/wt` git directory to check that doctor flags it. A regression that skipped every directory when the main worktree is bare (for example, `dirs = []` covering the `entries` too) would still pass. Suggested fix: after the final OK assertion, add `includeIf "gitdir:<bare>/worktrees/wt"` with a different value and call `self._assert_names`, adjusted so it builds the path from `self.d`, which is already `bare`. This is P3 coverage; the current code is correct.
- `template/src/pdca_harness/doctor.py:647-651`: `_git_bytes` is a near-copy of `_git_raw` (`:641-644`). The only difference is `text=True` and the `env` parameter. The brief asked for no new git helper. The byte read is justified, because the carry-forward CR and non-UTF-8 cases can't survive a text-mode read. A smaller alternative is an optional `text: bool = True` keyword on `_git_raw`. Optional cleanup; it does not block.

Beyond these, the diff is clean on both lenses. There is no partial-state, lock or Markdown-parsing surface. No docs or `template/` render step refers to the old `extensions.worktreeConfig`-only doctor rule or its hint text.

<!-- pdca:leaf-complete -->
