# Build notes — issue 897 (child-1 of #853), iteration 5: the publisher leaf holds no host credential

Target: `eduralph/pdca-harness @ main`, built in the lane worktree
`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0` at `a36826c` (the bundle's
`stack-base-tip`, `pdca-integration/main-r940f92e39f76`). Every `path:line` below is on
that tree with this patch applied.

This round starts from iteration 4's patch (`iteration-v4/patch.diff`, applied unchanged)
and answers the round-4 sign-off, which said "rebuild narrowly, keep the approach". Its
five items and the "make sure the real-CLI login tests run" request are sections 1-6.
Nothing else in the design moved. This round's delta on top of iteration 4: `leaves.py`
111 added / 53 removed lines (most of it a re-wrapped comment block), `families.py` 38,
`sweep.py` 29, the test module about 490, `pdca.toml.jinja` 6, docs 03 / 07 / 09.

## 1. Keyring: the leaf no longer reaches the OS keyring (the reason round 4 was rejected)

**The finding.** On a host where `gh auth login` kept the token in the OS keyring
(`hosts.yml` has no `oauth_token`), an empty `GH_CONFIG_DIR` does not log gh out. With no
token in its environment or config, gh asks the Secret Service on the D-Bus session bus,
and iteration 4 left the bus in reach. So `gh auth token` worked with no `unset`.

**What I checked before choosing the fix** (gh 2.103.3, the host's own binary). I never
let gh reach the real bus: strace injected a failure into every `connect()`, so the trace
shows where gh goes but the connection never happens.
- `gh help environment` lists no switch that turns the keyring off. There is only
  `gh auth login --insecure-storage`, which is about writing a token, not reading one.
- With `DBUS_SESSION_BUS_ADDRESS` unset and `XDG_RUNTIME_DIR` pointed at an empty
  directory, gh still `stat`s and connects to `/run/user/1000/bus`. The gh binary holds
  the string `/run/user/%s`: its D-Bus library (godbus) builds the path from the uid and
  ignores `XDG_RUNTIME_DIR`. So the human's first suggestion (drop the variable, move
  `XDG_RUNTIME_DIR`) would **not** have cut gh off.
- With `DBUS_SESSION_BUS_ADDRESS=unix:path=<scratch>/no-session-bus`, gh's only
  `connect()` is to that path (ENOENT). It tries no fallback to `/run/user/<uid>/bus` and
  does not run `dbus-launch`. `gh auth token` says `no oauth token found for github.com`.

