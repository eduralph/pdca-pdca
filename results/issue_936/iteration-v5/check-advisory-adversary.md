# Adversarial review: #936, round 5

What I attacked: the round-4 fixes (env-file refusal, trailing no-value switch, the nvm docs example, the docs on forms the reader can't see), the gate evidence, and the verdict.

## Findings

- NEEDS-HUMAN [impl] — **A variable set on the leaf's own command line can still load a settings file over the seed.** `template/src/pdca_harness/leaves.py:4406-4412` checks the `NAME=value` words a launcher sets for `CLAUDE_CODE_RESTRICTED` only. `CLAUDE_CODE_MANAGED_SETTINGS_PATH` is not checked. I ran the patched `_claude_check_leaf` on `family = "claude"`, `argv = ["env", "CLAUDE_CODE_MANAGED_SETTINGS_PATH=/home/op/policy", "claude", "-p"]`, and on the same thing inside `env -S`. Both return `claude=True, refusal=""`, so the leaf is seeded and spawned as confined. The flag form of the same thing, `claude -p --managed-settings …`, is refused (`leaves.py:3851`, `:4427`). The Claude Code 2.1.332 binary on this host says in its own log text that the variable picks the policy folder: "this machine's policy folder (or the one CLAUDE_CODE_MANAGED_SETTINGS_PATH names)". Managed policy outranks the project seed (docs/05-check.md:1136-1145), so `sandbox.enabled: false` there would undo what the harness seeded. I did not run a live session to watch this happen; the override is read from the binary, not observed. Fix: refuse that assignment the same way as `CLAUDE_CODE_RESTRICTED`, and add a refused row to `test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned` (`template/tests/test_driver_slice.py:2138`). This is the same class as round 3's item 1.

- NEEDS-HUMAN [human] — **Naming variables one at a time will keep missing some.** Claude Code's settings loader (`eagerLoadSettings` in the 2.1.332 binary) drops every settings source for `--restricted` and for `CLAUDE_CODE_RESTRICTED`. It also does so when four remote-session variables are all set: `CLAUDE_CODE_REMOTE=1`, `CLAUDE_CODE_ENVIRONMENT_KIND=byoc`, `CLAUDE_CODE_REMOTE_ENVIRONMENT_TYPE=self_hosted` and `CLAUDE_CODE_REMOTE_SESSION_ORIGIN=review`. `env` with those four, then `claude -p`, is spawned as confined (probe against `leaves.py:4406-4412`). No operator would write that. But it shows that the one-name check (`_RESTRICTED_ENV`, `leaves.py:3855`) depends on CLI internals that can change in any release. The human's call: keep naming variables and say so plainly at docs/05-check.md:974 ("reads one variable"), or refuse any `CLAUDE_*` assignment on a claude Check leaf's command line (fail closed, one rule). The round-4 sign-off asked for minimal fixes, so I am not filing this as build work.

- NEEDS-HUMAN [human] — **`"overall": "pass"` in check-gates.json does not cover the blocking live check.** brief.md line 10 makes the by-hand re-run of #935(h) part of the success criterion: against the real seed, with no `[leaves.sandbox]` key and the AppArmor `bwrap` first on `PATH`. check-gates.json has no row for it, and the round-4 sign-off says it runs after this rebuild. Nothing in this round's evidence shows the seed and `--setting-sources project` landing on a real CLI, or the sandbox starting. Don't accept on the gate table alone.

## Evidence I checked and could not break

- **The red→green proof holds for this round's fixes, not just for #936 as a whole.** The C4 red leg (`gate-logs/C4-verify.log`, 168 failures) reverts all the production code, so it says nothing about round 4 in particular. I copied the template into scratch and reverted each fix on its own. Every revert turned `test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned` red:
  - the env-file refusal (`leaves.py:4401`): 8 failures
  - the no-value list in `_awaits_value` (`:4348`): 42
  - the check on the word before argv's own `--setting-sources` (`:4442`): 2
  - the inherited `CLAUDE_CODE_RESTRICTED` check (`:4408`): 2
  - `bun --env-file` (`:3825`): 2
  - `env -f` (`:3792`): 2

  The test runs the real `_run_review_sandboxed` / `_run_advisory_sandboxed` and `_invoke`, and replaces only `progress.run_with_heartbeat` (`template/tests/test_driver_slice.py:599-637`). C5's "pass" proves nothing ("patch adds no new test file"), but the test does run the production code.
- **`_CLAUDE_NO_VALUE` (`leaves.py:3863-3873`) matches `claude --help` for 2.1.332 on this host.** Every listed flag is either a plain switch or takes only an optional value (`[filter]`, `[value]`, `[name]`). None takes a required value. `-pc`, `--debug-file` and a trailing `--model` are still refused.
- **Env files through `NODE_OPTIONS`.** `npx --node-options=--env-file=…` is spawned as confined, but node 22 refuses it at start ("--env-file= is not allowed in NODE_OPTIONS"). So it fails closed.
- **The nvm example in the docs (docs/05-check.md:917).** I ran it with this host's `env` (uutils 0.10.0) and a fake `claude`. The nvm directory goes in front of the flow's `PATH`, and the harness's flags reach the CLI. The harness reads it as confined.

## Low-priority notes (not worth a rebuild on their own)

- `bunx --env-file=… @anthropic-ai/claude-code -p` is spawned, but `bun x --env-file=… …` is refused (`leaves.py:3822` vs `:3823-3826`). `bunx` is `bun x`, so if it accepts bun's `--env-file`, round-4 item 3 misses it. I couldn't confirm this because bun isn't installed here. If it's cheap, give `bunx` the same `env_files`.
- Under `family = "claude"`, a launcher the harness doesn't know that loads an env file (`uv run --env-file x.env claude -p`, `dotenv -e x.env claude -p`) is seeded and spawned as confined (probe). That follows the human's "don't grow the launcher list". But docs/05-check.md:969-973 only mentions the working directory, passing words on, and Node preloads. Adding "or load variables from a file (`uv run --env-file`)" there would complete the list of limits.
- No test row pins the argv the docs recommend (`env -S "PATH=…:${PATH} claude -p"`), and nothing tests `${NAME}` expansion in `_env_split` (`leaves.py:3918-3924`). If expansion broke, the fallback would still read that argv as confined, so this is a coverage gap, not a hole.

<!-- pdca:leaf-complete -->
