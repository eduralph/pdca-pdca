# Advisory code review — issue 931 (publisher spawn drops forge/git credentials), round 6

Two lenses: bugs the patch adds, and reuse/simplification/efficiency. Paths are against `$PDCA_TARGET`.

## Round-5 fix (oversized version number)

- `template/src/pdca_harness/leaves.py:5371` — Fixed. `_GIT_VERSION_LINE` caps each number at 1–9 ASCII digits. A 4,301-digit major, minor or patch now fails the `fullmatch`, so it takes the normal refusal path. `int()` is only reached on a match, so it can't raise. The new test `test_publisher_is_not_started_on_a_version_number_too_long_to_read` (`template/tests/test_leaf_workspace_admission.py`) goes through the real `run_publish` for both claude and codex, and also covers a ten-digit major. The C4 log shows red before the fix and green after it.

## Findings (none block)

- `template/src/pdca_harness/leaves.py:5371` — Low, fail-closed. The regex needs a numeric third part. A git built from a source tree with no tag and no version file reports `DEF_VER`, e.g. `git version 2.53.GIT`. That git is refused even though it is new enough. This is rare, it fails closed, and the refusal message tells the operator what to do. I'm noting it only so nobody is surprised; no change asked for.
- NEEDS-HUMAN [impl] — `template/tests/test_leaf_workspace_admission.py:1490` — Cell (i) makes the state file impossible to write with `self.root.chmod(0o555)`. Run as root (a common CI container setup), the chmod does nothing: handoff registers anyway, and the "fixture check" assert at the next lines fails. It fails loudly, not falsely green, so the gate host isn't affected. But the suite turns red under uid 0. A sturdier way to force `{}`: make `cfg.root` a path whose parent is a regular file, or patch the one `open`/write that handoff uses. Either keeps the real `_invoke`.
- `template/src/pdca_harness/leaves.py:5556` — Low, efficiency. `_leaf_env(merged, drop)` builds the full environment once for the git check, and `_invoke` builds it again at `:667`. That costs one extra dict copy per publish, which is negligible. Building it twice from the same inputs is how the check and the spawn get the same environment, and the comment says so. Fine as written.
- `template/src/pdca_harness/leaves.py:260` + `:5411` (scrub) — Checked, no bug. When a memory bound is set, the leaf's argv starts with `systemd-run --user --scope`, which now runs with the fake `DBUS_SESSION_BUS_ADDRESS`. I ran `DBUS_SESSION_BUS_ADDRESS=unix:path=<missing> systemd-run --user --scope --quiet -- true` on this host and it exited 0: systemd reaches the user manager through its private socket, not the session bus. So a capped publisher still starts. No test covers a publisher with a memory bound. If the human wants that covered, it is a small addition, but it isn't required.

## Clean on the rest

- `_leaf_env` / `_inherited_env` (`leaves.py:583-597`): the overlay is applied after the drop. The drop works with `env=None` or `{}`. With neither given, `run_env` is `None` as before, so the other five leaves are unchanged. Cell (h) checks this.
- The drop lists (`_PUBLISHER_DROP_NAMES` / `_PUBLISHER_DROP_PREFIXES`) match the docs 03 paragraph exactly. That includes `SSH_ASKPASS_REQUIRE`, `DBUS_STARTER_BUS_TYPE` and the four CI tokens. The forge entries in `_DENIED_ENV_VARS` (`leaves.py:3128`) are all covered by a name or a prefix. Keeping a separate list, instead of reusing that one, is correct: the reviewer list also strips model keys, which the publisher must keep.
- `_publisher_gits` / `_publisher_git_refusal`: relative and empty PATH entries resolve against the instance root. The check skips directories and non-executable files the way `exec` does. It refuses on a non-zero exit even when stdout looks fine. It catches `OSError` and `SubprocessError` (timeout included). `TemporaryDirectory(ignore_cleanup_errors=True)` and `str.removesuffix` are both fine on the project floor of Python 3.11 or newer.
- I found no correctness bug in the production hunks.

<!-- pdca:leaf-complete -->
