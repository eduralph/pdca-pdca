# Result — issue 917 / reviewer-sandbox-posture-visible

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: Checked offline by unit tests on `doctor.run` output and exit code, and on `Config.load`.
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
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: 

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — patch adds no new test file — nothing to assert

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 shape: docs lint + site render link audit: pass — docs lint clean, site render + link audit clean
- T2 host CI parity: target docs-check.yml on the pushed tree: pass — host CI parity on the patched tree — docs lint clean, site render + link audit clean
- T3 runtime: render/update-compat + offline driver suites: fail — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review #917 adds reviewer and advisory sandbox posture to `pdca doctor`, adds an instance-wide `posture_reason` for weaker configurations, and extends the sandbox dependency checks to confined Check leaves.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief makes the posture rows, refusal handling, and exit codes falsifiable at the doctor and config entry points. `brief.md:9`, `brief.md:19`, `brief.md:34` |
| C2 Reproduction (red pre-fix) | PASS | With the production fix stashed, 40 assertions failed across 111 tests. The base CLI also returned 0 for a Codex reviewer with network access and printed no posture row. `template/tests/test_doctor.py:567`, `template/tests/test_families.py:348`, `gate-logs/C4-verify.log:24` |
| C3 Change | PASS | The change delivers the doctor and config behavior with the shipped TOML example. The additional command-reference edit updates the documentation for the same command. `template/src/pdca_harness/config.py:690`, `template/src/pdca_harness/doctor.py:931`, `template/pdca.toml.jinja:933`, `docs/08-command-reference.md:400` |
| C4 Verification (red→green) | PASS | Both gate modules passed all 111 tests after the production fix was restored. The source CLI returned 1 for the unacknowledged Codex posture, 0 with a reason, and 1 with a reason under `--strict`. `template/tests/test_doctor.py:567`, `template/tests/test_doctor.py:663`, `gate-logs/C4-verify.log:965` |
| C5 Causal adequacy | NEEDS-HUMAN | Decide whether Plan's scope-flag criterion is sufficient for a row that claims credential protection — with `CLAUDE_CODE_RESTRICTED=1`, doctor reports the Check leaf as refused and the Plan advisory as `OK`, although Plan passes the setting through and the harness identifies it as disabling project settings. `template/src/pdca_harness/doctor.py:336`, `template/src/pdca_harness/leaves.py:4541`, `template/src/pdca_harness/leaves.py:6085` |
| T1 Structure | PASS | The new reporting follows deterministic config and confinement data, and the sandbox key is shipped under the existing TOML table. `AGENTS.md:65`, `template/src/pdca_harness/doctor.py:235`, `template/pdca.toml.jinja:933` |
| T2 Shape | PASS | Docs lint, the 72-page render and internal link audit, and the host workflow's relative-link and ADR checks passed locally. The rendered TOML parses with one sandbox example. `.github/workflows/docs-check.yml:36`, `template/pdca.toml.jinja:933`, `gate-logs/host-ci-docs.log:10` |
| T3 Runtime | NEEDS-HUMAN | Decide whether the broad suites need a clean host rerun at sign-off — both frozen suites hit a publisher `PATH` failure reproduced before and after the patch when the trusted sandbox directory is present. Both local 3,310-test runs instead hit an existing host installer check that also fails on the base. `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1287`, `gate-logs/T3-suite.log:3483` |
| T4 Contribution | N/A | The PR description is drafted after Check. The contribution audit is deferred to its required publish-time rerun. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | PASS | The tests exercise the production doctor and loader, including required refusal and strict exit behavior. Path-based review of merged history and closed-unmerged PRs found no duplicate fix. `template/tests/test_doctor.py:641`, `template/tests/test_doctor.py:663`, `template/tests/test_families.py:332`, `docs/05-check.md:1057` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether one instance-wide reason and strict-mode failure on an accepted posture fit the operators' workflow — a reason allows ordinary doctor to succeed while CI using `--strict` continues to fail. `template/src/pdca_harness/doctor.py:296`, `template/src/pdca_harness/doctor.py:1025` |

