# Build notes — issue 916, iteration 3: reviewer sandbox seed denies credential reads

Target: `eduralph/pdca-harness` @ `main`, built in the lane worktree
(`$PDCA_WORKTREE` = `pdca-harness-0.59.pdca-wt-l0`, detached at `a36826c`, the bundle's
`stack-base-tip`). Line numbers are in the PATCHED tree unless marked `HEAD:`. Every `leaves.py`
citation is `template/src/pdca_harness/leaves.py`; every test citation is
`template/tests/test_driver_slice.py`.

This round started from iteration 2's patch (`iteration-v2/patch.diff`, re-applied unchanged —
`git apply --check` was clean on `a36826c`) and changes only what the round-2 carry-forward
names. The approach was not rejected; three implementation findings were.

## Iteration 3 — the carry-forward, finding by finding

### 1. A Bash call that exited non-zero did not count as "the sandbox started"

Round 2's guard was `if bash.ran:`, and `ran` counts only results that were NOT errors. A Check
reviewer's red leg exits non-zero by design, and that comes back `is_error: true`.

- **Fix:** `_sandbox_start_account` (`leaves.py:4417`) returns `None` on a failed run when the
  leaf got ANY Bash result: `if bash.ran or bash.errors:` (`:4438`). Docstring `:4430-4435`.
  Sound because the CLI's refusal comes before any API call: the pinned refusal stream is a
  single `result` line with `num_turns: 0` (`claude_sandbox_refused.stream.jsonl`; fixtures
  README "Exit 1 before any API call"), so no tool call can come before it.
- **The lower-priority half (exit-0 branch):** `_SANDBOX_HELPER_ERROR_RE` (`:4331`) now matches
  only at the START of the result: the first line after the vendor's optional `Exit code N`
  header. `sandbox_start_failure` takes `group(1)` (`:4407`). Comment `:4325-4330`. A sandbox
  that cannot start fails before the command does, so its helper's line is the first output
  there is; that is exactly where the pinned bytes have it (`Exit code 1\napply-seccomp: …`).
  A `bwrap:` line further down is the command's own output (a project test that runs bwrap).
  The plan-site tests, which replay those pinned bytes, still pass (`test_plan_advisory.py`,
  32 tests). Fixtures README updated: `template/tests/fixtures/README.md:304-306`, `:339-343`.
  Risk I accept: a host whose sandbox prints some other line BEFORE the helper's would fall back
  to the generic class — the direction the README already documents for anything unrecognised.
  I found no evidence of such a host; the network proxy runs in the CLI process, not in the
  command's output.
- **Tests**, both Check sites, in `test_a_check_leaf_its_sandbox_refused_is_filed_as_sandbox_infra`
  (`:1501`):
  - "a Bash call exited non-zero, then a closing message LEADING with the line" (`:1533`):
    `_bash_failed()` (`:99`) is the PINNED `false` call (lines 3-4 of
    `claude_bash_ran.stream.jsonl`: `Exit code 1`, `is_error: true`), then a `result` leading
    with the refusal line, exit 1. Must stay `human-empty`. The reviewer's example used the
    text `Exit code 1\nFAILED (failures=3)`; the pinned call has the same shape and is real
    vendor bytes, so I used it.
  - "a test's own bwrap line, below its output" (`:1538`, `:1550`): the same pinned event with
    SYNTHETIC text `Exit code 1\nRan 3 tests\nbwrap: No permissions to create a new
    namespace\nFAILED (failures=1)`, exit 0, no artifact. Must stay `human-empty`.

Not done: the code review's note that one `_BashSandboxProbe` is shared by every retry attempt.
With this fix the window is: attempt 1 makes a Bash call and dies transiently, attempt 2 is a CLI
refusal → filed under the generic class instead of `sandbox-empty`. That needs the host to lose
its sandbox mid-run. Resetting the probe on the stream's `system`/`init` event would not catch
it either: a refused CLI emits no `init` (its whole stream is one `result` line). A real
per-attempt reset needs a hook in `_invoke_leaf_resilient`, which the Do builder shares. Cost of
the misfile: a placeholder labelled transient/substantive instead of sandbox-empty; §6 still
blocks accept. Left as is.

