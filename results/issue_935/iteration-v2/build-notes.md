# Build notes — issue 935, round 2: every seeded sandbox policy denies credential reads and env

Target: `eduralph/pdca-harness` @ `main`. The worktree sits on
`pdca-integration/main-r940f92e39f76` (a36826c = main 43b112c + #864). The four files this
patch touches are byte-identical on `origin/main` 43b112c and on that base
(`git diff --stat origin/main HEAD -- <the four files>` prints nothing), so `patch.diff`
applies to `main` unchanged and the line numbers below hold on both. Line numbers are
post-patch unless marked "base".

This round starts from round 1's patch (`iteration-v1/patch.diff`, applied unchanged) and
fixes the three implementation findings in the carry-forward. The 7 deferred findings
(`deferred-findings.json`) are held for the human and were not read or worked on.

## The three carry-forward findings, and what changed for each

### 1. Entries of the Claude config dir were not resolved (symlink bypass)

Round 1 gave the config dir both spellings, but built each entry rule from the dir's
spelling plus the name, so `~/.claude/.credentials.json -> /data/secret/cred.json` and
`~/.claude/projects -> /data/cc-projects` left both real paths open to the leaf's commands
and its Read tool.

Fix, `template/src/pdca_harness/leaves.py`:

- `_linked_out(directory)` `:3182-3200`: lists the directory's entries that are themselves
  symlinks, runs `_spellings(directory / name)` on each, and returns every spelling that is
  not at or under the directory's own spellings (`_at_or_under` `:3177`), with its kind from
  disk (`os.path.isdir`). Absent or unlistable directory → `[]`.
- `_deny_credentials` `:3347-3357`: for each config dir, every linked-out entry is denied
  where it points — in `denyRead` and with its own Read rule (`deny()` `:3331`). A linked-out
  `projects` gets `projects` treatment at its target: whole in `denyRead`, and to the Read
  tool only the folder-name and pattern rules (`_claude_projects_read_rules(target, …)`
  `:3353`), never `/**`, so the leaf's own session folder made there during the run stays
  readable. Folders inside `projects` that are links out are denied at their targets too
  (`:3356-3357`): the brief says each existing folder is denied "by name (both spellings)",
  and a linked folder's resolved spelling is its target.
- To make that possible, round 1's `_claude_config_read_rules` is split: the `projects`
  half is now `_claude_projects_read_rules(under, projects)` `:3279-3287`, and
  `_claude_config_read_rules` `:3290-3296` calls it for each config-dir spelling.

Also applied to every other denied directory (`:3338-3340`), not only the config dir — see
"Beyond the carry-forward" below.

### 2. Paths from `$HOME`, the password database and `$VAR`s went into rules raw

Round 1 replaced pattern characters only in names read off disk. A home such as
`/x/home[1]` produced `Read(//x/home[1]/.ssh/**)` and `denyRead` `/x/home[1]/.ssh`, which a
glob matcher reads as `home1`.

Fix: the replacement now applies to the WHOLE path, at the point it enters a rule.

- `_RULE_UNSAFE` `:3148` is now `[^A-Za-z0-9._/-]` (round 1: `[^A-Za-z0-9._-]`, names
  only). Comment `:3140-3147`.
- `_rule_path` `:3151` applies it; `_read_rule` `:3156-3160` builds every `Read(...)` deny
  through it; the `denyRead` list is mapped through it at `:3359`. The session-history
  patterns (`*/*.jsonl` etc.) are appended after the path is written, so their `*` keeps
  its meaning (`:3284`).
- Names read off disk no longer need their own pass: they are part of the path. The brief's
  rule ("each character outside `[A-Za-z0-9._-]` replaced by `?`") is unchanged for them.
- The inside-or-outside check for links (`_at_or_under`) runs on raw spellings, before any
  replacement.

### 3. No test for the fail-closed branch (`projects` exists but cannot be listed)

New test, `template/tests/test_driver_slice.py:891`
`test_seed_denies_all_of_projects_when_it_cannot_be_listed`: `projects` as a file, and (when
not root — root lists a mode-000 directory anyway) as a mode-000 directory holding another
session's folder. Each asserts `Read(/…/projects)`, `Read(/…/projects/**)` and the pattern
rule, and that the listable `projects` beside it is still not denied whole. The mode is
restored in a `finally`, so `tearDown`'s `rmtree` can remove it.

## Beyond the carry-forward (one decision the human should see)

**Linked-out entries of every denied directory, not only the config dir.** The finding was
about `~/.claude`, but the same bypass exists for any directory location: a key linked into
`~/.ssh` from a secrets store (agenix / sops-nix home-manager modules do exactly this), or
`~/.config/gh/hosts.yml` linked from elsewhere, stays readable at its own path while
`~/.ssh` reads empty. The helper written for finding 1 covers it in three lines
(`leaves.py:3338-3340`), and the new symlink test pins it with a key linked into `~/.ssh`.
I read it as inside the brief's "both the given and the symlink-resolved spelling" and the
Invariant ("can neither read a named credential location"); it adds no location to the list.
If sign-off reads it as scope creep, removing it is those three lines plus the `key` lines in
the test.

**One level deep, not a full walk.** A link further down (e.g. inside
`~/.config/gcloud/legacy_credentials/<account>/`) is not followed. Cost of a full walk on
this host, per seed: `~/.claude` has 10,823 entries and `~/.codex` 11,857 (`find | wc -l`),
so about 22,700 entries walked on every Check and plan seed, against about 70 top-level
entries plus ~900 `projects` folders one level deep. Credential files sit at the top level of
every listed tool's directory except gcloud's legacy credentials, which gcloud writes itself
(not as links). Documented in docs 05 (`docs/05-check.md:659-662`) and in `_linked_out`'s
docstring.

**Not guarded: a link that points at `/` or at the home.** `~/.claude/x -> /` would put `/`
in `denyRead` and break every sandboxed command. That fails closed (nothing leaks), it needs
an operator to create that link, and a guard would need its own rule for what "too broad"
means. Not added.

**Consequence of denying link targets.** If an operator links something the re-run needs
into `~/.claude` or a credential directory (say `~/.claude/agents -> ~/code/x/agents`), the
re-run's commands can no longer read that target. That content was already denied through
the link's own spelling; this makes the deny match the content. Fails closed.

## Decisions and alternatives (this round)

- **Replace every character outside `[A-Za-z0-9._/-]`, not only the glob set.** The
  2.1.322 binary carries several glob tests (`/[*?[\]]/`, `/[*?[\]{}]/`, `/[*?[{]/`), and I
  could not pin which one classifies a `denyRead` entry; the Read rules follow gitignore
  rules (`!`, `\`, trailing spaces are special there). The conservative set is a superset of
  all of them, and `?` always matches the character it replaces, so a rule never misses its
  path. Cost: a path with `@`, a space, `+` or `~` (an SSSD home like
  `/home/jdoe@corp.example.com`) becomes a glob in `denyRead`. The vendor expands a glob at
  each sandboxed command's start and skips a match that does not resolve
  (`[Sandbox Linux] denyRead glob "…": … does not resolve, skipping`), so for those paths
  only, a location that does not exist yet is denied once it exists rather than up front.
  The Read rules are unaffected (matched at read time). On this host no path is rewritten
  (0 of 28 `denyRead` entries contain `?`). Rejected alternative, a narrow set
  `[*?[\]{}()!\\|\s]`: fewer globs, but it bets on knowing every matcher's special
  characters; one missed character is a silent bypass.
- **Only symlinked entries are resolved** (`entry.is_symlink()` before `_spellings`). For a
  plain entry the resolved spelling is always under the directory's resolved spelling, so the
  result is the same; the check only saves ~900 `resolve()` calls on the `projects` listing.
- **Kind of a link target from disk** (`os.path.isdir`). A dangling link gets the file form
  (`Read(//abs)`); its `denyRead` entry is the same either way.

Round 1's decisions stand unchanged (see `iteration-v1/build-notes.md`): the deny goes into
every written seed including a codex-family network seed; the builder runs inside each
seed's existing `try` so a failure takes the existing fallback; `Read(//proc/**)` is in
`permissions.deny` only; no raise when no home is found; homes computed once.

## What the patch touches (all files)

**`template/src/pdca_harness/leaves.py`** — the shared deny builder after
`_SEEDED_NETWORK_KEYS` (`:2992`): lists `_CREDENTIAL_HOME_PATHS` `:3019`,
`_CREDENTIAL_ENV_PATHS` `:3053`, `_KUBECONFIG_VAR` `:3084`, `_CONTAINERS_UID_AUTH` `:3091`,
`_DENIED_ENV_VARS` `:3097`, `_PROC_READ_DENY` `:3109`, `_CLAUDE_CONFIG_ENTRIES` `:3131`,
`_CLAUDE_PROJECTS` / `_CLAUDE_PROJECT_DENIES` `:3138-3139`, `_RULE_UNSAFE` `:3148`; helpers
`_rule_path` `:3151`, `_read_rule` `:3156`, `_spellings` `:3163`, `_at_or_under` `:3177`,
`_linked_out` `:3182`, `_credential_homes` `:3203`, `_credential_locations` `:3225`,
`_claude_config_dirs` `:3240`, `_claude_config_entries` `:3249`, `_claude_project_entries`
`:3264`, `_claude_projects_read_rules` `:3279`, `_claude_config_read_rules` `:3290`; the
builder `_deny_credentials` `:3299-3364`. `_seed_sandbox_settings` (`:3424`): docstring
`:3459-3475` (base `:3091-3097`, "never `permissions`" → "never the project's
`permissions`" + the deny-only paragraph), body `:3589-3595` (the `if not granted: return
True` exit at `:3587` is untouched, so WHEN a seed is written does not change).
`_seed_plan_sandbox_settings` (`:3617`): docstring `:3647-3652`, call inside the existing
`try` at `:3665`; the `Edit(...)` denies and the seed-failure fallback are unchanged.

**`docs/05-check.md`** — allow-list paragraph `:630-641`; new section "The seeded policy
denies credential reads" `:643` (this round: the link and `?` sentences `:659-666`, the
linked / unlistable `projects` sentence `:738-740`); "Where it holds" table `:677`; named
lists `:692`, `:775`; known gaps `:757`; the #277 opt-in note that `gh` no longer
authenticates inside the sandbox, pointing to #913, `:817`; posture table with "reads" and
"env" columns `:971`.

**Tests** — see below.

## Behaviour changes sign-off should see

- **`gh` no longer authenticates inside a claude leaf's sandbox where the seed binds** (the
  exemption seed always; the network-only seed when the operator's own settings enable the
  sandbox). Its credential (`~/.config/gh`, `$GH_CONFIG_DIR`, `GH_TOKEN`, `GITHUB_TOKEN`) is
  denied by design, so the #277 opt-in no longer settles the closed-PR half of prior art for
  a claude reviewer; it stays NEEDS-HUMAN until #913. Accepted at #855's sign-off
  (`sources/parent-855-SUMMARY.md` §6) and written into #916's tracker body. Codex leaves are
  unaffected (they read no seed).
- The network-only seed carries `permissions.deny` `Read(...)` rules; the project scope still
  loads without `--setting-sources project`, so they bind the Read tool even where the
  sandbox is off.
- New this round: a link inside a denied directory now denies its target too (above).

## Claude Code version the shape was checked against

**2.1.322** (`~/.local/share/claude/versions/2.1.322`, the `claude` on PATH;
`claude --version` → `2.1.322 (Claude Code)`). Strings in that binary:

- `denyRead:C(o()).optional().describe("Additional paths to deny reading within the sandbox.
  Merged with paths from Read(...) deny permission rules.")` — a string list under
  `sandbox.filesystem`.
- `envVars:C(Jn()).optional().describe("Environment variables to protect. \`deny\` unsets
  the variable for sandboxed commands; \`mask\` substitutes a sentinel …")` with
  `Jn = {name, mode: "deny" | "mask"}` — under `sandbox.credentials`.
- This round, for the `?` rule: `[Sandbox Linux] Expanded denyRead glob "${e}": …`,
  `[Sandbox Linux] denyRead glob "${e}": ${j} does not resolve, skipping`, and the glob
  tests listed above.

Only leg (h) can show the CLI enforces any of it.

## Tests

`template/tests/test_driver_slice.py`, class `AdvisoryReviewResilience`:

- New this round: `test_seed_denies_where_a_link_in_a_denied_directory_points` `:805`
  (finding 1: `.credentials.json` linked out, `projects` moved and linked back, a session
  folder linked from a third place, a key linked into `~/.ssh`; the moved `projects` is never
  denied whole to the Read tool); `test_seed_writes_a_pattern_character_in_a_path_as_a_wildcard`
  `:854` (finding 2: `HOME=…/home[1]`, `GH_CONFIG_DIR=…/gh{x}`, `KUBECONFIG=…/kube*`; every
  `denyRead` entry and Read rule holds no pattern character but `?` and the history
  patterns' `*`; `fnmatch` shows the written spelling matches the real path and the raw one
  does not); `test_seed_denies_all_of_projects_when_it_cannot_be_listed` `:891` (finding 3).
- Changed this round: `_as_written` `:716` — the brief's `?` rule, written out in the test,
  not imported — so `_assert_denied` `:722` and the round-1 tests' direct path comparisons
  (`:769-771`, `:783-803`, `:937`, `:982`) expect paths as rules write them. It is the identity
  on the ordinary temp paths these tests build; without it an odd `$TMPDIR` would fail them.
- From round 1, unchanged in substance: `_fake_host` `:686` (env cleared with
  `mock.patch.dict(..., clear=True)`, `HOME` a symlink to a temp home, `pwd.getpwuid`
  patched, `CLAUDE_CONFIG_DIR` a temp dir with a `projects/` folder); the home, variable,
  config-dir, password-home, env-scrub/no-mask, network-only (j) and grants-merge (f) tests
  `:730-1004`; `test_sandbox_seeds_project_sandbox_settings` `:579` and the other grant
  tests compare the file with the deny set aside (`_grants` `:604`).

`template/tests/test_plan_advisory.py`: module helper `_as_written` `:36`; `_plan_seed`
`:377`; `test_the_plan_seed_denies_the_operators_credentials` `:430` (now compares through
`_as_written`); `test_a_failed_plan_seed_still_takes_its_fallback` `:474`.

## Red → green (the project's runner)

All runs through `engine/scripts/run-verify.sh` / `run-suite.sh` / `run-docs-check.sh` with
`PDCA_BUNDLE` / `PDCA_WORKTREE` set. Logs are in this bundle.

- **C4 gate on the final patch** (`build-c4-local-run.log`): green leg — `test_driver_slice`
  Ran 94, OK; `test_plan_advisory` Ran 34, OK. Red leg (production hunks reverted) —
  Ran 94, FAILED (failures=101, subTests count separately); Ran 34, FAILED (failures=1).
  No import failure. `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- **The new tests against round 1's code** (`build-c4-round1-code-run.log`): I swapped in
  round 1's production `leaves.py` (this round's tests kept) and ran the gate, whose green
  leg then runs the tests on that tree. Result: Ran 94, FAILED (failures=6) —
  `test_seed_denies_where_a_link_in_a_denied_directory_points` (first failure:
  `'…/host/data/secret/cred.json' not found in [...]`, the reviewer's repro) and five
  failures in `test_seed_writes_a_pattern_character_in_a_path_as_a_wildcard`. The log ends
  `C4 FAIL — bundle test red WITH the fix applied`; that is expected here, since the "fix"
  in that tree was round 1's. The fail-closed test passes on round 1's code — that branch
  existed; the finding was that nothing tested it. Production code restored afterwards and
  checked byte-identical to `patch.diff`.
- **Mutation check for the fail-closed test** (`build-c4-mutation-run.log`): with the
  `projects is None` branch removed from `_claude_projects_read_rules`, the test fails in both
  subTests (`a file`, `a directory it may not list`): FAILED (failures=2). Restored and
  re-checked against `patch.diff`.
- **Full suites** (`build-suite-run.log`): root suite Ran 52, OK; driver suite Ran 2967,
  OK (skipped=2). `PDCA-EVIDENCE: root suite OK, driver suite OK`.
- **Docs**: `lint_docs: OK`; `render_site: link audit OK`.

## Refuting my own test

- **(a) Genuine red?** Yes. The C4 gate reverted the production hunks and both modules went
  red with assertion failures (101 + 1), no import error. The three new tests were also run
  against round 1's code: the two for findings 1 and 2 fail there (6 failures, quoted
  above); the third is a guard for a branch round 1 already had, and the mutation run shows
  it goes red when that branch is removed.
- **(b) Production path?** Yes. The tests drive `leaves._run_review_sandboxed`,
  `leaves._run_advisory_sandboxed` and `leaves.run_plan_advisory`; only the subprocess spawn
  (`leaves._invoke` / `leaves._invoke_leaf_resilient`) is replaced, by a capture that reads
  the `.claude/settings.json` the production seed wrote into the leaf's real temp cwd. No
  helper of the builder is called directly; the expected values are written out from the
  brief.
- **(c) Fixture includes the fault?** Yes. The fixture has the exact shapes the reviewer
  reproduced (a linked `.credentials.json` and a linked `projects` pointing outside the
  home), plus a linked session folder, a key linked into `~/.ssh`, a home path with `[1]`, a
  `$VAR` path with `{x}`, a `$KUBECONFIG` entry with `*`, and an unlistable `projects` both
  as a file and as a mode-000 directory with a session folder in it. What no offline fixture
  can include is the CLI enforcing the file; that is leg (h).

## Leg (h) — BLOCKING, not run by me

Not run: it spends a live credentialed `claude -p` session against the operator's real home,
and the brief makes it the human's check. `MANUAL-VERIFICATION.md` in this bundle carries
round 1's procedure and tick list forward, plus three "round 2" boxes: a canary directory
whose path contains `[1]` (shows the vendor expands the `?` spelling and denies the real
directory), a file a link in a denied directory points at (denied at its own path), and the
Read tool refused on that file. They use throwaway canaries under a temp dir; nothing in the
real `~/.ssh` or `~/.config` is touched. This host meets the prerequisite with only
`/usr/local/lib/crpdca/bwrap` first on PATH; do not put `/usr/local/lib/crpdca` itself first
(it also holds an older `claude`, 2.1.316).

## Seed size on this host

The builder on this host (counts only): 28 `denyRead` paths, 33 `envVars` entries, 1025
`permissions.deny` rules, 87 KB as written, built in 2 ms; 0 linked-out entries, 0 paths
rewritten with `?`. About 900 of the rules are one per past `~/.claude/projects` folder, as
docs 05 states.

## Commit-readiness

No formatter, linter or commit hook is configured in the target: no
`.pre-commit-config.yaml`, no ruff/black/flake8 config (`template/pyproject.toml.jinja` has
none), no installed git hooks; CI runs DCO, docs-check, render-check and docs-immutability
(which covers only `docs/design/adr` and proposals, not `docs/05-check.md`). Every added
Python line is ≤ 99 characters (the files' style); `git diff --check` is clean; the docs
checker is clean.

## Housekeeping

Written only inside the worktree and this bundle. Logs: `build-c4-local-run.log`
(overwritten from round 1), `build-c4-round1-code-run.log`, `build-c4-mutation-run.log`,
`build-suite-run.log`. The worktree was left at base + `patch.diff` (checked with
`git diff | cmp - patch.diff` after every experiment). Round 1's `/tmp/c4-935.log` (noted in
round 1's notes) is still there; I cannot remove it.
