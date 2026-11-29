## Summary
**User impact:** After you accept a fix, the session that writes the commit message
and PR text runs with your full GitHub and git login. That session reads text taken
from the issue tracker and from the build step. If that text carries hidden
instructions, the session could push a branch or merge a PR as you, before you have
reviewed anything. Only the driver is supposed to publish, and only as a draft.

This PR starts that session without your forge and git logins and without any way
for git to push or fetch. The driver still pushes the branch and opens the draft PR
itself, exactly as before.

Reported in [#931](https://github.com/eduralph/pdca-harness/issues/931). This is the
first half of #853 ("the leaf's process has no `gh` auth").

## What to look at
- **The core change:** a leaf can now be started with named variables *removed* from
  the environment it inherits. Before, the driver could only add or overwrite
  variables, never take one away. Only the publisher uses this; the other five
  leaves start exactly as they do today.
- **What the publisher loses:** forge tokens (`GH_TOKEN`, `GITHUB_TOKEN`, GitLab,
  Bitbucket, Gitea, Forgejo, and four CI job tokens), the SSH agent, every inherited
  `GIT_*` variable, and an inherited `PDCA_TARGET` / `PDCA_WORKTREE`. `gh`, `glab`
  and `git` are pointed at empty config, the OS keyring is cut off, and git is
  allowed no transport at all.
- **What it keeps:** the model CLI's own login, cloud keys and `HOME`, byte for byte.
- **New refusal:** on a git older than 2.32 the publisher session is not started.
  Publish stops with the two texts missing and prints one line saying how to write
  them by hand. That old git ignores the empty config files and would read your
  `~/.gitconfig` and its credential helper again.
- **Try it:** with a command-mode publisher whose command is
  `sh -c 'env > "$PDCA_BUNDLE/dump"; gh auth status'`, run publish with
  `GH_TOKEN=x` exported. Before this PR the dump holds `GH_TOKEN=x` and `gh` is
  logged in. After it, `GH_TOKEN` is gone and `gh auth status` fails.

## Root cause
`_invoke` built the leaf's environment as `{**os.environ, **env} if env else None`
(`template/src/pdca_harness/leaves.py:644` on `main`), which can add keys but never
drop one, and `run_publish` (`leaves.py:4600-4621` on `main`) handed it nothing to
take away. On the path where the handoff session fails to register (`env` empty),
the leaf got the whole parent environment unchanged.

## Fix
- `_inherited_env` / `_leaf_env` and a new `drop_env=` argument on `_invoke`: the
  drop happens first, then the overlay goes on top. A drop set works even when the
  overlay is empty or `None`.
- `_PUBLISHER_DROP_NAMES` / `_PUBLISHER_DROP_PREFIXES` and `_publisher_drop_keys`:
  the exact list of names and prefixes removed. Nothing else is touched.
- `_publisher_scrub_env`: empty `GH_CONFIG_DIR` / `GLAB_CONFIG_DIR`, an empty file
  for `GIT_CONFIG_GLOBAL` / `GIT_CONFIG_SYSTEM`, `GIT_CONFIG_COUNT=0`,
  `GIT_SSH_COMMAND` / `GIT_ASKPASS` set to `false`, `GIT_TERMINAL_PROMPT=0`, an empty
  `GIT_ALLOW_PROTOCOL`, and a `DBUS_SESSION_BUS_ADDRESS` naming a socket that does
  not exist. Just removing that last variable is not enough, because `gh` then finds
  `/run/user/<uid>/bus` on its own.
- `_publisher_gits` / `_publisher_git_refusal`: find each git the leaf's shell would
  run for `git` (including the Windows `PATHEXT` lookups) and ask its version with
  the leaf's own final environment. A failed, malformed or oversized version counts
  as too old. Each version number may be at most nine digits, so `int()` can never
  raise on it.
- `run_publish` passes the drop set and the scrub keys. It keeps the codex `gh`
  PATH shim, the handoff env, and the same checkout grant.
- The publisher prompt and its agent wrapper now tell the session that `gh` is not
  logged in and git has no transport.
- `docs/03-plan.md` gets a new paragraph, "What the publisher leaf is handed". It has
  the exact lists (matching the code) and the eight things that stay in reach:
  deliberately unsetting the scrub variables, the driver's own environment, a
  re-point under `HOME`, tokens under other names, model CLIs that keep their login
  in the keyring, planted config in the checkout (hardening publish's own git calls
  is #933), the loss of a global `safe.directory`, and no native Windows test run.

This narrows default reach; it is not a sandbox. The lost `safe.directory` was
accepted on purpose. Where the checkout belongs to another user (a container mount,
a shared checkout), run the publisher as the checkout's owner. Copying your config
into the scrub file would reopen what this closes.

## Verification
Line numbers are on `main` (`f8ca4d5`) with this patch applied; the patch applies
cleanly there.

- **Claim:** a drop set takes effect whatever the overlay is, including when it is
  empty or `None`.
  **Checked:** `template/src/pdca_harness/leaves.py:583-596` (`_inherited_env`,
  `_leaf_env`) and `:667` (`run_env = _leaf_env(env, drop_env)`).
  **Test:** `test_publisher_is_scrubbed_when_handoff_registration_fails`
  (`template/tests/test_leaf_workspace_admission.py:1482`).
- **Claim:** the publisher holds none of the inherited forge or git keys, and only
  the scrub's own `GIT_*` / `GH_*` / `GLAB_*` keys are set.
  **Checked:** `leaves.py:4642-4658` (drop lists), `:4677` (`_publisher_drop_keys`),
  `:4692-4734` (`_publisher_scrub_env`).
  **Test:** `test_publisher_holds_none_of_the_forge_or_git_keys_it_inherits` (`:1000`),
  `test_publisher_points_gh_glab_and_git_at_nothing` (`:1015`).
- **Claim:** model-provider keys, cloud keys and `HOME` arrive unchanged.
  **Test:** `test_publisher_keeps_every_model_provider_key_and_home_byte_for_byte`
  (`:1024`).
- **Claim:** `gh` has no login, neither from a `hosts.yml` nor from the OS keyring.
  **Test:** `:1033` and `:1059`. The keyring cell uses a fake Secret Service on a
  local socket (`_FakeSessionBus`, `:660`), so no real keyring is touched. Each
  fixture first proves `gh` *does* log in without the scrub.
- **Claim:** git cannot push to the checkout's origin or to a local path, and cannot
  send a `~/.netrc` login over HTTP.
  **Checked:** `leaves.py:4733` (`GIT_ALLOW_PROTOCOL` empty).
  **Test:** `:1090` (no ref is created in the bare repo) and `:1115` (the local HTTP
  server gets no request).
- **Claim:** on git < 2.32, or an unreadable version, the leaf does not start and
  publish stops with the texts missing; with no git on PATH it starts.
  **Checked:** `leaves.py:4660-4672` (minimum version, version pattern),
  `:4737-4824` (lookup and refusal), `:4855-4860` (refusal in `run_publish`).
  **Test:** `:1210`, `:1241` (oversized version numbers), `:1261`, `:1294` (Windows
  lookups driven on Linux), `:1327`, `:1378`, `:1393`.
- **Claim:** the driver still commits, pushes and opens the draft PR.
  **Test:** `test_the_driver_still_pushes_and_opens_the_pr_after_a_scrubbed_leaf`
  (`:1401`); all of `tests/test_publish_slice.py` stays green.
- **Claim:** the other five leaves are unchanged.
  **Test:** `test_the_other_five_leaves_still_inherit_the_parents_environment`
  (`:1450`): their dump still holds the parent's `GH_TOKEN`, `SSH_AUTH_SOCK` and
  `PDCA_TARGET`, and none of the scrub keys.
- **Red → green:** all new cells are in a new `PublisherLeafEnvironment` class
  (`:790`) that calls the real `_invoke` and the real `run_publish`, not a fake. With
  the production changes reverted and the tests kept, 71 checks fail. With the patch,
  all 34 tests in the module pass with zero skips. The full offline suite passes
  (3003 tests), and the docs check passes.
- **Not exercised:** a native Windows run. The Windows git lookup is tested on Linux
  by handing the leaf a Windows `PATHEXT`; the docs list this as a known gap.

Fixes #931
