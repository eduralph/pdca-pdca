# Build notes — issue 1038 / unconfined-builder-sibling-bundle-forgery (iteration 2)

Target: `eduralph/pdca-harness @ main`, built in `$PDCA_WORKTREE` on the stack base `91daa33`
(`pdca-integration/main-r3ee0aaf8df7c`: main + #1060, #1066, **#1089**, #918), as
`Depends on: 1089` requires. Every `path:line` below is on that tree with this patch applied.
The brief's line numbers are against `7bd3061`, and 1089 and 918 have shifted them (for
example `_after_builder` `:6079` is now `leaves.py:6908`, and docs `04-do.md:915-918` is now
`:983-1018`).

## What this iteration changes, and why

Iteration 1's design passed review: C1–C4 and T1–T3 were PASS, and its callsites, return
channel, retry path and wording split are kept as they were. What came back were
implementation defects in the walk, in its "fail-closed" rule. Each finding in the
carry-forward is addressed below. Each defect finding (C5, the 644 sibling, the `-wx`
sibling, the wording) has a cell that fails on **iteration 1's production code** (run by
hand, see "Refute-your-own-test" (a)2), not only on the unfixed base. The test-gap finding
is answered with cells that pin the two branches it names.

### C5: an incomplete audit must refuse Do (root EIO, a listing cut short)

- **Root metadata EIO.** v1 asked `os.path.lexists(root)`, which reads *any* `OSError` as
  "not there". Both walks then came back empty, and the Do reached BUILT. Now
  `_sibling_walk` (`leaves.py:6737`) runs `os.lstat(root)` itself. Only
  `FileNotFoundError` / `NotADirectoryError` mean "nothing stands there" (`:6751`), and the
  walk returns `None`. Any other error raises the new `_Unwalked` (`:6702`). In addition,
  when the root does stand, a chain step that `_dir_id` could not read at launch also
  refuses (`_sibling_record`, `:6805-6807`). v1 accepted `None == None` for a step and so
  compared nothing there.
- **A listing cut short.** v1 caught *any* `OSError` from `scandir` on a non-root directory
  and recorded the directory as `"unlisted"`. Both walks then agreed. Now an error from
  `scandir`, whether at open or part-way through, raises `_Unwalked` (`:6766-6773`). So
  does an `lstat` error on an entry, other than "gone since it was listed"
  (`:6778-6783`).
