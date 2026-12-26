# Advisory code review — issue #1129 (do-accepts-another-worktree-readded)

Lenses: correctness bugs the patch adds, and reuse, simplification or efficiency. Every
line is cited against `$PDCA_TARGET` (pre-fix base `02a45db` with the patch applied).

**Verdict: no P1 or P2 findings, and nothing that needs a human.** The patch holds up on
both lenses. Below are two P3 notes for the record, then what I checked and found clean.

## Findings (P3, advisory, no NEEDS-HUMAN)

- P3: `template/src/pdca_harness/do_safety.py:1883`: in `fix()`, the identity check
  (`_moved(links, f.parent)`) and the write (`_put_back`, `do_safety.py:1751-1766`) are
  still two separate steps. `_put_back` writes by path. It makes `tmp` in `p.parent` and
  then renames it into place, so a `git worktree remove` followed by `add` that lands
  between those two calls still sends the put-back into the new directory. The window is
  now microseconds, not the whole audit, and `docs/04-do.md:519` describes it correctly
  ("first asks again"). It doesn't say the window is not zero, though. To close it fully,
  open `f.parent` once, compare `fstat` with `links.dirs[f.parent]`, and write through
  that dir fd (`dir_fd=`/`openat`). That is a follow-up, not a fix for this PR. Under the
  rubric, a P3 is settled by a follow-up issue number.
- P3: `template/src/pdca_harness/do_safety.py:1679`: `ours` is a set of `_dir_id` values.
  If the lane's or the target's git dir was recorded as `None` (git removed it between
  the listing and the `lstat`), `ours` holds `None`. Then `others` (`:1680-1681`) leaves
  out any other entry also recorded as `None`, and strict identity is applied to that
  entry. The result is a false refusal, not a wrong accept, so it fails closed, and it
  needs two races at once. Filtering `None` out of `ours`, or keying `ours` by path for
  entries whose identity is unreadable, would remove it. Noted only; no test needs it.

## Checked and clean

- `_static_common` now returns a tuple (`do_safety.py:1323-1345`). Its only caller is
  `_scan_git` (`:1625`). `leaves.py:102` and `tests/test_do_safety_boundary.py:62` only
  re-export the name, and neither calls it, so the change breaks nothing.
- `dirs[g]` at `:1679` cannot raise `KeyError`: `lane` and `own` are added to `dirs`
  through `_steps` in the loop just above (`:1671-1674`).
- `others` holds only paths a builder cannot tie to the driver's own git. The lane's git
  dir, the target's own git dir (matched by identity, so another spelling doesn't slip
  past), and `worktrees/` whenever either is in it all stay strict. `_moved` relaxes the
  check only when `reading=True` (`:1727`). Every write path (`fix`, `:1883`), the common-dir, lane-gitfile and lane
  `through()` calls (`:1931`, `:1934`, `:1988-1997`) and `leaves.py:5408` still use the strict
  default.
- `fix` now goes through `leave` when the parent moved, so strict directories that moved
  are still named by `through(..., reading=True)` inside `leave` (`:1893-1894`). That
  matches the old output for the lane, the common dir and `worktrees/` beside a lane.
- `read_in` runs after `cd`/`gd` are read (`:1966`). If a re-add lands after that
  point, the write guard in `fix` catches it, and the file is named, not written.
- Tests: the re-add fixture holds the old inodes open and asserts that the identity
  changed (`test_builder_sandbox.py:1405-1410`, `:1435`), so a filesystem that hands
  inodes back fails the cell instead of skipping it. The `_small_file` patch at `:1641`
  hits the same module object that `do_safety._link_state` calls (`do_safety.py:1192`).
  The C4 red leg (`gate-logs/C4-verify.log`) shows the new cells fail when the fix is
  reverted, and T3 ran 4414 tests with no failures.
- Template parity: `docs/04-do.md` exists only at the repo root and is not rendered from
  `template/`, and the patch adds no config key, so the template has nothing to keep in
  step.
- Reuse: the new-entry rule is reused as it stands. `commondir_kept`, `settings_kept` and
  `_gitdir_change` take a `then` mapping, not a copy of the logic, so nothing is
  duplicated.

<!-- pdca:leaf-complete -->
