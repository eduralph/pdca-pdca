# Build notes: #981, attempt 2

Line numbers are those of the patched files on `main` (`74df5b7`); "base" marks a line before the patch.

## Read this first

**Criterion (a) has not been seen to pass.** This session may not create a user namespace, so codex's
sandbox cannot start here ("No permissions to create a new namespace"), and the three live cells skip.
They must run, and not skip, on the gate host. C4's log shows it: in the green leg, the new file's
`Ran 25 tests` must be followed by a plain `OK`. Here it is `OK (skipped=3)`. To run them alone:

    cd template && PYTHONPATH=src python3 -m unittest -v tests.test_codex_check_leaf_confine.LiveCodex

NEEDS-HUMAN external dependency: codex-sandbox — criterion (a): the live cells with the real codex and its real sandbox, for the reviewer and the advisory, could not run in this session

```toml
[[doctor.checks]]
id    = "codex-sandbox"
cmd   = "codex sandbox -- /bin/sh -c :"
hint  = "codex's own sandbox must start here. On Linux it needs a bubblewrap that may create a user namespace (Ubuntu 24.04+: an AppArmor profile that grants userns), and the flow must not run inside another sandbox."
level = "WARN"
```

The brief registers `codex-cli`, which is present. What was missing is a host where its sandbox starts. If
the probe passes on the gate host, the full Check runs, which is what this needs.

## The sign-off's five points

1. **Two locations below one missing parent.** `_cut_where_closed` (`leaf_confine.py:953`), used by
   `_codex_denies` (`:965`), denies a location by its first part that is missing. No deny is dropped, and
   the test's home still has no `.cargo`. New offline cell, line 441 of the new test file:
   `test_a_location_that_is_not_there_is_denied_by_its_first_missing_part`. The fake `codex` now
   refuses what codex and bubblewrap refuse to mount, so attempt 1's bug turns 41 offline checks red.
2. **The false Fact.** Nothing relies on it. The rule holds for every missing location, not only for those
   that share a parent. Reason below.
3. **Login shell.** `allow_login_shell=false` is in the policy (`families.py:562`), and an override in the
   `argv` is refused (`:443`). In the new test file both are tested offline (lines 352 and 577), and there is
   a live cell (line 867).
   That alone was not enough, see the next section.
4. **The message.** It quotes what codex said and says what to do for each kind of cause
   (`leaf_confine.py:1073-1105`). Docs 11 has an entry for each.
5. **(a) on the gate host.** See above. I looked for the "further problems" with the method below and found
   four. Each is handled or refused with a reason, but for one case that docs 05 names.

## How I looked at the real codex without its sandbox

I put a stand-in for `bwrap` first on `PATH`. The real codex 0.179.0 built its full mount list, and the
stand-in replayed it against a model of bubblewrap 0.11's mount setup, failed where bubblewrap would, and
then ran the command with the masked files made unreadable through `strace`. It isolates nothing and is
**no evidence for (a)**. It is not in the patch.

* On attempt 1's rule it gives the gate's own error on `~/.cargo`, in 6 of 6 checks. On the new rule the
  live cells passed in every round (150 leaf runs in one series, with no retry needed).
* In about 1500 sandbox starts, every denied path was still masked at the end of the mount list.
* Every kind of mount that comes after `~/.cargo` had already worked on the gate host before it failed there.

## What it turned up

* **One missing location is enough to break it.** While a command runs, codex keeps an empty file on the
  host in place of a missing `~/.docker`. A second codex that starts meanwhile, or any codex after one was
  killed, then fails on `~/.docker/config.json` ("Not a directory"). Two can run at the same time: the
  reviewer and the advisories with `check_leaf_concurrency` above 1 (`_run_pooled`, `leaves.py:6948`), and
  two bundles in two lanes (`flow.py:1073`). Cutting only paths that share a parent would leave this in;
  cutting all fixes both.
* **A start-up file can put a variable back without a login shell.** Inside codex's sandbox bash takes itself
  for a remote shell and reads `~/.bashrc`; with `SHLVL` set it reads `$BASH_ENV`. The proof ran in
  `/bin/sh` and could not see that. It now runs in the shell the leaf's commands get (`_codex_shell`,
  `leaf_confine.py:994`), and the leaf is refused when a variable is set again.
