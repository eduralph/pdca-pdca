# Build notes — issue 931, iteration 2 (publisher spawn drops forge/git credentials)

**Base.** The lane worktree sits at `f4df6fb` (the stack base
`pdca-integration/main-r940f92e39f76`, per `stack-base` / `stack-base-tip`), which has the
brief's `43b112c` as an ancestor. Line numbers below are on `f4df6fb` + this patch unless
marked. Where the brief cites `43b112c`, the same spots are:

| brief (`43b112c`) | `f4df6fb` before the patch | after the patch |
|---|---|---|
| `_invoke` env line `leaves.py:644` | `leaves.py:644` | `leaves.py:658` |
| `run_publish` `leaves.py:4600-4621` (`env=merged or None` at `:4617`) | `leaves.py:5301-5321` (`:5318`) | `leaves.py:5445-5483` |
| `_publish_prompt` citation line `leaves.py:4659-4660` | `leaves.py:5360-5361` | `leaves.py:5522-5525` |
| wrapper body `agents/publisher.md.jinja:65-66` | same | `template/agents/publisher.md.jinja:66-68` |
| peer `_run_review_sandboxed` `leaves.py:3326` | `leaves.py:3915`, `PDCA_TARGET` set in its overlay at `:3952` | unchanged |

I started from the iteration-1 patch (which itself was the scrub half of
`results/issue_897/iteration-v6/patch.diff`, minus every copy / `publish.py` / `sweep.py` /
`cli.py` / admission-rewrite hunk). It applied cleanly to `f4df6fb`. This iteration changes
only what the carry-forward asked for.

## What this iteration changes (the carry-forward's two findings)

### C5 — the old-git check now asks the git the leaf would actually run

The reviewer found two holes in `_publisher_git_refusal` (iteration-1 `leaves.py:5411`,
`:5415`):

1. **Relative PATH.** It called `shutil.which("git", path=PATH)`, which reads a relative
   or empty PATH entry against the *driver's* current directory. The leaf starts in
   `cfg.root`, so it can find a different git there. With `PATH=bin` the check found no
   git and let the leaf start, while the leaf itself would run `cfg.root/bin/git`.
2. **Failed `--version`.** It only parsed stdout, so a `git --version` that exited 1 but
   printed `git version 2.53.0` passed.

The fix (`template/src/pdca_harness/leaves.py:5410-5442`):

- The function now takes the environment the leaf starts with and the directory it starts
  in: `_publisher_git_refusal(env, cwd)`.
- `:5423` builds the search path from `os.get_exec_path(env)` (the same list CPython's
  subprocess uses to start the leaf; with no PATH it falls back to `os.defpath`). Each
  entry is joined onto `cwd`, so a relative entry becomes `cfg.root/<entry>`, an empty
  entry becomes `cfg.root`, and an absolute entry stays as it is. `shutil.which` then
  finds the first git on that list.
- `:5428-5429` asks that git for its version with `cwd=cwd` and `env=env`. This matters
  for version-manager shims (asdf, mise). They pick the git by the directory they run in
  and read their own variables, which the leaf keeps.
- `:5434` accepts only `returncode == 0` **and** a parsed version of 2.32 or newer.
  Anything else is refused: an old version, an unreadable one, a non-zero exit, or a git
  that can't be run (OSError, or a timeout after 60 s). `errors="replace"` (`:5429`)
  means git output that isn't valid UTF-8 can't raise out of `run_publish`.
- `run_publish` (`:5453-5459`) computes the drop set once. It builds the leaf's
  environment for the check as `{**_inherited_env(drop), **(env or {})}`: the same drop
  plus the same codex shim PATH the spawn gets. It names the start directory once
  (`workdir = cfg.root`, `:5454`) and passes it to both the check and `_invoke` (`:5479`),
  so the two can't drift apart.

The stderr line (`:5461-5464`) still names the git found and tells the human how to
write the two texts by hand. The reason text now says which case it hit: "reports
'git version 2.31.8'", "--version failed (exit 1)", or "could not be asked its version
(…)".

