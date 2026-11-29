# Build notes — issue 897 / publisher-spawn-holds-no-host-credential

Builder rationale for the human at sign-off. Withheld from the reviewer.

## Base

- Edited in `$PDCA_WORKTREE` = `/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`, detached at
  `a36826c` ("pdca-integrate: issue_864"). That is the bundle's recorded stack base
  (`stack-base` = `pdca-integration/main-r940f92e39f76`, `stack-base-tip` = `a36826c`):
  `43b112c` (the brief's `origin/main`) plus the #864 fold, which touches `cli.py:719`,
  `flow.py`, `merge.py` and one test, none of them a line this patch changes.
- `patch.diff` is `git diff` against `a36826c`. Checked it also applies cleanly to `43b112c`
  (`git apply --cached --check` against a throwaway index of `43b112c`).
- Every `leaves.py` / `publish.py` / `sweep.py` / `worktree.py` line cited as "base" below
  is the same on `43b112c` and `a36826c`. "New" line numbers are in the patched tree.

## What the patch does, and where

### `template/src/pdca_harness/publish.py` — #915's two hunks, byte for byte

- Applied `sources/pr915-publish-hunks.diff` with `git apply`, then compared `git diff` of
  `publish.py` with that file: identical, blob `403ee12..e2148a9`, the same index line as
  #915's.
- `publish.publish` now calls `_checkout_base` (new `publish.py:262-263`, replacing base
  `publish.py:261-265`). Behaviour is the same: base `cut_from_tip = wave_stacked and
  bool(wave_tip)` with `wave_stacked = cfg.wave_mode != "merge" and bool(wave_base)` is
  exactly `_checkout_base`'s first branch (new `publish.py:772-773`), and its fallback
  uses `cfg.base_remote`, which base `publish.py:249` copied into `base_remote`.
- New `cut_base` (new `publish.py:777-796`). `_publish_stacked` is untouched.
- Cost accepted at Plan: the copied docstring and comment name `integrate.same_wave_clash`
  / #782, which are not on `main` until #915 or #925 lands.

### `template/src/pdca_harness/leaves.py`

- `_invoke` can drop named keys: new `_inherited_env` (new `leaves.py:583-586`), new
  `drop_env` parameter (new `:602`, documented `:637-640`), and
  `run_env = {**_inherited_env(drop_env), **(env or {})} if env or drop_env else None`
  (new `:657`, replacing base `:644`, which could only add). With no `drop_env` the result
  is the same as before for every caller: `env` set gives `{**os.environ, **env}`, `env`
  empty or None gives `None`. Only `run_publish` passes `drop_env`.
- The forge/git rule (new `:4630-4641`): `_PUBLISHER_DROP_NAMES` (the SSH agent's four
  names, the two D-Bus starter names, `PDCA_TARGET`, `PDCA_WORKTREE`) and
  `_PUBLISHER_DROP_PREFIXES` (`GIT_ GH_ GITHUB_ GITLAB_ GLAB_ BITBUCKET_ GITEA_ FORGEJO_`),
  both carried from v5. `_publisher_drop_keys()` (new `:4657-4669`) is now exactly "name in
  the set, or starts with a prefix". v5's `_CREDENTIAL_NAME` regex, its `profile` parameter
  and `families.auth_prefixes` are gone; `families.py`, `template/pdca.toml.jinja` and docs
  09 are not touched.
- `_publisher_scrub_env` (new `:4672-4708`), carried from v5: `GH_CONFIG_DIR` /
  `GLAB_CONFIG_DIR` empty dirs, `GIT_CONFIG_GLOBAL` / `GIT_CONFIG_SYSTEM` one empty file,
  `GIT_CONFIG_COUNT=0`, `GIT_SSH_COMMAND=false`, `GIT_ASKPASS=false`,
  `GIT_TERMINAL_PROMPT=0`, `GIT_ALLOW_PROTOCOL=none`, `DBUS_SESSION_BUS_ADDRESS` = a
  socket path that does not exist.
- `_publisher_copy` (new `:4711-4818`), v5's with two changes:
  - the base is `publish.cut_base(cfg, d)`'s ref (new `:4770-4775`); `None` raises inside
    the `try`, so it fails closed through the same stderr note and cleanup as a ref that
    does not resolve or a patch that does not apply. No fallback to the real checkout.
  - the shallow-primary fix (new `:4789-4793`): after the clone, if the resolved commit
    is not in it, fetch that one commit by hash from the primary's path with
    `--no-tags --update-shallow`. Why v5 built no copy for a shallow primary: `git clone`
    of a shallow repository ignores `--local` and clones over the transport, which
    carries `refs/heads/*` but not a `refs/remotes/origin/main` that moved past them, so
    `checkout --detach <sha>` failed. Reproduced by hand before writing the fix
    (`git clone --depth 1`, upstream commits, primary fetches: the clone lacks
    `origin/main`'s commit; the fetch by hash brings it in).
  - Why `--update-shallow`: without it, when the fetched history ends at a shallow
    boundary the clone does not know yet, git exits 0 with "rejected ... because shallow
    roots are not allowed to be updated" and leaves a copy whose `git log` dies with
    "Failed to traverse parents" (reproduced). With it, the copy is grafted where the
    primary is. Nothing deepens the primary, and the copy can never be deeper than the
    primary, since the primary is its only source.
  - Fetching a commit that is no branch tip works because git's default protocol v2 lets
    upload-pack serve any object (checked with a non-tip commit). The fetch runs under the
    scrubbed env with `GIT_ALLOW_PROTOCOL=file`, the same env as the clone.
  - Identity pinned as `_reviewer_repo` pins it (base `leaves.py:2876-2880`):
    `user.name`, `user.email`, `commit.gpgsign=false`, named `pdca-publisher`.
- `_publisher_git_refusal` / `_PUBLISHER_MIN_GIT` (new `:4646`, `:4821-4842`): from v5.
- `PUBLISH_COPY_INFIX` / `PUBLISH_COPY_MARKER` (new `:4653-4654`): from v5.
- `run_publish` (new `:4845-4892`, replacing base `:4600-4620`): v5's hunk. The shim
  composition of base `:4606-4607` is unchanged; the old-git refusal comes next; then,
  inside `handoff.session` and a `TemporaryDirectory`, the scrub, the drop list, the copy
  (built under the leaf's own scrubbed env), `PDCA_TARGET` set to the copy as
  `_run_review_sandboxed` sets it (base `:3326`), the grant through `_grant_argv`
  (base `:1305`) for the copy only, and `rmtree(copy.parent)` in a `finally`.
  `_publisher_drop_keys()` no longer takes `profile`.
- `_publish_prompt` (new `:4895-4947`): v5's wording. Cites `$PDCA_TARGET` and the copy's
  path, says the HEAD is the base AS LAST FETCHED with the patch UNCOMMITTED on top, and
  that `gh` is not authenticated and git has no credential, no remote and no transport.
  Replaces base `:4659-4660`.
- Comment and docstring of `_bundle_grant` (base `:1229-1233`, `:1321-1322`) no longer list
  publish, which now goes through `_grant_argv` directly.

### `template/src/pdca_harness/sweep.py`

- `_publisher_copies` (new `sweep.py:97-131`) and its call in `sweep()` (new `:277-292`),
  from v5: a marked holder whose pid is dead goes; a live pid is left and counted; no
  marker and not empty, a symlink, or a name without a pid is "not ours"; an empty holder
  with a dead pid goes. Uses `worktree._pid_alive` (base `worktree.py:457`).
  `import leaves` at module level (new `:41`): checked that `sweep` then `leaves`, and
  `leaves` then `sweep`, both import cleanly (sweep already pulled leaves in through
  `integrate` → `publish` → `leaves`).

### Text

- `template/src/pdca_harness/cli.py:374-376` — the `sweep` help line (v5).
- `template/agents/publisher.md.jinja` — the BODY lines base `:65-66` and the Boundaries
  paragraph (v5's hunk). The frontmatter wrapper `.claude/agents/publisher.md.jinja` is
  untouched.
- `docs/03-plan.md` — the publisher paragraph after the STOP discipline quote (base `:488`),
  rewritten for the narrowed scope: the drop lists exactly as in the code, the scrub keys,
  the copy, and the five residuals of the brief's threat grade, numbered as the brief
  numbers them. v5's credential-name, `auth_env` and cloud-route text is gone.
- `docs/07-crosscutting.md`, `docs/08-command-reference.md` — the sweep's new sibling kind,
  v5's hunks. One change: docs 07 now links `03-plan.md#stop-discipline` instead of
  `03-plan.md`.

## The test (`template/tests/test_leaf_workspace_admission.py`)

One cell per success criterion, all on a real spawn through `leaves.run_publish` with a
command-mode publisher whose argv is a shell script (`_LEAF_SCRIPT`, test `:161-227`). The
script dumps its environment as JSON (exact bytes, via this interpreter), then runs
`git -C "$PDCA_TARGET"` `remote`, `log --oneline -3`, `diff --stat`, `gh auth token`,
`gh auth status`, a push into the primary's path, and `git ls-remote` over every transport,
recording each exit code.

| Criterion | Cell |
|---|---|
| (a) forge/git keys removed, not blanked | `test_real_spawn_holds_none_of_the_forge_or_git_keys_it_inherits` (`:1229`) |
| (b) the scrub's own keys | `test_real_spawn_points_gh_glab_and_git_at_nothing` (`:1244`) |
| (c) model-provider keys and HOME untouched | `test_real_spawn_keeps_every_model_provider_key_and_home_byte_for_byte` (`:1253`) |
| (d) no gh login: hosts.yml / keyring | `test_real_spawn_gh_finds_no_login_in_the_operators_hosts_yml` (`:1283`), `..._in_the_os_keyring_either` (`:1319`) |
| (e) no transport: path push / netrc | `test_real_spawn_cannot_push_into_the_real_checkout_by_its_path` (`:1384`), `test_real_spawn_git_cannot_log_in_from_a_netrc_under_the_home_it_keeps` (`:1410`) |
| (f) the copy | `test_real_spawn_is_grounded_on_a_no_remote_copy` (`:1452`), plus diff-stat (`:1474`), Ctrl-C (`:1663`, `:1697`) |
| (g) shallow primary | `test_real_spawn_of_a_shallow_primary_is_grounded_at_the_resolved_commit` (`:1516`) |
| (h) the driver still publishes | `test_the_driver_still_pushes_and_opens_the_pr_after_a_scrubbed_leaf` (`:1544`) |
| (i) the other five unchanged | `test_the_other_five_spawns_are_unchanged_and_drop_nothing` (`:1054`) |

Also carried from v5: the base-ref cells (`:820-919`, one per `cut_base` branch), the
fail-closed cells (`:921-956`, plus a new one for `cut_base` returning None, `:944`), the
empty-patch / no-checkout / generic-family cells, the old-git cell (`:990`), the sweep
cells (`:1718`, `:1798`), the codex shim cell (`:1366`) and the `/handoff` cell (`:1619`).
New beside them: `cut_base` None (`:944`) and "no git on PATH, the leaf still starts"
(`:1031`). Deleted from v5: the per-family `auth_env`, cloud-route, override and real
`claude` / `codex` login cells.

Re-pointed and rewritten as the brief asks: `test_publish_admits_the_bundles_own_checkout`
(base test `:203-211`) is now `test_publish_admits_a_no_remote_copy_never_the_checkout`
(`:756`); `test_no_spawn_admits_a_directory_nobody_named` (base `:387-401`, new `:2038`)
allows the publisher "nothing, or one `<primary>.pdca-publish-*` copy" and the other five
`{target, other}`; module docstring (i) (base `:26-27`) rewritten; `_drive_all_six` still
counts six spawns; `_checkout` (base `:100-104`) now has two commits on `main` and
`origin/main`; `_bundle` (base `:127-134`) can carry a patch that applies.

Imports only existing API (`handoff, leaves, publish, sweep, worktree`). No test names a
symbol this patch adds, so the red leg imports and fails on assertions.

Two choices in the test worth knowing:

- `gh` is only asked on Linux (`_GH_PROBES`, test `:153`). On macOS `gh` reads its login
  from the Keychain, which the scrub does not cut (residual 1), so asking there would read
  a developer's real login. The two `gh` cells skip off Linux; on the gate host they run.
  The driver-publishes cell turns the probe on everywhere, since its `gh` is a stand-in.
- Every real spawn gets a fixture `HOME` and `XDG_CONFIG_HOME`, so even the unfixed leaf
  (the red leg) never reads the gitconfig, netrc or gh login of whoever runs the suite.
  The session bus in every parent env is a dead path for the same reason.

## Runs

All through the project's runners (`engine/scripts/run-verify.sh` with `PDCA_BUNDLE` /
`PDCA_WORKTREE`, `engine/scripts/run-suite.sh`, `engine/scripts/run-docs-check.sh`), or
the documented `cd template && PYTHONPATH=src python3 -m unittest …`, each under `timeout`.

- Module, fix applied: 56 tests OK, 0 skipped, ~7 s.
- Module under the render suite's bare env (`env -i PYTHONPATH=src PATH=/usr/bin:/bin`,
  what `tests/test_render_and_run.py:79-86` gives the rendered project): 56 OK.
- C4, final patch (`run-verify.sh`): green `Ran 56 tests … OK`; red `Ran 56 tests …
  FAILED (failures=61)`; `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  The worktree was restored to exactly `patch.diff` afterwards.
- T3 (`run-suite.sh`): root suite `Ran 52 tests … OK` (render + run the rendered project's
  own suite, and `copier update` compat); driver suite `Ran 2994 tests … OK (skipped=2)`,
  neither skip in this module. `tests/test_publish_slice.py` is inside that run, green.
- T2 docs (`run-docs-check.sh`): `lint_docs: OK`, `render_site: link audit OK`. CI's
  `.github/docs-check/docs_links.py`: 631 links, 0 broken; `adr_index.py`: 0 problems.
- Formatter / hooks: the target configures none (no pre-commit config, no
  `core.hooksPath`, no ruff/flake8/black settings). Its commit rule is the DCO sign-off,
  which `publish` adds (`git commit -s`). Line lengths match the files' existing style.

## Ruled out, with costs

- **`git init` + `git fetch <primary> <sha>` instead of `git clone`.** It would handle
  shallow and full primaries the same way, with no presence check. Measured on this
  target (1,046 commits, 8.8 MB `.git`): 542 ms and a fresh 5.7 MB pack per publish,
  against 296 ms and hardlinks for the clone. It grows with history. The presence check it
  saves costs one `rev-parse`, 15 ms. Kept the clone and fetch only when the commit is
  missing.
- **Always fetching the commit after the clone.** One `upload-pack` spawn per publish for a
  full primary that already has the commit. Rejected for the 15 ms check above.
- **`--depth 1` on the shallow fetch.** Would graft at the commit itself and drop the
  history the primary does have, against criterion (f)'s "as deep as the primary holds
  it". `--update-shallow` keeps it.
- **Making `_publisher_copy` a context manager** so creation and removal live in one
  `finally`. It closes a window of a few bytecodes between `_publisher_copy` returning and
  `copy = …` in `run_publish` where a Ctrl-C would leave the holder (the sweep still gets
  it once the driver exits, since it is marked). Roughly +8 / −6 lines in `leaves.py`.
  Not done: the brief says to keep v5's `_publisher_copy` and `run_publish` hunks, and
  the window is covered by the sweep. Worth a follow-up if a reviewer asks.
- **Unsetting `DBUS_SESSION_BUS_ADDRESS` instead of pointing it at a dead socket.** gh's
  D-Bus library then finds `/run/user/<uid>/bus` by itself and reaches the real keyring.
  v5's finding; kept the dead socket.

## Refuting my own test

- **(a) Genuine red? Yes.** `run-verify.sh` reverts only the production hunks and keeps the
  test. Final run: green 56 OK; red `FAILED (failures=61)` (subtests counted), 39 of 56
  test methods red, no `ERROR`, so every red is an assertion, not an import or setup
  failure. I read each red message (from the first run, 38 methods; the 39th is the
  no-git cell, red because the unfixed publisher is granted the real checkout):
  `GH_TOKEN reached the leaf (removed, not blanked)` (a, h),
  `GH_CONFIG_DIR names no directory` (b), `gh in the leaf read the login from
  hosts.yml` / `from the OS keyring` (d), `path-push: the leaf pushed into the real
  checkout` and the HTTP server receiving `Basic …` (e), the leaf's `PDCA_TARGET` being the
  real checkout (f), `a shallow primary got no copy at all` (g), `KeyboardInterrupt not
  raised` (no clone without the fix), `the leaf was handed no copy` (sweep). Green in the
  red leg, by design: cell (c) and cell (i), which guard against a regression (the brief
  expects (c) green both ways), the stub-publisher cell, and the 14 untouched pre-existing
  tests.
- **(b) Production path? Yes.** Every cell calls `leaves.run_publish` (or `publish.publish`
  for (h), or `sweep.sweep`), which reaches the real `_invoke` (`leaves._invoke` is
  restored to the original before each real spawn) and spawns a real process. The only
  stand-ins are the leaf itself (a shell script, which is the point: it reports what its
  process holds), the `gh` host in (h) (records calls; the push goes to a real bare repo),
  and the Secret Service in (d) (a fake bus, so no real keyring is touched). The fixtures
  for those are proven before use.
- **(c) Fixture includes the fault? Yes.** The parent env exports every key criterion (a)
  lists, with `forge-sekret` values. Each security cell first proves its fixture can do
  the forbidden thing without the scrub: `gh auth token` outside the leaf prints the
  `hosts.yml` token and the fake keyring's token (with the operator's config and with an
  empty one); the HTTP server sees a `Basic` login from the `.netrc` when git runs with no
  config; the leaf's own control push with `GIT_ALLOW_PROTOCOL=file` reaches the primary
  (exit 0). The push cell runs without an inherited `GIT_DIR`, so the unfixed leaf really
  pushes (its red is "the leaf pushed into the real checkout", not a git error). The
  shallow cell checks the primary is shallow and `origin/main` is past `main` before it
  runs. The sweep cells kill a real driver process.

## For the human at sign-off

- **Tracker body of #897** still states the old v2 criterion. The brief makes updating it
  your task at sign-off. There is no build-notes marker that routes a non-dependency item
  to §6, so it is listed here; no leaf edits the tracker.
- **The brief's `Test file` field names more than the test.** The driver's
  `brief.test_files()` (instance `src/pdca_harness/brief.py:181-193`) reads three paths
  from it: `template/tests/test_leaf_workspace_admission.py`, `sources/v5-patch.diff` and
  `publish.cut_base`. On an iterate, the driver moves every one of those that exists in
  the bundle into `iteration-v<N>/` (instance `src/pdca_harness/driver.py:465-476`), so
  `sources/v5-patch.diff` would leave `sources/` and the next brief's citation of it would
  point at nothing. Nothing is deleted. Worth rewording the field before any iterate.
- **Nothing the brief depends on is missing.** `gh` 2.103.3, git 2.53.0 and Linux are
  present on this host, so this build declares no missing dependency.
- **#915 byte identity** holds (see `publish.py` above). If #915 changes before this
  merges, the two `publish.py` hunks need re-syncing, as the brief records.
