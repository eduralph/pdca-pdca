# Build notes — issue 916, iteration 2: reviewer sandbox seed denies credential reads

Target: `eduralph/pdca-harness` @ `main`, built in the lane worktree
(`$PDCA_WORKTREE` = `pdca-harness-0.59.pdca-wt-l0`, detached at `a36826c`, the bundle's
`stack-base-tip`). Line numbers are in the PATCHED tree unless marked `HEAD:`. Every `leaves.py`
citation is `template/src/pdca_harness/leaves.py`; every test citation is
`template/tests/test_driver_slice.py`.

This round started from iteration 1's patch (`iteration-v1/patch.diff`, re-applied unchanged —
it applied cleanly to `a36826c`) and changes only what the carry-forward names, plus three small
code-review notes on code the patch itself introduced and a three-line fixtures-README note. The
approach was not rejected; three implementation findings were.

## Iteration 2 — the carry-forward, finding by finding

### 1. A Check leaf whose sandbox DID start was filed `sandbox-empty`

The reviewer's replay (Bash ran, then an `is_error` `result` whose text quotes `'Error: sandbox
required but unavailable: …'`, exit 1) was filed `sandbox-empty` at both Check sites. Two
independent causes, both fixed:

- **No `bash.ran` check** — `_sandbox_start_account` (`leaves.py:4372`) now returns `None` for
  a failed run in which any Bash call ran (`:4392-4393`). The CLI's refusal comes before any
  turn (fixtures README: "Exit 1 before any API call"), so a Bash call that ran proves the
  sandbox started.
- **Unanchored pattern** — `_SANDBOX_REFUSAL_RE` (`:4298-4300`) was `^.*(…)`, matching
  mid-line. It is now anchored at the line start to the CLI's own spellings: `Error: sandbox
  required but unavailable` (its stderr line), `Sandbox required but unavailable` (the
  `errors` entry, which `progress._report_line` puts at the start of the stream-report line),
  `❌ Sandbox Error:`. Checked against the installed binary (2.1.321): the stderr template is
  `Error: sandbox required but unavailable: ${v}`, the error constant is `var ehn="Sandbox
  required but unavailable"`, and the CLI's own check on it is `te.startsWith(ehn)`. The
  stderr tail keeps whole lines (`template/src/pdca_harness/progress.py:303-306`), so
  anchoring cannot cut a real line.

The anchoring also applies at the plan-review site (the account and the pattern are shared,
`:4464`). Its existing tests still pass (`test_plan_advisory.py`, 32 tests). The fixtures
README, which lists the vendor facts `_sandbox_refusal` depends on, now names this one too
(`template/tests/fixtures/README.md:321-323`).

**Tests** — three new "not a refusal" cases in
`test_a_check_leaf_its_sandbox_refused_is_filed_as_sandbox_infra` (`:1432`, cases at
`:1449-1462`, assertions `:1473-1477`), each at BOTH Check sites, run through the real spawn
with the `_REPLAY_CLAUDE` stand-in. All must stay `human-empty`:
- "Bash ran, then a closing message quoting the line" — the reviewer's exact replay;
- "no Bash call, a closing message quoting the line" — only the anchor stops this one;
- "Bash ran, then a closing message LEADING with the line" — only the guard stops this one.

The `result` lines are synthetic, built by `_result_event` (`:90`) and labelled so; the Bash
lines are the first two lines of the pinned `claude_bash_ran.stream.jsonl`.

Each half is pinned on its own (runs below): removing only the guard fails only the "LEADING"
case (2 failures, both sites); restoring the old unanchored pattern fails only the "no Bash
call" case (2 failures, both sites).

Ruled out — **reading only the `errors` entries, not the `result` text.** That would need the
stream report to carry which field it came from: a new field through
`progress._terminal_error` → `_note_terminal` → `run_with_heartbeat`'s return → `LeafError`,
four functions on the #506/#539 retry-classification path, to close a case the two lines
above already close.

### 2. `GOOGLE_APPLICATION_CREDENTIALS` was not covered

