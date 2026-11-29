# Build notes — #936 claude-check-leaf-always-runs-under-seeded-policy (iteration 3)

Build base: the wave base in the lane worktree, `f4df6fb` (`main` + accepted #934 + #935).
Every `path:line` below is on that tree with this patch applied. The brief's line numbers
are `main`'s, so they have shifted.

This round keeps iteration 2's design (always seed, force the built-in flag, refuse instead
of the ambient fallback, carry the operator's read denies, `other` as a built-in, read the
command through known launchers) and fixes the three implementation findings in the
carry-forward, plus the T2 FAIL row the reviewer gave. I started from iteration 2's patch
(it applied cleanly to `f4df6fb`) and changed only what the findings needed.

## What the CLI actually does with the flag (read from the 2.1.332 binary)

Before changing anything I read how Claude Code itself takes `--setting-sources`, because
the C5 finding is about where the flag lands. `strings` on
`~/.local/share/claude/versions/2.1.332` shows an early pass over the raw argv,
`function vHs(){let e=Y_("--setting-sources");if(e!==void 0)m(e);if(Zv("--restricted")||w0e())m(""),…}`,
with `Y_(e)=TX(e).at(-1)` and a scanner `d(e,n)` that:

- stops at the first `--` (`if(o==="--")break`);
- takes `--setting-sources=V` or `--setting-sources V`;
- otherwise skips over the value of any option that takes one (`r=tde(n,r)`; `tde` skips the
  next word for a value-taking option whatever that word is);
- returns all of them, and `.at(-1)` keeps the LAST.

`--restricted` (or `CLAUDE_CODE_RESTRICTED` in `1/true/yes/on`) then sets the sources to
none, the project file included. The main option parser (`parseOptions`) agrees: it breaks
at `--`, and a required-value option consumes the next word unconditionally. So the
harness's appended flag is ignored in four ways: a `--` before it, an option left awaiting
its value right before it, a later `--setting-sources`, or `--restricted`. `--help` also
lists `--restricted` as "ignores user, project and local settings files". The eager loader
reads a hidden `--managed-settings` too (`Y_("--managed-settings")`).

## Carry-forward findings, one by one

1. **C5 / adversary: a `--` puts the harness's flag after end-of-options.** Refused now.
   `_claude_check_leaf` (`template/src/pdca_harness/leaves.py:4274`) builds `own`, the words
   the CLI gets before the harness's flag: what argv passes it (`launch.tail`) plus what
   `_invoke` adds between argv and the site's flags (`leaves.py:632-634`): the role flag and
   the model / effort mapping, computed with the same functions `_invoke` uses
   (`_role_injection`, `_mapped_argv`; `leaves.py:4312-4314`). Any `--` in `own` or in the
   grounding flag → refused (`:4321`). That covers `claude -p --`, `env -S 'claude -p --'`,
   `npm exec <pkg> -- -p --`, a `--` before the leaf's own `--setting-sources project`
   (the adversary's `scoped=True` case), and a family override that puts `--` in front
   (`effort_argv = ["--", "{effort}"]`). Rendering the real words also answers the
   code-review nit about scanning bare flag names and the un-rendered `{effort}` template.
   I went one step further, because the binary shows the same hole one word earlier: an
   option left without its value right before the flag swallows it (`claude -p --model`
   → the CLI reads `--model --setting-sources`). Refused too (`:4340-4345`), using
   `_awaits_value` (`:4261`) and the list of Claude Code flags that take no value
   (`_CLAUDE_NO_VALUE`, `:3843`). The same check applies to the word before the leaf's own
   `--setting-sources` when argv passes one.
2. **T5: quoted punctuation falsely refused.** The `shlex` reader could not tell `';'` from
   `;` once the quotes were gone, so `sh -c "echo ';' claude"` (no family) was refused.
   Replaced by `_ShellLine` (`leaves.py:3935-4106`), a small reader that tracks quoting:
   only an unquoted `; & | ( )` or newline ends a command; a redirection target and the `2`
   of `2>` are dropped; a `#` opening a word is a comment. A command substitution (`$(…)`,
   backticks, bare or inside `"…"`), a subshell and `<(…)` are read as command lines of
   their own, and the word a substitution sits in goes on after it, so `echo $(date)claude`
   is one word. Here-document bodies are skipped when the delimiter is quoted and read for
   substitutions when it is not. `_runs_claude` (`:4117`) also reads `eval`'s words (after
   an optional `--`) as a command line. `_shell_command` (`:3907`) now treats `command -v` /
   `-V` as running nothing (`:3923`). The `import shlex` is gone. I fuzzed the reader with 60,000 random
   strings over shell punctuation: no exception other than the intended `_ShellTooDeep`,
   which `_runs_claude` turns into "runs Claude Code" (fail closed).
