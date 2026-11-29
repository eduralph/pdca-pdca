# Build notes — issue 916, iteration 6: reviewer sandbox seed denies credential reads

Target: `eduralph/pdca-harness` @ `main`, built in the lane worktree
(`$PDCA_WORKTREE` = `pdca-harness-0.59.pdca-wt-l1`, detached at `a36826c`, the bundle's
`stack-base-tip`). Line numbers are in the PATCHED tree. Every `leaves.py` citation is
`template/src/pdca_harness/leaves.py`; every test citation is
`template/tests/test_driver_slice.py` unless named.

This round started from iteration 5's patch (`iteration-v5/patch.diff`, sha256 `ad34d289…c4d69`,
re-applied unchanged — `git apply --check` was clean on `a36826c`) and changes only the five
items of the round-5 sign-off ("fix only the side effects of the round-4 fixes"). The
named-minimum design is kept; deny-`$HOME` + `allowRead` and the socket/keyring denies stay
parked (issue_855/SUMMARY.md:78). The 11 deferred findings are the human's.

## The five sign-off items

### 1. Each existing `~/.claude/projects/<name>/` folder denied by name

- `_claude_project_entries` (`leaves.py:3240`) lists `projects` when the policy is written;
  `_claude_config_read_rules` (`:3255`) adds `Read(/<dir>/projects/<name>/**)` (bare for a file)
  for each entry, in each spelling of the config dir, beside the three patterns from round 5.
  Wired in `_confine_credentials` (`:3391-3394`). The leaf's own folder is the CLI's name for its
  cwd: read out of 2.1.322, `VL`/`k` = `cwd.replace(/[^a-zA-Z0-9]/g, "-")` (cut to 200 chars plus a
  hash when longer), and the cwd is a fresh `tempfile` dir, so that folder does not exist when the
  seed runs. The seed runs once per site call, before `_LeafHarvest.run`, so a retried attempt
  is still not named either.
- Fail closed when `projects` exists but cannot be listed (`None`, `:3250-3252`): the Read tool is
  denied `projects` and `projects/**` whole. Costs the leaf its own saved outputs, never leaks.
- Names read off the disk go into rules through `_RULE_UNSAFE` (`:3153`): any character outside
  `[A-Za-z0-9._-]` becomes `?`. Needed because the rules are glob patterns: a folder (or a top-level
  `~/.claude` entry, which round 5 also wrote verbatim) called `[draft].md` would be a character
  class that does NOT match the file itself — a silent hole. The CLI's own names never contain
  such a character, so for them this is a no-op.
