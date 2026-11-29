# Adversarial review: issue_897 (round 4)

**Verdict:** I could not break the red→green proof or the scrub as tested. I did find one claim that goes further than the code and the test back up: "`gh` is not logged in" is false for `gh auth token`. I also found two cases where the scrub drops too much, one where it keeps too little for Gemini, and one residual that the docs leave out.

## Evidence, re-run

- I re-ran C4 on a sandbox copy of `$PDCA_TARGET`. With the patch, `tests.test_leaf_workspace_admission` passes all 51 tests. With `template/src`, `docs` and `template/agents` reverted, it fails 69 subtests. The failures are assertions (no copy, `GH_TOKEN reached the leaf`), not import errors. This matches `gate-logs/C4-verify.log`.
- C5's "pass" checked nothing: its log says `patch adds no new test file — nothing to assert`. So I checked by hand. The real-spawn cells go through `leaves.run_publish` (`template/tests/test_leaf_workspace_admission.py:755`) with the real `_invoke` restored (`:741`). The driver cell goes through `publish.publish` (`:1094`). No test runs a copy of production code.

## Findings

- NEEDS-HUMAN [human] — **`gh auth token` still reaches the operator's keyring login inside the scrubbed session. No `unset` is needed.**
  - **Probe:** I ran gh 2.103.3 with the publisher's settings: an empty `GH_CONFIG_DIR` and a throwaway HOME. I pointed `DBUS_SESSION_BUS_ADDRESS` at a socket I was listening on. `gh auth status` and `gh api user` never touched the bus; they read the empty config and stop. `gh auth token` did connect to the bus, to ask the Secret Service keyring (the desktop password store) for the token. That keyring is where `gh auth login` stores the token by default.
  - **Why the leaf can reach it:** the leaf keeps `DBUS_SESSION_BUS_ADDRESS` and `XDG_RUNTIME_DIR`, since neither is dropped. On macOS, gh reads the Keychain with no environment variable involved at all.
  - **Consequence:** on an operator machine that uses keyring storage, `T=$(gh auth token); GH_TOKEN=$T gh api -X PUT repos/<o>/<r>/pulls/<n>/merge` should work from inside the leaf. I did not touch a real keyring to prove that last step.
  - **Texts this contradicts:** `docs/03-plan.md:519` ("so `gh` is not logged in"), `docs/03-plan.md:544` (says an `unset GH_CONFIG_DIR` is needed), the prompt at `template/src/pdca_harness/leaves.py:4889`, and the wrapper at `template/agents/publisher.md.jinja:95`.
  - **Why the test misses it:** the leaf script only runs `gh auth status` (`template/tests/test_leaf_workspace_admission.py:155`), and `_assert_gh_not_logged_in` (`:920-924`) only checks that. `gh auth status` never asks the keyring.
  - **No clean env-only fix:** blanking the bus also breaks the `systemd-run --user --scope` memory cap, which runs in the same env (`leaves.py:653-654`), and any codex login stored in the keyring. It does nothing on macOS.
  - **Human call:** either accept this as a residual and correct the three texts, or move it into the vendor-sandbox follow-up. Either way, the leaf script should also run `gh auth token`, so the test actually backs the "not logged in" claim.

- NEEDS-HUMAN [impl] — **Building the copy ignores the operator's `safe.directory`, so a checkout owned by another uid gets no copy at all.**
  - **Cause:** `_publisher_copy` runs every git step with `GIT_CONFIG_GLOBAL` / `GIT_CONFIG_SYSTEM` pointing at the empty file (`template/src/pdca_harness/leaves.py:4747`, from `:4696-4697`). That throws away a `safe.directory` entry in `~/.gitconfig`, which operators use to allow a checkout owned by another uid (a devcontainer bind mount, a root-run container, a shared checkout).
  - **Repro (git 2.53, `GIT_TEST_ASSUME_DIFFERENT_OWNER=1`):** with an operator config holding `safe.directory=*`, `rev-parse --verify HEAD^{commit}` passes. Under the empty config, it fails with `detected dubious ownership` (rc 128), and so does `clone --no-checkout` (`:4763`, `:4766`).
  - **Effect:** the fail-closed path (`:4787-4791`) then gives the leaf no target at all. Before this patch, the leaf read the real checkout and worked.
  - **Fix:** add `-c safe.directory=<primary> -c safe.directory=<primary>/.git` to the build steps. Git honors these because config passed with `-c` counts as protected. I checked both values: `rev-parse` needs the first, the clone needs the `/.git` form. The copy itself belongs to the operator, so the leaf's own git is unaffected.

