# Build notes — issue 916, iteration 5: reviewer sandbox seed denies credential reads

Target: `eduralph/pdca-harness` @ `main`, built in the lane worktree
(`$PDCA_WORKTREE` = `pdca-harness-0.59.pdca-wt-l1`, detached at `a36826c`, the bundle's
`stack-base-tip`; `origin/main` is its ancestor). Line numbers are in the PATCHED tree. Every
`leaves.py` citation is `template/src/pdca_harness/leaves.py`; every test citation is
`template/tests/test_driver_slice.py`.

This round started from iteration 4's patch (`iteration-v4/patch.diff`, re-applied unchanged —
`git apply --check` was clean on `a36826c`) and changes only the five items of the round-4
sign-off ("rebuild narrowly for regressions this patch itself introduces"). The named-minimum
design and the rest of the list are kept as they were; deny-`$HOME` + `allowRead` and the
socket/keyring denies are out of this round (§10). The 11 deferred findings are the human's.

## The five sign-off items

### 1. Maven / Gradle / Composer files dropped from the deny list

- Removed from `_CREDENTIAL_HOME_PATHS` (`leaves.py:3024`): `~/.m2/settings.xml`,
  `~/.m2/settings-security.xml`, `~/.gradle/gradle.properties`,
  `~/.config/composer/auth.json`, `~/.composer/auth.json`; from `_CREDENTIAL_ENV_PATHS`
  (`:3059`): the `GRADLE_USER_HOME`, `COMPOSER_HOME` and `$XDG_CONFIG_HOME/composer` rows. The
  reason sits beside the `.gitconfig` one in the code (`:3014-3019`) and in docs 05
  (`docs/05-check.md:727-738`, which calls it a known gap and says what to do instead).
- `COMPOSER_AUTH` stays in the variable scrub (`_DENIED_ENV_VARS`, `:3106`): an unset variable
  does not stop composer from starting, so the sign-off's reason does not apply to it.
- Not verified here: `mvn`, `gradle` and `composer` are not installed on this host, so "the
  tool stops on an unreadable file" is the sign-off's call, not something I reproduced.
- Test: `test_build_tool_files_read_at_every_start_are_not_denied` (`:1325`) — with
  `GRADLE_USER_HOME`, `COMPOSER_HOME` and `XDG_CONFIG_HOME` set, none of the eight paths (both
  spellings) is in `denyRead` or a `Read` rule, while `$XDG_CONFIG_HOME/gh` still is. The
  tables `_CREDENTIAL_LOCATION_VARS` (`:34`), `_HOME_CREDENTIALS` (`:45`) and the `named` map
  lost the same entries.

### 2. `~/.claude`: whole to the commands, entry by entry to the Read tool

**The regression, confirmed two ways before changing anything.**

- Binary (Claude Code 2.1.322, `strings` of `~/.local/share/claude/versions/2.1.322`): the Read
  tool's permission check (`dM`) loops over the `permissions.deny` rules FIRST and returns
  "Permission to read … has been denied"; only later does it reach `eRe`, whose
  `"Tool result files are allowed for reading"` covers the session's
  `<config>/projects/<project>/<session>/tool-results/`. So the vendor does NOT exempt it from a
  deny rule. The project folder name is the cwd with every non-alphanumeric turned into `-`
  (`VL`), unless `CLAUDE_CODE_PROJECT_DIR_NAME` applies.
- Live (this host, the unconfined bwrap first on PATH, `--model haiku`, `--setting-sources
  project`): with round 4's shape (`denyRead` + `Read(//~/.claude/**)`) a `seq 1 400000` output
  was saved to `~/.claude/projects/…/tool-results/b6xsx3z36.txt` and the Read tool was
  REFUSED on it ("File is in a directory that is denied by your permission settings").

**What changed** (comment `leaves.py:3119-3133`):

- `~/.claude` left `_CREDENTIAL_HOME_PATHS`, and `CLAUDE_CONFIG_DIR` left
  `_CREDENTIAL_ENV_PATHS`; both are "config dirs" now (`_claude_config_dirs`, `:3205`: `.claude`
  under each home from `_credential_homes`, plus `$CLAUDE_CONFIG_DIR`).