### T5 — an empty protocol allow-list; arbitrary protocol names covered

`GIT_ALLOW_PROTOCOL=none` is a list holding one name, `none`. Git reads the list as
protocol names, so `git ls-remote none::x` (or `remote.<r>.vcs=none`) got past the check
and git looked for a helper `git-remote-none`. I confirmed this on git 2.53 before
changing anything:

```
GIT_ALLOW_PROTOCOL=none  none::x            -> git: 'remote-none' is not a git command … remote helper 'none' aborted session
GIT_ALLOW_PROTOCOL=''    none::x            -> fatal: transport 'none' not allowed
GIT_ALLOW_PROTOCOL=''    pdca-made-up::x    -> fatal: transport 'pdca-made-up' not allowed
GIT_ALLOW_PROTOCOL=''    ext::sh -c true    -> fatal: transport 'ext' not allowed
GIT_ALLOW_PROTOCOL=''    codecommit::…      -> fatal: transport 'codecommit' not allowed
GIT_ALLOW_PROTOCOL=''    foo://127.0.0.1:9  -> fatal: transport 'foo' not allowed
GIT_ALLOW_PROTOCOL=''    remote.x.vcs=none  -> fatal: transport 'none' not allowed
GIT_ALLOW_PROTOCOL=''    ::x                -> git: 'remote-' is not a git command
```

The value is now `""` (`leaves.py:5406`). Git treats a set-but-empty variable as "an
allow-list is in force" (`getenv` returns non-NULL; the same code since 2.6.1), so every
protocol is refused by name: the built-in transports, `ext`, and any remote helper,
whether reached by `<name>::`, an unknown URL scheme, or `remote.<name>.vcs`.

**One gap stays, stated in the code comment (`:5392-5405`) and docs (`docs/03-plan.md:519-525`).**
Git splits the variable on `:`, and an empty string splits into one empty name, so the
empty name is "allowed". `::<address>` or `remote.<r>.vcs=` (empty) makes git look for a
program called `git-remote-` (last row above). Git ships no such program; this host's
exec path has `git-remote-{ext,fd,ftp,ftps,http,https}` and `git-remote` (the `remote`
builtin), none named `git-remote-`. To use that name the leaf would have to write the
program itself. That is its own code, which git starts with the leaf's own environment
and hands no credential, so it is no more than the leaf can already do with Bash. No
setting of this variable refuses every name: the list always has at least one entry, and
`remote.<r>.vcs` can be set to match it.

`ext::true` is a probe on purpose: `ext` runs a command as the transport. Without the
scrub, git's own default (`protocol.ext.allow=never`) refuses it as well, unless the
operator's config allows it. So this probe guards against a regression; the red comes
from the other probes.

## Carried from iteration 1 unchanged (for orientation)

- `_inherited_env(drop)` (`leaves.py:583-586`). `_invoke` takes `drop_env=` (`:602`,
  documented at `:637-641`) and builds the child env as
  `{**_inherited_env(drop_env), **(env or {})}` whenever there is an overlay **or** a drop
  set (`:658`). That covers criterion (i): the handoff-`{}` path used to fall through
  `if env else None` and hand over the whole `os.environ`. With neither an overlay nor a
  drop set it is still `None`, so the other five leaves spawn exactly as before.
- `_PUBLISHER_DROP_NAMES` (`:5331-5333`), `_PUBLISHER_DROP_PREFIXES` (`:5341-5342`),
  `_PUBLISHER_MIN_GIT` (`:5347`), `_publisher_drop_keys` (`:5350-5362`), and
  `_publisher_scrub_env` (`:5365-5407`).
