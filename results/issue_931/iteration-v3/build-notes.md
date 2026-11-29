# Build notes — issue 931, iteration 3 (publisher spawn drops forge/git credentials)

**Base.** The lane worktree sits at `f4df6fb` (the stack base
`pdca-integration/main-r940f92e39f76`, per `stack-base` / `stack-base-tip`), which has the
brief's `43b112c` as an ancestor. Line numbers below are on `f4df6fb` + this patch unless
marked. Where the brief cites `43b112c`:

| brief (`43b112c`) | `f4df6fb` before the patch | after the patch |
|---|---|---|
| `_invoke` env line `leaves.py:644` | `leaves.py:644` | `leaves.py:667` (`_leaf_env`, `:589-596`) |
| `run_publish` `leaves.py:4600-4621` (`env=merged or None` at `:4617`) | `leaves.py:5301-5321` (`:5318`) | `leaves.py:5478-5520` |
| `_publish_prompt` citation line `leaves.py:4659-4660` | `leaves.py:5360-5361` | `leaves.py:5558-5560` |
| wrapper body `agents/publisher.md.jinja:65-66` | same | `template/agents/publisher.md.jinja:66-68` |
| peer `_run_review_sandboxed` `leaves.py:3326` | `leaves.py:3915`, `PDCA_TARGET` set in its overlay at `:3952` | unchanged |

I started from the iteration-2 patch. It applied cleanly to `f4df6fb`. This iteration
changes only the old-git check (cell f), as the carry-forward asked. Everything else is
carried over unchanged (summary at the end).

## The carry-forward finding (C5) and what I changed

The reviewer found two holes in the old-git check:

1. **It did not ask with the leaf's final environment.** Iteration 2 asked git
   `--version` before the handoff session and before the scrub existed, with
   `{**_inherited_env(drop), **(env or {})}` (iteration-2 `leaves.py:5459`). The scrub keys
   (`GIT_CONFIG_GLOBAL`, `GIT_ALLOW_PROTOCOL`, `GH_CONFIG_DIR`, the dead bus, …) and the
   handoff keys were only added later, for the spawn (iteration-2 `:5475`). A git wrapper
   that reads its environment could answer the check one way and the leaf another.
2. **It accepted malformed output.** `re.match(r"git version (\d+)\.(\d+)", …)`
   (iteration-2 `:5433`) matches a prefix, so `git version 2.53garbage` passed.

### 1. The check now asks with the environment the leaf starts with

- New `_leaf_env(env, drop)` (`template/src/pdca_harness/leaves.py:589-596`): this
  process's environment minus the dropped keys, then the overlay. `_invoke` now builds the
  spawn's environment with it (`:667`), so there is one function for "what the leaf gets".
  Same behavior as before: no overlay and no drop gives `None` (inherit unchanged), which
  keeps the other five leaves exactly as they were.
- `run_publish` (`:5491-5517`) now runs the check inside the handoff session and the
  scrub's temp dir, after the full overlay exists (`merged`, `:5498`). It asks with
  `_leaf_env(merged, drop)` (`:5506`) and then spawns with `_invoke(..., env=merged,
  drop_env=drop)` (`:5515-5517`). So the check and the spawn use the same function on the
  same inputs. Nothing between the two changes `os.environ`: the only writes to it in the
  package are `cli.py:435-437`, in another command.
- The new test cell proves the result directly. It records the environment `git
  --version` was asked with and compares it, key by key, with the environment the leaf
  recorded (see Tests).

**Trade-off, stated.** The refusal now happens inside the handoff session. On a refused
start the human sees the refusal line and then the reap report, which lists the two texts
as missing:

```
leaves: the publisher leaf is not started: /…/git reports 'git version 2.53garbage', which is not a version git prints. A git before 2.32 ignores … Upgrade git, or write …/commit-msg.txt and …/pr-description.md yourself and publish again.
handoff: the publisher session ended; checking its exit contract found (a report only, the driver carries on as usual):
  - issue_91: commit-msg.txt is missing or empty — the publish contract is exactly these two artifacts
  - issue_91: pr-description.md is missing or empty — the publish contract is exactly these two artifacts
```

