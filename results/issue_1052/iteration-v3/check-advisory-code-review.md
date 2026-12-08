# Advisory code review — issue_1052 (builder-gate-input-integrity)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency.
I read the applied tree at `$PDCA_TARGET`, `patch.diff`, `brief.md`, `check-gates.json` and
`gate-logs/`.

**Overall:** I found no P1 or P2 correctness bug in the diff. I checked the round-2 rulings
item by item:

- The HEAD check now runs after `_git_redirects` (`template/src/pdca_harness/leaves.py:4504`).
- `sweep_lane` detaches HEAD (`template/src/pdca_harness/worktree.py:1134`).
- The stored tree objects are hashed, and modes are compared in canonical form
  (`worktree.py:467-524`).
- `reattach` names the branch only as its last step (`worktree.py:1109-1110`).
- A lane the driver never detached gets no put-back: there is no `record["base"]`, so
  `_put_back_branch` returns early (`leaves.py:4559`).
- `spawned` is set from `on_spawn` once `Popen` succeeds.
- `_small_file` is shared with `leaves._link_state`.
- The fresh-lane `worktree add` starts from the resolved commit id.

T3's only red is the brief's out-of-scope publisher PATH test
(`gate-logs/T3-suite.log:1466`, `:3495`). The other root-suite red,
`test_render_then_slice`, is a live API `overloaded_error 529` (`gate-logs/T3-suite.log:83-95`)
and is not related to this diff. Nothing below needs a human.

- `template/src/pdca_harness/progress.py:246-247` and `template/src/pdca_harness/leaves.py:798-804`:
  `on_spawn()` is called after the child has started but outside any clean-up. If the
  callback ever raises, the `progress` path leaves the child running with no wait and no
  kill. In the seed path, `Popen.__exit__` then blocks until the builder exits on its own.
  The callback that ships today (`started`, which increments a dict counter) cannot raise,
  so nothing is broken now. This is a nit: wrap the call in `contextlib.suppress(Exception)`,
  matching the swallowed `telemetry` / `on_event` contract in the same docstring, or move it
  inside the existing `try` that kills the child.
- `template/src/pdca_harness/leaves.py:4535-4537`: `_lane_head_kept` reads `now is None` as
  "HEAD can no longer be read by git". `worktree.attached` (`worktree.py:1070`) also returns
  `None` when the lane's `.git` and git dir no longer lead to each other, for example when
  `_git_redirects` could not put `.git` back. In that case HEAD may be fine, the message
  blames the wrong file, and a second "could NOT be put back" line appears next to #1029's
  line for the same cause. Copy-in is still refused, so this is a message-accuracy nit only.
- `template/src/pdca_harness/sweep.py:380-389` together with `worktree.py:1136-1137`: if
  `sweep_lane` fails after `_checkout` has already removed the lane's `index` (the
  `read-tree` or `clean` fails), the lane is left detached with no index. Because `cleaned`
  is False, its owner stamp is kept. No gate trusts the stamp's content, since every gate
  read reconstructs the tree. The stamp now names a bundle whose tree is gone, though, and
  it still steers `for_gate` toward overflow (`worktree.py:1393-1394`). Clearing the stamp
  whenever the sweep has touched the lane at all would match `rebuild_for_gate` and `stage`,
  which unlink the stamp on every failure. Low severity.
- Simplification (reuse): the code that brings a lane to a base, then checks it and applies
  the patch, now appears in several near-copies:
  - Reset if the lane exists, otherwise fetch and add a detached lane at the base, in
    `rebuild_for_gate` (`worktree.py:866-891`), `stage` (`:956-972`) and `ensure`
    (`:1034-1050`).
  - The `*_FULL, "worktree", "add", "--force", "--detach"` call five times (`:886`, `:968`,
    `:1046`, `:1263`, `:1316`).
  - The `_not_base` → gitlink check → `_apply` sequence four times (`:892-921`, `:973-984`,
    `:1266-1284`, `:1326-1347`).

  One helper, say `_materialize(primary, wt, base, clean) -> why`, returning a reason or
  `""` so each caller keeps its own fail-closed, best-effort or decline policy, would put
  each trust step in one place. A later fix to one call site (for example the binary-hunk
  `_apply` change) then could not miss the others. This is optional and does not change
  behaviour; the P5(a) ruling asked only for the shared shape, which is now in place.
- Efficiency: no new finding. The two costs this adds are both documented in
  `docs/04-do.md:551-567`, as the brief requires: every reset rewrites every file, and every
  tree read hashes the whole tree and checks filtered files out again in a temporary
  directory. Repositories with many LFS or `eol`-converted files pay the second cost in
  full. It is bounded at two extra git runs per read.

<!-- pdca:leaf-complete -->
