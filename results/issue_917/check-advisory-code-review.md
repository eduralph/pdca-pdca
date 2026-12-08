# Advisory code review — issue 917 / reviewer-sandbox-posture-visible

Scope: what this patch introduces (correctness, plus reuse and simplification). Every `path:line` is on the patched tree at `$PDCA_TARGET`.

**Verdict: no correctness defects found, so no NEEDS-HUMAN items.** The checks below hold on the target source:

- **Same reading as the spawn.** `_check_leaf_readings` (`template/src/pdca_harness/doctor.py:235`) builds each advisory with `leaves._advisory_leaf` and calls `leaves._check_leaf_confinement` once per leaf. `_sandbox_expected` (`doctor.py:361`) shares that one result with the posture rows. `test_posture_reads_each_check_leaf_once` counts the stderr line, so it would catch a second call.
- **Same rules as the seed.** The `exempted` rule (`doctor.py:312-313`) matches `_seed_sandbox_settings`'s confined and unconfined branches (`template/src/pdca_harness/leaves.py:4881-4899`). The network rule matches `_sandbox_argv` (`leaves.py:4723`).
- **Plan advisory.** `_plan_leaf_posture` reads the same `cfg.profile(leaf).settings_scope_argv` that `_run_plan_advisory_sandboxed` seeds and flags on (`leaves.py:6049-6069`, spawn profile at `:6049`).
- **Refused leaves.** A refused Check leaf, and a claude plan leaf under `_unconfinable_env`, both return `required=True` before `_posture` runs, so a `posture_reason` cannot soften them. This follows the brief and the iteration-5 ruling.
- **Exit codes.** A WARN row is `required=False`, so it leaves `required_failed` alone and still sets `non_ok` (`doctor.py:62-67`). That keeps the `--strict` contract, and `test_strict_still_fails_on_a_recorded_reason` pins both exit codes.
- **Config parse.** `posture_reason` fails closed (`template/src/pdca_harness/config.py:691-696`), and the new key is in `template/pdca.toml.jinja` as the rubric requires.
- **Gates.** T3's two red suites fail only on `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`PATH`). The sign-off ruling already found that this test fails on base too. The root suite's `test_render_then_slice` exits 1 after repeated `overloaded_error 529` lines from a leaf in the rendered run. That is transient infrastructure, not this diff.

Small optional cleanups (P3, advisory only, no gate):

- `template/src/pdca_harness/doctor.py:294-295`: `_posture` runs `getattr` and `isinstance`/`.strip()` on `cfg.leaf_posture_reason` again. `Config.load` already strips and validates it (`config.py:691-692`), and the dataclass field defaults to `""`. `reason = cfg.leaf_posture_reason` would do; as written, the parse rule lives in two places.
- `template/tests/test_doctor.py:278` and `template/tests/test_leaf_sandbox_install.py:1093`: both classes hard-code `_REFUSED_ENV = ("NODE_OPTIONS", "CLAUDE_CODE_RESTRICTED")`. If `leaves._REFUSED_ENV` (`leaves.py:4541`, already on base) gains a variable, a host that sets it would turn these OK rows into refusals again. That is the same host-env flakiness iteration 5 fixed. `tuple(leaves._REFUSED_ENV)` would track it, and since that name exists on base the red leg would still import.
- `template/src/pdca_harness/doctor.py:264-273`: `_plan_review_leaves` keeps a command-mode plan advisory that has an empty `argv`. The plan-advisory branch of `_sandbox_expected` goes through `_command_leaves` (`doctor.py:395-398`, which requires `argv`) and drops it. Such a leaf therefore gets a posture row (claude: OK) but no `bwrap`/`socat` rows. It is a misconfiguration either way, so this is only a consistency nit.

<!-- pdca:leaf-complete -->