That second block is the same report a leaf that writes nothing produces, which is what
(f) asks for ("as it does today when the leaf writes nothing"). The one line that names
the git and says how to write the texts is still one line. Its header says "the session
ended", which is a little loose when no session ran. I kept it: the only way to avoid it
is to check before the session, and then the check can't include the handoff keys (see
"Ruled out").

### 2. Only git's own one-line output counts as a version

- `_GIT_VERSION_LINE` (`leaves.py:5357-5363`) is the whole line git prints:
  `git version MAJOR.MINOR.PATCH`, in ASCII digits, then any dot-separated words a release
  candidate, dev build or vendor adds, then at most one note in parentheses. That is the
  shape git's build script makes: it turns `-` into `.` in `git describe` output, so you
  get `2.53.0.rc1.12.gabcdef0`. Git for Windows prints `2.47.1.windows.1` and Apple prints
  `2.39.5 (Apple Git-154)`.
- The check uses `fullmatch` on stdout with one trailing newline removed
  (`:5458-5459`). Text-mode `subprocess` already turns `\r\n` into `\n`. Refused now:
  `2.53garbage`, `2.53.0garbage`, `2.53` (no patch part), `2.53.0 and then some`, a
  second line, and Unicode digits. Python's `\d` matched `٢.٥٣` and read it as 2.53, so
  the pattern uses `[0-9]`.
- The reason text says which case it hit (`:5463-5471`): `--version failed (exit N)`,
  `--version printed nothing`, `reports '…', which is not a version git prints`, or
  `reports 'git version 2.31.8'`. The quoted output is cut at 80 characters and goes
  through `repr`, so the stderr line stays one line even for a multi-line answer.

### Small hardening in the same function (same causal path, no new behavior)

- **The PATH walk is done in code** (`:5444-5448`), not by joining entries into one
  `:`-separated string for `shutil.which`. Iteration 2's join broke when the instance path
  itself holds a `:`, and a relative `cfg.root` gave a relative git path. The child, after
  its `chdir`, would then resolve that path a second time. Now each entry is joined onto
  `os.path.abspath(cwd)`, and the first file that exists, is executable and is not a
  directory wins. That is the same test `shutil.which` makes, and the same order exec
  uses.
- **`stdin=subprocess.DEVNULL`** (`:5453`): a shim that prompts (mise asking to trust a
  config file, say) can't wait on the driver's terminal while its output is captured.

## Ruled out

- **Check before the handoff session, with the scrub keys added** (iteration 2's place,
  plus the scrub). Not the final environment: `PDCA_HANDOFF_STATE` names the state file
  that `handoff.session` creates when it is entered (`handoff.py:501-507`), so no value for
  it exists before. Faking one would mean asking with an environment the leaf never gets.
- **Hand `_invoke` the whole leaf environment as `env`.** I tried this first this round:
  build `leaf_env` once, ask with it, and pass it as `_invoke`'s overlay (`_invoke` lays it
  over the inherited environment minus the same drop, which adds nothing back). It broke
  `tests/test_publish_slice.py::PublisherGuard::test_claude_publisher_is_not_shimmed`
  (`test_publish_slice.py:1085-1090`). That test reads `_invoke`'s `env` kwarg as the
  overlay and requires a claude publisher's overlay to hold no `PATH`. The T3 run showed
  `FAILED (failures=1)` in both the root suite's rendered run and the driver suite.
  Criterion (g) says every publish-slice path stays green, so I went back to passing
  `merged` and shared the builder function instead.
- **A `preflight=` hook in `_invoke`**, called with the exact `run_env` just before the
  spawn. This gives one computation instead of two. Cost: a new kwarg on the spawn every
  leaf goes through (+1 parameter, about 4 docstring lines, about 3 lines to call it), plus
  a way to tell `run_publish` "not started" (a return value or an exception, about 5 more
  lines across the two functions). The brief's scope gives `_invoke` only the drop. The
  shared `_leaf_env` costs one 8-line function and a 1-line change in `_invoke`, and the
  equality cell shows the two environments match.
- **Refuse if *any* git on PATH is old.** This over-refuses hosts where an old git sits
  behind a new one, for example CentOS 7's `/usr/bin/git` 1.8.3 behind `/usr/local/bin/git`.
  The leaf's ordinary `git` there is the new one. That would be new behavior the brief
  doesn't ask for ("`git --version` on PATH").
