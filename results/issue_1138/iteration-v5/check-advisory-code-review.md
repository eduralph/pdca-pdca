# Advisory code review — issue 1138 / builder-permission-mode-auto

Lenses: correctness bugs the patch introduces; reuse, simplification and efficiency.
Advisory only. I grounded each citation on the patched tree at `$PDCA_TARGET`.

## Correctness

- The production change is clean. `template/src/pdca_harness/leaves.py:5479` adds `"auto"` to the exact-match, case-sensitive frozenset. The refusal loop already prints the sorted set, so the refusal message picks up `auto` with no wording change. No other screen is widened.
- The tests can fail, and they exercise the real code path. `template/tests/test_builder_sandbox_claude.py:1691` and `:1698` drive a real Do through `_launched` with the `[leaves.builder]`, variant and rung argvs, in both `auto` spellings plus the repeated-`auto` case. The C4 red leg (`gate-logs/C4-verify.log`) shows them refused with the old "not one of acceptEdits, default, dontAsk, plan" line. The docs test (`:2046`) fails on the heading check without the docs hunk.
  - The routed cell resets `builder_variants` and `builder_escalation` before each `_route` (`:1702`), so no subtest leaks routing state into the next.
  - The section split `"\n### "` (`:2051`) does not cut at the new `####` heading, because the fourth character there is `#`, not a space.
- The over-widening guards are present at `template/tests/test_builder_sandbox_claude.py:1610-1619`: `Auto`, `AUTO`, `autopilot`, and `auto` with `bypassPermissions` in both orders. The `auto` + `--dangerously-skip-permissions` row at `:1619` is refused by the existing shape check, whatever the mode. It guards nothing about the mode list, but it is harmless and the brief's Cases name it.
- The paths and commands the docs recipe names exist in the target:
  - `pdca init-issue <id> --from-brief` (`cli.py:156-160`);
  - `<checkout>.pdca-wt` / `-l<lane>` (`worktree.py:786-791`);
  - `<instance>.pdca-do/<bundle>-…` (`leaves.py:3287-3288`);
  - the transcript folder naming and `CLAUDE_CODE_PROJECT_DIR_NAME` (`leaves.py:8226-8233`).
- NEEDS-HUMAN [human] — Two lines state the manual proof as already done, but the brief says it is still owed at sign-off and Do could not run it:
  - `docs/04-do.md:1153` says "as was checked by hand for #1138";
  - `template/src/pdca_harness/leaves.py:5476-5477` says "``auto`` joined on the one recorded for #1138".

  Both are only true once the human records the run (Claude Code version plus a verdict for each step). If any step leaks or stays inconclusive, the brief already routes to `iterate-plan`, which rewrites these lines. So this is not a code defect. It is a reminder that accepting this patch without that recorded run would ship an unbacked claim.

  A related mismatch: the recipe's "Recording and deciding" (`docs/04-do.md:1273`) says to record the result in the issue that adds the mode, while the brief says SUMMARY §6/§9. Decide whether the #1138 evidence also goes on the tracker issue, so the docs' own instruction is followed for the first admitted mode.

## Reuse / simplification

- Minor, not raised as a finding: `_assert_launched_seeded` (`template/tests/test_builder_sandbox_claude.py:1682`) repeats the three assertions of `test_the_template_argv_launches_seeded` (`:1633-1637`) and adds an argv-equality check. The existing test could call the new helper, but the brief keeps existing cells as they are, so leaving it is reasonable.
- No hot-path or efficiency concerns: the only production change is one more member in a constant frozenset.

Apart from the human sign-off item above, the diff is clean on both lenses.
<!-- pdca:leaf-complete -->
