# Build notes: issue 981 / codex-check-leaf-denied-credential-reads

Base: worktree HEAD `74df5b7`. "base" line numbers are at that commit; all others are with the
patch applied. Paths are under `template/` unless they start with `docs/`.

## For sign-off: what is not proven here

**Criterion (a) was skipped in this session, not passed.** codex's own sandbox (bubblewrap)
cannot start here ("No permissions to create a new namespace"), so nobody has yet seen the final
code deny a read on a real host. (b), (c) and (d) carry the C4 red by themselves. Check must
confirm that `LiveCodex` ran and was not skipped: in the C4 green leg the new file must report
`OK` **without** `skipped=2`.

NEEDS-HUMAN external dependency: a host where codex's own sandbox can start (unprivileged user namespaces for bubblewrap) — blocks criterion (a), the live proof that a real codex denies the decoy credential to the leaf's commands; `LiveCodex` skipped in the Do session

```toml
[[doctor.checks]]
id    = "codex-sandbox"
cmd   = "codex sandbox -- /bin/sh -c :"
hint  = "codex must be on PATH and its Linux sandbox able to start: run where bubblewrap may create user namespaces, not inside another sandbox"
level = "WARN"
```

To validate by hand, on a host with `codex`:
`cd template && PYTHONPATH=src python3 -m unittest -v tests.test_codex_check_leaf_confine.LiveCodex`.
It needs no login and no network.

What I could do instead of (a), and what it is worth:

* With a research-only `bwrap` stand-in (not shipped) that emulates the denies with file modes, the
  live pair passes with the fix and fails without it (decoy printed; escalated command ran). That
  exercises the test and codex 0.179.0's real option handling. It is **not** evidence of enforcement.
* I read the mount lists that codex builds from the final argv (80 `bwrap` calls). In all 38 that
  carry the policy, the unreadable mount is the last one covering `~/.config/gh`, and nothing is
  mounted below a mask. The other 42 are codex's `/usr/bin/true` probes and the skip probe.

**Consequences at the upgrade**

* This instance's reviewer runs `--dangerously-bypass-approvals-and-sandbox`. It will be refused, so
  its `pdca.toml` has to change in the same step.
* A command that asks to leave the sandbox stays refused.
* An instance with `family = "codex"` and an argv outside the list in docs 05 is refused too. That
  includes a configured `--add-dir`, `-C` or `--full-auto`.

## Why this change

codex reads none of the seeded claude settings, so the deny has to travel on its argv. A permission
profile can hold it, but `--sandbox` silently wins over a profile, so the mode must come off the
argv. An argv is no proof either: an old codex can ignore the keys. So the policy is shown to hold
before every spawn, and the leaf does not start otherwise.

