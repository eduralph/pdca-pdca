# Advisory code review: issue_1030 (claude builder seeded sandbox)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every citation is on the patched target at `$PDCA_TARGET`. I found no P1 or P2 correctness defect. What follows are P3 cleanups and one observation, and none needs a human decision.

## Gate evidence checked

- T3 `fail` (`gate-logs/T3-suite.log`): the patch did not cause it. The root suite's `test_render_then_slice` runs the rendered instance's driver suite (`/tmp/tmpsecleaw7/out/tests/...`). Both reds are the same `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` `['PATH'] != []` failure. The v2 sign-off already ruled that publisher PATH red pre-existing and out of scope. The patch touches no publisher or env-PATH code.
- Hermeticity of the new pre-launch probe (`template/src/pdca_harness/leaves.py:4676`): every suite that drives a claude command builder through `do_build` fakes `doctor._nested_userns_probe`:
  - `test_builder_sandbox_claude`, `test_build_error_log`, `test_builder_retry`, `test_builder_sandbox`, `test_do_confine`, `test_do_input_hold`, `test_evidence_provenance`, `test_loop_escalation` and `test_terminal_error_classification`.
  - The other suites that mention a claude leaf (`test_driver_slice`, `test_leaf_workspace_admission`, and others) use it as reviewer or publisher, not as a `do_build` builder.
  - So a CI host without `bwrap` will not turn the existing suites red (rubric: "Tests CI does not run").

## Findings

- `template/src/pdca_harness/leaves.py:5532`: **reuse (P3).** In `_builder_launch`, `ignored = [k for k in (cfg.families.get(key) or {}) if k in vars(spawn) and k != "name"]` repeats the filter in `_note_ignored_overrides` (`leaves.py:7098`, `:7101`) line for line. Only the message differs ("for the Do builder" against "for this Check leaf"). A `role` / `subject` parameter on `_note_ignored_overrides` would give both one implementation, so the two notes cannot drift (for example if a profile field is later exempted).
- `template/src/pdca_harness/leaves.py:4598`: **minor correctness / simplification (P3).** `_option_values` treats every option as a list option: after `--permission-mode` it takes every following non-option word as a value. `--permission-mode` is a single-value option (`_CLAUDE_VALUE_OPTIONS`, `leaves.py:6993`). Today this does no harm, because `_unconfinable_argv` runs first and refuses any stray positional. If that ordering changes, a stray word would be reported as a bad permission mode instead of a positional. Either take exactly one value for the options in `_CLAUDE_VALUE_OPTIONS`, or say in the docstring that this relies on `_unconfinable_argv` having passed (the docstring hints at it but does not say so).
- `template/src/pdca_harness/leaves.py:2730` / `:4559`: **edge (P3).** `_builder_left` / `_SEEDED` are family-blind. Any builder's output directory that holds only a `.claude/` or `.pdca-tool-cache/` counts as empty and is `rmtree`'d by `_drop_output_dir(..., only_if_empty=True)` (`:2742`). Two cases can lose builder output this way:
  - a non-claude builder that wrote only into a `.claude/` of its own;
  - a claude builder with `sandbox = false`, whose Bash is not OS-confined and can write under the seeded `.claude/`.
  The bundle's state is not touched, but output kept "for the report" can be lost. Keying the exemption on what the driver actually seeded for this Do (it knows whether it seeded) would close this.
- `template/src/pdca_harness/leaves.py:4642` / `:4676`: **observation, in brief scope (no action asked).** The pre-launch hold reuses #950's nested-userns probe only, as the brief requires ("does not add a second one"). That probe checks `bwrap`/`unshare`, not `socat` (`doctor.py:187`, `_SANDBOX_DEPS`). On a Linux host with `bwrap` but no `socat`, Do still launches. The seeded `failIfUnavailable: true` then makes Claude Code refuse to start, so it still fails closed, but as a counted, retried builder failure rather than a refusal before launch. `doctor` does flag the missing `socat` as REQUIRED.

## Checked and clean

- Rubric "Partial state on failure":
  - Every seed, screen and nesting refusal in `_seed_claude_builder` / `_builder_launch` runs inside `_do_build_command`'s pre-launch `try`, whose `except BaseException` drops the output directory. `_builder_sandbox_hold` runs before the lane lock and any git (`leaves.py:2548`).
  - Nothing is written into the primary `.git`: `_git_denies` denies by spelling only.
- Rubric "Fail open only where the design says so":
  - The config key fails toward ON (`config.py`, `builder_sandbox = _bsb is not False`).
  - A probe exception, an unlistable output base, unreadable instance settings and a frontmatter that cannot be read all refuse Do.
  - The opt-out alone degrades, and it says so on stderr.
- Rubric "Hand-written Markdown parsing": `_frontmatter_hooks` matches only the exact closing `---`. Keys are matched as whole keys (`_FM_KEY`), and quoted values are treated as strings (`_FM_QUOTED`), which fixes the v2 false refusal. YAML line breaks are honoured.
- Rubric "Template and rendered output stay in step": the new `[leaves.builder] sandbox` key is in `template/pdca.toml.jinja` with `{{ cli_name }} doctor`. The `builder.md.jinja` comment and docs 09 / 04 change in the same diff.
- Doctor: `_builder_sandbox_expected` uses `_command_leaves`'s role names (`builder`, `variant:`, `escalation:`), which match `doctor.py:450-467`. The `bwrap` / `socat` rows are Linux-gated with a `darwin` cell.
- C4 is green and was red before the fix. C5 is green.

<!-- pdca:leaf-complete -->
