# Adversarial review: #936 (claude Check leaf always runs under the seeded policy)

**Verdict: no confinement hole found in the fix itself. Two human decisions open, both side effects of rules the brief or the sign-off set.**

## Red→green evidence: re-run, and it holds

- I re-ran it in scratch copies of `$PDCA_TARGET`. Patched tree: `tests.test_driver_slice.AdvisoryReviewResilience` passes 79/79. The same patched tests against base production code (`git archive HEAD`, the `f4df6fb` base) give `FAILED (failures=140)`. That matches `gate-logs/C4-verify.log`. The suite also passes with `NODE_OPTIONS=--max-old-space-size=4096` exported (142 tests OK), so it does not depend on the host's environment.
- The C5 row says "pass", but that pass is empty. Its log says "patch adds no new test file — nothing to assert" (`gate-logs/C5-prod-path.log`). I checked the production-path question by hand instead. The new tests drive the real `_run_review_sandboxed`, `_run_advisory_sandboxed` and the dispatchers. They stub only `progress.run_with_heartbeat` and `tempfile.TemporaryDirectory` (`template/tests/test_driver_slice.py:2161-2171`). So the asserted argv is the real final argv that `_invoke` builds (`template/src/pdca_harness/leaves.py:636-681`), not a copy. Nothing to fix.

## Findings

- NEEDS-HUMAN [human] — **Leaves that wrap Claude Code without `family = "claude"` lose the #935 credential deny they had on base.** `template/src/pdca_harness/leaves.py:3936-3937` gives every unconfined leaf of no family, `generic`, `other` or a custom family `seeds=False`, unless its table sets `settings_scope_argv`. The template ships a network grant (`template/.claude/settings.json:4`, `allowLocalBinding: true`). Because of that, on base every such leaf got a seed holding #935's `denyRead`, its `envVars` deny and 120 `Read(...)` denies. I ran the same configs through `_run_review_sandboxed` on both trees:
  - no family + `bash -lc "claude -p"`: base seeded `{'network': {'allowLocalBinding': True}}` plus the deny; patched seeds nothing.
  - `family = "claude-fast"` + `npx @anthropic-ai/claude-code -p`: the same result.

  Claude Code loads that project file from its cwd, so on base its Read tool was barred from `~/.ssh` and the rest. Now it is not, even though the harness's own warning says these leaves are Claude Code. This is what the round-7 C1 note asked for ("no seed at all"), but that note's reason named only the network grant, not the deny that came with it. This weakens the security boundary, not just a feature ("Degrade the FEATURE, never the BOUNDARY"). It also makes `docs/05-check.md:907` ("it runs exactly as before, with no seed") wrong for these leaves. The human should pick one:
  - keep a deny-only seed (no grant, no `enabled`) for unconfined leaves that would have been seeded on base; or
  - keep C1 as it is, and have docs 05:907 say plainly that these leaves lose #935's deny.

- NEEDS-HUMAN [human] — **A no-family `claude -p` leaf is now sandboxed, but #934 can't see when its sandbox breaks.** It is confined on the generic built-in profile (`leaves.py:3945`, as the brief requires). That profile has no `stream_argv` (`template/src/pdca_harness/families.py:128`), so `use_stream` is False (`leaves.py:678-679`). As a result, `_BashSandboxProbe` (the stream watcher #934 uses to spot a sandbox that could not start) never gets an event. Before this patch the leaf got no `enabled` key. The patch now seeds `enabled` / `failIfUnavailable`, so the patch is what creates this case. Consider a host where every Bash call dies while the sandbox starts and the CLI still exits 0 (`leaves.py:5169-5170`; brief (v) names stock Ubuntu 24.04 bwrap as one). There, the leaf's artifact is filed as a real verdict (`leaves.py:942-949`), not as `sandbox-empty`. A `family = "claude"` leaf on the same host gets the placeholder. Brief (v) promises "a placeholder review and a §6 item", and here it doesn't happen. The pinning rule comes from the brief, so the human chooses: give a confined no-family leaf claude's stream flags, or document the gap in docs 05.

## Notes (no rebuild needed for these alone)

- **The relative-path rule only checks the text of the path.** `leaves.py:3840` refuses `target/node_modules/.bin/claude`, but accepts `/proc/self/cwd/target/node_modules/.bin/claude -p` under `family = "claude"`. I checked: it is seeded, flagged and spawned. That path resolves to the copy of the tree under review inside the leaf's cwd (`leaves.py:4362-4370`). This defeats the rule that `docs/05-check.md:882-884` describes. It takes a deliberately odd operator config, so the risk is low. If there is another rebuild anyway, refusing `/proc/` paths is a cheap fix. A leading empty `PATH` entry has a similar effect on a bare `claude`, but `PATH` is inside the brief's stated trust boundary.
- **One warning is lost.** An unconfined no-family leaf with `[leaves.sandbox] unsandboxed_commands` set no longer prints base's "NOT granted" warning. The reason: `seeded = confine.seeds and _seed_sandbox_settings(...)` (`leaves.py:4354`, `:4787`) skips the function that prints it. So the operator gets no notice that this leaf didn't get the exemption. This is a diagnostic only; the sandbox is not weakened.

## Tried to refute these, and could not

- **Profile pinning:** every overridable field is ignored for a confined leaf, including one set to the built-in's own value. `profile=` reaches `_invoke` through `_invoke_leaf_resilient(**kw)` (`leaves.py:779`).
- **Confined seeds:** there is no `return False` path left for a confined leaf in `_seed_sandbox_settings` (`leaves.py:4144-4216`). Every failure raises `_LeafNotSpawned`, and serialisation happens before `stage = "write"`.
- **Argv allow-list:** `--opt=V`, an empty `--opt=`, list options, `--allowedTools=Read Write` and a value that starts with `-` are all handled as the brief says. Commander's `=` form does not continue a variadic option, so refusing the trailing `Write` is correct.
- **S3 `env`:** `NAME=value` and `env` options are refused.
- **Environment and leaf keys:** `NODE_OPTIONS` and `CLAUDE_CODE_RESTRICTED` are refused, as are leaf `model` / `effort` / `agent` values starting with `-`.
- **Family names:** `family = "Claude "` with `sudo claude -p` is refused (the name is lowercased and stripped, the same as `families.resolve`).
- **`LeafConfig`:** it has no `env` or extra-argv field that could get around S3.
- **Unchanged rows:** these spawn with `cfg.profile(leaf)`, the same as base, so their argv is identical to base.
- **Operator `allowRead` carry-over:** entries through a chmod-000 directory, `/`, `/tmp` and a case variant of `~/.ssh` are all dropped, not raised.
<!-- pdca:leaf-complete -->
