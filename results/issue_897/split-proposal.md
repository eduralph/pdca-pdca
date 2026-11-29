<!-- pdca:split-proposal v1 -->
# Split proposal — issue 897

<!-- Each child is a COMPLETE brief, not a sketch. A filled Slug alone makes `state.state`
     classify the materialised file as PLANNED, so `pdca flow` skips Plan and sends it
     straight to Do — a child missing `Repo + branch target` then builds successfully and
     has nowhere to publish. Fill every field. -->

<!-- Delimiters are HTML comments, not headings, DELIBERATELY: each child body is a full
     draft brief and may contain arbitrary headings and fenced code blocks, so anything
     that could also appear inside a child cannot be its boundary. `pdca split --accept`
     parses these markers; keep them exactly as written. -->

## Why this slice is oversized

The size here is this brief's own scope, not inherited sibling metadata. The human
already ruled on it: the v6 sign-off (`iteration-v6/SUMMARY.md` §9, 2026-11-09) reads
"Oversized (149 KB, 5 iterations + 1 replan): split per sizing.json — seam 1 env scrub
(ships first), seam 2 disposable no-remote copy + #915 hunks + sweep + admission-test
rewrite." The current `brief.md` is the re-plan after that ruling, but it still carries
both seams, and v6's patch was 152 KB. This proposal writes that ruling down as two
children.

The brief bundles two separate mechanisms that share a function (`run_publish`) and a
test module, but no logic:

1. **The environment scrub.** `_invoke` passes the operator's whole environment to the
   publisher (`leaves.py:644`), so `GH_TOKEN`, git credential helpers, the SSH agent and
   the `gh` login (file or D-Bus keyring) all reach a session whose inputs come from
   tracker text. The fix is a drop list plus a set of keys that block git config, `gh`
   config and every git transport. This alone answers the first half of #853's "Done
   when" ("no `gh` auth"). With `GIT_ALLOW_PROTOCOL` allowing no transport, the
   inherited `origin` can't be pushed to even while the real checkout is still granted.
   Its cells: (a), (b), (c), (d), (e), the old-git refusal, (h), (i).
2. **The no-remote copy.** The publisher is granted the real target checkout, which has
   a push-capable `origin` (`leaves.py:4618`). The fix grounds it on a throwaway local
   clone at `publish.cut_base`'s ref instead. That brings its own large surface: #915's
   `publish.py` hunks, base-ref resolution in four cases, fail-closed paths, a
   shallow-primary fetch, interrupt cleanup, a new `pdca sweep` sibling kind, and a
   rewrite of the #494 admission contract tests. This answers the second half of the
   "Done when" ("no push-capable remote"). Its cells: (f), (g), the base-ref cells, the
   interrupt and sweep cells, and the rewritten admission tests.

Each piece has its own defect, its own red test and its own PR. The scrub carries the
security weight and needs none of #915's hunks, so it can land without waiting on the
#915 byte-identity question.

Two items from the v6 sign-off had no home in the current brief. Each is placed here:

- **The planted-config hole** (the leaf can run `git -C <real checkout> config
  core.fsmonitor …` or set `core.hooksPath`, because local git needs no transport. The
  driver's own publish git calls then run that code with the driver's `GH_TOKEN`). The
  human asked the brief to either harden publish's git calls or list it as residual 6
  and fix the wording that says the checkout is protected. **Proposed: child-1 lists it
  as residual 6 and corrects the overclaiming comment and docs.** Hardening publish's git
  calls (`-c core.hooksPath=… -c core.fsmonitor=false`, a config/hooks snapshot check)
  is a driver-side change to `publish.py` with its own test. It should be filed as a
  separate follow-up issue, not a third child here. The copy in child-2 does not close
  it: the leaf still has Bash and can reach the real checkout by path. If the human
  wants the hardening now, it would be child-3, with `Depends on: child-2` (both edit
  `publish.py`).
- **The partial-clone copy** (a `--filter=blob:none` primary gives a broken copy that is
  handed to the leaf anyway, `leaves.py:4794` in v6). This goes to child-2 as a
  fail-closed case.

