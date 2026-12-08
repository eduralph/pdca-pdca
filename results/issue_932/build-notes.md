# Build notes: issue 932, iteration 3 (publisher grounded on a no-remote copy)

## Build base

- `$PDCA_WORKTREE` HEAD is `6e3dc01` (`origin/main`), and `$PDCA_VERIFY_BASE` is unset,
  as in v1 and v2.
  - 931 has merged (`8d0a447`, PR #995), so `main` holds the brief's intended base: 931's
    accepted patch on top of `43b112c`.
  - #915's `_checkout_base` / `cut_base` are on `main` byte for byte
    (`publish.py:781-800`), so `publish.py` is not touched.
- Every `path:line` below is on `6e3dc01` + this `patch.diff`.
- I started from v2's patch (`iteration-v2/patch.diff`, which applies cleanly) and changed
  only what the iteration-2 carry-forward names. Its approach was not rejected; the three
  findings are about how it was implemented.
- `sweep.py`, `cli.py`, docs 07 and docs 08 are byte for byte v2's.

## The three carried-forward findings: what changed

### 1. C5: an added or bumped submodule must show in plain `git diff --stat`

v2 kept such a gitlink staged. Plain `git diff` (index vs work tree) never shows a staged
gitlink, so criterion (a)'s "every path it ADDS visible in `git diff --stat`" failed for
submodules.

Why no index-only form can work: plain `git diff` reads a gitlink's work-tree side as the
commit that the repository at its path has checked out. The copy holds none of the
submodule's objects, so that repository can't be the real one. I probed every form
(scratch scripts, git 2.53.0):
- i-t-a with an empty directory: `git add -N` adds nothing.
- Staged (v2): plain `git diff --stat` omits the gitlink.
- v1's reset: `deleted file mode 100644`.

Fix (`template/src/pdca_harness/leaves.py:6741-6766`): in each such gitlink's place there
is now a stand-in repository with only a HEAD.
- `git init -q --template= --object-format=<the copy's>` (`:6750`), then HEAD is written
  as the patch's commit id (`:6752`).
- An added gitlink: the reset's bogus intent-to-add FILE entry is dropped
  (`update-index --force-remove`, `:6749`; `add -N` would keep it). The stand-in is then
  marked intent-to-add as a gitlink (`add -N -f`, `:6754`).
- A bumped gitlink keeps the base's commit in the index.
- Result: nothing is staged. Plain `git diff`, `git diff --stat`, `git diff HEAD` and
  `git status` show `Subproject commit <old>/<new>` exactly as the patch has it.

Two things make that hold:
- **Git looking inside a stand-in fails outright.** It runs `status --porcelain=2` there,
  and that dies with `bad object HEAD`, which takes down the leaf's `git diff` and
  `git status`. So the copy's own config says `diff.ignoreSubmodules = dirty` (`:6759`).
  It also sets `submodule.<name>.ignore = dirty` for each stand-in that `.gitmodules`
  names (`:6760-6766`), because a `.gitmodules` `ignore = none` overrides the global key.
  Both were probed: either alone leaves one of the two cases dying.
- **`GIT_LITERAL_PATHSPECS=1` in the build environment** (`:6652-6654`). `add -N` takes a
  pathspec, and a path the patch names, such as `:sub`, would otherwise read as pathspec
  magic: "did not match", so no copy.

`--object-format` covers a SHA-256 repository. Without it the stand-in is SHA-1 with a
64-digit HEAD, and the leaf's `git diff` exits 128 (mutation M8).

I also probed typechanges (file → gitlink, gitlink → file): every view reproduces the
patch (`deleted file mode 100644` + `new file mode 160000`). A removed submodule needs no
stand-in, and git shows it deleted.

Wording follows the mechanism:
- `_publish_prompt` (`:6949-6952`), the wrapper (`template/agents/publisher.md.jinja:68-71`)
  and docs 03 (`docs/03-plan.md:532-537`) now say: plain `git diff`, nothing staged, and
  the submodule is a stand-in that holds none of its own history.

### 2. Removing the copy changed the checkout's object modes

Cause: `git clone <local path>` hardlinks every object. v2's fallback chmodded every
entry (`_writable`, v2 `leaves.py:6541`), and a chmod on a hard link is a chmod on the
checkout's file. A leaf's `chmod u+w` plus an in-place write would also land there.

Two changes. The first removes the cause; the second covers what a leaf can still create.
- **`--no-hardlinks`** (`leaves.py:6705`). The copy shares no file with the checkout, so
  nothing done to the copy (by the leaf or by the removal) reaches it.
- **`_writable` (`leaves.py:6504-6518`) never opens up a symlink or a non-directory with
  `st_nlink > 1`** (`:6514`).
  - A leaf can still hard-link a checkout file into its copy, and opening that up would
    change the checkout's file.
  - On POSIX an unlink only needs the directory to be writable, so such a file still goes.
  - On Windows a read-only one stays, the removal says so on stderr, and docs 03
    residual 8 says so too (`docs/03-plan.md:631-632`).
  - `_unlink_writable` and `_rmtree_writable` (`:6521`, `:6534`) now leave that decision
    to `_writable`, instead of their own `islink` checks.

### 3. T5: the copy was built by a git the version check never asked

With a relative PATH entry, v2's bare `"git"` (v2 `leaves.py:6638`) was looked up in each
step's own cwd. So the checkout's `bin/git` did the `rev-parse`, a `bin/git` beside the
checkout did the clone, and after checkout the copy's own `bin/git` (which a patch can
add) did the rest. A version manager's shim (asdf, mise) has the same flaw by another
route: it picks its git by the directory it runs in.