- **Also ask through the operator's login shell** (`$SHELL -lc 'command -v git'`). It
  guesses each vendor's shell setup, and it would run the operator's profile code inside
  the driver.
- **A looser parse** (a prefix match plus a "next character is not alphanumeric" check).
  It would still accept `2.53.0 and then some`, a second line and Unicode digits. The full
  match is the same size and leaves no prefix games.

## A limit I can't close from the driver (stated in code and docs)

The check asks the first git on the PATH the leaf is *handed*, with the environment it is
*handed*. A vendor CLI can change both for the shell it runs commands in. Claude Code's
Bash tool sources a snapshot of the operator's shell config, and codex has run commands
through a login shell, so either can rebuild PATH from the profile and add variables of
its own. A git reached only that way is not asked. In the usual case the driver was
started from that same shell, so the first git is the same one. The gap is a driver
started from cron, systemd or CI, where the profile would put a different, older git
first. I stated this in the docstring (`leaves.py:5434-5437`) and in one docs sentence
(`docs/03-plan.md:531-533`). I did not add it as a numbered residual: the brief fixes the
residual list at 1–7.

## Test

`template/tests/test_leaf_workspace_admission.py` (appended; the first class and its tests
are unchanged). The real-spawn cells sit in `PublisherLeafEnvironment` (`:786`), which
never replaces `leaves._invoke`. Imports are existing API only. No assertion names a new
symbol.

Changed this iteration:

- `_fake_git` (`:1145-1177`) takes `only_if` (a shell test) and `otherwise`, so a wrapper
  can answer by directory *or by environment*. It also takes `record`: each `--version`
  call first appends the environment it was asked with, as JSON, to that file.
  `_at_the_instance_root()` (`:1179-1181`) is the old by-directory test, now passed as
  `only_if`.
- `_parent` (`:882-894`) unsets `PDCA_HANDOFF_ROLE` / `PDCA_HANDOFF_STATE`, so a suite run
  from inside a leaf session can't leak its own handoff keys into the cells. Cell (i)
  asserts the role is absent, and cell (g)'s recording `gh` tells the driver from the leaf
  by that key.
- `test_publisher_is_not_started_on_a_git_older_than_2_32` (`:1203`) gains six refused
  outputs: the reviewer's `git version 2.53garbage`, `2.53.0garbage`, `2.53`,
  `2.53.0 and then some`, a two-line answer, and Arabic-Indic digits (written as `\u`
  escapes, `:1216`). It also gains two accepted ones as controls against over-strictness:
  `2.47.1.windows.1` and `2.53.0.rc1.12.gabcdef0`. Each runs for claude and codex.
- New `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`:1267`):
  - **Same environment.** For claude, codex and a headless generic publisher, the
    recorded `--version` environment equals the leaf's recorded environment: no key
    missing, no key extra, no key with another value. Only `PWD`, `OLDPWD`, `SHLVL` and
    `_` are skipped, which `sh` sets itself (`:1272`). Exactly one `--version` call is
    required. Messages name keys only, never values.
  - **An environment-sensitive wrapper.** The wrapper answers one version when a key that
    only the leaf's environment holds is set, and the other version when it is not. The
    keys are the scrub's `GIT_CONFIG_GLOBAL` and the handoff role (`:1298-1301`). Old in
    the leaf's environment means not started; new in the leaf's environment means started
    (the positive control). Each case runs for claude and codex.

| criterion | test |
|---|---|
| (a) | `test_publisher_holds_none_of_the_forge_or_git_keys_it_inherits` (`:996`; claude, codex, generic interactive, generic headless) |
| (b) | `test_publisher_points_gh_glab_and_git_at_nothing` (`:1009`) |
| (c) | `test_publisher_keeps_every_model_provider_key_and_home_byte_for_byte` (`:1018`; green on both legs, regression guard) |
| (d) | `test_publisher_gh_finds_no_login_in_the_operators_hosts_yml` (`:1027`), `test_publisher_gh_finds_no_login_in_the_os_keyring_either` (`:1053`, fake Secret Service bus `_FakeSessionBus` `:656`). Each first proves `gh` outside the leaf logs in from the fixture. They fail, never skip, without `gh`. |
| (e) | `test_publisher_cannot_push_to_the_checkouts_origin_or_a_local_path` (`:1084`), `test_publisher_git_cannot_log_in_from_a_netrc_under_the_home_it_keeps` (`:1109`) |
| (f) | `test_publisher_is_not_started_on_a_git_older_than_2_32` (`:1203`), `test_publisher_git_check_asks_the_git_the_leaf_would_run` (`:1234`), `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`:1267`), `test_publish_stops_with_the_texts_missing_on_an_old_git` (`:1318`), `test_publisher_starts_with_no_git_on_path` (`:1333`) |
| (g) | `test_the_driver_still_pushes_and_opens_the_pr_after_a_scrubbed_leaf` (`:1341`); `tests/test_publish_slice.py` green in T3 and run directly |
| (h) | `test_the_other_five_leaves_still_inherit_the_parents_environment` (`:1390`; observable only) |
| (i) | `test_publisher_is_scrubbed_when_handoff_registration_fails` (`:1422`) |

