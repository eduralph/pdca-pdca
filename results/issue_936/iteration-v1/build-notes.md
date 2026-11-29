# Build notes — #936 claude-check-leaf-always-runs-under-seeded-policy

Build base: the wave base in the lane worktree, `f4df6fb` (`main` + accepted #934 + #935).
Every `path:line` below is on that tree with the patch applied. The brief's line numbers
are `main`'s, so they have shifted (#934 and #935 added ~650 lines to `leaves.py`).

## What changed

**Always seeded, fixed flag, refuse instead of falling back** (`template/src/pdca_harness/leaves.py`)

- `_claude_check_leaf` (`leaves.py:3875`) decides whether a Check leaf runs Claude Code, and
  if it does but cannot be confined, why. Claude by family: profile name `claude`, or a
  profile on `claude-stream-json`. Claude by command: `_claude_command` (`:3810`), for every
  family except `_NOT_CLAUDE_FAMILIES = {codex, gemini}` (`:3741`).
- `_claude_command` (`:3810`) walks launchers (`_LAUNCHERS`, `:3749`): `env` with `-S` /
  `--split-string[=]` / clustered `-vS` split by `shlex` (`_split_words`, `:3782`) and
  re-parsed as env reads it; `timeout`/`nice`/`sudo`/…; `npx`/`pnpx`/`bunx`; `npm`/`pnpm`/
  `yarn`/`bun` with a run verb; `node …/cli.js`. Claude Code = binary `claude`/`claude.exe`/
  `claude.cmd` or the `@anthropic-ai/claude-code` package path/spec, as the command only.
  It also returns whether appended flags REACH the CLI: false for `npm exec <pkg>` with no
  `--` (npm parses later switches as its own) and for `npx -c` / `npm exec -c` strings.
- "Cannot be confined" (`:3875-3907`): a `--settings` or non-`project` `--setting-sources`
  in the claude command's own words (after `-S` splitting) or in the family's `stream_argv` /
  `effort_argv` (`_settings_flags`, `:3860`); or a launcher whose appended flags don't reach.
- `_settings_scope_argv` (`:3954`) returns exactly `_CLAUDE_SCOPE_ARGV` (`:3735`, the
  built-in `--setting-sources project`) for any claude Check leaf, whatever the
  `[families.claude]` override says (`:3978-3979`). Other families keep the old rule.
  `_sandbox_argv` (`:3915`) passes `leaf` through.
- `_seed_sandbox_settings` (`:3985`) raises `_LeafNotSpawned` (`:3910`) for an unconfinable
  claude leaf (`:4068-4074`); seeds `enabled` / `allowUnsandboxedCommands: false` /
  `failIfUnavailable` for every claude leaf (`:4134-4148`), exemption or not; carries the
  operator's denies (`:4182-4183`); and on ANY seed failure for a claude leaf raises
  `_LeafNotSpawned` naming the seed path and error (`:4190-4197`) instead of the ambient
  fallback. The #290 fallback stays for non-claude families only (`:4198-4215`).
- `_refuse_unspawned` (`:4280`) writes a SETTLED error log (`state.settled_record`, reason
  passed through `neutralize_leaf_text`) and then the placeholder with `_FAIL_STARTUP`.
  Called from `_run_review_sandboxed` (`:4329-4334`) and `_run_advisory_sandboxed`
  (`:4755-4760`), before anything is spawned.
- `_FAIL_STARTUP` comment (`:4396-4398`) and prose (`:4501-4508`) now name "the harness could
  not write the sandbox policy the leaf must run under (or confine the leaf to it)". The
  `assemble` status table is untouched: still four labels, `startup-empty` reused.

**Operator read denies** (`leaves.py:3600-3732`)

- `_operator_read_denies` (`:3647`) reads `settings.json` under each `_claude_config_dirs`
  dir; carries every `sandbox.filesystem.denyRead` path (`_user_scope_paths`, `:3600`: `//x`
  and `/x` absolute, `~` under each home spelling, else under the config dir) and every
  `permissions.deny` `Read(...)` rule (`_user_scope_read_rules`: `/x` made absolute under
  the config dir). An `allowRead` is carried only when: no glob character; its
  `os.path.normpath` form is at/under one of that file's own non-pattern denies; and NO
  spelling from `_allow_spellings` (`:3636`: as given, folded, each link resolved via
  #935's `_spellings_along`, each folded again) lies in or holds a harness `denyRead` entry
  (`_meets`, `:3628`, which reuses #935's `_reaches`, so `?` and case match as the CLI
  matches). This fixes round 6's `..` + symlink gap: round 6 compared only the as-given and
  `resolve()` spellings, so `~/src/../.ssh` with `~/src` → `/data/src` became
  `/data/.ssh` and slipped through; the folded `~/.ssh` is now checked. Dropped ones are
  named on stderr. Unparseable settings → stderr note, seed still written.
- `_carry_operator_denies` (`:3715`) is applied to the CHECK seed only, for claude leaves.

**Families** (`template/src/pdca_harness/families.py`)

- `BUILTIN["other"] = FamilyProfile(name="other")` (`families.py:140`): the template's
  "Other / not yet wired" choice is known (no "unknown family" note), resolves to the
  generic profile, and an instance's own `[families.other]` applies on top. The template
  renders no `[families.other]` table, so `copier update` can't create a duplicate.
- Docstring / field comments: `families.py:10-17`, `:72-74`.

**Docs / template comment**

- `docs/05-check.md`: "Where it holds" table rewritten (`:696-706`); new section
  `#### Every claude Check leaf runs under that policy, or does not run` (`:847`) covering
  always-seeded, the fixed flag, the refusals, which leaves count as claude, the trust
  boundary, operator denies, and impacts (i)–(iii) incl. an AppArmor `userns` profile
  example; the exemption section no longer says (0)–(2) ride on the list.
- `docs/09-configuration-reference.md:155`, `docs/11-troubleshooting.md:155-167`,
  `template/pdca.toml.jinja:868-881`.

## Decisions a human should check

1. **Overrides are forced, not refused.** `[families.claude] settings_scope_argv = []` or
   `["--setting-sources","user,project,local"]` → the leaf runs seeded with exactly
   `--setting-sources project`. I read (a) "its argv carries exactly `--setting-sources
   project`, whatever `[families.claude] settings_scope_argv` says" and the Scope line
   "(force the built-in flag)" as forcing. Round 6 refused these. Same code size either way
   (a one-line branch at `:3978`), so the cost isn't the deciding factor; the brief's text is.
2. **Which families have their command read.** The brief says a known non-claude family is
   taken at its word, that no-family/unknown resolves to generic and is then judged by
   command, and that `other` is "known". I made the taken-at-its-word set just `codex` and
   `gemini` — the built-ins that name a non-Claude vendor. `generic`, `other` and an
   instance's own `[families.X]` names are judged by command too. Why: they name no CLI, and
   all resolve to the generic profile the brief's rule is written against. Under the
   literal reading, `family = "generic"` or `"other"` with `argv = ["claude","-p"]` would
   escape the policy, and that is the invariant's own hole. Cost of my reading: a leaf under
   one of those names whose command really is Claude Code now gets the seed and the flag
   (which is the goal). A non-claude CLI is unaffected (rows in the test). If you want the
   literal reading, `_NOT_CLAUDE_FAMILIES` (`:3741`) grows to "every built-in and declared
   name but claude": a one-line change, and the `other` rows in the test move to the
   unchanged table.
3. **No render-time test for `other`.** The patch doesn't change what the template renders
   (no `[families.other]` table is added), so a render test would be green before and after.
   The `other` behaviour is pinned by unit tests: `test_the_templates_other_family_is_known`
   (`test_driver_slice.py:2307`) and the `other` rows in the refusal test. I did not add
   `tests/test_render_other_family.py`.
4. **Operator-deny carry-over on the Check seed only.** The plan seed also runs with
   `--setting-sources project` and drops the operator's denies the same way, but its
   content is #935's and its fallback is out of scope here. Adding it there would be one
   call in `_seed_plan_sandbox_settings` (`:4220`). Possible follow-up.
5. **Doctor still doesn't expect the sandbox deps without an exemption.**
   `doctor._sandbox_expected` (`doctor.py:174`) only requires bwrap/socat when
   `unsandboxed_commands` is set. A claude Check leaf now always needs them, so
   `pdca doctor` won't warn before a run; the leaf refuses at start instead (`sandbox-empty`,
   #934's route). The brief puts doctor rows in #917.
6. **Detection limits (documented as the trust boundary in docs 05):** an opaque launcher
   (a shell script, `sh -c`, `node -e`) isn't seen through; `sudo -u other claude` is
   detected and seeded, but the deny lists the operator's home, not the other user's.

## Rejected alternatives

- **Round 6's "refuse any unknown family"** — the brief replaced it: unknown/none resolves to
  generic and is judged by command, and the two pinned rows (`claude -p` seeded;
  `my-reviewer --flag` spawned with no seed) are in the test.
- **Rendering `[families.other]` in the template** (round 6) — breaks instances that already
  declare one (duplicate TOML table). Replaced by the BUILTIN entry.
- **Leaving `npm exec` without `--` "seeded and appended"** — npm would eat
  `--setting-sources project`, so the CLI would load user scope beside the seed. Refused
  instead; 2 lines in `_claude_command` (`:3855-3856`) plus the `ended` flag.
- **Using the `NEEDS-HUMAN external dependency:` marker for the live check** — wrong
  channel. Plan listed this host dependency, and the marker feeds `dependency_halt`
  (refuted here anyway: the working bwrap is present). I used `MANUAL-VERIFICATION.md` as
  the brief says.

## Refuting my own test

- **(a) Genuine red?** Yes. `engine/scripts/run-verify.sh` (the C4 runner) reverts the
  production hunks and re-runs `template/tests/test_driver_slice.py`: green leg `Ran 116 …
  OK`; red leg `Ran 116 … FAILED (failures=56)`, zero errors, no load failure → `C4 PASS`.
  Every new or rewritten test is among the reds except `test_a_stub_check_leaf_never_
  reaches_the_seed`, a guard that is green on both legs by design (stub leaves never seeded
  on `main` either). In the refusal test, 36 of 54 sub-cases go red (all `refused` and
  `confined` rows at both sites); the 18 `unchanged` rows pin "no change" and are green on
  both legs. Local run output: `results/issue_936/.c4-local.log`.
- **(b) Production path?** Yes. The tests drive the real `_run_review_sandboxed` and
  `_run_advisory_sandboxed` and read the file the real `_seed_sandbox_settings` writes in
  the leaf's cwd, with only `_invoke` (the subprocess spawn) replaced by a recorder. The
  refusal is read off the real placeholder and error log (`assemble.leaf_status`,
  `state.leaf_ran_and_failed`, `leaves.review_never_ran`). Detection is exercised through
  the sites, not by calling `_claude_command` directly. Only pre-existing API is imported.
- **(c) Fixture includes the fault?** Yes. The seed-failure cases make the seed's own
  `write_text` raise `OSError(28)` (and a `RecursionError` while building the deny); the
  unconfinable cases put the real `--settings` / `--setting-sources` / `npm exec` argv on
  the leaf; the override cases set the real `[families.claude]` tables; the operator-deny
  test writes a real `settings.json` in the fake host's config dir with a real `~/src`
  symlink for the `..` case. Nothing is curated out: both sites, exemption and none.

Other runs: `engine/scripts/run-suite.sh` (T3) — root suite `Ran 52 … OK` (includes the
copier render), driver suite `Ran 2990 … OK (skipped=2)`. Docs: `lint_docs.py` OK,
`render_site.py --check` link audit OK (new anchor present in all three pages),
`.github/docs-check/docs_links.py` 0 broken. `git diff --check` clean. The target repo has
no commit hooks and no Python formatter configured; long lines match the file's existing
style (only Markdown table rows exceed 100 columns).

## BLOCKING live check — for sign-off

The brief makes the by-hand live check part of the success criterion. It is NOT done: it
needs a live Claude Code session under the vendor sandbox, which only a human runs. The
steps are in `results/issue_936/MANUAL-VERIFICATION.md` (Verdict left blank). Host facts
measured at Do: `/usr/bin/bwrap` (first on PATH) fails the nested-userns probe (rc 1);
`/usr/local/lib/crpdca/bwrap` passes (rc 0);
`kernel.apparmor_restrict_unprivileged_userns = 1`; Claude Code 2.1.331. Step 2's seed
snippet was dry-run at Do (no model): it printed `--setting-sources project` and the three
boundary keys with no grants.

## Warning for THIS instance (pdca-pdca)

Root `pdca.toml` runs two claude Check advisories with no exemption: `adversary`
(`pdca.toml:892-900`) and `code-review` (`pdca.toml:918-925`); `[leaves.sandbox]` holds only
`network_access = true` for codex (`:1142-1143`). After this lands, both advisories are
always seeded with `failIfUnavailable`, so on this host they **refuse to start (a
`sandbox-empty` placeholder and a §6 item) unless the flow's PATH has a working bwrap
first**, e.g. a symlink to `/usr/local/lib/crpdca/bwrap` in a directory before `/usr/bin`.
The codex reviewer is unaffected. The operator's `~/.claude/settings.json` holds no
`apiKeyHelper` or `env` auth (checked by key name only), so impact (i) does not bite here;
its `model`, `outputStyle`, `enabledPlugins`, `permissions` and `autoMode` will no longer
apply to these advisories (their argv sets the model and tools).