- The Leaf 5 header comment (`:5315-5325`) with residual 6 worded the right way round:
  "no transport" does **not** protect the checkout from planted config (#933).
- The prompt (`:5523-5524`) and wrapper body (`publisher.md.jinja:66-68`): `gh` is not
  authenticated, and git has no credential and no transport. The citation line is
  otherwise unchanged.
- Docs 03 paragraph (`docs/03-plan.md:496-570`): the rule, the exact lists, and
  residuals 1–7. This iteration rewrote only the transport bullet (`:519-525`) and the
  old-git bullet (`:526-533`).
- `PDCA_TARGET`: the peer `_run_review_sandboxed` sets it in its overlay (`:3952`). This
  child only drops an inherited one (it's in `_PUBLISHER_DROP_NAMES`) and sets nothing.
  Cell (a) asserts it is absent.

## What I ruled out

- **`GIT_ALLOW_PROTOCOL="/"`** (same one-line diff). It closes even the empty name: `::x`
  gives "transport '' not allowed". The one listed name, `/`, can only come from
  `remote.<r>.vcs=/`, and then git runs `git-remote-/`, a path ending in `/` that can never
  be a file. I tested it on git 2.53. I chose not to use it, as a judgment call rather
  than on cost: it is an odd idiom that a later reader would likely "fix" back. The
  reviewer asked for the empty list, and the extra name it closes leads only to code the
  leaf would have to write itself. **Flag for the human:** if you want the empty name
  closed as well, this is the one-line swap (plus the comment and docs sentence).
- **Refusing to start whenever the leaf's PATH has a relative or empty entry.** About 3
  lines in `_publisher_git_refusal`:
  `if any(not os.path.isabs(p) for p in os.get_exec_path(env)): return "…"`. I didn't do
  it because it would refuse hosts whose git is new just because `.` is on PATH, and the
  brief doesn't ask for that. The check now reads relative entries from the directory
  the leaf starts in, which is what the leaf and its first shell use. A leaf that later
  `cd`s somewhere to pick up another git is making a deliberate re-point (residual 3's
  class).
- **Letting exec do the search** (`subprocess.run(["git", "--version"], cwd=cwd, env=env)`).
  CPython changes directory first and then searches PATH, so it would run the same git.
  But it can't tell me *which* git it ran, and criterion (f) wants the stderr line to name
  it. So I resolve the path myself and run that exact path.
- **Passing only PATH to the probe (as iteration 1 did).** A version-manager shim reads
  its own variables (`ASDF_*`, `MISE_*`), which the leaf keeps. Asking with the leaf's
  environment gives the answer the leaf would get. The probe environment is the leaf's
  minus the handoff and scrub keys, and `git --version` reads none of those.
- **Side effect, stated:** with a relative or empty PATH entry, the driver now runs the
  `git` it finds under `cfg.root` (iteration 1 ran whatever it found under the driver's
  own cwd). That file is exactly what the leaf would run next. Any `git` the driver starts
  with such a PATH already depends on its cwd (publish runs `git` with `cwd=` the
  checkout), so this adds no new kind of exposure.

## Test

`template/tests/test_leaf_workspace_admission.py` (appended; the first class and its tests
are unchanged). The real-spawn cells sit in `PublisherLeafEnvironment` (`:786`), which
never replaces `leaves._invoke`. Imports are existing API only. No assertion names a new
symbol.

Changed this iteration:

- `_TRANSPORTS` (`:460-483`) now holds git arguments rather than a URL. Six probes were
  added: `ext::true`, `none::nowhere`, `pdca-made-up-931::nowhere`,
  `pdca-made-up-931://127.0.0.1:9/…`, `remote.probe.vcs=none` and
  `remote.probe.vcs=pdca-made-up-931`. Each must print `transport '<name>' not allowed`
  (`_assert_scrub_in_force`, `:965-968`).
- `_LEAF_SCRIPT`: `probe()` (`:519-522`) takes git's arguments. The two `wc -c <`
  redirects (`:499`, `:501`) are wrapped in a subshell, so a leaf that has no scrub (the
  cell (h) leaves, and the red leg) no longer prints "cannot open" noise into the suite
  output.
- `_fake_git` (`:1142-1165`) takes an exit code, a target directory, and an optional
  answer that depends on the directory it is run from. `_driver_elsewhere` (`:1167-1174`)
  runs the driver from an empty directory. `_assert_not_started` (`:1176-1185`) checks
  that the leaf did not start and that the one stderr line names the git found, `2.32`,
  and both file names.
- `test_publisher_is_not_started_on_a_git_older_than_2_32` (`:1187`) gains the case
  ("git version 2.53.0", exit 1) → not started.
- New `test_publisher_git_check_asks_the_git_the_leaf_would_run` (`:1208`), run for both
  claude and codex. It covers four layouts: a relative entry alone (`PATH=rel-bin`), a
  relative entry first, an empty entry first, and a shim on an absolute dir that answers
  by directory. In each layout, an old git where the leaf would find it means not
  started, and a new git there means started (the positive control). The driver runs
  from an empty directory, so a check that read relative entries against the driver's cwd
  finds nothing there.

| criterion | test |
|---|---|
| (a) | `test_publisher_holds_none_of_the_forge_or_git_keys_it_inherits` (`:993`; claude, codex, generic interactive, generic headless) |
| (b) | `test_publisher_points_gh_glab_and_git_at_nothing` (`:1006`) — now incl. the arbitrary-name probes |
| (c) | `test_publisher_keeps_every_model_provider_key_and_home_byte_for_byte` (`:1015`; green on both legs, regression guard) |
| (d) | `test_publisher_gh_finds_no_login_in_the_operators_hosts_yml` (`:1024`), `test_publisher_gh_finds_no_login_in_the_os_keyring_either` (`:1050`, fake Secret Service bus `_FakeSessionBus` `:656`); each first proves `gh` outside the leaf logs in from the fixture; fail, never skip, without `gh` |
| (e) | `test_publisher_cannot_push_to_the_checkouts_origin_or_a_local_path` (`:1081`), `test_publisher_git_cannot_log_in_from_a_netrc_under_the_home_it_keeps` (`:1106`) |
| (f) | `test_publisher_is_not_started_on_a_git_older_than_2_32` (`:1187`), `test_publisher_git_check_asks_the_git_the_leaf_would_run` (`:1208`), `test_publish_stops_with_the_texts_missing_on_an_old_git` (`:1240`), `test_publisher_starts_with_no_git_on_path` (`:1255`) |
| (g) | `test_the_driver_still_pushes_and_opens_the_pr_after_a_scrubbed_leaf` (`:1263`); `tests/test_publish_slice.py` green in T3 |
| (h) | `test_the_other_five_leaves_still_inherit_the_parents_environment` (`:1312`; observable only) |
| (i) | `test_publisher_is_scrubbed_when_handoff_registration_fails` (`:1344`; forces the real `OSError` branch, `handoff.py:508-512`, by making `cfg.root` read-only, and checks the "could not register" line first) |

`test_publish_admits_the_bundles_own_checkout` (`:212`) and
`test_no_spawn_admits_a_directory_nobody_named` (`:396`) are untouched and green.

## Evidence (project runners)

- **Against iteration 1's production code** (iteration-1 patch applied, new test file in
  place; the documented `cd template && PYTHONPATH=src python3 -m unittest …` under
  `timeout`): the three changed or new test methods → `FAILED (failures=15)`. Every
  failure is one of the two findings. rc=1 with a good stdout was started (claude and
  codex). All four layouts started on an old git. The by-directory shim also refused a
  new git. `none::nowhere` reached git's helper lookup ("remote helper 'none' aborted
  session") in all three families. With this iteration's fix: `Ran 3 tests … OK`.
- **C4, `engine/scripts/run-verify.sh`** (with `PDCA_BUNDLE` / `PDCA_WORKTREE` set, run from
  the instance root): green leg `Ran 31 tests … OK`. Red leg (production hunks reverted,
  test kept) `Ran 31 tests … FAILED (failures=38)`. Result: `PDCA-EVIDENCE: C4 PASS — red
  without the fix, green with it`. No skips in the module.
- **T3, `engine/scripts/run-suite.sh`**: root suite `Ran 52 tests … OK`; driver suite
  `Ran 3000 tests … OK (skipped=2)`. The 2 skips are in other modules; this module's
  `-v` run lists none. `tests/test_publish_slice.py` runs inside that suite and is green.
- **T2, `engine/scripts/run-docs-check.sh`**: `lint_docs: OK`; `render_site: wrote 70
  page(s)`, link audit OK.
- **Commit-readiness:** the target has no pre-commit config, formatter or linter config,
  and its git hooks dir holds only samples. Its CI runs the docs checkers and the suites
  above, all green here. pyflakes and ruff are not installed. Both changed `.py` files
  byte-compile, and an AST scan finds no unused import. Added lines stay within the
  files' existing widths. `patch.diff` applies to `f4df6fb` (`git apply --check
  --cached`), and the worktree equals base + patch.
- **Filesystem slip:** I wrote one log outside the harness roots, `/tmp/pdca-931-c4.log`
  (the C4 run's output, so I could grep it). I did not delete it; cleanup is the
  harness's. All later runs piped output directly.

## Refuting my own test

- **(a) Genuine red? Yes.** The C4 red leg reverts `leaves.py` and keeps the test: 38
  subtests fail, each for the intended reason:
  - "GH_TOKEN reached the leaf (removed, not blanked)" (a, g, i, no-git);
  - `gh-config-isdir '1' != '0'` (b);
  - "gh in the leaf read the login from hosts.yml" and "…from the OS keyring" (d, after
    the outside-the-leaf fixture checks passed);
  - "origin-push: the leaf pushed", and the HTTP server received `Basic b3Bl…` from the
    leaf (e);
  - "the leaf was started on a git that reads ~/.gitconfig" ×20 (f).

  The stronger check for this iteration: against iteration 1's production code (the
  rejected approach), the new cells still go red (15 failures, listed above). So they
  bind *these* two fixes, not just the scrub in general. (c), (h) and the new git
  positive controls are green on both legs by design.
- **(b) Production path? Yes.** Every cell calls the real `leaves.run_publish` (or the
  real `publish.publish`, or the other leaves' real entry points). That reaches the real
  git check and the real `_invoke`, which starts a real subprocess. The only stand-ins
  are:
  - the leaf program itself (a recording shell script in place of claude/codex, which is
    the point);
  - the fake `git --version` wrappers, which exec the real git for every other call;
  - the recording `gh` in (g), which plays the forge host.

  The leaf's side of (d) runs the real `gh` 2.105.0, and the transport probes run the
  real git 2.53.0.
- **(c) Fixture includes the fault? Yes.**
  - For the git check, the old git sits exactly where the leaf would find it: under
    `cfg.root/rel-bin`, at `cfg.root` for the empty entry, or behind a shim that gives
    the old answer only from `cfg.root`. The driver runs from an empty directory, so the
    old wrong resolution sees no git there.
  - The failing-`--version` case prints a *supported* version, so only the exit code can
    refuse it.
  - The `none` probes use the exact name the old allow-list let through.
  - The rest is as in iteration 1. The parent exports every key (a) names; (d)'s fixtures
    first log the real `gh` in from outside; (e)'s pushes and `.netrc` login are first
    shown to work without the scrub; (i) forces the real handoff registration failure.

## For the human at sign-off

- **Residual 7** (`safe.directory` lost under the empty global/system config) is a stated
  NEEDS-HUMAN accept in the brief. It has no test cell (it needs a second uid).
  Documented at `docs/03-plan.md:563-568`.
- **Residual 5** (a model CLI that keeps its login in the Secret Service keyring can't log
  in inside the publisher) was accepted 2026-11-11 per the brief, and is documented.
- **The empty protocol name** (see T5 above) is the one name the empty allow-list lets
  through. It is stated in code and docs, and `"/"` is the one-line option if you want it
  closed too.
- **The deferred findings** in `deferred-findings.json` are untouched, as the carry-forward
  says they are yours. One is a scope call that bears on the lists: `GL_TOKEN`,
  `CI_JOB_TOKEN`, `ACTIONS_ID_TOKEN_REQUEST_TOKEN` and `ACTIONS_RUNTIME_TOKEN` (named in
  the reviewer sandbox's `_DENIED_ENV_VARS`) match neither publisher drop list. Either add
  them to the code and docs together, or name them under residual 4.
