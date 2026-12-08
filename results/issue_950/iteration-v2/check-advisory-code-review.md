# Advisory code review — issue 950 (leaf sandbox installer for userns-restricted hosts)

Lenses: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every line I cite is on the patched target at `$PDCA_TARGET`. Round 1's findings are fixed in this round, and the new cells cover each fix:
- an extra file in `sandbox-bin/` is refused (`install-leaf-sandbox.sh:160-164`, `leaves.py:637`);
- a copy that is not executable is not trusted (`leaves.py:640`);
- doctor and the leaf resolve `bwrap` through one rule (`doctor.py:192-194`);
- the install takes a snapshot and restores it (`install-leaf-sandbox.sh:277-305`, `:213-240`);
- the profile unload is verified (`install-leaf-sandbox.sh:180-193`);
- the apt hook cannot fail apt (`install-leaf-sandbox.sh:98`).

I found no P1 or P2 correctness bug. What remains is minor:

- NEEDS-HUMAN [human] — `template/tests/test_doctor.py:344-347`: brief (e) allows `test_doctor.py` to change only in a test that pins the old `== leaf sandbox ==` row count. `test_present_deps_pass` is not such a test, but it now patches out `_nested_userns_probe`. The change is needed: on an AppArmor-restricted host the real probe would return MISSING and the test's `rc == 0` would fail. A human should still accept this as a deviation from the brief's letter. Separately, the patch uses `create=True`. If the probe is ever renamed, the mock then creates a dead attribute without any error, and the real probe runs again (host-dependent, up to 15 s). Dropping `create=True` is safe here because the test runs only on the patched tree.
- NEEDS-HUMAN [impl] — `template/scripts/install-leaf-sandbox.sh:227-232`: this covers a run that finds our profile loaded in the kernel (`was_loaded=1`) but no `/etc/apparmor.d/pdca-harness-bwrap` on disk (for example, someone deleted the file without unloading it). `restore` removes the file this run wrote (`:218`) and skips the reload because of the `[ -e "$PROFILE" ]` guard. The profile this run loaded stays in the kernel, yet `restore` returns 0 and `on_exit` prints "the host is back as this run found it" (`:286`). Rare and low impact (P3). To fix it, either warn and set `ok=1` in that branch, or snapshot the loaded profile's text.
- `template/src/pdca_harness/leaves.py:610-619`, `:633-635`: `_root_owned_unwritable` uses `os.stat`, which follows symlinks, and the parent `/usr/local/lib/pdca-harness` is not checked. So a `sandbox-bin` that is a symlink to another root-owned directory holding only `bwrap` would be trusted, while the installer refuses that layout (`install-leaf-sandbox.sh:153`). Only root can create that symlink, so it is not exploitable as shipped, and it is within the brief's rule (c). Using `os.lstat` for the directory would make the Python rule refuse what the installer refuses. Advisory nit (P3), no action required.
- Efficiency and reuse: nothing to raise.
  - `sandbox_bin_dir()` runs two `stat` calls, a `listdir` and an `access` per `_invoke`, which costs nothing next to a model spawn.
  - `sandbox_path` mirrors `guard.shim_env`'s copy-not-mutate rule, and the new `guard.SHIM_DIR_PREFIX` constant (`guard.py:41`, used at `:54`) replaces a duplicated string literal rather than adding one.
  - The probe argv appears three times: in `doctor.py:195-196`, `install-leaf-sandbox.sh:133-134` and the test. Those copies are in two languages and are pinned by the tests, so sharing one definition is not worth it.
- Tests: the cells can fail. C4 shows red on the reverted tree and green on the fix. The installer cells run the real script against a relocated fake host, and they compare the whole fake tree before and after, which also catches partial state on failure. `T3-suite` ran the full offline driver suite, which includes `test_doctor.py`.
<!-- pdca:leaf-complete -->
