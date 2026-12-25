# Adversarial review: issue 981, codex Check leaf denied credential reads

**Verdict: could not refute the fix.** I found no way to a credential read, a write outside the
policy, or an unproved spawn. One small defect is in the option list this diff adds. It fails
closed and exposes nothing.

My sandbox cannot nest `bwrap`, so the four `LiveCodex` tests skip here (24 others pass). For
those I rely on the frozen C4 log. My own probes ran the real codex-cli 0.179.0 against a
loopback model and read the policy codex handed to its sandbox helper. They show which policy
codex applied, not that the kernel enforced it.

## Finding

- NEEDS-HUMAN [impl] — `--json` is documented and allow-listed for the leaf's `argv`, but a leaf that carries it can never run (`template/src/pdca_harness/families.py:433`, `docs/05-check.md:1243`). Severity P3.
  - **Failing case:** `argv = ["codex", "exec", "--sandbox", "workspace-write", "--skip-git-repo-check", "--json"]`. `codex_check_argv` keeps the word, then `_spawn_argv_at` adds the family's own `--json` (`template/src/pdca_harness/leaves.py:290-291`). I ran that composed argv: codex exits 2 with `the argument '--json' cannot be used multiple times` and makes no model request.
  - **Why nothing catches it:** the proof runs `codex sandbox` without `--json`, so it passes and doctor has nothing to report (`template/src/pdca_harness/doctor.py:264-268`). The test that calls this argv confined and spawned (`template/tests/test_codex_check_leaf_confine.py:389`) uses a fake `codex` that accepts the repeat.
  - **Scope:** a doubled `--json` failed before this diff too. New here are the docs line, the allow-list entry and the test that say it works.
  - **Fix:** drop `--json` from the returned `argv`, as `--sandbox` is dropped, or take it off the list and out of docs 05. Make the fake refuse a repeated `--json`. The other options I composed and ran did reach the model: `--ephemeral`, `--ignore-rules`, `--strict-config`, `--color`, `-m` given twice, `--disable`, `-c`. I did not run `--oss`, `--local-provider` or `--enable`.

## Attempted to refute, could not

- **The red→green evidence.** The C4 green leg ran all 28 tests of the new file with no skip, so criterion (a) ran on the gate host. The red leg fails for the right reasons: the decoy login reached the model's requests (`template/tests/test_codex_check_leaf_confine.py:922`) and the escalated command ran (`:964`), for the reviewer and the advisory. The tests drive the production Check sites, not a copy.
- **Iteration 2, item 1: remote executors** (`template/src/pdca_harness/leaf_confine.py:1228`). Real codex did contact my listener with `CODEX_EXEC_SERVER_URL` set, and with the three `CODEX_EXEC_SERVER_NOISE_*` variables set, so refusing both is warranted. Empty values contacted nothing, as the code claims. The same names in `$CODEX_HOME/.env`, which the harness does not read, contacted nothing either.
- **Iteration 2, item 2: codex's login variables.** With `GH_TOKEN` and `CODEX_API_KEY` set in the flow, neither was in the environment of the command's sandbox helper. C4 shows codex still logging in with each of its two variables.
- **`codex exec` applying a weaker policy than the `codex sandbox` proof** (`template/src/pdca_harness/leaf_confine.py:1030`). Both applied the same policy, or both refused to start, under a default config and 13 hostile ones. These included `sandbox_mode = "danger-full-access"`, a legacy profile, a same-named permission profile, `writable_roots = ["/"]`, `experimental_use_profile` and several feature flags.
- **Organisation settings served from the cloud.** `codex sandbox` fetches the same settings bundle `codex exec` uses, so the proof is not blind to it.
- **The operator's own execpolicy `allow` rules.** A command matching one still got the full deny and the same write limits, also for a `read-only` leaf.
- **Sub-agents,** which codex offers the leaf by default. A child under a custom role that set its own `sandbox_mode`, `default_permissions`, `shell_environment_policy`, `allow_login_shell` or approval keys still ran under the harness's policy. Login shells and escalation were refused.
- **The deny list on an ordinary home** (`template/src/pdca_harness/leaf_confine.py:966`). The live tests only use a home below `/tmp`. For a home the leaf cannot write to, codex masked each existing location once and skipped the missing ones, so the double mount of iteration 1 does not come back there.
- **Plan advisories losing their network grant** through the changed `network_argv`. They never receive it (`template/src/pdca_harness/leaves.py:7587-7600`).

<!-- pdca:leaf-complete -->
