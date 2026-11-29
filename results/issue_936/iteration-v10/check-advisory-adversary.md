# Adversarial review: #936, every claude Check leaf runs under the seeded policy

**Bottom line:** I could not refute the core fix. The red→green is real. The allow-list held against every bypass I tried, and a confined leaf has no path to spawning without the seed and the `--setting-sources project` flag. I found two narrow protection gaps (both scope calls), one doc contradiction, and the blocking live check, which is still owed.

## What I tried and could not break

- **The evidence.** In `gate-logs/C4-verify.log`, the red leg shows 142 failures in `test_driver_slice.py`: every confined and refused row at both sites, plus the 4 mislabelled-family warning rows. The green leg is 117/117. The test drives the real `_run_review_sandboxed` / `_run_advisory_sandboxed` and the dispatchers. It mocks only `progress.run_with_heartbeat` and `TemporaryDirectory`, so the argv it checks is the one `_invoke` really builds (`template/src/pdca_harness/leaves.py:636-690`). That is production code, not a copy. The C5 row's PASS is vacuous ("patch adds no new test file"), but reading the test shows it covers production anyway.
- **The allow-list** (`leaves.py:3827-3866`). I ran probes against it. All of these were refused: `--print=yes`, `--model=--x`, `--append-system-prompt` with a value starting `-`, `./claude`, `claude/`, `--allowedTools=Read Write`, `env NAME=value …` and `--`. A list option stops taking values at the first word that starts with `-`, so a flag the harness appends cannot be swallowed as a value.
- **The seed.** A confined leaf has no `return False` path in `_seed_sandbox_settings` (`leaves.py:4191`, and the broad `except` raises `_LeafNotSpawned`). So the scope flag can never be dropped while the leaf still spawns.
- **An interactive Check leaf** spawns as `claude --agent reviewer --setting-sources project -- <seed>`, so it is still confined.
- **Carry-over.** An operator `allowRead` that passes through a dangling link to a location the harness denies (`~/k` → a missing `~/.aws`, with the operator denying `~`) is dropped.

## Findings

- NEEDS-HUMAN [human] — **The operator's own env-var credential denies are lost.** `template/src/pdca_harness/leaves.py:3687-3688` reads only `sandbox.filesystem.denyRead` / `allowRead` and `permissions.deny`, never `sandbox.credentials.envVars`. Concrete case: the user's `~/.claude/settings.json` holds `{"sandbox":{"credentials":{"envVars":[{"name":"PROD_DB_URL","mode":"deny"}]}}}`, the reviewer is family claude and no `[leaves.sandbox]` key is set.
  - On the base, the leaf had no `--setting-sources` flag, so the user settings loaded and the leaf's commands could not see `PROD_DB_URL`.
  - Patched, probed through the real `_run_review_sandboxed`: the argv has `--setting-sources project`, and the seed's `credentials.envVars` does not list `PROD_DB_URL`. The bundle's tests can now read it.

  This is a regression for every operator who relies on it, not only for those with an exemption. The brief names only denyRead and `Read(...)` for carry-over, so this is a scope call. One option is to carry the operator's `envVars` deny entries too: they only take access away, which is the same reason the other denies are carried. The other is to say plainly in docs 05 "Your own settings" (`docs/05-check.md:935-949`) that these denies are dropped.
- NEEDS-HUMAN [human] — **Declaring a scope flag removes the deny seed.** At `leaves.py:3935-3936`, `blocks_only = not (at_its_word or resolved.settings_scope_argv)`. Concrete case: `family = "mine"`, argv `["npx", "@anthropic-ai/claude-code", "-p"]`, no `[leaves.sandbox]` key and no project network grant.
  - With no `[families.mine]` table, the leaf is seeded #935's deny.
  - With `[families.mine] settings_scope_argv = ["--setting-sources", "project"]`, it gets no seed at all. I probed both through `_run_review_sandboxed`.

  So declaring the scope flag leaves the leaf less protected than leaving it out. This matches the letter of the round-9 rule and `docs/05-check.md:908-910` ("the seed it had before"), so it is the human's call. If it is unwanted, the fix is to fall back to the deny-only seed when such a family has nothing granted. No test row pins either outcome: `test_what_a_check_leaf_the_harness_does_not_confine_is_seeded` (`template/tests/test_driver_slice.py:2398`) only covers `mine` with an exemption set.
- NEEDS-HUMAN [impl] — **Docs 05 contradicts itself on gemini.** `docs/05-check.md:865-868` says gemini, antigravity, `generic` and custom-family leaves get no confinement "unless their `argv` is one of the shapes below", then says "codex and gemini leaves are taken at their word, and their `argv` is not read". By the first clause, a gemini leaf running `claude -p` is confined. The code says it is not: see `_NOT_CLAUDE_FAMILIES` (`leaves.py:3763`) and the unchanged row "family gemini, claude -p" (`test_driver_slice.py:2298`). The fix is to drop gemini from the "unless" clause.
- NEEDS-HUMAN [human] — **The BLOCKING live check is not evidenced.** `check-gates.json` has no C6 or MANUAL-VERIFICATION row. Every offline leg stops at `run_with_heartbeat`. So nothing here shows that a real Claude Code loads the seed under `--setting-sources project` with no `[leaves.sandbox]` key, or that the sandbox starts (or, through `failIfUnavailable`, fails closed). The accept verdict stays provisional until the human runs the live check with the bwrap link first on PATH.

## Minor, not filed

- `/proc/self/cwd/target/node_modules/.bin/claude -p` passes the allow-list, because `leaves.py:3839` checks only for a leading `/`. At exec time, that path resolves into the tree under review in the leaf's cwd, and the same is true for the `node` + `cli.js` shape. An operator would have to write that path on purpose, so I don't count it as a real bypass. I note it because the round-7 relative-path rule was meant to stop exactly this: running Claude Code from the tree under review.
- `patch.diff` is 126,416 bytes. That is under 125 KiB but over 125,000 bytes, so whether it meets the "within the 125 KB backstop" rule depends on which unit the backstop uses.

<!-- pdca:leaf-complete -->
