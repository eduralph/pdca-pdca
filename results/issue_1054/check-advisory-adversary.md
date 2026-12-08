# Adversarial review — issue_1054 (v4: D1 / D2 / D3)

**Bottom line:** I could not find a flaw in the v4 fixes. Each fix's tests turn red when that one fix is taken out, and no path skips the pre-lock hold. Real enforcement is proved only by the live cell. I could not run it, so that one item goes to the human.

All line numbers are in the patched target at `$PDCA_TARGET`. "Mutation" means removing one fix in a scratch copy of the patched tree and re-running the offline suite there.

- NEEDS-HUMAN [human] — **The live cell is not verified; my verdict is provisional.** The live cell is `RealClaudeSandbox`, at `template/tests/test_builder_sandbox_claude.py:2168`. Every gated cell fakes the builder. Only the live run shows that Claude Code 2.1.337 does each of these on the final code:
  - accepts the flag delivery: `--setting-sources ""`, `--strict-mcp-config`, and `--agents <file>` plus `--agent`;
  - enforces `permissions.blockWritesOutsideWorkingDirectories` (the primary-checkout Write step);
  - runs the guard hook.

  The v4 D1 live sub-test (`:2499`) is new. It is the only proof that the driver-added `--agent builder` makes the agent's PreToolUse hook fire for the session's own Bash. I could not re-run the live cells: they need a real `claude` and real model calls on the operator's account, and `build-notes.md` (with the pasted run) is withheld from me. This does not refute the fix. As brief.md:111/113 requires, sign-off must not accept without a passing run by the human: `cd template && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox`, both tests OK, and no skip.

- **D1 (driver selects the agent), `template/src/pdca_harness/leaves.py:5697`. Could not refute.**
  - Mutation (drop the `--agent builder` append): 3 cells go red, at `test_builder_sandbox_claude.py:774/778/787`. The no-duplicate control at `:795` stays green.
  - Inputs I tried:
    - `agent = false` / `0` / `""`: the driver adds `--agent builder`.
    - `agent = " "` or `"Builder"`: refused by the screen (`:4956`).
    - `--agent=builder`: found by `_option_values`.
    - A variant with `agent = ""` that inherits `[leaves.builder]`'s argv (which carries `--agent builder`): `builder` is named once.
  - None of these launches without `--agent builder`.

- **D2 (`gh` shim for non-claude `cwd_discovery` + `native_guard`), `leaves.py:5969` and `_guard_left_behind` at `:4887`. Could not refute.**
  - Mutation (revert to `if not profile.native_guard:`): both `native_guard=True` subtests of `:589` go red.
  - That cell runs a real shell builder that calls `gh pr ready`. It asserts:
    - exit 2;
    - the fake `gh` never saw the call;
    - `gh pr create --draft` still went through;
    - exactly one `ran unconfined` line, naming the family and the shim.
  - The `native_guard=False` control stays green. It cannot pass if Do refuses early, because the probe file would be missing.

- **D3 (`"hooks": null`), `leaves.py:5275`. Could not refute.**
  - Mutation (remove the null branch): both subtests of `:1171` go red, on the message.
  - Other `hooks` values I traced all refuse via `:5282`'s `!= {}`: `[]`, `false`, `""` and `{"PreToolUse": null}`.
  - In the front-matter, `hooks: ~` and `hooks: null` refuse as not block form.
  - A continuation line after the stock `command:` refuses as more than the stock registration. So a folded plain scalar cannot hide a second command.

- **Earlier fixes still have live red cells (attempted, could not refute).** Each mutation below turns its cells red:
  - the retry seed re-check, `leaves.py:6088`: 4 subtests of `:1476`;
  - the headless check, `:4978`: 3 cells;
  - the MCP `--allowedTools` screen, `:4942`: 6 cells;
  - `--strict-mcp-config` in `_BUILDER_SCOPE_ARGV`, `:4789`: 2 cells.

- **Bypassing the hold (attempted, could not refute).** Do launches a builder by only one route:
  - `do_build` picks the leaf (`leaves.py:2718`), then the hold runs (`:2735`), then `_do_build_command` (`:2762` → `:5935`), then `_builder_launch` (`:6017`).
  - The retry wrapper (`:1084-1127`) never switches leaf.
  - So every argv, variant or rung that is spawned was screened before the lane lock.

- **C4 evidence (checked; no finding).**
  - The red leg for the new file is 164 assertion failures and 0 errors (`gate-logs/C4-verify.log:3956-3958`). That matches brief.md:163.
  - The other re-fixtured files in the C4 list go red on a setUp `AttributeError`: they mock `leaves._sandbox_host_problem`, which does not exist on the base. That red shows only that the new function is missing, not any behaviour. It is not claimed as the proof, so it is not a defect.

- **T3 red (checked; not this patch's).** `test_leaf_workspace_admission.py:1431` (PATH differs) fails identically on the unpatched base: I extracted HEAD with `git archive HEAD` and ran `PublisherLeafEnvironment`, with 1 failure in both trees. The root-suite `test_render_then_slice` red is that same failure inside the rendered instance (`gate-logs/T3-suite.log:1466-1495`). It is pre-existing and out of scope (brief.md:143).

- **Where the reviewer may have over-trusted.** `check-gates.json` says `overall: pass` on C4 and host-ci-docs alone. Neither shows that Claude Code honours the seed. That claim rests only on the live cell (first bullet). Apart from that, I found no unwarranted claim.
<!-- pdca:leaf-complete -->
