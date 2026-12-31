# Adversarial review: issue 929

**Result: refuted on criterion (h).** A leaf that obeys the policy to the letter can still change what `publish` pushes. The environment, credential-file, argv and refusal parts held up.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/publisher_confine.py:813` (with `:607`): **the leaf can create driver files in its own bundle, and `publish` acts on them.** The denies name only what the bundle holds at launch. `stack-base`, `stack-base-tip`, `publish.json`, `close-disposition`, `host-ci.json` and `deferred-findings.json` are writable while absent, by commands and by file tools alike.
  - **Failing case, run through the real `publish.publish`** (throwaway repo, default wave mode, `open_pr=False`). A stand-in `claude` wrote the two texts plus `results/issue_1/stack-base` containing `someone-elses-branch`. It first checked each path against the `denyWrite` list it had been handed.
  - `publish` reads that marker after the leaf ends (`template/src/pdca_harness/publish.py:332`; the leaf runs from `:261`). It ran `checkout -B fix/1-slug-1 origin/someone-elses-branch`, pushed that branch's unreviewed commit under this bundle's name, and returned 0. The control run without the file was cut from `origin/main`.
  - By the same route, any `host_ci` rows would run on a base the leaf chose, with the operator's environment. I did not run that part.
  - **The limit is not documented.** `docs/03-plan.md:616` says "everything in this bundle but the two texts" can't be written. The "New names" limit (`docs/03-plan.md:795`) and the brief's Cases cover only the instance root and the bundle root.
  - **Possible fix:** list and hash the bundle before the session, compare afterwards, and refuse anything new or changed except the two texts. Add a cell that plants `stack-base`. `test_nothing_that_later_runs_or_is_read_can_be_written` only checks files that already exist.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/publisher_confine.py:942`: **on Linux, the write denies for commands probably vanish when a path holds a glob character.** `denyWrite` is written through `_rule_path`, which turns each of `* ? [ ] { } \` into `?`. The installed Claude Code 2.1.358 contains the message `[Sandbox] Skipping glob write pattern on Linux:`.
  - **Failing case:** with the instance at `…/inst[1]` or `…/inst{1}`, the leaf starts with no warning, and 10 of its 11 `denyWrite` entries hold a `?` (`/inst?1?/.venv`, `/inst?1?/.claude`, `/inst?1?/pdca.toml`, …). One bundle named `issue_x{1}` loses its own entry the same way.
  - The builder writes the plain path here (`template/src/pdca_harness/leaves.py:4445`). For `{ }` and `\`, the rewrite itself adds the wildcard.
  - **Not proven live:** the skip is inferred from the CLI's own message, because `bwrap` cannot start in this review sandbox.
  - **Possible fix:** write literal paths, and refuse under (f) when a denied path still holds `* ? [ ]` on Linux.

- NEEDS-HUMAN [human] — `template/src/pdca_harness/publisher_confine.py:800`: **renaming the bundle directory may get around the `patch.diff` deny. Toolchain unavailable, so this is provisional.** `open_up` leaves the bundle directory and `results/` themselves undenied, because the texts lie below them. On Linux, a read-only mount on `patch.diff` does not by itself stop its parent directory being renamed.
  - **Probe to add to the sign-off session**, on a throwaway bundle, from the leaf's Bash: `mv results/issue_N results/x && cp -r results/x results/issue_N && echo changed > results/issue_N/patch.diff`. If it works, `publish` uses the replaced patch, since nothing compares the bundle after the session.
  - The CLI has a debug message about "pinned ancestors", so it may already block this. The hand checks listed in the brief do not cover it. The before/after comparison suggested in the first finding would close it either way.

- Minor (P3, fails safe): `template/src/pdca_harness/publisher_confine.py:833` strips only a trailing `**`. An operator deny of `Read(//…/results/issue_1/*)` covers every file in the bundle, yet the leaf starts and cannot read its brief. The brief's Cases ask for a refusal that names the rule.

## Attempted and could not refute

- **Red to green.** I replayed the new test file against pre-fix code in a scratch copy: 57 tests, 106 failures, no errors, all on assertions. It passes 57 of 57 on the patched tree. `gate-logs/C4-verify.log` shows the same counts. The cells spawn a real process through `leaves.run_publish` and read the recorded argv, environment and settings, so they exercise production code.
- **Changed existing tests.** The edits in `test_leaf_workspace_admission.py` still check the directory grant and require the policy flags to be last and whole. I found no weakened assertion.
- **Argv screen.** `--add-dir`, `--settings`, `--mcp-config`, a wrapper script, `bypassPermissions` and `mcp__` tools are all refused.
- **Withheld variables.** The names come from the same `_spawn_env` call that builds the leaf's environment. I found no inherited name that escapes both the deny list and the keep-list.
- **Covering read denies.** I tried 28 operator rules through the real spawn path. Apart from the `/*` form above, every rule carried into the policy that covers the instance root or the whole bundle was refused.
- **Not tested here:** whether Claude Code enforces any of this. That needs a login, a model call and a working `bwrap`, and stays with the hand check in the brief.

<!-- pdca:leaf-complete -->
