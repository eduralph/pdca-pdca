# Advisory code review — issue_932 (publisher grounded on a no-remote copy)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. I checked every cited line against `$PDCA_TARGET` (the patched tree). All gates pass (C4 red→green, T3 suite OK, host-ci-docs clean).

## Iteration-1 carry-forward findings: all four addressed

- Fixed: submodule (gitlink) preservation. `template/src/pdca_harness/leaves.py:6714-6721` reads the patch's gitlinks from `diff-index --cached -z HEAD` and stages them again after `reset --intent-to-add`. Mode/oid parsing is correct for the `-z` layout. Plumbing `diff-index` does no rename detection, so the meta/path pairing stays two-per-entry. Tested by `test_publisher_copy_keeps_a_submodule_the_patch_adds_or_moves`, which first shows the plain recipe losing the commit.
- Fixed: marker-last removal. `_remove_publisher_copy` (`leaves.py:~6545-6570`) removes every non-marker entry, then the marker, then the directory. It opens up read-only trees (`_writable`/`_rmtree_writable`, walked top-down so a mode-000 directory is opened before `os.walk` reads it), follows no symlink and reports a partial failure on stderr. The sweep reuses the same function (`sweep.py:301`). Tested by the read-only and held-open cells.
- Fixed: rev-parse failure cause. The note now quotes git's own `fatal:`/`error:` line when there is one (`leaves.py:~6667-6674`), and a cell exercises it.
- Fixed: old-git refusal now runs before the copy is built (`leaves.py:6858-6865` precede `_publisher_copy`). The cell asserts that `--version` is the only git call on 2.31.

## New findings (none blocking, none need human adjudication)

- `template/src/pdca_harness/leaves.py:6692-6699` (efficiency, P3): the completeness check `rev-list --objects --no-walk --missing=print <sha>` walks the whole tree of the base, and Python buffers every object line, on every publish. Only a partial-clone primary can lack objects. On a large monorepo this is a full tree enumeration that nearly always finds nothing. Cheaper equivalent: run it only when the primary is a promisor repo, e.g. `git -C <primary> config --get extensions.partialClone` succeeds or `objects/pack/*.promisor` exists. A full clone keeps today's behaviour at no cost. Optional.
- `template/src/pdca_harness/leaves.py:6635` (hardening, P3): `build_env` allows the `file` transport for the clone and the shallow `fetch <primary> <sha>`. In the shallow case `upload-pack` runs inside the real primary. On git 2.32–2.45.0, a primary that is also a partial clone with a `file://`/local-path promisor remote could lazy-fetch missing objects into the primary's object store. That adds objects only, never refs; https/ssh promisors stay blocked by the allow-list. Adding `"GIT_NO_LAZY_FETCH": "1"` to `build_env` closes it on git versions that honour it. The partial-clone cell's own fixture already uses that variable (`test_leaf_workspace_admission.py`, `offline` env). Rare combination, cheap fix.
- `template/src/pdca_harness/sweep.py:42` / `:301` (reuse/structure, P3): the sweep now imports all of `leaves` to get two constants and the private `_remove_publisher_copy`. The other sibling kinds' naming and removal helpers live in `worktree` (`WT_SUFFIX`, `overflow_remove`, `_pid_alive`). Moving `PUBLISH_COPY_INFIX`/`PUBLISH_COPY_MARKER` and the removal helpers there (or into `sweep`) would avoid the heavyweight import and the cross-module private call. Not a bug: there is no import cycle today, because `leaves` does not import `sweep`. Follow-up material, not an in-PR fix.

## Checked and clean

- Fail-closed contract: every `_publisher_copy` failure path returns None and discards the holder in `finally`. KeyboardInterrupt passes through `except Exception` and is still cleaned up (`leaves.py:~6724-6735`). `run_publish` never passes the real checkout to `_grant_argv`. An inherited `PDCA_TARGET` is dropped, and the overlay sets it only to the copy (`_leaf_env` lays the overlay over the drop, `leaves.py:597`).
- Sweep: the pid regex plus the `> 0x7FFFFFFF` guard, symlinks treated as unowned, marker-or-empty as the ownership proof, and live-pid holders counted, not removed (`sweep.py:98-138`). These match brief (e), and the cells first prove each fixture state.
- Tests: the real-spawn cells sit in a separate `TestCase` that never patches `_invoke`. Each fail-closed cell first builds a copy successfully as its fixture check, so it can fail. The partial-clone cell proves the missing-blob state is reachable before it accepts either outcome.
- Template/doc sync: the wrapper text (`template/agents/publisher.md.jinja`) and `_publish_prompt` change together. No new `pdca.toml` key is introduced.

No implementation defect needs to go back to Do, and nothing here needs a human decision.

<!-- pdca:leaf-complete -->
