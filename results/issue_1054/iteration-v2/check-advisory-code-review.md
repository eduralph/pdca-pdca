# Advisory code review: issue_1054 (claude builder seeded sandbox), iteration 2

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every line is cited on the patched target at `$PDCA_TARGET`.

**Verdict: I found no correctness defect in this diff. The only findings are small reuse nits, none of them NEEDS-HUMAN.**

What I checked and found sound:
- **Single entry point.** The hold `_builder_sandbox_hold` runs before the lane lock and `worktree.ensure` (`template/src/pdca_harness/leaves.py:2735`). `_do_build_command` has a single caller (`leaves.py:2762`), so no other path reaches the launch without the argv screen, the headless check or the instance-config check.
- **No later flag re-enables settings.** The built-in claude profile's `settings_scope_argv` (`--setting-sources project`) is appended only at explicit call sites (for example `leaves.py:8844`), never by `_invoke`. So nothing appended later overrides the builder's `--setting-sources ""` (`leaves.py:4769`).
- **The base seed fails closed.** `_seed_sandbox_settings(confined=True)` raises `_LeafNotSpawned` on failure rather than returning `False` (`leaves.py:7720-7727`). `_seed_claude_builder` maps that to a refusal before launch, and `_seed_record` reads every seeded file back.
- **Output-directory cleanup is unchanged for other families.** `_drop_output_dir(only_if_empty=True)` changed from `rmdir` to `_builder_left` followed by `rmtree`. With no seed (non-claude families), `_builder_left` treats every entry as the builder's, so the old behaviour holds. A symlink the builder planted reads as `("?",)` through `O_NOFOLLOW` (`leaves.py:3013-3015`) and is kept.
- **The deny patterns are well-formed.** For every `_PORTABLE` character, `_class_without` never puts `] \ * ?` at the end of a range. The JSON output is ASCII-escaped, so no lone surrogate reaches the file.
- **Copy-in ignores the seed.** `_bring_in` copies only Do-owned names, so the seeded `.claude/` and `.pdca-tool-cache/` never reach the bundle.
- **Iteration-1 carry-forward items have cells:**
  - MCP tools in argv, variant and rung;
  - `interactive` builders and argv without `-p`, including inherited variants and rungs;
  - the EACCES read-back cell (`template/tests/test_builder_sandbox_claude.py:1100`);
  - lane-lock and `ensure` counters for the pre-lock hold;
  - a live-cell step that writes to the primary checkout.
- **T3 gate.** Both reds in `gate-logs/T3-suite.log` are the same `test_leaf_workspace_admission.PublisherLeafEnvironment` PATH failure (`['PATH'] != []`). That is the pre-existing publisher PATH red, which the brief puts out of scope. The rendered-instance `test_render_then_slice` failure is the same test running inside the instance. Nothing in that log traces to this diff.

Findings (advisory, non-blocking):

- **Reuse:** `template/src/pdca_harness/leaves.py:5601-5606` re-implements `_note_ignored_overrides` (`leaves.py:7414`). It runs the same `k in vars(pinned) and k != "name"` filter and prints the same kind of one-line note, with only the subject changed ("for the Do builder" instead of "for this Check leaf"). Passing the subject (or a whole suffix) as a parameter would keep one owner for that note, so its wording cannot drift between the two sites.
- **Reuse:** `template/src/pdca_harness/leaves.py:4922-4925` repeats the `_LEAF_VALUE_KEYS` "opens with `-`" check from `_check_leaf_confinement` (`leaves.py:7454-7457`), with the same message. A small shared helper would serve both. The loop that walks `--opt V…` values in `_option_values` (`leaves.py:4867`) also overlaps the value walk in `_unconfinable_argv`. That is acceptable, since it only runs after `_unconfinable_argv` has accepted the argv.
- **Nit (prompt wording):** `template/src/pdca_harness/leaves.py:6133-6137` adds the instance-root sentence ("READ-ONLY to you, as is the bundle directory … your working directory does not load them") to every builder's prompt, not only the claude one. For a non-cwd-discovery family the sentence is true as an instruction. However, the launch still grants the bundle as an extra writable root (`_builder_launch`'s last branch, #230), and "your working directory does not load them" describes claude's project memory. It is harmless, but the sentence could be limited to `cwd_discovery` builders if precise wording matters.

<!-- pdca:leaf-complete -->