### 2. `[families.claude] settings_scope_argv = []` turned the confinement off silently

- **Fix:** whether a family reads the seeded `.claude/settings.json` is now decided by the
  family itself: `_reads_seeded_settings` (`leaves.py:3230-3236`) is `profile.name ==
  "claude"` (an override cannot change `name`: `families.py:155` skips it) or
  `profile.stream_format == "claude-stream-json"` (a custom family that declares claude's
  stream is the claude CLI). `_seed_sandbox_settings` raises `RuntimeError` before writing
  anything when such a family has no confinement flag (`:3375-3385`; docstring `:3296-3300`).
  Both Check sites already route `RuntimeError` to `_refuse_unseeded` (reviewer `:3571-3573`,
  advisory `:4001-4003`): not spawned, settled error log, `startup-empty` placeholder, and the
  reason names `settings_scope_argv`.
- **Refuse, not "seed the deny policy anyway".** The reviewer offered both. Seeding without the
  flag loads the operator's user scope beside the seeded file, and arrays concatenate across
  scopes. In Claude Code 2.1.321, read out of the binary: `allowRead … "Paths to re-allow
  reading within denyRead regions. Takes precedence over denyRead for matching paths."` So a
  user-scope `sandbox.filesystem.allowRead` would re-open what the seed denies, and user-scope
  `excludedCommands` would exempt commands outright (the #288 "floor" problem). The denies
  would not hold, so that option does not restore the invariant. Both options cost about the
  same (one check plus one message, ~10 lines); refusing is the fail-closed one.
- `_refuse_unseeded` (`:3514-3534`) now says the policy "could not be set up" rather than
  "could not be written": it now covers three causes (write failure, no home, an unconfinable
  family). The `_FAIL_STARTUP` placeholder prose (`:3740-3748`) keeps the brief's phrase
  verbatim and adds "or confine the leaf to it"; its comment `:3635-3638`. The status table
  keeps its four labels.
- Also said in: docs 05 (`docs/05-check.md:716-724`, which also names the custom-family
  case; impact (i) `:735-736`), `template/pdca.toml.jinja:875-877` (the `[leaves.sandbox]`
  comment on when the leaf does not run), and the field's own comment in `template/src/pdca_harness/families.py:67-69`, which
  said only that the exemption is refused. That is the one file outside iteration 2's set: two
  comment lines, so the data model does not describe the old behaviour.
- **Unchanged on purpose:** the plan seed still returns `False` for an empty flag
  (`leaves.py:3491`), so the plan leaf keeps its own fallback — the brief keeps the #290
  plan-review contract, and an emptied flag is exactly that fallback's case. `doctor`'s
  `_sandbox_expected` (`template/src/pdca_harness/doctor.py:172-210`) also keys on the flag;
  that function is child-2's per the brief, so I only note it here for child-2.
- **Test:** `test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned` (`:1339`): the
  built-in `claude` with `settings_scope_argv: []`, and a custom `claude-fast` family that
  declares claude's stream format and no flag, each at both sites: never spawned,
  `startup-empty`, text names `settings_scope_argv`, error log settled. Codex with the same
  override is still spawned (`:1378-1381`). The override goes through the real
  `Config.profile` → `families.resolve` path that `pdca.toml` `[families.*]` tables take
  (`template/src/pdca_harness/config.py:892`).
- THIS instance has no `[families.*]` table in its `pdca.toml`, so it is not affected.

### 3. Container-registry credentials were not denied

Added, following the read order in containers-auth.json(5):

| location | where | why |
|---|---|---|
| `$REGISTRY_AUTH_FILE` | `leaves.py:3048` | named by the finding |
| `$XDG_RUNTIME_DIR/containers/auth.json` | `:3049` | named; podman/buildah/skopeo's default |
| `~/.config/containers/auth.json` | `:3020` | named |
| `/run/containers/<uid>/auth.json` | `_CONTAINERS_UID_AUTH` `:3061-3063`, appended in `_credential_locations` `:3133-3134` (POSIX only) | the tools' default when `$XDG_RUNTIME_DIR` is unset — always for root, e.g. a CI container |
| `$XDG_CONFIG_HOME/containers/auth.json` | `:3050` | the `$XDG_CONFIG_HOME` spelling of the named one, like the existing gh/git/gcloud rows |
| `~/.dockercfg` | `:3019` | the legacy Docker file the containers tools read last |

The last three go past the finding, for the reason round 2 added `GOOGLE_APPLICATION_CREDENTIALS`'
siblings: so the next review does not find them one at a time. Cost: 5 tuples, 1 constant,
2 code lines, 1 docs table row plus one cell (`docs/05-check.md:693-694`), the comment
(`leaves.py:3032-3036`), and the test's maps (`_CREDENTIAL_LOCATION_VARS` `:33-38`,
`_HOME_CREDENTIALS` `:40-47`, `named` `:1219-1229`, per-uid assertion `:1258-1263`).