3. **T5: enforce a single scope flag; the test count missed the `=` form.**
   `_claude_check_leaf` counts `--setting-sources` in both spellings in `own`; more than one
   → refused (`:4332-4336`). A `--setting-sources` in the family's stream or network flags
   (appended after the harness's) → refused (`:4329`). Exactly one in argv, read as an
   option → the harness adds none, as before. The test helper `_scope`
   (`template/tests/test_driver_slice.py:563`) now counts both spellings, so the "exactly
   one" assertion in `_assert_seeds_the_deny_and_no_grant` and the "none" assertion for
   unchanged rows (`test_driver_slice.py:2342`) cannot miss `--setting-sources=…`.
4. **T2 FAIL: "an empty `allowedDomains` list seeds nothing".** Reworded: an empty list
   grants no host, adds no `network` key, and a claude Check leaf is seeded all the same
   (`docs/05-check.md:1017-1023`). The same wording fixed in the `_seed_sandbox_settings`
   docstring (`leaves.py:4482-4484`) and the `_SEEDED_NETWORK_KEYS` comment (`:2996-2998`).
5. **Same class, found in the binary:** `--restricted` and `--managed-settings` are now
   refused like `--settings` (`_SETTINGS_FLAGS` / `_SETTINGS_OFF`, `leaves.py:3837-3838`;
   `_settings_flags`, `:4242`).

Docs: the refusal list in docs 05 (`docs/05-check.md:866-880`), how a shell `-c` line is
read (`:915-924`), the environment limit in the trust boundary (`:941-943`), the
troubleshooting entry (`docs/11-troubleshooting.md:162-172`) and the template comment
(`template/pdca.toml.jinja:877-881`).

## Decisions a human should check

1. **`_CLAUDE_NO_VALUE` is vendor data** read from `claude --help` 2.1.332 (`-p`, `--print`,
   `--verbose`, `--debug`, `--dangerously-skip-permissions`, …, 15 flags). When the harness
   adds nothing between argv and its flag (no `agent`, `model` or `effort` mapped), an argv
   ending on any other option is refused. Examples that are refused although they would not
   swallow the flag: `claude -p --resume` (optional value), `claude -p --ide`. Fails closed,
   costs only usability, and the message names the word. Every real config I checked is
   fine: the template's and this instance's Check leaves end on a value
   (`--allowedTools Read,Bash,Grep,Glob`) and get `--agent`/`--model`/`--effort` after it.
2. **Every `--` before the flag is refused**, even one an option consumes as its value
   (`--append-system-prompt --`). Fail closed.
3. **The environment is not read.** `CLAUDE_CODE_RESTRICTED=1` in the flow's environment
   drops the seed as `--restricted` does. Docs 05 says to leave it unset
   (`docs/05-check.md:941-943`). Checking `os.environ` would be 3 lines, but launcher
   assignments (`env CLAUDE_CODE_RESTRICTED=1 claude`) and `env -i` / `-u` would need
   `_launch` to track the environment it builds; I left both to the trust boundary rather
   than ship half of it.
4. **A command known only at run time is not seen** in a shell line (`"$(command -v claude)"
   -p`, `$CLI -p`). Under `family = "claude"` every shell `-c` is refused anyway; under no
   family such a leaf runs as before. Docs 05 says so (`:922-924`).
5. Carried from iteration 2, unchanged: every shell `-c` under `family = "claude"` is
   refused; `env -S` read with env's own rules, not `shlex`; some cwd-moving launcher
   options refused without being run against real pnpm/yarn/bun; `run` verbs dropped;
   detection is an allow-list of launchers (`ionice`, `flock`, `mise exec`, … under no
   family run as before — the deferred findings; so does `su -c 'claude -p' bob` under
   `family = "claude"`, which is still reported confined: su hands the words after the user
   to that user's shell, so `_launch` would have to read them as a shell's argv, more than a
   `_LAUNCHERS` row); `[families.claude] settings_scope_argv`
   overrides are forced to the built-in flag, not refused; no render-time test for `other`;
   the operator-deny carry-over is on the Check seed only; `doctor._sandbox_expected` still
   expects bwrap/socat only with an exemption (#917). Not addressed: the code-review nit that
   `_carry_operator_denies` calls `_credential_homes()` again (`leaves.py:3719`): fixing it
   means changing #935's `_deny_credentials` signature, and the cost is one extra home walk
   per seed.

## Rejected alternative (with the cost)

**Insert the flag right after the CLI's command word instead of appending it**, so a `--`
or a dangling option in the leaf's own words could not touch it. This is the structural
fix for finding 1 and the dangling-option case, so I sized it:

- `_launch` would have to return where the CLI's words start in the ORIGINAL argv. It
  rewrites `words` in place when it splits `env -S` (`leaves.py:4217`), so a split before
  the command loses that position.
  The `-S` string would need its text rewritten (inserting into a string with env's quoting
  rules), or the leaf spawned with the split words, which bakes in `${NAME}` values from the
  harness's environment instead of the leaf's (`run_env` adds `PDCA_TARGET`, `:644`).
- Each site would pass a rewritten `LeafConfig` (`dataclasses.replace(leaf, argv=…)`) to
  `_LeafHarvest(...).run` (`:4815`, `:5229`), and `_settings_scope_argv` would return `[]`
  for it.
- The tests that read the flag from `extra_argv` through `_capture_sandbox_settings`
  (`test_driver_slice.py:662`; 7 assertions, e.g. `:1634`, `:1651`, `:1928`) would stay only
  because their argv is empty, and the 20 `confined` rows' `argv[:len(argv)] == argv`
  assertion (`:2333`) would be replaced.

Counted against this round's tree: about 40 lines in `leaves.py` (+10 `_launch`, +15 for
the split case, +8 `_claude_check_leaf`, +4 sites, +2 `_settings_scope_argv`), versus about
25 for the refusals (`--` check 4, dangling check 8, `_awaits_value` 4, `_CLAUDE_NO_VALUE`
9). And it does not remove the refusals: the leaf's own `--setting-sources`, an `env -S`
string the harness will not rewrite, and a family-`claude` leaf whose command the harness
cannot see (a script) still need them. So it adds a second mechanism instead of replacing
one. The invariant ("never runs without the policy") is met by refusing; the C5 finding
itself offers "or refuse the launch".

## Refuting my own test

- **(a) Genuine red?** Yes. `engine/scripts/run-verify.sh` (the C4 runner, run with
  `timeout`) reverts the production hunks and re-runs `template/tests/test_driver_slice.py`:
  green leg `Ran 116 tests … OK`; red leg `Ran 116 tests … FAILED (failures=130)`, no load
  failure → `PDCA-EVIDENCE: C4 PASS`. Log: `results/issue_936/.c4-local.log`. In the main
  refusal test all 35 `refused` and 20 `confined` rows fail at both sites on the base (110
  sub-cases); the 17 `unchanged` rows pin "no change" and are green on both legs. Run
  against iteration 2's `leaves.py` (the rejected attempt, rebuilt from
  `iteration-v2/patch.diff`), the final test fails 40 sub-cases: the 14 new refused rows
  and the 6 new unchanged rows (quoted `;`, quoted `|` and `( )`, an escaped `;`,
  `$(date)claude`, a quoted here-document, `command -v claude`), each at both sites.
  Then each new rule was broken on purpose, one at a time, and the refusal test re-run
  (file restored after each): no `--` check → the 5 `--` rows red (10 sub-cases); no
  dangling-option check → the 2 dangling rows (4); no "more than once" check → the
  duplicate row (2); no check on the family's own `--setting-sources` → that row (2);
  `--restricted` / `--managed-settings` not known → their row each (2 + 2); the harness's
  words left out of `own` → the `effort_argv` row (2); `command -v` taken to run → its
  unchanged row (2); `eval` not read → the `eval` row (2); no substitution read inside
  `"…"` → that row (2); here-document bodies read as commands → that row (2); a `$(…)`
  ending the command, as the old reader had it → the `$(date)claude` row (2).
