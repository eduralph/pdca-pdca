# Code review (advisory): issue_1334

Paths are on the patched target. I read the policy, carry-over, refusal, spawn and doctor code,
ran the new test file (103 cells, green, 1 live skip), and ran a few extra configurations through
`leaves.run_publish` with the test file's recorder. I did not run a real Claude Code, so what is
said about enforcement rests on the patch's own statements.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaf_confine.py:1006` (and `:1055`): an operator's `allowRead` can cancel a carried `credentials.files` or `filesystem.ask` deny, without a word on stderr. `_own_settings` puts those paths into the same `denyRead` list as the file's own `denyRead` and passes the file's `allowRead` through. `_operator_denies` then checks each `allowRead` only against the harness's denies, not against these. Observed with `denyRead: ["~/zz"]`, `allowRead: ["~/zz/proj"]`, `credentials.files: [{"path": "~/zz/proj/secret", "mode": "deny"}]`: the leaf starts with `denyRead: [~/zz, ~/zz/proj/secret]` and `allowRead: [~/zz/proj]`. With `files: ["~/zz"]` and `allowRead: ["~/zz"]`, the policy holds the same path in both lists. The patch itself says `allowRead` wins in Claude Code (`publisher_confine.py:970`), so on that reading `cat` reads the secret; only the Read tool stays denied. An `ask` path under an `allowRead` comes out the same way, and there no `Read` rule is written either. This is the class iteration 3 asked to close (a read deny is carried or refuses the leaf), and it makes `docs/03-plan.md:627` untrue. No cell combines the two keys. Possible fix: for this leaf, drop and name (or refuse on) an `allowRead` that meets a `credentials.files` or `ask` path, as is done for the harness's denies, with a cell for each. Not checked: whether Claude Code itself lets `allowRead` reopen a `credentials.files` entry in the operator's own session.

- `template/src/pdca_harness/leaf_confine.py:1284` (used at `:1668`), minor: `--allowedTools "Edit (~/bin/**)"`, with a blank before the bracket, starts the leaf, while the same rule in the tracked `permissions.allow` refuses it. `_LISTED_TOOL` splits it into `Edit` and `(~/bin/**)`, so `_EDIT_RULE`, which does allow that blank (`:1279`), never sees the path. It matters only if Claude Code reads the spaced form as one rule, which I could not check. Matching `_EDIT_RULE` against the unsplit value as well would fail closed, as the MCP check just above it does.

- `template/src/pdca_harness/leaf_confine.py:863`, reuse, no action needed: `_repository` / `_git_link` is another reader of the `.git` → `gitdir:` → `commondir` chain, beside `do_safety._static_common` (`do_safety.py:1432`). The two differ on purpose (this one walks upwards, follows links and raises; that one refuses links and returns None), so merging them is not clearly better. A cross-reference in the docstring would help whoever changes one of them.

## Looked at, nothing to report

- The environment the policy is built from and the one the leaf gets both come from `_spawn_env` with the same overlay, drop set and profile (`leaves.py:8402`, `_invoke`).
- `--settings` comes last, so no option that takes a list swallows the prompt.
- An early return from a refusal still goes through the `finally` that discards the copy.
- The code moved out of `leaves.py` (`_edit_rules`, `_settings_object`, `_seed_undoing_argv`) keeps the builder's behaviour; only message wording changed. The Check leaves' carry-over still takes its best-effort path.
- Whole-tool denies (`Read(**)`, `*`), `Read(//**)`, and a text linked to a denied path all refuse as described.
- The live probe filters the CLI's environment to the dummy variable in both legs. It was skipped here, so it is no evidence of enforcement.

<!-- pdca:leaf-complete -->