* **An organisation can forbid `approval_policy = "never"`.** codex then asks after all, without a word, and
  an operator's `approvals_reviewer = "auto_review"` lets the command out, with `/` writable (the credentials
  stay denied). So the policy also sets `approvals_reviewer="user"` (`families.py:563`). **You did not ask for
  this one.** I saw both sides on the real codex, with a made-up organisation login and a local server. That
  also showed that `codex sandbox` loads such settings as `codex exec` does: when they replace the harness's
  profile, the proof refuses the leaf. If they require the reviewing model too, nothing on the argv helps;
  docs 05 names that gap. Only the argv is asserted (new test file, line 360): a live cell would have to
  imitate codex's managed-settings service.
* **Codex's standalone installer puts codex in `~/.codex`**, which is denied, so its sandbox cannot start
  itself. The refusal now says so (`_advice`, `leaf_confine.py:1091`).

## Known limits

* A home that is itself `/tmp` or `$TMPDIR` must hold `~/.aws` and `~/.codex`, or the leaf is refused:
  codex mounts its own directory over a missing one there. Documented with the way out.
* A killed codex leaves empty files in a home below `/tmp`. That is codex's doing. Documented.
* With no `SHLVL` in the flow, a `$BASH_ENV` file that sets a variable is not seen by the proof, and a
  nested `bash` would read it. The leaf could read that file as a file anyway.
* Not tried: macOS, and zsh (there is none here). For `~/.zshenv` I rely on zsh's documentation; the order
  of the fallback shells (bash, then zsh) is from my knowledge of codex's source.

## What an upgrade changes

* A codex reviewer whose `argv` has `--dangerously-bypass-approvals-and-sandbox` is refused. **This
  instance's reviewer has it.** Put the template's `argv` back, and keep `network_access = true` if the
  reviewer needs the network. `posture_reason` then has to accept only that.
* A codex from the standalone installer is refused.

## Where each change is

* **Reading the argv, composing the policy** (`src/pdca_harness/families.py`): profile name `:113`, network
  flag `:148` (base `:140`), `codex_check_argv` `:469`, `codex_policy_argv` `:540`.
* **Confinement** (`src/pdca_harness/leaf_confine.py`): `_codex_confinement` `:1243`, called at `:1303`;
  codex leaves `_NOT_CLAUDE_FAMILIES` `:915` (base `:905`); `_CodexPolicy` `:1009`, its `prove` `:1029` and
  `_run` `:1108`; `_codex_elsewhere` `:1227`. New since attempt 1: `:953`, `:994`, `:1091`, and the denies
  are now worked out once per leaf, so the proof and every retry use the same ones.
* **Spawn** (`src/pdca_harness/leaves.py`): `_invoke`'s `preflight` `:885`, called at `:973`;
  `_confine_and_seed` `:6285`; both Check sites `:6350`, `:6401`, `:7067`, `:7099`; the filing of a refusal
  `:1426`, `:1707`, `:6272`, `:6279`, `:6449`; import list `:108-132`.
* **Doctor** (`src/pdca_harness/doctor.py`): `_check_leaf_readings` `:236` runs the same `prove` (`:267`);
  `_check_leaf_posture` `:313`; `_sandbox_expected` `:373` (docstring only).
* **Text**: `config.py:261`, `pdca.toml.jinja`, docs 00, 01, 05, 08, 09, 11, architecture 08 §8.10 and 10
  (Q11, R10). New in this attempt, because the change made them false or left codex out: `README.md:206`,
  and in `template/PCDA/quality-cycle/` `03-cycle-automation.md:155` and `08-glossary.md:376`.

## Tried and ruled out

* **Cutting only paths that share a missing parent**, the literal wording of point 1: about as many lines,
  but the second-codex failure above stays. I ran that case.
* **Creating the missing directories before the spawn**: writes into the operator's home.
* **Making a home at `/tmp` work**: the harness would have to know codex's own protected names and leave out
  its deny for them.
* **Unsetting `BASH_ENV` and setting `SHLVL` in the policy**: two more keys, and zsh's `~/.zshenv` is still
  read. Checking what the shell really gets covers all of them.
* **`--ignore-rules`**: not needed. With a saved rule that allows the command, codex still ran it in the
  sandbox.
* From attempt 1, unchanged: adding the profile beside `--sandbox` (the mode wins), comparing version
  numbers (the brief excludes it), one proof per Check round (config can change between attempts).