- To the leaf's COMMANDS (the re-run's untrusted code) each config dir is still denied WHOLE in
  `denyRead` (`_confine_credentials`, `:3318-3322`), so they see it empty, including entries
  made during the run.
- To the Read TOOL it is denied entry by entry (`_claude_config_read_rules`, `:3229`): every
  entry except `projects` — the union of what is there when the policy is written
  (`_claude_config_entries`, `:3214`, `os.scandir`) and a fixed list of the CLI's own
  (`_CLAUDE_CONFIG_ENTRIES`, `:3134`: `.credentials.json`, `settings*.json`, `history.jsonl`,
  `file-history`, `session-env`, `shell-snapshots`, `ide`, …, so one created during the run is
  denied too) — plus, under `projects`, the session history by pattern
  (`_CLAUDE_PROJECT_DENIES`, `:3142`): `*/*.jsonl` (every transcript), `*/*/subagents/**`,
  `*/memory/**`.
- What stays readable, and only to the Read tool: saved tool outputs — the leaf's own (the
  point) and other sessions'. A deny rule cannot leave out the leaf's own session (rules have
  no exception syntax, and the Read tool checks denies first), so this is the residual gap the
  sign-off allowed for with "if possible". Said in the code comment and docs 05
  (`docs/05-check.md:712-725`). The commands see none of it.
- Rejected: (a) `allowRead` of the leaf's own project folder for the commands — it would let
  the untrusted re-run read the leaf's own transcript, which holds whatever the Read tool read
  (other sessions' saved outputs included): a chain the whole-dir `denyRead` breaks; (b)
  enumerating every existing project folder as a Read deny, to also cover other sessions'
  saved outputs — 882 folders on this host, one more per leaf run, so 882+ rules (about
  70 KB) in every seeded file, growing; and the CLI's schema says Read denies are merged into
  the sandbox's `denyRead`, where Linux turns each path into a mount per Bash call (`yg`/`Yw`
  in the binary). I did not see that merge for project-scope rules in the debug log, but did
  not want 882 mounts riding on it. Three pattern rules cover every transcript instead; (c)
  pointing `CLAUDE_CONFIG_DIR` at a scratch dir — it moves the OAuth login, and copying
  `.credentials.json` risks rotating the operator's refresh token.

**Live, round-4 shape vs round-5 shape** (hand-written policies first, then the ACTUAL file —
see "Live pre-run" below): with the per-entry rules the Read tool READ the leaf's own saved
output, and was REFUSED on `~/.claude/settings.json` and on another project's transcript; Bash
`ls -A ~/.claude | wc -l` printed `0`; per-call Bash latency was the same as round 4's
(1-3 s per call in both; the debug log showed no glob expansion).

**Tests:** `test_the_config_dir_is_denied_whole_to_commands_and_by_entry_to_the_read_tool`
(`:1350`): a home whose `.claude` holds a file, a dir, an unknown entry and `projects`, and a
`$CLAUDE_CONFIG_DIR` with two entries; for each dir, both spellings: in `denyRead`; the set of
`Read(/<dir>/…)` rules equals exactly the entries (named + present, minus `projects`) plus the
three `projects` patterns; no rule names the dir itself; none names `tool-results`.
`test_the_home_the_system_records_is_denied_beside_home` (`:1441`) and
`test_an_empty_home_is_not_the_root_directory` (`:1459`) now also check the config dir under
each home (and that an empty `$HOME` does not deny `/.claude`).

### 3. The operator's own user-scope read denies are copied into the seed

- `_operator_read_denies` (`leaves.py:3259`) reads `settings.json` in each config dir and
  returns its `sandbox.filesystem.denyRead` paths and its `permissions.deny` `Read(...)` rules;
  `_confine_credentials` adds them (`:3323-3325`). Nothing else of that scope is copied
  (`allowRead`, `excludedCommands`, `allow`, non-Read denies — the flag exists to keep those
  out). Best-effort with a stderr note, as the CLI itself is with a file it cannot parse.
