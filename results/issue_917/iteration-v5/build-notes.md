# Build notes — issue #917, reviewer sandbox posture shown in `pdca doctor` (re-plan 2026-12-03)

This file is withheld from the reviewer and is for the human at sign-off.

## Target and patch

**Target.** eduralph/pdca-harness @ `main` (`origin/main` = `cb3131b`).

**`patch.diff`.**
- 8 files, +691/−59, generated against `origin/main`.
- `git apply --cached --check` passes on a fresh `origin/main` index.
- It reverse-applies on the worktree.

**The worktree is not `origin/main`.** It is the stack base `0eb5675`: `5f11cf1` plus the pdca-integrate commits for #932 and #950.
- `doctor.py`, `config.py`, `families.py`, both test files, docs 05/09 and the template are byte-identical between that base and `origin/main`.
- `docs/08` differs only in #932's hunk at :452, which is unrelated and below this patch's hunk.
- `leaves.py` differs, but none of the functions doctor now calls. All `leaves.py` lines cited here are `origin/main`'s.

**Tests.** They ship inside `patch.diff`:
- `template/tests/test_doctor.py`, class `SandboxDeps` (`origin/main` :258);
- `template/tests/test_families.py`, class `SandboxConfig` (:278).

**Line numbers.** Lines marked "patched" are in the post-patch file. Since `config.py` and `doctor.py` are identical on the base, those are also the worktree's lines.

## What changed, item by item

### (b) `[leaves.sandbox] posture_reason` in `Config.load`

- **Field:** `template/src/pdca_harness/config.py:258` (patched), `leaf_posture_reason: str = ""`. It sits next to `leaf_network_access` (`origin/main` config.py:250).
- **Parse:** config.py:690-695 (patched), right after the `network_access` parse (`origin/main` :672-677). It fails closed in the same way:
  - only a `str` that still has text after `.strip()` counts, and the stored value is the stripped one;
  - a non-string, empty or whitespace-only value is treated as absent and prints `config: [leaves.sandbox] posture_reason must be a non-empty string, got … — treating it as ABSENT …` on stderr;
  - an absent key prints nothing.
- **Constructor keyword:** config.py:875 (patched), next to `leaf_network_access=` (`origin/main` :856).

### (c) The `pdca doctor` posture rows

All in `template/src/pdca_harness/doctor.py`, patched lines:

- **:228 `_Reading`** — `(role, confinement, refused)`.
- **:235 `_check_leaf_readings`** reads each command-mode Check leaf once.
  - The reviewer is `cfg.reviewer`.
  - Each `[[leaves.advisory]]` is built with `leaves._advisory_leaf(spec, "advisory", leaf_id)` (`origin/main` leaves.py:5361), the way `run_advisory_leaves` (:5479) builds it.
  - Stubs are skipped.
  - Each leaf is judged by `leaves._check_leaf_confinement` (:4648). `_LeafNotSpawned` (:4545) is caught and kept with its message; nothing else is caught.
- **:264 `_plan_review_leaves`** builds plan advisories with `_advisory_leaf(spec, "plan_advisory", id)`, as `_run_plan_advisory_leaves` (:5730) does.
- **:283 `_posture`** decides the status:
  - nothing weaker than the harness's own sandbox → OK;
  - something weaker, no reason recorded → MISSING `required=True`. The hint names what is weaker, then the fix, then "or record why in [leaves.sandbox] posture_reason";
  - something weaker, reason recorded → WARN `required=False`, quoting the reason.
- **:302 `_check_leaf_posture`**:
  - **Refused leaf** (`confinement is None`): MISSING, required, whatever the reason says.
  - **Exemption as a widening.** `unsandboxed_commands` counts only when the seed would actually write it: confined, or unconfined on a profile with `settings_scope_argv`. These are the seed rules at `origin/main` leaves.py:4878-4899.
  - **`network_access` as a widening.** It counts only when the spawn profile has `network_argv`, which is `_sandbox_argv` :4720-4721.
  - **Seeded domain grants** (`allowedDomains`, …) are never a widening.
  - **OK text:** "confined (<profile> profile): named-minimum deny (#935), credential variables unset, nothing widened".
- **:336 `_plan_leaf_posture`** returns OK iff `cfg.profile(leaf).settings_scope_argv`, which is `_seed_plan_sandbox_settings`' condition (:4977). A plan advisory never takes a `[leaves.sandbox]` grant.
- **:349 `_sandbox_expected(cfg, readings)`**:
  - The plan branch is unchanged.
  - For Check leaves it fires for any non-refused reading that is confined. Since #936, every confined leaf is seeded `enabled` + `failIfUnavailable` (:4878-4883).
  - It also fires for an unconfined reading whose spawn profile has `settings_scope_argv` when an exemption is set. That is the pre-#936 rule, still seeded at :4884-4899.
  - Refused leaves do not count.
