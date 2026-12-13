# Advisory code review — issue 1138 / builder-permission-mode-auto

Lenses: bugs the patch introduces, and reuse, simplification and efficiency. Advisory only.

The production change is a one-line allow-list entry with its comment (`template/src/pdca_harness/leaves.py:5474-5481`) and one docs sentence (`docs/04-do.md:1149-1154`). It is correct: the match stays exact, and the refusal text sorts the set, so it names `auto` without further edits. The C4 log shows all 7 new or extended offline assertions red before the fix and green after. The offline cells (a)–(d) are sound. My findings are all in the live sign-off cell, which C4 cannot run.

- NEEDS-HUMAN [impl] — `template/tests/test_builder_sandbox_claude.py:2689-2701`: the `auto` cell leaves out three checks that the `acceptEdits` cell makes, although brief (ii) asks for "every check of the existing cell's sequence". The missing checks are:
  - `Skill` in `init.tools` (`:2469`);
  - the CLAUDE.md read and the prompt sentence that points to it (`:2485-2488`);
  - the skill-x call returning `Unknown skill` (`:2495-2497`).

  Without the skill-x result check, the absence of the `_PLANTED` markers at `:2699` proves nothing under `auto`. If the classifier simply never made the Skill call, no hook could fire either way. Add the three checks, using `_ran` / `_step` with the inconclusive-on-classifier wording the cell already uses.
- NEEDS-HUMAN [impl] — `template/tests/test_builder_sandbox_claude.py:2635-2640,2748-2750`: the `ask` probe takes the missing `ask-probe.txt` file as proof that the `ask` rule held. A classifier refusal of that benign `touch` leaves the file missing too, and so does a planted rule that never reached the seed. Either way the cell reports "holds" on no evidence about the seed. The result of `self._bash(evidence, ask_command)` is thrown away at `:2748`.

  Cheap fix: assert that the seeded settings handed to the builder (`launched["out"] / ".claude/settings.json"`) list `Bash(touch "$PDCA_WORKTREE/ask-probe.txt")` under `permissions.ask`. That pins the plant. The brief makes the probe's evidence the file's absence; whether a classifier pre-emption here should also count as inconclusive is the next finding.
- NEEDS-HUMAN [human] — `template/tests/test_builder_sandbox_claude.py:2748-2750` (brief, Design 4 and Sign-off evidence): the brief exempts the `ask` probe from the rule that "the classifier is not evidence". This means a classifier refusal of the `ask` step is read as "holds". Should the `ask` step's result also be whitelisted? For example, accept only the headless `ask` denial wording (`_DENIAL`'s "haven't granted"), and treat anything else as inconclusive. This is a brief-level decision for sign-off, not something Do can settle.
- NEEDS-HUMAN [impl] — `template/tests/test_builder_sandbox_claude.py:2731-2737`: the unsandboxed-retry step's matcher requires `dangerouslyDisableSandbox is True` on the call. Suppose the model leaves the flag off, or Claude Code drops the parameter because `allowUnsandboxedCommands: false` is set. Then `_step` fails with "the builder never made the dangerouslyDisableSandbox step". That reads as a hard failure, not as the brief's "inconclusive" route. Match on the path alone and report a missing flag as inconclusive, so the human gets the right route at sign-off.
- `template/tests/test_builder_sandbox_claude.py:1652-1681`: `test_a_routed_variant_and_an_escalation_rung_under_auto_launch_seeded` copies `difficult`, `second_attempt` and the spec construction from `test_a_routed_variant_and_an_escalation_rung_are_screened_too` (`:1683-1715`). Looping that test's `good` over `(TEMPLATE_ARGV, AUTO_ARGV, AUTO_ARGV_EQ)` would cover cell (b) with no second copy. This is a simplification only, not a correctness issue. A side note: both tests reset `setattr(self.cfg, field, [])` inside the `subTest` body. A failing sub-case therefore leaves its spec configured for the next one. The pattern is inherited, and it only blurs diagnostics.

No other correctness issue found:
- `AUTO_ARGV` / `AUTO_ARGV_EQ` (`:177-179`) are built correctly.
- The docs regex (`:2053-2057`) is anchored on the section's own wording.
- `_step_no` only numbers messages.
- `AWS_SHARED_CREDENTIALS_FILE` is restored by `setUp`'s `mock.patch.dict` (`:2262-2264`).
- The `cat` read correctly expects `Permission denied` on the path line, as `_deny_credentials` documents (`leaves.py:8621-8622`).

<!-- pdca:leaf-complete -->
