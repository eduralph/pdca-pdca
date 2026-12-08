# Advisory code review — issue_1054 (claude builder seeded sandbox)

Lenses: correctness bugs the patch introduces, and reuse/simplification/efficiency. Line numbers are on the patched target (`$PDCA_TARGET`). I am advisory and gate nothing.

## Gate evidence read

- **C4 (`gate-logs/C4-verify.log`).** Every suite is red pre-fix (errors or failures in each) and green post-fix. The new file ran 61 tests, 1 skipped (the opt-in live cell). Nothing to add.
- **T3 (`gate-logs/T3-suite.log`).** Red, but both failures are the pre-existing publisher-PATH red that the brief puts out of scope: `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`['PATH'] != []`), and the root suite's `test_render_then_slice`, which fails because that same rendered suite fails. Neither comes from this diff.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:4850` (`_unconfinable_builder_argv`) and `:4929` (`_builder_sandbox_hold`): nothing requires a seeded claude builder to run headless. The launch always hands the agent over as a file path (`--agents <out>/.claude/agents.json`, `leaves.py:5485`). The brief's own `claude --help` evidence says that file form holds only "with --print". `_unconfinable_argv` allows an argv with no `-p`/`--print`, and nothing checks `builder.interactive`. A `[leaves.builder]`, variant or rung with `interactive = true` (or an argv without `-p`) therefore passes the screen and spawns through the interactive branch (`leaves.py:798`). There `--agents <file>` may not resolve `builder`, so the agent's guard hook would not load, which is the STOP-discipline guard this change exists to deliver. Fail closed in the hold: refuse a claude builder that is `interactive` or whose argv lacks `-p`/`--print`. Add one red cell for each case.
- `template/src/pdca_harness/leaves.py:5487-5492`: the ignored-`[families.<key>]` computation repeats `_note_ignored_overrides` (`leaves.py:7299`): the same `[k for k in table if k in vars(pinned) and k != "name"]`, with a near-identical message. Only the wording differs ("for this Check leaf" against "for the Do builder"). A `role` or `who` parameter on the existing helper would keep the two in step. Reuse nit, P3.
- `template/src/pdca_harness/leaves.py:4850-4870`: the builder-specific `--add-dir` loop is redundant as a gate. `_unconfinable_argv` (called right after it) allows only a fixed set of options, so it already refuses any `--add-dir`. The loop only gives a clearer message. That is fine to keep, but a comment saying it exists for the message would stop a later reader treating it as the enforcement point. P3, no action required.
- `template/src/pdca_harness/leaves.py:2974-2976` (`_drop_output_dir`): `only_if_empty` used to be an atomic `out.rmdir()`, which could never remove content. It is now check-then-`shutil.rmtree`: `_builder_left` decides there is nothing of the builder's, then the whole tree is removed. Between the two, a straggler process the builder left running (a backgrounded Bash child on an interrupt path) could write work that is then deleted unseen. The window is narrow and the old code had no seed to account for. Noted for awareness, P3, no change proposed.

## Checked and clean

- **Partial state.** `_builder_launch` runs inside `_do_build_launch`'s pre-launch `try`, whose `except BaseException` drops the output directory (`leaves.py:5797`, `:5830`). A seed that fails part-way leaves nothing and counts no attempt.
- **Fail-closed reads.** `_instance_rules` refuses a dangling link, a non-regular file, an unreadable file, malformed JSON and hooks before the best-effort `_seed_sandbox_settings` read. `_builder_agent` refuses anything outside the stock shape.
- **Hook delivery.** The delivered hooks are built from the `_STOCK_HOOKS` constant, never from parsed text, so a misread front-matter cannot deliver a hook.
- **Seeded-output exemption.** `_builder_left` with `seed=None` reduces exactly to the old "any entry keeps it" rule for non-claude builders.
- **Doctor and hold.** `_builder_sandbox_expected` and `_builder_sandbox_hold` key on the same `cfg.profile(...).name == "claude"` test, and the hold reuses `doctor._SANDBOX_DEPS`, `_have`, `_nested_userns_probe` and `_USERNS_FIX` with no second probe.
- **Template and docs.** `template/pdca.toml.jinja` documents `sandbox = false` and writes `{{ cli_name }} doctor`. The `builder.md.jinja` comment stays a full-line comment that the stock-shape reader ignores.

<!-- pdca:leaf-complete -->