- **(b) Production path?** Yes. Every row goes through the real `_run_review_sandboxed` and
  `_run_advisory_sandboxed` and the real `_invoke`; only `progress.run_with_heartbeat` (the
  process start) is replaced (`_check_site`, `test_driver_slice.py:599`). The command line
  asserted on is the one `_invoke` built, and the seed is read from the cwd that command
  would start in. No test calls `_launch`, `_ShellLine` or `_claude_check_leaf` directly,
  and the test imports only API that exists on the base (C4's red leg loads the module).
- **(c) Fixture includes the fault?** Yes. The refused rows put the real failing shapes on
  the leaf: `claude -p --`, `env -S 'claude -p --'`, `npm exec <pkg> -- -p --`, a real
  `[families.claude] effort_argv = ["--", "{effort}"]` with `effort = "high"`, a real
  `stream_argv` ending in `--setting-sources=project`, `claude -p --model`,
  `--restricted --tools Bash,Read`, `--managed-settings`. The unchanged rows are the exact
  near misses the reviewer reported (a shell that only prints quoted punctuation).

Other runs: docs gate (`engine/scripts/run-docs-check.sh`): `lint_docs: OK`, 70 pages
rendered, link audit OK. T3 (`engine/scripts/run-suite.sh`, on the final tree): root suite
`Ran 52 tests … OK` (includes the copier render and `copier update` cases), driver suite
`Ran 2990 tests … OK (skipped=2)`; log
`results/issue_936/.t3-local.log`. `git diff --check` clean; no new line over 100 columns
in the Python files. The target has no commit hooks, pre-commit config or Python
formatter, and its CI runs no Python linter (`.github/workflows/`), so nothing else runs
before commit. `results/issue_936/.leaves.py.wip` is iteration 2's scratch copy; it is not
part of this patch.

## BLOCKING live check — for sign-off

Not done: it needs a live Claude Code session under the vendor sandbox, which only a human
runs. The steps are in `results/issue_936/MANUAL-VERIFICATION.md` (Verdict left blank).
Step 3 drives the REAL advisory site and the real `_invoke`, swapping only the process
start. Dry-run at Do this round, no model started: it printed one `--setting-sources
project` at the end of `['claude', '-p', '--permission-mode', 'acceptEdits',
'--allowedTools', 'Read,Bash,Grep,Glob', '--setting-sources', 'project', '--output-format',
'stream-json', '--verbose']` and `enabled: True`, `allowUnsandboxedCommands: False`,
`failIfUnavailable: True`, with no grant. Host facts re-measured: `/usr/bin/bwrap` (first on
PATH) fails the nested-userns probe (rc 1); `/usr/local/lib/crpdca/bwrap` passes (rc 0);
`kernel.apparmor_restrict_unprivileged_userns = 1`; Claude Code 2.1.332.

No `NEEDS-HUMAN external dependency:` marker: Plan named this host dependency in
`External dependencies`, and the working bwrap is present.

## Warning for THIS instance (pdca-pdca)

Root `pdca.toml` runs two claude Check advisories with no exemption: `adversary` and
`code-review` (`[[leaves.advisory]]`, family `claude`); `[leaves.sandbox]` holds only
`network_access = true` for codex. Once this lands, both advisories are always seeded with
`failIfUnavailable`, so on this host they **refuse to start (a `sandbox-empty` placeholder
and a §6 item) unless the flow's PATH has a working bwrap first**, for example a symlink to
`/usr/local/lib/crpdca/bwrap` in a directory before `/usr/bin`. The codex reviewer is
unaffected. None of this round's new refusals applies to them: both argv end on
`--allowedTools Read,Bash,Grep,Glob` and get `--model` / `--effort` after it, and the
`confined` row at `test_driver_slice.py:2280` is the adversary's exact argv, model and
effort.
