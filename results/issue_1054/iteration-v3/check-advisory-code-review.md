# Advisory code review — issue_1054 (builder-sandbox-claude-seeded-policy)

Lenses: correctness bugs introduced by the patch, plus reuse, simplification and efficiency. Every citation is to the patched target at `$PDCA_TARGET`.

**Verdict: nothing a human needs to decide on either lens. No NEEDS-HUMAN items.**

## What I checked and found sound

- **Pre-launch order.** The hold runs before the lane lock and any git work (`template/src/pdca_harness/leaves.py:2735`). It goes through the same `builder` that `_do_build_launch` later launches (`leaves.py:5899`), so the checks and the launch can't disagree about which backend is used.
- **Seed delivery.**
  - The seed is written inside the `try` whose `except BaseException` drops the output directory. A refusal therefore leaves no partial seed behind.
  - The seed is read back once when it is recorded (`_seed_record`). It is read again before attempt 1 and before every retry (`_seed_changed` in `prompt_for`, raised as `_RetryHalt`).
  - `_content` (`leaves.py:3025`) records a directory's type and permission bits too. A `chmod` on `.claude/` with the sandbox off is therefore caught.
- **Argv screen.** `_unconfinable_builder_argv` reuses the allow-list in `_unconfinable_argv` (`leaves.py:7441`). Any flag that isn't listed is refused, including `--plugin-dir`, `--mcp-config` and `--settings`. Because a value starting with `-` is refused there, `_builder_not_headless` can't be fooled by a `-p` that is really another option's value.
- **Output-base patterns.**
  - `_all_but` covers shorter names, longer names, and same-length names that differ in at least one position. Only a name that differs by letter case alone is left uncovered, which is the documented gap.
  - In `_class_without`, a range end can be a character other than `/` or `c` only when it sits next to a skipped character. No portable character sits next to `]`, `\`, `*` or `?`, so the docstring's claim holds.
- **Seeded-output exemption.**
  - With `seed=None`, `_drop_output_dir(only_if_empty=True)` behaves exactly like the old `rmdir`: it removes the directory only when it is empty.
  - `_seed_sandbox_settings` writes only `.claude/settings.json` (`leaves.py:7799-7801`, `:7889-7891`), so nothing the driver writes escapes the record.
  - With the sandbox off, a builder's own `.claude/diagnostic.txt` is not in `entries`, so the directory is kept.
- **Doctor.** `_builder_sandbox_expected` uses the role keys `variant:` and `escalation:` that `_command_leaves` produces (`doctor.py:466-467`). It also uses the same `profile.name == "claude"` test as the launch.
- **Gate evidence.** T3's only red is `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (PATH), which fails the same way in both the root and the driver suites (`gate-logs/T3-suite.log:1466`, `:3495`). The brief lists that red as pre-existing and out of scope. Nothing in this diff touches the publisher environment.

## Non-blocking notes (P3 at most; no action needed in this PR)

- `template/src/pdca_harness/leaves.py:5257` and `template/src/pdca_harness/leaves.py:7684`: the builder path now parses the instance's `.claude/settings.json` twice.
  - `_instance_rules` parses it fail-closed, for the deny, ask and hooks rules.
  - `_seed_sandbox_settings`, called from `leaves.py:5537`, parses it again best-effort, for the network grants.
  - The fail-closed read comes first, so the best-effort error branch can only fire if the file changes between the two reads, which is harmless.
  - A later cleanup could pass the already-parsed object into the network-grant read. That isn't needed for correctness.
- `template/src/pdca_harness/leaves.py:5339`: `_stock_hooks_end` requires every list item to be indented deeper than its parent key (`col > parent`). A compact-sequence rendering, with `- matcher: Bash` at the same column as `PreToolUse:`, is valid YAML but would be refused.
  - That is fail-closed and consistent with the brief's "anything it cannot classify refuses".
  - `builder.md.jinja` never renders it that way, so no stock rendering is affected.
  - I note it only so that an operator who sees this refusal after a hand edit knows the cause.

<!-- pdca:leaf-complete -->