**What has to be fixed before accepting:** the brief tells Do to start from
`results/issue_897/sources/v5-patch.diff`, but that file is not there. A copy exists at
`iteration-v6/v5-patch.diff`. The better start for both children is the v6 patch
(`iteration-v6/patch.diff`), which already follows the narrowed forge/git-only rule.
Both children below point at it.

## Wave sketch

- **Wave 1: child-1 (scrub).** It is independent and goes first, as the human ordered.
- **Wave 2: child-2 (copy).** It has `Depends on: child-1`, so it builds on child-1's
  accepted result. The reason this is a real dependency and not just a conflict: both
  rewrite the same `run_publish` body (`leaves.py:4600-4621`), the same `_publish_prompt`
  lines (`:4659-4660`), the same wrapper body lines (`agents/publisher.md.jinja:65-66`),
  the same docs 03 publisher paragraph, and the same fixtures in
  `tests/test_leaf_workspace_admission.py`. Child-2 also sets `PDCA_TARGET` to the copy
  through child-1's `drop_env` + overlay order in `_invoke` (child-1 drops the inherited
  value, child-2 sets the new one). Building them in parallel on the same base would mean
  two big overlapping rewrites of one function, which then clash when the wave is folded.

**External ordering that the fields can't carry.** `pdca split --accept` only accepts
child labels in the ordering fields (`split.py:_validate_ordering`). The parent's
`Conflicts with: 898, 854, 855` still applies to both children. 898 is the #853 sibling
and edits docs 03, `AGENTS.md` and the publisher wrapper text. 854 and 855 edit
`leaves.py`. The planner should add `Conflicts with: 898, 854, 855` to each materialised
brief, next to whatever the split writes. Child-2 also overlaps open PRs #915 and #925 on
`publish.py`. The byte-identical-hunk decision (Plan session 2026-11-11) moves with it.

**Parent bookkeeping.** After accept, #897 is the parent. The v6 §6 item "update #897's
obsolete v2 tracker body" is resolved by the children's own tracker issues, which are
filed from these briefs. #897 closes when both children have landed.

