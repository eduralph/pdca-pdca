# Build notes — issue 897 (child-1 of #853): the publisher leaf holds no host credential

Target: `eduralph/pdca-harness @ main`, built in the lane worktree
`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0` at `a36826c` (the bundle's
`stack-base-tip`). All `path:line` cites below are on that tree with the patch applied.

## What changed, and where

**The drop capability every leaf spawn passes through.**
`_invoke` gains `drop_env` (`template/src/pdca_harness/leaves.py:602`) and builds the
spawn's environment as `{**_inherited_env(drop_env), **(env or {})}`
(`leaves.py:657`, helper `leaves.py:583-586`). Before, `leaves.py:644` was
`{**os.environ, **env}`: an overlay could add or blank a key, never remove one. With
neither argument given the spawn still inherits unchanged (`run_env = None`), so every
other leaf is byte-identical.

**What the publisher may not inherit** (`leaves.py:4626-4643`):
- by name, never kept: `SSH_AUTH_SOCK`, `SSH_AGENT_PID`, `SSH_ASKPASS`,
  `SSH_ASKPASS_REQUIRE`, `PDCA_TARGET`, `PDCA_WORKTREE`;
- by prefix, never kept: `GIT_`, `GH_`, `GITHUB_`, `GITLAB_`, `GLAB_`, `BITBUCKET_`,
  `GITEA_`, `FORGEJO_`;
- by prefix, unless the family's `auth_env` keeps them: `AWS_`, `GOOGLE_`;
- by name shape, unless `auth_env` keeps them: `_CREDENTIAL_NAME`
  (`leaves.py:4641-4643`), widened from v2 so the brief's `_TOKEN`, `_SECRET`,
  `_PASSWORD`, `_KEY`, `_CREDS`, `_JWT`, `_BEARER`, `_PW`, `_OAUTH`, `_PRIVKEY`,
  `_API_KEY` all match (v2 missed `_CREDS`, `_JWT`, `_BEARER`, `_PW`, `_OAUTH`,
  `_PRIVKEY`). `PWD` itself does not match (only `_PWD`).

`_publisher_drop_keys` (`leaves.py:4646-4665`) applies those, reading the keep list
from `families.auth_prefixes` (`families.py:178-197`).

**The scrub keys** (`_publisher_scrub_env`, `leaves.py:4668-4692`): `GH_CONFIG_DIR`
and `GLAB_CONFIG_DIR` name fresh empty dirs; `GIT_CONFIG_GLOBAL` and
`GIT_CONFIG_SYSTEM` name one empty file; `GIT_CONFIG_COUNT=0`; `GIT_SSH_COMMAND` and
`GIT_ASKPASS` are `false`; `GIT_TERMINAL_PROMPT=0`; `GIT_ALLOW_PROTOCOL=file`. They
live in a `TemporaryDirectory` for the leaf's lifetime (`leaves.py:4771-4773`).

**The copy** (`_publisher_copy`, `leaves.py:4695-4757`): no patch / empty patch / no
checkout on disk → `None` with no note. Otherwise: `publish.commit_base_ref(cfg, d)`,
`rev-parse --verify` in the primary (no fetch), `tempfile.mkdtemp(dir=primary.parent)`
(`leaves.py:4739`), `git clone -q --no-checkout <primary> <copy>` (`:4741`), every
remote removed (`:4742-4743`), `checkout --detach <sha>`, identity and signing pinned
like `_reviewer_repo` (`:4745-4748`, cf. `leaves.py:2893-2895` on this tree), then
`git apply` uncommitted (`:4749`). Any failure → one stderr note naming the ref, the
half-made clone removed, `None`. Every git step runs under the scrubbed env.

**`run_publish`** (`leaves.py:4760-4794`): keeps the shim composition as it was
(`profile` / `guard.shim_env`), adds scrub + drop + copy; overlay is
`{shim, handoff env, scrub}` plus `PDCA_TARGET=<copy>` only when there is one; the
grant is `_grant_argv([copy])` (`:4789`) instead of `_bundle_grant`; the copy is
removed in a `finally` (`:4790-4792`).

