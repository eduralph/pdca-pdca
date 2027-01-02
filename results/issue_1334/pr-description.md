## Summary
**User impact:** When `pdca publish` asks Claude to write the commit message and PR text, that session can read the secrets in your environment (cloud keys, model API keys, database passwords) and your credential files. It works from text that comes from the issue tracker, and what it writes is published. A hostile or confused input could therefore put a secret into a public PR.

This PR runs the Claude publisher in a sandbox. What it runs and reads no longer gets your environment variables (apart from a short list) or the credential files the harness names, and it cannot rewrite the files that are in your instance when it starts. Claude itself still logs in as before.

Reported in [#1334](https://github.com/eduralph/pdca-harness/issues/1334). It narrows part of #929: the Claude process keeps its keys, and what the model runs or reads does not get them.

## What to look at
**Behaviour changes on upgrade.** Publish stops, with one line saying why and the ways out, when the sandbox cannot be trusted to hold. Common causes:

- the host cannot start Claude Code's sandbox (on Linux it needs `bubblewrap` and `socat`; native Windows has none);
- the tracked `.claude/settings.json` holds something that could widen the sandbox, such as `hooks`, `sandbox.excludedCommands` or `permissions.defaultMode`;
- your own Claude settings deny something the publisher needs, or cannot be read;
- a Claude login kept only in `~/.claude/settings.json` is no longer loaded.

`[leaves.publisher] sandbox = false` keeps the old behaviour. Codex, Gemini and generic publishers work as before, and each publish now says they are not confined.

**What it does not cover** (listed in `docs/03-plan.md`): credential files that are not on the named list, such as `~/.vault-token` or `~/.pgpass`; new files the session creates, which can still change what gets pushed or run later; network access that your settings or permission mode open; and enterprise managed settings. macOS is untested.

**To try it:** run `pdca doctor` on a configured instance, or run the live test below with a logged-in Claude Code.

Where to start reading: `publisher_confine.py` (the policy and the refusals), then `run_publish` in `leaves.py`, then the new section in `docs/03-plan.md`. Much of the diff is tests and docs.

## Root cause
The publisher's environment had only forge and git credentials removed; every other variable and credential file was left within reach on purpose. Its command line carried no Claude Code sandbox policy.

## Fix
For a publisher of family `claude` (or with no family and an `argv` that names Claude Code), the driver writes a policy for the session, reads it back, and starts Claude with `--setting-sources project --strict-mcp-config --settings <file>`.

- The sandbox is on and fails closed, with no command exemptions and no network grant of its own.
- Environment variables are denied unless they are on a keep-list.
- Credential files and `/proc` are denied, and your own read denies are carried over.
- Writes are denied to what the instance and the result folders hold at launch (except the two texts) and to the git directory.
- If any of this cannot be done, the publisher is not started.

`pdca doctor` gains a `publisher sandbox` row. `leaf_confine.py` takes over some helpers from `leaves.py` that the Claude builder and this policy share.

## Verification
All paths are under `template/` unless they start with `docs/`.

**The offline tests show what the harness hands to Claude Code, not that Claude Code enforces it.** They start a recording script named `claude`. The live test needs a logged-in CLI and was skipped in the automated runs.

- **Claim:** the session gets a fail-closed policy that withholds variables and credential files.
  - **Checked:** `src/pdca_harness/publisher_confine.py:996-1059` (policy), `:1067-1091` (write, read back, flags).
  - **Test:** `tests/test_publisher_leaf_sandbox.py:369`, `:426`.
- **Claim:** Claude's own process keeps its keys.
  - **Checked:** the policy denies variables to commands; `src/pdca_harness/leaves.py:8410-8412` passes the environment to the CLI.
  - **Test:** `tests/test_publisher_leaf_sandbox.py:692`.
- **Claim:** no policy, no publisher; the opt-out and other families are announced.
  - **Checked:** `src/pdca_harness/leaves.py:8363-8408`, `src/pdca_harness/publisher_confine.py:768-805`.
  - **Test:** `tests/test_publisher_leaf_sandbox.py:983` (refusals), `:1658` (unconfined), `:1714` (doctor).
- **Regression run:** `tests/test_publisher_leaf_sandbox.py` is new. With the production change reverted its checks fail (582 failed assertions, no import errors); with it they pass. The root suite (62 tests) and the template suite (4,902 tests) had no failures.
- **Docs:** docs lint, site render and link audit are clean.
- **Live test (opt-in):** from `template/`, `PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest tests.test_publisher_leaf_sandbox.RealClaudePublisher` (`tests/test_publisher_leaf_sandbox.py:1805`). An interactive publish against a real instance is worth doing as well: login, both texts written, and `/handoff`.

**Known follow-ups:** docs on `WebFetch` under `auto` mode (#1338), test cells for wrongly typed settings keys (#1339), a traceback instead of a one-line refusal for very deeply nested settings (#1340; the publisher still does not start), and three untested guards (#1341).

Fixes #1334
