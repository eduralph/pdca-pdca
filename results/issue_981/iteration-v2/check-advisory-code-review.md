# Advisory code review: issue 981 (codex Check leaf confinement)

**Lenses:** bugs the patch introduces, plus reuse, simplification and efficiency. **Grounding:** the patched tree at `$PDCA_TARGET`.

**Verdict:** I found no correctness bug that needs a human. The bugs from iteration 1 are fixed and tested:
- Two missing denies under one missing parent are now merged into one deny.
- `allow_login_shell=false` is in the policy, and an operator who tries to override it is refused.
- The refusal message no longer tells the operator to update codex for every failure.

The live leg ran. In C4's green leg (`gate-logs/C4-verify.log:185-187`), `test_codex_check_leaf_confine.py` reports `Ran 25 tests in 25.915s / OK`, with no `skipped=`. So `LiveCodex` ran on the gate host for both sites and passed. That settles carry-forward item 5.

## Findings (advisory, none gating)

- **Doctor proves each leaf on its own (efficiency)** — `template/src/pdca_harness/doctor.py:264-267`. Doctor runs one `codex sandbox` proof for each codex leaf, one after another, and each can take up to `_CODEX_PROOF_SECONDS = 60` (`template/src/pdca_harness/leaf_confine.py:945`). The reviewer and its advisories usually share one argv, so they share one `_CodexPolicy`. With N leaves and a codex that hangs, doctor waits N×60 s to report the same failure N times. `_CodexPolicy` is a NamedTuple made only of tuples, so it can be hashed. A small cache keyed on the policy, local to `_check_leaf_readings`, would run the proof once per distinct policy and give every row the same result. No behaviour change, no new state.

- **Hand-written prefix test (reuse)** — `template/src/pdca_harness/leaf_confine.py:989-991`. The filter that drops a deny lying inside another plain deny builds `held + "/"` and calls `startswith` itself. That is the job of the existing `_at_or_under` (`leaf_confine.py:364-366`). Something like `not any(path != held and _at_or_under(path, [held]) for held in plain_roots)` would reuse it, and the next reader would not have to work out the trailing-slash logic. Cosmetic only; the current code is correct, including for `/`.

- **Deny list fixed at confinement, re-proved on retry (note, no action)** — `template/src/pdca_harness/leaf_confine.py:1258`. `_cut_where_closed` reads the filesystem once, when `_codex_confinement` runs. A transient retry runs the proof again with the same `denied` tuple and does not rebuild it. This only fails in the safe direction: if a missing part such as `~/.cargo` is created between attempts, the whole directory stays denied, so nothing leaks. I mention it so nobody reads "proved again on retry" (`test_a_retry_is_proved_again`) as "recomputed on retry".

- **Proof's process group not killed on success (note)** — `template/src/pdca_harness/leaf_confine.py:1108-1122`. `_run` kills the proof's session only on timeout, cancellation or error. After a normal return it does not reap any grandchild that is still running. The proof script is fixed and starts nothing in the background, so this cannot happen today. A `killpg` in a `finally` would make the guarantee unconditional at no cost. Optional.

Nothing here rises to NEEDS-HUMAN. I checked these and they hold:
- **Refusal filing:** a preflight `_LeafNotSpawned` is not transient, so the retry loop stops and settles the record. `_LeafHarvest.run` files it as `_FAIL_STARTUP`, using the same `_not_spawned_reason` / `_not_spawned_record` text as #936's path.
- **Override note:** changing `_note_ignored_overrides` from `== "claude"` to `!= "generic"` changes no message for claude or generic.
- **Argv screen:** `codex_check_argv` fails closed on every unlisted word and never prints a value.
- **Doctor environment:** `CODEX_EXEC_SERVER_URL` is read from `os.environ`. The leaf's environment differs from it only by the harness's own overlay, so the check is equivalent.
- **Config key:** codex 0.179.0 has no `exec_server_url` config key; `codex sandbox -c` rejects it as unknown. So the environment variable and `environments.toml` are the only ways to redirect the leaf's commands, and both are covered.

<!-- pdca:leaf-complete -->
