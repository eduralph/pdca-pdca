# Build notes — issue 931, iteration 4 (publisher spawn drops forge/git credentials)

**Base.** The lane worktree sits at `f4df6fb` (the stack base
`pdca-integration/main-r940f92e39f76`, per `stack-base` / `stack-base-tip`). The brief's
`43b112c` is an ancestor of it. Line numbers below are on `f4df6fb` + this patch unless
marked. Where the brief cites `43b112c`:

| brief (`43b112c`) | `f4df6fb` before the patch | after the patch |
|---|---|---|
| `_invoke` env line `leaves.py:644` | `leaves.py:644` | `leaves.py:667` (`_leaf_env`, `:589-596`) |
| `run_publish` `leaves.py:4600-4621` (`env=merged or None` at `:4617`) | `leaves.py:5301-5321` (`:5318`) | `leaves.py:5515-5557` |
| `_publish_prompt` citation line `leaves.py:4659-4660` | `leaves.py:5360-5361` | `leaves.py:5596-5598` |
| wrapper body `agents/publisher.md.jinja:65-66` | same | `template/agents/publisher.md.jinja:66-68` |
| peer `_run_review_sandboxed` `leaves.py:3326` | `leaves.py:3915`, `PDCA_TARGET` set in its overlay at `:3952` | unchanged |

I started from the iteration-3 patch. It applied cleanly to `f4df6fb`. This iteration
changes only how the old-git check (cell f) finds git, plus the matching docs sentence
and one new test cell. Everything else is carried over unchanged (summary at the end).

## The carry-forward findings and what I did

### C5 — the git check did not find git on Windows

The finding: "a Linux fixture with only an old `git.exe` on PATH returned no refusal, and
the identical fixture named `git` was refused" (iteration-3 `leaves.py:5445`). The
iteration-3 lookup joined each PATH entry with the literal name `git`. On Windows git is
`git.exe` (Git for Windows puts `C:\Program Files\Git\cmd\git.exe` on PATH), so the check
found no git at all and let the leaf start. On Windows the check was dead code.

What a Windows shell runs for a bare `git`:

- **cmd and PowerShell** take the first `git` plus an extension from `PATHEXT`, tried in
  `PATHEXT`'s order (`.COM;.EXE;.BAT;.CMD;…`).
- **Git Bash** (MSYS2), the shell Claude Code runs its Bash tool in on Windows, takes the
  first `git` or `git.exe`. It never runs a `git.cmd`, and it does run a bare `git`.

These two can pick different files: `C:\a\git.cmd` before `C:\b\git.exe` gives cmd the
first and Git Bash the second. The leaf's CLI decides which shell runs its commands.

The change (`template/src/pdca_harness/leaves.py`):

- New `_publisher_gits(env, cwd)` (`:5428-5464`). It returns, for each lookup a shell
  makes, the first match on the leaf's PATH, with no path listed twice:
  - no `PATHEXT` (Linux, macOS): one lookup, the first file named `git`. Same as
    iteration 3.
  - a `PATHEXT` in the leaf's environment: the cmd/PowerShell lookup (`git` + each
    extension, tried as written and in lower case, `:5453-5455`) and the Git Bash lookup
    (`git`, `git.exe`, `:5455`). On a non-Windows host the POSIX lookup is kept too
    (`:5449`).
  - `os.name == "nt"` with no `PATHEXT`: cmd's own default, `.COM;.EXE;.BAT;.CMD`
    (`_CMD_PATHEXT`, `:5365`, used at `:5446-5447`).
- `_publisher_git_refusal` (`:5467-5512`) now asks **each** git `_publisher_gits` returns
  (`:5486`). The first one that is too old or unreadable refuses, and the stderr line
  names that file. The version parse, the exit-code rule and the wording are unchanged
  from iteration 3.
- The `run_publish` comment (`:5540-5544`) and the docs bullet
  (`docs/03-plan.md:526-543`) say "each git the leaf's shell would run" and describe the
  Windows lookups.