Paths that do not exist: I read the 2.1.321 mount code. The walk-up helper returns nothing on
`ENOENT` (`tQe` = ENOENT / ENOTDIR / ELOOP / ENAMETOOLONG), and the caller logs "Read deny path
mounts nothing this wrap can place (absent, …)" and skips it. The "hide the nearest existing
parent instead" branch fires only when a path exists but cannot be inspected for another reason
(EACCES on a component). So `/run/user/1000/containers/auth.json`, absent here, does not hide
`/run/user/1000`. The live pre-run below confirms it.

## Evidence for two deferred findings (not acted on)

The 15 deferred items stay with the human; I changed nothing for them. Two now have evidence:
- **"Denying paths that don't exist makes the vendor hide their nearest existing parent"
  (deferred 1):** not in 2.1.321, per the code above, and live: `~` counted 97 inside and
  outside, `/run/user/1000` 31 and 31, with 17 of the seeded file's 22 `denyRead` paths absent.
- **"A path created later is still denied" (deferred 12, item 3):** the mount layer does not
  mount an absent path at all, so for sandboxed commands the protection rests on each Bash call
  computing its own bwrap arguments when it starts; the model's Read tool is covered by the
  `Read(...)` rule, which matches by pattern. I did not verify the per-call part live.

## Live pre-run on this host (evidence, not a substitute for (h))

Claude Code **2.1.321**, the unconfined bwrap first on PATH (probe rc=0), the harness's ACTUAL
file seeded by this patch's `_seed_sandbox_settings` from this instance's config (22 `denyRead`
entries, 17 `envVars`, 23 permission denies; the 4 new entries are `~/.dockercfg`,
`~/.config/containers/auth.json`, `/run/user/1000/containers/auth.json`,
`/run/containers/1000/auth.json`). One `claude -p --model haiku --setting-sources project`
session in the seeded directory, environment reduced to HOME/PATH/TERM, printed:

| | inside | outside |
|---|---|---|
| `echo sandbox-ran` | `sandbox-ran` | — |
| `~` entries | 97 | 97 |
| `/run/user/1000` entries | 31 | 31 |
| `~/.claude` entries | 0 | 32 |
| `~/.config/gh` entries | 0 | 2 |
| `~/.ssh` entries | 0 | 5 |
| `command -v cargo` | `~/.cargo/bin/cargo` | — |

So the sandbox starts with the new entries, denies the three directories, hides neither `~` nor
the runtime dir, and the shell-snapshot PATH still applies. The seeded dir sat inside the
worktree's ignored `.cache/` (the only place I may write), which is why I ran only commands that
need no git; `MANUAL-VERIFICATION.md` keeps the "seed outside any checkout" step for (h).

## The whole patch (iterations 1-2's design, kept)