Fix:
- `run_publish` computes the leaf environment once (`leaves.py:6903`) and runs the refusal
  on it (`:6904`).
- It then takes the build git from the same lookup the check used: `_publisher_gits(...)`
  (`:6915-6917`), the first match, by its absolute path. On Windows it takes the first
  `.exe`, because a `git.cmd` would run under cmd.exe, which re-parses arguments that
  include paths the patch names.
- `_publisher_copy(d, cfg, env, git_exe, workdir)` (`:6589-6590`) runs every step as
  `<git_exe> -C <where> …` from `workdir`, where the check asked it and the leaf starts
  (`:6656-6660`). Both the relative-PATH and the shim selection then match the check.
- With no git at all, there is no copy and one note says so (`:6685-6686`).
- Docs 03 says so (`docs/03-plan.md:573-577`).

What binds what (see M3, M3' and M9 below):
- Running from `workdir` is bound by the shim case.
- On POSIX, a bare `git` run from `workdir` resolves the same file as the absolute path,
  so M3 survives here.
- The absolute path is for Windows. Python's `subprocess` docs say that there, with
  `shell=False`, neither `cwd` nor `env`'s PATH affects the executable search
  (CreateProcess searches Python's own directory and the driver's cwd and PATH).

## Decisions and what I ruled out (with costs)

- **`--no-hardlinks`, not `--shared`.** Measured on the real primary (34 MB object store,
  git 2.53.0):

  | clone | time | disk | inodes shared with the checkout |
  |---|---|---|---|
  | default (hardlinked) | 0.02 s | 34 MB | 2827 files |
  | `--no-hardlinks` | 0.18 s | 34 MB | 0 |
  | `--shared` | 0.00 s | 176 KB | 0 |

  - So `--no-hardlinks` costs about 5 ms and 1 MB of temporary disk per MB of the
    checkout's object store. For a 1 GB store that is about 5 s and 1 GB beside the
    checkout, freed when the leaf returns.
  - `--shared` is free, but the copy then reads the checkout's object store at run time
    through `objects/info/alternates`. A copy that is "the leaf's only grant" (criterion
    (a)) would stop working under any sandbox that admits only the copy. A gc in the
    checkout mid-session could also drop objects the copy needs.
  - A shallow primary is cloned over the transport in all three modes; I measured that
    too. So neither option changes (c).
- **Stand-in repository, not a staged gitlink (v2) and not a rendered file.**
  - A staged gitlink is the rejected v2 form.
  - A regular file holding `Subproject commit <sha>` shows in `--stat`, but as mode
    100644, a misreport of the change's type.
  - The stand-in costs 2–4 git calls per gitlink, and none for a patch with no gitlinks
    (`links` is empty and every step is skipped).
- **A stand-in replacing the missing commit by a fabricated one (`refs/replace`)**: ruled
  out. It would let `status` inside the stand-in succeed, but the leaf's
  `git -C sub log` would then show an invented commit under the real commit id.
- **No fd-based (`dir_fd`) removal and no `fchmod`**, as v2 decided for the holder swap.
  - A process the leaf leaves running could swap an entry for a hard link to a checkout
    file between `_writable`'s `lstat` and its `chmod`.
  - That process could just as well `chmod` the checkout's file itself (Threat grade:
    path reach), so the race adds no capability.
  - `os.fchmod` on Windows needs Python 3.13, while the project requires 3.11 or newer.
