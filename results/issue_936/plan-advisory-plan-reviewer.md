Bash was unavailable in this run (every command failed with `apply-seccomp: write /proc/self/setgroups … Permission denied`); this review used Read, Grep and Glob only.

# Plan review — #936 claude-check-leaf-always-runs-under-seeded-policy (round 7)

The brief's citations check out against `$PDCA_TARGET`: `leaves.py:320`, `:630-642`, `:3514`, `:3640`, `:3651-3653`, `:3821`, `:3831-3852`, `:3845-3846`, `:3908-3911`, `:3939`, `:3961`, `:4002`, `:4009`, `:4356`, `:4367`; `families.py:132-147`; `copier.yml:186,195`; `test_driver_slice.py:589,1680,1795`. #935 is `COMPLETE` (dependency-state.json). The root cause matches the thread. What follows are the faults I found.

- NEEDS-HUMAN — **The "harness-owned and trusted" flags can be set by the operator, so the allow-list can be bypassed the same way rounds 1–6 were.** The Scope trusts "`_role_injection`, `_mapped_argv`, grounding `--add-dir`, the stream flags, `_sandbox_argv`". Each of those comes from `FamilyProfile` fields: `agent_flag`, `model_flag`, `effort_argv`, `grounding_flag`, `stream_argv`. `families.resolve` lets any `[families.<name>]` table override any known field (`families.py:151-157`: `known = {f.name for f in fields(FamilyProfile)}`). `_invoke` then appends them after the configured argv (`leaves.py:631-634`, `:673-674`). The brief only neutralises `settings_scope_argv`. Two examples:
  - `[families.claude] stream_argv = ["--output-format","stream-json","--verbose","--settings","/x"]`.
  - `effort_argv = ["--setting-sources","user,project,local"]`. This is appended after the harness's `--setting-sources project` (`_sandbox_argv` rides in `extra_argv`, `:634`; the stream flags come later still, `:674`).

  Either one passes every check in Cases, because the configured `argv` is clean. A Check leaf would then run with `--settings /x`, which the Cases already treat as a refused shape. Fix: for Check leaves, use the built-in `claude` profile values for these fields, or run the allow-list over the final argv minus the harness's own literal values. Add a refused row for each overridable field. The same gap exists for a no-family leaf through `[families.generic]` overrides.

- NEEDS-HUMAN — **S3 (the `env` shape) is a denylist inside the allow-list, and it leaves the routes the trust boundary says it closes.** S3 accepts any `NAME=value` word "whose NAME does not start with `CLAUDE_`, `NODE_`, `npm_config_`/`NPM_CONFIG_` or `BUN_`". That is name-prefix denylisting, which the Invariant rules out ("everything unknown fails closed … rather than guarding each found bypass"). It still accepts:
  - `env PATH=/attacker claude -p`. This breaks the docs-05 trust boundary, which trusts "the `claude` / `node` found on the **flow's** PATH". Here the PATH comes from config, not from the flow.
  - `env LD_PRELOAD=/x.so claude -p`.
  - `env HOME=/x claude -p` and `env XDG_CONFIG_HOME=…`. These move where the operator-deny carry-over and #935's deny builder look for credentials, if they derive paths from the leaf's env rather than the harness's.

  Either make S3 an allow-list of NAMEs, or drop `NAME=value` words entirely (bare `env claude` only). Then add `env PATH=…` and `env LD_PRELOAD=…` refused rows.

- NEEDS-HUMAN — **A no-family leaf is "treated as claude", but it resolves to the `generic` profile, and the brief never says which profile values drive its spawn.** No family resolves to `generic` (`families.py:142-143`). That profile has no `settings_scope_argv`, no `grounding_flag`, no stream, and `role_injection="inline"` (`families.py:126`, defaults `:36-85`). Today `_sandbox_argv` takes the flag from `profile.settings_scope_argv` (`leaves.py:3651-3652`), and `_seed_sandbox_settings` gates the confinement keys on it (`:3783`). The Cases row "no family + `claude -p` … seeded and flagged" therefore needs the built-in claude flag injected for a non-claude profile. Scope only says "the built-in flag, ignoring the family override" under `_settings_scope_argv`. It should state explicitly that the flag and the `enabled`/`failIfUnavailable` keys are keyed on the allow-list verdict, not on `profile.settings_scope_argv`. Otherwise Do will keep the `profile.settings_scope_argv` gate and that row stays red for the wrong reason.

- NEEDS-HUMAN — **(e)'s "names … the first configured argv word that is not allowed" does not fit several refused rows, so the asserted log content is underspecified.** Three rows have no offending word to name:
  - the flow-environment rows (`CLAUDE_CODE_RESTRICTED` non-empty, `NODE_OPTIONS` containing `--require`);
  - `claude -p --model` (the value is missing at the end of argv);
  - "an exception raised while building the deny or the carry-over", where there is no seed write error.

  Name what the error log must contain for each class: the env-var name, "option missing its value", the exception type. Otherwise the test either cannot assert the message or asserts something Do invents.

- NEEDS-HUMAN — **The base includes #934, but only #935 is declared as a dependency.** The Ordering note says the wave base is "`main` + accepted #934 + #935 (`f4df6fb`)". The cited `_BashSandboxProbe` / `_sandbox_account` filing route (`leaves.py:3969-3978`) and `_FAIL_SANDBOX` (`:4004-4009`) are #934's. Yet `Depends on: 935` only; #934 is listed only under `Conflicts with`, and dependency-state.json tracks only 935. If #978 is revised or rejected before this lands, the citations and the `unavailable=` callback route the brief mirrors move under it. Declare `Depends on: 934, 935`, or say why #934 is a conflict rather than a prerequisite when the base already contains it.

Checked with no fault found:
- Root-cause framing against the thread: notes.json (Defect / goal) matches `:3821` and `:3651-3653`.
- The success criterion is falsifiable: the red cases on the base follow from the cited code.
- Scope is one logical fix. The docs edits are consequences of it, not drive-bys.
- The test rewrites target real test names.
- The round-7 human decisions (allow-list, option A) are accounted for. The thread's "Detection" rule is explicitly superseded.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
