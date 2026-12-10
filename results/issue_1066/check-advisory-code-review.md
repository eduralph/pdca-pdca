# Advisory code review — issue 1066 (publisher-git-check-sandbox-bin-path)

**Result: no findings on either lens. The diff is clean, and there are no NEEDS-HUMAN items.**

## Correctness

- `template/src/pdca_harness/leaves.py:10261`: the check's environment is now `_with_sandbox_bin(_leaf_env(merged, drop), profile)`. This is the same composition as `_invoke`'s spawn at `leaves.py:840`.
  - The `profile` is the one `_invoke` will resolve: it comes from `families.resolve(cfg.publisher.family, cfg.families)` at `:10233`. `_invoke` is called at `:10286` with no explicit `profile=`, so it re-resolves the same way at `:823`.
  - `merged` is never None, because it always carries the scrub keys. So `_with_sandbox_bin` gets a dict and hands one back. A `drop` that removes `PATH` returns the environment unchanged, as on the spawn side (`:745-747`).
  - The same `leaf_env` also feeds `_publisher_gits` (`:10272`) and `_publisher_copy` (`:10281`). This means the copy-build git follows the fix with no further edits.
- The comment at `leaves.py:10255-10260` names the residual: `sandbox_bin_dir()` is read twice, once at the check and once at the spawn. It does not claim that gap is closed, which is what the brief asks.
- `template/tests/test_leaf_workspace_admission.py:1525-1558`: the new cell fakes only the uid-0 owner (`_FakeSandboxOwner`, `:904`). It does not stub `sandbox_bin_dir`, `sandbox_path` or `_with_sandbox_bin`, so the real trust check decides. Specifically:
  - `os.path.islink` goes through `lstat`, which is not patched, and is correctly False for the real files.
  - The sandbox-bin check at `:1555` tests whether the directory is an entry of the split PATH list, not a substring of the PATH string.
  - The codex leg (a2) catches a fix that prepends sandbox-bin for every family.
  - The C4 log shows the cell failing with the fix reverted (`FAILED (failures=2)`: the new claude leg plus the existing cell on this host) and passing with it. T3 passes in both the root and driver suites.

## Reuse / simplification

- `test_leaf_workspace_admission.py:889-924`: `_make_sandbox_layout` and `_FakeSandboxOwner` copy `_make_layout` and `_FakeOwner` from `test_leaf_sandbox_install.py:891`/`:116`. I am not raising this as a finding, for two reasons. The brief explicitly allows copying ("Import them from that module or copy them into this one; either is fine"). And `tests/` is not an importable package.
- The new cell repeats the setup of `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`:1469`): the fake git, the `asked` record and the single-call assertion. The repetition is small, and the brief wants this kept as a separate cell. Nothing to change.

<!-- pdca:leaf-complete -->