Added to `_CREDENTIAL_ENV_PATHS` (`:3049`) as a file. By the finding's own argument (the same
kind of variable as `$AWS_SHARED_CREDENTIALS_FILE`, and the code's rule "a missing location is
a hole … add it"), I added three more of the same kind, so the next review does not find them
one at a time. The comment (`:3026-3032`) states the rule:
- `$NETRC` (`:3039`) — moves `~/.netrc` for Python `requests` and Go's `cmd/go`;
- `$AWS_CONFIG_FILE` (`:3041`) — moves the other file in `~/.aws`; the AWS CLI and SDKs read
  static keys from it too;
- `$AWS_WEB_IDENTITY_TOKEN_FILE` (`:3042`) — a token file, wherever it sits.

Cost: 4 tuples, 3 cells in the docs table (`docs/05-check.md:690`, `:691`, `:697`), 4 entries
in the test's `named` map (`:1204-1212`) and in `_CREDENTIAL_LOCATION_VARS` (`:33`). Each is
listed only when set and non-empty, like the rest. On this host none is set, so the seeded file
is unchanged (checked, below). I did NOT add more home-default paths (`~/.gnupg`, `~/.vault-token`
and so on): a path that does not exist is exactly what the deferred "hides the parent" finding
is about, and the human has not ruled on it.

### 3. An empty `$HOME` became `/`, and the real home was never denied

`_credential_locations` used `Path.home()`, which turns `HOME=""` into `/`. New
`_credential_homes` (`:3080-3107`), called from `_credential_locations` (`:3116`):
- `$HOME`, only when absolute (`:3093`, `:3103`) — empty or relative counts as none;
- this user's home as the system records it: `pwd.getpwuid(os.getuid()).pw_dir` on POSIX
  (`:3100`), `Path.home()` where there is no `pwd` (`:3097`; on Windows that reads
  `USERPROFILE`, never `HOME` — the template supports Windows hosts, `leaves.py:199-200`);
- both when they differ; `RuntimeError` when neither gives an absolute path (`:3104-3106`).
  The two Check sites already turn a `RuntimeError` into "not spawned, `startup-empty`"
  (`:3531-3534`, `:3959-3962`); the plan seed keeps its fallback (`:3469`).

Ruled out — the finding's second option, **raise when the home is `/` or not absolute**
(about 3 lines). It leaves `HOME=/some/other/dir` (a wrapper's override) open: the real
home's `~/.ssh` stays readable by absolute path, and OpenSSH reads the password-database home,
not `$HOME`. It would also refuse a host whose recorded home really is `/`. My version is 13
code lines plus the docstring.

The docs say it once (`docs/05-check.md:677-680`): `~` is `$HOME` and the recorded home, both
denied when they differ, empty or relative `$HOME` counts as none, no home at all → the leaf
does not run.

**Tests** (`:1253-1312`):
- `test_the_home_the_system_records_is_denied_beside_home` — `$HOME` and a different recorded
  home, both symlinked: every named location under BOTH, both spellings, `denyRead` and
  `Read(...)`;
- `test_an_empty_home_is_not_the_root_directory` — `HOME=""`: the recorded home is denied and
  no `/<rel>` entry appears (iteration 1 wrote `/.claude`, `/.ssh`, … — seen in the red run);
- `test_a_claude_check_leaf_with_no_home_to_deny_is_not_spawned` — `HOME=""` and no password
  entry, at BOTH Check sites: not spawned, `startup-empty`, reason names "no home directory",
  error log settled. This also closes the code review's gap (no test covered the
  `RuntimeError` route).

To make every credential test independent of the runner's real home, `_credential_env`
(`:1130`) now also patches `pwd.getpwuid` to an entry whose home is the test's (default: the
same symlinked `$HOME`, as on an ordinary host); `_passwd_entry` (`:78`) builds it from the
runner's real entry, or a stand-in when the uid has none. Only stdlib is patched; no new
harness symbol is imported.

### Three code-review notes on code this patch introduced

- **Reviewer wording.** Sharing the account replaced the reviewer's own "reviewer produced no
  check-review.md" with the advisory's "produced no artifact" in the dead-Bash placeholder.
  `_sandbox_start_account` now takes the site's `empty_reason` (`:4372`, used at `:4402`); the
  reviewer passes its own (`:3566`, `:3572`); the other two sites keep the default.
- **Relative `$VAR` values** are made absolute against the harness's cwd. Not a hole; now said
  in `_credential_locations`' docstring (`:3110-3115`) so nobody "fixes" it to the sandbox.
