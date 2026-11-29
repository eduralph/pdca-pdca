# Adversarial review: #936, a claude Check leaf always runs under the seeded policy

I could not break the core fix. A claude reviewer or advisory with no `[leaves.sandbox]` key now gets the seed and exactly one `--setting-sources project`. A failed seed write stops the spawn. Family overrides of `settings_scope_argv`, `stream_argv`, `effort_argv`, `model_flag` and `agent_flag` cannot slip a second scope, a `--settings` or a `--` past the check. I did find two concrete defects in the new detection code, plus two items that need a human decision.

## Findings

- NEEDS-HUMAN [impl] — **`env CLAUDE_CODE_RESTRICTED=1 claude -p` is spawned as "confined".** The patch's own docs say this variable "drops the seed just as `--restricted` does" (`docs/05-check.md:942-943`). `--restricted` is refused, but only as a flag (`template/src/pdca_harness/leaves.py:3838`). `_launch` reads `NAME=value` words after `env` / `sudo` and throws them away (`leaves.py:4226`), so the same setting written on the leaf's own command line is never checked. I ran it through both real spawn sites (`_run_review_sandboxed`, `_run_advisory_sandboxed`), with family `claude` and with no family. Each time: `spawned=1`, seed written, argv `['env', 'CLAUDE_CODE_RESTRICTED=1', 'claude', '-p', '--setting-sources', 'project', …]`. By the patch's own reading of the CLI, that leaf then loads no settings file and runs with no sandbox, while the harness has filed it as confined. `env -S 'CLAUDE_CODE_RESTRICTED=1 claude -p'` and `sudo CLAUDE_CODE_RESTRICTED=1 claude -p` behave the same way. Fix: have `_launch` keep the assignments it skips and refuse when `CLAUDE_CODE_RESTRICTED` is set to a non-empty value. Add a refused row for it to `test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned` (`template/tests/test_driver_slice.py:2138`).

- NEEDS-HUMAN [impl] — **The new parser can crash the Check instead of refusing the leaf.** `_ShellLine.dollar` calls `quoted` for `${…}` (`leaves.py:4078`), and `quoted` calls `dollar` again (`leaves.py:4061`). That loop has no depth limit. Only `nested`, which handles `$(…)` and backticks, has one (`leaves.py:3957`). With no family and argv `["sh", "-c", "echo " + "${"*600 + "x" + "}"*600]`, `_claude_check_leaf` raises `RecursionError`. It is called outside any `try` at both sites (`leaves.py:4776`, `leaves.py:5203`), and `run_advisory_leaves` has no catch either (`leaves.py:5182`). I ran it through `_run_advisory_sandboxed` and the `RecursionError` came straight out. That breaks the promise that an advisory failure "never crash[es] the cycle" (`leaves.py:5162`). Nobody writes this input by accident, but any future bug in roughly 300 lines of new parsing code takes the same path. Fix: count depth in `dollar` too. Also wrap the `_claude_check_leaf` call so that any exception becomes a refusal (`_Confinement(True, refusal=…)`), which fails closed rather than crashing.

- NEEDS-HUMAN [human] — **The blocking live check has no evidence here.** The brief makes the by-hand run part of the success criterion: re-run #935's (h) against the real seed, with no `[leaves.sandbox]` key and a working bwrap first on PATH. `check-gates.json` has no C6 row, and nothing I was given shows that `MANUAL-VERIFICATION.md` ships or that the run happened. C4 and T3 prove only the offline behaviour, with the process start mocked (`test_driver_slice.py:629`). I cannot run Claude Code under bwrap from this sandbox, so this part of the verdict is provisional until a human confirms the live run.

- NEEDS-HUMAN [human] — **Is a hand-written shell parser worth keeping?** `_ShellLine` / `_runs_claude` (`leaves.py:3935-4130`) only matter for a leaf with no claude family. A `claude`-family leaf with any shell `-c` is refused whatever the line says (`leaves.py:4234`). The parser grew round by round under review pressure, and it still misses ordinary forms. Each of these returns `False` from `_runs_claude`, so a no-family leaf running it gets no seed and no flag:
  - `bash -c 'function f { claude -p; }; f'`
  - `sh -c "trap 'claude -p' EXIT"`
  - `sh -c 'echo x | xargs claude -p'`

  Every round can add another grammar case. The alternative is a blunter rule: refuse a no-family shell `-c` whose line contains the word `claude` anywhere. That accepts false refusals like `echo claude`, which round 2 objected to. Which way to go is a scope and maintenance call, not a bug for the builder to patch. Low priority: docs 05 already tells operators to set `family = "claude"`.

## Attempts that did not refute

- **Red→green evidence holds.** `gate-logs/C4-verify.log`: the red leg ends `FAILED (failures=130)`. 110 of those are the new test: all 35 refused rows and all 20 confined rows, times 2 sites. The other 20 are the rewritten seed tests. The green leg passes 116 tests, and I got the same 116 OK locally. The test drives the real `_run_review_sandboxed` / `_run_advisory_sandboxed` and replaces only `progress.run_with_heartbeat` (`test_driver_slice.py:599-637`), so it exercises the production path. C5's "nothing to assert" passes vacuously because the test lives in an existing file. It does not mean a copy of production is being tested.
- **Placement of the flag and the guards around it held**, for both sites, against:
  - an argv ending on `--model`
  - `--append-system-prompt --`
  - a `--` from `effort_argv`
  - `--setting-sources` twice, in either spelling
  - `--settings` / `--managed-settings` / `--restricted` in argv, `env -S` and stream flags
  - `env -S` `\_` escapes
  - `env -iC/x`, `env --ch=`, `sudo -i`, `npx -w`, `pnpm --dir`, `yarn --cwd`, `bun --cwd`
  - codex (unchanged), stub leaves (never seeded) and `other` (known, overridable)
- **Fuzzing found nothing else.** 200,000 random `sh -c` / `env -S` / `npx -c` strings raised no exception except the deep `${` case above.
- **Documented gaps, not counted against the patch.** A `claude` leaf behind a launcher the harness doesn't know is reported confined even when the launcher moves the CLI's working directory or swallows the flag: `systemd-run --working-directory=/x claude`, `ssh host claude`, `ionice claude`, or a script of your own. Docs 05 names this as the trust boundary (`docs/05-check.md:930-938`).
- **One false refusal.** `bash -c 'exec claude "$@"' bash` is refused even though it would pass the flag through. It fails closed, and docs 05 gives the `env PATH=…` alternative.

<!-- pdca:leaf-complete -->
