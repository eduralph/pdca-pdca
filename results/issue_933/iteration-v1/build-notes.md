# Build notes — issue 933 / publish-git-runs-nothing-the-publisher-planted

Target: eduralph/pdca-harness @ main. The worktree HEAD is `497ee4c` (the brief read `main` @
`3047b92`; the cited lines still match: `_fork_owner` at `publish.py:365` / `:561`,
`_check_repo` at `:1588`). All `path:line` below are on the patched tree unless marked "base".

## What changed

**New module `template/src/pdca_harness/checkout_baseline.py`** (import-light: `config`,
`targets`; `worktree._pid_alive` imported lazily):

- `read_state` (`:221`) reads what git would read in a checkout, running only
  `git rev-parse --path-format=absolute --git-path hooks --git-path info/attributes
  --git-common-dir` and `git config --list --show-scope --show-origin -z` (plus
  `git config --file <submodule config> --includes --list -z`). It records:
  - every config entry of every scope and included file as `[scope, origin, key,
    salted-digest(value)]`. It drops the `command` scope (env / `-c`, which a leaf can't
    write) and `branch.<name>.remote|merge|rebase` (`_DRIVER_KEYS`, `:68`), which is what
    the driver's `push -u` / `checkout -B` writes, cell (e);
  - every entry under the effective hooks dir and the default `<common>/hooks`,
    recursively, a file by its exec bit + salted content digest, a symlink by its target
    and by what it resolves to (`_tree`, `:163`);
  - `info/attributes`;
  - for each submodule git dir under `<common>/modules` (nested too), its config entries,
    hooks, its own `core.hooksPath` target, and `info/attributes`.
  - Git runs from `cfg.root` (the instance root, where the leaf's version check asks git)
    with the repository-locating env keys removed (`_REPO_KEYS`, `:111`), so `-C <checkout>`
    reads the checkout itself.
- `before_session` (`:388`): for each reachable checkout, take the baseline (a fresh read,
  or an existing record, never replaced). Every read happens before the first write; a
  write that fails rolls back the records this call wrote, and the session is not started.
  A checkout or record that can't be read gets an "unknown" baseline, which every later
  comparison refuses (fail closed) without stopping the whole session.
- `after_session` (`:445`): compare; nothing changed means the record is removed, but only
  if this process wrote it (token) or its writer pid is dead. A change means a warning, and
  the record stays.
- `refusal` (`:474`): publish's check. No baseline in memory and no record means `""` and no
  git runs at all (stub publisher / texts already present: publish as today). Otherwise it
  compares with the in-memory baseline AND with any record another process wrote. Any
  difference, an unreadable record, or an unknown baseline refuses. The message names the
  checkout, each changed file and, for config, the key (never a value), and the record to
  delete. A clean comparison removes a settled record.
- `session_checkouts` (`:363`): `d`'s target ∪ every active/completed brief's target ∪
  `[publisher.checkouts]`, existing git checkouts only. This is a superset of "the run's
  bundles", which is safe (more baselines).
- Records live at `<process_dir>/.publish-baselines/<name>-<digest12>.json`, outside every
  bundle (so no `EVIDENCE_OWNERS` entry). Created `O_EXCL`, fsynced, mode 0600; values and
  contents only as salted digests (an `http.extraHeader` token never lands on disk in the
  clear).

**`leaves.py`** `run_publish`: `:66` import; `:8090-8102` baseline after the git-version
refusal and before the copy/leaf (a record that can't be written means the leaf doesn't
start, with a message); `:8118-8130` `after_session` in the `finally`, nested so copy
removal still runs.

**`publish.py`**: `:34-35` import. `_check_repo` (`:1596-1619`) takes `cfg=` and calls
`checkout_baseline.refusal` right after the `.git` exists test and before `git remote`.
Both paths pass `cfg` (`:406`, `:598`). `_fork_owner` (a `git remote get-url`) used to run
before `_check_repo` on both paths (base `:365`, `:561`). Now:
- new-PR path: `pr_create()` (`:369-378`) is called in the dry-run branch (`:381`, so
  `--dry-run` prints as today, the one config read included) and, on a real run, only after
  `_check_repo` (`:409`);
- `Onto branch` path: the owner lookup moved after `_check_repo` (`:601-603`).

`revert.py:126` calls `_check_repo` without `cfg`: unchanged (out of scope).

**Docs/comments**: `publisher_confine.py:38-44`, `:153-156`; `docs/03-plan.md` residual 6
(the mechanism, residuals 1–5 as the brief lists them, and the follow-up for the driver's
other git: fold, per-bundle base, merge mode); `08-crosscutting-concepts.md` §8.10
publisher row; `06-runtime-view.md` "One publish"; `template/.gitignore.jinja` adds
`.publish-baselines/`.

**Existing test touched**: `test_leaf_workspace_admission.py:1693-1696`.
`test_publisher_is_scrubbed_when_handoff_registration_fails` chmods the instance root to
0555 to make handoff's state file fail, which also stopped the record write. By the brief's
rule ("one that cannot be written means the publisher session is not started") the leaf then
correctly doesn't start. The fixture now pre-creates `cfg.process_dir` (every instance has
one), so the test still isolates the handoff failure it is about.