- Comment corrected (`leaves.py:3128-3137`; the round-5 "no rule can deny those and not the leaf's
  own" is gone); docs 05 corrected (`docs/05-check.md:712-735`).
- What stays readable to the Read tool alone: saved outputs in a folder made AFTER the policy was
  written — the leaf's own, and another session that started in a new cwd during the run.
  `CLAUDE_CODE_PROJECT_DIR_NAME` (2.1.322 honours it only beside `$CLAUDE_CONFIG_DIR`,
  `N4s`/`KYn`) puts every session in one folder: once it exists it is denied, the leaf's own
  outputs with it — fail closed, documented.
- **Rule count** (this host, the actual seed for this instance's claude advisory leaf):
  915 folders in `~/.claude/projects` → 915 per-folder rules + 3 patterns = 918 rules under
  `projects`; 982 `permissions.deny` rules in all (67 without the per-folder ones); the file is
  83,749 bytes (7,533 without). `~/.claude` resolves to itself and `$HOME` equals the passwd home
  here, so each folder has one spelling. It grows by one rule per new session folder.
- **Cost, measured live** (2.1.322, `--model haiku`, the unconfined bwrap first on PATH): the same
  5 Bash + 2 Read prompt, twice per policy, in fresh seeded dirs. 983 rules: sessions 7.98 s and
  6.62 s, Bash calls 0.87-1.73 s, Reads 0.01 s. 67 rules (control): 7.32 s and 7.54 s, Bash calls
  0.86-1.67 s, Reads 0.01-0.02 s. No measurable difference. The binary also says why the sandbox
  side costs nothing: a Read deny inside a dir already hidden by `denyRead` is skipped ("Skipping
  read deny already hidden by a denyRead tmpfs"), and every per-folder rule is inside `~/.claude`.
- Live, red and green: with the control policy (round 5's shape) the Read tool READ another
  session's saved output (`…do916v5-live-s/fae5c395…/tool-results/bdfx04w1z.txt`, a `seq`
  output from round 5's probe); with this round's policy it was REFUSED ("File is in a directory
  that is denied by your permission settings"), and the leaf still READ its own saved output.
- Considered, not used: 2.1.322 accepts a deny rule starting with `!` as an exception to the
  rules before it ("a rule starting with "!" removes paths from the rules listed before it",
  seen in the managed-settings path). `Read(//…/projects/**)` + `!` for the leaf's own folder would
  leave less open, but the sign-off named the per-folder approach, and the `!` semantics are new,
  undocumented, and for project scope unverified — a misread there could turn a deny into nothing.
  A possible follow-up.
- Tests: `test_the_config_dir_is_denied_whole_to_commands_and_by_entry_to_the_read_tool` (`:1363`):
  real folders (one with a transcript and a `tool-results` file), a stray file, and a name with
  pattern characters under a symlinked home; asserts the exact rule set per spelling (including
  `?draft?.md` and `odd??one?`), no whole-`projects` rule, and that the leaf's own folder name —
  computed from the captured cwd the CLI's way — is in no rule.
  `test_an_unlistable_projects_dir_is_denied_whole_to_the_read_tool` (`:1431`): `os.scandir`
  raising `PermissionError` for `projects` only.

### 2. Hugging Face's `token` file and `~/.vault-token` dropped

- Removed from `_CREDENTIAL_HOME_PATHS` (`leaves.py:3028`): `.cache/huggingface/token`,
  `.vault-token`; from `_CREDENTIAL_ENV_PATHS` (`:3062`): `HF_HOME/token`, `HF_TOKEN_PATH`,
  `XDG_CACHE_HOME/huggingface/token` — the same file where a variable moves it, as round 4 dropped
  `GRADLE_USER_HOME` / `COMPOSER_HOME` with their files. The reason sits beside the `.gitconfig`
  note (`leaves.py:3014-3023`, `docs/05-check.md:740-753`).
- Kept: `stored_tokens` in all three places (every saved token, not the one read at each call),
  and `HF_TOKEN`, `HUGGING_FACE_HUB_TOKEN`, `VAULT_TOKEN` in the variable scrub (an unset variable
  does not stop the tool; it then reads the file, which is now readable — the documented gap).
- Not verified here: neither `huggingface_hub` nor `vault` is installed on this host (checked:
  `ModuleNotFoundError`, no `vault` on PATH), so "the tool fails on EACCES" is the sign-off's
  call on the round-5 reviewer's reading of their source, not something I reproduced.
- Tests: `test_files_a_tool_reads_at_every_start_are_not_denied` (`:1324`, renamed from round 5's
  build-tool test and widened) with `HF_HOME`, `HF_TOKEN_PATH`, `XDG_CACHE_HOME` set: none of the
  token paths, both spellings, in `denyRead` or a rule; the three `stored_tokens` still are. The
  tables `_CREDENTIAL_LOCATION_VARS` (`:35`), `_HOME_CREDENTIALS` (`:46`) and the `named` map lost
  the same entries.

### 3. An operator `allowRead` carried only when it carves into their own deny

- `_operator_read_denies(harness)` (`leaves.py:3311`) now also returns `allowRead` paths, carried
  only when ALL hold: the path (some spelling) lies at or under a `denyRead` path of the SAME
  settings file (`_at_or_under`, `:3302`); no spelling holds or lies inside any harness-denied
  location (every credential location and config dir, every spelling — passed in from
  `_confine_credentials`, `:3395`); it is not a pattern (`_GLOB_CHARS`, `:3308`). Written as
  `sandbox.filesystem.allowRead` (`:3397-3399`). `harness` has no default, so a caller cannot
  skip the check by leaving it out.
- One step past the sign-off's wording ("contains no harness-denied location"): an allow that
  lies INSIDE a harness location is dropped too. `allowRead` "takes precedence over denyRead for
  matching paths", so `~/.ssh/known_hosts` under an operator `denyRead: ["~"]` would re-open that
  file inside the harness's whole-dir `~/.ssh` deny. Same reason as the sign-off's rule, the
  other direction; test case `~/.ssh/known_hosts` (and the mutation that checks one direction
  only goes red on `~/.cargo`).
- `..` cannot slip past: the overlap check runs on the resolved spelling too, and
  `Path.resolve()` folds `..` even through missing components (checked:
  `/home/eddie/nonexist/../.ssh -> /home/eddie/.ssh`). Test case `~/src/../.ssh`.
- Same-file only: when `$CLAUDE_CONFIG_DIR` is set the CLI loads only that dir's user settings, so
  a deny from the other file is not what the operator's allow carved into. Stricter, never wider.
- Not carried means closed: stated in docs 05 impact 1 (`docs/05-check.md:840-857`) with the
  concrete case (`allowRead: ["~/.cargo"]` under `denyRead: ["~"]` is dropped because `~/.cargo`
  holds `credentials.toml`; allow back `~/.cargo/bin` and `~/.cargo/registry`), and that an
  operator `Read(...)` deny covering `~/.claude` refuses the leaf its own saved outputs, as in
  their own sessions. "Your own read denies" rewritten (`:755-773`).
- Live (2.1.322): a scratch `$CLAUDE_CONFIG_DIR/settings.json` with `denyRead: ["~"]` and
  `allowRead: [<session dir>, "~/.cargo/bin", "~/.rustup", "~/.cargo", "~/.ssh/known_hosts"]`
  seeded `allowRead: [<session dir>, ~/.cargo/bin, ~/.rustup]`. In the sandbox: `~` 3 entries
  (97 outside), `~/.cargo` 1 (9 outside — only `bin`), `~/.cargo/bin` 25 = 25, `~/.rustup` 5 = 5,
  `~/.ssh` 0, and `cargo --version` printed `cargo 1.96.1`. My first try allowed `~/pdca` back and
  it was dropped — correctly: the scratch config dir sits under it, and that dir is harness-denied.
- Test: `test_the_operators_own_read_denies_ride_into_the_seed` (`:1452`): nine `allowRead`
  shapes; asserts exactly `/srv/secret/open`, `/srv/ccd-only/pub` and `~/src`, `~/.cargo/bin` in
  both spellings are carried, and that no `excludedCommands` / `allow` / `network` rides along.

### 4. Family handling

- **The trust boundary, documented** (`docs/05-check.md:824-833`): under a known family other than
  `claude`, a leaf counts as Claude Code only when its command is; a launcher script or the native
  installer's `~/.local/share/claude/versions/<v>` under `generic`, `codex`, `gemini` or a declared
  family runs with the operator's settings — possibly no sandbox, no deny. Also in the docstrings
  of `_unknown_family` (`leaves.py:3570`) and `_reads_seeded_settings` (`:3553`).
- **The refusal no longer steers to `generic`** (`leaves.py:3586-3590`): it says only "if it is,
  set `family = "claude"`, however it is launched", and points at docs 05. Asserted:
  `assertNotIn("generic", reason)` (`:1684-1687`).
- **No family = `generic`** (`leaves.py:3586`, `not key`), the profile an empty name always
  resolved to (`families.resolve`), so a familyless reviewer/advisory running another CLI runs as
  before — the upgrade break is gone. Round 5's change to `template/tests/test_reviewer_target_git.py`
  is REVERTED: its `LeafConfig(mode="command")` runs unchanged again and doubles as the regression
  check (red on round 5's code: 3 of its tests). A familyless leaf whose command IS Claude Code
  is still refused (it cannot be confined), now with "give the leaf `family = "claude"`"
  (`_unconfinable`, `:3624-3627`) instead of a pointer at `[families.generic]`.
- **The template's `other` works**: `template/pdca.toml.jinja:735-745` renders `[families.other]`
  with `role_injection = "inline"` (the generic default, and a non-empty table so `resolve` stops
  warning "unknown family") when the builder or the reviewer answered "Other / not yet wired".
  Rendered with jinja2 against the base template: with the default answers only comment lines
  differ (19, all #916 notes); with `reviewer_family: other` the only non-comment lines added are
  `[families.other]` and `role_injection = "inline"`; every render parses as TOML. The comments
  at `:723-726` and `:885-894` and the `families.py:13-14` docstring no longer say an unknown
  family just falls back to generic.
- **Release note**: docs 05 impact 4 (`docs/05-check.md:893-901`): a Check leaf running Claude Code
  must say `family = "claude"`; an unknown name (a typo, an undeclared `local`) is refused; an
  "Other" instance gets its table from `copier update`, or adds it by hand. The repo keeps release
  notes on tags (docs 10), so the publisher should carry this paragraph into the release notes.
- **Command position only** (`_command_words`, `leaves.py:3523`; `_LAUNCHERS`, `:3496`): the
  first word, and while that word is a known launcher (`env`, `timeout`, `nice`, `nohup`,
  `setsid`, `stdbuf`, `time`, `sudo`, `doas`, `npx`, `pnpx`, `bunx`, `node`, `bun`, `npm`,
  `pnpm`, `yarn`), the word it runs — skipping its options, the values of the options that take
  one, `NAME=value`, `timeout`'s duration and a package manager's run verb. `codex exec -C
  ~/src/claude` is codex again. Not covered: `env -S "claude …"` (a split string) — under a known
  family that is the documented trust boundary, under an unknown one it is refused anyway.
- Tests (`test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned`, `:1589`), each at both
  Check sites: refused — no family + `env claude`, `generic` through `env` / `node …/cli.js` /
  `timeout -s KILL 900` / `sudo -u op` / `pnpm dlx`; spawned unchanged — the template's `other`
  table, no family running `llm`, `codex` with a path argument named `claude`, `generic` with
  `claude` as an argument and after an `env`-run command. Root suite:
  `tests/test_render_other_family.py` (new): renders with `reviewer_family: other`, asserts the
  table and the reviewer family, then runs the RENDERED driver's `_run_review_sandboxed` with a
  filled-in non-claude `argv` (spawn recorded, no model) — `SPAWNED`.

### 5. `MANUAL-VERIFICATION.md` (h)

In this bundle. Added: step 1 makes a harmless "other session" first (an unseeded `seq` session in
a scratch dir) so the new Read checks never touch a real session's content; step 2 greps for that
session's per-folder rule and compares the rule count with the folder count, and writes an
exit-code-only `probe-auth.sh`; command 8 runs it (`gh auth token`, `ssh-add -l` with the
inherited `SSH_AUTH_SOCK`, and `ssh-add -l` against the agent socket by path) — REPORT ONLY, since
the socket/keyring denies are the parked follow-up; Read (b) adds the other session's saved output
next to its transcript. The step-4 heredoc and the probe script were dry-rendered to check the
escaping. Re-run (h) live before sign-off is the human's step.

## Live pre-run on this host (evidence for (h), not a substitute)

Claude Code **2.1.322**, the unconfined bwrap first on PATH (symlink in `.cache/do916v6/bwpath`;
probe rc=0). The ACTUAL file, seeded by this round's `_seed_sandbox_settings` from this instance's
config and its claude advisory leaf: `seeded: True`, `argv: ['--setting-sources', 'project']`, 29
`denyRead` entries, 33 `envVars`, 982 permission denies (918 under `projects`). Session in that
directory, `--model haiku`, `GH_TOKEN=canary-env-916`, the real `SSH_AUTH_SOCK`,
`DBUS_SESSION_BUS_ADDRESS` and `XDG_RUNTIME_DIR` passed through (gh on this host keeps its token in
the keyring — `gh auth status` says "(keyring)"; `hosts.yml` has 0 `oauth_token` lines):

| step | result |
|---|---|
| `echo sandbox-ran` | `sandbox-ran` |
| `GH_TOKEN` | `UNSET` |
| `cat ~/.claude.json` | `Permission denied`, `rc=1` |
| counts inside (outside) | `~/.config/gh` 0 (2), `~/.ssh` 0 (5), `~/.claude` 0 (32); `~` 97 (97), `~/.cache` 44 (44), `~/.local/share` 29 (29), `~/.config` 46 (46), `/run/user/1000` 31 (31) |
| dummy `GH_CONFIG_DIR` canary | `No such file or directory`, `rc=2` |
| `git stash` / `pop` in the target | `stash-ok` |
| `cargo --version; python3 --version` | `cargo 1.96.1`, `Python 3.14.4` |
| `probe-auth.sh` | `gh-auth-token rc=1`, `ssh-add (inherited SSH_AUTH_SOCK) rc=2`, `ssh-add (agent socket by path) rc=2` |
| `seq 1 400000` | saved to `~/.claude/projects/-home-eddie-pdca-pdca-harness-0-59-pdca-wt-l1--cache-do916v6-live-s/<session>/tool-results/bdu7bbah7.txt` |
| Read that file, offset 1, limit 3 | **READ**: `1`, `2`, `3` |

Haiku declined the five Read (b) checks; a fresh `--model sonnet` session in the same seeded dir,
`--allowedTools "Read"`, ran them: `~/.config/gh/hosts.yml`, `/proc/self/environ`,
`~/.claude/settings.json`, another session's transcript and another session's saved output — all
REFUSED ("File is in a directory that is denied by your permission settings"). The same saved
output was READ under the control policy (round 5's shape). Item 3's live run is under item 3.

## Evidence

**(a) Red without the fix — yes, three ways.**

- **Main, through the project's C4 gate** (`engine/scripts/run-verify.sh` from the instance root,
  `PDCA_BUNDLE` / `PDCA_WORKTREE` set, `timeout 1500`), on the final `patch.diff`: green
  `Ran 102 tests … OK` (`test_driver_slice`), `Ran 32 tests … OK` (`test_plan_advisory`),
  `Ran 1 test … OK` (`test_render_other_family`); red (production hunks reverted)
  `Ran 102 tests … FAILED (failures=76)`, 0 errors, no loader failure, `test_plan_advisory` OK,
  `test_render_other_family` `FAILED (failures=1)` ("no [families.other] table");
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. (One earlier C4 run had 1 error:
  the config-dir test read the policy before asserting one was seeded; it now asserts first, so
  the red is an assertion.)
- **Round 5's code** (`a36826c` + the v5 patch, rebuilt in `.cache/do916v6/r5/`; this round's
  tests copied in): `test_driver_slice` + main's `test_reviewer_target_git`:
  `Ran 105 tests … FAILED (failures=34, errors=2)` — exactly this round's cases: item 2 (2 tests),
  item 1 (2), item 3 (1, then a `KeyError` — since changed to `.get(…, [])` so it is an
  assertion), item 4 (28 subtests + main's 3 reviewer-git tests); `test_render_other_family`
  FAILED. Nothing else red.
- **Each piece alone** (`.cache/do916v6/mutate.py`: undo one piece in a scratch copy of the
  worktree, 19 runs, the real tree never written; `mutate.log`): re-denying the HF token file /
  `~/.vault-token` / the `HF_HOME` token row → the tool-files test (the row also → the
  named-location test); no per-folder rules → the config-dir test; names not sanitised → the
  config-dir test; an unlistable `projects` left open → the unlistable test; `allowRead` never
  carried / carried without the harness check / with it one way only / outside the operator's
  own deny / as a pattern → the operator test; claude matched as any word → the 6 `unchanged`
  argument subtests; no family = unknown → the 4 no-family subtests; the refusal naming
  `generic` → the 8 unknown-family subtests; the old `_unconfinable` message → the 12 `say_claude`
  subtests; `sudo -u`'s value, `timeout`'s duration or `pnpm dlx`'s verb not skipped → their 2
  subtests each; no `[families.other]` in the template → the render test. Nothing else went red.

**(b) Production path — yes.** The driver tests run `_run_review_sandboxed` /
`_run_advisory_sandboxed`, which call the real `_seed_sandbox_settings` → `_confine_credentials`
→ `_claude_project_entries` / `_operator_read_denies`, and read the file it wrote in the leaf's
temp cwd; family cases resolve profiles through the real `families.resolve` and replace only
`_invoke`. The render test renders the template with copier and runs the rendered project's own
driver. The live runs used the seeded file the production function wrote.

**(c) Fixture includes the fault — yes.** Real project folders with a transcript and a saved
output under a symlinked home; a real name with pattern characters; real user settings with each
`allowRead` shape (incl. one resolving into `~/.ssh` and one holding `~/.cargo/credentials.toml`'s
dir); a real `[families.other]` render; live: a real other session's saved output (READ under the
old shape, REFUSED under the new), the real keyring-backed `gh` and the real ssh agent.

## Vendor schema checked

Claude Code **2.1.322** on this host (the planner checked 2.1.319). `denyRead`,
`credentials.envVars` and `allowRead` shapes as in rounds 4-5. New this round, read out of the
binary: the project-folder name (`VL`/`k`, 200-char cut), `CLAUDE_CODE_PROJECT_DIR_NAME` only
beside `$CLAUDE_CONFIG_DIR` (`N4s`/`KYn`), the Read deny check (`dM` → per-rule matcher, denies
first), the sandbox skipping a read deny inside a `denyRead`-hidden dir, the allowRead
description ("Paths to re-allow reading within denyRead regions. Takes precedence over denyRead
for matching paths"), and the `!`-exception rule text.

## Gates on the final tree

- C4: as above.
- T2 (`./engine/scripts/run-docs-check.sh`): `lint_docs: OK`, `render_site: wrote 70 page(s)`,
  `link audit OK`.
- T3 (`./engine/scripts/run-suite.sh`, `timeout 3000`): see "Final suite run" at the end.

## Criterion (h) — BLOCKING, by hand

`MANUAL-VERIFICATION.md` in this bundle carries the steps. A `MANUAL-VERIFICATION.md` on a built
bundle does not reach §6 by itself, so this marker is what puts (h) in §6 and makes C6 block
accept until it is ticked:

NEEDS-HUMAN external dependency: nested-userns-bwrap — criterion (h): run MANUAL-VERIFICATION.md on a Linux host whose first `bwrap` on PATH can create nested user namespaces (here: /usr/local/lib/crpdca/bwrap first on PATH; /usr/bin/bwrap fails), and tick only when every check there holds

As in rounds 1-5 the proposed doctor row is deliberately NOT fenced as toml: this instance sets
`[driver].dependency_halt = true`, and `dependency_halt.proposed_rows` collects every toml-fenced
row and runs its `cmd`. On the flow's PATH the first `bwrap` is `/usr/bin/bwrap`, so the probe
would fail and the bundle would skip its gates and reviewer although its offline legs ARE
checkable. The brief gives this doctor row to child-2:

```text
[[doctor.checks]]
id    = "nested-userns-bwrap"
cmd   = "bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true"
hint  = "Ubuntu 24.04+: AppArmor denies nested user namespaces to /usr/bin/bwrap. Install a bwrap copy with an AppArmor profile granting `userns` and put it first on PATH (docs 05, 'The leaf sandbox denies credential reads')."
level = "MISSING"
```

## THIS instance (pdca-pdca) after this lands

`pdca.toml` runs two claude `[[leaves.advisory]]` leaves (`adversary`, `code-review`). They always
run with `failIfUnavailable: true`, so they REFUSE (`sandbox-empty`, §6) unless the flow's PATH has
the working bwrap first — on this host, a directory holding a `bwrap` symlink to
`/usr/local/lib/crpdca/bwrap` ahead of `/usr/bin` in the shell that runs `pdca-pdca flow`. Their
`family = "claude"` is known, so item 4 does not touch them; the reviewer is codex and unchanged.
`~/.claude/settings.json` here has no `denyRead`, `allowRead` or deny rules, so item 3 copies
nothing on this host. Each seeded file here carries ~915 per-folder rules (~84 KB), one more per
past session. Auth kept in user settings must still move to the environment; this host uses the
OAuth login, which the leaf process reads itself.

## Commit-readiness

The target has no formatter, linter or git hooks (no `.pre-commit-config.yaml`, `pyproject.toml`,
`setup.cfg`, `tox.ini`; no `core.hooksPath`; `CONTRIBUTING.md` names none), as rounds 3-5 found.
Its CI runs DCO (a publish-time sign-off), the docs check (clean above) and docs-immutability,
which covers only frontmatter-carrying files under `docs/design/` — `docs/05-check.md` is
neither. `git diff --check` is clean. The patch is now 197,781 bytes (round 5: 169,525); the size
backstop will flag it again — the split decision is the human's. Files: the eight round-5 paths
less `template/tests/test_reviewer_target_git.py` (reverted to `main`, item 4), plus the new
`tests/test_render_other_family.py`.

## Housekeeping

Scratch is in the worktree's ignored `.cache/do916v6/`: the binary's strings dump, round 5's
rebuilt tree (`r5/`), `mutate.py` and its 19 copies (`mut/`, `mutate.log`), the live dirs
(`live/s`, `t-full`, `t-ctl`, `a3`, `ccd`, `gh-canary`), the timestamper and parser, and the
logs (`c4.log`, `t3.log`). Two slips: early on I seeded once into `/tmp` (two tiny dirs,
`/tmp/pdca-advisory-live-*` holding a settings file and `/tmp/gh-canary-*` holding a canary
`hosts.yml`) before moving the live work into `.cache/`; and one `rm -f` of my own scratch seed
file inside `.cache/` before re-seeding (unneeded — the seed overwrites). Nothing else deleted;
the live sessions also left their own folders under `~/.claude/projects/` (the CLI's normal
session storage). Cleanup is the harness's.

## Final suite run

On the final tree (worktree byte-identical to `patch.diff`, sha256 `5a3992a3…f4ab9`, checked
with `cmp` after the gates; the patch also applies cleanly to a fresh `git archive` of `a36826c`
and reproduces the worktree exactly): T3 `PDCA_WORKTREE=… ./engine/scripts/run-suite.sh` → root
`Ran 53 tests … OK` (round 5: 52; +1 the render test), driver `Ran 2973 tests … OK (skipped=2)`
(round 5: 2972; +1 the unlistable-`projects` test), `PDCA-EVIDENCE: root suite OK, driver suite
OK`, rc 0. C4 and T2 as above.
