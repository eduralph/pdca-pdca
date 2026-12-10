# Build notes — issue 1066 / publisher-git-check-sandbox-bin-path

Target: eduralph/pdca-harness @ main (`7bd3061`), worktree `$PDCA_WORKTREE`.
Line numbers below are against the patched worktree.

## The change

**Production, one statement:** `template/src/pdca_harness/leaves.py:10261`.
Before: `leaf_env = _leaf_env(merged, drop)`. After:
`leaf_env = _with_sandbox_bin(_leaf_env(merged, drop), profile)`.

- This is the same composition `_invoke` uses to spawn the leaf
  (`leaves.py:840`: `run_env = _with_sandbox_bin(_leaf_env(env, drop_env), profile)`). It
  gets the same overlay (`merged`), the same drop (`drop`) and the same profile. `profile` is
  already resolved at `leaves.py:10233` with `families.resolve(cfg.publisher.family,
  cfg.families)`, which is how `_invoke` resolves it at `:823`.
- `leaf_env` is the one value that the refusal check (`:10262`), the copy-build git lookup
  (`_publisher_gits(leaf_env, …)`) and `_publisher_copy(d, cfg, leaf_env, …)` all read. So
  this one statement moves the vetting, the git chosen for the copy, and the copy build onto
  the spawn's `PATH` together, which is what the Scope asks for.
- `_with_sandbox_bin` does nothing for codex and generic (`not profile.settings_scope_argv`,
  `:742`). It returns the env unchanged when `PATH` was dropped (`:745-747`). And
  `sandbox_path` is idempotent: it removes the dir and inserts it again (`:724`). So when
  `_invoke` later applies it to `merged + PDCA_TARGET`, the spawn gets exactly the `PATH`
  the check saw, as long as the filesystem has not changed in between (see the residual).
- I updated the comment above the call (`:10248-10260`). The old wording said `_leaf_env`
  alone is the spawn's environment, which stopped being true after #950. The comment now
  names the re-read residual, so it does not claim that window is closed.
- I made no change to `_with_sandbox_bin`, `sandbox_path` or `sandbox_bin_dir`, which the
  brief puts out of scope.

**Test:** `template/tests/test_leaf_workspace_admission.py`

- `_make_sandbox_layout` (`:889`) and `_FakeSandboxOwner` (`:904`) are copies of
  `_make_layout` (`test_leaf_sandbox_install.py:891`) and `_FakeOwner` (`:116`), trimmed to
  what this cell uses.
- I copied them because `template/tests/` has no `__init__.py` and no test module imports
  from a sibling. The verify gate runs `tests.test_leaf_workspace_admission` as a namespace
  module, while `make test` uses `discover -s tests`, so a sibling import would depend on
  how the suite is invoked. The brief allows either choice.
- New cell `test_publisher_git_check_asks_with_the_sandbox_bin_path_the_leaf_gets`
  (`:1525`) sets up the fake layout.
  - It patches `leaves.SANDBOX_BIN_DIR` and `leaves.SYSTEM_BWRAP` with `mock.patch.object`,
    each with its own `addCleanup(p.stop)`. It does not use `stopall`, which would also stop
    unrelated patches.
  - It fakes only the uid-0 owner through `os.stat`. The real `sandbox_bin_dir` /
    `sandbox_path` / `_with_sandbox_bin` all run.
  - It then does two real `_real_publish` calls:
    - (a1) claude: the probe `PATH` equals the leaf `PATH`, and the sandbox dir is in both.
    - (a2) codex with the gh shim: the probe `PATH` equals the leaf `PATH`, and the sandbox
      dir is in neither.
  - Failure messages show `PATH` entries only, never the whole environment, following the
    class's own rule at `:1065-1066`.

## Evidence (project runner: `engine/scripts/run-verify.sh`, the C4 gate)

- Green leg: `Ran 63 tests … OK`.
- Red leg (production hunk reverted): `FAILED (failures=2)`. The two failures are:
  - `test_publisher_git_check_asks_with_the_environment_the_leaf_gets (family='claude',
    interactive=True)`: `Lists differ: ['PATH'] != []`. This is the issue's own symptom, on
    this host, where `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` is installed. It covers
    (b).
  - `test_publisher_git_check_asks_with_the_sandbox_bin_path_the_leaf_gets (family='claude')`:
    the probe `PATH` lacks `<tmp>/sandbox-layout/sandbox-bin` and the leaf `PATH` has it
    first. This is (a1), and it reproduces on any host because the layout is faked.
- The (a2) codex subTest is green on both legs. The brief expects that: it guards against
  the over-broad fix and does not reproduce the bug.
- Verdict: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- (c) The whole module passes: 63/63.
- (d) `tests.test_render_and_run.RenderAndRun.test_render_then_slice`, run from the
  worktree root with the instance venv, gives `Ran 1 test in 160.6s OK` on this host with
  the patch applied. I did not re-run it pre-fix. The brief assigns that confirmation to T3
  (advisory), not to C4.
- Commit hooks: `pre-commit run --files <both files>` passes (machine-local-file guard
  skipped, both gitleaks hooks passed). The target has no formatter or linter configured.
  The new lines are ≤100 columns, matching the file.

## Self-refutation

- **(a) Genuine red? Yes.** With the production hunk reverted (the C4 red leg reverts it in
  place), the new cell's claude leg fails on the `PATH` mismatch, and the existing
  `:1469` claude cell fails with the issue's exact assertion. The red does not depend on
  this host: the new cell builds its own trusted layout, so it also reds on a host with no
  install.
- **(b) Production path? Yes.** The cell calls the real `leaves.run_publish` through
  `_real_publish`. `_invoke` is never replaced in this class (class docstring, `:927`).
  `sandbox_bin_dir` runs for real and decides trust: ownership, a lone `bwrap`, executable,
  and the same bytes as `SYSTEM_BWRAP`. Only `os.stat`'s `st_uid` is faked, and only for
  the two layout paths. The probe is the real `git --version` call made by
  `_publisher_git_refusal`, recorded by a wrapper git that `exec`s the real git for every
  other call.
- **(c) Fixture includes the fault? Yes.** The fault is a trusted sandbox-bin that `_invoke`
  prepends and the check does not. The fixture is exactly such a trusted layout, and the
  leaf's recorded `PATH` shows it was prepended: the claude leg asserts the dir is present.
  A layout that failed the trust check would make both `PATH`s equal and the leg would go
  vacuously green. The presence assertion rules that out.

## Ruled out

- **Test-only neutralisation of `SANDBOX_BIN_DIR` in `PublisherLeafEnvironment`** (the
  issue's option 1). The brief puts it out of scope. It hides the mismatch, production
  would still vet a different git from the one it runs, and C4 would exit 77.
- **Prepending for every family.** That would ignore `settings_scope_argv`. Leg (a2) fails
  it.
- **Handing `_invoke` a precomputed spawn env** to close the re-read window. That changes
  the interface, which the brief puts out of scope (see the residual).

## Named residual (not closed, not gated)

`sandbox_bin_dir()` reads the filesystem again on every call (`leaves.py:686-713`). The
check's evaluation (`:10261`) and `_invoke`'s (`:840`) are therefore two separate reads.
If a `make sandbox-install` or a bubblewrap upgrade lands between them, the two `PATH`s
can differ. Closing this would mean passing a precomputed spawn environment into `_invoke`,
an interface change outside this slice. The code comment at `:10255-10257` says the same.
