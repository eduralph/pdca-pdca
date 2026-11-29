# Advisory code review — issue_916 (round 6)

Scope: the round-6 changes (per-folder `projects` denies, HF/Vault dropped from the deny list,
`allowRead` carry-over, family handling and command-position matching, the `[families.other]`
stub, `on_attempt` probe reset). Gates C4, host-ci-docs and T3 are green in `gate-logs/`.
I found one real gap and two small cleanups. The rest of the round-6 code reads correctly:

- `on_attempt` is forwarded through `_LeafHarvest.run`'s `**kw` into `_invoke_leaf_resilient`, not into `_invoke`.
- The `[families.other]` stub (`role_injection = "inline"`) matches the generic default, so it changes nothing but the "declared" status.
- The `allowRead` carry-over checks both directions against the harness denies.
- Only the builder uses `cwd_discovery`, so a Check leaf's own `projects/<cwd>` folder really is created after the seed.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:3497` (`_LAUNCHERS["env"]`) / `:3523` (`_command_words`): `env -S` / `--split-string` is not handled, so a Claude Code leaf launched that way under `generic` or with no `family` is not recognised as claude. It gets spawned with no seeded deny policy and no `--setting-sources project`, which is the exact case round 6 meant to close ("no family at all / `generic` whose command is claude is claude"). Probe against the patched code: `['env','-S','claude -p']` → command words `['env', 'claude -p']`, `_reads_seeded_settings(generic) = False`; `['env','--split-string=claude -p']` → `['env']`, `False` (while `['env','-i','claude']` → `True`). Fix: when `env` has `-S`/`--split-string` (either the separate or the `=` form), split the value with `shlex.split` and keep scanning those words. Add both forms to the `refused` map in `test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned` (`template/tests/test_driver_slice.py`, the `"no family at all, running claude through \`env\`"` row is the model).

- `template/src/pdca_harness/leaves.py:3255-3271` (`_claude_config_read_rules`): the number of `Read(...)` rules now grows with every folder under `~/.claude/projects`, times both spellings, times each home. A long-lived operator home can hold hundreds of these folders, so the seeded `permissions.deny` can run to thousands of entries, and the CLI checks them on every Read call. The behaviour is correct, and the brief only asks for the count in build-notes. Worth one live look at seed size and Read latency on the build host during (h). Not a blocker.

- `template/src/pdca_harness/leaves.py:3153` (`_RULE_UNSAFE`) is applied to entry names read off the disk, but not to the `spelling` prefix (the home or `$CLAUDE_CONFIG_DIR` path) that every rule built in `_confine_credentials` and `_claude_config_read_rules` starts with. A home or config path containing `[`, `]`, `*` or `?` would make each rule a pattern that may not match the literal path. Round 6 fixed exactly this for names; the prefix has the same problem. It is rare (a bracket in a home path), and a mismatch fails open for the Read tool only (`denyRead` paths are not patterns). Cheap to close by running the prefix through the same substitution, or by refusing a home that contains glob characters. Low priority, so no NEEDS-HUMAN tag.

No reuse problems found. The shared `_sandbox_start_account` replaces the plan site's private copy instead of adding another, which is what the brief asked for.

<!-- pdca:leaf-complete -->