**The prompt** (`_publish_prompt`, `leaves.py:4797` on): names `$PDCA_TARGET` and the
copy's path, says HEAD is the base AS LAST FETCHED with the patch UNCOMMITTED on top,
says it is not the tree the driver commits onto, and says `gh` is not authenticated
and git has no credential or remote. With no copy it says `$PDCA_TARGET` is unset and
to cite only the bundle's files.

**One base-ref helper** (`publish.commit_base_ref`, `template/src/pdca_harness/publish.py:752-773`):
`Onto branch` → `<remote>/<branch>`; else recorded `wave_tip` (not in merge mode);
else `origin/<stack branch>`; else `<base_remote>/<base>`. Called by `publish.publish`
(`publish.py:262`, replacing the inline `if cut_from_tip … else …` at the old
`:261-265`), by `_publish_stacked` (`publish.py:483`, replacing `f"{remote}/{branch}"`)
and by the copy. The fetches stay where they were, in the push plans.

**`families.py`**: new field `auth_env` (`families.py:93`) with built-ins
claude `("ANTHROPIC_", "CLAUDE_", "AWS_ if CLAUDE_CODE_USE_BEDROCK", "GOOGLE_ if CLAUDE_CODE_USE_VERTEX")`
(`:117-118`), codex `("OPENAI_", "CODEX_")` (`:132`), gemini `("GEMINI_",)` (`:138`),
generic `()`. `auth_prefixes` (`:178-197`) parses entries, treats a one-string
override as one entry, and treats a switch set to `""`, `0`, `false`, `no` or `off` as
not set.

**Docs / role prompt**: `template/agents/publisher.md.jinja:65-72` and `:95-96`
(the BODY file, not the frontmatter wrapper); `docs/03-plan.md:496-531` (what the
publisher is handed, and the residuals); `docs/09-configuration-reference.md:187`
(`auth_env` row).

## The four adjustments and two fixes the brief asked for on top of v2

1. **Bedrock/Vertex-conditional keep.** Done as data: `"<PREFIX> if <SWITCH>"` entries
   in claude's `auth_env`. I rejected hard-coding `CLAUDE_CODE_USE_BEDROCK` in
   `leaves.py`: that is exactly the `family == "claude"` branch families.py's docstring
   (`families.py:1-19`) says moved into data. It also makes the rule overridable: a
   custom family can write `auth_env = ["MYCLI_", "AWS_ if MYCLI_USE_BEDROCK"]`. Cost:
   one 18-line function in families.py. A codex publisher with
   `CLAUDE_CODE_USE_BEDROCK=1` still loses `AWS_*` (test cell).
2. **Clone `dir=primary.parent`.** `leaves.py:4739`. v2 cloned into a `/tmp` scratch
   dir, which loses the hardlinks whenever `/tmp` is a different filesystem (tmpfs).
   Name prefix `<repo>.pdca-publish-` — visible on purpose, so a leftover after a
   SIGKILL is recognisable; it does not contain `.pdca-wt`, so no worktree scan or the
   lane-worktree test (iii) can mistake it.
3. **"As last fetched."** In the prompt, the wrapper body, `_publisher_copy`'s and
   `commit_base_ref`'s docstrings, and docs 03. v2 said "the base the driver will
   commit onto", which is false when upstream moved (publish fetches at
   `publish.py:298` and `_pinned_base` fetches again).
4. **Threat-grade residuals in docs 03.** `docs/03-plan.md:519-531`: by-name removal is
   incomplete; `unset GH_CONFIG_DIR` falls back to the keyring login; the driver's
   `GH_TOKEN` in `/proc/$PPID/environ`; a deliberate re-point under the kept `HOME`.
5. **`_CREDENTIAL_NAME` widening** — above.
6. **Empty-patch fixture fix.** `test_publish_of_an_empty_patch_has_no_copy`
   (`test_leaf_workspace_admission.py:591`) uses the bundle's own seeded target, and
   ends by showing the SAME checkout yields a copy once the bundle has a patch, so the
   empty patch is provably the only reason for no copy.