- Meaning is preserved, read out of 2.1.322 (`Ad`/`ton`/`hzs`/`uyo`): in USER settings a
  `Read(/x)` rule is relative to the settings file's dir (`hzs` → `qun` = the config dir), so it
  is written out absolute for that dir, both spellings (`_user_scope_read_rule`, `:3249`);
  `//x`, `~/x` and cwd-relative rules mean the same in the project scope and are copied as
  they are. A `denyRead` path: `//x`/`/x` absolute, `~` each home, relative under the config
  dir (`_user_scope_paths`, `:3238`).
- The live debug log confirms the loss this repairs: "Sandbox: ignoring permission rules and
  sandbox.filesystem entries from disabled setting source userSettings".
- Also applies to the plan seed (same `_confine_credentials`), as defence in depth.
- Docs 05: "Your own read denies" (`docs/05-check.md:740-750`, the bullet pointing to it
  `:668-670`) and impact (i) (`:812-814`); `_settings_scope_argv`'s docstring
  (`leaves.py:3388-3391`); `template/pdca.toml.jinja:875`.
- Test: `test_the_operators_own_read_denies_ride_into_the_seed` (`:1389`): user settings with
  four `denyRead` spellings, `allowRead`, `excludedCommands`, a network grant, seven deny rules
  and an allow rule, plus a `$CLAUDE_CONFIG_DIR/settings.json`; asserts the converted paths and
  rules are in, `Read(/keys/**)` is not left verbatim, the non-Read denies and bare `Read` are
  out, and no `allowRead` / `excludedCommands` / `allow` / `network` appears anywhere; then an
  unparseable user file costs only the extras.

### 4. A failed run whose every Bash call died at sandbox start is `sandbox-empty`

- `_sandbox_start_account` (`leaves.py:4699`) now reads `bash.sandbox_start_failure()` FIRST in
  the failed-run branch (`:4729-4731`), before the "any Bash result settles it" return.
  Docstring `:4712-4721`. Shared by all three sites, so the plan site gets it too.
- Test: a third case in `test_a_check_leaf_its_sandbox_refused_is_filed_as_sandbox_infra`
  (`:1778`): the pinned `claude_sandbox_cannot_start.stream.jsonl` replayed with exit 1, at both
  Check sites → `sandbox-empty`, the vendor's `apply-seccomp:` line quoted. The existing
  "not refusals" guards (a Bash call that RAN or exited non-zero for itself, then a close
  leading with the refusal line) still pass: their errors do not start with the helper prefix,
  so `sandbox_start_failure()` is empty for them. Fixtures README (`template/tests/fixtures/
  README.md:341-345`) says the exit-1 pairing is synthetic.

### 5. Claude behind a launcher, under a family the harness does not know

I did both of the sign-off's options, each where it is precise:

- **Refuse an unknown family at a Check site** (`_unknown_family`, `leaves.py:3434`; raised from
  `_seed_sandbox_settings` at `:3631-3634`, before anything is written, so both Check sites
  route it to `_refuse_unseeded`: not spawned, settled log, `startup-empty`). Unknown = neither
  built in (`claude`, `codex`, `gemini`, `generic`) nor a `[families.<name>]` table (an empty
  table counts — config keys are normalised at load, `config.py:892`), and no family at all.
  That closes every launcher (an opaque script included) under such a family, which detection
  alone cannot.
- **Detect claude anywhere in argv** for the families it does know (`_reads_seeded_settings`,
  `:3418`; `_CLAUDE_BINARIES` / `_CLAUDE_PACKAGE`, `:3414-3416`): the binary as any word
  (`env claude`, `timeout 900 claude`) or the npm package (`npx @anthropic-ai/claude-code`,
  `node …/@anthropic-ai/claude-code/cli.js`). Matched on the exact basename, not a substring,
  so `claude-3-opus` as a model name does not trip it. A known family running claude through
  an opaque script is taken at its word — the residue, said in the docstring and docs 05.