## Tests restated, because they pinned the old posture

Unchanged since attempt 1.

* `tests/test_driver_slice.py`
  * `_stub_config` (`:74`), `test_advisory_sandbox_seeds_gate_logs_too` (`:514`) and
    `test_a_family_that_cannot_be_bounded_is_refused_the_exemption` (`:1996`): codex leaves get the
    template's argv, since an empty one is now refused.
  * `test_a_seed_that_fails_while_building_the_deny_is_a_failed_seed_too` (`:1844`): codex is not spawned
    either. The docstring of `_not_spawned` (`:1833`) follows.
  * The new network flag: `:1922`, `:1942`, `:1949`, `:1961`, `:1977`. Comment only: `:1985`.
  * `_unchanged_rows` (`:2292`) and `test_what_a_check_leaf_the_harness_does_not_confine_is_seeded`
    (`:2412`): gemini takes codex's place as the unconfined family.
* `tests/test_doctor.py`
  * `setUp` (`:301`) puts the fake `codex` on `PATH`, so no row depends on the host's.
  * `:453` and `:474`: the codex row is now OK. `:587` and `:596` are renamed for the new posture. `:614`:
    the fix text. `:730` and `:862`: gemini is the unconfined leaf.
* `tests/test_families.py:259`: the new flag.
* `tests/test_plan_advisory.py:124`: reads the flag from the profile, so it can still fail.
* `tests/test_leaf_confine_boundary.py:156`: `_confine_and_seed` returns four values.
* `tests/test_leaf_status.py:174`: a gemini leaf, since the proof now meets a missing codex first.
* `tests/test_reviewer_target_git.py:37` and `tests/test_gate_input_integrity.py:1901`: a full codex argv.

## Refuting my own test

**(a) Genuine red? Yes, offline.** The project's C4 script says `C4 PASS — red without the fix, green with
it`. With the production files reverted, 125 checks of the new file fail, each on an assertion. I also broke
the fix in 21 single places on a copy, and all 21 were caught: among them no cut (attempt 1's bug), a cut at
missing parts only, no `allow_login_shell`, the proof in `/bin/sh`, no preflight, `--sandbox` kept. For the
live cells I could only show this with the stand-in: they go red without the cut, without
`allow_login_shell`, without the two approval keys (either one alone holds), with `--sandbox` kept, and with
paths left through symlinks.

**(b) Production path? Yes.** Every cell goes through `leaves._run_review_sandboxed`,
`leaves._run_advisory_sandboxed` or `doctor.run`, with nothing between them and the `codex` on `PATH`. The
fake `codex` stands in for the vendor only. It cannot show that a real codex enforces anything: that is (a).

**(c) Does the fixture include the fault? Yes.** The new cell's home lies where the leaf may write and has
no `.cargo`, two more locations below one missing directory, an empty `.docker` as a killed codex leaves it,
and a directory nobody may search. The live home has the decoy, a second one behind a symlink, no `.cargo`,
login profiles that set the token again, and a config that asks for a login shell and for a reviewing model.

## Suite runs

The project's runner (T3) on two clean clones of `74df5b7`, in this session:

| | driver suite | root suite |
|---|---|---|
| unpatched | 4298 tests, 1 failure, 1 error | 62 tests, 1 failure |
| patched | 4323 tests, the same two | 62 tests, the same one |

They come from this session's sandbox: `test_real_installed_copy_nests` (root-owned files look foreign in
here), `test_publisher_gh_finds_no_login_in_the_os_keyring_either` (`AF_UNIX` sockets are refused), and
`test_render_then_slice`, which runs that suite again inside a rendered instance, where one more test fails
for the same kind of reason, patched or not. In the worktree itself the root suite has 3 errors instead,
from placeholder files the session puts there.

The live cells are the only ones in the driver suite that start the host's `codex`: with one first on `PATH`
that only logs and fails, nothing else called it. So on a host where codex works, no other test runs a real
one. The nested suite that `test_render_then_slice` runs has no `codex` on its `PATH`, so the live cells
always skip there, on any host.

T2 (docs lint, link audit) is clean, `gitleaks` finds nothing, and `git diff --check` is clean. The patch
applies to a clean `74df5b7`. Nothing was committed or pushed. `codex --version`, `codex features list` and
one plain `codex sandbox` ran with the operator's real environment; all other codex runs had a throwaway home.
