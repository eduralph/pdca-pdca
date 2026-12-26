# Advisory code review — issue 1129 (do-accepts-another-worktree-readded)

Lenses: bugs the patch introduces, and reuse/simplification. Every line cited is in the patched tree at `$PDCA_TARGET`. Gate evidence: C4 is red before the fix, with 5 failures including (a) and (b), and green after it (`gate-logs/C4-verify.log`). T3 is OK.

**Correctness: no blocking defect found.** What I checked:

- `held` (`template/src/pdca_harness/do_safety.py:1686-1692`) holds every step to the common dir, the lane worktree, the lane's git dir and the target's own git dir. It also holds each `worktrees/` entry that `_same`-matches the lane's or the target's git dir, so a path spelled another way is still covered. Every one of those steps includes `worktrees/`, so `worktrees/` is held whenever a lane or a linked target is in it. This matches case (d) in the brief.
- `_standing` (`do_safety.py:1719-1739`) still returns a step as moved when it is a link, gone or unreadable, even outside `held`. Only a real directory that replaced the old one, at a step outside `held`, sets `replaced`. A step recorded as `None`, or recorded as a non-directory, that is now a real directory also gets `replaced`, as the brief asks. If `held is None`, every step is held, so that path fails closed.
- In a `fresh` git dir (`do_safety.py:2003-2019`), every write goes through `put` → `unwritten`. That includes the `../..` `commondir` and a `gitdir` put-back. A `gitdir` that names a tree which does not name it back still goes to `leave` (named, not written). `config.worktree` can only reach `leave`, because `fresh` implies `not mine`. A half-done `add` (no `commondir` or `gitdir`) passes, since `was`, `cd_was` and `gd_was` are all `None` there. Nothing recorded at launch is read for a fresh entry.
- A held `worktrees/` that was replaced makes `through(wts)` true, so `listed` is False and nothing in it is listed (`do_safety.py:1976-1977`).
- The new tests can fail. `_re_added` asserts that the identity really changed (`template/tests/test_builder_sandbox.py:1482-1483`), and it keeps the old directories open across the remove and the add, as the brief requires.

**Findings (advisory):**

- NEEDS-HUMAN [impl] — P3 test gap: some cases the brief lists as accepted-or-refused for a *replaced* entry have no test. The cells cover a planted `commondir` (c) and the same bytes or a real `add` (a), (b). These cases are not pinned:
  - a replaced entry whose `gitdir` names an existing tree that does not name it back. It should be named through `leave`, `do_safety.py:2016-2018`.
  - a replaced entry with a non-inert `config.worktree`, or one recorded as `"?"` at launch. Under `fresh` that should get no pass, `do_safety.py:1936`.
  - an entry recorded as `None`, or as a non-directory, at launch that is now a real directory (`_standing`, `do_safety.py:1735-1738`).

  Each of these branches can be reverted today without any test going red.
- `do_safety.py:1992-1995`: in a replaced, unheld `worktrees/` (`fresh_wts`), a non-directory entry that is a **link** still goes to `fix(p, None)`, which unlinks it. That is a write into a directory that replaced the one recorded at launch. The comment at `:1985-1987` ("nothing is written there") and the new paragraph in `docs/04-do.md` both say nothing is written there. Copy-in is refused either way, because `_git_symlinks` reports the link (`:1981`). The brief's "a link … as today: removed" allows it, so this is a wording mismatch, not a safety bug. Either name the link instead of removing it when `fresh_wts` is set, or narrow the comment.
- Efficiency nit, not a finding: `_standing` walks every step of the path to each entry twice, once through `through(Path(e.path))` (`do_safety.py:1980`) and again through `_replaced(links, p)` (`:2003`). Both are cheap `lstat` loops, so it costs nothing that matters. The `_moved`/`_replaced` split keeps the call sites readable, so I would leave it.
- Reuse: keeping `_static_common` as a thin wrapper over `_static_git_dirs` (`do_safety.py:1348-1350`) is correct. `leaves.py:102` imports it, and `tests/test_do_safety_boundary.py:62` lists it. Nothing to change.

No rubric-class issue: no partial state, no new locking, no Markdown parsing, no workflow paths. The docs change stays in `docs/` and touches no rendered template.

<!-- pdca:leaf-complete -->