`test_publish_admits_the_bundles_own_checkout` (`:212`) and
`test_no_spawn_admits_a_directory_nobody_named` (`:396`) are untouched and green.

## Evidence (project runners)

- **C4, `engine/scripts/run-verify.sh`** (run from the instance root with `PDCA_BUNDLE` /
  `PDCA_WORKTREE` set, under `timeout`), on the final files: green leg `Ran 32 tests …
  OK`; red leg (production hunks reverted, test kept) `Ran 32 tests … FAILED
  (failures=57)`; `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  Afterwards the worktree equals base + `patch.diff` byte for byte (`git diff | cmp`).
- **Against iteration 2's production code** (the rejected approach). I rebuilt
  iteration 2's `leaves.py` in memory from `iteration-v2/patch.diff` and `f4df6fb`,
  checking every context line. I loaded it as `pdca_harness.leaves` and ran the whole
  `PublisherLeafEnvironment` class. No file was touched. Result: `Ran 15 tests … FAILED
  (failures=23)`, all in the two cells that bind this round's finding:
  - 12 in the version cell: the six malformed outputs, for claude and codex, each "the
    leaf was started on a git that reads ~/.gitconfig";
  - 11 in the environment cell: the three equality subtests, which list `GH_CONFIG_DIR`,
    `GIT_ALLOW_PROTOCOL`, … `PDCA_HANDOFF_STATE` as missing, and the eight wrapper
    subtests, both ways round.

  Every other cell passes on iteration 2's code, as it should.
- **T3, `engine/scripts/run-suite.sh`**: root suite `Ran 52 tests … OK`; driver suite
  `Ran 3001 tests … OK (skipped=2)`. The 2 skips are in other modules. A `-v` run of this
  module and `tests/test_publish_slice.py` shows `Ran 99 tests … OK` and no skips. (One
  test-only edit came after the T3 run: the Unicode-digit case was rewritten from raw
  characters to `\u` escapes, which gives the same string at run time. C4 and the two
  modules were re-run after it.)
- **T2, `engine/scripts/run-docs-check.sh`**: `lint_docs: OK`; `render_site: wrote 70
  page(s)`, link audit OK. The host-CI docs row runs the same two checkers.
- **Commit-readiness.** The target has no pre-commit config, no formatter or linter
  config, no `core.hooksPath`, and only sample hooks. Its workflows run the docs checkers
  and the suites above, all green here. ruff, pyflakes and flake8 are not installed. Both
  changed `.py` files parse, and an AST scan finds no unused import. `git diff --check` is
  clean. Added lines are at most 93 columns in `leaves.py` (base file max 110) and 96 in
  the test. The bundle's `test_leaf_workspace_admission.py` equals the worktree's.
- **Filesystem.** Nothing was written outside the worktree and the bundle. The
  iteration-2 comparison ran in memory. The suites' own fixtures make and remove temp
  dirs. The codex cells' `gh` shim leaves `pdca-guard-*` dirs to the OS tmp reaper, which
  is the shim's documented behavior (`guard.py:43-44`).

## Refuting my own test

- **(a) Genuine red? Yes.** The C4 red leg reverts all production hunks and keeps the
  test: 57 failures. Each is for the intended reason: forge keys reached the leaf, gh
  logged in from `hosts.yml` and the fake keyring, the pushes landed, the leaf was started
  on an old or unreadable git, and the driver never asked git its version. The stronger
  check for this round: against iteration 2's production code, the two changed cells go
  red 23 times, for exactly the two findings, while every iteration-2 cell stays green.
  So the new cells bind *this* fix, not just the scrub in general. Cell (c), cell (h) and
  the accepted-version controls are green on both legs by design.
- **(b) Production path? Yes.** Every cell calls the real `leaves.run_publish` (or the
  real `publish.publish`, or the other leaves' real entry points). That reaches the real
  `_publisher_git_refusal` and `_leaf_env`, and the real `_invoke`, which starts a real
  subprocess. The stand-ins are:
  - the leaf program itself (a recording shell script in place of claude/codex, which is
    the point);
  - the fake `git` wrappers, which answer `--version` and exec the real git 2.53 for
    everything else;
  - the recording `gh` in (g), which plays the forge host.

  Cell (d) runs the real `gh`.
- **(c) Fixture includes the fault? Yes.**
  - The wrapper that answers by environment gives the *old* answer only in the leaf's
    environment, so a check that asks without the scrub or handoff keys hears a supported
    version. The equality cell records what git was actually asked with, rather than
    trusting the code path.
  - The malformed outputs include the reviewer's exact `git version 2.53garbage`, and all
    six start with something that looks like a supported version, so only a strict parse
    refuses them.
  - The rest is as in iteration 2: the parent exports every key (a) names; (d)'s fixtures
    first log the real `gh` in from outside; (e)'s pushes and `.netrc` login are first
    shown to work without the scrub; (i) forces the real handoff registration failure.

## Carried from iteration 2 unchanged (for orientation)

- `_inherited_env(drop)` (`leaves.py:583-586`). `_invoke` takes `drop_env=` (`:612`,
  documented at `:647-651`). A drop set takes effect even with an empty or `None` overlay,
  which covers cell (i).
- `_PUBLISHER_DROP_NAMES` (`:5340-5342`), `_PUBLISHER_DROP_PREFIXES` (`:5350-5351`),
  `_PUBLISHER_MIN_GIT` (`:5356`), `_publisher_drop_keys` (`:5366-5378`),
  `_publisher_scrub_env` (`:5381-5423`, `GIT_ALLOW_PROTOCOL=""` at `:5422`).
- The Leaf 5 header comment (`:5320-5335`), with residual 6 the right way round: "no
  transport" does **not** protect the checkout from planted config (#933).
- The prompt (`:5559-5560`) and wrapper body (`publisher.md.jinja:66-68`).
- Docs 03 paragraph (`docs/03-plan.md:496-574`): the rule, the exact lists, and residuals
  1–7. This iteration rewrote only the old-git bullet (`:526-537`).
- `PDCA_TARGET`: the peer `_run_review_sandboxed` sets it in its overlay (`:3952` before
  the patch). This child only drops an inherited one and sets nothing. Cell (a) asserts it
  is absent.

## For the human at sign-off

- **Residual 7** (`safe.directory` is lost under the empty global/system config) is a
  NEEDS-HUMAN accept the brief names. It has no test cell, because it needs a second uid.
  It is documented at `docs/03-plan.md:567-572`.
- **Residual 5** (a model CLI that keeps its login in the Secret Service keyring can't log
  in inside the publisher) was accepted on 2026-11-11, per the brief, and is documented.
- **The vendor-shell limit** above: the check can't see a PATH the leaf's own CLI rebuilds
  for its shell. It is stated in the docstring and docs. Closing it needs the vendor
  sandbox or the `git` shim (898), not this child.
- **The reap report after a refused start** says "the session ended". Wording only; see
  the trade-off above.
- **The empty protocol name** (`::<address>`) is the one name an empty allow-list lets
  through, unchanged from iteration 2 and stated in code and docs.
- **The deferred findings** in `deferred-findings.json` are untouched, as the
  carry-forward says they are yours. One bears on the lists: `GL_TOKEN`, `CI_JOB_TOKEN`,
  `ACTIONS_ID_TOKEN_REQUEST_TOKEN` and `ACTIONS_RUNTIME_TOKEN` match neither drop list.
