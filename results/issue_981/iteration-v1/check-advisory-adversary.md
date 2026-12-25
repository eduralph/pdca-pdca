# Adversarial review: issue 981, codex Check leaf denied credential reads

**Verdict: refuted as it stands.** The live half of the proof, success criterion (a), ran on the gate host and failed on both C4 attempts and in T3. The cause is in the patch's deny list, not in the host.

**What I could run.** My sandbox allows no nested user namespace, so codex's sandbox cannot start here and `LiveCodex` skips. I took the live result from `gate-logs/`. I got codex's own `bwrap` command lines with `strace` (codex-cli 0.179.0). For the `codex exec` checks I used a loopback stand-in model and a pass-through `bwrap` stub. The stub shows whether codex sends a command through the sandbox, but it isolates nothing. codex ignores a `bwrap` in a writable root, so those runs used the harness's policy without `:slash_tmp`.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaf_confine.py:953` (`_codex_denies`): **two denied locations that share a missing parent under a writable root stop codex's sandbox from starting, so the leaf is refused.**
  - **Evidence:** all 12 C4 failures (6 per attempt) and all 6 in T3 are `LiveCodex` subtests. Each reports `bwrap: Can't bind mount /bindfile… on /newroot/tmp/pdca-981-…/home/.cargo: … No such file or directory`.
  - **Cause:** for a missing denied path under a writable root, codex mounts over the first missing component. `.cargo/credentials.toml` and `.cargo/credentials` therefore both become `--ro-bind-data N <home>/.cargo`. In my trace that is the only destination mounted twice, and it is the one the gate names. The second mount probably fails because `bwrap` has already unlinked the first one's source file; I infer that and did not observe it.
  - **Production reach:** `$HOME` under `/tmp` with no `~/.cargo`, or `KUBECONFIG=/tmp/x/a:/tmp/x/b` with `/tmp/x` missing. I traced the double mount for both shapes. A home outside every writable root is not affected: codex emits no mount there for missing paths.
  - **Fix:** make `_codex_denies` emit one entry per missing parent. Creating `.cargo` in the test's fake home would only hide the defect. Add an offline cell for it, because the fake `codex` does not model mounts and (b) to (d) stay green with this bug.
  - **Error text:** `leaf_confine.py:1044-1047` tells the operator to update codex or fix the host. Neither helps in this case.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/families.py:558` and `template/src/pdca_harness/leaf_confine.py:949`: **a denied variable can come back through a login shell, and the pre-spawn proof cannot see it.**
  - **Failing case:** `~/.bash_profile` holds `export GH_TOKEN=…` and codex's `shell_snapshot` feature is off. Real `codex exec` under the harness's policy then ran the command as `/bin/bash -lc …`, and it printed `token=FROM-LOGIN-PROFILE`.
  - **How it gets past the harness:** the proof runs `/bin/sh -c`, which reads no login profile, so it finds nothing set. The operator can turn the feature off in `config.toml`, or in the leaf's `argv`: `codex_check_argv` accepts `--disable shell_snapshot`, `-c features.shell_snapshot=false` and `-c allow_login_shell=true`.
  - **Limits:** with the feature on, which is the default, the variable stayed unset. The profile file itself is readable under the policy either way.
  - **Why it matters:** criterion (a) says a denied variable set in the flow is unset for the command, and `docs/05-check.md:1488` says "unset for every command".
  - **Fix:** add `-c allow_login_shell=false` to `codex_policy_argv` and refuse that key in the argv screen. With that key set in `config.toml`, the same run printed `token=unset`.

## Claims in the evidence that are not supported

- `check-gates.json` row C4 is titled "red pre-fix, green post-fix", but `gate-logs/C4-verify.log` contains only the green leg. The gate recorded no pre-fix red. I ran the new file on the pre-fix tree: all 19 offline tests fail on assertions and the 2 live ones skip. On the patched tree the same 19 pass. So (b), (c) and (d) have a real red→green, and (a) has never been shown green in the evidence here.
- The brief says Check must confirm that (a) ran and was not skipped. It ran, and it failed. The offline cells do not stand in for it: their `codex sandbox` is a Python script that applies the denies itself (`template/tests/test_codex_check_leaf_confine.py`, `_FAKE`).

## Attempted to refute; could not

- **Operator execpolicy rules.** `prefix_rule(…, decision="allow")` in `$CODEX_HOME/rules` lets a command out of the sandbox under the old argv; my control run confirmed that. Under the harness's policy the same command still went through the sandbox.
- **Escalation.** `require_escalated` was rejected and the command did not run, also with `approval_policy = "on-request"` and `approvals_reviewer = "auto_review"` in `config.toml`, and also with an `allow` rule.
- **Proof and spawn using different policies.** The `bwrap` call made by `codex exec` carries the deny entries, `~/.config/gh` included.
- **Argv screen.** An escaped key (`"sand\u0062ox_mode"`) and whole-table overrides (`permissions={}`, `shell_environment_policy={}`) are all refused.

<!-- pdca:leaf-complete -->