## Decisions a reviewer might question

- **`auth_env` can never keep the forge or git groups.** The brief's text reads
  "credential-like … EXCEPT the family's own login keys". I made `GIT_*`, `GH_*`,
  `GITHUB_*`, `GITLAB_*`, `GLAB_*`, `BITBUCKET_*`, `GITEA_*`, `FORGEJO_*` and the SSH
  agent un-keepable even by an override: a family that logs in with `GH_TOKEN` (a
  Copilot-style CLI) would otherwise hand the publisher the push credential the whole
  fix removes. Cell: `test_an_auth_env_override_never_keeps_a_forge_credential`
  (`:829`). Documented in the docs 09 row. If the human wants that escape hatch, it is
  a one-line change in `_publisher_drop_keys` (move the prefix check below the keep
  check) — but it would re-open the invariant.
- **Extra drop prefixes beyond the brief's list** (`GIT_` wholesale, `BITBUCKET_`,
  `GITEA_`, `FORGEJO_`), carried from v2 under the brief's fail-closed rule. `GIT_`
  wholesale matters: `GIT_DIR` / `GIT_WORK_TREE` could re-point `git -C "$PDCA_TARGET"`
  at the real repo, and `GIT_CONFIG_PARAMETERS` could add a helper.
- **Gemini keeps only `GEMINI_`**, codex only `OPENAI_` and `CODEX_` (as the brief
  lists; I dropped v2's `GOOGLE_` for gemini and `AZURE_OPENAI_` for codex). A gemini
  user on `GOOGLE_API_KEY` or Vertex must add it to `[families.gemini] auth_env`.
- **`.git` check before `rev-parse`** (`leaves.py:4736-4737`): a target dir that is
  not itself a repo but sits inside one would otherwise resolve the ref in the
  enclosing repo.
- **Scrub dirs stay in the system temp dir.** "Never `/tmp`" in the brief is about the
  clone (hardlinks); the scrub only needs two empty dirs and an empty file.
- **Not taken from v2** (child-2's, 898, or outside the brief's file list): `guard.py`
  (the `git` shim), `builder_guard.py`, `test_guard_shim.py`, `AGENTS.md`,
  `template/AGENTS.md.jinja`, docs 04, docs 08, `template/docs/INTEGRATION.md.jinja`,
  `template/pdca.toml.jinja`. The `pdca.toml.jinja` `[families.mycli]` comment block
  could list `auth_env` too; left out because the brief did not name that file and it
  is a template-owned config file under `copier update`.

## Alternatives rejected (with cost)

- **`_reviewer_repo`'s `git archive HEAD` recipe** (`leaves.py:2879`): the brief rules
  it out — it takes the lane's HEAD as base and drops history (`git log`, full hashes).
- **`git worktree add` off the primary:** a linked worktree shares the primary's
  `.git/config`, so `origin` (and any credential helper in the repo's local config)
  stays reachable from the copy; `git remote remove` in it would remove the PRIMARY's
  remote. Fails "no remote" outright.
- **Guarding instead of removing** (a probe that refuses `git push` / `gh` in the
  leaf): that is child-2's guard, and the brief's invariant says reach must be removed,
  not checked.

## The test (`template/tests/test_leaf_workspace_admission.py`)

Fixture changes: `_checkout` (`:231-244`) now gives every checkout `main` with two
commits, an `origin` remote at `https://127.0.0.1:9/…` (refused at once, offline) and
`origin/main`; `_bundle` (`:310-322`) takes `patch=` and `brief_lines=`;
`_publishable` (`:324-327`) is a bundle with a patch that applies. The fake `_invoke`
(`:216-222`) also records what the copy holds while the leaf "runs" (it is gone after).

Recording-seam cells (grant, `PDCA_TARGET`, handoff, base ref, fail-closed):
`:424`, `:447`, `:464`-`:553` (plain base; primary on an unrelated branch where the
patch does NOT apply; remote-tracking ref ahead of every branch; as last fetched with
upstream really ahead and no fetch; wave tip; merge-mode wave; stack-base no tip;
`Stacks on`; `Onto branch`), `:565` / `:575` (fail closed, ONE note naming the ref, no
leftover dir), `:591`, `:607`, `:614` (generic: copy + scrub, no `--add-dir`), `:624`
(stub: no spawn). Re-pointed: `test_publish_admits_the_bundles_own_checkout` →
`test_publish_admits_a_no_remote_copy_never_the_checkout` (`:424`); the six-spawn
driver `_drive_all_six` now publishes a patched bundle; `(iv)` allows the publisher's
copy (`:1147-1166`); the no-widening test also asserts no copy and a scrubbed overlay
(`:1121`). Docstring (i) rewritten for the publisher, (viii) added.

Real-spawn cells (the leaf's ACTUAL environment, via the real `_invoke`; the script is
`_LEAF_SCRIPT`, which dumps `env` and runs `git -C "$PDCA_TARGET" remote`,
`log --oneline -3`, `diff --stat` and more): `:736` (claude interactive, generic
interactive, generic headless), `:761` (no copy: inherited `PDCA_TARGET` removed), `:773`
(codex: the `gh` shim still first on PATH, real gh unauthenticated), `:792` (real `gh
auth status` → not logged in), `:804` (each family keeps its own login and no other's;
`[families.mycli] auth_env` as a list and as one string), `:829`, `:837`
(Bedrock/Vertex on, off, `=0`, and codex with the claude switch), `:857` (`.netrc`
against a local HTTP server — first proves this git DOES send the netrc login with no
config, else skips), `:899` (the real checkout untouched), `:911` (the issue's "done
when": `publish.publish` end to end; the leaf holds no token and no remote, then the
driver pushes to a real local bare origin and runs `gh pr create --draft` holding the
driver's `GH_TOKEN`; `gh` is a recording stand-in on PATH because the host API is the
external service, not production code).

### A leak I found in my own test, and fixed

My first red-leg run printed the leaf's WHOLE environment in an `assertNotIn(key, env)`
failure message. On the red leg that environment is the real one of whoever runs the
gate — on this host it included a live `CLAUDE_CODE_MESSAGING_TOKEN`. Gate logs are kept
in the bundle (`gate-logs/`). Every assertion over the env, `git config` output or `gh`
output now names keys only (`_assert_reached`, `_assert_gh_not_logged_in`, the comment at
`_assert_holds_no_credential`). The re-run red log has no environment dump (checked: no
`LS_COLORS` / `DBUS_SESSION` / `CLAUDE_CODE_MESSAGING_TOKEN` lines). The earlier log in
the worktree's ignored `.cache/c4.log` was overwritten by the clean run. Act candidate: a
test that captures a real child environment must never `assertIn` over it.

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes.** `./engine/scripts/run-verify.sh` (the C4 gate, run with
  `PDCA_BUNDLE` / `PDCA_WORKTREE` set) reverts the production hunks and keeps the test:
  green leg `Ran 42 tests … OK`; red leg `Ran 42 tests … FAILED (failures=41)`, 0 errors,
  no `_FailedTest` (the module imports only `handoff, leaves, publish, worktree`, all
  existing). Result line: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  The red messages are the brief's falsifiability: `GH_TOKEN reached the leaf (removed,
  not blanked)` on every real spawn, and the real checkout admitted
  (`'/tmp/…/repo' unexpectedly found in ['/tmp/…/repo']`). The worktree was restored to
  exactly `patch.diff` afterwards (`cmp` clean).
- **(b) Production path? Yes.** The real-spawn cells call `leaves.run_publish` with the
  ORIGINAL `_invoke` restored (`_real_publish`, `leaves._invoke = self._orig_invoke`),
  so the drop, scrub, copy, grant and a real `subprocess.run` of the leaf all run. The
  end-to-end cell calls `publish.publish`, which calls `_ensure_texts` →
  `leaves.run_publish` → the real spawn, then the real git push. The only stand-ins are
  the leaf's program (a shell script instead of a model CLI — the brief's "stub
  publisher leaf") and the host's `gh pr create`.
- **(c) Fixture includes the fault? Yes.** The parent environment exports `GH_TOKEN`,
  `GITHUB_TOKEN`, `GITLAB_TOKEN`, `SSH_AUTH_SOCK`, a `GIT_CONFIG_COUNT` credential
  helper, `AWS_SECRET_ACCESS_KEY`, `GIT_DIR`, the operator's `GH_CONFIG_DIR`, an
  inherited `PDCA_TARGET` pointing at the real checkout, plus one key per credential
  suffix, and a parent `GIT_SSH_COMMAND` / `GIT_ASKPASS` that leaves a mark if run. Every
  fixture checkout has a push-capable `origin`; in the end-to-end cell that origin is a
  real bare repo the driver DOES push to. The `.netrc` cell proves the fixture can log
  in without the scrub before asserting the leaf cannot. The "as last fetched" cell
  proves upstream really is ahead before asserting the copy did not fetch it.

## Verification runs (all on this host, Python 3.14.4, git 2.53.0, gh 2.103.3)

- Module: `cd template && PYTHONPATH=src python3 -m unittest tests.test_leaf_workspace_admission`
  → 42 OK, none skipped (the `gh` and `.netrc` cells ran).
- C4 gate script → PASS (above), run three times as the test was tightened; last run
  after the final test edit.
- Full offline driver suite (`python3 -m unittest discover -s tests` from `template/`)
  → `Ran 2980 tests … OK (skipped=2)`. Run before the last two test-only edits
  (assertion messages, no behaviour change); the C4 green leg re-ran the module after them.
- Related modules (`test_publish_slice`, `test_families`, `test_handoff_reap`,
  `test_flow_publish_raise_after_push`, `test_integrate_bundle_base`,
  `test_guard_shim`) → 177 OK. Every existing `test_publish_slice.py` path is green,
  including `PublisherGuard` (claude not shimmed, codex shimmed).
- Root suite: see the line appended at the end of this file.
- Docs: `docs/publishing/tools/lint_docs.py` → OK; `render_site.py --check` → link audit
  OK; the two new anchors (`09-configuration-reference.html#familiesname`,
  `03-plan.html#stop-discipline`) exist in the rendered site.
