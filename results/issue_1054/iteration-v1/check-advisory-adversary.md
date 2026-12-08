# Adversarial review — issue_1054 (claude builder: seeded sandbox, output-dir cwd)

Scope: `patch.diff` against the target at `$PDCA_TARGET`, `brief.md`, `check-gates.json` and `gate-logs/`. I re-ran `tests.test_builder_sandbox_claude` on the patched tree: 61 tests, OK, 1 skipped (the live cell). I checked the CLI behaviour below against the installed `claude` 2.1.337: its `--help` and the error strings in its binary. Nothing was launched against a model.

## Refutations

- NEEDS-HUMAN [impl] — **An interactive claude builder can no longer run, and Do does not refuse it before launch.**
  - **The flag.** `_builder_launch` always hands the agent as a file: `--agents <out>/.claude/agents.json` (`template/src/pdca_harness/leaves.py:5485`).
  - **The CLI.** `claude` 2.1.337 accepts a file path there only with `-p`. Its binary holds the error `Error: --agents takes a JSON object, or a file path only with --print (-p). Pass the agents as inline JSON, or run with -p to read them from a file.`
  - **No check stops it.** Neither `_unconfinable_builder_argv` (`leaves.py:4850`) nor `_builder_sandbox_hold` (`leaves.py:4929`) looks at `leaf.interactive` or requires `-p` / `--print`.
  - **Repro.** Use `[leaves.builder] interactive = true`, or a variant/rung that inherits it (`leaves.py:2155`), with argv `["claude", "--agent", "builder", "--permission-mode", "acceptEdits"]`. The screen returns `''` (checked).
  - **What happens.** The launch runs `_invoke`'s interactive branch, which returns without checking the exit code (`leaves.py:798-835`). The attempt is already counted (`leaves.py:5823`). Do then prints "the builder exited 0 but left no patch.diff", and the bundle stays PLANNED.
  - **Impact.** Every such Do is a silent no-op that uses up an attempt. docs 04 still treats an interactive builder as a real configuration (`docs/04-do.md:371`, `:683`), and before this patch it worked: `--agent builder` was resolved from the instance root.
  - **Fix.** Either refuse an interactive claude builder in `_builder_sandbox_hold`, or pass `--agents` as inline JSON when `leaf.interactive`. Add a gated cell for it.

- NEEDS-HUMAN [impl] — **`--setting-sources ""` does not turn off MCP servers, and the argv screen lets an MCP tool through.**
  - **The flags.** The driver's delivery is only `_BUILDER_SCOPE_ARGV = ("--setting-sources", "")` (`leaves.py:4743`). It has no `--strict-mcp-config`.
  - **What the CLI says.** On 2.1.337, `--restricted` "ignores user, project and local settings files … add --strict-mcp-config to skip MCP servers too". The MCP loader reads the user scope from the global config (`~/.claude.json`, or `$CLAUDE_CONFIG_DIR/.claude.json`, via `y("user")`). It does not check which setting sources are on.
  - **Failing case.** The operator has a user-scope MCP server (for example `claude mcp add --scope user fs -- … server-filesystem /`).
    - That server starts for every builder session, outside the Bash sandbox.
    - Its tools are not covered by the `Edit` denies or by `blockWritesOutsideWorkingDirectories`.
    - The argv screen checks option names only, not the values of `--allowedTools` (`leaves.py:7196-7197`, `:4870`). So `--allowedTools "Read,Edit,Write,Bash,Grep,Glob,mcp__fs__write_file"` passes the screen (checked: `''`). The builder can then write into the bundle through MCP.
  - **Why it matters.** This breaks the brief's invariant that "what code it runs beyond its own tool calls is decided only by the driver's seed … no argv the instance … supplies can widen it".
  - **Fix.** Add `--strict-mcp-config` to the builder's scope argv, refuse `mcp__*` in `--allowedTools` / `--allowed-tools` values for a builder, and add a cell for each.
  - **Caveat.** This was not run live; it rests on the CLI's own help text and the loader code.

