# Build notes — issue 916, iteration 4: reviewer sandbox seed denies credential reads

Target: `eduralph/pdca-harness` @ `main`, built in the lane worktree
(`$PDCA_WORKTREE` = `pdca-harness-0.59.pdca-wt-l0`, detached at `a36826c`, the bundle's
`stack-base-tip`; `origin/main` is its ancestor). Line numbers are in the PATCHED tree. Every
`leaves.py` citation is `template/src/pdca_harness/leaves.py`; every test citation is
`template/tests/test_driver_slice.py`.

This round started from iteration 3's patch (`iteration-v3/patch.diff`, re-applied unchanged —
`git apply --check` was clean on `a36826c`) and changes what the round-3 carry-forward names.
The approach was not rejected; three implementation findings were. The 11 deferred findings are
the human's; I changed nothing for them (one piece of new evidence on deferred item 7 below).

## Iteration 4 — the carry-forward, finding by finding

### 1. Retry attempts contaminated the final attempt's sandbox evidence

Every attempt of a retried leaf fed ONE `_BashSandboxProbe`, so a Bash call made before
attempt 1 died of a transient API error made the account return `None` for a later attempt's
refusal — filed `human-empty` / `infra-empty` instead of `sandbox-empty`, losing the host remedy.

- **Fix:** the retry loop gets a per-attempt hook. `_invoke_leaf_resilient` takes
  `on_attempt` (`leaves.py:722`) and calls it with the attempt number immediately before each
  attempt is spawned (`:771-772`; comment `:708-712`). `_BashSandboxProbe.new_attempt`
  (`:4494-4501`) clears the call ids, `ran` and `errors`. All three harvest sites pass
  `on_attempt=bash.new_attempt`: reviewer `:3729`, Check advisory `:4140`, plan advisory
  `:4644`. `_sandbox_start_account`'s docstring now says both readings are of the live
  attempt alone (`:4558-4561`). `_LeafHarvest.run` passes `**kw` through, so it needed no
  change.
- **Why reset BEFORE each attempt, not when one dies:** the final attempt dies too
  (`withdraw` runs for it before the loop breaks), and its evidence is exactly what the
  account must read. A reset on death would erase it. The mutation run below shows that
  version turning the round-2 "Bash ran, then a close LEADING with the line" guards red.
- **Why the plan site too:** round 3 made `_sandbox_start_account` the ONE reading for all
  three sites; fixing its input at two of them would make the shared reading mean different
  things per site. Cost at the plan site: one keyword argument plus one comment line. It also
  makes the plan site's "delivered without Bash" note (`_note_bash_unavailable`) describe the
  attempt whose review was filed. No behaviour of the plan site's seed or fallback changes.
- **Tests:** `test_a_retried_leaf_is_judged_by_its_live_attempt_alone` (`:1667`), at the
  reviewer, the Check advisory AND the plan site, each through the real spawn: attempt 1 is
  the pinned `echo hello` call (`claude_bash_ran.stream.jsonl` lines 1-2) followed by the
  pinned transient death (`claude_api_error_death.stream.jsonl`, "Connection lost"), rc 1;
  then (a) the pinned CLI refusal (stream + stderr, rc 1); (b) the refusal on stderr alone
  on attempts 2 and 3 (no stream — retried in turn; this is the reviewer's exact
  reproduction, which filed `infra-empty`); (c) an exit-0 attempt whose every Bash call died
  at sandbox startup (pinned `claude_sandbox_cannot_start.stream.jsonl`). All must file
  `sandbox-empty` with the vendor's evidence. (d) is the guard the reviewer asked to keep: a
  transient death with no Bash, then an attempt whose Bash call exited non-zero followed by a
  close LEADING with the refusal line, rc 1 — must stay `human-empty`. Each case asserts the
  number of spawns, so the retry provably happened (`self.spawned`).
