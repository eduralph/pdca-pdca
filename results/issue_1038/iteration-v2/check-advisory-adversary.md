# Adversarial review: issue_1038 (unconfined builder, sibling-bundle forgery)

**Evidence: could not refute.** I reproduced red→green myself on a copy of `$PDCA_TARGET`. With the
`leaves.py` hunk reverted, 20 of the 23 cells in `template/tests/test_unconfined_sibling_bundles.py`
fail on assertions; the 3 "control" cells pass. With the hunk in place, all 23 pass. This matches
`gate-logs/C4-verify.log`. The cells go through the real `driver.advance`, and for (f) the real retry
wrapper with only `leaves._invoke` faked. Faults are injected only into `os.lstat` and `os.scandir`.
None of the assertions is a tautology. The ctime cell would fail without ctime, because a rewrite with
`O_TRUNC` leaves the directory's mtime alone. The gaps I found are inputs the cells don't try.

- NEEDS-HUMAN [human] — **A symlinked `completed/`, or a sibling bundle that is a symlink to a
  directory outside the root, is never walked, so a forgery through it goes unseen.**
  `template/src/pdca_harness/leaves.py:6779-6785` records a link by `lstat` and only goes into
  `S_ISDIR` entries. But the rest of the harness reads these links as bundles:
  - `template/src/pdca_harness/flow.py:5382` and `template/src/pdca_harness/cleanup.py:604-606` use
    `glob(...)` with `is_dir()`, which follows links.
  - `Config.find_bundle` (`template/src/pdca_harness/config.py:561`) resolves
    `bundle_root/completed/issue_N` through the link.
  - `template/src/pdca_harness/drive_claim.py:38-40` treats "a symlinked alias of a bundle" as a
    supported shape.

  I reproduced two cases with the module's own `_Case`. First, `results/completed -> <other disk>`,
  with the builder making `issue_998/` (brief + forged set) in the link target. Second,
  `results/issue_SIB1 -> <dir elsewhere>`, with the builder running `_forge` in the target. In both,
  the Do reads **BUILT**, the forged bundle reads **COMPLETE** through the bundle root, and stderr has
  no "must not be trusted" line.

  This breaks brief (c) ("a new archived one (`results/completed/issue_N/`) is refused") for that
  layout. It also contradicts `docs/04-do.md:988-993` ("the archived ones under `completed/` … at any
  depth"). The brief disagrees with itself here. Design §2 says "without following links", but the
  fail-closed rule says anything "the driver cannot show identical to launch counts as changed". A
  human has to choose one of three ways forward:
  1. Walk a directory link's target, with its own chain check.
  2. Refuse at launch, as the patch already does for a directory that can be searched but not listed.
  3. Accept the gap and document it in docs 04.
- NEEDS-HUMAN [impl] — **A configured `bundle_root` with `..` after a symlink makes the check
  silently walk a different directory, and the Do is accepted.**
  - `template/src/pdca_harness/leaves.py:6798` builds the root with `os.path.abspath`, which drops
    `..` as text before any symlink is resolved.
  - `template/src/pdca_harness/config.py:741-744` joins `bundle_root` (or `PDCA_BUNDLE_ROOT`) onto the
    instance root without resolving it.
  - If the walked path does not exist, `_sibling_walk` returns `None`
    (`template/src/pdca_harness/leaves.py:6749-6752`).
  - The record accepts that, because the gap check only fires `if ids is not None` (`:6806`).
  - The compare then sees `None == None` (`:6849`) and checks nothing.

  Reproduced case: the instance is reached through `alias -> real/inst`, with
  `bundle_root = alias/../results`. The kernel resolves this to `real/results`, while `abspath` gives
  `<tmp>/results`, which does not exist. The builder forges the sibling: own Do **BUILT**, sibling
  **COMPLETE**, no line.

  The Do's own bundle `d` existing under the root is the premise of the whole check. So the fix should:
  - not collapse `..` as text;
  - refuse at record time when the walked root does not stand, or when `own is None`, while `d` exists.

  Add a cell for this case.
- NEEDS-HUMAN [impl] — **Nothing pins "confined Do → no walk"**, the first row of the brief's Cases.
  This instance relies on it: it is a confined claude builder with `lanes = 2`, and the brief says it
  "never walks". I mutated `template/src/pdca_harness/leaves.py:7227` to
  `watch = _sibling_record(d, cfg)`, so every Do walks. The full offline driver suite still passed:
  3882 tests, and the only 2 failures were `test_settings_permissions` missing `.claude/settings.json`
  in my partial copy, which also fails without the mutation. A regression there would refuse every
  confined Do on parallel lanes, and no test would catch it. The rubric says "a test must be able to
  fail". Add a cell where a confined family (as in `test_builder_sandbox_claude.py`) changes a sibling
  during the Do, and assert BUILT with no "must not be trusted" line.
- I tried the following attacks and could not refute the fix:
  - **Same size and mtime after a rewrite:** ctime still catches it
    (`template/src/pdca_harness/leaves.py:4636`).
  - **Hard link, or a swap through the own bundle's path:** the link count, the rename and the
    sibling inode's ctime all move.
  - **FUSE mount over a sibling, or the root swapped for a link:** `st_dev` differs, and the chain
    check (`:6843`) catches the root swap.
  - **A closed sibling reopened, or closed again:** its ctime moves.
  - **Double naming between a retry check and the final check:** `watch=None if outside`
    (`:7347-7348`) prevents it.
  - **(h) paths:** the line is printed inside the check (`:6892-6896`).
  - **Driver writes outside `d` between record and spawn:** none. The output base, the lane record
    and the claims all live outside the root.
  - **`lanes = 1`:** truly serial (`template/src/pdca_harness/flow.py:1020-1042`), so the "run
    serially" advice holds.
  - **Root inside a user namespace changing a file under a `chmod 000` sibling unseen:** real, but
    already disclosed at `docs/04-do.md:1006-1008` and implied by brief (e), so I don't raise it.
<!-- pdca:leaf-complete -->