- **Not taken, outside this round's carry-forward:** v2's advisory code review P3s.
  - `GIT_NO_LAZY_FETCH` for a partial-clone primary with a local promisor: upload-pack
    already refuses lazy fetches on git 2.45.1 and later, so no cell on this host could
    bind it.
  - `rev-list` only for promisor repos.
  - Moving the copy helpers out of `leaves`.

  Each is follow-up material, per the rubric's P3 rule.

## Tests (`template/tests/test_leaf_workspace_admission.py`)

All in `PublisherLeafCopy`, which never replaces `_invoke`. Each cell first proves its
fixture can produce the forbidden state.

- `:1932` **submodule, rewritten** (`..._diff_shows_a_submodule_the_patch_adds_or_bumps`).
  Three subTests, each patch generated by git:
  - "adds": at `:sub`, a path git reads as pathspec magic;
  - "bumps": two submodules, `sub` named in `.gitmodules` with `ignore = none`, and
    `lone`, which no `.gitmodules` names;
  - "adds, SHA-256": in a SHA-256 checkout.

  Fixture checks:
  - the reset-only recipe loses `+Subproject commit` from plain `git diff`;
  - v2's re-stage recipe leaves the paths out of `git diff --stat`;
  - in the leaf's own copy, `status --ignore-submodules=none` fails (bump), so the copy's
    `ignore = dirty` is load-bearing.

  Then, in the real spawn:
  - every link is in the leaf's `git diff --stat`;
  - `+Subproject commit <new>` (and `-… <old>` for bumps) appears once per link in
    `git diff` and in `git diff HEAD`;
  - there is no `deleted file mode`, `status` is exact, and nothing is staged.
- `:2066` **read-only removal, extended.**
  - Fixture check: a local clone shares the checkout's object files (a chmod in it
    changed the checkout's, which is then restored).
  - The leaf records `find .git/objects -type f -links +1`, hard-links a checkout object
    into its copy, chmods and appends to every object in its copy, then runs `chmod -R a-w`
    on the holder.
  - Asserted: nothing shared, the holder gone, no note, every checkout object file's mode
    and bytes as before (`_objects`, `:1874`), `_assert_untouched`.
- `:2395` **new: the git the check asked builds the copy.** Two subTests.
  - "relative entry": logging `bin/git`s sit in the instance root, beside the checkout,
    and in the checkout's tree (committed, so the copy's work tree holds it too), with
    `PATH=bin:$PATH`.
  - "shim": a shim first on PATH that reports one git when run from the instance root
    and another from anywhere else.
  - Fixture check: a bare `git` from each directory is a different program.
  - Asserted: a copy at the base; the log has the instance git's `clone`, and every
    logged call is the instance git's.
- Support:
  - `_COPY_SCRIPT` records the exit status of plain `git diff` and of `status`
    (`:1641`, `:1645`), and no longer records `ls-files --stage`.
  - `_assert_copy` requires all four views to exit 0, and nothing staged, always
    (`:1841-1849`).
  - `_SUBCOMMAND_SH` / `_subcommand` (`:1683-1688`) let the two existing clone-catching
    wrappers (`:2034`, `:2568`) and the old-git cell (`:2373`) see past the new `-C
    <where>`.
  - `_stat_paths` (`:1881`), `_seed_checkout(object_format=)` (`:127`), `import stat`
    (`:59`).