## Alternatives ruled out

- `-c core.hooksPath=/dev/null -c core.fsmonitor=` on publish's git: ruled out at Plan (a
  planted `filter.*` still runs; it silences the operator's hooks and the secret guard).
- An allow-list of "command-bearing" keys: it would have to be complete, and git keeps
  adding keys. The brief chose every key.
- Refusing whenever no record exists: that would refuse every first publish (brief's
  plan-review response).
- A checkout that can't be read blocking the session (my first draft): one broken checkout
  in `[publisher.checkouts]` would stop every publisher session. Now it holds only publish
  into that checkout. It is also how the existing "no git on PATH" and "relative PATH entry
  only" tests keep passing: the leaf starts, and publish into those checkouts fails closed.
- Reading with the driver's raw env: a stray `GIT_DIR` (as the admission tests' parent env
  has) points `git -C` at another repo and fails the read. I dropped the repo-locating keys
  only (`_REPO_KEYS`). The config-file keys (`GIT_CONFIG_GLOBAL`/`SYSTEM`/`NOSYSTEM`) stay,
  so the read matches what publish's git reads.

## Known limits (beyond docs 03's residuals)

- Needs git ≥ 2.31 for `--path-format=absolute`. On an older git the rev-parse answer
  doesn't parse, which gives an unknown baseline, so publish refuses into that checkout
  until the record is deleted (fail closed). The publisher leaf already needs 2.32.
- Within one process the baseline is kept for the run. A record the human deletes
  mid-`flow` is written again from memory before the next session; acceptance takes effect
  in the next process. That is consistent with residual (1): the in-run comparison never
  depends on the record.
- A dead writer whose pid has since been reused reads as alive, so its record is not
  auto-removed (it is still compared, and a clean comparison publishes). The human can
  delete it.
- The global attributes file (`core.attributesFile` / `~/.config/git/attributes`) is not
  read. Attributes alone only select drivers the config defines, and a new driver is a
  config change, which is caught.

## Test — `template/tests/test_publish_planted_git.py` (19 tests)

Real local checkout + bare `origin`. The publisher is `[leaves.publisher]` command mode,
family `generic`, interactive, argv = a Python script, driven by the real
`leaves.run_publish` through `publish.publish` / `publish.draft_texts`. The script writes
the two texts and plants (with git by absolute path). A logging `git` wrapper first on PATH
records every driver git command; the leaf writes a marker after planting. Hermetic global
config via `GIT_CONFIG_GLOBAL`, `GIT_CONFIG_NOSYSTEM=1`. stdout/stderr are captured at the
fd level, so git's push chatter doesn't leak into the suite report.