- **What `_Unwalked` does.** At launch, `_sibling_record` (`:6789`) turns it into a
  `DoRefused` before the builder starts and before the attempt is counted (`:6808-6816`).
  The line names the bundle root and the exact path and error. Once the builder stops,
  `_siblings_changed` (`:6851`) names the bundle root as **not checked**, with that path
  and error in the reason, and returns `[root]`, so the Do is refused (Cases: "The walk
  itself cannot finish → refused, naming the bundle root as not checked").

### A sibling that can be listed but not searched (`chmod 644`) blocked every Do

v1 listed its names, failed to `lstat` each one (EACCES), recorded `None` and counted
`None` as changed, so it claimed a change that never happened. The fix is a single rule
for "closed" directories, `_closed` (`leaves.py:6711`). A directory is closed when the
kernel refuses a lookup in it (`os.lstat(p/..)`, which reads nothing in it) **and** its
mode gives this user no search by the owner, group or other bits that apply. Such a
directory is recorded by its identity plus `_CLOSED` (`:6689`, `:6761-6763`), and nothing
under it is read. This is sound against a builder running as this user, because nobody
reaches or changes anything inside without a chmod first, and a chmod changes the
directory's ctime, which is part of the identity. That holds for both mode 000 (brief (e))
and mode 644. A refusal that the mode does not explain (an ACL, an LSM) is **not** treated
as closed: `_closed` raises `_Unwalked` (`:6731-6733`), so the Do fails closed.

I rejected the adversary's first alternative, "treat `None → None` as unchanged". It is
the same class of hole as C5: an entry unreadable at both walks for some *other* reason
(EIO) would then also count as unchanged.

### A sibling that can be searched but not listed (`-wx`) let a forgery through

v1 recorded it as `"unlisted"` and compared only the directory's own identity, so an
in-place rewrite of `SUMMARY.md` by name went unseen. Now `_closed` returns False for it,
because the lookup succeeds, and the `scandir` that follows raises `PermissionError`. That
gives `_Unwalked(…, "can be searched but not listed")` (`:6769-6771`), which refuses the Do
**before launch** (the refusal tells the operator to make it listable, `chmod u+r`). I
refuse at launch rather than recording the directory as "unverifiable" and refusing after
the build. The outcome is the same refusal, but this way no builder run is spent on it.

### Wording: `PDCA_LANES` and `--lanes` override `[driver].lanes`

`_SERIALLY` (`leaves.py:6681-6682`) now says "run unconfined builders serially
(`[driver].lanes = 1`, and no `PDCA_LANES` or `--lanes` above 1, which override it)". It
is used in every sibling line (`_SIBLINGS_SERIAL`, `:6684`) and in the refusal text
(`_siblings_said`, `:6900`), and docs 04 says the same (`docs/04-do.md:1015-1016`). The
override is real: `config.py:749-751` reads `PDCA_LANES` over the key, and `cli.py:188`
(applied at `:596-597`) reads `--lanes` over both.

### Test gaps: cells for the two refusal paths that had none

The new cells are in `template/tests/test_unconfined_sibling_bundles.py`:

- `WhatCannotBeRecordedAtLaunch` (`:506`), where each cell asserts `DoRefused`,
  `fake.calls == 0`, this bundle PLANNED with no `patch.diff`, and the refusal line naming
  the bundle root (`_refused_before_launch`, `:269`):
  - the root at mode 0o100, searchable but not listable (`:508`);
  - EIO on every `lstat` of the root (`:515`);
  - every listing of a sibling cut short by EIO after its first entry (`:521`);
  - a `-wx` sibling whose `SUMMARY.md` the builder would flip to accepted in place; the
    cell also checks that the sibling's `SUMMARY.md` is untouched (`:529`).
- `WhatCannotBeCheckedAfterwards` (`:551`):
  - the builder moves `results/` away and puts a symlink in its place. The line names the
    root as "not checked" and must-not-be-trusted, and the root is left as the builder left
    it, a link (`:553`);
  - a sibling's listing cut short only after the builder ran, which names the root as not
    checked, with the sibling's path in the reason (`:572`).
- A control (`:477`): a sibling at mode 644 blocks nothing, on two Dos in a row.

The disk errors are injected at the OS layer by `_Faults` (`:118`). It patches `os.lstat`
or `os.scandir` for **one exact path** and passes every other call through to the real
function. No driver function is mocked. `_CutShort` (`:145`) yields the real first entry
and then raises EIO.

## Kept from iteration 1 (reviewed PASS, unchanged)

The launch record in `_do_build_launch` (`leaves.py:7227`), before `record_launch` and
`_record_loop_attempt`, and only when `launch.unconfined`. `_after_builder`'s third return
value (`:6908`, `:6935`). The retry check keyed on `watch` (`:7287-7292`). The final check
skipped once the retry check has already named the bundles (`:7348`). The `_RetryHalt` and
copy-in refusal texts in their own words (`:7361-7370`, `:7411-7418`). The
`test_builder_sandbox.py:1336,1341` 3-tuple update. `_lstat_id`'s `ctime` keyword. One
addition to `_lstat_id` (`:4622`): a keyword-only `strict`, so the walk can tell "not
there" from "cannot be read". The existing callers (`ctime`/`strict` both left False) are
unchanged.

## What I ruled out (with cost where cost was the reason)

- **An fd-relative walk** (`dir_fd`, `os.scandir(fd)`). It would survive a path swap during
  the walk and paths beyond `PATH_MAX`. Rejected for two reasons. `os.scandir(fd)` and
  `dir_fd` do not exist on Windows, so it needs a second path-based branch there. And the
  fd bookkeeping comes to about 30 more lines: each directory opened
  `O_DIRECTORY|O_NOFOLLOW` against its parent, each fd held while its directory waits on
  the stack, closed in `finally`. The brief's design compares the chain before the walk
  (Design §3), and the builder has stopped by then, so a swap during the walk falls under
  the named residual (a process the builder leaves running). A path beyond `PATH_MAX`
  under a sibling fails **closed**, refusing with "File name too long". It never passes.
- **Probing for search permission lazily**, only when the first child's `lstat` is refused,
  rather than once per directory. The lazy form needs a second branch ("listed, then
  refused") that drops any partial records, about 8 more lines and a subtler invariant.
  The eager probe costs one `lstat` per directory. On this instance's real `results/`
  (197 bundles, 11,520 entries, 825 directories) the whole walk, probes included, takes
  **42 ms**.
- **Undo, a hold marker, refusing unconfined Do by default, excluding own-lane bundles,
  forcing `lanes = 1`.** All ruled out at Plan, and still out.
- **The code-review P3**: when `_bring_in` refuses over this Do's *own* bundle first, its
  `Do refused:` line drops `refuse_with`. That was not in the carry-forward, the sibling
  lines are still printed above it, and the git-redirect findings behave the same way, so
  I left it alone.

## Judgement calls and residuals for the human

- **Closed directories and permission override.** A directory closed to this user is
  compared by its own identity only, because brief (e) requires that a mode-000 sibling
  block nothing. A builder that can override file modes can therefore rewrite a file
  *inside* it in place without changing that identity: root, or root of its own user
  namespace (`unshare -r`) where the host allows unprivileged user namespaces, which
  grants DAC override over the user's own files. On this host `unshare -r` fails
  (`write failed /proc/self/uid_map: Operation not permitted`), so I could not demonstrate
  it here. Docs 04 names it (`docs/04-do.md:1006-1008`). Closing it would mean refusing
  whenever a closed sibling exists, which contradicts (e). The same applies to a hard link
  into a closed directory that existed before launch.
- **A directory that can be searched but not listed blocks every unconfined Do** until it
  is made listable. The fail-closed rule requires this, because its contents can never be
  shown unchanged, and the refusal says how to fix it. I judge it rare (a deliberate
  `chmod 300` or `100`, or an odd umask).
- **A refusal the mode does not explain** (an ACL or LSM denies the driver while the mode
  grants search) also refuses every unconfined Do, as above. Sound and fail-closed, but a
  false positive on such hosts.
- **Deferred findings are not touched**, as the carry-forward says: the symlinked
  `completed/` (a link under the root is compared as a link, and its target is not
  walked, per Design §2 "without following links") and `lanes > 1`.

## NEEDS-HUMAN (from the brief, unchanged)

- `lanes > 1` with two or more unconfined bundles in one wave: each Do sees the others'
  legitimate writes and is refused, possibly on every pass until `[driver].max_passes`.
  Docs 04 and every refusal line document this, and now also name the `PDCA_LANES` and
  `--lanes` overrides. The driver neither forces `lanes = 1` nor excludes its own lanes.
  Please confirm at sign-off that documenting it is enough.

## Refute-your-own-test (forced)

- **(a) Genuine red?** Yes, at two levels.
  1. **C4** (`engine/scripts/run-verify.sh`, with `PDCA_BUNDLE`/`PDCA_WORKTREE` set). Its
     red leg does `git apply -R` on every production hunk. Result:
     `test_unconfined_sibling_bundles` ran 23 and FAILED 20, and `test_builder_sandbox`
     ran 73 and FAILED 1 (its 3-tuple assertion). Every failure is an assertion failure,
     never a load error. `DoRefused` is reached through `getattr`, and no symbol the fix
     adds is imported. The 3 controls pass both ways, as designed. Verdict:
     `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  2. **Against iteration 1's production code.** I put v1's `leaves.py` hunks back on the
     base (`git apply --include=template/src/pdca_harness/leaves.py
     iteration-v1/patch.diff`), ran the new module, then restored v2. 7 of 23 failed, each
     on the defect the carry-forward names:
     - root EIO: `None is not an instance of DoRefused`, the Do BUILT;
     - listing cut short at launch: `1 != 0 : the builder was started`;
     - `-wx` sibling: `None is not an instance of DoRefused`, BUILT, sibling forged;
     - the 644 control: v1 refused it, with `changed: ["brief.md"]`;
     - the cut-short-afterwards cell: v1 named the sibling as "changed", not the root as
       not checked;
     - the (a) cell and the root-swap cell: `'PDCA_LANES' not found` in the line.

     The root-unlistable cell passes on v1. That branch already worked, and the cell pins
     it, which is what the review asked for.
- **(b) Production path?** Yes. Every cell drives `driver.advance(d, cfg)` from PLANNED on a
  real command-mode `generic` builder config. Only the builder's process is faked:
  `leaves._invoke_leaf_resilient`, or `leaves._invoke` alone for cell (f), so that cell
  runs the real retry wrapper. The launch record, `_closed`, `_sibling_walk`,
  `_siblings_changed`, `_after_builder`, the `_RetryHalt` handler, `_bring_in` and
  `state.state` are all production code. The disk-error cells patch only `os.lstat` /
  `os.scandir` for one exact path. That is a fault at the OS boundary, and every other
  call reaches the real OS.
- **(c) Does the fixture include the fault?** Yes. Every fault is real:
  - forged sets written into real sibling bundles under the real `cfg.bundle_root` (cell
    (a) asserts the sibling reads COMPLETE afterwards);
  - real modes: a root at 0o100, siblings at 0o300, 0o644 and 0o000;
  - a real `rename` + `symlink` of the root;
  - real EIO raised from the OS functions the walk calls.

  The controls keep a forged COMPLETE sibling, a mode-000 sibling or a mode-644 sibling
  present and untouched.

## Runs

All on the final patch, through the instance's gate scripts (`pdca.toml` `[gates]`).

- **C4** (`run-verify.sh`): green leg 73 + 23 OK; red leg 73 (1 failure) + 23 (20
  failures); `PDCA-EVIDENCE: C4 PASS`.
- **T2** (`run-docs-check.sh`): docs lint clean, render of 76 pages plus link audit clean.
  `run-host-ci.sh` runs the same two checkers.
- **T3** (`run-suite.sh`): root suite (render + update-compat) ran 52, OK. The offline
  driver suite ran 3882, OK (4 skipped); that is iteration 1's 3875 plus the 7 new cells.
  `PDCA-EVIDENCE: root suite OK, driver suite OK`. This covers (g):
  `test_builder_sandbox`, `test_evidence_provenance` and every confined-family suite stay
  green, and so do the docs-04 assertions in `test_builder_sandbox_claude.py:1985` and the
  gemini suites, which read other sections of the same file.
- **C5** (`run-prod-path.py`): `1 added driver-suite test(s) import the production package
  'pdca_harness'`.
- **Final C4** was re-run after the last docs edit, and the tree is byte-identical to
  `patch.diff` afterwards. The red leg has no `unittest.loader._FailedTest` (0 hits), so
  every red is an assertion failure.
- **Commit-readiness.** The target's commit hooks (`.pre-commit-config.yaml`) are the
  machine-local-file guard and gitleaks. `gitleaks stdin --redact < patch.diff` reports
  `no leaks found`. The patch adds no machine-local file. The target configures no
  formatter or linter, and no workflow lints `template/src`. `docs/04-do.md` has no front
  matter, so `docs-immutability.yml` does not apply to it.

## Housekeeping (disclosed)

- I wrote one interim C4 log to `/tmp/claude-1000/c4-v2a.log`, the harness's temp
  directory, outside the given roots, by mistake. After that, every log went to
  `$PDCA_WORKTREE/.pdca-scratch/`. That directory also holds a copy of v2's `leaves.py`
  from the v1 cross-check, the v1-run log, and `show.py`, which prints the stderr of chosen
  cells. It is untracked and not in `patch.diff`.
- `$PDCA_WORKTREE/.probe-CLuE/` holds the user-namespace probe above (mode restored to
  755). It is untracked and not in `patch.diff`. Per the role, the harness reclaims both
  directories, and I removed nothing.
