# Build notes: #981, attempt 3

Line numbers are those of the patched files on `main` (`74df5b7`); "base" marks a line before the patch.
Code files are in `template/src/pdca_harness/`, tests in `template/tests/`. "The new test file" is
`template/tests/test_codex_check_leaf_confine.py`.

## Read this first

**Criterion (a) has not been seen to pass with this patch.** This session may not create a user namespace,
so codex's sandbox cannot start here ("No permissions to create a new namespace"), and the four live cells
skip. They must run, and not skip, on the gate host. C4's log shows it: in the green leg, the new file's
`Ran 28 tests` must be followed by a plain `OK`. Here it is `OK (skipped=4)`. To run them alone:

    cd template && PYTHONPATH=src python3 -m unittest -v tests.test_codex_check_leaf_confine.LiveCodex

NEEDS-HUMAN external dependency: codex-sandbox — criterion (a): the live cells with the real codex and its real sandbox, for the reviewer and the advisory, could not run in this session

```toml
[[doctor.checks]]
id    = "codex-sandbox"
cmd   = "codex sandbox -- /bin/sh -c :"
hint  = "codex's own sandbox must start here. On Linux it needs a bubblewrap that may create a user namespace (Ubuntu 24.04+: an AppArmor profile that grants userns), and the flow must not run inside another sandbox."
level = "WARN"
```

In attempt 2 this probe passed on the gate host and the live cells ran there. This patch needs the same. The
fourth live cell is new and has never met the real sandbox.

## The two changes you asked for

This is attempt 2's patch plus two changes. They touch 7 of its 26 files: `families.py`, `leaf_confine.py`,
docs 05 and 11, and three test files. The other 19 are as they were.

**1. Every known way to a remote executor is refused.** `_codex_elsewhere` (`leaf_confine.py:1228`) refuses
the leaf when the flow sets a variable whose name starts with `CODEX_EXEC_SERVER_` (`families.py:451`) to
anything but an empty value. The refusal names each such variable and no value. Doctor takes the same reading.

* Tests, in the new test file: `test_a_flow_that_runs_the_commands_elsewhere_is_refused` (`:637`), for the
  reviewer and the advisory, and the doctor cell `test_a_flow_that_runs_the_commands_elsewhere_is_a_required_failure`
  (`:777`). Both try the URL, the three registry variables together, each of the three alone, and a made-up
  later name.
* Docs 05 `:1272` and docs 11 `:292`.

**2. codex's own login is unset for the commands.** `CODEX_API_KEY` and `CODEX_ACCESS_TOKEN` are in
`_DENIED_ENV_VARS` (`leaf_confine.py:228`), so the commands of a claude leaf lose them too, as you wanted.
codex itself still gets both.

* Tests of both halves, in the new test file. Offline (`:375`): codex is started with both, and its policy
  takes both from the commands. Live (`:929`): the real codex logs in with each of them, seen in every request
  the model server gets, and the command finds neither set. A config that puts one back is refused (`:656`).
* Docs 05 `:996` and the pinned list, `test_driver_slice.py:753`. The three lists are identical (35 names).

## What the real codex does with these variables

Seen on codex-cli 0.179.0, with a throwaway home, made-up values and loopback servers only.

| Set in the flow | Where the leaf's command ran |
|---|---|
| nothing | here |
| `CODEX_EXEC_SERVER_URL`, an address | not here: codex opened a websocket to that address |
| the three `CODEX_EXEC_SERVER_NOISE_*` names from your note | not here: codex called the registry they name |
| only one or two of those three, or one of them empty | nowhere: codex stops with an error |
| the URL empty, or all three empty | here, which is why an empty value is not refused |

* I listed every `CODEX_*` name in codex's binary. Going by the names, none outside `CODEX_EXEC_SERVER_*` is about
  an executor.
* The prefix also refuses a few names that move nothing by themselves, such as
  `CODEX_EXEC_SERVER_NOISE_CHATGPT_ACCOUNT_ID`. You said that is fine, and it errs on the safe side.
* Before the change, a command could print either login variable. codex logs in with each of them alone.

## Open, for you to weigh

* **Three more names look like logins:** `CODEX_CONNECTORS_TOKEN`, `CODEX_GITHUB_PERSONAL_ACCESS_TOKEN` and
  `CODEX_GUARDIAN_DECISIONS_API_KEY` are in codex's binary too. The harness does not unset them. You named
  two, so I added two. I have not looked at what codex does with these.
