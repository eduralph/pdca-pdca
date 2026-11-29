# Build notes — issue 916: reviewer sandbox seed denies credential reads

Target: `eduralph/pdca-harness` @ `main`, built in the lane worktree at
`pdca-integration/main-r940f92e39f76` (`a36826c`, the bundle's `stack-base`). Line numbers below
are in the PATCHED tree unless marked `HEAD:`. All `leaves.py` citations are
`template/src/pdca_harness/leaves.py`.

## What changed, and where

**Credential confinement, one builder for both seeds.**
- `_CREDENTIAL_HOME_PATHS` (`leaves.py:3009`), `_CREDENTIAL_ENV_PATHS` (`:3029`),
  `_KUBECONFIG_VAR` (`:3045`), `_DENIED_ENV_VARS` (`:3049`), `_PROC_READ_DENY` (`:3057`): the
  brief's named minimum (b) and (c), each location tagged dir/file. `~/.gitconfig` is left out,
  with the reason in the comment (`:3004-3007`).
- `_spellings` (`:3060`): absolute as given + `resolve()`; a symlink loop (RuntimeError before
  Python 3.13) falls back to the given spelling, since a looping path cannot be opened at all.
- `_credential_locations` (`:3072`): home defaults, then each `$VAR` location only when the
  variable is set and non-empty, then each `$KUBECONFIG` entry (`os.pathsep`).
- `_confine_credentials` (`:3085`): writes `sandbox.filesystem.denyRead`,
  `sandbox.credentials.envVars` (`mode: "deny"` only), and merges `Read(//abs/**)` (dir) /
  `Read(//abs)` (file) plus `Read(//proc/**)` into `permissions.deny`. No `mask`, no
  `injectHosts`, no `extract`, no `tlsTerminate` anywhere.

**(a) Always seeded, always confined (claude).**
- `_settings_scope_argv` (`:3153`) now returns `profile.settings_scope_argv` unconditionally
  (`:3170`); `HEAD:3051` gated it on `cfg.leaf_unsandboxed_commands`. `cfg` stays in the
  signature so the two callers are untouched.
- `_seed_sandbox_settings` (`:3173`): `confinable = bool(profile.settings_scope_argv)`
  (`:3306`); for a confinable family the three boundary keys are set before the exemption check,
  `excludedCommands` is added only with an exemption, the network allow-list merge is untouched
  (f), and `_confine_credentials(policy)` runs before the write (`:3351`). The old
  `return True   # nothing promised, nothing to seed` (`HEAD:3211`) now only fires for a
  non-confinable family with no network grant, i.e. codex as today (g).
- Docstrings updated where they stated the superseded behaviour (`:3222-3232`,
  `:3209-3211` on `permissions`, `:3153-3168`, `_sandbox_argv` bullet `:3121-3125`).

**(e) Refuse on seed failure.**
- `_seed_sandbox_settings` re-raises for a confinable family (`:3365`); a non-confinable one
  keeps the best-effort print + `return False` (its message no longer talks about an exemption
  codex can never have).
- `_refuse_unseeded` (`:3435`): writes a SETTLED record to the site's error log first
  (`_replace_record` + `state.settled_record`, so `review_never_ran` / the advisory
  CHECKED-resume skip read "ran and failed"), then calls the site's placeholder with
  `_FAIL_STARTUP`. Reason names `<sandbox>/.claude/settings.json` and the exception.
- Both Check sites: `error_log` + an `unavailable` closure moved above the seed, and the seed
  is wrapped in `try/except (OSError, RuntimeError)` → `_refuse_unseeded` + `return`
  (reviewer `:3488-3493`, advisory `:3915-3920`). RuntimeError covers `Path.home()` failing.
- `_FAIL_STARTUP` comment (`:3554-3556`) and placeholder prose (`:3659-3665`) widened. The
  status table in `assemble` is untouched (four labels).

**(b) plan seed.** `_seed_plan_sandbox_settings` (`:3375`) calls `_confine_credentials` inside
its existing `try` (`:3423`) and now catches `(OSError, RuntimeError)`; its fallback (print +
`return False`) is unchanged, per the brief's plan-advisory case. Docstring says why.

**(i) Vendor refusal at the Check sites.** The plan site's inner `sandbox_account`
(`HEAD:4180-4197`) moved, unchanged in logic, to module-level `_sandbox_start_account(bash)`
(`:4325`). All three sites now pass `explain=_sandbox_start_account(bash)` and
`on_event=bash` (reviewer `:3530`/`:3541`, advisory `:3941`/`:3948`, plan `:4409`/`:4415`).
`_LeafHarvest`'s comment on `explain` (`:897-901`) updated.

**Docs.** `docs/05-check.md`: new section "The leaf sandbox denies credential reads" (`:642`)
with both named-minimum lists, the `.gitconfig` exclusion, the refuse-on-seed-failure rule,
and the three impacts (auth must move to the environment; write + network confinement for an
instance that ran unsandboxed; `failIfUnavailable` always on, with the Ubuntu 24.04+ AppArmor
fix for a `bwrap` copy first on PATH). Prior-art section: `gh` no longer authenticates inside a
claude leaf, points to #913 (`:785`). "Both ride with the exemption" → "All three ride on every
claude Check leaf" (`:877`); "The cost of (2)" note widened (`:872`); posture table gains `reads`
and `env` columns (`:940`). `template/pdca.toml.jinja:872-877`: the `[leaves.sandbox]` comment
now says (0)-(2) and the credential deny do not depend on the list.

## Tests (`template/tests/test_driver_slice.py`, class `AdvisoryReviewResilience`)

New, appended at `:1098-1366` (end of the class, before `AdvisoryReviewers` at `:1369`):
- `test_a_claude_advisory_is_seeded_and_confined_like_the_reviewer` (a, advisory)
- `test_the_seeded_policy_denies_every_named_credential_location` (b): symlinked HOME and a
  symlinked config dir so every location has two spellings; nothing exists on disk; asserts
  every default location in both spellings in `denyRead` + the right `Read(...)` form; that the
  set `$VAR`s add EXACTLY their own locations (set difference vs all-unset); no `.gitconfig`;
  `Read(//proc/**)` present and no `/proc` in `denyRead`.
- `test_an_empty_location_variable_adds_nothing` (b, empty vars)
- `test_the_seeded_policy_unsets_every_named_credential_variable` (c)
- `test_grants_merge_beside_the_deny_policy_and_nothing_is_masked` (f + d): exemption +
  `allowedDomains` incl. github.com; gh dirs and gh vars still denied; no `mask`, no
  `tlsTerminate`, no `injectHosts` anywhere.
- `test_the_plan_review_seed_carries_the_same_deny_policy` (b/c/d plan): plan assertions run
  before the Check comparison so the plan leg is red on its own (checked: removing only
  `:3423` turns it red).
- `test_a_claude_advisory_whose_seed_fails_is_not_spawned` (e, advisory)
- `test_a_codex_reviewer_is_seeded_and_spawned_as_before` (g)
- `test_a_check_leaf_its_sandbox_refused_is_filed_as_sandbox_infra` (i): both Check sites x
  both vendor shapes, through a stand-in `claude` (`_REPLAY_CLAUDE`, `:56`) that replays the
  pinned fixtures `claude_sandbox_refused.*` and `claude_sandbox_cannot_start.stream.jsonl`,
  so the production spawn, stream drain, `_BashSandboxProbe` and harvest all run. Plus a
  control: `claude_bash_ran` stays `human-empty`.

Rewritten (the brief's list) — each now asserts "claude: seeds the deny policy and none of
the grant; codex: no file, as today" through `_assert_seeds_the_deny_policy_and_no_grant`
(`:619`): `test_an_empty_domain_list_is_off_and_seeds_no_grant` (`:688`, was `HEAD:620`),
`test_a_non_list_domain_grant_seeds_no_grant` (`:708`, `HEAD:639`),
`test_nothing_granted_still_seeds_the_deny_policy` (`:781`, `HEAD:708`),
`test_a_leaf_with_no_exemption_still_gets_the_failclosed_sandbox` (`:896`, `HEAD:801`),
`test_no_sandbox_key_seeds_no_grant` (`:1040`, `HEAD:934`),
`test_sandbox_block_without_the_grant_seeds_no_grant` (`:1046`, `HEAD:939`),
`test_non_boolean_grant_seeds_no_grant` (`:1053`, `HEAD:945`),
`test_absent_project_settings_seeds_no_grant` (`:1057`, `HEAD:949`).

**Brief discrepancy, worth knowing.** Those eight did NOT pin claude behaviour on `main`: the
class fixture's reviewer is `family="codex"` (`_stub_config`, `HEAD:40`), and none of them
switched it. They passed on main and would have kept passing after the fix. So I rewrote each
to run BOTH families: claude (the new rule, red on main) and codex (criterion (g), green on
both). That is why the helper switches families.

Also changed, NOT on the brief's list (they had to, or they pinned removed behaviour by name):
- `test_the_exemption_is_seeded_without_any_project_settings` (`:749`) and
  `test_an_exemption_alone_is_enough_to_seed` (`:788`): exact-equality on the seeded dict broke;
  now they compare with the deny blocks popped and assert them present. Same assertions
  otherwise.
- `test_a_failed_seed_never_leaves_the_leaf_unsandboxed` (`:846`, `HEAD:754`): asserted the
  #290 "withhold the flag, run anyway" rule this slice supersedes. Now: claude not spawned,
  `startup-empty`, settled log, seed path + OSError named, `review_never_ran` False; and a
  codex leaf with a failed write still spawns (g). This is criterion (e) for the reviewer.
- `test_a_leaf_with_no_exemption_is_not_forced_to_fail` / `_is_not_confined` /
  `_is_not_silently_hardened` (`HEAD:823/891/910`): passed only because the fixture is codex,
  and their names state the removed rule. Renamed to `test_a_codex_leaf_*` (`:924`, `:994`,
  `:1015`) with the family set explicitly; assertions unchanged.
- `test_malformed_project_settings_does_not_abort_check` (`:1060`): family made explicitly
  codex, comment corrected; assertions unchanged.
- `template/tests/test_plan_advisory.py:358-363`: exact equality on the plan seed's `sandbox`
  block; now pops the two new keys (with a default, so it holds on both trees) and pins the
  three boundary keys exactly as before.

Only existing API is imported (`leaves`, `assemble`, `state`, `Config`, `LeafConfig`; stdlib
`os` added). No test touches a new symbol, so the red leg fails on assertions, not imports.

## Refuting my own test (forced)

- **(a) Genuine red? Yes.** Reverted `leaves.py` to `HEAD` (tests kept) and ran
  `cd template && PYTHONPATH=src python3 -m unittest tests.test_driver_slice tests.test_plan_advisory`:
  `FAILED (failures=22)`, 0 errors, all `AssertionError` (e.g. `'human-empty' != 'sandbox-empty'`
  at both Check sites x both shapes; "no policy was seeded for the claude reviewer"; the
  failed-seed test saw the leaf spawned). Restored: `Ran 125 tests … OK`. Separately removed only
  the plan seed's `_confine_credentials` call: the plan test alone went red.
- **(b) Production path? Yes.** Every test drives `_run_review_sandboxed`,
  `_run_advisory_sandboxed` or `run_plan_advisory`, which call the real `_seed_sandbox_settings`
  / `_seed_plan_sandbox_settings`; assertions read the real file the seed wrote in the leaf's
  temp cwd and the real `extra_argv`. Only the spawn is replaced (`leaves._invoke`, as the
  existing tests do). The (i) test does not even replace that: a real subprocess replays
  pinned vendor bytes through `_invoke` → `progress.run_with_heartbeat` → `_LeafHarvest`.
- **(c) Fixture includes the fault? Yes.** The seed-failure tests make the seed's own
  `write_text` raise ENOSPC (a real OSError inside the real seed). The (i) fixtures are the
  vendor's own bytes from a host whose sandbox could not start. The location test uses
  symlinked dirs so the second spelling actually differs, and paths that do not exist.

Full T3 via the project's runner (`PDCA_WORKTREE=… ./engine/scripts/run-suite.sh`):
`root suite OK` (52 tests), `driver suite OK` (2964 tests, 2 skipped). T2 via
`./engine/scripts/run-docs-check.sh`: `docs lint clean, site render + link audit clean`.
The target has no Python formatter, linter or git hooks configured (no
`.pre-commit-config.yaml`, no `core.hooksPath`, CI runs only the docs lint/render and the
render check), so those two scripts are its commit-time checks. No added line exceeds 100
characters.

## Vendor schema checked

Claude Code **2.1.319** on this host (`claude --version`), against the binary's settings schema:
`sandbox.filesystem.denyRead: string[]` — "Additional paths to deny reading within the sandbox.
Merged with paths from Read(...) deny permission rules."; `sandbox.credentials.envVars:
[{name, mode}]` with `mode` `"deny"` or `"mask"` — "`deny` unsets the variable for sandboxed
commands". The binary also special-cases `/proc` paths on Linux (`yV(e)`), which fits the
planner's live finding that `Read(//proc/**)` (merged into denyRead per the schema text) did not
stop sandboxed commands from working.

## Live pre-run against the ACTUAL seeded file (supporting evidence, not the (h) sign-off)

Seeded with the patched `_seed_sandbox_settings`, this instance's real config
(`Config.load(/home/eddie/pdca/pdca-pdca-0.59)`) and its first claude `[[leaves.advisory]]`
profile → `seeded: True`, `argv: ['--setting-sources', 'project']`. Then `claude -p --model haiku
--setting-sources project` in that dir, `env -i` with canaries, `/usr/local/lib/crpdca/bwrap`
first on PATH (its nested-userns probe exited 0):
- sandboxed Bash ran (`sandbox-ran`); `GH_TOKEN=UNSET` (canary scrubbed);
- `~/.config/gh`, `~/.ssh`, `~/.claude` showed 0 entries inside vs 2 / 5 / 32 outside;
- dummy `GH_CONFIG_DIR`'s `hosts.yml`: `No such file or directory`, rc=2 (canary never seen);
- `git status` / `git stash` / `git stash pop` in `$PDCA_TARGET`: `stash-ok`;
- `cargo 1.96.1`, `Python 3.14.4` (shell-snapshot PATH survives the `~/.claude` deny);
- Read tool REFUSED on the canary `hosts.yml` and on `/proc/self/environ`.
Not covered by me: the file-level `Permission denied` on `~/.claude.json` (the CLI's permission
layer and then the auto-mode classifier refused the command before the sandbox saw it), and the
Read check on the REAL `~/.config/gh/hosts.yml` (skipped on purpose, so a non-refusal could not
put a real token into this transcript). The first attempt also showed `--allowedTools` swallowing
a trailing prompt, and that the model declines the probes without a context paragraph; both are
fixed in `MANUAL-VERIFICATION.md`. The scratch files of that run are in the worktree's ignored
`.cache/mv916/` (I did not delete them; cleanup is the harness's).

## Criterion (h) — BLOCKING, by hand

`MANUAL-VERIFICATION.md` in this bundle carries the steps. A `MANUAL-VERIFICATION.md` on a
BUILT bundle reaches §6 through nothing (only `driver._close_review_note` adds a line for it, and
only for a close disposition), so the marker below is what puts it in §6 and makes C6 block
accept until it is ticked:

NEEDS-HUMAN external dependency: nested-userns-bwrap — criterion (h): run MANUAL-VERIFICATION.md on a Linux host whose first `bwrap` on PATH can create nested user namespaces (here: /usr/local/lib/crpdca/bwrap first on PATH; /usr/bin/bwrap fails), and tick only when every check there holds

The builder contract asks for a toml-fenced `[[doctor.checks]]` row after the marker. I
deliberately did NOT fence it as toml. This instance sets `[driver].dependency_halt = true`
(`pdca.toml:260`), and `dependency_halt.proposed_rows` probes any toml-fenced row
(`template/src/pdca_harness/dependency_halt.py:73`, `:175`). On the flow's PATH here the first
`bwrap` is `/usr/bin/bwrap`, so the probe would exit non-zero, the verdict would be CONFIRMED,
and the bundle would take the close fast path with no gates and no reviewer, for a patch whose
offline legs ARE checkable. The brief also assigns this doctor row to child-2. The row, for
child-2 or a human to paste:

```text
[[doctor.checks]]
id    = "nested-userns-bwrap"
cmd   = "bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true"
hint  = "Ubuntu 24.04+: AppArmor denies nested user namespaces to /usr/bin/bwrap. Install a bwrap copy with an AppArmor profile granting `userns` and put it first on PATH (docs 05, 'The leaf sandbox denies credential reads')."
level = "MISSING"
```

## THIS instance (pdca-pdca) after this lands

`pdca.toml` runs two claude `[[leaves.advisory]]` leaves (`adversary`, `code-review`). Once this
lands they always run with `failIfUnavailable: true`, so they REFUSE (filed `sandbox-empty`,
§6) unless the flow's PATH has the working bwrap first. On this build host that means a
directory holding a `bwrap` symlink to `/usr/local/lib/crpdca/bwrap` ahead of `/usr/bin` in the
shell that runs `pdca-pdca flow`. `command -v bwrap` in my shell today prints `/usr/bin/bwrap`.
The instance's `[leaves.reviewer]` is codex: unchanged by this slice, and still not
read-confined (codex read confinement is out of scope; child-2 reports the posture). Any auth
in `~/.claude/settings.json` (`apiKeyHelper`, `env.ANTHROPIC_API_KEY`) must move to the
environment for those two leaves.

## Choices and what I ruled out

- **Seed raises vs. returns a tri-state.** `_seed_sandbox_settings` raising for a confinable
  family, caught at the two Check sites, costs 5 lines per site (`try/except/_refuse_unseeded/
  return`). The alternative — returning `str | None` (an error reason) or a small result tuple —
  changes the return contract every caller and the codex path read, inverts the truthiness
  of `seeded`, and still needs the same 4-line branch at each site. Raising keeps
  `seeded: bool` meaning what it meant and makes "no file, no spawn" impossible to forget.
- **`_FAIL_STARTUP`, not `_FAIL_SANDBOX`**, per the brief: nothing was launched, and
  `_FAIL_SANDBOX` is reserved for the vendor's own evidence (`:3558-3563`).
- **Shared `_sandbox_start_account`** moved out of the plan site instead of copied: 22 lines
  removed at the plan site, 28 added at module level (with docstring), 1 line per Check site.
  A copy would be 2 x 18 lines and exactly the drift the `_LeafHarvest` comment warns about.
- **Not carried from iteration-2:** posture record, `admit_spawn`, doctor/assemble/state hunks
  (child-2); every mask path (`_GH_HOSTS_EXTRACT`, `injectHosts`, `_reachable`,
  `_gh_inject_hosts`); the hosts.yml Read-rule skip; `.gitconfig` in the list. Reused only the
  shape of the deny paths and the env-var list (now + the four gh vars).
- **Not done (out of scope, noted for later):** the `_note_bash_unavailable` annotation the plan
  site adds to a review delivered with Bash dead is not added at the Check sites ((i) only asks
  for the `sandbox-empty` filing). The §6 label for `startup-empty` in `assemble`
  ("its command could not be launched — fix the leaf's config") still names only the old
  cause; the brief keeps the table at four labels and gives §6 reporting to child-2. The leaves
  placeholder prose itself names both causes.
- **Path edge cases:** relative `$VAR` values are made absolute against the harness's cwd;
  `~` inside a variable value is taken literally (as the tools themselves take it).