- NEEDS-HUMAN [impl] — **The credential-name rule drops Claude Code's own settings that are not secrets.**
  - **Cause:** `_CREDENTIAL_NAME` matches `TOKEN` anywhere in a name (`template/src/pdca_harness/leaves.py:4649`). That is wider than the brief's `_TOKEN` suffix.
  - **Repro:** I called the real `_publisher_drop_keys(families.resolve("claude"))` with `MAX_THINKING_TOKENS=32000` and `MAX_MCP_OUTPUT_TOKENS=50000` set, and it dropped both. These are documented Claude Code settings (the thinking budget and the MCP output cap), not credentials. They don't start with `ANTHROPIC_` or `CLAUDE_`, so the `auth_env` at `template/src/pdca_harness/families.py:118` doesn't keep them.
  - **Effect:** the publisher quietly runs with different model settings from every other leaf.
  - **Fix:** list these names in the claude profile's `auth_env` (a full name works as a prefix), or stop treating a `_TOKENS` count as a credential. Add a cell next to the `AN_ORDINARY_SETTING` check (`template/tests/test_leaf_workspace_admission.py:947`).

- NEEDS-HUMAN [human] — **A Gemini publisher on Vertex or on a Workspace account can't log in.**
  - **Cause:** `template/src/pdca_harness/families.py:139` keeps only `GEMINI_`. So for the gemini family, `GOOGLE_GENAI_USE_VERTEXAI`, `GOOGLE_CLOUD_PROJECT`, `GOOGLE_API_KEY` and `GOOGLE_APPLICATION_CREDENTIALS` are all dropped. I confirmed this with `_publisher_drop_keys`.
  - **Effect:** Gemini CLI reads those keys on its Vertex route, and needs `GOOGLE_CLOUD_PROJECT` for Workspace / Code Assist logins. That comes from Gemini CLI's docs; I did not run the CLI.
  - **Why it's a scope call:** the code follows the brief, which tied `GOOGLE_*` to Claude's Vertex switch only.
  - **Options:** add `"GOOGLE_ if GOOGLE_GENAI_USE_VERTEXAI"` (mirroring Claude's entry at `:118-119`) plus `GOOGLE_CLOUD_PROJECT`. Or leave it to a `[families.gemini] auth_env` override and say so in the release note.

- NEEDS-HUMAN [human] — **The residual list leaves out credentials the model CLI holds in its own config.**
  - **Gap:** the scrub only touches environment variables. Take a codex or gemini publisher whose own config already has a logged-in GitHub MCP server (MCP: a plug-in tool server the CLI loads), for example a token written into the `env` table of `~/.codex/config.toml`, or a `codex mcp login`. That leaf is offered tools such as `merge_pull_request` or `push_files` directly. No re-point is needed, so even a confused model could use them.
  - **Why the existing guard doesn't help:** neither family gets a hook. `template/src/pdca_harness/leaves.py:4807` only adds the `gh` PATH shim.
  - **Claude:** probably covered by the wrapper's `tools:` list when run with `--agent publisher` (`template/.claude/agents/publisher.md.jinja:9`).
  - **Status:** not checked against a live CLI. Suggest adding it to the residual list at `docs/03-plan.md:542-551` and to the vendor-sandbox follow-up.

## Tried and could not break

- **Base ref:** `commit_base_ref` (`template/src/pdca_harness/publish.py:752-773`) returns the same ref as the old inline logic on all four branches (the old `:261-265` and `:486`). It only reads files, so calling it twice has no side effects.
- **Overlay:** it cannot bring a dropped key back. `guard.shim_env` returns only `PATH` (`template/src/pdca_harness/guard.py:45-59`), and `henv` / `scrub` are set by the harness. Both `_invoke` spawn paths use `run_env` (`template/src/pdca_harness/leaves.py:671`, `:696`).
- **Copy cleanup:** if the copy is never handed back, the `finally` at `leaves.py:4792-4797` removes it, Ctrl-C included. `run_publish`'s own `finally` (`:4831-4835`) removes it after the session. The sweep removes a copy only if it is marked and its pid is gone, and it refuses symlinks (`template/src/pdca_harness/sweep.py:97-125`).
- **Writing into the real checkout:** the leaf can still run `git -C <primary> …` directly, or plant a hook there that the driver's own `git commit` later runs with the driver's token. But `docs/03-plan.md:547-551` already names "git run straight in the real checkout" as a residual, and `/proc/$PPID/environ` (`:545-546`) is a shorter path to the same token. Nothing new there.

<!-- pdca:leaf-complete -->