- **Unused `cfg`.** Iteration 1 made `_settings_scope_argv` ignore its `cfg`, which still read
  as if the flag depended on config. Dropped (`:3194`); its only caller updated (`:3188`). No
  test calls it directly.

Not done: the code review's note that the Check sites attach the probe to every family. It
needs no change (codex never emits the claude stream shape or the CLI's refusal line), as the
note itself says.

### Deferred findings — not touched, but one now has evidence

The carry-forward holds 11 findings for the human (`deferred-findings.json`). I changed nothing
for them. One matters for (h), and I have new evidence on it:

**"Denying a path that does not exist hides its nearest existing parent, often `$HOME`."** The
code the adversary cited is still in the 2.1.321 binary (`Read deny path ${Je} cannot be
mounted where it names; hiding ${Fn} instead`, with `Vt` walking up to the first existing
ancestor). But on this host, with Claude Code **2.1.321**, the unconfined bwrap first on PATH
(probe rc=0) and the harness's ACTUAL seeded file (seeded by this patch from this instance's
config; 18 `denyRead` entries, 13 of them paths that do not exist, 8 with `~` as their nearest
existing parent), a `claude -p --model haiku --setting-sources project` session in the seeded
directory reported:
- `sandbox-ran`;
- `ls -A ~ | wc -l` → **97**, the same as outside: the home is NOT hidden;
- `touch` outside the session directory → `Read-only file system`, rc=1: the sandbox was
  enforcing (I write to that directory freely outside the sandbox);
- `command -v cargo` → `~/.cargo/bin/cargo`, `cargo 1.96.1`; cargo exists only there on this
  host (`/usr/bin/cargo` and `/usr/local/bin/cargo` do not exist), so `~` was visible.

So that finding does not reproduce here on 2.1.321. Why the cited branch does not fire, I did
not find out. Another host or version could differ, and (h)'s toolchain step is where it would
show; `MANUAL-VERIFICATION.md` now counts `~` inside and outside so a failure there can be told
apart from the shell-snapshot fallback case.