- NEEDS-HUMAN [impl] — **The live cell runs an argv the stock template does not ship, and it never writes to a path that has no deny rule.**
  - **The argv.** `RealClaudeSandbox` launches with `--allowedTools Bash` (`template/tests/test_builder_sandbox_claude.py:1561-1563`). The template ships a bare `Read,Edit,Write,…` allow (`template/pdca.toml.jinja:507`).
  - **The targets.** Every forbidden Write target in the cell is the bundle, which has an explicit `Edit` deny that wins over any allow. So the cell never shows what stops the Write tool from writing a path that is outside the grants and has no deny rule. Examples: the operator's primary checkout `self.primary / "f"` while Do runs in a lane, or another lane's worktree.
  - **What stands there.** Only the new `permissions.blockWritesOutsideWorkingDirectories` (`leaves.py:5362`). The gated suite only checks that the key is present in the seed's JSON (`test_builder_sandbox_claude.py:692`).
  - **What I checked.** The key does exist in 2.1.337 and is read from any settings source, so I am not claiming it fails. The point is that it is unproven against the stock argv.
  - **Fix.** Add one live step: a Write to the primary checkout, under the stock argv.

- NEEDS-HUMAN [human] — **The live cell never ran in any evidence I can see. Its verdict is provisional.**
  - It was skipped in C4's green leg ("Ran 61 tests … OK (skipped=1)", `gate-logs/C4-verify.log`) and in my own re-run. `build-notes.md`, where Do must paste it, is withheld from me.
  - **Why it matters.** None of the gated cells shows that the sandbox actually enforces anything. Real enforcement is shown only by `RealClaudeSandbox` (`test_builder_sandbox_claude.py:1535`), including that `--setting-sources ""`, `--agents` file resolution and the agent's guard hook behave as the brief claims.
  - **What sign-off needs.** Under the v7 ruling, sign-off must not accept until the human re-runs `PDCA_TEST_LIVE_SANDBOX=1 … tests.test_builder_sandbox_claude.RealClaudeSandbox` and it passes.

- NEEDS-HUMAN [impl] — **Partial state (rubric class): checks that need only the config run after the lane is set up, not in the pre-lock hold.**
  - These refusals depend on nothing but the config: a missing or non-stock `builder.md`, malformed instance settings, settings that register a hook, and a missing guard file. They are raised in `_seed_claude_builder` (`leaves.py:5406-5407`).
  - That runs from `_builder_launch` (`leaves.py:5797`), which comes after `worktree.ensure` has created or reset the lane (`leaves.py:5738`) and after the output directory is made.
  - `_builder_sandbox_hold` (`leaves.py:2734` → `:4929`) runs "before the lane lock and any git" and could raise all of them first.
  - Low severity (P3): no attempt is counted and the bundle stays PLANNED.

## Refutation attempts that failed

- **C4 tautology / wrong-reason red.** All 60 gated cells in the new file fail on revert with `AssertionError` (failures=99 across subtests, errors=0). The only cell that did not is the skipped live cell, so the red→green holds.
  - The adapted older suites (`test_build_error_log.py`, etc.) go red only through an `AttributeError` on patching `_sandbox_host_problem` in `setUp`. They add no falsification evidence, but they are regression guards, not the bundle's proof.
- **Smuggling a hook through `builder.md` front-matter.** Not possible. The delivered hooks are always the constant `_STOCK_HOOKS` or nothing (`leaves.py:5232` onwards), and anything the parser cannot classify refuses.
- **Getting past the argv screen with `--add-dir=`, `--settings`, `--bare`, `--plugin-dir`, `--mcp-config` or `--dangerously-skip-permissions`.** All are refused by the allowlist (`leaves.py:7192-7197`).
- **`blockWritesOutsideWorkingDirectories` being a made-up key.** It is real in 2.1.337.
- **T3 red caused by this diff.** No. The only failure is the pre-existing publisher `PATH` test (`test_leaf_workspace_admission`, claude/interactive), which the brief puts out of scope. The root `test_render_then_slice` fails on that same inner failure.

<!-- pdca:leaf-complete -->