* **The codex data and argv reader** (`src/pdca_harness/families.py`)
  * `CODEX_CHECK_PROFILE` (`:113`) is the profile's name.
  * `network_argv` (`:144-148`, base `:137-140`) opens the network in that profile. The old key has
    no effect under one.
  * `codex_check_argv` (`:468`) is an allow-list that names the word it refuses, never its value.
    It takes `--sandbox` off and remembers whether the leaf may write.
  * `codex_policy_argv` (`:539`) builds the overrides, `approval_policy="never"` included.
  * `codex_argv_unconfined` (`:347`, the builder's screen) is not touched.
* **The confinement decision** (`src/pdca_harness/leaf_confine.py`)
  * `_check_leaf_confinement` (`:1231`) sends codex to `_codex_confinement` (`:1190`), and codex
    leaves `_NOT_CLAUDE_FAMILIES` (`:915`, base `:903-905`).
  * `_codex_denies` (`:953`) turns the `denyRead` list into what codex can mount.
  * `_CodexPolicy.prove` (`:995`) runs `codex sandbox` with the same keys, command, environment and
    cwd. `_run` (`:1055`) bounds it at 60 s and kills the whole process group.
  * `_codex_elsewhere` (`:1174`) refuses remote executors.
* **The spawn** (`src/pdca_harness/leaves.py`)
  * `_invoke` takes a `preflight` (`:885`, called at `:973`), so every attempt is proved, a retry too.
  * `_confine_and_seed` (`:6285`) returns the leaf, profile, flags and preflight; the two Check sites
    pass them on (`:6350-6401`, `:7067-7099`).
  * A refusal by the preflight is filed in #936's words: `_not_spawned_reason` (`:6272`),
    `_not_spawned_record` (`:6279`), `_LeafHarvest.run` (`:1426`), `_format_leaf_attempt` (`:1707`),
    `_failure_class` (`:6448`).
* **Doctor** (`src/pdca_harness/doctor.py`)
  * `_check_leaf_readings` (`:236`) runs the same `prove`. `_check_leaf_posture` (`:313`) counts a
    proved codex leaf as confined and its ignored exemption as no gap. `_sandbox_expected` (`:373`)
    needed only its text changed.
* **Text**: a comment at `src/pdca_harness/config.py:261`, comments in `pdca.toml.jinja`,
  docs 00, 01, 05, 08, 09 and 11, architecture 08 §8.10, and 10 (Q11, R10).

## Beyond the brief, under its fail-closed rule

* `$CODEX_HOME/environments.toml` is refused like `CODEX_EXEC_SERVER_URL`: it also offers the model
  executors that a local proof cannot see.
* The proof also fails when a denied variable is still set (an operator's
  `shell_environment_policy.set` can put one back), when a pattern deny does not hold, or when
  `codex sandbox` exits non-zero after a good read.
* A `model` key that starts with `-` is refused, since codex would read it as an option.

## Tried and ruled out

* **Adding the profile beside `--sandbox`**: one line less in the reader, but `--sandbox` wins. As a
  mutation the live decoy leaks and 10 cells fail.
* **Passing `denyRead` to codex as it is**: bubblewrap cannot mount over a path through a symlink, and
  a path with a glob character matches files only. A nested deny has nothing to be mounted on; I infer
  that last one from bubblewrap's design and have not run it.
* **`--ignore-rules`**: not needed. A command that an operator's exec rule allows still goes through
  the sandbox under a profile with denies.
* **Proving once per Check round**: saves one `codex sandbox` run per retry, but config or environment
  can change between attempts.
* **Comparing a version number**: excluded by the brief.

Known and left alone: with no home directory found *and* `network_access` set, the "no home" note
prints twice for a codex leaf.

## Tests restated, because they pinned the old posture

* `tests/test_driver_slice.py`
  * `_stub_config` (`:74`), `test_advisory_sandbox_seeds_gate_logs_too` (`:514`) and
    `test_a_family_that_cannot_be_bounded_is_refused_the_exemption` (`:1996`): codex leaves get the
    template's argv, since an empty one is now refused.
  * `test_a_seed_that_fails_while_building_the_deny_is_a_failed_seed_too` (`:1844`): codex is now not
    spawned either. The docstring of `_not_spawned` (`:1833`) follows.
  * The new network flag: `test_a_codex_leaf_gets_the_network_grant_that_reaches_docker` (`:1922`),
    `test_no_network_grant_by_default` (`:1942`),
    `test_the_network_grant_does_not_ride_on_the_command_exemption` (`:1949`),
    `test_the_refusal_warning_states_the_posture_the_leaf_actually_gets` (`:1961`) and
    `test_claude_does_not_take_the_blanket_network_grant` (`:1977`).
  * `test_a_leaf_with_no_exemption_is_confined_all_the_same` (`:1985`): comment only.
  * `_unchanged_rows` (`:2292`) and `test_what_a_check_leaf_the_harness_does_not_confine_is_seeded`
    (`:2412`): gemini takes codex's place as the unconfined family.
* `tests/test_doctor.py`
  * `setUp` (`:301`) puts the new test's fake `codex` on PATH, so no row depends on the host's.
  * `test_project_sandbox_enabled_alone_says_nothing_about_a_leaf` (`:453`) and
    `test_a_family_that_cannot_be_bounded_needs_none_of_this` (`:474`): the codex row is now OK.
  * `test_posture_a_codex_reviewer_has_no_read_deny` is now `…_is_confined_by_its_own_policy`
    (`:587`), and `…_with_network_access_names_both` is now `…_names_that_alone` (`:596`).
  * `test_posture_a_gemini_reviewer_is_not_confined_either` (`:614`): the fix text.
  * `test_posture_each_check_advisory_gets_its_own_row` (`:730`) and
    `test_posture_an_invalid_reason_keeps_the_row_required` (`:862`): gemini is the unconfined leaf.
* `tests/test_families.py:259` `test_only_codex_has_a_network_opener`: the new flag.
* `tests/test_plan_advisory.py:124`
  `test_check_only_sandbox_grants_are_withheld_from_the_plan_review`: reads the flag from the profile,
  so it can still fail.
* `tests/test_leaf_confine_boundary.py:156`
  `test_a_patch_on_leaves_still_reaches_the_glue_left_there`: `_confine_and_seed` returns four values.
* `tests/test_leaf_status.py:174` `test_a_missing_leaf_binary_lands_in_section6_as_infra`: a gemini
  leaf, since the proof now meets a missing codex first.
* `tests/test_reviewer_target_git.py:37` `_cfg` and `tests/test_gate_input_integrity.py:1901`
  `test_a_lane_config_worktree_naming_a_filter_after_a_killed_driver`: a full codex argv.

## Refuting my own test

**(a) Genuine red? Yes.** The project's C4 script (`engine/scripts/run-verify.sh`), run on this
patch, says `C4 PASS — red without the fix, green with it`. With the production files reverted, all
19 offline tests of the new file fail (112 failures counting subtests), each on an assertion: 0 errors
and no failed import. The two live tests are skipped on both legs here. I also broke the fix in
single places on a copy, and each break was caught: no `approval_policy`, `--sandbox` kept, no
denies, no executor check, an advisory without the preflight, a read-only leaf keeping `--add-dir`, no
check for variables still set, no exit-code check, unresolved paths, doctor without the proof, and no
kill of a hung process group.

**(b) Production path? Yes.** Every cell goes through `leaves._run_review_sandboxed`,
`leaves._run_advisory_sandboxed` or `doctor.run`, with nothing between them and the `codex` on PATH.
The fake `codex` stands in for the vendor only. It obeys just the options it is handed, so a policy
missing from the argv fails, but it cannot show that a real codex enforces one. That is (a)'s job.

**(c) Does the fixture include the fault? Yes.** The fake home holds a decoy login at
`~/.config/gh/hosts.yml`, and a denied variable is set in the flow. The fake `codex` ignores the
policy, rejects it, hangs, or dies after obeying. The live pair adds the real binary, a model that
asks for an escalated command, and an operator config with `approvals_reviewer = "auto_review"`.

**A flaw this turned up in my own test, now fixed.** In my first C4 run the red leg took 520 s: rows
naming `claude -p` and `npx codex exec` started the host's real programs, since nothing refuses them
without the fix. `claude` stopped at an unknown option. `npx` asked the npm registry for a package
called `codex`, and this session's network block stopped it, so nothing was downloaded; on an open
host it would have run it. Both names, and `gh` for doctor's login check, are now stand-ins in the
fixture. I reran the patch's tests with recorders in place of the host's tools: the new file reaches
only the live test's `codex sandbox` probe. The red leg of the new file takes 2 s.

## Suite runs (`engine/scripts/run-suite.sh`)

* **Before the patch:** driver suite 4298 tests, 1 failure and 1 error.
* **With it:** 4319 tests and the same two, both from this session's sandbox:
  `test_real_installed_copy_nests` (the host's bwrap copy is not trusted in here) and
  `test_publisher_gh_finds_no_login_in_the_os_keyring_either` (`AF_UNIX` sockets are refused).
* **Root suite:** 3 errors in the worktree, before and after, from placeholder files the session puts
  there (`.mcp.json`, `.claude/*`) that `copytree` cannot read. On a clean clone with the patch,
  rendering and `copier update` work and one test fails: `test_render_then_slice`, because the rendered
  instance's own suite has those two failures and `test_no_pdca_toml_is_clean_error_not_traceback`.
  That one comes from the session as well: the test drops `TMPDIR`, `/tmp` is read-only here, so
  temp directories land below the rendered `pdca.toml`. I did not run the unpatched tree there.
* Both full runs came before the last edit to the new test file (the stand-ins above). C4 and the
  affected files were run again after it.

The target's commit hook is a secret guard with no formatter: `gitleaks` finds nothing in the patch
or the touched files, and `git diff --check` is clean. Nothing was committed or pushed.