### Evidence details

- With standard Claude command-mode Check and Plan advisory leaves configured, run `CLAUDE_CODE_RESTRICTED=1 pdca doctor` and compare the two posture rows. The CLI reproduced the mismatch. A subprocess-boundary probe also confirmed that the Plan runner had written the project seed and would pass both its scope flag and the restricted-mode environment variable to Claude. The probe stopped before starting the vendor CLI. `template/src/pdca_harness/leaves.py:6049`, `template/src/pdca_harness/leaves.py:773`, `template/src/pdca_harness/leaves.py:809`
- The frozen root suite rendered successfully and reached the generated instance's tests. Its five update-compat cases passed. The disposable copy has no release tags, so the update result comes from the frozen log. The local publisher assertion passed with the real local install state and reproduced the frozen `PATH` discrepancy on both trees when the trusted-directory lookup returned a directory. The local installer test rejected the existing `bwrap` copy, which is owned by `nobody`. `gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:1460`, `template/src/pdca_harness/leaves.py:649`, `template/src/pdca_harness/leaves.py:7004`
- Prior art covered all eight changed paths at the supplied base, including `docs/08-command-reference.md`. Six of the ten closed-unmerged PRs touched those paths, matching the six listed in the brief. Their changes concerned flow, stack handling, or gates. `brief.md:109`, `docs/05-check.md:1057`

<!-- pdca:leaf-complete -->