- **`run()`**:
  - :933 takes the readings once.
  - :937-942 prints `== reviewer sandbox posture ==` and one `reviewer sandbox posture (<role>)` row per leaf.
  - :944 passes the same readings to `_sandbox_expected`.
- **Deps hint, :957-958.** The old text (`origin/main` doctor.py:810-811: "silently does NOT engage and the bounded exemption does not hold") is false once every seed carries `failIfUnavailable`, and it never fit a confined leaf with no exemption, which (c) now covers. It now says the sandbox cannot start, so the leaf refuses to run.
- **`--strict` needs no new code.** `_Report.row` (`origin/main` doctor.py:57-62) sets `non_ok` on any non-OK row, and `run` returns 1 on `strict and r.non_ok` (:881). docs 01-render-and-integrate.md:492 promises exactly this.

### (f) Docs and template

**Brief-listed:**
- `docs/09-configuration-reference.md:18` now says "all of its keys".
- docs/09 :173 lists `posture_reason`, with one sentence and a link to its docs/05 section.
- `docs/05-check.md:972-976` (patched; `origin/main` :972-974) says the deps rows fire for every confined claude Check leaf, with or without `[leaves.sandbox]`, and for a claude plan reviewer.
- docs/05 :1246-1269 (patched) is a new paragraph right after the grant table (`origin/main` :1233-1236; patched :1235-1238). It covers the posture row, a toml example, WARN under `--strict`, invalid values, and that a refused leaf stays MISSING.
- `template/pdca.toml.jinja`:
  - :889-891 says "ALL the sandbox keys";
  - :918-924 documents `posture_reason`;
  - :926 says "ONE table, ALL its keys";
  - :933 has the commented `# posture_reason = "…"  # doctor` line inside the same commented `[leaves.sandbox]` block.
  - I checked that the example block still parses with all three keys uncommented, and that the file has 0 active `[leaves.sandbox]` headers.

**Not brief-listed: `docs/08-command-reference.md:400-409`.** The old bullet said the deps are required "when a bounded `[leaves.sandbox]` exemption will be seeded … it silently does not confine". After (c) that is false: the rows now fire for every confined claude Check leaf, and the sandbox refuses rather than silently not confining. Leaving it would break the rubric's "docs/template in step" rule. The edit adds the posture-row bullet and rewords the deps bullet (+10/−4).

### Commit-readiness

- The target's hooks (`.pre-commit-config.yaml`) are `forbid-machine-local-files` plus two gitleaks hooks. There is no formatter and no Python linter in the hooks or CI.
- None of the 8 paths matches the `forbid-machine-local-files` regex.
- gitleaks was the hook's own pinned binary (pre-commit cache, rev `83d9cd68` = v8.30.1), with the guard's policy from the git dir (`[extend] useDefault = true`), run as `stdin --no-banner --redact --ignore-gitleaks-allow` over every changed file's content and over `patch.diff`: rc 0 for all 9.
  - I did not run `pre-commit run` itself: its hooks scan the staged blobs, which are the unpatched `HEAD` versions here, and I did not stage anything in the harness's worktree.
- Python lines added stay at 100 columns or fewer, as the code does. The one longer added line is the docs/09 Markdown table row, and the original row was already long.
- T2 (`run-docs-check.sh`) is clean: docs lint OK, 72 pages rendered, link audit OK.

## Decisions, and the alternatives ruled out (with their cost)

1. **Call `leaves._check_leaf_confinement` instead of re-deriving confinement in doctor.** The brief requires this anyway. A re-derivation would copy `origin/main` leaves.py:4545-4686: about 140 lines of allowed-shape, refused-argv and refused-env logic that would drift from the spawn. Calling it costs one try/except (doctor.py:257-260 patched).

2. **Build advisories with `_advisory_leaf`, not `_command_leaves` (`origin/main` doctor.py:279).** The `_command_leaves` variant is one line shorter, but it judges a leaf the run never spawns: its `LeafConfig(mode, family, argv)` drops the `agent`/`model`/`effort` keys the reading vets.
   - **Verified on a scratch copy:** with `_check_leaf_readings` mutated to take advisories from `_command_leaves`, `test_posture_an_advisory_is_read_as_its_spawn_builds_it` goes red. The advisory whose `model` is `--dangerously-skip-permissions` is reported "confined … OK", which is false.

3. **One reading per leaf per run, shared by the posture rows and `_sandbox_expected`.** `_check_leaf_confinement` prints operator warnings on stderr (`_note_ignored_overrides` :4636/4641, the "names Claude Code" warning :4672). Calling it from both places would print each warning twice. `test_posture_reads_each_check_leaf_once` checks this with a count of 1.

