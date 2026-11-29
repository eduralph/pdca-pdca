# Advisory code review — issue #931 (publisher spawn drops forge/git credentials)

Lens: bugs this patch adds, plus reuse/simplification/efficiency. I found no correctness defect that needs a human or another build round. The notes below are minor, and none of them is NEEDS-HUMAN.

## Correctness

- No bug found in the main path. `_leaf_env` (`template/src/pdca_harness/leaves.py:589-596`) applies the drop even when the overlay is empty or None, which covers cell (i). `_invoke` uses it unchanged for every leaf (`leaves.py:667`). Only `run_publish` passes `drop_env` (`leaves.py:5515-5517`). The scrub overlay is applied last (`leaves.py:5498`), so neither the gh shim's `PATH` (`guard.py:57-58`, which adds only `PATH`) nor the handoff keys (`handoff.py:507`) can bring a dropped key back. C4 shows 57 failures before the fix and 32/32 passing after it, with no skips in the module (`gate-logs/C4-verify.log:784-786`, `:13-15`).
- Minor, no action needed: when the leaf is refused on an old git, `run_publish` returns inside `with handoff.session(...)` (`leaves.py:5507-5511`). On exit, the handoff reap may also report the two texts as missing (`handoff.py:513-530`). So the human can get two stderr notes for one cause. Both are accurate.
- Minor, no action needed: `_publisher_drop_keys()` takes a snapshot of key names at `leaves.py:5486`, but the environment is read again later in `_leaf_env` / `_invoke`. Nothing in between writes to `os.environ` (cell (g) checks this at `test_leaf_workspace_admission.py:1383`), so this is safe today. Passing the name/prefix rule itself, instead of a snapshot, would remove the gap, but it isn't worth another round.
- Checked and fine: with a memory bound set, the publisher runs under `systemd-run --user --scope` (`leaves.py:260`). That command now gets a session bus address that points nowhere. On this host (systemd 259), `DBUS_SESSION_BUS_ADDRESS=unix:path=/nonexistent systemd-run --user --scope --quiet -- true` exits 0, because systemd-run without `--wait` uses systemd's private socket. No test covers a memory bound combined with the publisher. Older systemd versions were not tried.
- Checked and fine: the version pattern at `leaves.py:5362-5363` rejects an untagged source build's `git version 2.45.GIT` and a CRLF-terminated line. Both are refused, which is the safe direction (fail closed).

## Tests

- Minor test portability: cell (i) (`test_leaf_workspace_admission.py:1430`) depends on `chmod 0o555` blocking writes. When the suite runs as root (some container CI does), the write goes through, and the fixture check at `:1436` FAILS rather than skips. The brief's gate host is not root and T3 is green, so this is a note only.
- The tests do exercise the fix. The new `PublisherLeafEnvironment` class keeps the real `leaves._invoke` (`test_leaf_workspace_admission.py:786-787`). Every fixture first shows the leak happens without the scrub (`:1039-1041`, `:1065-1067`, `:1088-1095`, `:1132-1137`). Cell (d) fails rather than skips when `gh` is missing (`:991-993`).

## Reuse / simplification / efficiency

- `_inherited_env` (`leaves.py:583-586`) has one caller, `_leaf_env`, and could be folded into it. This is cosmetic.
- `_leaf_env` runs twice per publish, once for the git check (`leaves.py:5506`) and once inside `_invoke`. That costs one extra copy of the environment dict per publish, which is negligible. It also keeps the checked environment and the spawned one tied to the same function, so leave it.
- The hand-written PATH search in `_publisher_git_refusal` (`leaves.py:5444-5448`) is justified. `shutil.which` reads relative PATH entries from the driver's own working directory, not the leaf's, which is the bug iteration 1 fixed.

Overall: clean on both lenses. Nothing to route back to Do, and nothing for the human beyond what the brief already lists as residuals.

<!-- pdca:leaf-complete -->
