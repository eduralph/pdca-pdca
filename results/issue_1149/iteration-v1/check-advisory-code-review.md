# Advisory code review — issue 1149 (doctor: v11 worktree core.hooksPath rule)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every line cited is in the patched tree at `$PDCA_TARGET`. Gate evidence: in `gate-logs/C4-verify.log`, all six affected tests fail on the pre-fix code (the five new `includeIf` tests and the reworded `:1158` test) and pass with the fix. T3 is green.

**Correctness: no defects found.** I checked `_worktree_divergence` against the guard loop at `template/.secret-guard/activate.sh:186-209`, and each point below matches it:
- Enumeration: `template/src/pdca_harness/doctor.py:742-748`. `iterdir()` returns every entry, dot-prefixed ones included, and never `.` or `..`. That is the same set as the guard's `*`, `.[!.]*` and `..?*` globs. The `gitdir` filter (`is_file`, which follows symlinks) is the same as `[ -f ]`. A failed `worktree list` leaves the list as `[""]`, so the repository is treated as not bare, which is also what the guard's awk does.
- Bare detection: `doctor.py:742-743`. Reading the `-z` porcelain output up to the first empty field is the same as the guard's awk `/^$/ { exit }`. I confirmed the record layout with git 2.53 (`worktree <p>\0bare\0\0…`).
- Set/unset and literal comparison: `doctor.py:719-727` and `doctor.py:751-752`. The function removes exactly one trailing `\n` and treats a failed `--path` as `""`. `same = (ref_set and bool(w) and w == ref) if w_set else not ref_set` matches the guard's branches at `activate.sh:195-201` exactly.
- When R is set but empty or unreadable, the function returns early at `doctor.py:739`, and the existing empty-path WARN at `doctor.py:834-836` reports the row. The guard dies before its loop in the same cases. A relative R is not skipped, so the divergence check may report it before the relative-path check does. Doctor then says more than the guard, which the brief's invariant allows.

**Findings (advisory, none blocking):**

- `template/tests/test_doctor.py:1239-1241`: the bare-repository regression guard never checks that its fixture works. It does not assert that `git --git-dir=<bare> config --get core.hooksPath` now returns the included value. If the `gitdir:` include did not match (for example, a temp path reached through a symlink), the final `(OK, "")` assertion would pass without testing the bare-skip branch at `doctor.py:743`. The rubric requires that "a test must be able to fail". I ran the same fixture by hand with git 2.53 and the include does apply (`bare.git` reads the value; `worktrees/wt` exits 1), so the test is sound today. A one-line assertion would keep it that way. This is P3-level, so it is not tagged NEEDS-HUMAN.
- `template/tests/test_doctor.py:1204`: the dot-prefixed fixture assumes that `git worktree add <tmp>/.topic` names the git directory `-topic`. The brief verified this with git 2.53. On a git version that names it differently, `rename` raises `FileNotFoundError`, so the test errors loudly rather than passing silently. CI runs on `ubuntu-latest`, which has a recent git, so this is a note, not a defect.
- `template/src/pdca_harness/doctor.py:738` vs `doctor.py:832-833`: the row now reads `core.hooksPath` at `repo` twice: once without stripping through `_hooks_path_at`, and once more with `.strip()` for the existing checks below it. That costs two extra `git` subprocesses per doctor run, which is negligible. Reusing `_hooks_path_at` for the later reads would make the two reads agree, but the later checks still strip on purpose, and changing that is outside this slice's scope. No action needed.

Reuse: the patch builds on `_git_raw` as the brief asks and adds no new git helper. It deletes `_worktree_overrides`, and nothing else in `$PDCA_TARGET` still refers to it or to the old hint text. The template/render parity rule does not apply, because `doctor.py` exists only under `template/`.

No NEEDS-HUMAN items. On both lenses, the diff is clean apart from the minor test-hardening notes above.

<!-- pdca:leaf-complete -->