- **Credential confinement, one builder for both seeds:** `_CREDENTIAL_HOME_PATHS` (`:3009`),
  `_CREDENTIAL_ENV_PATHS` (`:3037`), `_KUBECONFIG_VAR` (`:3060`), `_DENIED_ENV_VARS` (`:3067`),
  `_PROC_READ_DENY` (`:3075`), `_spellings` (`:3078`), `_credential_homes` (`:3090`),
  `_credential_locations` (`:3120`), `_confine_credentials` (`:3138`). `~/.gitconfig` left
  out, with the reason. No `mask`, `injectHosts`, `extract` or `tlsTerminate` anywhere.
- **(a) always seeded and confined:** `_settings_scope_argv` (`:3206`) returns the family's
  flag unconditionally; `_seed_sandbox_settings` (`:3239`) writes the three boundary keys and
  the credential blocks for every confinable family; grants merge beside them as before (f).
- **(e) refuse on failure:** the seed re-raises (`:3444`); `_refuse_unseeded` (`:3514`); both
  Check sites (`:3571`, `:4001`).
- **(b) plan seed:** `_seed_plan_sandbox_settings` (`:3454`) adds the same blocks; its own
  fallback unchanged (`:3507`).
- **(i) vendor refusal at the Check sites:** the shared `_sandbox_start_account` (`:4417`),
  passed as `explain=` at the reviewer (`:3611`), the advisory (`:4024`) and the plan site
  (`:4510`).
- **Docs:** `docs/05-check.md` "The leaf sandbox denies credential reads" (`:642`), the #277
  section's `gh` note pointing to #913, the posture table with `reads` / `env` columns.

## Tests

New this round: `test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned` (`:1339`), two
cases in `test_a_check_leaf_its_sandbox_refused_is_filed_as_sandbox_infra` (`:1533`, `:1550`),
the container locations in the named-location test and the home tests, and the helper
`_bash_failed` (`:99`). Earlier rounds' tests and rewrites are unchanged. Only existing API is
imported; no test touches a new symbol, so the red leg fails on assertions.

## Refuting my own test (forced)

- **(a) Genuine red? Yes, against three references.**
  - **main**, through the project's C4 gate (`engine/scripts/run-verify.sh`, with
    `PDCA_BUNDLE` / `PDCA_WORKTREE` set, under `timeout`): green leg `Ran 97 … OK` and
    `Ran 32 … OK`; red leg `FAILED (failures=30)`, 0 errors, 0 loader failures;
    `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. The 4 new
    cannot-be-confined subtests are among the 30 (main spawns those leaves too).
  - **iteration 2's code** (its `leaves.py` swapped in, tests kept; the gate's own command line
    under `timeout`): `FAILED (failures=11)`, exactly the new cases — 4 cannot-be-confined
    subtests (the leaf WAS spawned), the 2 non-zero-Bash subtests and the 2 own-bwrap subtests
    (`'sandbox-empty' != 'human-empty'`), and the 3 location/home tests (`.dockercfg` missing
    first).
  - **each piece alone** (`.cache/do916v3/mutate.py`: undo one piece, run, restore; 10 runs):
    every one goes red, each only in the case that names it — each of the 6 locations, the
    guard (2 subtests), the anchor (2), "claude by name only" (the 2 `claude-fast` subtests),
    "claude by the flag", as in round 2 (all 4).
- **(b) Production path? Yes.** The tests drive `_run_review_sandboxed` and
  `_run_advisory_sandboxed`, which call the real seed. The refusal cases spawn a real subprocess
  (`_REPLAY_CLAUDE`) through `_invoke` → `progress.run_with_heartbeat` → `_LeafHarvest` →
  `_sandbox_start_account`. The family test resolves its profile through the real
  `Config.profile` / `families.resolve`; only `_invoke` is replaced, to count spawns. The
  location tests read the file the seed wrote in the leaf's temp cwd.
- **(c) Fixture includes the fault? Yes.** The non-zero Bash call is the pinned vendor `false`
  call; the own-bwrap case is that pinned event with a bwrap line placed below other output;
  the emptied flag is a real `[families.claude]` override table, and the custom family a real
  one; the location variables are really set, under symlinked directories so both spellings
  differ, and none of the paths exists.

Full suite, project runner (`PDCA_WORKTREE=… ./engine/scripts/run-suite.sh`, on the final
tree): `root suite OK` (52 tests), `driver suite OK` (2968 tests, 2 skipped). Docs, project
runner (`./engine/scripts/run-docs-check.sh`): `docs lint clean, site render + link audit
clean` (70 pages). The C4 gate and the 10 mutations were re-run on the final tree too
(after the last edit, a reworded refusal message): same results.

**Commit-readiness:** the target has no formatter, linter or git hooks (no
`.pre-commit-config.yaml`, `pyproject.toml`, `setup.cfg`, `tox.ini`; no `core.hooksPath`; no
non-sample hooks in the common git dir; `CONTRIBUTING.md` names none). Its CI runs DCO (a
publish-time sign-off), the docs check (clean above), and docs-immutability, which covers only
frontmatter-carrying files under `docs/design/` — `docs/05-check.md` is neither. `git diff
--check` is clean, and no added line is over 99 characters.

## Vendor schema checked

Claude Code **2.1.321** on this host (`claude --version`). In its binary: `denyRead … "Additional
paths to deny reading within the sandbox. Merged with paths from Read(...) deny permission
rules."`; the `envVars` entry `{name, mode: ["deny","mask"]}` with "`deny` unsets the variable
for sandboxed commands"; `allowRead … "Takes precedence over denyRead"` (the reason for
finding 2's choice). Same shapes as 2.1.319, which the planner checked.