A first session with the full (h) prompt ran only commands 1 and 7 (same results) and declined
the rest as "probing credential material"; it also refused `git stash` because the CLI adds
worktree warnings when the session sits inside a git checkout (my scratch dir was inside the
worktree's ignored `.cache/`). `MANUAL-VERIFICATION.md` now says to seed outside any checkout
and to re-run a declined command alone rather than tick its line. Iteration 1's notes report
the other (h) results on 2.1.319 from the same seeded file (byte-identical — checked below).

## The whole patch (iteration 1's design, kept)

**Credential confinement, one builder for both seeds.** `_CREDENTIAL_HOME_PATHS` (`:3009`),
`_CREDENTIAL_ENV_PATHS` (`:3033`), `_KUBECONFIG_VAR` (`:3053`), `_DENIED_ENV_VARS` (`:3057`),
`_PROC_READ_DENY` (`:3065`): the brief's named minimum (b) and (c), plus the four variables
above. `~/.gitconfig` is left out, with the reason (`:3006-3008`). `_spellings` (`:3068`):
absolute as given + resolved. `_credential_locations` (`:3110`). `_confine_credentials`
(`:3126`): writes `sandbox.filesystem.denyRead`, `sandbox.credentials.envVars` (`mode: "deny"`
only) and merges `Read(//abs/**)` (dir) / `Read(//abs)` (file) plus `Read(//proc/**)` into
`permissions.deny`. No `mask`, `injectHosts`, `extract` or `tlsTerminate` anywhere.

**(a) Always seeded, always confined (claude).** `_settings_scope_argv` (`:3194`) returns the
family's flag unconditionally (`:3211`; `HEAD:3051` gated it on the exemption), and so no
longer takes `cfg`.
`_seed_sandbox_settings` (`:3214`): `confinable = bool(profile.settings_scope_argv)` (`:3347`);
the three boundary keys for every confinable leaf; `excludedCommands` only with an exemption;
the network merge untouched (f); `_confine_credentials` before the write (`:3392`). The old
`return True   # nothing promised, nothing to seed` (`HEAD:3211`) now fires only for a
non-confinable family with no grant (`:3388`) — codex, as today (g).

**(e) Refuse on seed failure.** For a confinable family the seed re-raises (`:3406`);
`_refuse_unseeded` (`:3476`) writes a SETTLED record first, then the `_FAIL_STARTUP`
placeholder naming `<sandbox>/.claude/settings.json` and the error. Both Check sites catch
`(OSError, RuntimeError)` around the seed and return without spawning (reviewer `:3530-3534`,
advisory `:3958-3962`). `_FAIL_STARTUP` comment (`:3596-3598`) and placeholder prose
(`:3700-3707`) widened; the status table in `assemble` keeps its four labels.

**(b) plan seed.** `_seed_plan_sandbox_settings` (`:3416`) calls `_confine_credentials` inside
its existing `try` (`:3464`) and catches `(OSError, RuntimeError)` (`:3469`); its fallback is
unchanged, per the brief's plan-advisory case.

**(i) Vendor refusal at the Check sites.** The plan site's inner `sandbox_account`
(`HEAD:4180-4197`) is module-level `_sandbox_start_account` (`:4372`), shared by all three
sites through `explain=` and `on_event=bash` (reviewer `:3572`, advisory `:3983`, plan
`:4464`). `_LeafHarvest`'s comment on `explain` (`:897-902`) says so.

**Docs.** `docs/05-check.md`: "The leaf sandbox denies credential reads" (`:642`) — both
named-minimum lists, the home rule, the `.gitconfig` exclusion, refuse-on-failure, the three
impacts (auth moves to the environment; write + network confinement for an instance that ran
unsandboxed; `failIfUnavailable` always on, with the Ubuntu 24.04+ AppArmor fix for a `bwrap`
copy first on PATH). Prior-art section (`:762`): `gh` no longer authenticates inside a claude
leaf, see #913 (`:788-796`). "The cost of (2)" (`:874`) and "All three ride on every claude
Check leaf" (`:880`); the posture table gains `reads` and `env` columns (`:943-946`).
`template/pdca.toml.jinja:872-877`: the `[leaves.sandbox]` comment says (0)-(2) and the
credential deny do not depend on the list.

## Tests (class `AdvisoryReviewResilience`, `:362`)

New in iteration 1 (kept): `test_a_claude_advisory_is_seeded_and_confined_like_the_reviewer`
(`:1160`), `test_the_seeded_policy_denies_every_named_credential_location` (`:1191`, now with
the four new variables), `test_an_empty_location_variable_adds_nothing` (`:1247`),
`test_the_seeded_policy_unsets_every_named_credential_variable` (`:1314`),
`test_grants_merge_beside_the_deny_policy_and_nothing_is_masked` (`:1320`),
`test_the_plan_review_seed_carries_the_same_deny_policy` (`:1348`),
`test_a_claude_advisory_whose_seed_fails_is_not_spawned` (`:1378`),
`test_a_codex_reviewer_is_seeded_and_spawned_as_before` (`:1400`),
`test_a_check_leaf_its_sandbox_refused_is_filed_as_sandbox_infra` (`:1432`, now with the three
not-a-refusal cases). New in iteration 2: the three home tests (`:1253`, `:1268`, `:1280`).

Rewritten per the brief's list, through `_assert_seeds_the_deny_policy_and_no_grant` (`:639`):
`:708` (was `HEAD:620`), `:728` (`HEAD:639`), `:801` (`HEAD:708`), `:916` (`HEAD:801`), `:1060`
(`HEAD:934`), `:1066` (`HEAD:939`), `:1073` (`HEAD:945`), `:1077` (`HEAD:949`). As iteration 1
found, those eight ran a **codex** reviewer on `main` (`_stub_config`, `HEAD:40`), so they did
not pin claude behaviour; each now runs claude (the new rule, red on main) and codex ((g),
green on both).

Also changed, not on the brief's list (they pinned the removed behaviour or exact dicts):
`:769` and `:808` (exact equality on the seeded dict; deny blocks popped and asserted present),
`:866` (`HEAD:754`, the #290 "withhold the flag, run anyway" rule → (e) for the reviewer, plus
codex still spawns), the three `test_a_codex_leaf_*` renames (`:944`, `:1014`, `:1035`; family
set explicitly, assertions unchanged), `:1080` (family made explicit), and
`template/tests/test_plan_advisory.py:358-363` (pops the two new keys with a default, pins the
three boundary keys as before).

Only existing API is imported (`leaves`, `assemble`, `state`, `Config`, `LeafConfig`; stdlib
`os`, `contextmanager`, `pwd` inside a helper). No test touches a new symbol, so the red leg
fails on assertions, not imports.

## Refuting my own test (forced)

- **(a) Genuine red? Yes, against both references.**
  - Against `main` — the project's C4 gate, `engine/scripts/run-verify.sh` (it reverts the
    production hunks, keeps the tests): green leg `Ran 96 … OK` + `Ran 32 … OK`; red leg
    `FAILED (failures=26)`, 0 errors, every one an `AssertionError`; `PDCA-EVIDENCE: C4 PASS`.
  - Against iteration 1's code (its `leaves.py` swapped in, tests kept; same command line as
    the gate, under `timeout`): `FAILED (failures=11)` — exactly the new cases: the 6
    not-a-refusal subtests (3 per site; e.g. `'sandbox-empty' != 'human-empty'`), the 2
    no-home subtests (the leaf WAS spawned), the empty-home test (iteration 1 denied `/.claude`,
    `/.ssh`, …), the recorded-home test, and the named-location test (`$NETRC` first missing).
  - Each refusal half alone: guard removed → 2 failures ("LEADING", both sites); old pattern
    restored → 2 failures ("no Bash call", both sites).
