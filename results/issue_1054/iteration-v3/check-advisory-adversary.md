# Adversarial review: #1054, iteration 3 (claude builder seeded sandbox)

Lens: try to refute the three iteration-2 fixes and the launch surface this diff changes. I read only `patch.diff`, `brief.md`, `check-gates.json` and `gate-logs/`. Every `path:line` is on the patched tree at `$PDCA_TARGET`. Every case below was driven through `driver.advance` with the suite's own `_Lane` fixture (stock guard-on instance, real git lane, only the spawn faked).

## Findings

- NEEDS-HUMAN [impl] — **A claude builder that picks no agent launches with the guard handed over but never run, and Do prints nothing.**
  - **Why it gets through.** The agent check at `template/src/pdca_harness/leaves.py:4946` refuses only a *named* agent other than `builder`; an empty one passes. `_role_injection` (`leaves.py:140`) adds `--agent` only when `leaf.agent` is set. The guard is carried by the delivered agent alone: the seeded settings hold no hooks (`template/tests/test_builder_sandbox_claude.py:861`).
  - **Concrete case.** `family = "claude"`, `argv = ["claude", "-p", "--permission-mode", "acceptEdits", "--allowedTools", "Read,Edit,Write,Bash,Grep,Glob"]` and no `agent` key. A variant or rung with `agent = ""` behaves the same.
    - It launches. The spawned argv has `--agents <out>/.claude/agents.json`, whose `builder` carries `hooks`, but no `--agent`.
    - So `builder` is only a subagent definition, and the main session's Bash runs with no STOP guard. Do prints no stderr line about it.
    - Only the merged instance `ask` prefix rules are left. With the sandbox on and no network grant, `gh` can't reach GitHub either, so the exposure is largest under `sandbox = false` or a network grant.
  - **Precedent.** Iteration 2 item 1 made this same outcome (the guard ships but never runs) a refusal (`leaves.py:5488`). This case is a sibling that item 1 missed.
  - **An existing test pins it.** The rewritten `template/tests/test_do_confine.py:105-129` asserts exactly this launch shape (`argv=["claude","-p"]`, no `--agent` in `extra_argv`). Its fixture ships no guard, so it doesn't notice.
  - **Fix.** Either the driver always selects the one agent it delivers (append `--agent builder` to `extra` when neither the argv nor `leaf.agent` names one), or `_builder_sandbox_hold` (`:5009`) refuses such a builder. Add a red cell each for the builder, a variant and a rung.

- NEEDS-HUMAN [impl] — **A non-claude `cwd_discovery` family with `native_guard = true` now runs with no STOP guard at all.**
  - **Why.** `_builder_launch` moves every `cwd_discovery` builder into its output directory with no seed (`leaves.py:5686-5694`). The driver's `gh` PATH shim is still keyed on `native_guard` alone (`leaves.py:5933-5936`, unchanged).
  - **What changed.** `cwd_discovery = true` means the CLI finds its project agents and hooks by walking up from its cwd (`template/src/pdca_harness/families.py:51`). `native_guard = true` means that hook is its STOP guard (`docs/09-configuration-reference.md:195`). Before this diff the builder ran from `cfg.root` and found the instance's `.claude/` hook. Now its cwd holds nothing, and the driver adds no shim in its place.
  - **Concrete case.** `[families.mycli] cwd_discovery = true, native_guard = true`, builder `family = "mycli"`, `argv = ["mycli"]`.
    - It launches in its output dir with `seeded=[]`, no `PATH` override and no `gh` shim.
    - The only line printed is the generic `ran unconfined`, which says nothing about the guard.
    - With `native_guard = false`, the same family does get the shim.
  - **Docs.** `docs/09-configuration-reference.md:194` says such a family "loses the harness root as its discovery root". It doesn't say that the STOP hook goes with it.
  - **Fix.** Give a non-claude `cwd_discovery` builder the shim whatever its `native_guard` (its own hook was found from the root it no longer runs in), or refuse it. Add one cell.

- NEEDS-HUMAN [human] — **The live cell is the only proof that enforcement really happens, and I could not re-run it** (it makes real model calls, and `build-notes.md` is withheld). That covers the real sandbox, `blockWritesOutsideWorkingDirectories`, `--setting-sources ""` and the `--agents` hook firing. `RealClaudeSandbox` (`test_builder_sandbox_claude.py:1999`) is well built: it has controls for both the planted hooks and the MCP server, and the primary-checkout Write is pinned to `_OUTSIDE_RULE`. But on real enforcement this verdict is provisional until the human re-runs it at sign-off, as the brief requires. That gap is a tooling limit, not a refutation.

## Refutation attempts that did not land

- **Retry re-check (iteration-2 item 2).**
  - `prompt_for` re-reads the seed before every retry (`leaves.py:6050`), and attempt 1 is checked after `_take_hold`.
  - `_invoke_leaf_resilient` (`:1024`) only ever retries the same leaf. Rungs come through `select_builder` on a new Do and pass the same hold.
  - Mutation test: with `_seed_changed` forced to `""`, all 4 subtests of `test_a_seed_that_stops_reading_back_after_attempt_1_stops_attempt_2` fail, and its control stays green.
  - The cell runs through the real retry wrapper with only `_invoke` faked, so it is not a tautology.
- **Guard file without registration (item 1).** `leaves.py:5488` refuses before the lane, naming both files. A guard-off render does not ship the file (`copier.yml:34`), so no stock instance trips it.
- **Malformed hooks (item 3).**
  - `_named_hooks` (`:5193`) guards every `.get` and slice with an isinstance check, and the decoder's `RecursionError` is caught.
  - The front-matter `event()` helper always resolves through `fm[k+1]`.
  - I couldn't make either path raise a raw error. And because the delivered hooks are the constant `_STOCK_HOOKS`, a front-matter misreading can't inject a hook.
- **Hold coverage and argv screen.** `do_build` is the only caller of `_do_build_command`, so every command Do passes `_builder_sandbox_hold`. The `_unconfinable_argv` allowlist leaves no path to `--bare`, `--mcp-config` or `--plugin-dir`. `[families.claude]` keys are dropped because the spawn uses the built-in profile.
- **Gates.**
  - C4: the red leg turns every cell of the new file red (154 subtest failures, plus 1 skip, which is the live cell). Every iteration-2 cell is among them.
  - T3: the only failure is the publisher PATH test (`PublisherLeafEnvironment`, `['PATH'] != []`), seen in the root suite through the rendered instance and in the driver suite. That is the pre-existing red the brief puts out of scope, not this diff.

Side effect: my probes imported the target and left gitignored `__pycache__/` folders under `target/template/`, inside this leaf's own scratch root. No source changed.

<!-- pdca:leaf-complete -->
