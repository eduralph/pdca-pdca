# Plan advisory — plan-reviewer — issue 981 / codex-check-leaf-denied-credential-reads

I tried to fault the root cause and the target, and could not. The brief's citations resolve at `3047b92`:

- `_deny_credentials` is at `leaf_confine.py:626`.
- The codex "at its word" path is at `:863-865` and `:1009-1018`.
- The default `reviewer_family` is `codex` (`copier.yml:189-196`).
- `_confine_and_seed` is at `leaves.py:6256-6286`.
- The `--sandbox workspace-write` argv is at `pdca.toml.jinja:695`.

The defect matches the thread. The brief also correctly moves the thread's stale `leaves.py:3514` citation to the current `leaf_confine.py`. No `Depends on` is declared and there is no `dependency-state.json`. The findings below are about the criterion and the scope.

- NEEDS-HUMAN — **"Confined" is wired as "claude" today, and the Cases don't say how a confined codex leaf avoids that.**
  - `_settings_scope_argv` returns `_CLAUDE_SCOPE_ARGV` (`--setting-sources project`) for any `confined=True` leaf (`leaf_confine.py:1084-1085`). `_sandbox_argv` calls it whenever the seed succeeded (`:1062`). Reusing `_Confinement(True, …)` for codex would hand `codex exec` a claude flag.
  - doctor counts `unsandboxed_commands` as an exemption for *any* confined leaf: `exempted = … c.confined or c.profile.settings_scope_argv` (`doctor.py:312-313`). It also prints the fix "run it as a confined claude leaf" (`doctor.py:330`).
  - The Cases list has no entry for `[leaves.sandbox] unsandboxed_commands` set with a confined codex reviewer. So criterion (d) is open: is that row OK, WARN or required, and is the claude-only `excludedCommands` still seeded?
  - Add that case to the Cases list. Also state that a confined codex leaf gets no claude scope argv.
- NEEDS-HUMAN — **A `read-only` reviewer gets *widened*.**
  - Cases: "the template's … or `read-only`, or no mode → confined; an existing instance needs no edit."
  - But the only profile in Facts grants `":workspace_roots"={"."="write"}`, plus `":tmpdir"`/`":slash_tmp"="write"`. Facts also say `--sandbox` on the argv must go, because it overrides the profile.
  - So an operator who chose `--sandbox read-only` would get a writable workspace and `/tmp`. That contradicts the brief's own invariant: the deny "grants nothing, so it never widens" (`leaf_confine.py:652`, the model #936 follows).
  - The brief should say what `read-only` maps to: a read-only profile, or refusal. Criterion (a)'s "can still write its cwd and a temp directory" should then apply to the template's argv only.
- NEEDS-HUMAN — **The scope goes beyond what the issue scoped.**
  - Thread: "Out of scope: … posture reporting (#917)."
  - The brief makes doctor's posture row a success criterion, (d). It also adds `docs/08`/`09`, the comments in `pdca.toml.jinja`, and architecture §8.10, Q11 and R10.
  - The ordering note justifies keeping doctor ("would claim a posture the leaf does not have"). Much of (d) should follow on its own, because doctor reads the same `_check_leaf_confinement` (`doctor.py:235-262`). The doctor edits that are actually needed are `:312-330` (see the first finding).
  - The human should sign off on overriding the thread's out-of-scope line, and on the extra conflict with 710 that comes with it.
- NEEDS-HUMAN — **The approval-policy claim isn't backed by any criterion.**
  - The ordering note says the reason this instance runs `--dangerously-bypass-approvals-and-sandbox` ("`codex exec` rejecting approval requests") "goes away with `approval_policy="never"`".
  - No Fact, Case or criterion makes the harness set `approval_policy`. The Cases don't say whether an operator's `-c approval_policy=…` counts as a refused "sandbox or permission key".
  - If confined commands still trigger approval requests that `codex exec` rejects, every default reviewer fails at the next upgrade. Criterion (a) wouldn't catch it, because the stand-in model asks for only one read and expects it to fail.
  - Either state the approval behaviour under a profile as a verified Fact, or add it to (a).
- NEEDS-HUMAN — **(b) and the "too old" case can't be checked as written.**
  - (b) says "nothing in it switches that policy off (see Facts)", but the Facts are a list from one version (0.179.0), not a closed set.
  - The Cases demand that "the version's support must be shown, not assumed", but they name no way to show it: a `--version` floor, a `codex sandbox` probe at spawn, or something else.
  - Since (a) may skip, (c)'s red for "codex too old / sandbox cannot start" depends on the mechanism. Name it, so Check can test a specific fake-codex answer. Otherwise "fail-closed" here has nothing a test can pin.

<!-- pdca:leaf-complete -->