4. **Keep the pre-#936 exemption disjunct in `_sandbox_expected` rather than going "confined-only".** Dropping it saves 2 lines (`exempt = …` and the `or (exempt and …settings_scope_argv)` term). The cost is a regression: an unconfined custom family that has its own `settings_scope_argv` and an exemption is still seeded `enabled` + `failIfUnavailable` (:4884-4899). Its sandbox must start, and doctor would no longer say so. docs 05:909-910 says such a leaf keeps its grants and flag.
   - **Verified on a scratch copy:** the confined-only mutation turns `test_posture_an_unconfined_family_with_its_own_scope_flag_keeps_the_deps` red and nothing else.
   - The new rule is a superset of the old one.

5. **Catch only `_LeafNotSpawned`, not `Exception`.** The line count is the same. A broad catch would turn a genuine doctor/leaves bug into a "not spawned" row and hide it.

6. **A recorded reason gives WARN with `required=False`.** `_Report.row` fails the run on any non-OK required row, so a required WARN could never be unblocked by a reason. `--strict` still escalates it through `non_ok`.

7. **The reason is quoted with `json.dumps(…, ensure_ascii=False)`.** This costs `import json` and one call. It keeps the reason's boundaries visible and keeps a TOML-escaped newline or control character inside one row line, so it cannot print what looks like a row of its own. No test checks this; it is a rationale, not a claim.

8. **`getattr(cfg, "leaf_posture_reason", "")` plus a re-strip inside `_posture`.** This fails closed for a `Config` built by hand without going through `load` (tests, callers). It is 2 lines.

**Not done, per the brief:** no `leaves.py` change, no posture record, no §6/§5 items, no `DOWNSTREAM_OF_BRIEF`, no per-leaf reason, and no `posture_reason` in this instance's `pdca.toml`. I did not read the earlier iteration bundles.

## Evidence (red → green)

All runs used the project's own gate scripts or the documented `unittest` invocation, under `timeout`.

### C4 gate (`engine/scripts/run-verify.sh`) on the final `patch.diff`

- **Green:** `test_doctor` 73 tests OK, `test_families` 38 tests OK.
- **Red** (production hunks reverted): `test_doctor` 31 failures, `test_families` 9 failures. That is 40 failures across 29 distinct tests, 0 errors, 0 load failures.
- `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`, rc 0.
- Afterwards the worktree was byte-identical to its pre-C4 state.

### Pristine `origin/main` (exported, not the stack base)

- **Patch applied:** `test_doctor`, `test_families` and `test_leaf_sandbox_install.DoctorNestedUserns` → 122 tests OK. `DoctorNestedUserns` and `ShippedPdcaTomlExamples` / `ShippedPdcaTomlExamplePostures` are unchanged and green.
- **Only the patched tests applied:** 111 ran, 40 failures, 0 errors.
- **Full driver suite, `origin/main` + patch:** 3282 tests, 1 failure, the pre-existing one described under "Residual notes", item 1.

### T3 (`run-suite.sh`, both target suites, worktree = stack base + patch)

- **Driver suite:** 3310 tests, 1 failure, 2 skipped.
- **Root suite:** 52 tests, 1 failure: `test_render_then_slice`, whose rendered-instance suite (3310 tests, 10 skipped) hit the same single failure.
- Both failures are that same pre-existing test (item 1 below).

### T2

Clean (see above).

### Tests green on both legs, and why that is intended

- Pre-existing tests in these classes that test untouched behaviour: the `network_access` parse tests, the install-hint test, `test_a_stub_leaf_spawns_nothing_to_sandbox`, and `test_a_claude_plan_advisory_leaf_requires_the_sandbox_deps`.
- Three new or rewritten guards against over-reporting: `test_posture_stub_leaves_get_no_rows`, `test_posture_leaves_mode_stub_gives_no_rows`, and the rewritten `test_project_sandbox_enabled_alone_says_nothing_about_a_leaf`. These cannot fail before the fix, because no rows existed then. They fail if the fix ever summons rows or deps for a stub, or from the project's own `.claude/settings.json`.
- The rewritten `test_project_sandbox_enabled_alone_says_nothing_about_a_leaf` dropped its old premise, that a claude reviewer with no exemption gets no deps rows; that premise is false since #936 and (c). That falsifier now lives in `test_a_confined_claude_reviewer_needs_the_deps_without_an_exemption`, which is red on revert.

### The brief's revert falsifiers, each red on the C4 red leg