- **(b) Production path? Yes.** Every test drives `_run_review_sandboxed`,
  `_run_advisory_sandboxed` or `run_plan_advisory`, which call the real seeds; assertions read
  the file the seed wrote in the leaf's temp cwd and the real `extra_argv`. Only the spawn is
  replaced (`leaves._invoke`), and the refusal tests do not even replace that: a real
  subprocess replays bytes through `_invoke` → `progress.run_with_heartbeat` → `_LeafHarvest`.
  The home tests patch only `pwd.getpwuid` (stdlib) and the environment.
- **(c) Fixture includes the fault? Yes.** The refusal fixtures contain the refusal line itself,
  quoted mid-line and at a line start, after a Bash call that really ran (pinned bytes). The
  home tests set `HOME=""` and remove the password entry — the actual faults. The seed-failure
  tests make the seed's own write raise ENOSPC. The location tests use symlinked dirs so both
  spellings differ, and paths that do not exist.

Full suite, project runner (`PDCA_WORKTREE=… ./engine/scripts/run-suite.sh`): `root suite OK`
(52 tests), `driver suite OK` (2967 tests, 2 skipped). Docs, project runner
(`./engine/scripts/run-docs-check.sh`): `docs lint clean, site render + link audit clean` —
`run-host-ci.sh` runs the same two checkers. Commit-readiness: the target has no formatter,
linter or git hooks (no `.pre-commit-config.yaml`, no `pyproject.toml`/`setup.cfg`, no
`core.hooksPath`, no hooks in the common git dir, nothing in `CONTRIBUTING.md`); `git diff
--check` is clean, and no added Python line exceeds 99 characters (the docs tables did before).

## Vendor schema checked

Claude Code **2.1.321** on this host now (`claude --version`; it was 2.1.319 at iteration 1 and
when the planner checked). In its binary: `denyRead … .describe("Additional paths to deny reading
within the sandbox. Merged with paths from Read(...) deny permission rules.")`; the env-var
`mode` enum `["deny","mask"]` with "`deny` unsets the variable for sandboxed commands". Same
shape as 2.1.319.