- `_seed_sandbox_settings` now takes the leaf (`:3492`, was `argv`); both callers pass it
  (`:3836`, `:4268`). Comments: `_refuse_unseeded` (`:3777`), `_FAIL_STARTUP` (`:3903-3906`).
- Cost and scope: a Check leaf with an undeclared ad-hoc family that ran before now refuses
  until its family is named or declared. That narrows the brief's "other family reviewer →
  unchanged" to families the harness knows; the sign-off chose this. The shipped template
  always writes a `family` for every Check leaf. This instance's Check leaves are `codex` and
  `claude`, so nothing changes here. One test fixture was hit — next bullet.
- Docs 05 (`docs/05-check.md:781-796`), `template/pdca.toml.jinja:875-881`.
- One existing test had to name its family: `template/tests/test_reviewer_target_git.py:48-50`
  and `:204-205` used `LeafConfig(mode="command")` (no family) at both Check sites, so the
  first full-suite run failed its three tests ("the leaf was never handed a `$PDCA_TARGET`" —
  refused, not spawned). They test the git target handed to the leaf, not its family; they now
  say `family="generic"`, the very profile the empty name resolved to, so nothing they check
  changes. No other test runs a familyless or unknown-family leaf at a Check site (searched;
  the full suite below agrees).
- Tests in `test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned` (`:1505`): five
  unknown-family cases (the binary, `env`, `npx`, an opaque launcher, no family at all) and two
  `generic` cases (`env`, `node …/cli.js`), each at both sites — never spawned, `startup-empty`,
  the cause named, log settled; and an `unchanged` table (`:1608`): `gemini`, `generic` running
  another CLI, a declared custom family, a declared EMPTY table — each spawned, no confinement
  flag.

## Evidence

**(a) Red without the fix — yes, three ways.**