| Falsifier on revert | Test that goes red |
|---|---|
| codex + `network_access = true` → no row, rc 0 | `test_posture_a_codex_reviewer_with_network_access_names_both` (also `test_posture_a_codex_reviewer_has_no_read_deny`) |
| claude with no exemption → no bwrap/socat rows | `test_a_confined_claude_reviewer_needs_the_deps_without_an_exemption` |
| `posture_reason = ""` → silent | `test_a_non_string_or_blank_posture_reason_is_absent_and_reported` (7 subtests) |
| a valid reason → absent from the output | `test_posture_a_recorded_reason_warns_and_is_not_required` and `test_posture_reason_is_parsed_and_stripped` |

## Forced refutation of my own tests

**(a) Genuine red? Yes.**
- With the production hunks reverted, C4's red leg gives 40 failures, 0 errors, on the stack base.
- The same red came from my independent pristine-`origin/main` run with only the tests applied: 111 ran, 40 failures.
- The new `test_families` tests read the key through `getattr(cfg, "leaf_posture_reason", None)`, so they go red on an assertion, not on an `AttributeError`.
- Two alternatives were also mutation-tested (decisions 2 and 4), and each is caught by exactly one test.

**(b) Production path? Yes.**
- Every doctor test writes a real `pdca.toml` into a temp dir and runs `doctor.run(Config.load(...))`.
- That reaches the real `leaves._check_leaf_confinement`, `leaves._advisory_leaf`, the real `families` profiles and the real `_Report`.
- Only host probes are mocked, none of which this patch changes: `_have`, `subprocess.run` for CLI/auth/version probes, `_auth_probe`, `secret_guard_status`, `_nested_userns_probe`.
- The refused-environment tests clear or set the real `os.environ` keys (`NODE_OPTIONS`, `CLAUDE_CODE_RESTRICTED`) that `_check_leaf_confinement` reads.

**(c) Fixture includes the fault? Yes.** The fixtures are the weak postures themselves:
- codex and gemini reviewers;
- codex plus `network_access`;
- a claude exemption with and without a reason;
- custom families inside and outside an allowed claude shape;
- a custom family with its own scope flag;
- a refused `npx …` argv;
- a refused `NODE_OPTIONS` or `CLAUDE_CODE_RESTRICTED` environment;
- each invalid `posture_reason` type;
- missing deps (`_have` → False);
- a failing namespace probe.

None is curated out. The OK cases are positive controls next to them.

## External dependencies

None beyond what the brief lists. Everything was built and exercised locally, and nothing is declared for §6.

## Residual notes for the human

1. **A test fails before this patch, on pristine `origin/main`, on this host.** It is `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (subtest `family='claude', interactive=True`).
   - It fails on pristine `origin/main` and on the unpatched stack base. It still fails with a de-duplicated `PATH` and with `PATH=/usr/local/bin:/usr/bin:/bin`.
   - **Cause** (a scratch copy printed both values): the claude leaf's `PATH` gets `/usr/local/lib/pdca-harness/sandbox-bin` prepended, because #950's installer has run on this host, but the git-version probe's environment lacks it.
   - It is unrelated to #917 and probably worth its own issue: the #950/#932 interaction on hosts where `make sandbox-install` has run.
2. **This is a visible behaviour change at upgrade.**
   - `pdca doctor` now exits 1 for any instance with a command-mode codex or gemini reviewer, advisory or plan advisory, or with a claude exemption, until `posture_reason` is recorded. This instance is one of them.
   - Nothing in `make install` or the flow runs `doctor.run`. Its only caller is `cli.py:503`, and `preflight.py` uses `_expand_checks` only. So no pipeline breaks, but operators will see a new red row.
   - There is no CHANGELOG in the target to note it in; consider the release notes.
3. **`DoctorNestedUserns` is unchanged, per the brief, and has two weaknesses.**
   - Its fixture (`test_leaf_sandbox_install.py`, class at :1081) uses an exemption with no reason. Its `test_a_failing_probe_is_a_required_failure` `rc == 1` is therefore over-determined: the posture row alone now fails the run. `test_posture_a_failing_namespace_probe_is_required_for_a_confined_reviewer` restores the binding (no exemption, posture OK, rc 1 only from the probe).
   - The same class would go red on a host whose environment sets `NODE_OPTIONS` or `CLAUDE_CODE_RESTRICTED`: the reviewer is then refused, and per the brief a refused leaf adds no deps rows, so the probe row is absent. My `SandboxDeps` tests clear both variables.
4. **`copier update` may conflict for some instances.** The template's commented `posture_reason` line sits directly after the `network_access` line, so an instance that uncommented that block in place may get a conflict in that hunk. It is cosmetic and easy to resolve.
5. **Doctor now prints extra stderr lines.** Taking the readings prints `_check_leaf_confinement`'s operator warnings and `_advisory_leaf`'s `memory_max` note on stderr, once per run. These are the same lines a real run prints.
6. **The tracker body needs a descope annotation.** The posture record and the §6/§5 items were dropped by human ruling. That is a publish/human step; this patch does not do it.