<!-- pdca:child child-1 -->
- **Slug:** publisher-spawn-drops-forge-git-credentials
- **Kind:** bug
- **Defect / goal:** The publisher leaf's process inherits every forge and git credential the operator holds. `run_publish` (`template/src/pdca_harness/leaves.py:4600-4621` @ `43b112c`) spawns it through `_invoke`, which builds `run_env = {**os.environ, **env}` (`leaves.py:644`). That can add keys but never drop one. So `GH_TOKEN` / `GITHUB_TOKEN` and the other forge tokens, `SSH_AUTH_SOCK`, `GIT_CONFIG_*` credential helpers, `~/.gitconfig`, the `gh` login in `~/.config/gh/hosts.yml`, and the `gh` token in the OS keyring over D-Bus all reach the leaf. `PDCA_TARGET` / `PDCA_WORKTREE` inherited from the operator's shell also survive. Everything the leaf reads (`brief.md`, `build-notes.md`, `patch.diff`) comes from tracker text and the builder. So a prompt injection reaches a session that can run `gh api -X PUT …/merge` or `git push` with the operator's credential. This breaks the STOP discipline: the driver, not a model, publishes. This is the first half of #853's "Done when": "the leaf's process has no `gh` auth".
- **Success criterion:** On a REAL spawn through `leaves.run_publish`, a command-mode publisher whose argv is a script dumps its own environment to a file. It also runs `gh auth token`, `gh auth status`, the pushes and the `ls-remote` below, and records each exit code. Each of these holds in its own test cell:
  (a) **Forge/git keys are removed, not blanked.** The parent exports `GH_TOKEN`, `GITHUB_TOKEN`, `GH_ENTERPRISE_TOKEN`, `GITLAB_TOKEN`, `GLAB_TOKEN`, `BITBUCKET_TOKEN`, `GITEA_TOKEN`, `FORGEJO_TOKEN`, `SSH_AUTH_SOCK`, `SSH_AGENT_PID`, `SSH_ASKPASS`, `GIT_CONFIG_PARAMETERS`, `GIT_CONFIG_COUNT=1` + `GIT_CONFIG_KEY_0=credential.helper`, `GIT_DIR`, `DBUS_STARTER_ADDRESS`, `PDCA_TARGET`, `PDCA_WORKTREE`. The dump holds none of them under their inherited value. The only `GIT_*` / `GH_*` / `GLAB_*` / `DBUS_SESSION_BUS_ADDRESS` keys present are the ones (b) sets. `PDCA_TARGET` is absent: this child does not set it.
  (b) **The scrub's own keys are set.** `GH_CONFIG_DIR` and `GLAB_CONFIG_DIR` each name an empty directory. `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_SYSTEM` name an empty file. `GIT_CONFIG_COUNT=0`. `GIT_SSH_COMMAND` and `GIT_ASKPASS` are a command that fails. `GIT_TERMINAL_PROMPT=0`. `GIT_ALLOW_PROTOCOL` allows NO transport, including `file`. `DBUS_SESSION_BUS_ADDRESS` names a socket that does not exist.
  (c) **Model-provider keys are untouched.** `ANTHROPIC_API_KEY`, `CLAUDE_CODE_USE_BEDROCK`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`, `GOOGLE_APPLICATION_CREDENTIALS`, `GOOGLE_API_KEY`, `GEMINI_API_KEY`, `OPENAI_API_KEY`, `AZURE_OPENAI_API_KEY` and `HOME` arrive with their parent value, byte for byte.
  (d) **No gh login.** `gh auth token` and `gh auth status` exit non-zero inside the leaf in two setups: with a token in a fixture `hosts.yml` under the parent's real `GH_CONFIG_DIR`, and with a fake Secret Service session-bus socket that serves a token to `gh` OUTSIDE the leaf. Each fixture first proves it CAN log `gh` in without the scrub. No real keyring is touched.
  (e) **No transport.** The real checkout is still granted in this child. Its `origin` is set to a local bare repo fixture. Then `git -C <checkout> push origin HEAD:refs/heads/injected` and `git push <bare path> HEAD:refs/heads/injected` both fail and create no ref in the bare repo. `git ls-remote http://127.0.0.1:<port>/…` against a local HTTP server with a `~/.netrc` fixture fails, and the server receives no request. Each fixture first proves the push or login works without the scrub.
  (f) **Old git.** If `git --version` on PATH reports < 2.32 or can't be read, the leaf is not started. One stderr line names the git found and says how to write the two texts by hand. `publish` then stops with the texts missing, as it does today when the leaf writes nothing. With no git on PATH the leaf starts.
  (g) **The driver still publishes.** `publish.publish` afterwards still commits, pushes and opens the draft PR from the two texts exactly as today. Every existing `tests/test_publish_slice.py` path stays green.
  (h) **The other five leaves are unchanged.** Sign-off, sign-off batch, Act and the two Plan spawns get no `drop_env` and their environments are as today. The publisher still admits the bundle's own checkout: `test_publish_admits_the_bundles_own_checkout` (`tests/test_leaf_workspace_admission.py:203-211`) and `test_no_spawn_admits_a_directory_nobody_named` (`:387-401`) stay green UNCHANGED (child-2 rewrites them).
  Demonstrable by C4-verify on the patch alone.