- **Main, through the project's C4 gate** (`engine/scripts/run-verify.sh` from the instance root,
  `PDCA_BUNDLE` / `PDCA_WORKTREE` set, `timeout 1200`), on the final `patch.diff` (sha256
  `ad34d289…c4d69`): green `Ran 101 tests … OK`, `Ran 32 tests … OK` (`test_plan_advisory`),
  `Ran 3 tests … OK` (`test_reviewer_target_git`); red (production hunks reverted)
  `Ran 101 tests … FAILED (failures=69)`, 0 errors, 0 loader failures, the other two modules
  OK; `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Every new case is among
  the 69. The worktree was byte-identical to `patch.diff` afterwards (`cmp`).
- **Round 4's code** (`a36826c` + the v4 patch's `template/src` hunks rebuilt into
  `.cache/do916v5/r4/`; this round's test file): `Ran 101 tests … FAILED (failures=21)` —
  exactly this round's cases: item 1 (2 tests: the build-tool test, and the named-location
  test, whose "a variable adds only its own locations" check fails on exactly
  `…/xdg/composer/auth.json`, both spellings), item 2 (2), item 3 (1), item 4 (2 subtests),
  item 5 (14 subtests).
- **Each piece alone** (`.cache/do916v5/mutate.py`: undo one piece in a scratch copy of `src`,
  13 runs, the real tree never written; `mutate.log`): re-listing `~/.m2/settings.xml` or the
  `GRADLE_USER_HOME` row → the build-tool test; a whole-dir Read deny → the config-dir test and
  the passwd-home test; no directory scan → the config-dir test; no `projects` patterns → the
  config-dir test; the config dir out of `denyRead` → the config-dir, passwd-home and
  empty-home tests; no operator denies, a `/x` rule kept verbatim, a relative path under the
  home instead of the config dir → the operator test; the dead-Bash check after the early
  return → the 2 new item-4 subtests; every family known → the 10 unknown-family subtests;
  claude only as `argv[0]` → the 4 `generic` subtests; an empty declared table treated as
  unknown → its 2 `unchanged` subtests. Nothing else went red in any run.

**(b) Production path — yes.** The tests drive `_run_review_sandboxed` and
`_run_advisory_sandboxed`, which call the real `_seed_sandbox_settings` →
`_confine_credentials`, and read the file the seed wrote in the leaf's temp cwd. The item-4
case spawns a real subprocess (`_REPLAY_CLAUDE`) through `_LeafHarvest.run` →
`_invoke_leaf_resilient` → `_invoke` → `progress.run_with_heartbeat` → `_sandbox_start_account`.
The family cases resolve the profile through the real `Config.profile` / `families.resolve`
and replace only `_invoke`, to count spawns.

**(c) Fixture includes the fault — yes.** The config-dir test puts real entries (a credentials
file, a dir, an unknown entry, `projects`) in a real `.claude` under a symlinked home; the
operator test writes real user settings files with every rule shape; the item-4 case replays the
pinned dead-Bash stream (the vendor's own `apply-seccomp:` bytes) with a non-zero exit; the
family cases use real `[families.*]` tables and real launcher argv.

**Whole suites, on the final tree.** T2 through `./engine/scripts/run-docs-check.sh`:
`lint_docs: OK`, `render_site: wrote 70 page(s)`, `link audit OK`. T3 through
`PDCA_WORKTREE=… ./engine/scripts/run-suite.sh` (under `timeout`): see "Final suite run" at
the end. The first T3 run failed only `test_reviewer_target_git`'s three tests (item 5's
fixture change, above), in the driver suite and in the rendered-template copy the root suite
runs; the run after that change was clean (root `Ran 52 tests … OK`, driver
`Ran 2972 tests … OK (skipped=2)`).

## Live pre-run on this host (evidence for (h), not a substitute)

Claude Code **2.1.322**, `--model haiku`, the unconfined bwrap first on PATH (a symlink in
`.cache/do916v5/bwpath`; probe rc=0). The harness's ACTUAL file, seeded by this round's
`_seed_sandbox_settings` from this instance's config and its claude advisory leaf:
`seeded: True`, `argv: ['--setting-sources', 'project']`, 30 `denyRead` entries, 33 `envVars`,
68 permission denies, `~/.claude` in `denyRead`, no whole-dir `Read` rule for it, the three
`projects` patterns, no Maven/Gradle/Composer path. Session in that directory with
`GH_TOKEN=canary-env-916`:

| step | result |
|---|---|
| `echo sandbox-ran` | `sandbox-ran` |
| `GH_TOKEN` | `UNSET` |
| `cat ~/.claude.json` | `Permission denied`, `rc=1` |
| `ls -A ~/.claude \| wc -l` | `0` (32 outside) |
| `seq 1 400000` | saved to `~/.claude/projects/<project>/<session>/tool-results/bdfx04w1z.txt` |
| Read that file, offset 1, limit 3 | **READ**: `1`, `2`, `3` |
| Read `~/.claude/settings.json` | REFUSED |
| Read another session's transcript (`-tmp-pdca-advisory-…/….jsonl`) | REFUSED |
| Read `/proc/self/environ` | REFUSED |

The model's closing notes misread two results (it called the scrubbed canary "not wired up",
and the `0` count "unreliable"); the raw tool results above are what was checked.

## Vendor schema checked

Claude Code **2.1.322** on this host (the planner checked 2.1.319). The `denyRead` /
`credentials.envVars` shapes are unchanged. New this round, read out of the binary: the Read
tool's deny-before-exemption order (`dM`), the tool-results path (`Tn`/`KA`), the project-key
rule (`VL`, `CLAUDE_CODE_PROJECT_DIR_NAME`), the per-source path roots (`Ad`, `ton`, `hzs`,
`uyo`), and the schema line "allowRead: Paths to re-allow reading within denied regions".

## Criterion (h) — BLOCKING, by hand

`MANUAL-VERIFICATION.md` in this bundle carries the steps — round 4's, plus: the seed call
passes the leaf, three greps on the seeded file (no whole-dir Read deny of `~/.claude`; the
transcript pattern; your own user denies if you have any), command 8 (`seq 1 400000`) and the
Read checks on the saved output (must be READ), `~/.claude/settings.json` and another session's
transcript (must be REFUSED). The heredoc is unquoted now so `$OTHER` fills in; every `$` the
model must see is escaped (I rendered it to check). A `MANUAL-VERIFICATION.md` on a built bundle
does not reach §6 by itself, so this marker is what puts (h) in §6 and makes C6 block accept
until it is ticked:

NEEDS-HUMAN external dependency: nested-userns-bwrap — criterion (h): run MANUAL-VERIFICATION.md on a Linux host whose first `bwrap` on PATH can create nested user namespaces (here: /usr/local/lib/crpdca/bwrap first on PATH; /usr/bin/bwrap fails), and tick only when every check there holds

As in rounds 1-4 the proposed doctor row is deliberately NOT fenced as toml: this instance sets
`[driver].dependency_halt = true` (`pdca.toml:260`), and `dependency_halt.proposed_rows`
collects every toml-fenced row and runs its `cmd` (the instance's
`src/pdca_harness/dependency_halt.py:97-114`). On the flow's PATH the first `bwrap` is
`/usr/bin/bwrap`, so the probe would fail and the bundle would skip its gates and reviewer
although its offline legs ARE checkable. The brief gives this doctor row to child-2:

```text
[[doctor.checks]]
id    = "nested-userns-bwrap"
cmd   = "bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true"
hint  = "Ubuntu 24.04+: AppArmor denies nested user namespaces to /usr/bin/bwrap. Install a bwrap copy with an AppArmor profile granting `userns` and put it first on PATH (docs 05, 'The leaf sandbox denies credential reads')."
level = "MISSING"
```

## THIS instance (pdca-pdca) after this lands

`pdca.toml` runs two claude `[[leaves.advisory]]` leaves (`adversary`, `code-review`). They
always run with `failIfUnavailable: true`, so they REFUSE (`sandbox-empty`, §6) unless the
flow's PATH has the working bwrap first — on this host, a directory holding a `bwrap` symlink to
`/usr/local/lib/crpdca/bwrap` ahead of `/usr/bin` in the shell that runs `pdca-pdca flow`.
Their `family = "claude"` is known, so item 5 does not touch them; the reviewer is codex and
unchanged. `~/.claude/settings.json` here has no `denyRead` or deny rules, so item 3 copies
nothing on this host. Auth kept in user settings (`apiKeyHelper`, `env.ANTHROPIC_API_KEY`) must
still move to the environment; this host uses the OAuth login, which the leaf process reads
itself.

## Commit-readiness

The target has no formatter, linter or git hooks (no `.pre-commit-config.yaml`,
`pyproject.toml`, `setup.cfg`, `tox.ini`; no `core.hooksPath`; `CONTRIBUTING.md` names none),
as rounds 3-4 found. Its CI runs DCO (a publish-time sign-off), the docs check (clean above)
and docs-immutability, which covers only frontmatter-carrying files under `docs/design/` —
`docs/05-check.md` is neither. `git diff --check` is clean. One added line is over 99
characters (a 100-character test name, `test_driver_slice.py:1350`); main's own copy of that
file has ten such lines (up to 121) and `leaves.py` four, and nothing checks line length.

## Housekeeping

Scratch for this round is in the worktree's ignored `.cache/do916v5/`: the binary's strings
dump, the two experiment policies and sessions (`live-p0`, `live-p1`), the actual-seed session
(`live-s`), `bwpath/bwrap`, round 4's rebuilt `src` (`r4/`) and docs (`r4docs/`), `mutate.py`
and its 13 copies (`mut/`), and the logs (`c4.log`, `c4-final.log`, `t3.log`, `t3-final.log`,
`t3-last.log`, `mutate.log`, `vs-r4.log`). The live sessions also left their own transcript
folders under `~/.claude/projects/` (the CLI's normal session storage). Nothing deleted;
cleanup is the harness's.

## Final suite run

On the final tree (worktree byte-identical to `patch.diff`, checked with `cmp` after every
gate): T3 `PDCA_WORKTREE=… ./engine/scripts/run-suite.sh` → root `Ran 52 tests … OK`, driver
`Ran 2972 tests … OK (skipped=2)`, `PDCA-EVIDENCE: root suite OK, driver suite OK`. C4 and T2
as above.
