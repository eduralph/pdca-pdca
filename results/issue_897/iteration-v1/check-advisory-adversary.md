# Adversarial review — issue_897 (publisher spawn holds no host credential)

I re-ran the green leg myself and read the frozen red log. I could not break the red→green
evidence itself. Most of the scrub and copy design also held up. Below are the two places
where a concrete case gets through, one where a built-in family breaks, and what I tried
that did not break.

## Findings

- NEEDS-HUMAN [human] — **`gh auth token` still reaches the operator's keyring under the scrub, so "gh is not authenticated" is overstated.** `template/src/pdca_harness/leaves.py:4680` only points `GH_CONFIG_DIR` at an empty directory. When there is no env token, gh looks for its token in the OS keyring (Secret Service over D-Bus on Linux, Keychain on macOS) without checking `hosts.yml`. I checked this offline with a fake session-bus socket, so I never touched a real keyring. With an empty `GH_CONFIG_DIR` and no `GH_TOKEN`, `gh auth token` (gh 2.103.3) opened a D-Bus `AUTH` connection to that socket. `gh auth status` and `gh api user` did not. Neither `DBUS_SESSION_BUS_ADDRESS` nor `XDG_RUNTIME_DIR` is dropped. The failing case: an operator on a desktop whose `gh auth login` stored the token in the keyring (gh's default when a keyring exists). Inside the leaf, `GH_TOKEN=$(gh auth token) gh pr merge 7` then works. No `unset GH_CONFIG_DIR` and no path knowledge are needed. That contradicts:
  - the prompt (`leaves.py:4845`: "`gh` is not authenticated in this session");
  - the wrapper body (`template/agents/publisher.md.jinja:95`);
  - docs 03 (`docs/03-plan.md:507`: "so `gh` is not logged in");
  - residual (1)'s stated cost (`docs/03-plan.md:524`: needs an `unset`);
  - the brief's "Done when" ("no `gh` auth").

  The test cannot see this. `_LEAF_SCRIPT` (`template/tests/test_leaf_workspace_admission.py:116-121`) and `test_real_spawn_gh_is_not_logged_in` (`:792-802`) only run `gh auth status`, which never asks the keyring, so the test passes for a narrower reason than its name claims. A human has to decide between two options:
  - accept this as residual (1) and reword the prompt, the wrapper and docs 03 (for example "gh has no login configured; its keyring login is still reachable");
  - close it on Linux, for example `DBUS_SESSION_BUS_ADDRESS=disabled:` plus a scratch `XDG_RUNTIME_DIR`. macOS Keychain can't be closed through env vars.

  Either way, the leaf script should also probe `gh auth token` against a fake bus, so the cell can go red. One limit: I proved that gh *tries* the keyring, not that a stored token comes back. The gh source path (`ActiveToken` → `TokenFromKeyring`) says it does.

- NEEDS-HUMAN [impl] — **The cloud-route switch fails open on values Claude Code treats as off.** `template/src/pdca_harness/families.py:175` defines off as only `"", 0, false, no, off`, and `:194` treats every other value as on. Claude Code turns the Bedrock/Vertex route on only for `1`/`true`/`yes`/`on`. I drove the real `_publisher_drop_keys` with `CLAUDE_CODE_USE_BEDROCK` set to `disabled`, `2`, `y` or `enabled`. Each time `AWS_SECRET_ACCESS_KEY` was kept, even though the CLI does not use it. That breaks the brief's "fail-closed rule for anything not listed". Fix: decide "on" from an allow-list (`1`/`true`/`yes`/`on`), not a deny-list. Add a cell beside the `"0"` case in `test_real_spawn_keeps_cloud_credentials_only_on_claudes_cloud_route` (`test_leaf_workspace_admission.py:837-855`).

- NEEDS-HUMAN [human] — **The built-in `gemini` family loses its own Google login route.** `families.py:138` keeps only `GEMINI_`, and `leaves.py:4636` drops `GOOGLE_*` for every family except Claude under `CLAUDE_CODE_USE_VERTEX`. Gemini CLI's Vertex and API-key routes read `GOOGLE_API_KEY`, `GOOGLE_GENAI_USE_VERTEXAI`, `GOOGLE_CLOUD_PROJECT` and `GOOGLE_APPLICATION_CREDENTIALS` (from Gemini CLI's docs, not verified here). So a gemini publisher on those routes starts with no login. This follows the brief's frozen list (`GEMINI_*` only). It does not meet the brief's stated purpose, "so the model CLI still logs in". The workaround is a `[families.gemini] auth_env` override. That override *replaces* the tuple (`families.resolve` → `replace`), so the operator must re-list `GEMINI_` too, and the docs 09 row (`docs/09-configuration-reference.md:187`) doesn't say so. Someone needs to decide whether to add `"GOOGLE_ if GOOGLE_GENAI_USE_VERTEXAI"` (or similar) as a built-in now, or leave it as a release-note item.

- Not a separate item, already covered by the documented "removal goes by name" residual (`docs/03-plan.md:522`): password-manager session keys still reach the leaf. Probing the real drop rule, `BW_SESSION` and `OP_SESSION_<account>` were both kept, and either one unlocks a vault that may hold the forge PAT. If anyone revisits `_CREDENTIAL_NAME` (`leaves.py:4641`), `(^|_)SESSION(_|$)` is a cheap addition.

## Attempted and could not refute

- **Red→green.** I re-ran `tests.test_leaf_workspace_admission` on the patched target: 42 tests, OK. In the frozen red log (`gate-logs/C4-verify.log`), every failure is a publisher cell, failing on an assertion about the dump, the admitted path or the copy. The sign-off, Plan and Act cells stay green there, so the red is aimed at the fix, not caused by import errors. The `.netrc` cell first proves the fixture *can* log in before it asserts the scrub blocks it.
- **Production path.** The real-spawn cells put back the real `_invoke` (`test_leaf_workspace_admission.py:655`) and drive `leaves.run_publish` and `publish.publish` end to end. Both spawn branches pass the dropped environment (`leaves.py:657`, `:671`, `:696`), and `publish.py:62` is the only caller that spawns the publisher. C5's pass ("patch adds no new test file — nothing to assert") is empty: it checked nothing. I checked this by hand instead, and it holds.
- **Shared base helper.** `commit_base_ref` (`publish.py:752`) works out the same ref as the code it replaces at `publish.py:262` (wave tip only outside merge mode, then `origin/<stack_branch>`, then `<base_remote>/<base>`) and at `:483` (`<remote>/<branch>` for `Onto branch`). It has no side effects.
- **Copy edge cases.** A primary that is a linked worktree and a shallow primary both clone, detach and check out under `GIT_ALLOW_PROTOCOL=file`. A commit reachable only from a remote-tracking ref is present in the copy, because a local clone copies the whole object store. A failed copy is removed and leaves no target behind (tested).
- **Regressions.** T3 driver suite: 2980 tests OK (`gate-logs/T3-suite.log`), including the existing `test_publish_slice` paths.

<!-- pdca:leaf-complete -->