* **One check was blocked.** A command could still read a login from a process that was started with it and
  that it can see under `/proc`. codex asks `bwrap` for a process namespace of its own and a fresh `/proc`, so
  codex's own process should be out of sight. I don't know whether the first process *inside* was started with
  the variable. I wanted to record which of these names each process above my `bwrap` stand-in (below) was
  started with. The session's auto-mode check refused that command, and I did not try another way. The
  question is as old as attempt 1 and concerns every variable on the list. On a host where codex's sandbox
  starts, this settles it with a made-up value (not run by me); every count should be 0:

      CODEX_API_KEY=decoy-981 codex sandbox -c 'shell_environment_policy.exclude=["CODEX_API_KEY"]' -- \
          sh -c 'grep -c decoy-981 /proc/[0-9]*/environ'

* **A `[cloud]` table in codex's config** takes one key whose name I could not find. So I can't rule out that
  it moves commands. The `--cloud` option is refused.
* **Left as they were, since you asked for two changes only:**
  * `--json` in a leaf's `argv` meets the profile's own `--json`, and `--model` a `model` key. codex then
    exits 2, so the leaf dies, while doctor says OK. No credential is exposed.
  * Doctor does not see a target that lies in a denied directory. The spawn refuses it.
  * The code review's optional notes.
* The size check will probably fire again: 183 KB, 26 files. Sign-off kept the slice whole.

## What an upgrade changes

* A codex reviewer whose `argv` has `--dangerously-bypass-approvals-and-sandbox` is refused. **This
  instance's reviewer has it.** Put the template's `argv` back, and keep `network_access = true` if the
  reviewer needs the network. `posture_reason` then has to accept only that.
* A codex from its standalone installer is refused: it lives in `~/.codex`, which is denied.
* New: a flow that sets a `CODEX_EXEC_SERVER_*` variable gets no codex Check leaf, and a test that needs
  `CODEX_API_KEY` or `CODEX_ACCESS_TOKEN` no longer finds it, under a claude leaf as well.

## Where each change is

New in this attempt is what the section above names. The rest is attempt 2's, at these lines:

* **Reading the argv, composing the policy** (`families.py`): profile name `:113`, network flag `:148` (base
  `:140`), `codex_check_argv` `:472`, `codex_policy_argv` `:543`, with `allow_login_shell=false` `:565` and
  the two approval keys `:566`.
* **Confinement** (`leaf_confine.py`): `_codex_confinement` `:1247`, called at `:1307`; codex leaves
  `_NOT_CLAUDE_FAMILIES` `:916` (base `:905`); `_cut_where_closed` `:954`, `_codex_denies` `:966`,
  `_codex_shell` `:995`; `_CodexPolicy` `:1010`, its `prove` `:1030`, `_advice` `:1092` and `_run` `:1109`.
* **Spawn** (`leaves.py`): `_invoke`'s `preflight` `:885`, called at `:973`; `_confine_and_seed` `:6285`; both
  Check sites `:6350`, `:6401`, `:7067`, `:7099`; the filing of a refusal `:1426`, `:1707`, `:6272`, `:6279`,
  `:6449`; import list `:108-132`.
* **Doctor** (`doctor.py`): `_check_leaf_readings` `:236` runs the same `prove` (`:267`);
  `_check_leaf_posture` `:313`; `_sandbox_expected` `:373` (docstring only).
* **Text**: `config.py:261`, `template/pdca.toml.jinja`, `README.md:206`, docs 00, 01, 05, 08, 09, 11,
  architecture 08 §8.10 and 10 (Q11, R10), and in `template/PCDA/quality-cycle/`
  `03-cycle-automation.md:155` and `08-glossary.md:377`.

## Tried and ruled out

* **Listing the four variables instead of a prefix.** The same size: one constant and one test either way. But
  the next name a codex adds would pass unseen, which is how the registry route was missed.
* **Refusing an empty variable too.** codex reads it as unset, so this would only stop flows that work.
* **Dropping the login variables from the leaf's own environment.** codex could not log in. You ruled it out,
  and the tests catch it.
* From attempts 1 and 2, unchanged (reasons in `iteration-v2/build-notes.md`): adding the profile beside
  `--sandbox`, comparing version numbers, one proof per Check round, cutting only paths that share a missing
  parent, creating missing directories, making a home at `/tmp` work, unsetting `BASH_ENV`, `--ignore-rules`.
  The known limits listed there still hold.

## How I ran the live cells here

I put a stand-in for `bwrap` first on `PATH`. It makes the files codex asks to hide unreadable and isolates
nothing. It is **no evidence for (a)** and is not in the patch. It does show that the new cell works with the
real codex: its login, its requests, and the environment it gives a command. All four live cells passed in 24
of 24 rounds, 12 of them with twice as many busy loops as cores.

## Refuting my own test