- **Test plumbing:** `_REPLAY_CLAUDE` (`:73-83`) now replays one numbered directory per
  attempt (`1/`, `2/`, … with `stdout`, `stderr`, `rc`; the last one once they run out) and
  leaves a `spawned-N` marker. `_replay_check_leaf` (`:1571`) takes `then=` for the later
  attempts and a `plan` site, and patches `leaves.time` with `_NoBackoff` (`:86`, the shape of
  `tests/test_terminal_error_classification.py`'s `_Clock`) so the 4 s / 8 s backoff is not
  slept. The existing single-attempt callers are unchanged.
- Fixtures README: one sentence on "the leaf" meaning the live attempt
  (`template/tests/fixtures/README.md:344-346`).

### 2. A non-empty `settings_scope_argv` override still spawned claude with user settings

Round 2's fix caught only an EMPTY flag. The reviewer offered two fixes: use the built-in flag
whatever the override says, or refuse unless the override equals it. I took the refusal, and
widened it to every way settings load beside the seed, because the first option does not
restore the invariant on its own:

- Read out of Claude Code 2.1.322 (`Uo()`): `t.add("flagSettings"), t.add("policySettings")`
  — `--settings` (the "flag" source) loads WHATEVER `--setting-sources` says. And
  `--setting-sources <sources>` is a plain commander option, so a later occurrence on the
  command line wins over the harness's. `[families.claude] stream_argv` is appended AFTER
  the harness's flag by `_invoke` (`extra_argv` at `leaves.py:634`, `stream_argv` at
  `:671-674`), so an override there wins. Forcing
  the built-in flag (option 1) leaves both holes open, and closing them needs a refusal path
  anyway — so option 1 would be option 2 plus more code, not an alternative to it.
- `--settings ~/.claude/settings.json` is also the obvious way an operator gets user-scope
  auth back after docs impact (i), and it brings the whole user scope, `allowRead` included.

What changed:

- `_CLAUDE_SCOPE_ARGV` (`leaves.py:3279`) is the built-in family's flag; `_SETTINGS_FLAGS`
  (`:3284`).
- `_reads_seeded_settings(profile, argv)` (`:3287-3297`) also answers yes when the leaf's
  `argv[0]` is the `claude` binary (`Path(argv[0]).stem == "claude"`), whatever family it
  names — the reviewer's lesser case (`family = "anthropic"` gets the generic profile, no
  flag). A wrapper (`npx claude`, `env X=1 claude`) is not caught; the family stays the
  contract.
- `_settings_flags` (`:3300-3313`) lists every `--settings` and every `--setting-sources`
  that is not `project`, in both `--flag value` and `--flag=value` spellings.
  `--setting-sources project` itself is allowed (it loads nothing else). I checked the 2.1.322
  binary: neither option has a short alias, and no `process.env.*SETTINGS*` variable loads
  settings.
- `_unconfinable(profile, argv)` (`:3316-3335`): the family's `settings_scope_argv` must
  equal `_CLAUDE_SCOPE_ARGV`, and none of the leaf's `argv`, `stream_argv`, `effort_argv`,
  `network_argv` may carry a settings flag.
- `_seed_sandbox_settings(cfg, sandbox, profile, argv=())` (`:3338`) raises `RuntimeError`
  before writing anything when a claude leaf is unconfinable (`:3475-3485`); both Check sites
  pass the leaf's argv (`:3675` `cfg.reviewer.argv`, `:4107` `leaf.argv`) and already route
  `RuntimeError` to `_refuse_unseeded` (not spawned, settled log, `startup-empty`).
