# Build notes — issue 935: every seeded sandbox policy denies credential reads and env

Target: `eduralph/pdca-harness` @ `main`. The worktree sits on
`pdca-integration/main-r940f92e39f76` (a36826c = main 43b112c + #864). The four files this
patch touches are byte-identical on `origin/main` 43b112c and on that base
(`git diff --stat origin/main HEAD -- <the four files>` is empty), so `patch.diff` applies to
`main` unchanged and every line number below holds on both. Line numbers are post-patch.

## What changed

**`template/src/pdca_harness/leaves.py`**

- New shared deny builder, placed after `_SEEDED_NETWORK_KEYS` (`leaves.py:2992-2996`):
  - data: `_CREDENTIAL_HOME_PATHS` `:3019`, `_CREDENTIAL_ENV_PATHS` `:3053`,
    `_KUBECONFIG_VAR` `:3084`, `_CONTAINERS_UID_AUTH` `:3091`, `_DENIED_ENV_VARS` `:3097`,
    `_PROC_READ_DENY` `:3109`, `_CLAUDE_CONFIG_ENTRIES` `:3131`, `_CLAUDE_PROJECTS` /
    `_CLAUDE_PROJECT_DENIES` `:3138-3139`, `_RULE_UNSAFE` `:3144`;
  - helpers: `_spellings` `:3147`, `_credential_homes` `:3161`, `_credential_locations`
    `:3183`, `_claude_config_dirs` `:3198`, `_claude_config_entries` `:3207`,
    `_claude_project_entries` `:3222`, `_claude_config_read_rules` `:3237`;
  - the builder `_deny_credentials(policy)` `:3256`: writes `sandbox.filesystem.denyRead`,
    `sandbox.credentials.envVars` (`mode: "deny"` only) and merges `Read(...)` rules plus
    `Read(//proc/**)` into `permissions.deny`, keeping any deny already there.
- `_seed_sandbox_settings` (`:3361`): docstring paragraph replaced/added at `:3396-3411`
  (the brief's `:3091-3097` "never `permissions`" → "never the project's `permissions`",
  plus the new paragraph saying the seed now carries deny-only `Read(...)` rules and where
  each block binds). Body: `policy = {"sandbox": granted}` then `_deny_credentials(policy)`
  inside the existing `try` (`:3526-3534`). The `if not granted: return True` early exit is
  untouched, so WHEN a file is written does not change (#936's scope).
- `_seed_plan_sandbox_settings` (`:3554`): docstring paragraph added; `_deny_credentials(policy)`
  called inside the existing `try` (`:3602`), after the `Edit(...)` denies are built, so those
  stay and a failure takes the existing fallback (`:3607-3611`, was `:3282-3285`).

**`docs/05-check.md`**

- `:630-641` the allow-list paragraph: "never `permissions`" → "never your project's
  `permissions`", plus a pointer to the new section.
- `:643-779` new section "The seeded policy denies credential reads": the two blocks, no
  masking, a "Where it holds" table (plan seed and exemption seed: enforced; network-only
  seed: `Read(...)` rules bind, `sandbox` blocks only if the operator's scope enables the
  sandbox; nothing granted: no seed → #936), the named-minimum location table, the `/run`
  paths, the Claude config dir handling, the known-gap note (`.gitconfig`, Maven, Gradle,
  Composer, HF `token` file, Vault), and the variable list.
- `:807-816` the #277 opt-in section: `gh` does not authenticate inside a claude leaf's
  sandbox when the seed binds; the closed-PR half of prior art stays NEEDS-HUMAN for a
  claude reviewer; follow-up #913.
- `:961-964` the posture table gains "reads" and "env" columns.

**Tests** — see "Tests" below.

## Reuse of the round-6 attempt (`sources/916-iteration-v6.patch.diff`)

Kept, near-verbatim: `_CREDENTIAL_HOME_PATHS`, `_CREDENTIAL_ENV_PATHS`, `_KUBECONFIG_VAR`,
`_CONTAINERS_UID_AUTH`, `_DENIED_ENV_VARS`, `_PROC_READ_DENY`, `_CLAUDE_CONFIG_ENTRIES`,
`_CLAUDE_PROJECTS`, `_CLAUDE_PROJECT_DENIES`, `_RULE_UNSAFE`, `_spellings`,
`_claude_config_entries`, `_claude_project_entries`, `_claude_config_read_rules`; the builder
is v6's `_confine_credentials`, renamed `_deny_credentials`.

Dropped (out of scope per the brief — #936): `_operator_read_denies`, `_user_scope_paths`,
`_user_scope_read_rule`, `_user_scope_spellings`, `_at_or_under`, `_GLOB_CHARS` (carrying the
operator's user-level denies / `allowRead`), `_refuse_unseeded`, `_unknown_family`,
`_unconfinable`, `_reads_seeded_settings` (refuse-on-seed-failure, family / argv detection),
the always-seed restructure of `_seed_sandbox_settings`, the `leaf` parameter, the
`on_attempt` / harvest changes, `families.py`, `pdca.toml.jinja` and the fixtures README.

Changed from v6:

1. **No home found ⇒ no raise.** v6's `_credential_homes` raised `RuntimeError` so the caller
   refused the leaf. Here it returns `[]`, the builder prints one stderr line, and the seed
   is written with the locations a variable names and the `/run` ones. Raising would make the
   Check seed fail (no file, flag withheld) in a case where today a file IS written — i.e. it
   would change WHEN a seed is written, which the brief puts in #936. The case needs `$HOME`
   empty/relative AND no password-database entry for the uid, where tools resolving `~` have
   no home either.
2. **Homes computed once** and passed to `_credential_locations` / `_claude_config_dirs`
   (v6 called `_credential_homes` from both), so the no-home note prints once.
3. Comment text rewritten to cite #935 and to drop references to v6-only functions.

## Decisions and alternatives

- **The deny goes into every written seed, including a codex-family network seed.** Today
  `_seed_sandbox_settings` writes the file for any family when the project grants a network
  key (codex never reads it). Gating the deny on `profile.settings_scope_argv` would add one
  `if` (2 lines) and leave a written seed without the deny, against the brief's "every seed
  the harness writes"; it buys nothing, since codex ignores the file. Rejected.
- **Builder call inside the existing `try`.** An `OSError` while building (e.g. `Path.absolute()`
  on a deleted cwd) is then a seed failure on the existing path: Check returns `False` and
  withholds `--setting-sources` (`leaves.py:3535-3550`); plan takes its fallback. No new
  failure route.
- **`Read(//proc/**)` in `permissions.deny` only**, as the brief says. Observation, not a
  claim: the 2.1.322 schema describes `denyRead` as "Merged with paths from Read(...) deny
  permission rules". If the CLI folds the project's `Read(//proc/**)` into the sandbox's
  read deny, sandboxed commands would lose `/proc`. #916's live rounds on 2.1.322 ran with this
  rule and the toolchain commands worked; leg (h) step 7 (`cargo`/`python3`) and step 6
  (`git`) re-check it on this build.
- **Size.** On this host the seeded Check file (exemption set) is 87 KB with 28 `denyRead`
  paths, 33 `envVars` entries and 1016 `permissions.deny` rules — about 900 are one per past
  `~/.claude/projects` folder. Docs 05 states this cost.
- **Existing tests updated, not weakened.** Five exact-equality checks
  (`test_sandbox_seeds_project_sandbox_settings` `:577`,
  `test_never_seeds_excluded_commands_or_the_whole_sandbox_block` `:881`,
  `test_the_shipped_default_seeds_only_the_loopback_grant` `:920`,
  `test_the_exemption_is_seeded_without_any_project_settings` `:975`,
  `test_an_exemption_alone_is_enough_to_seed` `:1008`) and the plan seed's
  `test_the_seeded_policy_keeps_the_target_and_the_bundle_read_only`
  (`test_plan_advisory.py:331`) compared the whole file. They now compare the file with the
  deny set aside via `_grants` (`test_driver_slice.py:602`), which itself asserts the set-aside
  part is deny-only (`filesystem` holds only `denyRead`, `credentials` only `deny` entries,
  `permissions` only `Read(...)` denies), so a grant cannot hide in it.

## Behaviour change sign-off should see

- **`gh` no longer authenticates inside a claude leaf's sandbox where the seed binds** (the
  exemption seed always; the network-only seed when the operator's own settings enable the
  sandbox). Its credential (`~/.config/gh`, `$GH_CONFIG_DIR`, `GH_TOKEN`, `GITHUB_TOKEN`) is
  denied by design. So the #277 "settle prior art mechanically" opt-in no longer settles the
  closed-PR half for a claude reviewer; it stays NEEDS-HUMAN until #913 (driver-fetched
  corpus). This trade was accepted at #855's sign-off (`sources/parent-855-SUMMARY.md` §6) and
  is written into #916's tracker body. Codex leaves are unaffected (they read no seed).
- The network-only seed now carries `permissions.deny` `Read(...)` rules. Without
  `--setting-sources project` the project scope still loads, so those rules bind the leaf's
  Read tool even where the sandbox is off. Deny-only; the leaf's own saved outputs under its
  new `projects/<cwd>/<session>/tool-results/` stay readable.

## Claude Code version the shape was checked against

**2.1.322** (`~/.local/share/claude/versions/2.1.322`, the `claude` on PATH). Strings in that
binary:

- `denyRead:C(o()).optional().describe("Additional paths to deny reading within the sandbox.
  Merged with paths from Read(...) deny permission rules.")` — a string list under
  `sandbox.filesystem`.
- `envVars:C(Jn()).optional().describe("Environment variables to protect. \`deny\` unsets the
  variable for sandboxed commands; \`mask\` substitutes a sentinel …")` with
  `Jn = {name: string, mode: "deny" | "mask"}` — under `sandbox.credentials`.

That is the shape written. Only leg (h) can show the CLI enforces it.

## Tests

`template/tests/test_driver_slice.py` (class `AdvisoryReviewResilience`, beside `:577`):

- `_fake_host` `:684`: `os.environ` cleared (`mock.patch.dict(..., clear=True)`, PATH kept for
  git), `HOME` a symlink to a temp home (two spellings), `pwd.getpwuid` patched to the real
  temp home, `CLAUDE_CONFIG_DIR` a second temp config dir; the home's `.claude` holds
  `.credentials.json`, an unknown entry (`statsig`), another session's `projects/` folder
  with a transcript, and a folder named `we[ir]d name`. `_capture_sandbox_settings` (`:551`)
  now uses it by default, so no seed test lists the CI host's own home.
- `test_seed_denies_every_named_credential_location_under_the_home` `:720` — (b) all 25 home
  paths × both spellings, missing paths listed, the two `/run` paths, `/proc` Read-only.
- `test_seed_denies_the_locations_the_variables_name` `:741` — (b) all 28 variable paths +
  two `$KUBECONFIG` entries; an empty variable names nothing (not the cwd).
- `test_seed_denies_the_claude_config_dir_whole_to_commands_and_by_entry_to_read` `:763` —
  (b) whole in `denyRead`; every CLI name; existing entries; `projects` never whole; existing
  folders by name (`we?ir?d?name` sanitised); exactly the three patterns, so a new session
  folder is not covered.
- `test_seed_denies_the_password_database_home_when_home_is_unusable_or_differs` `:794` —
  `HOME` = `""`, `/`, relative, another dir.
- `test_seed_unsets_the_credential_variables_and_masks_nothing` `:813` — (c) all 33 names,
  (d) no `mask`, no `tlsTerminate`, canary value absent.
- `test_network_only_seed_carries_the_same_deny` `:840` — (j), plus no `enabled`, no
  `--setting-sources`.
- `test_grants_still_merge_beside_the_deny` `:860` — (f).
- `test_advisory_sandbox_seeds_settings_too` `:1260` — now also checks the advisory seed's
  deny.

`template/tests/test_plan_advisory.py`: `_plan_seed` `:369` (same fake host, through
`leaves.run_plan_advisory`), `test_the_plan_seed_denies_the_operators_credentials` `:422`
(b/c/d + `Edit` denies kept), `test_a_failed_plan_seed_still_takes_its_fallback` `:464` (f).

Expected values are written out from the brief in the test, never read from `leaves`, and
the tests import only API that exists on `main`.

## Red → green (project runner)

`engine/scripts/run-verify.sh` (the C4 gate wrapper) with `PDCA_BUNDLE` / `PDCA_WORKTREE` set:

- Green leg (fix applied): `test_driver_slice` Ran 91, OK; `test_plan_advisory` Ran 34, OK.
- Red leg (production hunks reverted): `test_driver_slice` Ran 91, FAILED (failures=93 —
  subTests count separately); `test_plan_advisory` Ran 34, FAILED (failures=1). Zero errors,
  no import failure. Failing cases: the seven `test_seed_*` / network-only / grants tests,
  `test_sandbox_seeds_project_sandbox_settings`, `test_advisory_sandbox_seeds_settings_too`,
  `test_the_plan_seed_denies_the_operators_credentials`. The guards
  (`test_a_failed_plan_seed_still_takes_its_fallback` and the updated grant tests) pass on
  both legs, as guards should.
- `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Full log:
  `build-c4-local-run.log` in this bundle.

Full suites (`engine/scripts/run-suite.sh`), run twice, the second time on the final tree
(the same bytes as `patch.diff`): root suite Ran 52, OK; driver suite Ran 2964, OK
(skipped=2); `PDCA-EVIDENCE: root suite OK, driver suite OK`.

## Refuting my own test

- **(a) Genuine red?** Yes. `run-verify.sh` reverted the production hunks (`leaves.py`) and
  re-ran both modules; the counts are above. Every red case is an assertion failure (the
  lookups return empty instead of raising `KeyError`), and the module imports on both legs.
- **(b) Production path?** Yes. The tests drive `leaves._run_review_sandboxed`,
  `leaves._run_advisory_sandboxed` and `leaves.run_plan_advisory`. Only the subprocess spawn
  (`leaves._invoke` / `leaves._invoke_leaf_resilient`) is replaced, by a capture that reads
  the `.claude/settings.json` the production seed wrote into the leaf's real temp cwd.
- **(c) Fixture includes the fault?** Yes. The fake host has credential locations that do
  not exist (must still be denied), a symlinked `$HOME` (two spellings), `$HOME` ≠ password
  home / empty / `/` / relative, an existing other session with a transcript, a folder name
  with pattern characters, `$CLAUDE_CONFIG_DIR`, every variable set, empty variables, and a
  `GH_TOKEN` canary. What no offline fixture can include is the vendor CLI enforcing the
  file; that is leg (h).

## Leg (h) — BLOCKING, not run by me

Not run: it spends a live credentialed `claude -p` session against the operator's real home,
and the brief makes it the human's check. The step-by-step procedure and tick list are in
`MANUAL-VERIFICATION.md` in this bundle. This host meets the prerequisite: with only
`/usr/local/lib/crpdca/bwrap` first on PATH the nested-namespace probe exits 0. Do not put
`/usr/local/lib/crpdca` itself first on PATH — it also holds an older `claude` (2.1.316).

## Commit-readiness

No formatter, linter or pre-commit hook is configured in the target (no
`.pre-commit-config.yaml`, no ruff/flake8/black config; CI runs DCO, docs-check, render-check).
Every added Python line is ≤ 99 characters (the files' existing style).
`engine/scripts/run-docs-check.sh`: `lint_docs: OK`, `render_site: link audit OK`.

## Housekeeping

My first C4 run wrote its log to `/tmp/c4-935.log`, outside the roots I was given; I cannot
remove it (no `rm`). Later logs went to this bundle (`build-c4-local-run.log`).