Mapping to the criterion:
- (a) `EachPlantAlone`, 7 tests, one per plant. Each asserts non-zero rc, the recorder
  never ran, the branch is not on origin, stderr names the checkout and file/key (the value
  is absent where the value is a command), and every logged `git -C <checkout>` after the
  marker is `config` with `--list`/`--get`, or `rev-parse`.
- (b) `OntoBranchAndFlowOrder`: the `Onto branch` path (`_existing_pr` mocked, a `gh`
  lookup; origin's `feature/x` must not move), and the flow order (`draft_texts` for A
  (plants) then B (clean), then publish B and A with `texts_prevalidated=True`).
- (c) `AcrossProcesses`: a refusal, then two new-process publishes refuse; undoing the
  change lets the next one publish. Deleting the record named in stderr also lets it
  publish (and the record is not under `results/`). A driver SIGKILLed by its own leaf
  mid-session still leads to a refusal in the next process. A truncated record refuses even
  once the change is undone.
- (d) `OperatorSetupKeepsWorking`: a pre-existing `.git/hooks/pre-commit`, and a
  pre-existing `core.hooksPath`, both run on publish's commit; rc 0, pushed.
- (e) `TwoBundlesOneCheckout`: with `branch.autoSetupRebase always`, two bundles in
  sequence both publish.
- (f) `GlobalConfiguration`: a global `user.name` change during the session is refused,
  stderr names the global file and `user.name`, not the value. The same change after a
  clean session doesn't stop a new process.

Runner: the reproduction command `docs/INTEGRATION.md` names for this suite (`cd template
&& PYTHONPATH=src python3 -m unittest …`), run under `timeout`. The test doesn't import the
new module, so the red leg (production hunks reverted, new module gone) imports and runs.

### Refuting my own test

- **(a) Genuine red?** Yes. I reverted `leaves.py` and `publish.py` to HEAD (with them the
  new module is never called) and ran the test: `Ran 18 … FAILED (failures=14)` at that
  point, i.e. all of (a) (b) (c) and (f)-refusal. (d), (e) and (f)-late pass on both, as the
  brief requires. Each (a) cell was confirmed on the unpatched tree to have
  `rc 0, ran: True, pushed: True`: the planted code really ran and the branch really reached
  origin (clean filter, fsmonitor, submodule fsmonitor, hooksPath, pre-commit, pre-push,
  in-tree ignored hook). Re-applied, the run is `Ran 19 … OK` (18 + the touched admission
  test).
- **(b) Production path?** Yes. `publish.publish` / `publish.draft_texts` → real
  `leaves.run_publish` → real `_invoke` spawning the script → real
  `checkout_baseline.before_session` / `after_session` / `_check_repo` → `refusal`, against
  real git. The only mock is `publish._existing_pr` (a `gh pr list` call) on the
  `Onto branch` cell, which isn't the code under change.
- **(c) Fixture includes the fault?** Yes. Each plant is made by the leaf DURING the
  session (not before publish starts, which would be cell (d)), with a recorder that proves
  execution. The killed-driver cell really SIGKILLs the driver process from inside the
  leaf. The submodule cell has a real submodule git dir under `.git/modules/sub`. The
  global-config cell writes the real file `GIT_CONFIG_GLOBAL` names.

## Suite status

`template/tests`: 4,292+ tests; with the patch only two fail, and both fail identically
on the base code in this sandbox:
`test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`
(PermissionError on D-Bus) and
`test_leaf_sandbox_install…test_real_installed_copy_nests` (no nested userns). Before my
`_REPO_KEYS` / cwd / unknown-baseline fixes, 43 admission tests failed; all pass now.
Root `tests/` render suites error here on the sandbox's unreadable placeholder files
(`.mcp.json`, `.claude/*`) during copytree. That is environmental; T3 runs them.
`docs/publishing/tools/lint_docs.py`: OK.

Commit-readiness: the target's only commit hooks are the secret guard (forbid-machine-local
files + gitleaks). I ran gitleaks (`stdin --redact --ignore-gitleaks-allow`, as the staged-
blob hook does) over every touched file: clean. No formatter is configured. New lines are
≤ 99 columns.