### Advisory — code-review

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

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Decide whether Plan's scope-flag criterion is sufficient for a row that claims credential protection — with `CLAUDE_CODE_RESTRICTED=1`, doctor reports the Check leaf as refused and the Plan advisory as `OK`, although Plan passes the setting through and the harness identifies it as disabling project settings. `template/src/pdca_harness/doctor.py:336`, `template/src/pdca_harness/leaves.py:4541`, `template/src/pdca_harness/leaves.py:6085`
- [ ] T3 Runtime — Decide whether the broad suites need a clean host rerun at sign-off — both frozen suites hit a publisher `PATH` failure reproduced before and after the patch when the trusted sandbox directory is present. Both local 3,310-test runs instead hit an existing host installer check that also fails on the base. `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1287`, `gate-logs/T3-suite.log:3483`
- [ ] Validation — fitness-to-purpose — Decide whether one instance-wide reason and strict-mode failure on an accepted posture fit the operators' workflow — a reason allows ordinary doctor to succeed while CI using `--strict` continues to fail. `template/src/pdca_harness/doctor.py:296`, `template/src/pdca_harness/doctor.py:1025`
- [ ] **`DoctorNestedUserns` is weakened and now depends on the host environment** (`template/tests/test_leaf_sandbox_install.py:1083`, `:1087`, `:1161`). The patch leaves this test class untouched, but it builds a claude reviewer with an `unsandboxed_commands` exemption and no `posture_reason`. Two problems follow:
- [ ] **A claude plan advisory reads OK when the plan seed never loads** (`template/src/pdca_harness/doctor.py:336-346`). `_plan_leaf_posture` marks a plan advisory OK ("plan seed … named-minimum deny") whenever its profile has `settings_scope_argv`. But `CLAUDE_CODE_RESTRICTED` "stops Claude Code loading the seeded project settings" (`leaves.py:4542`), and the plan runner does not refuse to start under it (`leaves.py:6049-6069`, no `_unconfinable_env`). So in that environment, doctor prints OK for a plan reviewer that gets no seeded policy, which is exactly the false claim #917 exists to surface. The brief defines the plan-advisory rule explicitly (read-denying iff `settings_scope_argv`), so the patch follows it. Whether the brief's fail-closed doctrine should also cover this case is a scope call for you, likely a follow-up issue (P3).
- [ ] **`--strict` does not fit the "WARN unblocks" design.** `doctor.run` escalates every non-OK row under `--strict`: `doctor.py:881` `if strict and r.non_ok`. Docs 01:492 say this is "for CI". So a recorded `posture_reason` gives WARN, and `pdca doctor --strict` still exits 1. In CI the reason can never unblock the run. The brief only says the WARN row is "rc unaffected" and `required=False` (brief line 21, Cases "WARN quoting it, rc unaffected"). It never says what `--strict` should do. The planner should either state that `--strict` failing on a recorded posture is intended, and add a test for it, or say how a WARN row is kept out of `non_ok`.
- [ ] **Existing test `:320` stops proving what it was written to prove, and the brief does not list it.** `test_an_exemption_on_a_bounded_leaf_makes_the_deps_required` (`test_doctor.py:320-327`) uses a claude reviewer with an exemption and no reason, and asserts `rc == 1` "a sandbox that cannot start is a REQUIRED failure". After the change, the new required MISSING posture row (unsandboxed_commands, no reason) makes rc 1 on its own. The test still passes, but it no longer shows that the `bwrap`/`socat` rows are required. The brief's rewrite list (brief lines 86-91) covers `:342/:352/:365/:390/:409` and leaves this one out. It should be rewritten to add a `posture_reason`, which isolates the deps rows, so the deps rows still have a red→green test.
- [ ] **The brief does not say what the widened `_sandbox_expected` does with a refused leaf.** The brief says the `bwrap`/`socat` rows fire "whenever any command-mode Check reviewer or advisory is confined" and must use `leaves._check_leaf_confinement` (brief lines 23, 97). That function raises `_LeafNotSpawned` in three cases (`leaves.py:4671-4672`, `:4679-4684`):
- [ ] **Calling the spawn's reader from doctor prints spawn-time stderr lines.** `_check_leaf_confinement` prints the `leaves: [families.X] … ignored for this Check leaf` line (`leaves.py:4639-4648`, called at `:4686`) and the "names Claude Code" warning (`:4674-4677`). The brief has doctor call it at least twice per leaf: once in `_sandbox_expected` and once for the posture row. The same operator warnings would then print twice in `pdca doctor` output. The brief should require one call per leaf, or accept and test the duplicate output, so Do does not have to make that choice during review.
- [ ] **The fail-closed rule says "un-widened" but never says whether seeded network grants count.** A confined claude leaf also receives the project's `allowedDomains` / `allowLocalBinding` / `deniedDomains` (`leaves.py:3771-3775`, `:4831-4838`). Docs 05:702 itself lists "a network grant (`allowLocalBinding`, `allowedDomains`)". The brief defines a confined leaf as widened "iff `unsandboxed_commands` is non-empty" (line 14). But line 81 says anything the doctor "cannot show is … un-widened is MISSING". A reviewer could read `allowedDomains` as a widening the doctor silently passes. The brief should state explicitly that the network-key grants are not a posture widening, and give the reason: they are domain-scoped, and docs 05 calls them strictly better.
- [ ] **One docs line that goes stale is not in scope.** `docs/09-configuration-reference.md:18` says "`[leaves.sandbox]` takes **both** of its keys under one header". Once `posture_reason` exists it is three keys. The docs item (brief line 25) lists only `:173`.
- [ ] **The dependency the plan names doesn't match the one it declares.** The brief's text names its prerequisite as **916** throughout: "this bundle depends on 916, so the driver builds and verifies it in the wave after 916" (Falsifiability), and "`Depends on: 916` puts this bundle in the wave after 916" (Plan-review response). But the declaration line says `- **Depends on:** 936`, and `dependency-state.json` resolves only `"936": {"declared": "Depends on", "exists": true, "state": "PLANNED"}`. The whole plan relies on "child-1" being folded in first. On the target, the Check seed has no read-deny or env-scrub and only enables the sandbox when an exemption is set (`leaves.py:3172-3187`). The plan seed has no read-deny or env-scrub either (`leaves.py:3269-3276`). Without child-1, the record fields `denies_reads` / `scrubs_env` / `seeded` and criterion (c)'s "claude plan-advisory leaf is OK … child-1 adds the read-deny and env-scrub blocks" have nothing to read. The "widened `_sandbox_expected` to match child-1's unconditional seed" has nothing to match either. Either 936 is a typo for 916 (then the declared prerequisite is wrong and the bundle may build on a base without child-1), or 916 was renumbered or split into 936 (then the prose is stale). Someone has to confirm which bundle is child-1 and make the line and the prose agree before Do runs. Also note that 936 is only PLANNED, so this bundle is blocked until it is accepted.
- [ ] **The tracker thread is not in the review inputs, so I could not check the root cause against it.** The cwd has no `notes.json` and no `sources/` directory, only `brief.md` and `dependency-state.json`. The brief points elsewhere: "Tracker thread: `/home/eddie/pdca/pdca-pdca-0.59/results/issue_855/notes.json`". I could not test the brief's claims about the thread against it: "decided 2026-11-09" for an instance-wide `posture_reason`, the mask design being "rejected on 2026-11-09", and the "Planner check 2026-11-09 on the build host". If the planner's bundle also lacks these files, Do and Check will not have them either.
- [ ] **Do is told to reuse a patch that lives outside the target and the bundle.** Citations say: "Iteration-2's patch lives in the INSTANCE repo: `/home/eddie/pdca/pdca-pdca-0.59/results/issue_855/iteration-v2/patch.diff` … reuse it, minus the mask". A sandboxed builder probably cannot read that path. If it can, the brief is pulling in a rejected design (the `masks` field and the mask-counted-as-protected docs table) that Do then has to remove by hand. That is review surface the brief does not limit. Either copy the relevant hunks into `sources/` with the mask parts marked, or drop the reuse instruction.
- [ ] **Scope is still more than one fix.** The bundle covers four parts: the posture record (spawn path), `posture_reason` (config), doctor posture rows plus the widened `_sandbox_expected`, and a new Linux-only nested-userns probe (#526). The last one is a host-capability preflight, unrelated to recording or reporting reviewer posture. It also brings a by-hand BLOCKING criterion (e) that no gate can check. The planner kept it with a stated reason ("the preflight for exactly the refusals child-1 creates"). That reason actually ties it to child-1, not to this issue. The human should decide whether the namespaces row plus (e) is a separate bundle. Splitting it out would remove the only success criterion here that cannot be verified mechanically.
- [ ] C3 Change — Decide whether failure to persist the new spawn marker should refuse an otherwise runnable Check leaf — it adds a startup requirement beyond the brief's policy-seed refusal. `brief.md:8`, `template/src/pdca_harness/leaves.py:5196`

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Human ruling at sign-off (2026-12-03): the production change is right. Keep it, and fix the two gaps below, which OVERRIDE the brief where it says otherwise. 1. DoctorNestedUserns (template/tests/test_leaf_sandbox_install.py:1083/:1087/:1161): OVERRIDES the brief's "keep … green unchanged". Re-verified on clean cb3131b + patch: the class passes on base but fails 16 assertions with the patch whenever NODE_OPTIONS or CLAUDE_CODE_RESTRICTED is set in the environment. Fix it: add a `posture_reason` to the class's `_EXEMPTION` so that only the nested-namespace row can make rc 1, which keeps the :1161 rc==1 assertion falsifiable. Clear NODE_OPTIONS / CLAUDE_CODE_RESTRICTED in its setUp, as SandboxDeps does. 2. Plan-advisory posture under CLAUDE_CODE_RESTRICTED (doctor.py:336-346 `_plan_leaf_posture`): OVERRIDES the brief's rule "read-denying iff settings_scope_argv". That variable stops Claude loading the seeded project settings (leaves.py:4541), so a claude plan advisory with it set in doctor's environment must NOT read OK. Make it MISSING (required), naming the variable, as the refused Check leaf is. Add a test. Read the existing leaves API only; still no leaves.py change. Keep unchanged: the --strict-on-WARN contract, the instance-wide posture_reason, and all other scope. The T3 publisher PATH failure (test_publisher_git_check_asks_with_the_environment_the_leaf_gets) happens on base too, so do not chase it. Build on plain origin/main cb3131b.
- By / date: Eduard Ralph / 2026-11-30

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