**(a) Genuine red? Yes, offline.** The project's C4 script says `C4 PASS — red without the fix, green with
it`. With the production files reverted, all 24 offline cells of the new file fail. That removes the whole
patch, so I also ran the new tests on attempt 2's production code, where only this attempt's changes are
missing: 28 checks in six tests fail, and nothing else in the three test files this attempt touched.

* Change 1: `:637` and `:777`.
* Change 2: `:375` and `:656`, and in `test_driver_slice.py`
  `test_seed_unsets_the_credential_variables_and_masks_nothing` (`:1558`) and
  `test_network_only_seed_carries_the_same_deny` (`:1585`).

I then broke the two changes in nine ways on a copy, and each was caught: only the URL refused, only the
registry names refused, only the first name reported, a value reported, an empty variable refused, either
login name missing, both missing, and both taken from codex itself. For the new live cell I could show this
only with the stand-in: it fails when either name is missing, and when both are taken from codex itself.

**(b) Production path? Yes.** Every cell goes through `leaves._run_review_sandboxed`,
`leaves._run_advisory_sandboxed` or `doctor.run`, with nothing between them and the `codex` on `PATH`. The
fake `codex` stands in for the vendor only. It cannot show that a real codex enforces anything: that is (a).

**(c) Does the fixture include the fault? Yes.** The flow really sets each variable, and the fake `codex`
keeps to the policy, so the proof would pass and the leaf would run if the harness did not refuse it. That is
the fault from sign-off. In the login cells the leaf's own environment holds the login, and the live one asks
the model to have a command print it.

## Tests restated, because they pinned the old posture

New in this attempt: only the two names in the pinned list (`test_driver_slice.py:753`), and the `setUp` of
`test_doctor.py` now clears every `CODEX_EXEC_SERVER_*` name (`:314`) where it cleared the URL. From before:

* `test_driver_slice.py`
  * `_stub_config` (`:74`), `test_advisory_sandbox_seeds_gate_logs_too` (`:514`) and
    `test_a_family_that_cannot_be_bounded_is_refused_the_exemption` (`:1997`): codex leaves get the
    template's argv, since an empty one is now refused.
  * `test_a_seed_that_fails_while_building_the_deny_is_a_failed_seed_too` (`:1845`): codex is not spawned
    either. The docstring of `_not_spawned` (`:1834`) follows.
  * The new network flag: `:1923`, `:1943`, `:1950`, `:1962`, `:1978`. Comment only: `:1986`.
  * `_unchanged_rows` (`:2293`) and `test_what_a_check_leaf_the_harness_does_not_confine_is_seeded`
    (`:2413`): gemini takes codex's place as the unconfined family.
* `test_doctor.py`
  * `setUp` (`:301`) puts the fake `codex` on `PATH`, so no row depends on the host's.
  * `:454` and `:475`: the codex row is now OK. `:588` and `:597` are renamed for the new posture. `:615`:
    the fix text. `:731` and `:863`: gemini is the unconfined leaf.
* `test_families.py:259`: the new flag.
* `test_plan_advisory.py:124`: reads the flag from the profile, so it can still fail.
* `test_leaf_confine_boundary.py:156`: `_confine_and_seed` returns four values.
* `test_leaf_status.py:174`: a gemini leaf, since the proof now meets a missing codex first.
* `test_reviewer_target_git.py:37` and `test_gate_input_integrity.py:1901`: a full codex argv.

## Suite runs

The project's runner (T3) on two clean clones of `74df5b7`, both in this session:

| | driver suite | root suite |
|---|---|---|
| unpatched | 4298 tests, 1 failure, 1 error | 62 tests, 1 failure |
| patched | 4326 tests, the same two | 62 tests, the same one |

None of them comes from the patch: they fail the same way without it, and on the gate host both suites passed
in attempt 2. They are `test_real_installed_copy_nests` (root-owned files look foreign in here),
`test_publisher_gh_finds_no_login_in_the_os_keyring_either` (a socket is refused), and
`test_render_then_slice`, which runs that suite again inside a rendered instance, where
`test_no_pdca_toml_is_clean_error_not_traceback` fails as well.

C5 passes. The docs gate (lint, render, link audit) is clean, `gitleaks` finds nothing, and
`git diff --check` is clean. The patch applies to a clean `74df5b7`. After T3 I only reworded two docstrings in
the new test file; C4, C5 and `gitleaks` ran on the final patch. Nothing was committed or pushed. With the operator's real environment I ran only `codex --version`,
`codex exec --help` and one plain `codex sandbox`; all other codex runs had a throwaway home.

`standin-eo8z8v_v/` in the output directory holds only my `bwrap` stand-in, from a run that was stopped.
