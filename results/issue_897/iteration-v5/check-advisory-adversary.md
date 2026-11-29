# Adversarial review — issue_897 (publisher spawned with no host credential)

**Verdict:** the evidence holds up. I found one concrete login regression the builder can fix, one brief-level gap for a human, and two low-severity notes.

## The evidence (red→green): I could not refute it

- I re-ran the bundle module at `$PDCA_TARGET`. With the patch: `Ran 54 tests … OK`, no skips. In a scratch copy with every production hunk reverted (`git apply -R --exclude='template/tests/*'`): `FAILED (failures=91)`. That matches `gate-logs/C4-verify.log`.
- The tests go through the production code, not a stand-in. `_real_publish` puts the real `_invoke` back (`template/tests/test_leaf_workspace_admission.py:1015`) and calls `leaves.run_publish` (`:1030`). The leaf is a real child process that dumps its own environment.
- Each security cell first shows the fault can happen, so a broken scrub fails it. The fake Secret Service bus serves the token to `gh` outside the leaf. The `.netrc` server receives a login without the scrub. With `file` allowed, the push into the primary succeeds.
- The only new test that passes without the fix is `test_stub_publisher_does_not_spawn`, and that case is "unchanged" by design.
- C5 reported "no new test file — nothing to assert", so that gate checked nothing. The production-path check above covers the gap.

## Findings

- NEEDS-HUMAN [impl] — **Four of the six cloud routes the Claude CLI supports lose their login in the publisher.**
  - `template/src/pdca_harness/families.py:119-120` keeps `AWS_*` only for `CLAUDE_CODE_USE_BEDROCK` and `GOOGLE_*` only for `CLAUDE_CODE_USE_VERTEX`.
  - The installed Claude Code 2.1.322 (newer than the 2.1.319 cited at `families.py:186`) picks its provider from four more switches: `CLAUDE_CODE_USE_FOUNDRY`, `CLAUDE_CODE_USE_ANTHROPIC_AWS`, `CLAUDE_CODE_USE_ANTHROPIC_GOOGLE_CLOUD` and `CLAUDE_CODE_USE_MANTLE`. Its provider chooser in the binary is `ve()`, and each route has its own `CLAUDE_CODE_SKIP_<ROUTE>_AUTH` switch.
  - I drove the real `leaves._publisher_drop_keys` (`leaves.py:4671`, `keep` at `:4680`) with each switch set to `1`:
    - `MANTLE`, `ANTHROPIC_AWS`, `ANTHROPIC_GOOGLE_CLOUD` and `FOUNDRY` all drop `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`, `AWS_BEARER_TOKEN_BEDROCK`, `GOOGLE_APPLICATION_CREDENTIALS` and `AZURE_CLIENT_SECRET`.
    - So an operator on Mantle or Anthropic-on-AWS with SigV4 keys in the environment gets a publisher that can't log in. The same goes for Anthropic-on-Google-Cloud with a service-account file, and for Foundry with an Entra service principal.
  - This is the "must keep logging in" class from the iteration-4 sign-off.
  - Fix:
    - Add conditional entries:
      - `"AWS_ if CLAUDE_CODE_USE_MANTLE"`
      - `"AWS_ if CLAUDE_CODE_USE_ANTHROPIC_AWS"`
      - `"GOOGLE_ if CLAUDE_CODE_USE_ANTHROPIC_GOOGLE_CLOUD"`
      - `"AZURE_ if CLAUDE_CODE_USE_FOUNDRY"`
    - Add one cell per route to `test_real_spawn_keeps_cloud_credentials_only_on_its_clis_cloud_route` (`test_leaf_workspace_admission.py:1307`).
    - Update the built-in list in `docs/09-configuration-reference.md:187` and in `docs/03-plan.md:520-523`.
