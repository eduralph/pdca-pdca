# Advisory code review — issue #931 (publisher spawn drops forge/git credentials)

No correctness bug found that needs a human or another Do round. Both lenses checked against `$PDCA_TARGET` (the patched tree). Notes below are low-severity and advisory only.

## Correctness

- Clean: `template/src/pdca_harness/leaves.py:658` builds `run_env` from `_inherited_env(drop_env)` plus the overlay whenever either is given, and both spawn paths use it (`leaves.py:672` interactive, `leaves.py:697` headless). The handoff-`{}` path (criterion i) is covered because `run_publish` always passes a non-empty `merged` (the scrub keys) and `drop_env` on its own (`leaves.py:5475-5480`).
- Clean: the drop lists in code (`leaves.py:5331-5342`) match the docs 03 paragraph (`docs/03-plan.md` publisher block) name for name and prefix for prefix. Residual 6 now says plainly that "no transport" does not protect the checkout, as the brief asked.
- Clean: the old-git check (`leaves.py:5410-5442`) now resolves git on the leaf's own PATH, reading relative and empty entries against the leaf's cwd, and runs `--version` there. It also rejects a non-zero exit even when stdout looks fine. That fixes both iteration-1 findings. `GIT_ALLOW_PROTOCOL` is now `""` (`leaves.py:5406`), and the test covers made-up helper names and `none` (`template/tests/test_leaf_workspace_admission.py:467-483`).
- Checked, not a bug: when a memory bound is set, the publisher's spawn is wrapped in `systemd-run --user --scope` (`leaves.py:260`, `leaves.py:654-655`), and that wrapper gets the scrubbed env with a dead `DBUS_SESSION_BUS_ADDRESS`. On this host (systemd 259), `systemd-run --user --scope -- true` still exits 0 with a dead bus address, because it falls back to the private socket under `XDG_RUNTIME_DIR`, which the scrub keeps. It fails (rc 1) only if `XDG_RUNTIME_DIR` is also missing. So a memory-capped publisher still starts. This depends on the scrub never dropping `XDG_RUNTIME_DIR`, and no test pins that. Worth a code comment near `_PUBLISHER_DROP_NAMES` if that list ever grows.
- Low, test fragility: `test_publisher_is_scrubbed_when_handoff_registration_fails` (`template/tests/test_leaf_workspace_admission.py:1352`) uses `chmod 0o555` to make handoff registration fail. Under root (for example a container CI runner) the chmod does not block the write, so the fixture check at `:1358` fails the test instead of exercising the path. The gate host is non-root and T3 passed, so this does not affect this round. A `mock.patch` on `tempfile.NamedTemporaryFile` raising `OSError` would make it independent of uid, but that is optional.

## Reuse / simplification

- Optional: `run_publish` builds the leaf's base environment twice, once for the git check (`leaves.py:5459`, `{**_inherited_env(drop), **(env or {})}`) and once inside `_invoke` (`leaves.py:658`). Each pass is one dict copy of `os.environ` per publish, so the cost is nothing. Only PATH matters to the check. Keep as is unless the two ever need to diverge.
- Optional: `_publisher_drop_keys()` (`leaves.py:5350`) scans `os.environ` to list names, and `_inherited_env` then scans it again to filter them out. A predicate passed to `_inherited_env` would do it in one pass. The current shape keeps `drop_env` a plain set of names, which is easier to read and to test, so this is a matter of taste.

Nothing here is tagged NEEDS-HUMAN.

<!-- pdca:leaf-complete -->
