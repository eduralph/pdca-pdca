# Advisory code review: issue_1030 (claude builder seeded sandbox)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every line reference is to the patched target at `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [impl] — `template/pdca.toml.jinja:521`: the new `[leaves.builder] sandbox` comment hard-codes `` `pdca doctor` ``. It should use `` `{{ cli_name }} doctor` ``, as the rest of the file does (for example `:33`, `:45`, `:219`). This patch causes a real T3 failure: `test_render_cli_name.RenderCliName.test_namespaced_cli_name_reaches_every_rendered_command` fails on exactly this line (`gate-logs/T3-suite.log:1493-1509`, `pdca.toml:511: # start (`pdca doctor`'s …`). T3 is not a gating check here, but the host's render suite will fail on it. The fix is one word in the template. The same phrase in the runtime refusal at `template/src/pdca_harness/leaves.py:4673` follows the existing convention in `leaves.py` (`:670`, `:7255`), so it is not a finding.

- The other two T3 failures do not come from this diff:
  - `test_render_and_run.RenderAndRun.test_render_then_slice` failed on a real-model `overloaded_error 529` that retried to exhaustion (`gate-logs/T3-suite.log:83-109`). That is transient infrastructure.
  - `test_leaf_workspace_admission.PublisherLeafEnvironment…` reports a `PATH` mismatch for the publisher leaf (`:1466-1484`). The patch does not touch `_leaf_path`, the publisher or that test.

  I'm noting both so nobody pins them on #1030. They are not findings against this patch.

- Low (P3), no action needed in this PR: `template/src/pdca_harness/leaves.py:4864-4887` (`_hook_paths_refused`) accepts any absolute word in a carried instance hook. Suppose an instance hook names a script by an absolute path inside the tree the builder edits. That tree is writable through `--add-dir` and `sandbox.filesystem.allowWrite`, so the builder could rewrite the script, and the hook would then run it outside the sandbox. The brief only asks for `$CLAUDE_PROJECT_DIR` paths and relative paths to be refused, so this is within the stated scope. A cheap hardening would be to also refuse an absolute word that `_inside()` puts under `edit_root`, a writable git dir or `staging`. If you want it, it belongs in a follow-up issue.

- Reuse and simplification: nothing to fix. The patch reuses the existing helpers rather than copying them:
  - `_unconfinable_argv`, extended with a `list_options` parameter at `leaves.py:6559-6598` without changing what Check-leaf callers get;
  - `_seed_sandbox_settings(..., confined=True)` as the fail-closed base (`:4947`);
  - `_plain`, `_fenced` and `_inside`;
  - `doctor._nested_userns_probe`, called once with no second probe (`:4637-4649`).

  The old cwd branches in `_do_build_command` were folded into `_builder_launch` (`:5043-5097`), which removes duplicated logic rather than adding it.

## Checked, no defect found

- **Fail closed:** before launch, `_seed_claude_builder` (`leaves.py:4976-5040`) refuses when:
  - the output base cannot be listed;
  - the git dirs cannot be read;
  - the agent or guard source is missing, or a copy fails;
  - the instance settings cannot be parsed or a carried hook path is refused;
  - a write root nests inside a denied root;
  - the settings write fails.

  The caller drops the output directory on any pre-launch exception (`_do_build_command`, `except BaseException: _drop_output_dir(cfg, out)`), so a refused Do leaves no partial state behind.
- **Hold placement:** `_builder_sandbox_hold` (`leaves.py:2549`) runs on the selected builder (a variant or an escalation rung), after `_git_hold_before_do` and before the lane lock, any git or any attempt count. The variant and escalation cells in `tests/test_builder_sandbox_claude.py:725-755` show it is the routed backend that gets screened.
- **Output-directory cleanup:** the `only_if_empty` change to `_drop_output_dir` (`leaves.py:2737-2749`) and the `_bring_in` no-patch message (`:3538-3545`) agree. An output directory that holds only `_SEEDED` entries is removed, and anything else is kept. A `_builder_left` `OSError` is swallowed (never-raise contract) or reported as "kept".
- **Config:** `builder_sandbox` (`config.py`) is strict and fails toward on: only the boolean `false` turns it off, matching the doc row and the template comment.
- **Doctor:**
  - The Linux gate on the `bwrap` / `socat` rows (`doctor.py:972-997`) reuses one `linux` flag for those rows and the existing userns row.
  - `_builder_sandbox_expected` honours the opt-out and covers the builder, its variants and its escalation rungs.
- **Tests:** the new test file covers every cell the brief lists, including the `darwin` doctor cell (`:870-883`) and a live cell gated on `PDCA_TEST_LIVE_SANDBOX` (`:1018-1039`, `:1190-1215`). The C4 gate shows them red without the fix and green with it.
<!-- pdca:leaf-complete -->
