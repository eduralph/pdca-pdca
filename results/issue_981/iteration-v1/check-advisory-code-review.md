# Advisory code review — issue 981 (codex Check leaf confinement)

Lenses: correctness bugs the patch introduces; reuse, simplification and efficiency. Every `path:line` is on the patched target tree.

## Findings

- NEEDS-HUMAN [impl] — **The live leg (a) fails, so C4 is red. The cause is a deny path that does not exist inside a root the policy makes writable.** `template/src/pdca_harness/leaf_confine.py:953-971` (`_codex_denies`) passes every `denyRead` entry to the profile, including entries that do not exist. With `write`, `template/src/pdca_harness/families.py:552` grants `":slash_tmp"="write"`. The live test's fake HOME is a `mkdtemp` under `/tmp` (`template/tests/test_codex_check_leaf_confine.py:180`). In that setup codex 0.179.0 asks bubblewrap to mount over the missing `~/.cargo`, and bubblewrap aborts. Quoted from `gate-logs/C4-verify.log`: `bwrap: Can't bind mount /bindfilexFrV7n on /newroot/tmp/pdca-981-…/home/.cargo: Unable to mount source on destination: No such file or directory`. The proof then refuses every live subtest, 6/6 in both C4 attempts and in T3. The brief's Fact "a denied path that does not exist is accepted" therefore does not hold under a writable root.
  - **Not only a test artefact.** An operator whose HOME, `XDG_CONFIG_HOME`, `GH_CONFIG_DIR` and so on sit under `/tmp`, `$TMPDIR` or the leaf's cwd, and who lacks any one of the many credential directories, gets every codex Check leaf refused, and doctor reports a required failure.
  - **Suggested fix.** In `_codex_denies` (or where `_CodexPolicy.argv` composes the list), leave out entries that do not `os.path.lexists` and that lie under a root the profile grants write. Such a path can only ever hold what the leaf itself writes there. Keep the entries that do exist.
  - **Test.** Add an offline case for a deny path under `/tmp` that does not exist. Then re-run C4 and confirm that (a) runs and is not skipped, as the brief requires.
  - **Fallback.** If this needs more than a filter, it becomes a question for a human: the brief's Fact was wrong.

- `template/src/pdca_harness/doctor.py:266-268`: doctor runs the proof with `_spawn_env(None, (), profile)`. At Check the leaf gets `env={"PDCA_TARGET": …}` (`leaves.py:6363`, `_run_review_sandboxed`). So doctor never runs the "denied location holds the target" refusal in `_CodexPolicy.prove`. That is acceptable, because the target is per bundle and doctor has none. Apart from that the environments match, so (d)'s "doctor never reports OK for a leaf that will be refused" holds for everything that does not depend on the bundle. Informational, no action needed.

- Reuse: the refusal text and record that `_confine_and_seed` used to build inline now live in `_not_spawned_reason` and `_not_spawned_record` (`template/src/pdca_harness/leaves.py:6272-6283`). The preflight route (`_LeafHarvest.run`, `_format_leaf_attempt`, `_failure_class`) uses them too, so the #936 refusal and the #981 refusal file the same words, settled, as `_FAIL_STARTUP`. I found no duplicated logic left to fold in.

## Checked, no finding

- **`families.codex_check_argv` (`families.py:468-530`)** fails closed:
  - It refuses positionals, short-flag runs and valued options with no value (or a value that starts with `-`), as well as a second `--sandbox`.
  - `--config`/`--enable`/`--disable` keys are screened for sandbox/permission/approval/`shell_environment_policy`/profile words.
  - It never echoes a value.
- **`_CodexPolicy._run` (`leaf_confine.py`)** puts the child in its own session. On timeout or cancel it kills the process group and reaps the child, and the cancel check runs every 0.5 s. No pipe or zombie leaks.
- **`prove`'s temporary files** (a `TemporaryDirectory` for the denied file, a `NamedTemporaryFile` in the cwd for the readable one) are removed before the leaf spawns, so the readable decoy does not reach the leaf's sandbox.
- **Preflight placement** (`leaves.py:973-974`): the preflight runs after the env is composed and before the spawn, on every attempt. A `_LeafNotSpawned` is not transient, so the retry loop does not back off and retry it.
- **The `_note_ignored_overrides` wording change** (`leaf_confine.py`, `pinned.name != "generic"`) keeps the claude case unchanged. It now gives codex the same note claude gets, and still gives the generic profile its "set `family = "claude"`" hint.

<!-- pdca:leaf-complete -->