**Why it keys on `PATHEXT` and not on `os.name`.** Three reasons:

1. Windows always sets `PATHEXT`, so native Windows is covered either way. If it is
   unset there, cmd's default takes its place.
2. A Cygwin or MSYS2 Python reports `os.name == "posix"`, carries Windows' `PATHEXT`, and
   its exec runs `git.exe` for `git`. A check keyed on `os.name` would miss it.
3. The Linux gate host can drive the same production code by giving the leaf a Windows
   `PATHEXT`. The only lines it cannot reach are the `os.name == "nt"` default (`:5447`)
   and dropping the POSIX lookup on Windows (`:5449`).

**Why a `git.exe` without `PATHEXT` is still not git.** This is the reviewer's literal
fixture, and on Linux it still does not refuse, on purpose. No Linux or macOS shell runs
`git.exe` for `git`. The real case where this matters is WSL: it appends the Windows PATH,
so `/mnt/c/Program Files/Git/cmd/git.exe` is on the Linux PATH. If the check counted it,
a Windows git older than 2.32, or any Windows git with WSL interop turned off (it can't
be run, so it can't be asked), would stop publish over a git the leaf never runs as
`git`. The new cell keeps this as a green control ("no PATHEXT: an old git.exe before a
new git"), and the docstring (`:5438-5444`) and docs (`docs/03-plan.md:534-535`) say
why.

### C4 — "decide whether the offline evidence is sufficient"

This item asks the human to decide, so there is no code change for it. What I could add:

- I looked for a real git older than 2.32 on this host to run the refusal against. There
  is none: the only git is 2.53.0. No local container image has one (I checked
  `foundationdb/foundationdb:7.1.61` and `7.3.77`, `gramps-testbed:ubuntu-6.0.8`,
  `autobook-testenv-book`, `pingcap/tikv`, `pingcap/pd`, `paperless-ngx`, `llm-evals`
  with `--network none`; the one with git has 2.43.0). There is no cached git package
  either. Pulling an image would write outside my allowed folders, so I didn't. The
  brief already chose to fake the version ("The old-git cell fakes the version on PATH").
  Below is a recipe for the human to run with a real old git.
- Draft-PR creation against a live forge needs a real remote and a token, which is not
  something to do offline. Cell (g) and every `tests/test_publish_slice.py` path use a
  recording `gh`, as the brief's (g) asks. A live recipe is below.

## Ruled out

- **Key the Windows lookup on `os.name == "nt"` only, and patch `os.name` in the test.**
  `os.name` is read at spawn time in `progress.py:234` (whether the headless leaf gets a
  new session). Patching it to `"nt"` for a real `run_publish` would change the spawn
  path the cells exist to drive, so the test would no longer run production code as
  production runs it. It would also miss Cygwin/MSYS2 Python (reason 2 above).
- **Use `shutil.which`.** On Windows it does honour `PATHEXT`, but it reads `PATHEXT` from
  this process, reads relative PATH entries against the driver's cwd (the iteration-1
  finding), puts the driver's cwd first on Windows, and only does any of this when
  `sys.platform == "win32"`. So nothing on the Linux gate host could drive it. It also
  has only one lookup, so it misses Git Bash's.
- **Count `git.exe` as git on every host.** Over-refuses on WSL (see above).
- **Only the cmd/PowerShell lookup, no Git Bash lookup.** It misses the claude leaf's own
  lookup on Windows when an earlier directory holds only `git.cmd` / `git.bat`. The new
  cell's "a new git.cmd before an old git.exe" case fails without the Git Bash lookup
  (only that lookup reaches the old `git.exe`), so the test holds this in place.
- **Ask every git-like file on PATH.** Over-refuses hosts where an old git sits behind a
  new one (CentOS 7's `/usr/bin/git` 1.8.3 behind `/usr/local/bin/git`), as iteration 3
  noted. Asking one git per lookup never asks a git that no shell would pick first.
- **cmd's current-directory-first rule.** cmd also looks in its current directory (the
  instance root) before PATH. I did not add it. The brief's rule is "`git --version` on
  PATH". PowerShell and Git Bash don't do it. The check runs before the leaf exists, so
  only a `git.*` the operator put in the instance root could be involved. It would add a
  third lookup (about 2 lines). Easy to add if the human wants it.

## Test

`template/tests/test_leaf_workspace_admission.py`, appended. The first class and its
tests are unchanged. The real-spawn cells sit in `PublisherLeafEnvironment` (`:786`),
which never replaces `leaves._invoke`. Imports are existing API only, and no assertion
names a new symbol.

Changed this iteration:

- `_fake_git` takes `name=` (`:1147`, used at `:1171-1177`), so a fixture can be called
  `git.exe` or `git.cmd`.
- New `test_publisher_git_check_looks_git_up_as_windows_shells_do` (`:1268-1299`). It sets
  the leaf's `PATHEXT` to Windows' own `.COM;.EXE;.BAT;.CMD` and puts fake gits first on
  PATH, ahead of the real git 2.53. Each case runs for claude and codex, through the real
  `run_publish`:
  - an old `git.exe` before the real git → not started; the note names `…/git.exe`;
  - an old `git.cmd` before the real git → not started (cmd and PowerShell would run it;
    Git Bash would reach the real git);
  - a new `git.cmd` before an old `git.exe` → not started, naming the `git.exe` (only Git
    Bash's lookup reaches it);
  - a new `git.exe` before the real git → started (control);
  - no `PATHEXT`, an old `git.exe` before the real git → started (the POSIX/WSL control).

| criterion | test |
|---|---|
| (a) | `test_publisher_holds_none_of_the_forge_or_git_keys_it_inherits` (`:996`) |
| (b) | `test_publisher_points_gh_glab_and_git_at_nothing` (`:1009`) |
| (c) | `test_publisher_keeps_every_model_provider_key_and_home_byte_for_byte` (`:1018`, green on both legs by design) |
| (d) | `test_publisher_gh_finds_no_login_in_the_operators_hosts_yml` (`:1027`), `test_publisher_gh_finds_no_login_in_the_os_keyring_either` (`:1053`, fake Secret Service bus `_FakeSessionBus` `:656`). They fail, not skip, without `gh`. |
| (e) | `test_publisher_cannot_push_to_the_checkouts_origin_or_a_local_path` (`:1084`), `test_publisher_git_cannot_log_in_from_a_netrc_under_the_home_it_keeps` (`:1109`) |
| (f) | `test_publisher_is_not_started_on_a_git_older_than_2_32` (`:1204`), `test_publisher_git_check_asks_the_git_the_leaf_would_run` (`:1235`), **`test_publisher_git_check_looks_git_up_as_windows_shells_do` (`:1268`, new)**, `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`:1301`), `test_publish_stops_with_the_texts_missing_on_an_old_git` (`:1352`), `test_publisher_starts_with_no_git_on_path` (`:1367`) |
| (g) | `test_the_driver_still_pushes_and_opens_the_pr_after_a_scrubbed_leaf` (`:1375`); `tests/test_publish_slice.py` green |
| (h) | `test_the_other_five_leaves_still_inherit_the_parents_environment` (`:1424`, observable only) |
| (i) | `test_publisher_is_scrubbed_when_handoff_registration_fails` (`:1456`) |

`test_publish_admits_the_bundles_own_checkout` (`:212`) and
`test_no_spawn_admits_a_directory_nobody_named` (`:396`) are untouched and green.

## Evidence (project runners)

All run from the instance root with `PDCA_BUNDLE` / `PDCA_WORKTREE` set, under `timeout`,
on the final files.

- **C4, `engine/scripts/run-verify.sh`:** green leg `Ran 33 tests … OK`. Red leg
  (production hunks reverted, test kept) `Ran 33 tests … FAILED (failures=63)`, which is
  iteration 3's 57 plus the new cell's 6. Result: `PDCA-EVIDENCE: C4 PASS — red without
  the fix, green with it`. Every red-leg failure is for the intended reason: 42 × "the
  leaf was started on a git that reads ~/.gitconfig", 7 × `GH_TOKEN` reached the leaf,
  gh logged in from `hosts.yml` (2) and from the fake keyring (2), the pushes landed (2),
  the `.netrc` login was sent (1), and so on. Afterwards the worktree equals base +
  `patch.diff` byte for byte (`git diff | cmp`).
- **Against iteration 3's production code** (the rejected approach): I reset
  `leaves.py`, applied only iteration 3's `leaves.py` hunks, and ran the new cell.
  Result: `FAILED (failures=6)`, exactly its three must-refuse cases × claude and codex,
  each "the leaf was started on a git that reads ~/.gitconfig". Its two control cases
  passed. Then I restored my `leaves.py` from `patch.diff` and checked the worktree
  equals base + patch. This shows the cell binds *this* fix, not just the scrub in
  general.
- **Each part of the lookup is needed (run, not just reasoned).** Three ablations, each
  an edit to `leaves.py:5453-5455` in the worktree, then the new cell, then a restore
  from `patch.diff` (checked with `git diff | cmp`):
  - without the Git Bash lookup: `FAILED (failures=2)`, "a new git.cmd before an old
    git.exe" for claude and codex;
  - without the cmd/PowerShell lookup: `FAILED (failures=2)`, "an old git.cmd before a
    new git" for claude and codex;
  - without the lower-case spelling (`.CMD` only): `FAILED (failures=2)`, the same
    `git.cmd` case, since the file is `git.cmd`.
- **T3, `engine/scripts/run-suite.sh`:** root suite `Ran 52 tests … OK`. Driver suite
  `Ran 3002 tests … OK (skipped=2)`, iteration 3's 3001 plus the new cell. The 2 skips are
  in other modules. A `-v` run of this module plus `tests/test_publish_slice.py` shows
  `Ran 100 tests … OK` with no skips. One T3 run overlapped my ablation edits (above), so
  I don't count it, though it was green. The final C4, T2 and T3 runs were made on the
  final files with nothing else touching the worktree.
- **T2, `engine/scripts/run-docs-check.sh`:** `lint_docs: OK`; `render_site: wrote 70
  page(s)`, link audit OK. Run on the final patch.
- **Commit-readiness.** The target has no pre-commit config, no formatter or linter
  config, no `core.hooksPath`, and only sample hooks. Its CI runs the docs checkers and
  the suites above, all green here. `docs/03-plan.md` has no frontmatter, so the
  docs-immutability workflow does not apply. `git diff --check` is clean. Both `.py` files
  parse. Added lines are at most 93 columns in `leaves.py` (base file max 110). The test
  file's longest added line (95) is carried from iteration 3; the base file's max is 94.
  The bundle's `test_leaf_workspace_admission.py` equals the worktree's.

## Refuting my own test

- **(a) Genuine red? Yes.** The C4 red leg reverts all production hunks and keeps the
  test: 63 failures, 6 of them in the new cell. The stronger check: against iteration 3's
  `leaves.py`, which has the scrub and the old-git check but the `git`-only lookup, the
  new cell fails 6 times, exactly its must-refuse cases, and its controls pass. And each
  of the three parts of the new lookup, removed on its own, turns the case it exists for
  red (see Evidence).
- **(b) Production path? Yes, with one stated limit.** Every cell calls the real
  `leaves.run_publish`, which reaches the real `_publisher_git_refusal` and
  `_publisher_gits` and starts real subprocesses. The stand-ins are the leaf program (a
  recording shell script, which is the point) and the fake gits: shell scripts named
  `git.exe` / `git.cmd` that answer `--version` and exec the real git 2.53 for everything
  else. **The limit:** the gate host is Linux, so it does not run a native Windows
  Python. Not exercised: Windows starting a `git.exe` / `git.cmd` itself (CreateProcess),
  its case-insensitive file names, and the two `os.name == "nt"` lines (`:5447`, `:5449`).
  See the NEEDS-HUMAN item below.
- **(c) Fixture includes the fault? Yes.** The fixture is the exact case iteration 3
  missed: an old git under a Windows file name first on PATH, with the `PATHEXT` every
  Windows environment has. It also has the case where cmd's and Git Bash's lookups
  disagree and only Git Bash's reaches the old git. A real, new git is always later on
  PATH, so a check that skipped the Windows names would pass and the cell would catch it.

## NEEDS-HUMAN

NEEDS-HUMAN external dependency: windows-host — a native Windows Python to run the publisher's git check where it matters: Windows starting `git.exe` / `git.cmd` itself, case-insensitive names, and the `os.name == "nt"` default when `PATHEXT` is unset. The gate host is Linux, and the target's CI runs only on `ubuntu-latest`. The test drives the same lookup code with a Windows `PATHEXT` on Linux, so the lookup rule is proven, but the native Windows run is not.

```toml
[[doctor.checks]]
group = "target"
id    = "windows-host"   # Windows-only branches (os.name == "nt") have no gate or CI leg
cmd   = "grep -qs 'windows-' ../pdca-harness-0.59/.github/workflows/render-check.yml"
hint  = "the target supports Windows (scripts/install.ps1, os.name == 'nt' branches) but no gate or CI job runs there; validate a Windows-only change by hand on a Windows host, or add a windows-latest job to the target's render-check.yml"
level = "WARN"
```

How to check it by hand on Windows (Python ≥ 3.11, the patched worktree, PowerShell):

1. `mkdir C:\oldgit; Set-Content C:\oldgit\git.cmd '@echo git version 2.31.8'`
2. `$env:PATH = "C:\oldgit;" + $env:PATH; cd <worktree>\template; $env:PYTHONPATH = "src"`
3. `python -c "from pathlib import Path; from pdca_harness import leaves; print(leaves._publisher_git_refusal(None, Path('.')))"`
   Expect: `C:\oldgit\git.cmd reports 'git version 2.31.8'. A git before 2.32 ignores …`
4. Restore PATH (a new shell) and run step 3 again with Git for Windows first. Expect
   `None`, meaning `…\Git\cmd\git.exe` was found and accepted.
5. End to end: in a disposable instance, put `C:\oldgit` first on PATH and run
   `pdca publish <id>` on an accepted bundle with no texts. Expect the one "not started"
   line naming `C:\oldgit\git.cmd`, no publisher session, and publish stopping with the
   texts missing.

## For the human at sign-off

- **A real git older than 2.32 (C4 item), not run by me.** In a disposable container
  with Debian 11's git 2.30.2 and Python 3.11, for example `python:3.11-bullseye`
  (needs a pull):
  - `docker run --rm -v "<worktree>/template:/t:ro" -w /t python:3.11-bullseye sh -c 'git --version; PYTHONPATH=src python3 -c "from pathlib import Path; from pdca_harness import leaves; print(leaves._publisher_git_refusal(None, Path(\".\")))"'`
    Expect `git version 2.30.2`, then `/usr/bin/git reports 'git version 2.30.2'. A git
    before 2.32 ignores …`.
  - Why the refusal is needed: `docker run --rm python:3.11-bullseye sh -c 'git config --global credential.helper store; : > /tmp/empty; GIT_CONFIG_GLOBAL=/tmp/empty git config --get credential.helper'`
    prints `store` on 2.30, because the global config is still read. On 2.32 or newer it
    prints nothing.
- **Draft PR against a live forge (C4 item).** The reviewer's live sign-off check covers
  this. In a disposable instance with a private test remote and a file-backed model
  login, run `pdca publish <id>`. In the publisher REPL, `gh auth status` should say not
  logged in, and `git -C <checkout> log -1` should work. Write the two texts, run
  `/handoff issue_<id>`, and check that the driver opens the draft PR afterwards.
- **Residual 7** (`safe.directory` is lost under the empty global/system config) is a
  NEEDS-HUMAN accept the brief names. It has no test cell because it needs a second uid.
  Documented at `docs/03-plan.md:573-578`.
- **Residual 5** (a model CLI that keeps its login in the Secret Service keyring can't log
  in inside the publisher) was accepted on 2026-11-11 per the brief, and is documented.
- **Not modelled:** cmd's current-directory-first rule (see "Ruled out"). Also, under
  WSL a leaf that types `git.exe` or `gh.exe` runs Windows programs, which read the
  Windows config and Credential Manager and don't see this scrub. That fits residual 1
  ("On … Windows, `gh` keeps its login in … the Credential Manager, which this doesn't
  cut off at all") and needs a deliberate step by the model.
- **The vendor-shell limit** is unchanged: the check can't see a PATH the leaf's own CLI
  rebuilds for its shell. Stated in the docstring and docs.
- **The deferred findings** in `deferred-findings.json` are untouched; they are yours.
- **A file I left outside my folders, by mistake:** `/tmp/pdca-931-c4.log`, the output
  of my first C4 run. I wasn't allowed to delete it. It holds the test run's output: test
  names, assertion messages, and the fixture values such as `forge-sekret-*`. No real
  credential. The runners themselves also made their usual temp dirs (`render_site`'s
  `/tmp/tmp.*`, the codex cells' `pdca-guard-*` gh-shim dirs, which `guard.py:43-44`
  leaves to the OS tmp reaper).

## Carried from iteration 3 unchanged (for orientation)

- `_inherited_env(drop)` (`leaves.py:583-586`) and `_leaf_env(env, drop)` (`:589-596`).
  `_invoke` takes `drop_env=` (`:612`, documented at `:647-651`) and builds the spawn's
  environment with `_leaf_env` (`:667`). A drop set takes effect even with an empty or
  `None` overlay, which covers cell (i).
- `_PUBLISHER_DROP_NAMES` (`:5340-5342`), `_PUBLISHER_DROP_PREFIXES` (`:5350-5351`),
  `_PUBLISHER_MIN_GIT` (`:5356`), `_GIT_VERSION_LINE` (`:5362-5363`),
  `_publisher_drop_keys` (`:5368-5380`), `_publisher_scrub_env` (`:5383-5425`,
  `GIT_ALLOW_PROTOCOL=""` at `:5424`).
- `run_publish` (`:5515-5557`): the check runs inside the handoff session with the leaf's
  final environment (`_leaf_env(merged, drop)`, `:5544`), then the spawn
  `_invoke(..., env=merged, drop_env=drop)` (`:5553-5555`). The grant stays
  `_bundle_grant([d], cfg, profile)`.
- The Leaf 5 header comment (`:5320-5335`), with residual 6 the right way round: "no
  transport" does **not** protect the checkout from planted config (#933).
- The prompt (`:5596-5598`) and wrapper body (`publisher.md.jinja:66-68`).
- Docs 03 paragraph (`docs/03-plan.md:496-580`): the rule, the exact lists, and residuals
  1–7. This iteration rewrote only the old-git bullet's lookup sentences (`:528-535`)
  and re-wrapped the rest of that bullet (`:535-543`), where the one wording change is
  "It is asked its version there" becoming "Each git is asked its version from the
  instance root".
- `PDCA_TARGET`: the peer `_run_review_sandboxed` sets it in its overlay (`:3952` before
  the patch). This child only drops an inherited one and sets nothing. Cell (a) asserts it
  is absent.