- NEEDS-HUMAN [human] — **A cloud switch is only seen if it is in the driver's environment.**
  - `families.auth_prefixes` reads the switch from `os.environ` (`leaves.py:4680`). Claude Code also takes `CLAUDE_CODE_USE_BEDROCK` / `CLAUDE_CODE_USE_VERTEX` from the `env` block of its own `settings.json` or the managed settings, which is a common way to set up Bedrock in a company.
  - Failing case: `CLAUDE_CODE_USE_BEDROCK=1` in `~/.claude/settings.json` and `AWS_BEARER_TOKEN_BEDROCK` exported in the shell. The publisher drops the token, and the CLI, which is on Bedrock, can't log in.
  - Gemini CLI probably fails the same way when Vertex AI was picked in its `/auth` dialog (stored in `~/.gemini/settings.json`) rather than through `GOOGLE_GENAI_USE_VERTEXAI=true` (`families.py:149`). I couldn't confirm this: there is no `gemini` binary on this host.
  - The brief itself specifies "set in the parent", so the builder followed it. A human needs to decide between:
    - documenting the limit and the `auth_env` workaround (keep the prefix without a condition), or
    - having the driver also read each CLI's own settings file.
- **Low: a shallow target checkout gets no copy, so the leaf has nothing to cite.** Not tagged; it can ride along with the fix above.
  - `leaves.py:4794` clones the primary with `git clone`. For a shallow source, git ignores `--local` and fetches only `refs/heads/*`. So when `origin/main` has moved past the local branch (the normal state, since lanes fetch into the shared refs), the commit resolved at `:4785` isn't in the clone.
  - I reproduced it with the real `run_publish`: `git checkout: fatal: unable to read tree (db66927…)`, then "no copy … no $PDCA_TARGET". This is fail-closed as designed, but it is worse than today, where the leaf reads the real checkout.
  - A cheap fix: fetch `<sha>` from the primary into the copy (the build already allows `file`) before the checkout.
  - The same kind of loss, reasoned but not run: a primary owned by another user that relies on `safe.directory` in `~/.gitconfig` fails at `:4785`, because the build environment empties the global config. Passing `-c safe.directory=<primary>` would fix it.
- **Low (docs): "nothing in the leaf reaches the session bus" (`docs/03-plan.md:528-529`) is a little too strong.** Not tagged.
  - From the scrubbed environment, `systemd-run --user …` still reaches the user manager through `$XDG_RUNTIME_DIR/systemd/private`.
  - I checked that the transient unit it starts does not get the leaf's dead `DBUS_SESSION_BUS_ADDRESS` (it saw an empty value). A `gh` started that way would find `/run/user/<uid>/bus` by itself.
  - I did not run `gh` there, because that would touch the real keyring.
  - It takes a deliberate step, so the threat grade holds. It belongs in the residual list next to the `unset` line at `:568`.

## Attempts I could not make work (the fix held)

- **Overlay undoing the drop:** `guard.shim_env` adds only `PATH` (`guard.py:57-58`), and `handoff.session` adds only role and state (`handoff.py:507`). `_invoke` drops keys first and applies the overlay after.
- **Re-allowing a transport:** `-c protocol.file.allow=always -c protocol.allow=always push <primary>` under `GIT_ALLOW_PROTOCOL=none` still fails with `transport 'file' not allowed`, and no ref was written.
- **Memory cap breaking under the dead bus:** a `[driver].leaf_memory_max` wraps every leaf in `systemd-run --user --scope`. It still exits 0 with the dead bus address (systemd 259), because it uses the private socket.
- **Base-ref refactor:** `commit_base_ref` matches the old inline code at `publish.py:261-262` and in `_publish_stacked`. `Onto branch` returns earlier there, so the helper's first branch is only reached from the copy.
- **Partial clone (`--filter=blob:none`) primary:** the copy builds, `diff --stat` is right, and `blame` works.
- **Interrupts and the sweep:** the copy is removed in a `finally` that also runs on Ctrl-C. Before the clone, the sweep needs the marker file (or an empty directory) plus a dead pid, and it never follows a symlink.

Side effect to note: importing the target's package for these runs wrote a gitignored `__pycache__/` under `target/template/src/pdca_harness/`. It is inside this run's sandbox, which the harness removes. I set `PYTHONDONTWRITEBYTECODE=1` after that.

<!-- pdca:leaf-complete -->
