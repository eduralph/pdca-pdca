# Adversarial review — issue_1054 (claude builder confinement)

Here is what I tried to break and how each attempt came out. Line numbers point at the patched target at `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [impl] — **A guard file that ships without its registration launches with no guard and no shim.** The unregistered guard file is still seeded, which does nothing. `template/src/pdca_harness/leaves.py:5427` refuses only one mixed state: a registration with no guard file (`hooked and not guard.is_file()`). The opposite state gets through. When `.claude/hooks/builder_guard.py` exists but `builder.md` has no `hooks:` block, `:5433` does not return early and the guard bytes are seeded. The agent goes out with no `hooks` key. Claude is `native_guard=True` (`families.py:101`), so `leaves.py:5866` adds no `gh` PATH shim either. The builder then runs with no STOP enforcement at all, and no line says so.
  - **Reproduced:** I called `_builder_inputs` on an instance with that file and a `builder.md` with no hooks. It returned `hooked=False`, `agent.hooks=None`, `guard seeded=True`.
  - **How it happens:** an operator edits `builder.md`, a `copier update` merge drops the hooks block, or a re-render with `ship_merge_guard` switched off leaves the old guard file behind.
  - **Why it should refuse:** the brief's case table has no row for this state. The brief says "Every cell not listed refuses before launch", "No hook is ever carried or silently dropped", and, for guard-off, "nothing is seeded in the hook's place".
  - **Scope of the gap:** network is off under the sandbox by default. But an instance that grants `api.github.com` (#277's `allowedDomains`, which the seed carries over), or runs with `sandbox = false`, could then run `gh pr ready` with nothing to stop it.
  - **Fix:** in `_builder_inputs`, refuse when the guard file is there and `hooked` is false, naming both files. Add one red cell next to `test_the_guard_off_rendering_launches_with_no_hook_and_seeds_none` (`tests/test_builder_sandbox_claude.py:919`).

- NEEDS-HUMAN [human] — **Real enforcement is unproven in my inputs; this verdict is provisional.** Every gated cell fakes `_invoke_leaf_resilient`. So C4 shows the driver writes the right argv and seed, not that Claude Code enforces them. Four things rest only on `RealClaudeSandbox`, whose output is in the withheld build-notes:
  - `blockWritesOutsideWorkingDirectories` is the only thing between a bare `Write` allow and the primary checkout;
  - `--strict-mcp-config` keeps out claude.ai connectors;
  - the `--agents` hook fires;
  - the `_all_but` bracket classes, which hold raw code units from U+0001 to U+FFFF, parse in Claude Code's rule matcher. No live step writes into a sibling Do output directory, so nothing exercises these patterns at all.

  I did not run the live cell: it makes real model calls on the operator's account. Per the brief, the human's passing re-run at sign-off settles this.

- NEEDS-HUMAN [human] — **The driver checks the seed's bytes, not that Claude Code loaded them.** The comment at `leaves.py:5560-5562` admits that under `-p` Claude Code "ignores, without a word, a settings file it cannot load". The readback at `:5564` proves the bytes on disk. It cannot prove the CLI accepted the schema, the raw-code-unit rules, or a key that might be new to that CLI version. Claude Code auto-updates, so a later release that rejects a key or changes how `--agents <file>` is read could quietly drop the sandbox, the denies or the guard. The template argv allows `Edit,Write,Bash`, so the builder would then run fully unconfined, and Do would print no `ran unconfined` line. The live cell catches this only when someone re-runs it.
  - **Option:** a cheap per-Do check of the stream's `init` event (`agents` contains `builder`; `mcp_servers == []`) would catch part of this.
  - **Decision needed:** whether to add a runtime check, or accept "live cell at sign-off" as the only guard. That is a scope call.

- P3, not blocking; a follow-up issue settles it per the rubric. **A gemini (or other workspace-restricted) builder with a `cwd_discovery = true` override can no longer reach its brief through its file tools.** `leaves.py:5627` grants such a builder only `edit_root` and runs it from the output directory. Before, it ran from `cfg.root`, which holds the bundle. Gemini's file tools read only inside workspace directories (`--include-directories`), so `{d}/brief.md`, which the prompt tells it to read, is outside every one of them. Granting the bundle would make it writable (#230's trade-off), so fixing this is a design question.

## Attempts that did not refute the fix

- **C4 red→green.** The red leg (`gate-logs/C4-verify.log:1730-3397`) fails all 73 non-live cells of the new file with `AssertionError`s, for the right reasons: launched `1 != 0`, no settings handed over, `_sandbox_expected` False. The other edited suites error on the missing `_sandbox_host_problem`, but they are not the falsifiability evidence. The green leg passes, with only the live cell skipped.
- **Host-dependent tests.** I re-ran the whole driver suite (3532 tests) with `doctor._have` answering False for `bwrap` and `socat`, as a CI runner without them would. No new or edited cell relied on the real host. The only failures were #950's own install tests (an artifact of my global patch) and the pre-existing publisher PATH red.
- **T3.** Both failures (`gate-logs/T3-suite.log:1466`, `:3495`) are the pre-existing `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` PATH red, which the brief puts out of scope.
- **Argv screen.** It is an allowlist (`_unconfinable_argv`, `leaves.py:7356`), so `--plugin-dir`, `--mcp-config`, `--input-format`, `--` and `--settings` given as an option's value all refuse. Upper-case `MCP__X`, `--permission-mode=auto` and an unknown `--agent` also refuse. The built-in profile adds no second `--setting-sources`: `_invoke` adds no `settings_scope_argv` for a builder.
- **Hold placement.** It runs for every command builder, on the variant or rung `select_builder` chose (`leaves.py:2735`), before the lane lock. The attempt is counted only after `_builder_launch` (`:5938`).
- **Front-matter reader.**
  - A `hooks:` text nested in a `description: >-` block turns into description text, and no hook is delivered.
  - A flow `model: [a]`, `description: a: b`, a YAML anchor, a BOM and a `permissionMode` key all refuse.
  - A second hook entry, or a continuation line on the command, falls inside the block and refuses.
  - Whatever the reader misparses, the hooks delivered are only the `_STOCK_HOOKS` constant.
- **Lane git.** A planted `.git/commondir` in no-lane mode is not denied by spelling (`_GIT_DENIED_IF_THERE`), but #1029's post-builder redirect check owns that. `config.worktree`, `hooks/` and `modules/` are denied, and the common dir's `refs/` and `packed-refs` are never granted.
- **Seeded-output exemption.** `_content` gives a directory's type and mode bits only, with no mtime. So the builder adding and then deleting a file under `.claude/` does not count as a leftover, while any new or changed entry does.
<!-- pdca:leaf-complete -->