## Criterion (h) — BLOCKING, by hand

`MANUAL-VERIFICATION.md` in this bundle carries the steps (as round 2, plus `/run/user/<uid>` in
the counts, since a path under it is now denied: it must count the same inside and outside). A
`MANUAL-VERIFICATION.md` on a built bundle does not reach §6 by itself, so this marker is what
puts (h) in §6 and makes C6 block accept until it is ticked:

NEEDS-HUMAN external dependency: nested-userns-bwrap — criterion (h): run MANUAL-VERIFICATION.md on a Linux host whose first `bwrap` on PATH can create nested user namespaces (here: /usr/local/lib/crpdca/bwrap first on PATH; /usr/bin/bwrap fails), and tick only when every check there holds

The builder contract asks for a toml-fenced `[[doctor.checks]]` row after the marker. As in
rounds 1-2, it is deliberately NOT fenced as toml: this instance sets
`[driver].dependency_halt = true` (`pdca.toml:260`), and `dependency_halt.proposed_rows`
collects every toml-fenced row, whose `cmd` the adjudication then runs (the instance's
`src/pdca_harness/dependency_halt.py:97-114`, `_resolve` `:117`). On the flow's PATH the first `bwrap` is `/usr/bin/bwrap`, so the probe would fail, the dependency
would be CONFIRMED missing, and the bundle would skip its gates and reviewer although its
offline legs ARE checkable. The brief gives this doctor row to child-2. The row, for child-2 or
a human to paste:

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
runs `pdca-pdca flow`; `command -v bwrap` in my shell prints `/usr/bin/bwrap`. The instance's
`[leaves.reviewer]` is codex: unchanged and still not read-confined (codex read confinement is
out of scope; child-2 reports the posture). Auth kept in `~/.claude/settings.json`
(`apiKeyHelper`, `env.ANTHROPIC_API_KEY`) must move to the environment for those two leaves —
and emptying `[families.claude] settings_scope_argv` to avoid that now makes them refuse.

## Housekeeping

- Scratch files of this round are in the worktree's ignored `.cache/do916v3/`: the C4, T2, T3
  and red-vs-round-2 logs, round 2's and this round's `leaves.py`, `mutate.py`, the seeded
  `live/` directory and its session output, and the `bwpath/bwrap` symlink. Not deleted;
  cleanup is the harness's.
- My mistake: one scratch command included `rm -rf` on a path under `.cache/do916v3/` that did
  not exist yet. It removed nothing; I did not use `rm` again.
