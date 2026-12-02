# Build notes: issue 932, iteration 2 (publisher grounded on a no-remote copy)

## Build base

- Same as v1. `$PDCA_WORKTREE` HEAD is `6e3dc01`, which equals `origin/main`, and
  `$PDCA_VERIFY_BASE` is unset.
  - 931 has merged (`8d0a447`, PR #995), and so has #915 (`c6700fe`). So `main` contains
    the brief's intended base: 931's accepted patch on top of `43b112c`.
  - `publish.py` is not touched. #915's `_checkout_base` / `cut_base` hunks are already on
    `main` byte for byte (`publish.py:769-800`, called from `publish.py:262`).
- Every `path:line` below is on `6e3dc01` + this `patch.diff`.
- I started from v1's patch (`iteration-v1/patch.diff`, which applies cleanly) and
  changed only what the carry-forward names. The v1 approach itself was not rejected: the
  four findings are about how it is implemented.

## The four carried-forward findings: what changed

### 1. C5: an added or moved submodule lost its commit (`leaves.py:6704-6721`)

I reproduced it before fixing it:
- `apply --index` puts the gitlink in the index (`160000 <sha> sub`).
- `reset --intent-to-add` then rebuilds every path the base lacks as a regular-file
  entry holding the empty blob (`100644 e69de29 sub`). `git diff` shows `deleted file
  mode 100644`, and `git status` shows ` D sub`.
- A submodule the patch MOVES (S1 → S2) is worse: the reset puts it back at the base's
  S1, and the change vanishes from every view.

Fix:
- Before the reset, read every gitlink the patch staged. This uses
  `git diff-index --cached -z HEAD` (`:6715`), NUL-separated so a path is never quoted,
  keeping entries whose new mode is `160000`.
- After the reset, stage each one again with `update-index --add --cacheinfo
  160000,<sha>,<path>` (`:6720`).
- Result: `git diff HEAD` reproduces the patch exactly, `Subproject commit <sha>` lines
  included, and plain `git diff` shows no false deletion.

Why staged, not intent-to-add: intent-to-add cannot hold a gitlink. I checked: `git add
-N sub` on the empty directory adds nothing. And `git diff` of an unpopulated gitlink
always matches its index entry, so no unstaged form can show its commit.

This makes one exception to the brief's (a) wording ("every path it ADDS visible in
`git diff --stat`"):
- It still holds for every file. The existing add/rename cell asserts it, and
  `_assert_copy` still requires that nothing else is staged.
- A gitlink is the one exception: it is visible in `git diff HEAD`, `git diff --cached`
  and `git status`.
- So the prompt (`leaves.py:6894`), the wrapper (`agents/publisher.md.jinja:69-71`) and
  docs 03 (`docs/03-plan.md:532-534`) now point the leaf at `git diff HEAD`, which shows
  the whole change in every case.

### 2. A cleanup that partly failed deleted the marker (`leaves.py:6504-6580`)

v1's `shutil.rmtree(holder, ignore_errors=True)` is gone from all three places:
`_publisher_copy`'s `finally` (`:6734`), `run_publish`'s `finally` (`:6883`) and the
sweep (`sweep.py:301`). All three now call one helper.

- `_remove_publisher_copy(holder)` (`:6545`):
  - Removes every entry except the marker first, then the marker, then the directory.
    Whatever a stopped removal leaves (a failed entry, Ctrl-C, SIGKILL mid-removal) is
    still marked, or empty, so the sweep can reclaim it.
  - In `holder`'s place, a symlink or a file is unlinked and never followed.
  - Returns None when the directory is gone, else the reason.
- `_rmtree_writable` (`:6526`): plain `shutil.rmtree`. On `PermissionError` it makes what
  is left writable (`_writable`, `:6504`: `chflags 0` where there are any, then mode
  0700, which clears the Windows read-only attribute, as `tempfile` does) and removes it
  once more. A second failure is raised.
- `_unlink_writable` (`:6512`) does the same for a single file or link.
- `_discard_publisher_copy` (`:6573`) prints one stderr line when the removal fails. The
  line names the directory, the cause, and that `pdca sweep` removes the rest once this
  pid has exited.
- The sweep reports `could not remove all of … ; the next sweep tries again` instead of
  ignoring the failure.
- The P3 comment nit is fixed: the comment now says "clean and remove mode alike"
  (`sweep.py:285`).

### 3. The note now says what git said (`leaves.py:6642-6648`, `:6667-6674`)

- `rev-parse --verify --quiet` is silent for a ref that is missing. So when it fails and
  git printed something, the note is `git rev-parse: <git's line>`. Otherwise it is still
  "that ref does not resolve".
- `said()` takes git's first `fatal:`/`error:` line, else its first line, and keeps the
  note on one line.
  - It does not take the last line, as `publish.py` / `merge.py` do. For "dubious
    ownership" git's last line is its advice to run `git config --global --add
    safe.directory`, which the scrub's empty config never reads, so it would mislead.
  - The same helper now feeds every other git step's note.
- Docs residual 7 says the line quotes git (`docs/03-plan.md:605-611`).

### 4. Old git is refused before anything of the copy is built (`leaves.py:6847-6862`)

- `_publisher_git_refusal` now runs first, on `_leaf_env(merged, drop)` without
  `PDCA_TARGET`. The copy is built only once the check passes (`:6868`).
- On an old git, the driver now runs exactly one git command, `--version`. It runs no
  clone, checkout or fetch that would read the operator's `~/.gitconfig`, hooks or
  credential helper.
- The cost is that `PDCA_TARGET` becomes the one key the leaf holds that the probe was
  not asked with. 931's `test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  (`test_leaf_workspace_admission.py:1429`) now requires that key to be exactly
  `["PDCA_TARGET"]` (`:1456`), naming the copy. It used to require `[]`.
  - It is not weakened. It still fails on any other key that differs, and the
    `only_the_leaf_has` half is unchanged.
  - It now also fails if the copy is built before the check.
- Docs 03 says both things: the copy is not built on an old git (`:555-556`), and
  `$PDCA_TARGET` is the one key the probe is asked without (`:566-567`).

## Decisions and what I ruled out (with costs)

- **No `onexc`/`onerror` handler.** The adversary suggested `tempfile`'s handler. I used
  "rmtree, and on PermissionError make it writable and rmtree once more" instead.
  - The handler pattern needs a version branch: `onexc` is 3.12+, while `onerror` is all
    3.11 has and is deprecated from 3.12 with a DeprecationWarning. It also needs a guard
    against unbounded recursion: `tempfile`'s handler calls `rmtree` on the same path
    again.
  - Sketched, that is about 18 lines against these 10, with the same effect.
- **Path-based descent into the holder, not `dir_fd`.** A process the leaf leaves running
  could swap `holder` for a symlink to the checkout's parent between the `is_symlink()`
  check (`:6555`) and the `rmtree` of `holder/<name>`. That `rmtree` would then remove
  the real checkout. v1's `rmtree(holder)` was fd-safe there, and this is narrower.
  - It needs write access to the holder directory, while a copy-scoped grant
    (`--add-dir <copy>`) admits only `holder/<name>`.
  - Without such a grant, the leaf can `rm -rf` the checkout itself (Threat grade:
    it keeps path reach), so the race adds no capability.
  - Closing it costs about 25 lines: `os.open(O_DIRECTORY|O_NOFOLLOW)`,
    `scandir(fd)`, `rmtree(name, dir_fd=fd)`, an `os.fwalk` chmod pass with
    `follow_symlinks=False` stats, and a path-based branch kept for Windows, which has
    no `dir_fd`. That makes two code paths for one helper.
  - A swap made BEFORE cleanup starts is caught: the link is unlinked, never followed.
  - Your call if you want it closed anyway.
- **A gitlink stays staged.** I did not commit it, and did not fake a populated
  submodule (there are no objects to populate it with, and there is no transport).
- Everything else is as in v1: the hardlinked clone, refuse-don't-repair for a partial
  clone, `--end-of-options`, and no `git archive` or `drift._resolve_base`.

## Tests (`template/tests/test_leaf_workspace_admission.py`)

Five new cells, all in `PublisherLeafCopy`, which never replaces `_invoke`. Each first
proves its fixture can produce the forbidden state:

- `:1909` **submodule added / moved**, as subTests.
  - The patch is generated with git (`git diff --cached` in a clone).
  - Fixture check: v1's recipe (apply, intent-to-add reset, nothing more) loses the
    commit in the index and in `git diff HEAD`, and for "adds" `git diff` shows
    `deleted file mode`.
  - Then a real spawn. The leaf's `ls-files --stage` holds `160000 <new> 0\tsub`,
    `git diff HEAD` holds `+Subproject commit <new>` (and `-… <old>` when moved),
    `git diff` has no deletion, and only `sub` is staged.
- `:2014` **the leaf makes all of its holder read-only** (`chmod -R a-w`).
  - Fixture check: a plain `rmtree(ignore_errors=True)` leaves such a tree behind.
  - Then: the holder is gone after the leaf returns, with no "could not remove" note.
- `:2190` **a checkout git refuses** (`core.repositoryformatversion 99`, the adversary's
  probe3).
  - Fixture check: the same bundle first gets a copy, and git really refuses the
    checkout.
  - Then: no copy, one note holding git's own `fatal:` line and not "does not resolve".
- `:2294` **old git**. A logging `git` is first on PATH.
  - Fixture check: on a new git it logs `clone …`.
  - On 2.31.8: the log is exactly `["--version"]`, the leaf is not started, nothing is
    left beside the checkout, and there is one "not started" line.
- `:2465` **a removal that stops partway**.
  - The real `run_publish` runs in its own driver process (`_DRIVER_HELD_OPEN`, `:1670`).
    Its `os.unlink` is refused, for one file name only, as Windows refuses a file another
    process holds open. shutil is imported first, so the fd-based walk is unchanged.
  - The leaf creates that file in its copy.
  - Afterwards: the holder is left with the file and exactly one other file (the
    marker), and one stderr line names the holder, the cause and `pdca sweep`. The
    dry-run sweep reports it, the sweep removes it, and nothing is "not ours".
  - This fault is injected because a non-root POSIX user cannot otherwise make one of
    their own files undeletable. Nothing else in the driver is replaced.

Supporting changes:
- `_COPY_SCRIPT` also records `git diff`, `git diff HEAD` and `ls-files --stage` (`:1639-1641`).
- `_assert_copy` takes `staged=` and checks `git diff HEAD` (`:1806`).
- `_driver` takes `script=` / `stderr=` (`:2317`).
- `tearDown` runs `chmod -R u+rwX` first (`:1693`), so a red run's read-only leftovers
  are reclaimed.

The tests import only existing API, assert on no new symbol, and the module has 0 skips.

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes.**
  - The project's C4 gate (`engine/scripts/run-verify.sh` under `timeout`) passes on the
    final patch: `PDCA-EVIDENCE: C4 PASS`.
    - Green leg: 61 tests, OK.
    - Red leg (all production hunks reverted to `main`): 36 FAILs, all assertion
      failures, no load errors.
  - Against v1's production code with these tests: 9 failures, exactly the five new
    cells (submodule ×2) and 931's env cell (×3). Each fails for its own reason:
    - "that ref does not resolve …" without git's words;
    - "the copy's directory outlived the leaf";
    - "0 != 1: the marker went before the rest";
    - the build's `rev-parse`/`clone` calls logged before `--version`;
    - ` D sub` / a missing `M  sub`;
    - `[] != ['PDCA_TARGET']`.
  - One mutation per fix, on the final code, each turning red only its own cells:
    - no gitlink re-stage → the submodule cell (2);
    - v1's removal → read-only + held-open;
    - marker removed first → held-open only;
    - no writable retry → read-only only;
    - note drops git's words → the note cell only;
    - copy built before the refusal → the old-git cell + 931's env cell (3).
  - The tree was byte-compared against `patch.diff` after every mutation and gate run.
- **(b) Production path? Yes.**
  - Every new cell goes through the real `leaves.run_publish`, either in-process or in
    its own driver process. That means the real `_invoke` spawning a real command-mode
    leaf, real git, and the real `sweep.sweep`.
  - Two things are injected: a logging `git` wrapper that execs the real git (and says
    2.31.8 when asked), and one refused unlink in the held-open driver process.
- **(c) Fixture includes the fault? Yes.** Each fault is checked to be really there
  before the cell relies on it:
  - the gitlink loss under v1's recipe;
  - a tree that a plain `rmtree` cannot remove;
  - a checkout git really refuses;
  - a log that does capture the driver's build git calls;
  - a file that really stays, beside a marker that really stays.

## Other runs (final tree)

- T3 (`engine/scripts/run-suite.sh` under `timeout`): root suite 52 OK. Driver suite 3224
  OK, `skipped=2`; both skips are pre-existing, in other modules.
- T2 (`engine/scripts/run-docs-check.sh`): lint clean, 72 pages rendered, link audit
  clean.
- Commit hooks: the target's pre-commit is the secret guard (the machine-local-file name
  check plus gitleaks). `gitleaks stdin --ignore-gitleaks-allow` over each of the 8
  touched files and over the diff: no leaks. None of the paths matches the forbidden
  names. The target configures no formatter or linter, and new lines are ≤ 96 columns,
  within the files' existing widths (110 / 96).

## For the human

- Not addressed, by design: the 8 deferred human-judgment findings
  (`deferred-findings.json`). One is the sweep removing the copy of a leaf that outlives
  its SIGKILLed driver. That one still stands: ownership is still the driver's pid.
- Not run on Windows (no host): clearing Git for Windows' read-only object files.
  - It relies on `os.chmod(path, 0o700)` clearing the read-only attribute, as
    `tempfile.TemporaryDirectory` does.
  - The tests show it only through POSIX read-only modes and one refused unlink.
  - Docs 03 residual 8 now says so (`docs/03-plan.md:618-620`).
- The `dir_fd` hardening above is left as a choice for you.
- Scratch left in the worktree, under the gitignored `.cache/pdca-932-scratch/`: the
  gitlink probes, gate logs and the mutation script. None of it is in the patch, and the
  harness reclaims the worktree.
