# Advisory code review — issue_1030 (builder-sandbox-claude-seeded-policy), iteration 4

Two lenses: (1) correctness bugs the patch introduces, (2) reuse, simplification and efficiency. Every `path:line` below is on the patched target at `$PDCA_TARGET` (`template/src/pdca_harness/…`).

## Correctness: nothing blocking found

I checked the rubric classes this diff touches and found no new defect in any of them:

- **Partial state on failure.** `_seed_claude_builder` (`leaves.py:5503`) writes into the output directory before all of its checks have run: the copytree runs before the instance-rules read, the hook screen and the nesting check. Every refusal is raised inside the `try` of `_do_build_command` (`leaves.py:5730`). Its `except BaseException` drops the whole output directory, which holds only this Do's own scratch, so a refusal leaves nothing behind. Nothing in the bundle, branch or tracker is written before the refusal.
- **Fail closed.**
  - `_sandbox_host_problem` returns a refusal when a check cannot answer: a failed dependency lookup and a probe exception both stop Do.
  - `_output_base_denies` raises when the output base cannot be listed.
  - `_seed_builder_project` raises on a copy error.
  - `UnicodeDecodeError` and `JSONDecodeError` are `ValueError`s, so the `(OSError, ValueError)` handler refuses on them too.
  - `config.py` turns the sandbox off only on the boolean `false`.
- **Seed record.** `_seed_record` and `_builder_left` (`leaves.py:2739`, `:2765`) do not follow symlinks and skip only the driver's own tool cache. With no seed, every entry counts as the builder's, which fixes the v3 family-blind exemption.
- **Doctor.** `_builder_sandbox_expected` (`doctor.py:411`) covers the same role keys that `_command_leaves` emits (`builder`, `variant:*`, `escalation:*`). The Linux gate reuses one `linux` flag for the dependency rows and the userns row.
- **Host-dependent tests.** Every existing test that runs a claude command builder through `do_build` now fakes `doctor._have` / `_nested_userns_probe`: `test_do_confine`, `test_do_input_hold`, `test_builder_retry`, `test_build_error_log`, `test_evidence_provenance`, `test_loop_escalation` and `test_terminal_error_classification`. The other claude-family suites use `mode="stub"` builders. So the new pre-launch hold does not make CI depend on whether the host has `bwrap` / `socat`.
- **Gates.**
  - T3 has one patch-adjacent red, `test_leaf_workspace_admission.PublisherLeafEnvironment…` (a `PATH` mismatch, `gate-logs/T3-suite.log:1466`). That is the publisher PATH failure the v2 sign-off already ruled pre-existing and tracked.
  - `test_render_and_run.test_render_then_slice` fails on `overloaded_error 529`, which is transient API infrastructure, not the patch.
  - C4 is red without the fix and green with it.

## Reuse and simplification (P3, optional; none gates)

- `leaves.py:5284-5297`: `_fm_scalar` repeats the double- and single-quoted scalar regexes that `_FM_QUOTED` (`leaves.py:4976`) already defines. The hook screen uses both grammars, so if one is edited and the other is not, the screen would accept a quoted value in one place and misread it in the other. Possible fix: give `_FM_QUOTED` capture groups and have `_fm_scalar` match against it.
- `leaves.py:4815`: `_output_base_denies(d, cfg, staging)` never uses `d`. The caller (`leaves.py:5517`) also computes `_output_base(cfg)` itself, only for its error message. You could drop the parameter, or return `base`.
- `leaves.py:4768-4775`, `leaves.py:4832-4834`, `leaves.py:4891`: three places build an absolute rule in every `_plain` spelling with the same expression, `f"…(/{_rule_path(str(s)).rstrip('/')}…)"`. A small helper (e.g. `_rule_roots(p) -> list[str]`) would keep the `//abs` spelling in one place. This matters because the deny coverage depends on that spelling being exact.

The diff is clean on the correctness lens. The bullets above are cleanups only, so none is marked NEEDS-HUMAN.
<!-- pdca:leaf-complete -->
