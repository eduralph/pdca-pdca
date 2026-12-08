# Advisory code review — issue_1054 (builder-sandbox-claude-seeded-policy)

Lenses: correctness bugs the patch introduces; reuse, simplification and efficiency. The line numbers are from the patched target at `$PDCA_TARGET`. This review is advisory and does not gate the bundle.

I traced the claude launch path end to end (`_builder_sandbox_hold`, then `_seed_claude_builder`, `_seed_record`, the attempt-1 and per-retry `_seed_changed` checks, `_invoke_leaf_resilient(profile=launch.profile)`, and `_drop_output_dir(seed=…)` / `_bring_in(seed=…)`). I found no defect on that path:

- `env` is the same object from the time `_builder_launch` mutates it to the spawn.
- `_seed_sandbox_settings` writes only `.claude/settings.json`, so `_seed_record` covers everything the driver seeds.
- Seed failures before launch drop the output dir.
- The `between` / `unseeded` / default reason chain at `leaves.py:~6125` binds correctly.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:5730`: a non-claude `cwd_discovery = true` builder now runs from its output dir and is granted only the edited tree (`[flag, edit_root]`). It does not get the bundle `d`. Under the old cfg.root cwd it could read the bundle, and the non-cwd-discovery branch (`:5739`) still grants it. For a family whose grounding flag also bounds what its file tools can read (gemini's `--include-directories`, a case the brief names: "a codex/gemini override"), the prompt's `Read {d}/brief.md` now points outside every workspace dir. The builder can lose its brief. Grant `d` read-only where the family allows it, or add it beside `edit_root` as the other branch does. `test_every_cwd_discovery_family_runs_there_unseeded_and_says_so` (`tests/test_builder_sandbox_claude.py:570`) checks cwd and the unconfined line but not the grants, so it would not catch this. Add one assertion for the gemini subtest.
- Reuse — `template/src/pdca_harness/leaves.py:5698-5703` rebuilds `_note_ignored_overrides` (`leaves.py:7537`) inline: same filter `k in vars(pinned) and k != "name"`, same one-line stderr shape. Only the wording differs ("for this Check leaf" / "for the Do builder"). Give the helper a role/reason parameter so the two lines cannot drift. This is not NEEDS-HUMAN.
- Minor correctness, not NEEDS-HUMAN — `template/src/pdca_harness/leaves.py:5408` drops full-line `#` comments and blank lines before the structure pass. The `description: |` / `>` block reader (`:5441`) then rebuilds the text from what is left. So a block-scalar line that begins with `#`, or a paragraph break in a `|` block, quietly disappears from the delivered `description`. This is safe because no hook or key can come in that way, and the brief treats the text as opaque. Still, the text delivered is not what the file says. One option is to collect raw lines for a block value, not filtered `fm` entries.

## Gate evidence (for context, not a finding)

- T3 `fail` (`gate-logs/T3-suite.log:1466`, `:3495`) is `test_leaf_workspace_admission.PublisherLeafEnvironment…` (`['PATH'] != []`). The root-suite red at `:83` (`test_render_then_slice`) is the same publisher test failing inside the rendered instance. The brief lists this as "T3's pre-existing publisher PATH red", out of scope. This diff does not cause it.
- C4 and host-ci-docs pass. C5 passes: the added suite imports `pdca_harness`.

Otherwise the diff is clean on both lenses.
<!-- pdca:leaf-complete -->