- Commit-readiness: the target has no formatter, no linter config and no active git
  hooks (only DCO sign-off, which `publish` adds with `commit -s`). `git diff --check`
  clean; `py_compile` clean; new lines are within the files' existing widths (tests up
  to 99 chars; the suite already has 113).

## For the human at sign-off

- **External dependency:** only `gh`, which the brief lists and which is installed; no
  undeclared dependency was needed.
- **Release-note items** (release notes live on the tag, `docs/10-upgrading-an-instance.md:71`,
  so nothing in the patch): (1) the publisher leaf now loses every inherited variable
  named like a credential; a custom family whose model login reads like one must declare
  it in `[families.<name>] auth_env`; (2) a gemini publisher on `GOOGLE_API_KEY` /
  Vertex must add `GOOGLE_` there; (3) `$PDCA_TARGET` in a publisher session is a
  throwaway clone beside the checkout (`<repo>.pdca-publish-XXXX`), removed when the
  leaf ends — a killed session can leave one behind, safe to delete.
- **Residuals** (named in docs 03, not this child's): `unset GH_CONFIG_DIR; gh …`; the
  driver's `GH_TOKEN` in `/proc/$PPID/environ`; deliberate re-points under the kept
  `HOME`. The vendor-sandbox follow-up is to be filed at sign-off after 855.

- Root suite (`python3 -m tests.run_root_suite` with the instance venv, which has copier):
  `Ran 52 tests … OK` — `root suite OK: 52 executed, 0 skipped`, run on the final tree.