- **Threat grade (stated, not hidden):** This removes forge and git credentials from the leaf's DEFAULT reach. It stops a confused model and raises the bar for an injected one. Residuals that stay, each listed in the docs 03 publisher paragraph:
  1. `unset GH_CONFIG_DIR DBUS_SESSION_BUS_ADDRESS; gh …` reaches the operator's login again. So do `systemd-run --user`, the macOS Keychain and the Windows Credential Manager.
  2. The driver process still holds `GH_TOKEN`, readable at `/proc/$PPID/environ` by the same user.
  3. A deliberate re-point (`GIT_CONFIG_GLOBAL=$HOME/.gitconfig`, `curl` with a token read from `hosts.yml` / `.netrc`). The leaf keeps Bash (`.claude/agents/publisher.md.jinja:9`) and the operator's `HOME`.
  4. Removal is by NAME. A forge token under an unprefixed name (e.g. `HOMEBREW_GITHUB_API_TOKEN`) survives. Model-provider and cloud keys are not touched by decision (follow-up #929).
  5. Known break, accepted (human, 2026-11-11): the D-Bus scrub also cuts a model CLI login kept in the Secret Service keyring (e.g. codex/gemini set to keyring storage). File-backed logins (`~/.claude/.credentials.json`, `~/.codex/auth.json`) are not affected. Docs name the fix: use a file-backed login for the publisher family.
  6. **Planted config.** Local git needs no transport. So the leaf can write `core.fsmonitor`, `core.hooksPath` or hooks into the real checkout with `git -C <checkout> config …` (pre-allowed by `template/.claude/settings.json:33`). The driver's later publish git calls then run that code with the driver's credential. Not closed here: hardening publish's own git calls is its own follow-up issue. The code comment and docs must NOT claim the checkout is protected because no transport is allowed (v6 had that wrong at `leaves.py:4700-4706` / `docs/03-plan.md:520-521`).
- **Falsifiability:** RED on `main` (`43b112c`), offline, on the operator's host (Linux, git 2.53, gh 2.103.3). The dump holds the parent's `GH_TOKEN`, `SSH_AUTH_SOCK`, the inherited `GIT_CONFIG_*` and `PDCA_TARGET`, and no `GH_CONFIG_DIR`. `gh auth token` succeeds against the fixture `hosts.yml` and the fake keyring bus. The pushes and the `.netrc` login succeed. Cell (c) and the unchanged-admission part of (h) are green before and after: they guard against regressions. The other cells carry the red.
- **Invariant to restore:** No leaf that runs after accept is HANDED a forge credential, a git credential or a git transport with which it could make the publish real (AGENTS.md STOP discipline, `docs/03-plan.md:488`, docs 07 §8.10). Structural, so principle 1.2 applies. Reach is removed from the spawn, not checked at use.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Reproduction:** From `template/` on `origin/main`: `GH_TOKEN=x PYTHONPATH=src python3 -c '…'` drives `leaves.run_publish` with a command-mode publisher whose argv is `sh -c 'env > "$PDCA_BUNDLE/dump"; gh auth status'`. The dump holds `GH_TOKEN=x`.
- **Scope (one logical fix) / out of scope:**
  - `_invoke` can drop named inherited keys (`_inherited_env(drop)` + `drop_env=`), with the overlay applied AFTER the drop. Every leaf spawn passes through it. Only the publisher passes a drop set.
  - `_PUBLISHER_DROP_NAMES`, `_PUBLISHER_DROP_PREFIXES`, `_publisher_drop_keys` (name in the set or starts with a prefix, nothing else), `_publisher_scrub_env`. The lists in code and docs 03 match exactly.
  - `_PUBLISHER_MIN_GIT` + `_publisher_git_refusal`, called from `run_publish` before the spawn.
  - `run_publish`: pass the drop set and the scrub keys. Keep the codex `gh` PATH shim (`:4606-4607`) and the handoff env (`handoff.ENV_ROLE`). The grant stays `_bundle_grant([d], cfg, profile)`.
  - Wording: `_publish_prompt` (`leaves.py:4659-4660`) and the wrapper BODY `agents/publisher.md.jinja:65-66` say `gh` is not authenticated and git has no transport in this session. The checkout citation line is otherwise unchanged.
  - Docs 03 publisher paragraph: the forge/git rule, the exact lists, residuals 1–6.
  - Out of scope: the no-remote copy, `PDCA_TARGET` set to anything, `publish.py` (no #915 hunks), `sweep.py`, `cli.py`, docs 07/08, and the admission contract tests (all child-2). Also out: hardening publish's git calls against planted config (follow-up); any model-provider or cloud key; `_CREDENTIAL_NAME` / `auth_env` / `families.py` / `pdca.toml.jinja` / docs 09 (#929); the guard rules and `git` shim (898); other leaves' environments; the reviewer sandbox (855/916); the vendor-sandbox follow-up; a throwaway `HOME`; LeafRunner (#711, #850); the `release/0.59` backport.
- **Cases:**
  - claude publisher (`native_guard`) → scrubbed, handoff env kept, grant unchanged.
  - codex / other publisher → the same, plus the `gh` PATH shim. The real `gh` resolves, unauthenticated.
  - `generic` family → scrubbed.
  - stub publisher (`mode = "stub"`) → `_stub_publish`, no spawn, unchanged.
  - git < 2.32 / unreadable version → not started (cell f). No git on PATH → starts.
  - the human in the REPL: `gh auth status` → not logged in. `git ls-remote https://github.com/…` → transport not allowed. `/handoff issue_<id>` still works.
  - Fail-closed rule: a forge or git credential or transport the leaf does not provably need to write the two texts is not in its reach. Everything else in the environment is left exactly as the parent had it.
- **External dependencies:** `gh` (cell d and the codex shim run the real binary). Linux Unix-socket D-Bus address format for the fake bus (no-check: environment shape). git ≥ 2.32 on the gate host (no-check: base toolchain. The old-git cell fakes the version on PATH).
- **Test file:** `template/tests/test_leaf_workspace_admission.py` (appended. C4 reverts production hunks and keeps this file). Import only existing API (`from pdca_harness import handoff, leaves, guard, publish`). Assert on the dump, the filesystem and exit codes, never on a new symbol by name. Keep the module's skip count at zero on the gate host.
- **Citations expected:** Do cites `path:line` on `43b112c` for every change. Start from the scrub hunks of `results/issue_897/iteration-v6/patch.diff` (`_inherited_env`, `_PUBLISHER_DROP_*`, `_publisher_drop_keys`, `_publisher_scrub_env`, `_publisher_git_refusal`, the scrub part of `run_publish` / `_publish_prompt`, the scrub cells incl. `_FakeSessionBus`). Leave out every copy, `publish.py`, `sweep.py`, `cli.py` and admission-rewrite hunk. Fix the residual-6 wording. Peer call site: `PDCA_TARGET` handling as `_run_review_sandboxed` (`leaves.py:3326`). This child only drops it.
- **Supersedes:** The v1–v5 credential-name strip and per-family `auth_env` (withdrawn at v5 sign-off). The obsolete v2 criterion in #897's tracker body: judge against this brief.
- **Surfaces:** data
- **Difficulty:** medium
- **Disposition hint:** likely-fix
<!-- pdca:end child-1 -->

<!-- pdca:child child-2 -->
- **Slug:** publisher-grounded-on-no-remote-copy
- **Kind:** bug
- **Defect / goal:** The publisher leaf is granted the REAL target checkout, which has a push-capable `origin`. This is `_bundle_grant([d], cfg, profile)` at `template/src/pdca_harness/leaves.py:4618` @ `43b112c`, justified by the #494 comment at `:4613-4615`. The leaf only needs to read the base and the patch to write `commit-msg.txt` / `pr-description.md`. It does not need a working tree whose remote the driver will push from. This is the second half of #853's "Done when": "no push-capable remote, and the PR is still opened by the driver." Child-1 has already removed the forge/git credentials and transports from the leaf's environment.
- **Success criterion:** On a REAL spawn through `leaves.run_publish`, a command-mode publisher script runs `git -C "$PDCA_TARGET" remote`, `log --oneline -3`, `diff --stat` and records the results. Each of these holds in its own test cell:
  (a) **The copy.** `PDCA_TARGET` names a disposable LOCAL CLONE of the primary. It is built in a fresh `mkdtemp` directory BESIDE the primary (`dir=primary.parent`, never `/tmp`), named `<primary>.pdca-publish-<pid>-*`, with a marker file written before the clone. It is the leaf's only grant: the real checkout is not admitted. `git remote` prints nothing. HEAD is detached at the commit `publish.cut_base(cfg, d)`'s ref resolves to in the primary, WITHOUT a fetch (the base as last fetched. Commit equality with what publish later builds on is NOT promised: publish fetches again at `publish.py:301` / `:497`). `log` shows that commit with its history, as deep as the primary holds it. `patch.diff` is applied UNCOMMITTED, with every path it ADDS visible in `git diff --stat` (intent-to-add). Identity is pinned as `_reviewer_repo` pins it (`leaves.py:2878-2880`). The holder directory is gone after the leaf returns, including on `KeyboardInterrupt` raised during the clone.
  (b) **Base ref, one cell each:** plain → `<base_remote>/<base>`. Recorded `stack-base` + tip outside merge mode → the tip commit. Stack branch / `Stacks on` → `origin/<branch>`. `Onto branch` → `<remote>/<branch>`. The primary checked out on an unrelated branch where the patch does not apply still gets a copy at the resolved base. Asserted on the copy's HEAD commit, not by calling `publish.cut_base` (absent on `main`).
  (c) **Shallow primary.** With a `git clone --depth 1` primary whose `origin/main` has moved past its local branch, the copy is still built at the resolved commit. (a)'s history clause is relaxed: `log` shows the resolved commit, and the copy may be grafted at it. No deepening is required.
  (d) **Fail closed, never fall back to the real checkout.** `cut_base` returns None, or the ref does not resolve, or the patch does not apply → no grant, `PDCA_TARGET` unset, one stderr note naming the ref. Partial-clone primary (`--filter=blob:none`, `origin/main` moved past the checked-out commit) → either a complete, readable copy at the resolved commit or no copy plus the stderr note. NEVER a copy whose blobs are missing (v6 handed one over, `leaves.py:4794`). Target checkout not on disk, or empty `patch.diff` with a real target seeded → no copy, no grant, `PDCA_TARGET` unset.
  (e) **Sweep.** `pdca sweep` removes a marked `.pdca-publish-*` holder whose creator pid is dead, and an empty holder with a dead pid. It leaves a live-pid holder (and counts it), an unmarked non-empty one ("not ours"), and a symlink (never followed).
  (f) **Admission contract, re-pointed.** `test_publish_admits_the_bundles_own_checkout` (`tests/test_leaf_workspace_admission.py:203-211`) asserts the copy, not the checkout. `test_no_spawn_admits_a_directory_nobody_named` (`:387-401`) lets the publisher admit "nothing, or one `<primary>.pdca-publish-*` copy". The other five keep `{target, other}`. The six-spawn count (`_drive_all_six`, `:178-190`) stays green. Module docstring (i) (`:26-27`) is rewritten for the publisher.
  (g) **The driver still publishes.** `publish.publish` (now through #915's `_checkout_base`) still commits, pushes and opens the draft PR exactly as today. Every `tests/test_publish_slice.py` path stays green. Child-1's scrub cells stay green.
  Demonstrable by C4-verify on the patch alone.
- **Threat grade:** This removes the push-capable remote from the leaf's grant. It does NOT stop a leaf with Bash from reaching the real checkout by path. Residual 6 (planted config) from child-1's docs paragraph still stands. The docs 03 sentences this child adds must say so, and must not present the copy as closing it.
- **Falsifiability:** RED on `main`: the publisher admits the real checkout, `PDCA_TARGET` is unset, and no `.pdca-publish-*` directory is ever created. `test_publish_admits_the_bundles_own_checkout` goes red and is re-pointed. Every cell first proves its fixture can produce the forbidden outcome.
- **Invariant to restore:** No leaf that runs after accept is HANDED a push-capable remote. The driver, not a model, pushes and opens the PR. Structural (where the process is grounded), principle 1.2. Fail closed: the copy or nothing, never the real checkout as a fallback (the opposite of `_reviewer_repo`'s best-effort fallback).
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Reproduction:** From `template/` on `origin/main`: `PYTHONPATH=src python3 -m unittest tests.test_leaf_workspace_admission -k publish` shows `_admitted()` is the real checkout, and a command-mode publisher running `git -C <admitted> remote` prints `origin`.
- **Scope (one logical fix) / out of scope:**
  - `PUBLISH_COPY_INFIX` / `PUBLISH_COPY_MARKER`, `_publisher_copy` (clone, remove remotes, detach at the resolved commit, fetch that commit from the primary when the primary is shallow, apply + intent-to-add, pin identity, refuse an incomplete partial-clone copy). Held for the leaf's lifetime and removed after it, including on interrupt.
  - `run_publish`: grant the copy through `_grant_argv` (`leaves.py:1305`) instead of the real checkout. Set `PDCA_TARGET` to the copy through child-1's overlay, or leave it unset when there is no copy. Update the #494 comment (`:4613-4615`).
  - `publish.py`: #915's `_checkout_base` + `cut_base` hunks BYTE FOR BYTE (`results/issue_897/sources/pr915-publish-hunks.diff`, applies cleanly on `43b112c`). `publish.publish` calls `_checkout_base` as in that hunk. `_publish_stacked` unchanged. Accepted cost (human, 2026-11-11): the copied docstring/comment name `integrate.same_wave_clash` / #782. Re-sync or strip at sign-off if #915 changes first.
  - `sweep._publisher_copies` + its call. The `cli.py` sweep help line. Docs 07/08 only for the sweep's new sibling kind.
  - Wording: `_publish_prompt` and the wrapper body `agents/publisher.md.jinja:65-66` cite `$PDCA_TARGET` (the copy), say git has no remote there, and say the copy's HEAD is the base as last fetched with the patch uncommitted on top. Docs 03 publisher paragraph gains the copy sentences.
  - Out of scope: the env scrub itself (child-1); hardening publish's git calls against planted config (follow-up); a primary owned by another user relying on `safe.directory` (gets no copy, fails closed with the note); the guard rules and `git` shim (898); the reviewer sandbox (855/916); the vendor-sandbox follow-up; LeafRunner (#711, #850); the `release/0.59` backport. Do NOT use `_reviewer_repo`'s `git archive HEAD` recipe (`leaves.py:2819`): it drops the history the prompt needs.
- **Cases:** claude publisher → copy via `--add-dir`. codex / other → the same plus the `gh` shim. `generic` family (no grounding flag) → no `--add-dir`, `PDCA_TARGET` still names the copy. stub → unchanged. Every other case is listed in (b)–(e). SIGKILLed driver after the marker is written → the next `pdca sweep` removes the holder once that pid is dead (pid check via `worktree._pid_alive`, `worktree.py:457`).
- **External dependencies:** none (git ≥ 2.32 on the gate host: no-check, base toolchain).
- **Test file:** `template/tests/test_leaf_workspace_admission.py` (appended, plus the (f) rewrites). Fixture work: `_checkout` (`:100-104`) needs one commit on `main` and an `origin/main` ref. `_bundle` (`:127-134`) needs a non-empty patch that applies. Import only existing API (`from pdca_harness import handoff, leaves, guard, publish, sweep`). Assert on the admitted path, the filesystem and exit codes, never on a new symbol by name. Skip count stays zero on the gate host.
- **Citations expected:** Do cites `path:line` on the target branch (child-1's accepted result on top of `43b112c`) for every change. Start from the copy hunks of `results/issue_897/iteration-v6/patch.diff` (`_publisher_copy`, `PUBLISH_COPY_*`, the grant/`PDCA_TARGET` part of `run_publish`, `_publish_prompt(copy=…)`, `sweep._publisher_copies`, `cli.py`, docs 07/08, the copy/base-ref/shallow/interrupt/sweep/admission cells). Replace v6's `publish.py` hunks with #915's if they differ. Add the partial-clone refusal and its cell.
- **Supersedes:** The #494 admission contract for the publisher (`test_leaf_workspace_admission.py:26-27`, contract (iv) at `:387-401`, the comment at `leaves.py:4613-4615`): the publisher now admits the copy or nothing, and the other five are unchanged. `_publish_prompt`'s and the wrapper body's "cite the target source with `git -C <checkout>`": the checkout becomes `$PDCA_TARGET`.
- **Surfaces:** data
- **Difficulty:** high
- **Disposition hint:** likely-fix
- **Depends on:** child-1
<!-- pdca:end child-2 -->
