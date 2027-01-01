# Advisory code review: correctness and reuse

I read the whole diff. `tests.test_publisher_leaf_sandbox` passes here (89 tests, 1 skipped: the live class). I also called the policy helpers directly with cases of my own.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaf_confine.py:857` (`_OPERATOR_DENY_KEYS`) and `:887` (`_operator_denies`), called with `strict=True` from `template/src/pdca_harness/publisher_confine.py:1021`: **some of the operator's own read denies are dropped without a word, and the publisher still starts.**
  - The code carries over `filesystem.denyRead`, `Read(<path>)` rules and `credentials.envVars`. It ignores `sandbox.credentials.files`, a sibling of `envVars` that takes `mode: "deny"`. The installed Claude Code 2.1.358 describes it as "Credential files or directories to protect. `deny` blocks reads inside the sandbox".
  - Shown: with `{"sandbox": {"credentials": {"files": [{"path": "~/.vault-token", "mode": "deny"}]}}}` in `~/.claude/settings.json`, `_publisher_policy` returns a policy that never mentions the path, with no refusal and no stderr line. docs 03 names `~/.vault-token` as a file the harness's own list misses, so this is a deny an operator would plausibly add.
  - A bare `"Read"` deny is dropped the same way, by the regex at `:965`.
  - This contradicts criterion (d), and docs 03 ("what your own two settings files above deny reading"). It is the same fail-open that iteration 2 point 1 closed for unreadable files.
  - Fix: in strict mode, carry `files` entries with `mode: "deny"` into `denyRead` and a `Read` rule, and refuse on any deny that cannot be carried. Add a cell for each. The Check leaves share the gap, but it predates this patch and the brief keeps their behaviour as it is, so that half is a follow-up.
- NEEDS-HUMAN [impl] — `docs/03-plan.md:827`: "Two settings do that" names only the tracked file's settings as ways to open a domain. The leaf's own `--allowedTools "WebFetch(domain:…)"` passes `_seed_undoing_argv` (`template/src/pdca_harness/leaf_confine.py:1454`), which looks only for `mcp__` and `Edit`-type rules. The patch treats an `Edit(<path>)` rule in the argv as equal to one in the settings, so the same should be assumed for `WebFetch`. Name the argv route in that sentence. I did not test this against a live CLI.
- Optional cleanup, no action needed: `_misshapen` (`template/src/pdca_harness/leaf_confine.py:863`) and `_beyond` (`template/src/pdca_harness/publisher_confine.py:689`) are two recursive settings-shape checkers with overlapping messages. They differ on unlisted keys (one ignores them, the other refuses), so one walker with a flag for that could replace both.

**Checked, no defect found:** path and link handling in `_publisher_write_denies` (linked and nested bundle roots, texts already there); `_covers` and `_as_applied` on patterns, `..` and links; `_leads_inside` on spaces, nested parentheses and `..`; that the environment the policy is built from is the one `_invoke` spawns with; that the copy of the target is removed on a refusal; and the move of the shared builder screen into `leaf_confine.py`.

**Not shown by the gates:** that Claude Code enforces the policy. `RealClaudePublisher` is skipped in the offline suite, and the brief already lists that run as owed at sign-off.

<!-- pdca:leaf-complete -->