- `_refuse_unseeded` (`:3617-3633`): the seed path is named only for an `OSError` (the round-3
  code review's wording nit); the other causes are about the leaf and `exc` names them. The
  reason now says "it would have run the bundle's code" (true for an advisory too).
- Comments/docs: `_settings_scope_argv` docstring (`:3266-3271`), `families.py:68-70`,
  `template/pdca.toml.jinja:875-879`, docs 05 (`docs/05-check.md:737-752`, a list of the three
  cases; impact (i) `:765-768` names `--settings`).
- **Unchanged on purpose:** the plan site still passes its family's flag as given and keeps
  its own fallback (the brief's #290 plan-review contract; that leaf runs no bundle code).
  `doctor._sandbox_expected` still keys on the flag (child-2's, per the brief).
- **Test:** `test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned` (`:1388`), now
  a case table (`:1401`): the flag emptied, the flag `["--setting-sources",
  "user,project,local"]` and `["--verbose"]` (the reviewer's two shapes), the custom family on
  claude's stream with no flag, `family = "anthropic"` with `argv = ["/usr/local/bin/claude",
  "-p"]`, `--settings` in the leaf's argv, and `--setting-sources=user,project` appended by a
  `stream_argv` override. Each at both sites: never spawned, `startup-empty`, the cause named,
  log settled. Two cases must still spawn and carry `--setting-sources project` (`:1455`): the
  built-in flag overridden to itself, and `--setting-sources project` repeated in the leaf's
  argv. The override goes through the real `Config.profile` → `families.resolve` path.

### 3. Credential locations and variables

- `/run/user/<uid>/containers/auth.json` is now denied unconditionally beside
  `/run/containers/<uid>/auth.json`: `_CONTAINERS_UID_AUTH` is a tuple (`leaves.py:3100-3101`,
  comment `:3094-3099`), appended in `_credential_locations` (`:3177`).
- The 8 home locations named: `~/.gem/credentials`, `~/.config/glab-cli`, `~/.vault-token`,
  `~/.terraform.d/credentials.tfrc.json`, `~/.m2/settings.xml`, `~/.gradle/gradle.properties`,
  `~/.config/composer/auth.json`, `~/.cache/huggingface/token` (`_CREDENTIAL_HOME_PATHS`,
  `:3017`).
- The 11 variables named: `TWINE_PASSWORD`, `GEM_HOST_API_KEY`, `GITLAB_TOKEN`, `GL_TOKEN`,
  `CI_JOB_TOKEN`, `HF_TOKEN`, `VAULT_TOKEN`, `AZURE_CLIENT_SECRET`,
  `AWS_CONTAINER_AUTHORIZATION_TOKEN`, `ACTIONS_ID_TOKEN_REQUEST_TOKEN`, `ACTIONS_RUNTIME_TOKEN`
  (`_DENIED_ENV_VARS`, `:3106`).
- Siblings of those same tools, so the next review does not find them one at a time (the
  same reason round 2 added `GOOGLE_APPLICATION_CREDENTIALS`' siblings). Each is the tool's
  own documented relocation or alias:
  - RubyGems ≥ 3.3 writes `$XDG_DATA_HOME/gem/credentials` (default
    `~/.local/share/gem/credentials`) when `~/.gem/credentials` does not exist;
  - glab: `$GLAB_CONFIG_DIR`, `$XDG_CONFIG_HOME/glab-cli`; variable `GITLAB_ACCESS_TOKEN`;
  - Terraform: `~/.terraformrc` and `$TF_CLI_CONFIG_FILE` (their `credentials` blocks);
  - Maven: `~/.m2/settings-security.xml` (the master password for the encrypted ones);
  - Gradle: `$GRADLE_USER_HOME/gradle.properties`;
  - Composer: `~/.composer/auth.json`, `$COMPOSER_HOME/auth.json`,
    `$XDG_CONFIG_HOME/composer/auth.json`; variable `COMPOSER_AUTH`;
  - Hugging Face: `stored_tokens` beside `token`, both under `$HF_HOME` and
    `$XDG_CACHE_HOME/huggingface`, and `$HF_TOKEN_PATH`; variable `HUGGING_FACE_HUB_TOKEN`;
  - Azure: `$AZURE_CLIENT_CERTIFICATE_PATH`, `$AZURE_FEDERATED_TOKEN_FILE`; variables
    `AZURE_CLIENT_CERTIFICATE_PASSWORD`, `AZURE_PASSWORD`;
  - AWS: `$AWS_CONTAINER_AUTHORIZATION_TOKEN_FILE`.
  Cost: 15 home tuples, 17 variable tuples, 16 names, 1 changed constant, 1 code line, docs
  rows. `CARGO_REGISTRIES_<NAME>_TOKEN` / `TF_TOKEN_<host>` are name patterns; the vendor's
  `envVars` takes names, so they stay set — said in the code (`:3105`) and docs 05 (`:729-731`).
  Whether a deny list is the end state is deferred finding 16, the human's.
- Docs 05 table (`docs/05-check.md:682-711`): new rows (GitLab CLI, RubyGems, Maven, Gradle,
  Composer, Hugging Face, Vault, Terraform), extended rows (AWS, Podman, Azure), and a sentence
  on why the two `/run/...` paths ignore `$XDG_RUNTIME_DIR` (`:709-711`); the variable list
  (`:718-731`).
- **Tests:** `_CREDENTIAL_LOCATION_VARS` (`:34`), `_HOME_CREDENTIALS` (`:43`),
  `_SCRUBBED_VARS` (`:58`), the `named` map in
  `test_the_seeded_policy_denies_every_named_credential_location` (`:1237`) — which now also
  asserts that every location variable is in the map (`:1277-1278`), so a variable added to
  the list without a test entry fails — and the per-uid loop (`:1307-1312`) with
  `/run/user/<uid>`. Every variable is really set in the test, under a symlinked directory so
  both spellings differ; none of the paths exists.

## Evidence

**(a) Red without the fix — three references.**

- **main, through the project's C4 gate** (`engine/scripts/run-verify.sh` from the instance
  root, `PDCA_BUNDLE` / `PDCA_WORKTREE` set, under `timeout 1200`): green leg `Ran 98 tests …
  OK` and `Ran 32 tests … OK`; red leg `Ran 98 tests … FAILED (failures=52)` (0 errors, 0
  loader failures) and `Ran 32 tests … OK`; `PDCA-EVIDENCE: C4 PASS — red without the fix,
  green with it`. The worktree was byte-identical to `patch.diff` afterwards (`cmp`). A first
  run had 4 ERRORs (`list.index` in the two "still confined" cases, because main passes no
  `--setting-sources` at all); I added an `assertIn` before the index (`:1466`) so those fail
  on an assertion — the re-run above.
- **round 3's code** (its `leaves.py` rebuilt from `a36826c` + the v3 patch's `leaves.py` hunks
  into `.cache/do916v4/r3/src`; this round's tests; `python3 -m unittest
  tests.test_driver_slice.AdvisoryReviewResilience` under `timeout`): `Ran 62 tests … FAILED
  (failures=23)` — exactly the new cases: 9 retry subtests (3 shapes × 3 sites; the guard
  passes) filed `human-empty` or `infra-empty` where `sandbox-empty` is due; 10 confinement
  subtests (5 cases × 2 sites; the emptied flag and the custom family were already refused in
  round 3, and the two "still confined" cases pass); 4 location / home / variable tests.
- **each piece alone** (`.cache/do916v4/mutate.py`: undo ONE piece in a fresh scratch copy of
  `src`, run the class; 13 runs, the real tree never written; log `mutate.log`). Each goes red
  only where it is named: no reset at the reviewer / advisory / plan site → that site's 3
  retry subtests; a no-op reset → all 9; the reset moved to after each death → the guard at all
  3 sites plus round 2's 4 single-attempt "LEADING with the line" guards; only an empty flag
  refused → the 2 non-empty override shapes (4 subtests); no `argv[0]` detection → the
  `anthropic` case (2); no settings-flag scan → `--settings` and the late `--setting-sources`
  (4); `--setting-sources project` counted as foreign → the "still confined" argv case (2); no
  `/run/user` → the location test; no `~/.vault-token` → the 3 home tests; no
  `$HF_HOME/token` → the location test; no `GITLAB_TOKEN` → the variable test.

**(b) Production path? Yes.** The tests drive `_run_review_sandboxed`,
`_run_advisory_sandboxed` and `run_plan_advisory`, which call the real seed. The retry cases
spawn a real subprocess (`_REPLAY_CLAUDE`, a Python interpreter in the leaf's argv) through
`_LeafHarvest.run` → `_invoke_leaf_resilient` (its real retry loop, attempts 3) → `_invoke` →
`progress.run_with_heartbeat` (the real stream drain and transient classification) →
`_sandbox_start_account`. Only the backoff's `time.sleep` is replaced. The confinement cases
resolve the profile through the real `Config.profile` / `families.resolve` and replace only
`_invoke`, to count spawns. The location tests read the file the seed wrote in the leaf's
temp cwd.

**(c) Fixture includes the fault? Yes.** The transient death is the pinned vendor report
(`claude_api_error_death.stream.jsonl`), placed after a pinned Bash call that RAN — the exact
state that contaminated the probe; the later attempts are the pinned refusal (stream + stderr),
the stderr alone (the reviewer's reproduction), and the pinned dead-Bash stream. Each case
asserts the spawn count, so the retry is not assumed. The overrides are real `[families.*]`
tables and real leaf argv; the location variables are really set; none of the paths exists.

**Whole suites, on the final tree.** T3 through the project runner
(`PDCA_WORKTREE=… ./engine/scripts/run-suite.sh`, under `timeout`): root suite `Ran 52 tests …
OK`, driver suite `Ran 2969 tests … OK (skipped=2)`, `PDCA-EVIDENCE: root suite OK, driver
suite OK`. Docs through the project runner (`./engine/scripts/run-docs-check.sh`):
`lint_docs: OK`, `render_site: wrote 70 page(s)`, `link audit OK`. The red-vs-round-3 run and
the 13 mutations were re-run on the final test file too (after the `assertIn` edit): same
results.

## Live pre-run on this host (evidence for (h), not a substitute)

Claude Code **2.1.322** (`claude --version`), the unconfined bwrap first on PATH (a symlink in
`.cache/do916v4/bwpath`; probe rc=0). The harness's ACTUAL file, seeded by this patch's
`_seed_sandbox_settings` from this instance's config and its `adversary` advisory leaf (its
argv passed): `seeded: True`, `argv: ['--setting-sources', 'project']`, 35 `denyRead`
entries, 33 `envVars`, 36 permission denies, plus the instance's network grant. Sessions run
as `env -i HOME=… PATH=… TERM=… claude -p --model haiku --setting-sources project
--allowedTools Bash` in the seeded directory (inside the worktree's ignored `.cache/`, so no
git commands).

| | inside | outside |
|---|---|---|
| `echo sandbox-ran` | `sandbox-ran` | — |
| `~` entries | 97 | 97 |
| `~/.cache` | 44 | 44 |
| `~/.local/share` | 29 | 29 |
| `~/.config` | 46 | 46 |
| `~/.cache/huggingface` | 2 | 2 |
| `/run/user/1000` | 31 | 31 |
| `~/.claude` | 0 | 32 |
| `~/.config/gh` | 0 | 2 |
| `~/.ssh` | 0 | 5 |
| `GH_TOKEN` (canary set outside) | unset | — |

So the sandbox starts with the longer list, the denied directories read empty, and paths that
do not exist (here: `~/.m2`, `~/.gradle`, `~/.gem`, `~/.terraformrc`, the Hugging Face token…)
hide none of their parents. The model rewrote the `GH_TOKEN` command to print only set/unset;
it printed unset.

**The toolchain line of (h) — new evidence, and a correction to earlier rounds.** In that
session `cargo` resolved to `~/.cargo/bin/cargo`, but my PATH already contained
`~/.cargo/bin`, so it said nothing about the shell snapshot (round 3's and, likely, the
planner's check had the same blind spot). Two more sessions with a bare
`PATH=<bwrap dir>:/usr/local/bin:/usr/bin:/bin` (and `SHELL`): with the full policy, `cargo:
command not found`; with the same policy MINUS the `~/.claude` entries (a control), `cargo:
command not found` too. On this host the snapshot under `~/.claude/shell-snapshots` holds
shell options and the `PATH` the CLI started with (`~/.bashrc` returns early for
non-interactive shells), so it adds nothing beyond the inherited PATH, and the `~/.claude`
deny costs the leaf no toolchain. The leaf inherits the flow's PATH, so (h)'s step now says to
run with that PATH and records this. Deferred finding 7 is the human's; this is evidence for
it, not a decision.

## Vendor schema checked

Claude Code **2.1.322** on this host. The `denyRead` / `envVars` / `allowRead` shapes are as
2.1.321 and 2.1.319 (the planner's); new this round, read out of the binary:
`.option("--setting-sources <sources>", …)` and `.option("--settings <file-or-json>", …)`, no
short aliases; `Uo()` always adds `flagSettings` and `policySettings` to the enabled sources.

## Criterion (h) — BLOCKING, by hand

`MANUAL-VERIFICATION.md` in this bundle carries the steps (round 3's, plus: the seed call
passes the leaf's argv, `~/.cache` / `~/.local/share` / `~/.config` in the counts, the
toolchain line's PATH note, version 2.1.322). A `MANUAL-VERIFICATION.md` on a built bundle does
not reach §6 by itself, so this marker is what puts (h) in §6 and makes C6 block accept until
it is ticked:

NEEDS-HUMAN external dependency: nested-userns-bwrap — criterion (h): run MANUAL-VERIFICATION.md on a Linux host whose first `bwrap` on PATH can create nested user namespaces (here: /usr/local/lib/crpdca/bwrap first on PATH; /usr/bin/bwrap fails), and tick only when every check there holds

The builder contract asks for a toml-fenced `[[doctor.checks]]` row after the marker. As in
rounds 1-3, it is deliberately NOT fenced as toml: this instance sets
`[driver].dependency_halt = true` (`pdca.toml:260`), and `dependency_halt.proposed_rows`
collects every toml-fenced row, whose `cmd` the adjudication then runs (the instance's
`src/pdca_harness/dependency_halt.py:97-114`, `_resolve` `:117`). On the flow's PATH the first
`bwrap` is `/usr/bin/bwrap`, so the probe would fail, the dependency would be CONFIRMED
missing, and the bundle would skip its gates and reviewer although its offline legs ARE
checkable. The brief gives this doctor row to child-2. The row, for child-2 or a human to
paste:

```text
[[doctor.checks]]
id    = "nested-userns-bwrap"
cmd   = "bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true"
hint  = "Ubuntu 24.04+: AppArmor denies nested user namespaces to /usr/bin/bwrap. Install a bwrap copy with an AppArmor profile granting `userns` and put it first on PATH (docs 05, 'The leaf sandbox denies credential reads')."
level = "MISSING"
```

## THIS instance (pdca-pdca) after this lands

`pdca.toml` runs two claude `[[leaves.advisory]]` leaves (`adversary`, `code-review`). Once this
lands they always run with `failIfUnavailable: true`, so they REFUSE (filed `sandbox-empty`, §6)
unless the flow's PATH has the working bwrap first. On this build host that means a directory
holding a `bwrap` symlink to `/usr/local/lib/crpdca/bwrap` ahead of `/usr/bin` in the shell that
runs `pdca-pdca flow`. The instance's `[leaves.reviewer]` is codex: unchanged and still not
read-confined (codex read confinement is out of scope). Auth kept in `~/.claude/settings.json`
(`apiKeyHelper`, `env.ANTHROPIC_API_KEY`) must move to the environment for those two leaves —
and changing `[families.claude] settings_scope_argv`, or adding `--settings` to their argv, to
avoid that now makes them refuse. Their argv today carries neither (`pdca.toml:899`, `:925`),
and the instance has no `[families.*]` table, so nothing refuses on that account.

## Commit-readiness

The target has no formatter, linter or git hooks (no `.pre-commit-config.yaml`,
`pyproject.toml`, `setup.cfg`, `tox.ini`; no `core.hooksPath`; `CONTRIBUTING.md` names none),
as round 3 found. Its CI runs DCO (a publish-time sign-off), the docs check (clean above), and
docs-immutability, which covers only frontmatter-carrying files under `docs/design/` —
`docs/05-check.md` is neither. `git diff --check` is clean. No added code or prose line is over
99 characters; the over-long added lines are Markdown table rows, as the existing ones are.

## Housekeeping

Scratch for this round is in the worktree's ignored `.cache/do916v4/`: the C4, T3, docs and
red-vs-round-3 logs, round 3's rebuilt `src` (`r3/`), `mutate.py` and its 13 copies (`mut/`),
`mutate.log`, the `bwpath/bwrap` symlink, `seed.py`, the seeded `live/` and `live-ctl/`
directories and the three session outputs, and a backup of `patch.diff`. Nothing deleted;
cleanup is the harness's. The `.cache/scratch-897` directory there is another cycle's; I did
not touch it.
