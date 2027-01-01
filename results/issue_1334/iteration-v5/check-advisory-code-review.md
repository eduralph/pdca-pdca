# Advisory code review: correctness + reuse/simplification

Paths are relative to `$PDCA_TARGET`. I read the production diff, docs 03 and the live test class in full. The other doc hunks and most test bodies were only skimmed. The gate logs agree with the rows: C4 is red, then green, and the T3 driver suite ran 4894 tests OK, 6 skipped.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/publisher_confine.py:631`, `template/src/pdca_harness/leaf_confine.py:1773`: **negated deny rules (`Read(!…)` / `Edit(!…)`) are screened in the operator's own files, but not in the two sources the leaf loads.**
  - The patch itself says that `Read(!<path>)` "takes a path out of the rules before it" and could take one out of another file's rules once they share a policy (`leaf_confine.py:1094-1095`). That is why it drops such rules from the operator's settings and names them on stderr.
  - The tracked `.claude/settings.json` accepts any string in `permissions.deny`. `_seed_undoing_argv` looks only at `--allowedTools` / `--allowed-tools`, never at `--disallowedTools` / `--disallowed-tools`.
  - Observed through `leaves.run_publish` with the suite's recording script: tracked `deny: ["Read(!~/.aws/**)", "Edit(!/results/**)"]` starts the leaf, and so does argv `--disallowedTools "Read(!~/.aws/**)"`. Neither prints a line on stderr.
  - Not shown: that Claude Code applies a negation from one source to the `--settings` file's rules. If it does, the Read-tool credential denies and the file-tool write denies can be cancelled. The sandbox's `denyRead` / `denyWrite` for commands would still stand.
  - Nothing in the patch rules this out, and the brief's fail-closed rule covers what the driver cannot show. Suggested fix: refuse the leaf under (f) for a `!` path in either source, naming the rule. Report it in doctor through `_publisher_refusal`, add a cell per source, and add it to docs 03 "When it is not started". If evidence shows that negation stays within one source, record that in a comment instead.

- `template/src/pdca_harness/publisher_confine.py:749` (minor, no action needed for safety): an `additionalDirectories` entry that names one bundle (`results/issue_1`) passes `_publisher_refusal`, so doctor's row is OK. Publish then refuses that bundle with "denying … would deny …/commit-msg.txt too", which does not name the setting that caused it. It fails closed. The message could name `permissions.additionalDirectories`.

**Reuse / simplification / efficiency:** nothing to raise. Moving `_settings_object`, `_edit_rules`, `_option_values` and the argv screen into `leaf_confine.py` removes duplication between the builder and the publisher.

**Checked, no defect found:** the iteration 4 items in code: `filesystem.deny` carried, unknown keys refused, `allowRead` overlap refused, git-dir discovery past an incomplete nested `.git`, and a blank before the bracket in `--allowedTools`. Also that the policy is built from the same overlay, drop set and profile as the spawn, and that failures to build, write or read back the policy all stop the leaf.

**Not verified:** enforcement by the real CLI. `RealClaudePublisher` is opt-in, and the gate logs hold no run of it. One of my probes used the bare name `claude` and so started the installed CLI once. It exited with "Not logged in" before any model call. I repeated that probe with the recording script.

<!-- pdca:leaf-complete -->
