# Adversarial review — issue 932, iteration 3 (publisher grounded on a no-remote copy)

**Verdict:** I tried to refute the fix and could not break the core invariant. No input I tried hands the publisher the real checkout or a push-capable remote. Two latent P3 issues remain, and neither needs a rebuild.

**Evidence re-run at `$PDCA_TARGET`** (git 2.53.0, Python 3.14.4):

- The bundle file runs 62 tests: all OK, none skipped. This matches the C4 green leg in `gate-logs/C4-verify.log`, whose red leg fails 39 of them.
- I ran 16 mutations of the production code on a scratch copy. Every guard has a cell that goes red without it:
  - completeness check (`template/src/pdca_harness/leaves.py:6719`): partial-clone cell
  - `--no-hardlinks` (`:6705`), the hard-link guard (`:6514`) and the make-writable fallback: read-only/modes cell
  - marker removed last (`:6566`): partial-removal cell
  - shallow fetch (`:6713`): shallow cell
  - intent-to-add reset, and the submodule stand-in: diff-stat and submodule cells
  - cleanup on Ctrl-C: Ctrl-C cell
  - sweep pid check and sweep marker check (`template/src/pdca_harness/sweep.py:129`): sweep cell
  - falling back to granting the real checkout: 7 cells
  - running git from the copy's directory: version-check cell
- One mutant survived: a bare `"git"` in place of `git_exe` (`leaves.py:6657`). On POSIX it behaves the same, because every step already runs from `workdir` (`:6658`) and Python looks the name up on that PATH from that directory. So no test is weak; the absolute path only matters on Windows.
- The C5 row in `check-gates.json` passes without checking anything ("patch adds no new test file — nothing to assert"). Its claim still holds: `PublisherLeafCopy` never replaces `_invoke` and drives the real `leaves.run_publish`.

**Edge inputs that held** (real `run_publish` spawns, probes in this sandbox):

- A primary that is a linked `git worktree` on another branch: the copy is at `origin/main`, with no remote.
- A patch that force-adds a gitignored path and deletes a submodule and its `.gitmodules`: all four paths show in `git diff --stat`, with the right A/D status.
- A patch that replaces a tracked file with a gitlink: the copy shows `T vendor`, and `git diff` exits 0.
- No import cycle from `sweep` importing `leaves`. `PDCA_TARGET` is set only through the overlay, which is applied after the drop (`leaves.py:597`).

**Findings**

- NEEDS-HUMAN [human] — **P3, latent: on Git 3.0 the submodule stand-in breaks.** Git's 2.51 release notes (`/usr/share/doc/git/RelNotes/2.51.0.adoc:43`) say Git 3.0 makes reftable the default ref format for new repositories.
  - The stand-in is created with no `--ref-format` (`template/src/pdca_harness/leaves.py:6750`). Its HEAD is then set by writing `.git/HEAD` directly (`:6752`), and a reftable repository does not read that file.
  - Tested on git 2.53 with `--ref-format=reftable`: a **bumped** stand-in disappears from `git diff` and `git status`; the `files` one beside it shows `+Subproject commit 1111…`.
  - For an **added** submodule, `git add -N -f` (`:6754`) exits 0, but the leaf's plain `git diff --stat` then fails: `error: 'add-reftable' does not have a commit checked out` / `fatal: cannot hash add-reftable`.
  - So on Git 3.0 the publisher gets a copy whose `git diff` fails or leaves out the bump. `_publisher_copy` never runs `git diff` itself, so nothing catches it. This is the iteration-1 C5 defect coming back.
  - It cannot happen on today's git: the scrub drops `GIT_DEFAULT_REF_FORMAT` (`GIT_` prefix, `leaves.py:6409`) and empties `init.defaultRefFormat`, and a clone of a reftable primary still creates `files` repositories.
  - Fix: add `--ref-format=files` to that `init`, and retry without the flag on a git older than 2.45, which does not know it. A test cell can force the failure with a `git` wrapper that adds `--ref-format=reftable` to `init`.
  - Tagged [human] because the rubric settles a P3 with a follow-up issue.

- NEEDS-HUMAN [human] — **P3, cost: every publish copies the checkout's whole object store.** This came in as the fix for the iteration-2 finding about shared file modes.
  - `--no-hardlinks` (`template/src/pdca_harness/leaves.py:6705`) copies every object file.
  - Measured: a primary with a 200 MiB `.git` gave a 401 MiB copy directory beside the checkout (201 MiB `.git` plus 200 MiB work tree).
  - `git clone --no-checkout --shared` of the same primary gave a 0 MiB `.git`. Its objects are read through an alternates path, not shared files, so neither a chmod by the leaf nor the removal's walk (`:6504`) can reach the checkout's object files. It meets the iteration-2 invariant without the copy.
  - A sparse-checkout primary also gets a full work tree.
  - The repo's own sweep docs cite disk-quota false-reds. On a full disk the copy fails closed (a stderr note, no grounding), so this costs disk, not safety.
  - This is a design trade-off for the human, not a defect.

**Not raised**

- The sweep's pid-reuse and pid-namespace limits: they match the existing overflow-tree sweep, and `_pid_alive` treats anything it cannot classify as alive.
- A race between `lstat` and `chmod` against a background process the leaf leaves running: the threat grade already concedes the leaf can reach the real checkout by path, so a race gains it nothing.
<!-- pdca:leaf-complete -->
