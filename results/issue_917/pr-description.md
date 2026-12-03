## Summary
**User impact:** The models that review a change can run with a much weaker sandbox
than the docs describe, and `pdca doctor` reports nothing. A codex or gemini reviewer
can read anything in the user's home directory, including credentials. Turning on
`network_access` opens the network for every command such a reviewer runs. A
`unsandboxed_commands` entry runs commands outside the sandbox. The user is told none
of this before a run. Doctor also skipped the sandbox-tool checks for a default claude
reviewer, although that reviewer refuses to start when the tools are missing. So a
missing `bubblewrap` or `socat` showed up only when a review failed.

This PR adds a sandbox row to `pdca doctor` for every reviewer, advisory and plan
reviewer. The row fails when the sandbox is weaker than the harness's own, unless the
operator has written down why in a new `[leaves.sandbox] posture_reason` setting.

Reported in [#917](https://github.com/eduralph/pdca-harness/issues/917).

## What to look at
- **The new doctor section**, `== reviewer sandbox posture ==`, with one row per
  reviewer. Each row is OK, MISSING (fails the run) or WARN (a reason is recorded).
- **The new setting**, `posture_reason`. It applies to the whole instance and is
  documented in the configuration reference, the Check guide and the shipped
  `pdca.toml` example.
- **The sandbox-tool rows** (`bwrap`, `socat`). They now appear for every sandboxed
  claude reviewer, not only for one with an exemption.

To try it, write a `pdca.toml` with a codex reviewer (`[leaves.reviewer]`
`mode = "command"`, `family = "codex"`, `argv = ["codex", "exec"]`) and
`[leaves.sandbox] network_access = true`, then run `pdca doctor`:
1. Before this PR there is no row about the reviewer's sandbox, and doctor exits 0.
2. With this PR, `reviewer sandbox posture (reviewer)` reads **MISSING**. It names both
   the missing read confinement and `network_access`, and doctor exits 1.
3. Add `posture_reason = "…"` under `[leaves.sandbox]`. The row reads **WARN** and
   quotes the reason. Doctor exits 0, and `pdca doctor --strict` still exits 1.

Then switch to a claude reviewer (`argv = ["claude", "-p"]`) with no exemption. The
row reads OK ("named-minimum deny"), and the `bwrap` / `socat` rows now appear.

**Behaviour change at upgrade:** an instance with a codex or gemini reviewer or plan
reviewer, or with a claude `unsandboxed_commands` exemption, now fails `pdca doctor`
until it drops the widening or records a `posture_reason`.

## Root cause
Doctor's only sandbox check (`_sandbox_expected`) looked at the tools a sandbox needs,
and only when an `unsandboxed_commands` exemption was set. It never looked at how a
reviewer would actually be confined. Since #936, every confined claude Check leaf is
seeded with a sandbox that must start, whether or not an exemption is set. Doctor had
not been updated to match, and codex/gemini leaves, which get no seeded read
confinement at all, were never reported.

## Fix
- **`config.py`**: a new `leaf_posture_reason` field, read from
  `[leaves.sandbox] posture_reason`. A non-string, empty or whitespace-only value
  counts as absent, and a `config: [leaves.sandbox] posture_reason …` line says so. It
  fails closed, like `network_access`.
- **`doctor.py`**:
  - `_check_leaf_readings` reads each command-mode Check reviewer and advisory once,
    through `leaves._check_leaf_confinement`. Advisories are built with
    `leaves._advisory_leaf`, as the spawn builds them. The posture rows and the
    dependency rows share that one reading, so the reading's stderr warnings print
    once.
  - `_check_leaf_posture`:
    - a confined leaf with no `unsandboxed_commands` is OK;
    - an unconfined leaf (codex, gemini, or a shape the harness does not confine)
      reports "no read deny", plus `network_access` when its profile has a network
      flag;
    - a leaf the harness refuses to spawn is MISSING whatever reason is recorded.
  - Seeded domain grants (`allowedDomains` and the like) are domain-scoped and are not
    counted as a widening.
  - `_plan_leaf_posture`: a plan reviewer is OK when it gets the plan seed. It is
    MISSING when it gets no seed. When the seed cannot hold because `NODE_OPTIONS` or
    `CLAUDE_CODE_RESTRICTED` is set, it is MISSING and not softened by a reason. The
    plan runner does not refuse in that environment the way a Check leaf does, so
    doctor is where the operator sees it.
  - `_posture`: with a reason recorded, a weaker posture becomes a WARN that is not
    required. `--strict` still escalates it, as it does every non-OK row.
  - `_sandbox_expected` now takes the shared readings. It requires `bwrap` / `socat`
    for any confined Check leaf, and a refused leaf no longer counts. The unconditional
    claude plan-reviewer branch is kept.
- **Docs and template**: `docs/05-check.md` (the posture rows next to the grant
  table, and when the `== leaf sandbox ==` rows fire), `docs/08-command-reference.md`
  (doctor's row list), `docs/09-configuration-reference.md` (the new key), and a
  commented `posture_reason` line in `template/pdca.toml.jinja`'s single
  `[leaves.sandbox]` example.
- **Tests**: six existing doctor tests are rewritten to the new rule, not weakened.
  `test_an_exemption_on_a_bounded_leaf_makes_the_deps_required`, for example, now
  records a reason, so that only the missing `bwrap` / `socat` rows can fail the run.
  `DoctorNestedUserns` gets the same treatment, and it clears `NODE_OPTIONS` /
  `CLAUDE_CODE_RESTRICTED` so that the host's environment cannot decide its result.

## Verification
Line numbers are on `main` with this patch applied.

- **Claim:** every command-mode reviewer, advisory and plan reviewer gets a posture
  row, judged from the reading its spawn uses.
  - **Checked:** `template/src/pdca_harness/doctor.py:235-262` (`_check_leaf_readings`)
    and `:942-954` (the section in `run`).
  - **Test:** `template/tests/test_doctor.py`, `SandboxDeps`:
    `test_posture_each_check_advisory_gets_its_own_row` (`:700`),
    `test_posture_an_advisory_is_read_as_its_spawn_builds_it` (`:717`) and
    `test_posture_reads_each_check_leaf_once` (`:679`).
- **Claim:** a weaker posture is a required failure that names what is weaker.
  - **Checked:** `doctor.py:283-333` (`_posture`, `_check_leaf_posture`).
  - **Test:** `test_posture_a_codex_reviewer_with_network_access_names_both` (`:567`),
    `test_posture_a_codex_reviewer_has_no_read_deny` (`:550`),
    `test_posture_an_exemption_without_a_reason_is_a_required_failure` (`:529`),
    gemini and other families at `:585-631`, and
    `test_posture_a_seeded_domain_grant_is_not_a_widening` (`:689`).
- **Claim:** a recorded reason turns MISSING into WARN, and `--strict` still fails on
  it. A refused leaf stays MISSING.
  - **Checked:** `doctor.py:296-298` (WARN, `required=False`) and `:304-308` (refused
    leaf).
  - **Test:** `test_posture_a_recorded_reason_warns_and_is_not_required` (`:540`),
    `test_strict_still_fails_on_a_recorded_reason` (`:663`) and the refused cases at
    `:632` and `:649`.
- **Claim:** a claude plan reviewer is MISSING when `NODE_OPTIONS` or
  `CLAUDE_CODE_RESTRICTED` would stop its seed from holding.
  - **Checked:** `doctor.py:336-358` (`_plan_leaf_posture`).
  - **Test:** `test_posture_a_claude_plan_advisory_in_a_refused_environment_is_required`
    (`:767`). It covers both variables, with and without a reason, and a codex control
    that stays WARN.
- **Claim:** the `bwrap` / `socat` rows match what is actually seeded.
  - **Checked:** `doctor.py:361-403` (`_sandbox_expected`).
  - **Test:** `test_a_confined_claude_reviewer_needs_the_deps_without_an_exemption`
    (`:489`) and the rewritten tests at `:377-480`.
- **Claim:** `posture_reason` parses strictly and fails closed.
  - **Checked:** `template/src/pdca_harness/config.py:691-696`, with the field at
    `:259`.
  - **Test:** `template/tests/test_families.py`, `SandboxConfig` `:332-359`.
- **Claim:** the nested-namespace test no longer depends on the host's environment.
  - **Checked:** `template/tests/test_leaf_sandbox_install.py:1081-1101`.
  - **Test:** the class passes with a clean environment, with `NODE_OPTIONS` set and
    with `CLAUDE_CODE_RESTRICTED` set. Before this change it failed 16 assertions
    whenever either variable was set.
- **Red → green:** with every non-test hunk reverted and the tests kept,
  `test_doctor` fails 32 tests and `test_families` fails 9. All are assertion
  failures, with no import errors. With the patch, `test_doctor`, `test_families` and
  `test_leaf_sandbox_install` pass: 171 tests. The docs lint, site render and link
  audit are clean.

**Known limits:**
- The `bwrap` / `socat` rows are not platform-gated. A default claude reviewer on
  macOS (Seatbelt, no `bwrap`) now fails `pdca doctor`. A follow-up issue will cover
  this.
- The full offline suite fails one test that also fails on `main` without this PR:
  `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (a `PATH`
  difference). A separate issue will cover it.
- `posture_reason` applies to the whole instance, not to a single leaf.

Fixes #917

https://claude.ai/code/session_01Kp2ALdonUYzzXzDcVzQbko
