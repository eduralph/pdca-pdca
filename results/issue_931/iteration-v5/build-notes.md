# Build notes — issue 931, round 5 (publisher spawn drops forge/git credentials)

**Base.** The lane worktree sits at `f4df6fb`, the stack base
`pdca-integration/main-r940f92e39f76` (bundle files `stack-base` / `stack-base-tip`). The
brief's `43b112c` is an ancestor of it. Line numbers below are on `f4df6fb` + this patch
unless marked. The patch also applies cleanly to `43b112c` (checked with
`git apply --cached --check` against a scratch index of that tree).

| brief (`43b112c`) | `f4df6fb` before the patch | after the patch |
|---|---|---|
| `_invoke` env line `leaves.py:644` | `leaves.py:644` | `leaves.py:667` (`_leaf_env`, `:589-596`) |
| `run_publish` `leaves.py:4600-4621` (`env=merged or None` at `:4617`) | `leaves.py:5301-5321` (`:5318`) | `leaves.py:5522-5564` (`:5560-5562`) |
| `_publish_prompt` citation line `leaves.py:4659-4660` | `leaves.py:5360-5361` | `leaves.py:5603-5605` |
| wrapper body `agents/publisher.md.jinja:65-66` | same | `template/agents/publisher.md.jinja:66-68` |
| peer `_run_review_sandboxed`, `PDCA_TARGET` at `leaves.py:3326` | `leaves.py:3952` | `leaves.py:3975`, unchanged |
| (not on `43b112c`) `_DENIED_ENV_VARS` | `leaves.py:3105-3114` (from #935, `f32078d`) | `leaves.py:3128-3137`, unchanged |

I started from the round-4 patch (`iteration-v4/patch.diff`). It applied cleanly to
`f4df6fb`. This round makes only the three changes the round-4 sign-off asked for. Everything
else is the round-4 code, unchanged (summary at the end).

## The three sign-off items and what I did

### 1. Windows: a docs residual, not a blocking dependency

The Linux test that drives the git lookup with a Windows `PATHEXT` is the evidence, as the
human decided. These notes declare no external dependency this time. The round-4 Windows
lookup is unchanged (`_publisher_gits`, `leaves.py:5433-5471`).

- New residual 8 in the docs 03 publisher paragraph (`docs/03-plan.md:582-588`), "No
  native Windows run". It names the two steps only Windows takes, which the gate host does
  not run: cmd's default extensions standing in when `PATHEXT` is unset
  (`leaves.py:5453-5454`) and dropping the POSIX lookup (`leaves.py:5456`). It also names
  Windows itself starting a `git.exe` / `git.cmd` (the `subprocess.run` at
  `leaves.py:5495`). A fault there could go either way: let an old git through, or stop
  the leaf over a git that is fine. The residual says both.
- One sentence at the end of the `_publisher_gits` docstring (`leaves.py:5449-5451`)
  points at that residual, so whoever edits the `os.name == "nt"` lines sees that no gate
  covers them.

### 2. `safe.directory` loss: accepted

Kept as residual 7 with the "run the publisher as the checkout's owner" workaround
(`docs/03-plan.md:576-581`), unchanged from round 4. No test cell. Nothing is left open
for it.

### 3. The four CI tokens

- Code: `GL_TOKEN`, `CI_JOB_TOKEN`, `ACTIONS_ID_TOKEN_REQUEST_TOKEN` and
  `ACTIONS_RUNTIME_TOKEN` added to `_PUBLISHER_DROP_NAMES` (`leaves.py:5343-5347`). The
  comment above it (`:5336-5342`) says what they are and that the reviewer's sandbox list
  `_DENIED_ENV_VARS` (`leaves.py:3128-3137`) names them too. None of the four matches a
  prefix in `_PUBLISHER_DROP_PREFIXES` (`:5355-5356`), so they had to be names.
- Docs: the same four in the docs 03 drop list, between the D-Bus starter's keys and
  `PDCA_TARGET` (`docs/03-plan.md:505-507`). The code's two lists and the docs list still
  match exactly: 8 prefixes, and 12 names (4 SSH, 2 D-Bus, 4 CI, 2 PDCA).
- Wording that the new names made wrong: residual 4 said a token "under a name without a
  forge prefix" still gets through. Some unprefixed names are now dropped, so it reads "a
  name the list above doesn't cover" (`docs/03-plan.md:561-564`). Same fix in the
  `_publisher_drop_keys` docstring, "a name in neither list" (`leaves.py:5379`).
- Test, cell (a):
  - the four tokens are in the parent's `_FORGE_ENV` with `forge-sekret-*` values
    (`test_leaf_workspace_admission.py:557-559`). `_REMOVED` is built from `_FORGE_ENV`
    (`:562`), so every cell that calls `_assert_holds_no_forge_key` now checks them: (a)
    for all four family/mode legs, both (d) cells, (g), (i) and the no-git-on-PATH cell;
  - `_assert_holds_no_forge_key` now reports every key that got through in one failure,
    by name only (`:936-938`). Before, it stopped at the first one. This is what makes the
    red below name all four tokens;
  - cell (a)'s docstring names the CI tokens (`:1001-1002`).

## Ruled out

- **`ACTIONS_` / `CI_` as prefixes.** This would also drop runner settings that are not
  credentials (`ACTIONS_ID_TOKEN_REQUEST_URL`, `CI_COMMIT_SHA`, `CI_PROJECT_DIR`, …). The
  brief's rule is to leave everything that isn't a forge/git credential exactly as the
  parent had it. Sign-off asked for these four names and nothing more.
- **Copying the rest of `_DENIED_ENV_VARS`** (`NPM_TOKEN`, `HF_TOKEN`, cloud and model
  keys, …). Those aren't forge or git credentials. Model-provider and cloud keys are kept
  on purpose (brief criterion (c), follow-up #929). The forge names on that list are now all
  covered: the `GH_*` / `GITHUB_*` / `GITLAB_*` ones by prefix, and the other four by
  name.
- **Leaving the four under residual 4 instead.** Sign-off chose to add them.

## Evidence (the project's own runners)

All run from the instance root with `PDCA_BUNDLE` / `PDCA_WORKTREE` set, under `timeout`,
on the final files.

- **C4, `engine/scripts/run-verify.sh`:** gate rc 0. Green leg: `Ran 33 tests … OK`. Red
  leg (production hunks reverted, test kept): `Ran 33 tests … FAILED (failures=63)`.
  Result: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Red-leg reasons,
  counted: 42 × "the leaf was started on a git that reads ~/.gitconfig"; 7 × the forge
  keys reached the leaf (a list starting `GH_TOKEN`, `GITHUB_TOKEN`, …); 3 × the driver
  never asked git its version; 3 × cell (b), "GH_CONFIG_DIR names no directory"; gh logged in
  from the fake keyring (2) and from `hosts.yml` (2); the pushes landed (2); the `.netrc`
  login was sent (1); the leaf was started on an old git under `publish.publish` (1).
  (My first C4 run piped its output through `head`, which cut it short, so I re-ran it in
  full, then once more to check the reasons above. The second and third runs gave the same
  counts. After every run the worktree equalled base + `patch.diff` byte for byte.)
- **The new names bind, run against round 4's code.** I reset `leaves.py` to base,
  applied only round 4's `leaves.py` hunks (everything this patch has except the four
  names), and ran this round's test module with the same command `run-verify.sh` uses.
  Result: `Ran 33 tests … FAILED (failures=11)`. All 11 are
  `Lists differ: ['GL_TOKEN', 'CI_JOB_TOKEN', 'ACTIONS_ID_TOKEN_REQUEST_TOKEN',
  'ACTIONS_RUNTIME_TOKEN'] != []`, "First list contains 4 additional elements": cell (a)
  for all 4 legs, (d) × 4, (g), (i), and no-git-on-PATH. Then I restored `leaves.py` from
  `patch.diff` and checked the worktree equals base + `patch.diff` (`git diff | cmp`).
- **T2, `engine/scripts/run-docs-check.sh`:** `lint_docs: OK`; `render_site: wrote 70
  page(s)`, `link audit OK`.
- **T3, `engine/scripts/run-suite.sh`:** root suite `Ran 52 tests … OK`; driver suite
  `Ran 3002 tests … OK (skipped=2)`. The 2 skips are in other modules: a `-v` run of this
  module shows 33 × `ok`, no skips. This module plus `tests/test_publish_slice.py`:
  `Ran 100 tests … OK`.
- **The memory bound still works with the dead session bus.** This host runs leaves under
  a 16G bound (`build.memory.jsonl`: `"bound": "16G"`), so a publisher is started through
  `systemd-run --user --scope`. I checked that the wrapper doesn't need the session bus
  the scrub points away: `DBUS_SESSION_BUS_ADDRESS=unix:path=<a path that doesn't exist>
  systemd-run --user --scope --quiet --collect --property MemoryMax=1G -- true` exits 0
  (systemd 259; it talks to the user manager over its private socket), and the command
  inside sees the scrubbed address. So the scrub doesn't stop a bounded publisher from
  starting.
- **Commit-ready.** The target has no pre-commit config, no formatter or linter config
  (`template/pyproject.toml.jinja` sets no line length), no `core.hooksPath` and only
  sample hooks. Its CI (`.github/workflows/`) has no lint step. `docs/03-plan.md` has no
  frontmatter, so `docs-immutability.yml` doesn't apply. `dco.yml` checks the publish
  commit's sign-off, which is publish's job. `git diff --check` is clean. Lines this round
  added are at most 93 columns. The longest added line in the patch (96, in the test file)
  is carried from earlier rounds.
  The bundle's `test_leaf_workspace_admission.py` is the same file as the worktree's.

## Refuting my own test

- **(a) Genuine red? Yes.** The C4 red leg reverts every production hunk and keeps the
  test: 63 failures, each for the reason its cell exists. For this round's own change,
  the stronger check is the run against round 4's code: 11 failures, each naming exactly
  the four CI tokens, and nothing else failing. So the extension of cell (a) binds these
  four names, not just the scrub in general.
- **(b) Production path? Yes, with one stated limit.** Every cell calls the real
  `leaves.run_publish` (or `publish.publish`), which reaches the real `_publisher_drop_keys`,
  `_leaf_env`, `_invoke` and `subprocess.run`. The class never replaces `_invoke`. The
  stand-ins are the leaf program (a shell script that records its environment, which is
  the point) and, in the old-git cells, small `git` scripts that answer `--version` and
  run the real git 2.53 for everything else. The limit: the gate host is Linux, so the
  two `os.name == "nt"` branches and Windows starting `git.exe` / `git.cmd` aren't run.
  The human accepted that at the round-4 sign-off, and it is now residual 8 in the docs.
- **(c) Fixture includes the fault? Yes.** The parent environment every cell spawns from
  exports the four CI tokens with `forge-sekret-*` values, next to every forge/git key in
  criterion (a). The other fixtures first show the fault outside the leaf: gh logs in from
  the fixture `hosts.yml` and from the fake Secret Service bus, both pushes land in the
  bare repo, and git sends the `.netrc` login to the local HTTP server.

## For the human at sign-off

- **Native Windows (residual 8).** If you ever want a native run, round 4's notes have a
  step-by-step PowerShell recipe (`iteration-v4/build-notes.md`, "How to check it by hand
  on Windows"). Nothing in this round depends on it.
- **A real git older than 2.32, and a draft PR against a live forge.** Round 4's notes
  ("For the human at sign-off") have recipes for both. Unchanged this round.
- **`_DENIED_ENV_VARS` comes from #935** (`f32078d`), which is on this stack base but not
  on `43b112c`. The new comment at `leaves.py:5340` names it. If this patch ever lands
  without #935, that comment points at a list that isn't there. The code doesn't use it.
- **The deferred findings** in `deferred-findings.json` are untouched. They're yours.
- **A stray file I left in the worktree:** `.pdca-931-idx.Ub8J` at the worktree root. It
  is a scratch git index from checking that the patch applies to `43b112c`. I made it with
  `mktemp` in the worktree, and I'm not allowed to delete it. It is untracked, holds only
  `43b112c`'s file list and blob ids (no credential), and is not in `patch.diff`. The
  runners also made their usual temp dirs (`render_site`'s `/tmp/tmp.*`, the codex cells'
  `pdca-guard-*` gh-shim dirs, which `guard.py` leaves to the OS tmp cleaner).

## Carried from round 4 unchanged (for orientation)

- `_inherited_env(drop)` (`leaves.py:583-586`) and `_leaf_env(env, drop)` (`:589-596`).
  `_invoke` takes `drop_env=` (`:612`, documented at `:647-651`) and builds the spawn's
  environment with `_leaf_env` (`:667`). A drop set works even with an empty or `None`
  overlay, which covers cell (i).
- `_PUBLISHER_DROP_PREFIXES` (`:5355-5356`), `_PUBLISHER_MIN_GIT` (`:5361`),
  `_GIT_VERSION_LINE` (`:5367-5368`), `_CMD_PATHEXT` (`:5370`), `_publisher_drop_keys`
  (`:5373-5385`), `_publisher_scrub_env` (`:5388-5430`, `GIT_ALLOW_PROTOCOL=""` at
  `:5429`), `_publisher_gits` (`:5433-5471`), `_publisher_git_refusal` (`:5474-5519`).
- `run_publish` (`:5522-5564`): the git check runs inside the handoff session with the
  leaf's final environment (`_leaf_env(merged, drop)`, `:5551`), then the spawn
  `_invoke(..., env=merged, drop_env=drop)` (`:5560-5562`). The grant stays
  `_bundle_grant([d], cfg, profile)`. The codex `gh` PATH shim and the handoff env are
  kept.
- The Leaf 5 header comment (`:5320-5335`), with residual 6 the right way round: "no
  transport" does **not** protect the checkout from planted config (#933).
- The prompt (`:5603-5605`) and wrapper body (`publisher.md.jinja:66-68`).
- `PDCA_TARGET`: the peer `_run_review_sandboxed` sets it in its overlay (`:3975`). This
  child only drops an inherited one and sets nothing. Cell (a) asserts it is absent.
- The two admission tests the brief names stay unchanged and green:
  `test_publish_admits_the_bundles_own_checkout` (`test_leaf_workspace_admission.py:212`)
  and `test_no_spawn_admits_a_directory_nobody_named` (`:396`).
