# Adversarial review — issue_1030 (claude builder: seeded, fail-closed sandbox)

I tested this on copies of the pre-fix (`HEAD`) and patched trees, extracted into the advisory sandbox. Every case below runs through the production path: `driver.advance` from PLANNED, with only `_invoke_leaf_resilient` faked.

## Refutations

- NEEDS-HUMAN [impl] — **The diff turns the T3 root suite red, and the overall "pass" hides it.** `template/pdca.toml.jinja:521` adds a bare `` `pdca doctor`'s `` to the new `sandbox = false` comment. `tests/test_render_cli_name.py:127` (`test_namespaced_cli_name_reaches_every_rendered_command`) fails on exactly that line in `gate-logs/T3-suite.log`: `pdca.toml:511: # start (`pdca doctor`'s …`. The pre-fix `pdca.toml.jinja` has no bare `pdca doctor`; every other mention there is `{{ cli_name }} doctor`. So this failure comes from the patch. It is not environmental. The T3 row in `check-gates.json` is non-gating, so `overall: pass` lets a red root suite (which render-check runs) through. **Fix:** write `{{ cli_name }} doctor` at `template/pdca.toml.jinja:521`. The other two T3 failures are not the patch's: `test_leaf_workspace_admission.PublisherLeafEnvironment` (a `PATH` mismatch, which `test_render_then_slice` inherits) fails the same way on the pre-fix base when I re-run it.

- NEEDS-HUMAN [impl] — **The carried-hook screen misses relative commands with no slash in them.** `_hook_paths_refused` (`template/src/pdca_harness/leaves.py:4885`) refuses a word only when it contains `/`. These instance hooks are all carried into the seed, and Do launches with call count 1 and no refusal:
  - `python3 guard.py`
  - `python3 -m hookmod`
  - `make hook`
  - `cd "$CLAUDE_PROJECT_DIR" && python3 guard.py`

  Each one resolves against the hook's cwd, the Do output directory. That directory is the builder's own sandbox-writable cwd: only `.claude/` in it is denied. The function's own docstring says hooks run outside every sandbox. So a builder that writes `guard.py`, `hookmod.py` or a `Makefile` into its cwd gets code run unconfined. The brief requires a relative command path to refuse before launch, with a red cell for each spelling. The cell at `template/tests/test_builder_sandbox_claude.py:642-644` only tests spellings that contain `/`. **Fix:** fail closed on any interpreter or `make` operand that isn't absolute, `~` or `$CLAUDE_PROJECT_DIR`-anchored, and on `-m`. Add slash-less red cells.

- NEEDS-HUMAN [impl] — **Hooks in the seeded `builder.md` frontmatter are never screened.** `_seed_builder_project` (`leaves.py:4890-4917`) copies `.claude/agents/` verbatim and only checks that `builder_guard.py` exists (`:4904`). `_hook_paths_refused` is applied to `instance.hooks` only (`leaves.py:5006`), meaning the settings files and not the agent. I put `command: python3 "$CLAUDE_PROJECT_DIR/scripts/lint.py"` (or `sh scripts/lint.sh`) in the instance's `builder.md` hooks. Do launched, and `scripts/` doesn't exist in the seed. Under `--agent builder` that hook runs outside the sandbox. It runs whatever the builder writes at `<output dir>/scripts/lint.py`, which its sandbox allows. This is the same class the brief's "Carried hooks" criterion fences off, reached through the one file the claude builder always loads. **Fix:** run the frontmatter `hooks` of the seeded `builder.md` through the same screen.

- NEEDS-HUMAN [human] — **The builder loses its cwd-relative way to the instance docs its own role body tells it to read.** `template/agents/builder.md.jinja:71` and `:83` say to find the project's runner in `pdca.toml` / `docs/INTEGRATION.md`. These are relative paths that used to resolve because the cwd was the instance root. The cwd is now `<instance>.pdca-do/<bundle>-XXXXXXXX`, which is outside the instance. Nothing there or above it holds them, and the instance's `CLAUDE.md` (the "Do … your scope" guidance) is no longer on the walk-up either. `_build_prompt` (`leaves.py:5348`) names the bundle, the worktree and the output directory, but never the instance root. A sandboxed builder can still read those files, but only if it guesses the path from `$PDCA_DO_OUTPUT`. The brief only covers reading the bundle. A human should decide whether to name the instance root (read-only) in the prompt, or accept a builder that can't find its configured runner.

- NEEDS-HUMAN [human] — **The gated suite proves the seed's JSON, not that the sandbox holds.** All of C4 asserts settings and argv shape against a faked builder. It cannot show that Claude Code honours:
  - the gitignore character-class patterns `_all_but` writes (`leaves.py:4729`);
  - a `permissions.blockWritesOutsideWorkingDirectories` key (`leaves.py:4956`), which I can't find in Claude Code's documented settings;
  - the `Edit`-deny → bwrap merge.

  Only `RealClaudeSandbox` can show those. I didn't run it: it makes real model calls, and `build-notes.md` (where the brief requires its pasted output) was withheld from me. `claude`, `bwrap` and `socat` are present on this host. The verdict on actual confinement is provisional until the brief-mandated sign-off run passes. A skip doesn't count.

## Attempted, could not refute

- **Red→green evidence.** `gate-logs/C4-verify.log` red leg: every new cell fails with an `AssertionError`. That includes `leaves._sandbox_host_problem does not exist`, raised by the test's own `_new` helper. None fails with an ImportError or a setup error. The two cells green in both legs are the live-cell opt-in checks, which are not claimed red. The green leg re-ran clean here: 39 tests, 1 live skip. C5: the tests drive `driver.advance` / `leaves.do_build`, not a copy.
- **Argv screen** (`_unconfinable_builder_argv`, `leaves.py:4597`). I tried `--add-dir=`, a relative `..` (from the hold's stand-in cwd it reads the same as from the real output directory), `~`, a second variadic value, a repeated `--permission-mode` with `bypassPermissions` last, and a `-`-leading `model`/`agent` key. All are refused. Variants and escalation rungs are screened via `select_builder` before any write (`do_build`, `leaves.py:2549`).
- **Rollback and staleness.** A refusal inside `_builder_launch` drops the output directory (`leaves.py:5197`). The hold runs before the lane lock, any git, and attempt counting. Siblings created after launch are covered by patterns, and the base is not in `allowWrite`.
- **Opt-out, doctor and macOS gate.** `sandbox = "false"` fails toward on, with a note. Opt-out prints one `ran unconfined … claude` line and never probes. On `darwin`, doctor prints no bwrap, socat or userns rows.
<!-- pdca:leaf-complete -->