**The fix** is the sign-off's "or otherwise make the default /run/user/<uid>/bus
unreachable":
- `_publisher_scrub_env` sets `DBUS_SESSION_BUS_ADDRESS` to a socket in the scratch
  directory that never exists (`template/src/pdca_harness/leaves.py:4710`, comment
  `:4704-4709`). godbus (gh's library) is checked here with strace. libdbus, GDBus and
  sd-bus also take a set variable as the bus address with no fallback; I know that from
  how they work, I did not test them here. glab isn't installed here either.
- `DBUS_STARTER_ADDRESS` / `DBUS_STARTER_BUS_TYPE` are dropped too
  (`_PUBLISHER_DROP_NAMES`, `leaves.py:4630-4632`). They can name the same bus.
- **Why I don't move `XDG_RUNTIME_DIR` as well.** It doesn't stop gh (shown above). It
  would also break things that live there: Wayland clipboard (image paste in the REPL),
  podman (Gemini's sandbox), PipeWire. Once the bus address is dead, moving it only
  covers a deliberate `unset`, which the leaf can work around anyway by naming
  `/run/user/$(id -u)/bus` itself.

**Does the cut break a model CLI's own login?** On this host, no. strace of
`claude auth status --json` (2.1.322) and `codex login status` (0.163.0) shows neither
opens the session bus (Claude: DNS and nscd only; Codex: no `connect()` at all). Codex's
own default is `cli_auth_credentials_store = "file"` (the string is in its binary), and
this host has `~/.codex/auth.json`. A model CLI that does keep its login in the keyring
(Codex with `cli_auth_credentials_store = "keyring"`) loses it in the publisher session.
I added no switch to keep the bus, because keeping the bus hands the leaf gh's keyring
login too. docs 03 says so and gives the remedy (`docs/03-plan.md:555-558`).

**Test** — `test_real_spawn_gh_finds_no_login_in_the_os_keyring_either`
(`template/tests/test_leaf_workspace_admission.py:1197`). It uses no real keyring:
- `_FakeSessionBus` (`:350`) is a stdlib D-Bus server on a unix socket in the test's tmp
  dir, with a Secret Service holding one gh login. It speaks the handshake and the few
  calls go-keyring makes, and nothing more. Against it, the real gh makes the exact
  calls a real keyring lookup makes (`Hello`, `Properties.Get Collections`, `Unlock`,
  `Collection.SearchItems`, `OpenSession`, `Unlock`, `Item.GetSecret`, `Session.Close`)
  and prints the fake token.
- Fixture check, outside the leaf: with no token in its environment, the real gh logs in
  from the fake keyring both with an operator-shaped config (`hosts.yml` names the
  account, holds no token, as on the operator's host) and with an empty config
  directory, which is what iteration 4's scrub gave the leaf (`:1217-1236`). If this gh
  can't read the Secret Service (macOS, Windows) the test skips. On this host it ran.
- The leaf (a real spawn through `run_publish`, Claude and Codex families, Codex through
  the `gh` shim) gets the parent's `DBUS_SESSION_BUS_ADDRESS` = the fake bus and the
  operator-shaped `GH_CONFIG_DIR`. Asserts: `gh auth token` fails and doesn't print the
  token; `gh auth status` fails and says "not logged"; the fake bus saw **no**
  connection while the leaf ran. `gh auth status` only runs when `gh auth token` found
  nothing, so a red leg never checks a token with the host (offline either way).
- Red on the base: `gh in the leaf read the login from the OS keyring` (both families).
  Red with only the bus cut removed (iteration 4's behaviour): the same message.
- Every real spawn's parent environment now carries a dead `DBUS_SESSION_BUS_ADDRESS`
  with `sekret` in it (`:210`). So even a leaf that keeps the parent's address (a red
  leg) can't reach the bus of whoever runs the suite, and `_assert_holds_no_credential`
  fails if the leaf still holds it. `_LEAF_SCRIPT` also records whether the leaf's bus
  address names anything (`:159-163`, asserted `:1076`).
- I did **not** run the "drop the variable, don't set it" variant as a mutation. It
  would have sent the test leaf's gh to the real `/run/user/1000/bus`. The strace run
  above is the evidence for that case instead.

**Docs 03** (`docs/03-plan.md:496-579`): a new bullet for the bus (`:528-532`). The
residual list now says `unset GH_CONFIG_DIR DBUS_SESSION_BUS_ADDRESS` (`:568-569`) and
adds the macOS Keychain / Windows Credential Manager (`:565-567`, see "For the human"
below) and forge CLIs with their login under HOME and no variable to move it, such as
Gitea's `tea` (`:576-577`).

## 2. Login regressions: Gemini on Vertex / Workspace, Codex on Azure, settings

- **Gemini**: `auth_env=("GEMINI_", "GOOGLE_ if GOOGLE_GENAI_USE_VERTEXAI=true")`
  (`template/src/pdca_harness/families.py:149`). Gemini CLI takes the Vertex route only
  on `GOOGLE_GENAI_USE_VERTEXAI === 'true'` (its `getAuthTypeFromEnv`), so the keep uses
  that exact value and not Claude's 1/true/yes/on. Otherwise `1` or `TRUE` would keep
  `GOOGLE_API_KEY` for a CLI that doesn't use it, the fail-open class iteration 1 was
  sent back for. For that I added a second switch form, `"<PREFIX> if <SWITCH>=<VALUE>"`:
  on only while the switch is exactly `<VALUE>` (`families.auth_prefixes`,
  `families.py:192-224`, the compare at `:215`). **Not verified against an installed
  Gemini CLI.** None is installed here; the `=== 'true'` reading comes from Gemini
  CLI's source as I know it.
- **Workspace**: a Gemini "Login with Google" on a Workspace account keeps its OAuth
  login under HOME and needs `GOOGLE_CLOUD_PROJECT`. That is a setting, so it now
  reaches every leaf (next bullet).
- **Codex on Azure**: `AZURE_OPENAI_` added to Codex's keep (`families.py:138`). It is
  unconditional because there is no environment switch to key on: Codex picks the
  provider in its own `config.toml`, and the key's name is that provider's `env_key`
  (`AZURE_OPENAI_API_KEY` in Codex's documentation). It is an OpenAI-model key, the same
  class as `OPENAI_API_KEY`, which Codex already keeps.
- **Settings are not credentials.** The sign-off: "non-secret config keys (e.g.
  GOOGLE_GENAI_USE_VERTEXAI, GOOGLE_CLOUD_LOCATION, non-secret CLAUDE_* settings) must not
  be dropped by the name rule". Two changes:
  - `AWS_` and `GOOGLE_` are no longer dropped wholesale (`_PUBLISHER_CLOUD_PREFIXES` is
    gone; `_publisher_drop_keys`, `leaves.py:4671-4689`). A cloud's credentials are still
    dropped by name, unless the family's route keeps them. I checked the credential names
    the two clouds use against `_CREDENTIAL_NAME`. `AWS_ACCESS_KEY_ID`,
    `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`, `AWS_SECURITY_TOKEN`,
    `AWS_BEARER_TOKEN_BEDROCK`, `AWS_WEB_IDENTITY_TOKEN_FILE`,
    `AWS_CONTAINER_CREDENTIALS_*`, `AWS_CONTAINER_AUTHORIZATION_TOKEN`,
    `AWS_SHARED_CREDENTIALS_FILE`, `GOOGLE_APPLICATION_CREDENTIALS`, `GOOGLE_CREDENTIALS`,
    `GOOGLE_API_KEY`, `GOOGLE_OAUTH_ACCESS_TOKEN`, `GOOGLE_CLIENT_SECRET` and
    `GOOGLE_GHA_CREDS_PATH` all match. `GOOGLE_CLOUD_KEYFILE_JSON` / `GCLOUD_KEYFILE_JSON`
    did not, so I added `KEYFILE` to the rule (`leaves.py:4652-4655`). Without that, this
    change would have let them through. `AWS_REGION`, `AWS_PROFILE`, `GOOGLE_CLOUD_PROJECT`,
    `GOOGLE_CLOUD_LOCATION` and `GOOGLE_GENAI_USE_VERTEXAI` now reach the leaf.
  - `TOKEN` no longer matches inside the word `TOKENS` (`TOKEN(?!S(_|$))`), a count:
    `MAX_THINKING_TOKENS`, `MAX_MCP_OUTPUT_TOKENS` and `CLAUDE_CODE_MAX_OUTPUT_TOKENS`
    (Claude Code settings) now stay. The first two were dropped even for the Claude
    family, since they don't start with `CLAUDE_`.
- **This narrows the brief's literal criterion, by the sign-off's instruction.** The
  brief lists the `AWS_` / `GOOGLE_` prefixes among names that read as credentials and
  says "`AWS_*` / `GOOGLE_*` are kept ONLY when … Bedrock / Vertex". Now that holds for
  their *credentials*; their *settings* pass on every route. The brief's named cell
  (`AWS_SECRET_ACCESS_KEY` with no Bedrock: removed) still holds. Please confirm this
  reading at sign-off.

**Tests.**
- `test_real_spawn_keeps_what_its_own_model_cli_logs_in_with` (`:1270`): Codex keeps
  `AZURE_OPENAI_API_KEY`, no other family does, and every family keeps the seven
  `_SETTINGS` (`:239`).
- `test_real_spawn_keeps_cloud_credentials_only_on_its_clis_cloud_route` (`:1307`; was
  `…on_claudes_cloud_route`): the Claude cells as before, plus Gemini with exactly `true`
  (credentials kept), Gemini with `1`, `TRUE`, `True`, ` true`, `yes`, `on`, `false`
  and empty (dropped), Gemini with Claude's switch (dropped), and Claude with Gemini's
  switch (dropped). Settings and the switch itself reach the leaf in every cell.
- The parent environment gained `AWS_SESSION_TOKEN`, `GOOGLE_API_KEY` and
  `GOOGLE_CLOUD_KEYFILE_JSON` as credentials that must still go (`:214-219`).

## 3. Copy cleanup: reclaimable however early the driver dies

- **Ctrl-C** was already covered in iteration 4. `_publisher_copy`'s `finally` removes a
  copy it doesn't hand back (`leaves.py:4815-4821`), and a `finally` is exactly
  `except BaseException: remove; raise` for everything the `except Exception` above it
  lets through. I kept it and put that in the comment. The test
  (`test_ctrl_c_while_the_copy_is_built_leaves_nothing_beside_the_checkout`, `:1627`)
  still sends a real SIGINT during the clone, checkout and apply.
- **Ownership before the clone.** `git clone` refuses a non-empty destination, so the
  marker can't go inside the clone first. The clone now lives one level down. `mkdtemp`
  makes `<checkout>.pdca-publish-<pid>-<random>/` beside the checkout (unchanged), the
  marker is written into it first (`leaves.py:4786-4792`), and then the clone goes to
  `<that dir>/<checkout name>` (`:4793-4794`). `$PDCA_TARGET` is the inner path. The
  `finally` and `run_publish` remove the whole directory (`:4820-4821`, `:4893`). This
  still matches the brief's "`git clone -q --no-checkout <primary> <copy>` into a
  `mkdtemp` directory BESIDE the primary": same filesystem, objects still hardlink.
- The only gap left is between `mkdtemp` creating the directory and the marker write:
  two lines of Python, no subprocess. A driver killed there leaves an **empty**
  directory. The sweep removes an empty one with a dead pid in its name, since there is
  nothing in it to lose (`sweep._publisher_copies`, `template/src/pdca_harness/sweep.py:97-134`,
  the empty-directory check at `:124-125`). An empty one whose pid lives is a copy being
  built, and is left.
- **Alternatives, with their cost.**
  - `git clone --template=<dir with the marker>`: the marker lands when git creates
    `.git`, so there is still a window before that. It also replaces git's default
    template in the copy. About the same number of lines, a weaker guarantee.
  - `git init` + the marker + an `objects/info/alternates` file pointing at the
    checkout, then `checkout`: no window at all, and no hardlinks needed. But it drops the
    brief's explicit `git clone` recipe and makes the copy depend on the primary's object
    store. About 6 changed lines, a design change the brief didn't ask for.
  - A sidecar marker file beside the copy: two entries per copy beside the checkout, two
    removals, and the same window as the chosen design.
- **Sweep** already knew `.pdca-publish-*` (iteration 4). It now looks for the marker in
  the copy's own directory rather than in its `.git`.
- **Test** — `test_sweep_removes_a_copy_whose_driver_was_killed_during_the_clone`
  (`:1760`). The driver is the real `run_publish` in its own process. A `git` wrapper
  first on its PATH runs the real clone, then holds the clone step open while the driver
  lives (a slow clone). The test SIGKILLs the driver during that step, waits for the
  wrapper to let go, and checks the fixture: one leftover with a cloned `HEAD` in it, and
  no leaf ever started. Then a dry run reports `would remove 1 orphaned publisher copy`,
  the sweep removes it, and nothing is reported "not ours to remove". Red against
  iteration 4's order (marker after the clone): the sweep says `not a marked publisher
  copy — not ours to remove`. On the base: `the driver ended before its clone` (no copy
  exists there).
- `test_sweep_removes_a_killed_publishs_copy_and_never_a_live_ones` (`:1682`) gained two
  directories: an empty one with a dead pid (removed) and an empty one with the test's
  own live pid (left, counted as live) (`:1739-1742`).

## 4. Old git: the leaf is not started

- git 2.31 added `GIT_CONFIG_COUNT`, and 2.32 added `GIT_CONFIG_GLOBAL` /
  `GIT_CONFIG_SYSTEM`. On an older git the empty config files are ignored, so git reads
  `~/.gitconfig` and `git credential fill` reaches the helper named there.
  (`GIT_CONFIG_COUNT` is moot either way: every inherited `GIT_*` key is dropped.)
- `_publisher_git_refusal` (`leaves.py:4824-4845`) asks the git the leaf would run (the
  leaf's own PATH, with the `gh` shim if any) for `git --version`. It returns a reason
  unless it reads 2.32 or newer. An unreadable or missing version counts as too old.
  `run_publish` checks it before anything is built, and on a refusal prints one note and
  returns (`:4856-4864`). `publish._ensure_texts` (`publish.py:56-66`) then stops with
  "still missing — aborting", and the note tells the human to upgrade git or write the
  two texts and publish again (an existing pair skips the leaf). With no git on PATH at
  all, the leaf still starts: there is no git to reach a helper with, and the copy just
  can't be built.
- **Why not a throwaway HOME for git.** The brief puts a throwaway HOME out of scope (it
  breaks the model CLI's login). A HOME for git alone needs a `git` wrapper on the
  leaf's PATH, and the `git` shim is child-2's (#898).
- **Test** — `test_publish_does_not_start_the_leaf_on_a_git_that_ignores_the_empty_config`
  (`:941`): a `git` stand-in first on PATH answers `--version` and hands everything else
  to the real git. 2.31.8, 2.25.1, 1.9.5, `unknown` and an empty answer: no spawn, the
  note names the version and 2.32, and no copy is left. 2.32.0,
  `2.39.5 (Apple Git-154)` and 3.0.0: spawned, grounded on the copy. **What it can't
  show:** that a real git older than 2.32 reads `~/.gitconfig` despite the variables.
  Only git 2.53 is installed here. That premise comes from git's release notes (2.31.0,
  2.32.0).

## 5. T1: the commented `auth_env` example

`template/pdca.toml.jinja:733-738`, in the `[families.mycli]` block beside the other
profile keys (AGENTS.md "a new config key appears in `template/pdca.toml.jinja`"). It
shows a bare prefix, a switched one, and the `=<V>` form. docs 09's row
(`docs/09-configuration-reference.md:187`) gained the `=<VALUE>` form and the new
built-ins.

## 6. The real-CLI login tests ran (not skipped)

`claude` 2.1.322 and `codex` 0.163.0 are on PATH (`~/.local/bin`). In every run of the
bundle module this round, `test_real_spawn_claude_still_logs_in_with_what_the_scrub_keeps`
(`:1527`) and `test_real_spawn_codex_still_finds_its_stored_login` (`:1573`) report `ok`.
The module reports `Ran 54 tests … OK` with **no** `skipped=` count, so none of their
subtests skipped either. The same holds for the gh, `.netrc` and keyring cells. Both CLI
tests run their control step outside the leaf on the real session bus, on purpose: if a
model CLI's login needed the bus, the leaf half would fail instead of the test skipping.
Neither touches the real keyring. Claude's status check doesn't open the bus (strace),
and Codex stores its fixture login in a throwaway home with the file store.

## For the human to decide at sign-off

- **macOS and Windows.** There `gh` keeps its login in the Keychain or the Credential
  Manager. go-keyring reaches the Keychain through `/usr/bin/security` (an absolute
  path), and nothing in the environment cuts either one off. So on those hosts the "Done
  when" (no `gh` auth in the leaf by default) still fails when gh's login is in the
  keychain, which is gh's default there. The only environment-level cut is a
  placeholder `GH_TOKEN` that gh would try before the keyring. That breaks the brief's
  "removed, not blanked" rule and makes gh send a bogus token to the host, so I didn't
  do it. docs 03 states the gap (`docs/03-plan.md:565-567`). Closing it needs the
  vendor-sandbox follow-up. The project ships for Windows (`scripts/install.ps1`) and
  its docs mention macOS.
- **The `AWS_` / `GOOGLE_` reading** in section 2.
- **Live GitHub**, as the sign-off said, stays a sign-off item:

NEEDS-HUMAN external dependency: live GitHub host (network, plus push and pull-request rights on a repo the driver may publish to) — the driver's real `gh pr create --draft` after a scrubbed publisher leaf was not run against GitHub: offline the host is a recording `gh` stand-in (`template/tests/test_leaf_workspace_admission.py`, `test_the_driver_still_pushes_and_opens_the_pr_after_a_scrubbed_leaf`), and the builder may not push or open a PR

```toml
[[doctor.checks]]
group = "engine"
id    = "github-live"
cmd   = "gh auth status --hostname github.com >/dev/null 2>&1"
hint  = "gh auth login — only a live publish check (a real draft PR on the target) needs it; no gate does"
level = "WARN"
```

**Steps for the human** (with this patch driving an instance, for a real accepted
bundle, on this Linux host):
1. `./scripts/pdca publish <id>`. In the publisher session run: `gh auth token` (no
   token — this is the round-4 check; with iteration 4's patch it printed your keyring
   token),
   `gh auth status` (not logged in), `echo $DBUS_SESSION_BUS_ADDRESS` (a
   `…/no-session-bus` path), `git -C "$PDCA_TARGET" remote` (prints nothing),
   `git -C "$PDCA_TARGET" diff --stat` (the whole patch), and `/handoff issue_<id>`
   (PASS). Exit.
2. Confirm the driver pushed the branch and opened the PR as a **draft**, and that no
   `<checkout>.pdca-publish-*` is left beside the checkout.

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes.** C4 (`./engine/scripts/run-verify.sh`, `PDCA_BUNDLE` /
  `PDCA_WORKTREE` set, under `timeout 1500`) on the final `patch.diff`: green leg `Ran 54
  tests … OK`; red leg (production hunks reverted, test kept) `Ran 54 tests … FAILED
  (failures=91)`, no `_FailedTest`, no `ERROR`, `PDCA-EVIDENCE: C4 PASS — red without the
  fix, green with it`. Afterwards the worktree was again exactly `patch.diff`
  (`git diff | cmp - patch.diff`). On the red leg the new tests fail on the defect
  itself: the keyring test with `gh in the leaf read the login from the OS keyring`, the
  old-git test because the leaf is started, the killed-mid-clone test with `the driver
  ended before its clone` (the base builds no copy). Each new test also fails against
  iteration 4's behaviour for its own reason (the mutation table). An earlier draft of
  the keyring test went red on the base for a side reason: the shared parent env's
  `GH_HOST` and a made-up config dir. I gave it the operator's own shape (github.com,
  `hosts.yml` without a token) before the final run.
- **(b) Production path? Yes.** Every new test drives the production `run_publish` →
  `_publisher_git_refusal` / `_publisher_scrub_env` / `_publisher_copy` → `_invoke`, a
  real `gh`, a real `git` and a real `sweep.sweep`. The stand-ins are the leaf programs
  (shell scripts — the brief's "stub publisher leaf"), the fake session bus and Secret
  Service (they stand in for the operator's keyring, not for anything the patch
  changes), and `git` wrappers that only add a version answer or a hold-open.
- **(c) Fixture includes the fault? Yes.** The keyring fixture serves a real gh login,
  and the test proves that before the leaf runs. The real gh prints the token from it
  with no env token, with the operator's config and with an empty one. The killed-mid-
  clone driver really leaves a cloned tree (asserted before the sweep). The old-git
  cells feed the version gate the versions that matter. They cannot make a real old git
  read `~/.gitconfig` (section 4).

**Mutations** (`__pycache__/probe-scratch/mutate.py` in the lane worktree: one textual
change to production code, the named tests run, the file restored and checked
byte-equal):

| Production change | Result |
|---|---|
| no bus cut (iteration 4) | CAUGHT — `gh in the leaf read the login from the OS keyring` |
| Gemini without the Vertex keep | CAUGHT — `cloud-google-creds did not reach the leaf` |
| Codex without `AZURE_OPENAI_` | CAUGHT — `model-azure-openai did not reach the leaf` |
| `AWS_` / `GOOGLE_` dropped whole (iteration 4) | CAUGHT — `the setting AWS_REGION was dropped` (34 failures) |
| `TOKEN` matching `TOKENS` (iteration 4) | CAUGHT — `the setting MAX_THINKING_TOKENS was dropped` |
| no `KEYFILE` | CAUGHT — `GOOGLE_CLOUD_KEYFILE_JSON reached the leaf` |
| exact switch read loosely | CAUGHT — `GOOGLE_APPLICATION_CREDENTIALS reached the leaf` |
| marker after the clone (iteration 4) | CAUGHT — `not a marked publisher copy — not ours to remove` |
| sweep ignores empty directories | CAUGHT |
| sweep ignores liveness | CAUGHT — `the sweep removed the copy of a live publisher` |
| no git version gate (iteration 4) | CAUGHT — the leaf was started (5 failures) |
| gate fails open on an unreadable version | CAUGHT (2 failures) |
| no cleanup on Ctrl-C during the build | CAUGHT — a copy left beside the checkout (3 failures) |

## Verification runs (instance venv Python 3.14.4, git 2.53.0, gh 2.103.3)

- Bundle module from `template/` under `timeout`: `Ran 54 tests … OK`, nothing skipped.
- C4: PASS, as above.
- T2 (`./engine/scripts/run-docs-check.sh`): `lint_docs: OK`, `render_site: wrote 70
  page(s) … link audit OK`.
- T3 (`./engine/scripts/run-suite.sh`, under `timeout 3000`): root suite `Ran 52 tests …
  OK`, driver suite `Ran 2992 tests … OK (skipped=2)` (iteration 4's 2,989 plus the 3 new
  methods; the same 2 skips), `PDCA-EVIDENCE: root suite OK, driver suite OK`. A first run
  had 3 root-suite errors from my own scratch files (last item under Residuals), not from
  the patch.
- `tests.test_families`, `tests.test_sweep`, `tests.test_publish_slice`,
  `tests.test_guard_shim`: `Ran 128 tests … OK`.

## Commit-readiness

No formatter, no Python linter config, no active git hooks in the target (no
`.pre-commit-config.yaml`, no `core.hooksPath`, only `*.sample` hooks). CI runs the docs
lint, the site render and link audit, the render check, docs-immutability (no file under
`docs/design/` is touched) and DCO (`publish` signs off with `commit -s`).
`git diff --check` is clean and `py_compile` passes on every changed Python file.

## Residuals (not fixed, stated)

- macOS / Windows keychain (above).
- Removal by name stays incomplete by construction. A token under a name that doesn't
  read like one still reaches the leaf.
- A model CLI that keeps its own login in the OS keyring can't log in inside the
  publisher session (section 1).
- `unset GH_CONFIG_DIR DBUS_SESSION_BUS_ADDRESS`, the driver's `/proc/$PPID/environ`,
  HOME, Bash, and a forge CLI whose login sits under HOME with no variable to move it
  (Gitea's `tea`). All of these are deliberate re-points or need the vendor sandbox,
  and are listed in docs 03.
- A leftover my debugging made: `__pycache__/probe-scratch/` in the lane worktree (the
  mutation script, the gate logs, and dead socket files from fake-bus probes). It is
  ignored by git (`.gitignore:1`) and not in `patch.diff`, and the driver's
  `git clean -ffdxq` before every gate (`template/src/pdca_harness/worktree.py:260`)
  removes it. It first sat at the worktree root as `.probe-scratch/`, where three
  root-suite tests that copy the whole repo tree (`tests/test_render_and_run.py:43`,
  `tests/test_render_cli_name.py:63`, `tests/test_update_compat.py:100`) failed on the
  dead sockets. Those copies skip `__pycache__`, so I moved it there (a move, no delete)
  and re-ran T3 clean.
- The deferred findings in `deferred-findings.json` are human decisions; I did not act
  on them.

## The whole patch, for reference

- `_invoke` gains `drop_env` (`leaves.py:602`); the spawn environment is
  `{**_inherited_env(drop_env), **(env or {})}` (`leaves.py:657`, helper `:583`).
- What the publisher may not inherit: names `leaves.py:4630-4632`, never-kept prefixes
  `:4637-4638`, name shape `_CREDENTIAL_NAME` `:4652-4655`, applied by
  `_publisher_drop_keys` (`:4671`) with the keep list from `families.auth_prefixes`
  (`families.py:192`).
- Scrub keys `_publisher_scrub_env` (`:4692`): the dead bus `:4710`, empty gh / glab /
  git config, failing SSH and askpass, `GIT_ALLOW_PROTOCOL=none`.
- The copy `_publisher_copy` (`:4731`): `publish.commit_base_ref`, no fetch, its own
  directory with the marker written first (`:4786-4794`), `clone -q --no-checkout`,
  remotes removed, detached, identity pinned, `apply --index` + `reset -N`, fail closed
  with one stderr note, nothing left behind (`:4815-4821`).
- The old-git gate `_publisher_git_refusal` (`:4824`, minimum `:4660`).
- `run_publish` (`:4848`): the gate (`:4856-4864`), shim composition kept, scrub, drop,
  copy inside the `try`, `PDCA_TARGET` only with a copy, grant `_grant_argv([copy])`,
  the copy's directory removed in `finally` (`:4893`).
- One base-ref helper `publish.commit_base_ref` (`publish.py:752`), called by
  `publish.publish` (`:262`), `_publish_stacked` (`:483`) and the copy.
- `families.py`: `auth_env` field (`:87-95`), built-ins (`:119-120`, `:138`, `:149`),
  `auth_prefixes` (`:192`).
- Sweep: `_publisher_copies` (`sweep.py:97`), the sweep step (`:280`).
- Config template: `template/pdca.toml.jinja:733-738`.
- Docs: `docs/03-plan.md:496-579`, `docs/07-crosscutting.md:1105-1134`,
  `docs/08-command-reference.md:448-450`, `docs/09-configuration-reference.md:187`.
- Tests: `template/tests/test_leaf_workspace_admission.py`, 54 methods; this round's new
  ones at `:941`, `:1197`, `:1760`.

Iteration 1's reasoning on rejected alternatives (`git archive`, `git worktree add`, a
guard instead of removal), iteration 2's on the cloud-route allow-list, iteration 3's on
`apply --index` + `reset -N`, and iteration 4's on the sweep's marker-and-pid rule all
still stand; see `iteration-v1/` to `iteration-v4/` `build-notes.md`.