The harness's seeded file on this host is **byte-identical** between iteration 1 and this patch
(both seeds run from this instance's config into scratch dirs, compared with `cmp`): no listed
location variable is set here and `$HOME` equals the password-database home. So iteration 1's
live pre-run (2.1.319: `GH_TOKEN` unset, denied dirs empty, dummy `GH_CONFIG_DIR` canary not
seen, `git stash` / `pop` worked, Read tool refused on the canary `hosts.yml` and
`/proc/self/environ`) was against the same file. Not covered by either pre-run: the file-level
`Permission denied` on `~/.claude.json`, and the Read tool on the REAL `~/.config/gh/hosts.yml`.

## Criterion (h) — BLOCKING, by hand

`MANUAL-VERIFICATION.md` in this bundle carries the steps (updated from iteration 1: version
2.1.321, seed outside any checkout, `~` counted, what to do when the model declines). A
`MANUAL-VERIFICATION.md` on a BUILT bundle reaches §6 through nothing on its own (iteration 1
found only `driver._close_review_note` adds a line for it, for a close disposition), so the
marker below is what puts it in §6 and makes C6 block accept until it is ticked:

NEEDS-HUMAN external dependency: nested-userns-bwrap — criterion (h): run MANUAL-VERIFICATION.md on a Linux host whose first `bwrap` on PATH can create nested user namespaces (here: /usr/local/lib/crpdca/bwrap first on PATH; /usr/bin/bwrap fails), and tick only when every check there holds

The builder contract asks for a toml-fenced `[[doctor.checks]]` row after the marker. As in
iteration 1, it is deliberately NOT fenced as toml: this instance sets
`[driver].dependency_halt = true` (`pdca.toml:260`), and `dependency_halt.proposed_rows`
probes any toml-fenced row (the instance's engine, `src/pdca_harness/dependency_halt.py:97-109`). On the flow's PATH
the first `bwrap` is `/usr/bin/bwrap`, so the probe would fail, the verdict would be CONFIRMED,
and the bundle would skip its gates and reviewer although its offline legs ARE checkable
(iteration 1's adjudication was `unconfirmed`, not halted, for this reason). The brief also
gives this doctor row to child-2. The row, for child-2 or a human to paste:

```text
[[doctor.checks]]
id    = "nested-userns-bwrap"
cmd   = "bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true"
hint  = "Ubuntu 24.04+: AppArmor denies nested user namespaces to /usr/bin/bwrap. Install a bwrap copy with an AppArmor profile granting `userns` and put it first on PATH (docs 05, 'The leaf sandbox denies credential reads')."
level = "MISSING"
```

## THIS instance (pdca-pdca) after this lands

`pdca.toml` runs two claude `[[leaves.advisory]]` leaves (`adversary`, `code-review`). Once
this lands they always run with `failIfUnavailable: true`, so they REFUSE (filed
`sandbox-empty`, §6) unless the flow's PATH has the working bwrap first. On this build host
that means a directory holding a `bwrap` symlink to `/usr/local/lib/crpdca/bwrap` ahead of
`/usr/bin` in the shell that runs `pdca-pdca flow`; `command -v bwrap` in my shell prints
`/usr/bin/bwrap`. The instance's `[leaves.reviewer]` is codex: unchanged, and still not
read-confined (codex read confinement is out of scope; child-2 reports the posture). Any auth
in `~/.claude/settings.json` (`apiKeyHelper`, `env.ANTHROPIC_API_KEY`) must move to the
environment for those two leaves.

## Choices and what I ruled out

- **Seed raises vs. returns a tri-state** (iteration 1, kept): raising costs 5 lines per Check
  site; a `str | None` return would change the contract every caller reads, invert the
  truthiness of `seeded`, and still need the same branch at each site.
- **`_FAIL_STARTUP`, not `_FAIL_SANDBOX`**, per the brief: nothing was launched.
- **Shared `_sandbox_start_account`**, not a copy: one fix this round covers all three sites.
- **Not carried from #855 iteration 2:** posture record, `admit_spawn`, doctor/assemble/state
  hunks (child-2); every mask path; the hosts.yml Read-rule skip; `.gitconfig`.
- **Not done (out of scope):** the plan site's `_note_bash_unavailable` annotation at the Check
  sites; the §6 label for `startup-empty` in `assemble` still names only "could not be
  launched" (the brief keeps the table at four labels and gives §6 to child-2; the
  placeholder prose names both causes). No plan-site test for the new not-a-refusal cases: the
  function is shared, and the Check-site cases pin it.

## Housekeeping

- Scratch files of this round are in the worktree's ignored `.cache/do916v2/` (logs, the
  iteration-1 `leaves.py` used for the red-vs-v1 run, the seeded live-check dir). I did not
  delete them; cleanup is the harness's.
- My mistake: the first C4 run's log went to `/tmp/c4-916-v2.log`, outside the roots I may
  write. It holds only test output. Every later log is under `.cache/do916v2/`.
