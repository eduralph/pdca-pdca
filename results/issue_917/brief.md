# Brief — issue 917 / reviewer-sandbox-posture-visible

> Re-planned 2026-12-03 after iterate-plan (iteration-v4 sign-off ruling). This replaces the
> earlier brief, which also carried a per-spawn posture record and a SUMMARY §6/§5 item. Both
> are DROPPED by human ruling: sandbox security is a harness concern and is not reported
> through the Check beat or the bundle. This slice is `pdca doctor` plus one config key.

- **Slug:** reviewer-sandbox-posture-visible
- **Defect / goal:** An instance can run its Check reviewer, Check advisories or plan advisories under a sandbox weaker than the harness claims, and `pdca doctor` says nothing about it. `[leaves.sandbox] unsandboxed_commands` widens a confined claude Check leaf (seeded `excludedCommands`, `template/src/pdca_harness/leaves.py:4877-4882`). `network_access` opens a codex leaf's socket layer for every command (`leaves.py:4720`). A codex or gemini leaf reads none of the seeded policy, so it has no read confinement at all (`docs/05-check.md:702`, `:1236`). Doctor's only sandbox section (`template/src/pdca_harness/doctor.py:799-821`) checks the tools, and `_sandbox_expected` (`doctor.py:222-259`) still fires those rows for a reviewer or advisory only when an `unsandboxed_commands` exemption is configured (`:255-259`). Since #936, though, every confined claude Check leaf is seeded `enabled` + `failIfUnavailable` unconditionally (`leaves.py:4877-4882`). So a claude reviewer with no exemption gets no `bwrap` / `socat` / nested-namespace rows, yet it refuses to start without them. This instance's own codex reviewer runs with `network_access = true` and doctor is silent about it.
- **Success criterion:** Checked offline by unit tests on `doctor.run` output and exit code, and on `Config.load`.
  (b) **`posture_reason`:** `Config.load` reads a new instance-wide `[leaves.sandbox] posture_reason` string. A non-string, empty or whitespace-only value is treated as absent, and a `config: [leaves.sandbox] posture_reason …` line on stderr says so. This fails closed and mirrors `network_access`'s strict parse (`config.py:666-677`).
  (c) **doctor posture rows:** `pdca doctor` prints a "reviewer sandbox posture (<role>)" row for each command-mode Check reviewer (`[leaves.reviewer]`), each `[[leaves.advisory]]` and each `[[leaves.plan_advisory]]` leaf. Leaves that are stubs get no row. Each row judges the leaf the way the run will spawn it:
  - **Check reviewer / advisory:** judge by the spawn's own reading, `leaves._check_leaf_confinement(cfg, leaf)` (`leaves.py:4648`). Build each advisory as the spawn builds it, with `leaves._advisory_leaf` (`leaves.py:5361`).
    - **confined:** read posture is the "named-minimum deny" (#935) with env scrubbed. The row's text says "named-minimum deny", never just "read-denying": the deny is a fixed list, not all of `$HOME` (#855 sign-off, `sources/parent-855-SUMMARY.md` §10). The leaf is widened iff `unsandboxed_commands` is non-empty. The seeded network-key grants (`allowedDomains` / `allowLocalBinding` / `deniedDomains`, `leaves.py:3771-3775`, `:4831-4838`) are NOT a posture widening and do not make the row MISSING: they are domain-scoped, and docs 05 treats them as the strictly better alternative to an exemption. The fail-closed rule's "un-widened" means exactly "no `unsandboxed_commands`" for a confined leaf and "no `network_access`" for an unconfined one.
    - **one reading per leaf:** doctor calls `_check_leaf_confinement` exactly ONCE per Check leaf per `doctor.run`, and both the posture row and the widened `_sandbox_expected` read that one result. That function prints operator warnings on stderr (`leaves.py:4639-4645`, `:4674-4677`), so calling it twice would print each warning twice. `_sandbox_expected`'s only caller is `doctor.py:799`, so Do may change its signature to take the precomputed readings.
    - **not confined** (codex, gemini, or another family outside an allowed shape): no read deny the sandbox enforces. The leaf is widened by `network_access` iff `cfg.leaf_network_access` and its profile has `network_argv` (`leaves.py:4720`).
    - **refused:** `_LeafNotSpawned` means the leaf will not spawn at all. The row is MISSING and required, naming the reason. `posture_reason` does NOT soften it, because there is no posture to accept.
  - **Plan advisory:** read-denying iff `cfg.profile(leaf).settings_scope_argv`, i.e. it gets the plan seed with #935's deny (`leaves.py:4977-5033`). A plan advisory never takes a `[leaves.sandbox]` widening.
  - **Status for each row:**
    - Read-denying and un-widened → **OK**.
    - Otherwise, with no reason recorded → **MISSING, required** (`r.row(…, required=True)`, so `doctor.run` returns 1). The hint names what is weaker and both remedies: use a confined claude leaf or drop the widening key, or record why in `posture_reason`.
    - With `posture_reason` set → **WARN, not required**, quoting the reason. `_Report.row` (`doctor.py:57-62`) fails the run for ANY non-OK required row, so a WARN row must not be required, or the reason could never unblock it.
    - **`--strict` (intended, unchanged):** a WARN posture row still sets `non_ok`, so `pdca doctor --strict` exits 1 on a recorded `posture_reason` (`doctor.py:881`). This is the existing contract: docs 01:492 says `--strict` escalates "EVERY non-OK row (including WARN)". A recorded reason accepts a weaker sandbox. It does not make the sandbox OK, so CI under `--strict` should see it. Do NOT carve posture rows out of `non_ok`.

  **Refused leaf in `_sandbox_expected`:** a leaf whose reading raises `_LeafNotSpawned` is caught, never propagated, so doctor does not crash. It does NOT count toward the `bwrap` / `socat` rows, because the leaf will not spawn and has no sandbox to start. The run still fails, through that leaf's own required MISSING posture row.

  **Widened `_sandbox_expected`:** the existing `bwrap` / `socat` rows, and with them #950's nested-namespace row (`doctor.py:819-821`, unchanged), fire whenever any command-mode Check reviewer or advisory is confined (no exemption needed). The existing unconditional plan-advisory branch (`doctor.py:252-254`, #301 round 8) stays, and an unconfined (codex/gemini) leaf still never demands claude's dependencies.
  (f) **docs:**
  - `docs/09-configuration-reference.md:173`'s `[leaves.sandbox]` row lists `posture_reason`.
  - `docs/09-configuration-reference.md:18` ("`[leaves.sandbox]` takes both of its keys under one header") no longer counts the keys. It says "all of its keys", so it does not go stale again.
  - `docs/05-check.md`'s grant table (`:1233-1236`) points to the doctor posture row.
  - The `== leaf sandbox ==` paragraph (`:972`) says the rows now fire for every confined claude Check leaf.
  - `template/pdca.toml.jinja`'s single commented `[leaves.sandbox]` example (`:918-924`) gains a commented `posture_reason` line in the SAME table.
- **Falsifiability:** Offline, under this instance's C4 gate (`engine/scripts/run-verify.sh`). It runs every test MODULE the patch touches and reverts only the production hunks, keeping the tests. On the reverted tree (`origin/main`):
  - a codex reviewer with `network_access = true` gets no posture row and `doctor.run` returns 0;
  - a claude reviewer with no exemption gets no `bwrap` / `socat` row;
  - `posture_reason = ""` is silently ignored, with no `config:` line;
  - a valid `posture_reason` does not appear in doctor output.

  Each is an assertion failure in a module that still imports, because the tests use only existing API. Build and verify on plain `main`: every prerequisite (#934, #935, #936, #950) is merged (`origin/main` @ `cb3131b`).
- **Invariant to restore:** A Check or plan-review leaf whose sandbox is weaker than the harness claims is visible BEFORE a run, in `pdca doctor`, as a required failure unless the operator recorded why. The harness's dependency rows also match what it actually seeds. Sources: docs 05 "only the named commands escape" / the seeded-policy table (`docs/05-check.md:697-703`, `:1233-1236`), and the #289/#290 fail-closed doctrine that a missing sandbox is "a false security claim, not merely an absent feature" (`doctor.py:223-224`). Not a principles.md §6 structural/lifecycle category, so the Plan-exit gate does not apply. Scope names no mechanism anyway.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Ordering note:** No `Depends on`. The former prerequisites #934, #935, #936 and #950 are all merged to `main` (#978, #979, #996, #1022), so this builds on `main` directly. Sibling #916 is closed.
- **Surfaces:** data
- **Difficulty:** medium (rated up from low–medium). The production change is `config.py` plus `doctor.py`, but doctor now composes over `leaves._check_leaf_confinement` / `_advisory_leaf` semantics, and six existing doctor tests are rewritten. The reviewer must hold the confinement reading and the doctor exit semantics in view together.
- **Scope (one logical fix) / out of scope:**
  - **In scope:**
    - the `posture_reason` key in `config.py` (field + strict parse + `config:` line);
    - in `doctor.py`: the per-leaf posture rows and the widened `_sandbox_expected`, both reading the leaf the way the spawn reads it;
    - the docs 09 / docs 05 entries;
    - the `template/pdca.toml.jinja` comment;
    - the tests below.
  - **Out of scope (by human ruling, 2026-12-03):**
    - ANY change in `leaves.py`: doctor reads its existing functions, nothing is added there;
    - any posture record or spawn marker written beside Check output;
    - any `state.DOWNSTREAM_OF_BRIEF` entry;
    - any `assemble.collect_needs_human` §6 item or §5 line;
    - any other reporting of sandbox posture through the Check beat or the bundle. This on-bundle half is NOT pursued and no follow-up is filed.
  - **Also out of scope:**
    - existing Check-site sandbox handling, left as merged (#934's `sandbox-empty` filing, #936's `_FAIL_STARTUP` refusal);
    - #950's namespaces row, probe and installer;
    - the seeded policy itself;
    - codex read confinement (reported, not fixed);
    - changing what `unsandboxed_commands` / `network_access` do;
    - the builder, planner, sign-off, publisher, sizer, splitter and Act leaves;
    - a per-leaf `posture_reason` (instance-wide; per-leaf is an Act candidate, `sources/parent-855-SUMMARY.md` §10);
    - a `release/0.59` backport;
    - setting `posture_reason` in THIS instance's `pdca.toml`. After merge, pdca-pdca's codex reviewer will show a required MISSING row until the operator records a reason. That is expected, not a defect, and is an instance follow-up outside the patch.
- **Cases:**
  - **claude reviewer, no exemption:** posture OK (text names "named-minimum deny"). The `bwrap` / `socat` rows appear; #950's row appears on Linux with `bwrap` present.
  - **claude reviewer + `unsandboxed_commands`, no reason:** posture MISSING (required, rc 1), naming `unsandboxed_commands`.
    - The same with `posture_reason = "docker conformance gate, see ADR-x"`: WARN quoting it, rc unaffected by this row.
  - **codex reviewer, `network_access = false`:** MISSING, "no read deny". With a reason: WARN.
  - **codex reviewer, `network_access = true` (this instance):** MISSING naming both the missing read deny and `network_access`. With a reason: WARN.
  - **codex / gemini Check leaf:** never gets `bwrap` / `socat` rows from itself. An `unsandboxed_commands` key does not widen it, because `_seed_sandbox_settings` refuses it (`leaves.py:4884-4919`).
  - **gemini, or another family outside an allowed shape (unconfined, `deny_always`):** as codex, i.e. MISSING / WARN. Its deny binds only the Read tool unless its sandbox is on (`docs/05-check.md:703`).
  - **Another family in an allowed claude shape (confined on the generic profile):** judged as a confined leaf.
  - **claude-family Check leaf in a shape the harness refuses, or the doctor's environment sets a `_REFUSED_ENV` variable (`leaves.py:4538`):** MISSING, required, naming the refusal, with or without a reason. Doctor does not crash, and this leaf alone produces no `bwrap` / `socat` rows.
  - **`--strict` with a recorded reason:** a claude reviewer + `unsandboxed_commands` + `posture_reason`, with deps present. `doctor.run(cfg)` returns 0, and `doctor.run(cfg, strict=True)` returns 1.
  - **One reading per leaf:** a confined leaf whose `[families.claude]` table sets an ignored override. The `leaves: [families.claude] … ignored` stderr line appears exactly once in a `doctor.run`.
  - **Confined claude reviewer with a seeded `allowedDomains` grant (project `.claude/settings.json`), no exemption:** posture OK.
  - **Check advisory leaves:** each gets its own row, judged like the reviewer.
  - **Plan advisories:**
    - claude: OK, plus the existing `bwrap` / `socat` rows (unconditional branch kept);
    - codex: MISSING ("no read deny"), or WARN with a reason; never `bwrap` / `socat` rows from itself.
  - **Stub reviewer / stub advisories:** no posture row and no sandbox rows (as `test_a_stub_leaf_spawns_nothing_to_sandbox`, `test_doctor.py:400`).
  - **`posture_reason` that is non-string / empty / whitespace:** absent, plus a `config:` line. Rows stay MISSING. A valid value is stripped.
  - **`PDCA_LEAVES_MODE=stub`:** leaves load as stubs, so no rows (existing `Config.load` behaviour).
  - **Fail-closed rule for anything not listed:** a leaf whose posture the doctor cannot show is confined, read-denying, env-scrubbed and un-widened is MISSING (required) unless `posture_reason` records why. A leaf the harness will not spawn is MISSING regardless.
- **Repro instruction:** On `origin/main`, write a `pdca.toml` with `[leaves.reviewer] mode = "command"`, `family = "codex"`, `argv = ["codex", "exec"]` and `[leaves.sandbox] network_access = true`, then run `doctor.run(Config.load(tmp))`. No row mentions the network widening or the missing read confinement, and rc is 0. Swap in a claude reviewer (`argv = ["claude", "-p"]`) with no exemption: no `== leaf sandbox ==` section is printed, even though `leaves._check_leaf_confinement` returns `confined=True` and the seed sets `failIfUnavailable`.
- **External dependencies:** none (offline; the tests mock the doctor's tool lookup and its nested-namespace probe, as the existing SandboxDeps tests in test_doctor.py do).
- **Test file:** `template/tests/test_doctor.py`, with new tests appended to `SandboxDeps` (`:258`): one per posture case above, the WARN-is-not-required exit code, and the widened `_sandbox_expected`. Also `template/tests/test_families.py`, appended to `SandboxConfig` (`:278`, beside the `network_access` parse tests `:290-320`): `posture_reason` parsed, stripped, and absent + `config:` line for non-string / empty / whitespace values.
  - **Test setup:** clear `NODE_OPTIONS` / `CLAUDE_CODE_RESTRICTED` with `mock.patch.dict(os.environ, …)` in any test expecting a confined (OK) claude row, so the host's env cannot turn it into a refusal.
  - **Existing tests to REWRITE to the new rule (not weaken):**
    - `test_an_exemption_on_a_bounded_leaf_makes_the_deps_required` (`:320`): the new required MISSING posture row (exemption, no reason) would make rc 1 by itself. The test would still pass but would no longer prove that the deps rows are required. Add a `posture_reason` so that only the missing `bwrap` / `socat` rows can cause rc 1. Assert on `bwrap (` / `socat (` instead of the bare "leaf sandbox".
    - `test_present_deps_pass` (`:342`): claude + exemption now also gets a required MISSING posture row, so keep rc 0 by adding a `posture_reason`, and assert the WARN.
    - `test_project_sandbox_enabled_alone_says_nothing_about_a_leaf` (`:352`): the project settings still predict nothing. Prove it with a stub reviewer + `sandbox.enabled` → no rows, and/or a claude reviewer whose rows come from the reviewer, not the settings.
    - `test_a_family_that_cannot_be_bounded_needs_none_of_this` (`:365`): still no `bwrap (` / `socat (` row, but now a required MISSING posture row, rc 1.
    - `test_a_codex_plan_advisory_leaf_needs_no_claude_deps` (`:390`): same as `:365`.
    - `test_an_instance_with_no_sandbox_is_not_nagged` (`:409`): a claude reviewer with no exemption now DOES get the `bwrap` / `socat` rows. Rename it accordingly.
  - Do not assert on the bare substring "leaf sandbox" where a posture section header could contain it. Assert on the row names (`bwrap (`, `socat (`, `reviewer sandbox posture (`).
  - Import only existing API (`from pdca_harness import doctor` and `Config`). Read `posture_reason` through `Config.load(tmp)` from a written `pdca.toml` (as `test_doctor.py:301-310` does), never `Config(..., leaf_posture_reason=...)`, which raises `TypeError` on the reverted dataclass. That way the red leg fails on assertions, not imports.
  - Keep `template/tests/test_leaf_sandbox_install.py` (`DoctorNestedUserns`, claude reviewer + exemption) and `test_families.py`'s `ShippedPdcaTomlExamples` / `ShippedPdcaTomlExamplePostures` (`:357`, `:430`: one `[leaves.sandbox]` header) green unchanged.
- **Citations expected:** Do must cite path:line on the target branch for every change. Peers:
  - **Config key:** parse it like `network_access` (`config.py:666-677`) and add the field beside `leaf_network_access` (`config.py:250`, constructor `:856`).
  - **Spawn's reading of a Check leaf:** use `leaves._check_leaf_confinement` (`leaves.py:4648`). Do NOT re-derive it, since round 3's T5 finding was doctor judging a configuration Check would not use. Build each advisory with `leaves._advisory_leaf` (`leaves.py:5361`) as `run_advisory_leaves` does, importing `leaves` lazily inside the doctor function so doctor stays import-light.
  - **Rows:** add required rows like the sandbox section (`doctor.py:806-812`, `r.row(…, required=True)`).
  - **Reference (optional):** iteration-v4's `config.py` hunk (`iteration-v4/patch.diff:293-338`) is reusable as-is apart from its "§6" wording. Its `doctor.py` hunk (`:339-520`) shows the row shape, but it calls `leaves.sandbox_posture` / `state.posture_gap`, which do not exist on `main` and must NOT be added. Compute the posture inside `doctor.py` from the existing functions above. Ignore `sources/855-iteration-v2-record-doctor-hunks.diff`'s `assemble.py` / `state.py` hunks (dropped scope).
- **Prior-art check (triage cycles):**
  - **Merged history** (`git -C ../pdca-harness log --oneline origin/main -- template/src/pdca_harness/doctor.py`): `5f11cf1` (#950 namespaces row), `2024ac5` (#959 secret guard), `6f32bd5`, `3ead787`, `0f7418a`, `0183d3e`, `b0bc575`. None adds a posture row or touches `_sandbox_expected`'s exemption condition.
  - **Open PRs touching `doctor.py`:** none.
  - **Closed-unmerged PRs touching any of the affected paths** (`doctor.py`, `config.py`, `test_doctor.py`, `test_families.py`, docs 09, docs 05, `pdca.toml.jinja`): #648, #639, #637, #600, #599, #598. All are flow/stack/merge/gates work, unrelated to sandbox posture.
  - **`gh search issues "posture_reason"`:** #917 (this), #936 and #916 (closed, the prerequisite seed work).
- **Supersedes:**
  - `doctor._sandbox_expected`'s rule that reviewer/advisory rows fire only when "a `[leaves.sandbox] unsandboxed_commands` exemption is configured" (`doctor.py:226`), and the pinned doctor tests listed above.
  - #917's tracker body criteria (a) posture record, (d) SUMMARY §6/§5, and the `DOWNSTREAM_OF_BRIEF` entries: dropped by human ruling at the iteration-v4 sign-off (2026-12-03, `iteration-v4/SUMMARY.md` §9) and in this Plan session (sandbox security is harness-side, not reported through the Check beat).
  - The tracker body must be annotated with this descope before publish.
- **Disposition hint:** likely-fix

Plan-review response: I took five of the six plan-reviewer findings into the brief. (1) `--strict` failing on a recorded `posture_reason` is now stated as intended, citing docs 01:492, with a test. This is the planner's call and the human can overrule it at sign-off. (2) `test_doctor.py:320` is added to the rewrite list, with a `posture_reason` so the test still isolates the deps rows. (3) A refused leaf is caught in `_sandbox_expected` and does not count toward the deps rows, with a new case. (4) The brief now requires one `_check_leaf_confinement` call per leaf, with a once-only stderr test. (5) The seeded network-key grants are stated not to be a posture widening. (6) docs 09:18 is in scope. One remark does not hold: the reviewer said the `leaves.py` line citations run about 3 lines early, but on `origin/main` @ `cb3131b` `_check_leaf_confinement` is `:4648`, `_advisory_leaf` is `:5361`, `_REFUSED_ENV` is `:4538` and the network append is `:4720`. Those are the brief's own numbers, so they stand.

## Iteration 5 — carry-forward (from the previous attempt)
- Sign-off rationale: Human ruling at sign-off (2026-12-03): the production change is right. Keep it, and fix the two gaps below, which OVERRIDE the brief where it says otherwise. 1. DoctorNestedUserns (template/tests/test_leaf_sandbox_install.py:1083/:1087/:1161): OVERRIDES the brief's "keep … green unchanged". Re-verified on clean cb3131b + patch: the class passes on base but fails 16 assertions with the patch whenever NODE_OPTIONS or CLAUDE_CODE_RESTRICTED is set in the environment. Fix it: add a `posture_reason` to the class's `_EXEMPTION` so that only the nested-namespace row can make rc 1, which keeps the :1161 rc==1 assertion falsifiable. Clear NODE_OPTIONS / CLAUDE_CODE_RESTRICTED in its setUp, as SandboxDeps does. 2. Plan-advisory posture under CLAUDE_CODE_RESTRICTED (doctor.py:336-346 `_plan_leaf_posture`): OVERRIDES the brief's rule "read-denying iff settings_scope_argv". That variable stops Claude loading the seeded project settings (leaves.py:4541), so a claude plan advisory with it set in doctor's environment must NOT read OK. Make it MISSING (required), naming the variable, as the refused Check leaf is. Add a test. Read the existing leaves API only; still no leaves.py change. Keep unchanged: the --strict-on-WARN contract, the instance-wide posture_reason, and all other scope. The T3 publisher PATH failure (test_publisher_git_check_asks_with_the_environment_the_leaf_gets) happens on base too, so do not chase it. Build on plain origin/main cb3131b.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Human ruling at sign-off (2026-12-03): the production change is right. Keep it, and fix the two gaps below, which OVERRIDE the brief where it says otherwise.
  1. DoctorNestedUserns (template/tests/test_leaf_sandbox_install.py:1083/:1087/:1161): OVERRIDES the brief's "keep … green unchanged". Re-verified on clean cb3131b + patch: the class passes on base but fails 16 assertions with the patch whenever NODE_OPTIONS or CLAUDE_CODE_RESTRICTED is set in the environment. Fix it: add a `posture_reason` to the class's `_EXEMPTION` so that only the nested-namespace row can make rc 1, which keeps the :1161 rc==1 assertion falsifiable. Clear NODE_OPTIONS / CLAUDE_CODE_RESTRICTED in its setUp, as SandboxDeps does.
  2. Plan-advisory posture under CLAUDE_CODE_RESTRICTED (doctor.py:336-346 `_plan_leaf_posture`): OVERRIDES the brief's rule "read-denying iff settings_scope_argv". That variable stops Claude loading the seeded project settings (leaves.py:4541), so a claude plan advisory with it set in doctor's environment must NOT read OK. Make it MISSING (required), naming the variable, as the refused Check leaf is. Add a test. Read the existing leaves API only; still no leaves.py change.
  Keep unchanged: the --strict-on-WARN contract, the instance-wide posture_reason, and all other scope. The T3 publisher PATH failure (test_publisher_git_check_asks_with_the_environment_the_leaf_gets) happens on base too, so do not chase it. Build on plain origin/main cb3131b.
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v5/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