The tests import only existing API (`handoff, leaves, publish, sweep, worktree`), assert
on no new symbol, and the module has 0 skips.

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes.**
  - The project's C4 gate (`engine/scripts/run-verify.sh` under `timeout 1500`) on the
    final patch: `PDCA-EVIDENCE: C4 PASS`.
    - Green leg: 62 tests, OK.
    - Red leg (production hunks reverted to `main`): 39 FAILs, all assertions, no
      `_FailedTest`, no ERROR.
    - The tree was byte-identical to `patch.diff` afterwards.
  - Against **v2's** production `leaves.py`, with the final tests: exactly 6 failures,
    the three findings and nothing else.
    - read-only: "the copy shares object files with the checkout";
    - submodule × 3: `git diff --stat` lacks the links / `status` shows `A  sub`
      (staged);
    - relpath × 2 ("relative entry", "shim"). With the relative entry, the log shows
      `checkout rev-parse …`, `beside clone …`, then
      `checkout config/apply/diff-index/reset`. That is the reviewer's trace.
  - One mutation per fix, on the final code. Each was restored byte for byte, and each
    turns red only its own cell:
    - M1 no `--no-hardlinks` → read-only;
    - M2 `_writable` ignores `st_nlink` → read-only (the checkout's object goes 0444 →
      0700);
    - M3' v2's bare `"git"` from each step's directory → relpath, both cases;
    - M9 absolute git, but from each step's directory → relpath "shim";
    - M3 bare `"git"` from `workdir` → **survives**: on POSIX it resolves the same file
      (above), so the absolute path is Windows-only and unbound here;
    - M4 v2's staged gitlink → submodule × 3;
    - M5 no `diff.ignoreSubmodules` → "bumps" (`git diff` rc 128);
    - M6 no per-name override → "bumps" (rc 128);
    - M7 no `GIT_LITERAL_PATHSPECS` → "adds" (`:sub`: no copy);
    - M8 no `--object-format` → "adds, SHA-256" (rc 128);
    - M10 copy built before the old-git refusal → the old-git cell (and the note cells,
      as the mutation prints two notes).
- **(b) Production path? Yes.**
  - Every cell goes through the real `leaves.run_publish`, its real `_invoke` spawning a
    real command-mode leaf, with real git.
  - The only stand-ins are logging `git` wrappers or shims that exec the real git. They
    exist to observe which program ran, and each fixture check proves it is on the
    lookup path.
- **(c) Fixture includes the fault? Yes.**
  - real hard links shared with the checkout, plus a checkout file the leaf really
    linked in;
  - a tree a plain rmtree cannot remove;
  - a relative PATH, and a shim, that really resolve to different programs by directory;
  - patches git itself generated, with a `.gitmodules` that really says `ignore = none`;
  - a stand-in that really makes git fail when it looks inside.

## Other runs (final tree)

- T2 (`engine/scripts/run-docs-check.sh`): lint OK, 72 pages rendered, link audit OK.
- T3 (`engine/scripts/run-suite.sh` under `timeout 3000`), on the final tree:
  - root suite: 52 OK;
  - driver suite: 3225 OK, `skipped=2`. Both skips are pre-existing, in other modules
    (v2's run had the same 2); this module has 0.
- Commit hooks: the target's pre-commit is the secret guard.
  - `forbid-machine-local-files`: no touched path matches.
  - `gitleaks stdin --ignore-gitleaks-allow`: no leaks, over each of the 8 files and over
    the diff.
  - The target configures no formatter or linter.
  - `git diff --check` is clean.
  - New lines are ≤ 96 columns: leaves.py 94, tests 96, wrapper 90, docs 93.

## For the human

- Not addressed, by design: the deferred human-judgment findings in
  `deferred-findings.json`. One is the sweep removing a SIGKILLed driver's copy while its
  leaf still runs. Ownership is still the driver's pid.
- Not run on Windows (no host):
  - the `.exe` choice and the absolute path of the build git (M3 above);
  - clearing Git for Windows' read-only objects (now always the copy's own files);
  - a read-only file the leaf hard-links into its copy, which stays and is reported.

  Docs 03 residual 8 lists all three (`docs/03-plan.md:622-632`).
- A stand-in submodule holds no objects. `git -C "$PDCA_TARGET/sub" log` fails there, and
  so does git told to look inside one (`--ignore-submodules=none`). The prompt says it
  holds none of its own history.
- Scratch is under the gitignored `$PDCA_WORKTREE/.cache/pdca-932-scratch/`: the probes,
  the mutation scripts and the gate logs. None of it is in the patch.
