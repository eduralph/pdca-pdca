# Advisory code review — issue #936 (iteration 3)

Lens: correctness bugs the patch introduces, plus reuse / simplification / efficiency.
Grounded on the patched tree at `$PDCA_TARGET` (`template/src/pdca_harness/leaves.py`, 6259 lines).

**Verdict: no correctness defect that needs routing back.** I found no NEEDS-HUMAN items. The three
notes below are minor and none of them weakens the invariant.

What I checked, beyond reading the diff:

- I ran `_claude_check_leaf` / `_settings_scope_argv` directly on 38 argv shapes. They covered both brief rows
  (no family + `claude -p` gives the seed and one `--setting-sources project`; no family + `my-reviewer --flag`
  is not claude), `codex exec -C ~/src/claude`, `env -S` with `\_`, `npx -y` / `pnpm dlx` / `bunx` / `yarn dlx` /
  `node …/cli.js`, `npm exec` with and without `--`, `bash -lc`, `sh -c` with quoted `;`, `env -C`, a trailing
  `--model`, a trailing `--`, `--settings` in both spellings, a doubled `--setting-sources`, and `gemini` + `claude -p`.
  Every result matched the brief and docs 05.
- The argv order `_claude_check_leaf` assumes (leaf argv, then role, then mapped model/effort, then grounding, then the
  harness flag, then stream flags) matches `_invoke` (`leaves.py:631-643`). The memory-cap prefix is
  `systemd-run --user --scope`, which keeps the cwd, so the seed is still found.
- `_claude_check_leaf` is called outside any `try` at both sites (`leaves.py:4776`, `leaves.py:5203`). So a crash in
  the new parser would end the Check. I fuzzed `_launch` with 200,000 random argvs built from shell
  metacharacters, launcher names, `env -S` escapes, heredocs and `eval`. Nothing raised.
- Both spawn sites now route `_LeafNotSpawned` through `_refuse_unspawned` (`leaves.py:4723`). That writes a
  settled record and then the `_FAIL_STARTUP` placeholder, with the same signatures `_review_unavailable` /
  `_advisory_unavailable` already take (`leaves.py:4885`, `leaves.py:5254`). No other caller of
  `_seed_sandbox_settings` / `_sandbox_argv` exists, so no spawn path skips the new reading.

Findings (all advisory, none routed):

- `template/src/pdca_harness/leaves.py:3694` — `_operator_read_denies` is described as best-effort ("an unreadable
  one costs these extras, never the harness's own policy"). But only the read and parse at `:3677-3681` are inside
  the `try`. The `allowRead` loop runs `_allow_spellings` → `_spellings_along` / `_spellings`, which catch only
  `OSError` / `RuntimeError`. An operator `allowRead` holding a NUL (`"~/a\u0000b"` in JSON) raises
  `ValueError: lstat: embedded null character` (reproduced). That error reaches the seed's broad `except`, so
  **every** claude Check leaf is refused with an obscure message. It fails closed, so the boundary holds, and the
  input is contrived. A cheap fix is to skip any entry containing `\x00`, or to catch `ValueError` around the per-entry
  work and add it to `dropped`. Low priority.
- `template/src/pdca_harness/leaves.py:3719` — `_carry_operator_denies` calls `_credential_homes()` and, through
  `_operator_read_denies`, `_claude_config_dirs()` again, though `_deny_credentials` just computed both
  (`leaves.py:3544`, `:3549`). The cost is trivial (once per spawn). Passing `homes` through would remove the repeat
  and guarantee both halves of the seed see the same home list. Optional.
- `template/src/pdca_harness/leaves.py:3599-4349` — about 750 lines of command-line reading land in a file that was
  already over 5,000 lines: the `env -S` splitter (`:3850`), the POSIX shell reader `_ShellLine` (`:3935`), the
  launcher table and `_launch` (`:4171`), and the settings-flag checks (`:4242`, `:4261`). This code is pure, with no
  I/O apart from `os.environ` in `_env_split`. It would be easier to test and review in its own module (for example
  `pdca_harness/launch.py`), with `leaves.py` keeping only `_claude_check_leaf` and the seed. This is a
  maintainability suggestion, not a defect. It is reasonable to leave it for a follow-up.

Test quality: the new table test (`test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned`) drives both
real Check sites and replaces only `progress.run_with_heartbeat`. So the real `_invoke` builds the argv the
assertions read, and the `refused` / `confined` / `unchanged` rows exercise production code, not a copy. The
seed-write failure test patches only the seed's own `write_text` and asserts the seed path and `OSError` in the
settled log at both sites, with and without an exemption. The `generic` text check sits in `_assert_not_spawned`,
so every refused row applies it. I saw no test that passes without exercising the fix.

<!-- pdca:leaf-complete -->
