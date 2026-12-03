# Advisory code review — issue 977 (confine-do-builder-to-staging-sandbox)

Lens: correctness bugs introduced by the patch, plus reuse, simplification and efficiency.
All line numbers refer to the patched target at `$PDCA_TARGET`. I ran `tests.test_builder_sandbox`,
`tests.test_do_confine` and `tests.test_evidence_provenance` on a copy of the patched tree:
118 tests, OK, 1 skipped (the live cell, which needs `PDCA_TEST_LIVE_SANDBOX`).

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/families.py:355` (`own_sandbox_on`), with the
  codex `sandbox_off_argv` at `families.py:171`: the codex sandbox is judged by exact spellings,
  so an attached short-option value slips through. I checked it: `own_sandbox_on(codex, ["codex",
  "exec", "--sandbox", "workspace-write", "-sdanger-full-access"])` returns **True**, so Do counts
  the builder as confined. Codex uses clap, which takes `-sVALUE` and `-s=VALUE` and lets the last
  value win, so that builder really runs with no sandbox. Do then prints no "ran unconfined" line,
  which breaks (c)'s "anything not confined prints exactly one line" and the fail-closed rule.
  `argv_dirs` (`families.py:308`) already handles the attached `-Cv` / `-C=v` forms for
  `sandbox_widen_flags`, so the on/off check is inconsistent with its sibling. Suggested fix:
  parse the value that `-s` / `--sandbox` takes (separate, `=`-attached or directly attached)
  and judge the **last** one, rather than matching spellings. Then add a cell for
  `-sdanger-full-access` and `-s=danger-full-access`.

- `template/src/pdca_harness/leaves.py:4248` vs `:4253` / `:4272`: `_record_loop_attempt` runs
  before the new pre-launch refusals. Those are `_git_hold_before_do`, `_builder_edit_root`'s
  no-worktree refusal, and `_builder_launch`'s seed, probe, argv and git-metadata refusals. So
  every refused Do still adds an entry to `loop-telemetry.json` and raises
  `iterations_to_pass`. On a host where the probe always fails, or with a stuck `commondir`, the
  count grows on each run even though no builder ever launched. `_builder_argv_hold` in `do_build`
  (`leaves.py:2544`) was placed early to avoid exactly this ("before … an attempt counted"). The
  only effect is telemetry: `attempt_no` counts `iteration-v*` archives, so escalation is not
  affected. Rated P3 (not tagged NEEDS-HUMAN): either move `_record_loop_attempt` below
  `_builder_launch`, or answer this with a follow-up issue.

- T3 `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  (`['PATH'] != []`, `gate-logs/T3-suite.log:1460`), and the rendered copy of the same test in
  `test_render_and_run`, are **not caused by this diff**. I ran that class on a clean
  `git archive` of the pre-fix base (`d95d9ae` = `0eb5675`) and got the same failure. The patch
  touches neither the publisher nor `sandbox_path`. The likely cause is the host's #950 installer
  copy now coming first on the leaf `PATH`. This is not a finding against #977; it needs its own
  issue reference.

## Reuse and simplification

Nothing to raise. The patch reuses the existing helpers rather than copying them:
`_unconfinable_argv` (given a `list_options` parameter), `_seed_sandbox_settings(confined=True)`,
`_spellings` / `_rule_path` (the same way the Plan and Check seeds use them),
`doctor._nested_userns_probe` / `_USERNS_FIX` (no second probe), and `_refuse`. The
`_unconfinable_builder_argv` check in `_builder_launch` repeats `_builder_argv_hold`, but on
purpose: the second run reads the real output directory and also produces the opt-out's
unconfined line.

Apart from the two items above, I found no correctness defects in the reviewed surfaces. Those
were:
- `_link_state`: capped read through a single `O_NOFOLLOW` descriptor.
- `_put_back`: replaces by rename.
- `_git_redirects` / `_git_links`: the inert-`config.worktree` handling.
- `_make_git_deny_targets`: tolerates a race with another lane.
- `worktree._git`: `_NO_HOOKS` (every git call in `worktree.py` goes through it).
- `_drop_output_dir`: treats a directory holding only the seeded `.claude/` as empty.
- The `finally` around the builder launch: `_after_builder` runs exactly once per Do.
<!-- pdca:leaf-complete -->
