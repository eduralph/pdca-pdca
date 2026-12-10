# Advisory code review — issue 1089 (lane-git-restore-through-aliased-ancestor)

Lenses: correctness bugs the patch introduces; reuse, simplification and efficiency. Every
citation is on the patched tree at `$PDCA_TARGET`. I ran `tests.test_builder_sandbox` and
`tests.test_gate_input_integrity` there, with TMPDIR set to my sandbox: 116 tests, all OK.

**Verdict:** I found no correctness defect in the patch. Every write and every git call after
the builder stops now goes through `_moved` first. That covers `fix`/`leave` through
`through()`, the common dir gate, the gitfile, the lane git dir and `_lane_head_kept`.
A `_dir_id` read that fails returns `None`, and `_moved` treats that as moved, so the error
path refuses and never falls through to a put-back. That meets the brief's unasserted
`lstat`-error case. `_GitLinks.dirs` is added last with a default. The positional unpack at
the old `:4697` is replaced by attribute access. `_git_hold_before_do` (`made=False`) records
nothing, so the hold and `_git_denies`/`_git_writes` are unchanged.

## Findings

- `template/src/pdca_harness/leaves.py:4862` (with `docs/04-do.md:470`,
  `leaves.py:4766` and the `_GIT_MOVED` text at `leaves.py:4011`): the docs, the docstring
  and the operator message all say "nothing was **read** … through it". The `worktrees/`
  entry loop still reads `commondir`/`gitdir`/`config.worktree` (`_link_state`,
  `settings_kept`) in an entry or a `worktrees/` that has been replaced. The `through()`
  check only runs later, inside `fix`/`leave`. The brief's invariant covers only writes,
  renames, deletes and git calls, and nothing is written, so this is not a safety bug. It is
  a P3 wording mismatch: either reword to "put back, removed or run through", or call
  `through(p)` at the top of each entry iteration. The second option is also a small
  simplification, because the per-file `through(f.parent)` calls for that entry would then be
  redundant.
- `template/src/pdca_harness/leaves.py:6237-6241`: `_lane_head_kept` repeats the
  "first moved step, de-duplicated into `moved`" logic of `through()` in `_git_redirects`
  (`leaves.py:4785-4792`). A small module-level helper, for example
  `_moved_all(links, paths) -> list[Path]`, could serve both. This is a reuse nit (P3),
  not a defect.
- `template/src/pdca_harness/leaves.py:4654` (`_moved`): every `fix`/`leave` call re-`lstat`s
  the whole chain from `/` down to the file's directory. This runs once per Do or retry, on
  a handful of files, so the cost is negligible. Caching per directory within one
  `_git_redirects` call is optional, and I'm noting it only for completeness (P3, no action
  needed).
- Gate evidence: T3's only failure is
  `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  (`['PATH'] != []`, `gate-logs/T3-suite.log:2106`, `:5913`). It shows up again nested inside
  `test_render_then_slice` (`:83`). That test touches none of the patched code, and the
  iteration-1 carry-forward says it fails the same way on base. It is host environment, not
  a regression from this diff. C4 is red without the fix and green with it
  (`gate-logs/C4-verify.log`).

No NEEDS-HUMAN items: all of the above are advisory P3 notes on a diff that is otherwise
clean on both lenses.

<!-- pdca:leaf-complete -->
