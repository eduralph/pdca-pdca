# Advisory code review — issue 917 / reviewer-sandbox-posture-visible

Lenses: correctness bugs the patch introduces, plus reuse, simplification and efficiency.
Every citation was checked against the patched target at `$PDCA_TARGET`.

**What holds up.** I traced each posture computation back to the spawn code:

- **One reading per leaf.** `_check_leaf_readings` (`template/src/pdca_harness/doctor.py:235`) calls `leaves._check_leaf_confinement` once per command-mode Check leaf, and `doctor.py:933` shares that result. `test_posture_reads_each_check_leaf_once` can fail in both directions: 0 lines on the reverted tree, 2 if the leaf is read twice.
- **Exemption rule.** `exempted` (`doctor.py:312-313`) matches the seed's rule in `template/src/pdca_harness/leaves.py:4881-4887`: always for a confined leaf, and only with a `settings_scope_argv` for an unconfined one.
- **Network rule.** `network` matches `_sandbox_argv`'s append (`leaves.py:4723`).
- **Refused leaves.** `_LeafNotSpawned` is caught and kept out of `_sandbox_expected` (`doctor.py:386-389`).
- **WARN is not required.** It returns `False`, so `--strict` still escalates it through `non_ok`.
- **Config parse.** `posture_reason` (`template/src/pdca_harness/config.py:690-695`) fails closed and mirrors `network_access`.

## Findings

- NEEDS-HUMAN [impl] — **`DoctorNestedUserns` is weakened and now depends on the host environment** (`template/tests/test_leaf_sandbox_install.py:1083`, `:1087`, `:1161`). The patch leaves this test class untouched, but it builds a claude reviewer with an `unsandboxed_commands` exemption and no `posture_reason`. Two problems follow:
  - **The assertion can no longer fail.** The new posture row is a required MISSING by itself. So `test_a_failing_probe_is_a_required_failure`'s `assertEqual(self.rc, 1, …)` (`:1161`) passes even if the nested-namespace row stopped being required. This is the same defect the brief fixed for `test_doctor.py`'s `test_an_exemption_on_a_bounded_leaf_makes_the_deps_required`, by adding a reason.
  - **The class now depends on the host environment.** Before this patch, `_sandbox_expected` never consulted `leaves._REFUSED_ENV`. Now, on a host or CI runner that exports `NODE_OPTIONS` or `CLAUDE_CODE_RESTRICTED`, the reviewer is refused. That drops the whole `== leaf sandbox ==` section (`doctor.py:386-389`), and the class's row assertions fail. Only `SandboxDeps` scrubs those variables (`template/tests/test_doctor.py` `setUp`, patch hunk `@@ -265`).
  - **Fix:** add a `posture_reason` to the class's `_EXEMPTION` and the same environment scrub in its `setUp`. This conflicts with the brief's "keep … green unchanged" wording, so it needs a ruling. I tagged it [impl] because the change is test-only and mechanical.

- NEEDS-HUMAN [human] — **A claude plan advisory reads OK when the plan seed never loads** (`template/src/pdca_harness/doctor.py:336-346`). `_plan_leaf_posture` marks a plan advisory OK ("plan seed … named-minimum deny") whenever its profile has `settings_scope_argv`. But `CLAUDE_CODE_RESTRICTED` "stops Claude Code loading the seeded project settings" (`leaves.py:4542`), and the plan runner does not refuse to start under it (`leaves.py:6049-6069`, no `_unconfinable_env`). So in that environment, doctor prints OK for a plan reviewer that gets no seeded policy, which is exactly the false claim #917 exists to surface. The brief defines the plan-advisory rule explicitly (read-denying iff `settings_scope_argv`), so the patch follows it. Whether the brief's fail-closed doctrine should also cover this case is a scope call for you, likely a follow-up issue (P3).

- **P3 simplification: the plan-advisory leaf set is computed twice.** The posture rows use `_plan_review_leaves` (`doctor.py:264-274`): every command-mode spec, labelled `plan-advisory:<id or "plan-advisory">` as the runner labels it. The unchanged plan branch of `_sandbox_expected` (`doctor.py:383-385`) still uses `_command_leaves`, which also drops specs with an empty `argv` and labels them differently. As a result, a command-mode claude plan advisory with an empty `argv` gets an OK posture row but no `bwrap` / `socat` rows. Driving that branch from `_plan_review_leaves` would give one plan-leaf set for both rows. This is an edge case; I'm noting it, not blocking on it.

- **P3 simplification: `posture_reason` is validated a second time.** `_posture` re-checks `isinstance` and re-strips `leaf_posture_reason` (`doctor.py:294-295`), which `Config.load` already did (`config.py:691`). It is harmless defence for a hand-built `Config`, but it is a second copy of the parse. `cfg.leaf_posture_reason` alone would do.

- **T3 failures are not caused by this patch** (`gate-logs/T3-suite.log`). Both failures trace to `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`: in the root suite it surfaces through `test_render_and_run.test_render_then_slice`, and in the driver suite it fails directly (lines 1460 and 3483). It fails on a `PATH` value mismatch. That test touches neither `doctor.py` nor `config.py`, and none of the doctor or families tests failed. No finding.

Nothing else to report on either lens.

<!-- pdca:leaf-complete -->
