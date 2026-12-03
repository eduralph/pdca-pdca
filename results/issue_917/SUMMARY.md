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

Review issue #917’s addition of reviewer sandbox posture and the instance-wide `posture_reason` to `pdca doctor`.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines observable posture rows, startup requirements, and normal and strict exit codes, with an explicit override for restricted Claude plan advisories (`brief.md:10`, `brief.md:127`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the Codex network-grant case omitted the required posture row and a blank reason went unreported (`template/tests/test_doctor.py:567`, `template/tests/test_doctor.py:832`, `review-red.log:440`, `review-red.log:823`). |
| C3 Change | PASS | The new setting and doctor rows address the operator’s preflight decision. The command-reference edit keeps that same decision documented (`template/src/pdca_harness/config.py:691`, `template/src/pdca_harness/doctor.py:945`, `patch.diff:67`). |
| C4 Verification (red→green) | PASS | Restoring the patch cleared all 41 local regression assertions. Both legs hit the same installed-bwrap ownership failure locally, and frozen C4 passed all 171 patched tests (`review-red.log:1162`, `review-green.log:198`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:1009`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the startup checks platform-specific — a confined Claude reviewer without exemptions changed from exit 0 to exit 1 in the macOS simulation because doctor now requires Linux sandbox tools on a supported macOS configuration (`docs/05-check.md:962`, `template/src/pdca_harness/doctor.py:966`, `review-macos.log:1`). |
| T1 Structure | PASS | Both Check posture reporting and dependency detection consume the same confinement reading, so the two checks agree on refusals and emit each warning once (`template/src/pdca_harness/doctor.py:235`, `template/src/pdca_harness/doctor.py:945`, `template/tests/test_doctor.py:679`). |
| T2 Shape | PASS | The documented setting stays in the template’s single sandbox table. Local lint, site rendering, link and ADR audits, and the frozen docs gates passed (`template/pdca.toml.jinja:932`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | NEEDS-HUMAN | Decide whether the host-dependent suite failures are acceptable for this round — frozen T3 hit the publisher `PATH` assertion and both local suites hit the existing installed-bwrap ownership check (`gate-logs/T3-suite.log:1460`, `gate-logs/T3-suite.log:3483`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check and receive the substantive T4 audit at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether any `NODE_OPTIONS` value should hard-fail a plan advisory — the carry-forward ruling names `CLAUDE_CODE_RESTRICTED`, and a heap-size option alone produced a required failure with a reason recorded (`brief.md:127`, `template/src/pdca_harness/doctor.py:350`, `review-plan-node.log:2`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether one instance-wide reason gives operators enough control over accepting weaker reviewer sandboxes, including the Codex reviewer’s unconfined reads and socket access, while strict mode still fails (`brief.md:68`, `docs/05-check.md:1238`, `template/tests/test_doctor.py:663`). |

The disposable checkout is based on `0eb56756` and the brief names `cb3131b`. Of the nine patched paths, only the command reference has a different base blob, so its edit is cited from `patch.diff:67`. The patch reverse-checked cleanly in the restored worktree. The C5 scanner skips tests added to existing files. The independent red and green legs loaded the real `pdca_harness` package and ran the same three test modules.

The local offline and rendered suites each ran 3,311 tests. In both, the only failure was the installed-copy test. The review host exposes the installed bwrap and its directory as owned by `nobody`, which fails the root-ownership rule. The publisher test passed locally on base and head. Simulating a trusted bwrap directory reproduced the frozen publisher `PATH` failure. The local release-update suite skipped because the disposable checkout has zero release tags. The frozen log shows all five update-compat cases passing (`template/src/pdca_harness/leaves.py:620`, `template/tests/test_leaf_workspace_admission.py:1462`, `gate-logs/T3-suite.log:67`).

Prior art was checked against merged history by all nine changed paths and against the actual changed-file lists for the six closed-unmerged PRs listed in the brief. Their overlaps concern flow, stack, merge, or gate behavior. The current open PRs with overlapping paths also address other behavior (`brief.md:109`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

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

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C5 Causal adequacy — Make the startup checks platform-specific — a confined Claude reviewer without exemptions changed from exit 0 to exit 1 in the macOS simulation because doctor now requires Linux sandbox tools on a supported macOS configuration (`docs/05-check.md:962`, `template/src/pdca_harness/doctor.py:966`, `review-macos.log:1`).
- [x] T3 Runtime — Decide whether the host-dependent suite failures are acceptable for this round — frozen T3 hit the publisher `PATH` assertion and both local suites hit the existing installed-bwrap ownership check (`gate-logs/T3-suite.log:1460`, `gate-logs/T3-suite.log:3483`, `template/tests/test_leaf_sandbox_install.py:1299`).
- [x] T5 Judgment — Decide whether any `NODE_OPTIONS` value should hard-fail a plan advisory — the carry-forward ruling names `CLAUDE_CODE_RESTRICTED`, and a heap-size option alone produced a required failure with a reason recorded (`brief.md:127`, `template/src/pdca_harness/doctor.py:350`, `review-plan-node.log:2`).
- [x] Validation — fitness-to-purpose — Decide whether one instance-wide reason gives operators enough control over accepting weaker reviewer sandboxes, including the Codex reviewer’s unconfined reads and socket access, while strict mode still fails (`brief.md:68`, `docs/05-check.md:1238`, `template/tests/test_doctor.py:663`).
- [x] **`--strict` does not fit the "WARN unblocks" design.** `doctor.run` escalates every non-OK row under `--strict`: `doctor.py:881` `if strict and r.non_ok`. Docs 01:492 say this is "for CI". So a recorded `posture_reason` gives WARN, and `pdca doctor --strict` still exits 1. In CI the reason can never unblock the run. The brief only says the WARN row is "rc unaffected" and `required=False` (brief line 21, Cases "WARN quoting it, rc unaffected"). It never says what `--strict` should do. The planner should either state that `--strict` failing on a recorded posture is intended, and add a test for it, or say how a WARN row is kept out of `non_ok`.
- [x] **Existing test `:320` stops proving what it was written to prove, and the brief does not list it.** `test_an_exemption_on_a_bounded_leaf_makes_the_deps_required` (`test_doctor.py:320-327`) uses a claude reviewer with an exemption and no reason, and asserts `rc == 1` "a sandbox that cannot start is a REQUIRED failure". After the change, the new required MISSING posture row (unsandboxed_commands, no reason) makes rc 1 on its own. The test still passes, but it no longer shows that the `bwrap`/`socat` rows are required. The brief's rewrite list (brief lines 86-91) covers `:342/:352/:365/:390/:409` and leaves this one out. It should be rewritten to add a `posture_reason`, which isolates the deps rows, so the deps rows still have a red→green test.
- [x] **The brief does not say what the widened `_sandbox_expected` does with a refused leaf.** The brief says the `bwrap`/`socat` rows fire "whenever any command-mode Check reviewer or advisory is confined" and must use `leaves._check_leaf_confinement` (brief lines 23, 97). That function raises `_LeafNotSpawned` in three cases (`leaves.py:4671-4672`, `:4679-4684`):
- [x] **Calling the spawn's reader from doctor prints spawn-time stderr lines.** `_check_leaf_confinement` prints the `leaves: [families.X] … ignored for this Check leaf` line (`leaves.py:4639-4648`, called at `:4686`) and the "names Claude Code" warning (`:4674-4677`). The brief has doctor call it at least twice per leaf: once in `_sandbox_expected` and once for the posture row. The same operator warnings would then print twice in `pdca doctor` output. The brief should require one call per leaf, or accept and test the duplicate output, so Do does not have to make that choice during review.
- [x] **The fail-closed rule says "un-widened" but never says whether seeded network grants count.** A confined claude leaf also receives the project's `allowedDomains` / `allowLocalBinding` / `deniedDomains` (`leaves.py:3771-3775`, `:4831-4838`). Docs 05:702 itself lists "a network grant (`allowLocalBinding`, `allowedDomains`)". The brief defines a confined leaf as widened "iff `unsandboxed_commands` is non-empty" (line 14). But line 81 says anything the doctor "cannot show is … un-widened is MISSING". A reviewer could read `allowedDomains` as a widening the doctor silently passes. The brief should state explicitly that the network-key grants are not a posture widening, and give the reason: they are domain-scoped, and docs 05 calls them strictly better.
- [x] **One docs line that goes stale is not in scope.** `docs/09-configuration-reference.md:18` says "`[leaves.sandbox]` takes **both** of its keys under one header". Once `posture_reason` exists it is three keys. The docs item (brief line 25) lists only `:173`.
- [x] **The dependency the plan names doesn't match the one it declares.** The brief's text names its prerequisite as **916** throughout: "this bundle depends on 916, so the driver builds and verifies it in the wave after 916" (Falsifiability), and "`Depends on: 916` puts this bundle in the wave after 916" (Plan-review response). But the declaration line says `- **Depends on:** 936`, and `dependency-state.json` resolves only `"936": {"declared": "Depends on", "exists": true, "state": "PLANNED"}`. The whole plan relies on "child-1" being folded in first. On the target, the Check seed has no read-deny or env-scrub and only enables the sandbox when an exemption is set (`leaves.py:3172-3187`). The plan seed has no read-deny or env-scrub either (`leaves.py:3269-3276`). Without child-1, the record fields `denies_reads` / `scrubs_env` / `seeded` and criterion (c)'s "claude plan-advisory leaf is OK … child-1 adds the read-deny and env-scrub blocks" have nothing to read. The "widened `_sandbox_expected` to match child-1's unconditional seed" has nothing to match either. Either 936 is a typo for 916 (then the declared prerequisite is wrong and the bundle may build on a base without child-1), or 916 was renumbered or split into 936 (then the prose is stale). Someone has to confirm which bundle is child-1 and make the line and the prose agree before Do runs. Also note that 936 is only PLANNED, so this bundle is blocked until it is accepted.
- [x] **The tracker thread is not in the review inputs, so I could not check the root cause against it.** The cwd has no `notes.json` and no `sources/` directory, only `brief.md` and `dependency-state.json`. The brief points elsewhere: "Tracker thread: `/home/eddie/pdca/pdca-pdca-0.59/results/issue_855/notes.json`". I could not test the brief's claims about the thread against it: "decided 2026-11-09" for an instance-wide `posture_reason`, the mask design being "rejected on 2026-11-09", and the "Planner check 2026-11-09 on the build host". If the planner's bundle also lacks these files, Do and Check will not have them either.
- [x] **Do is told to reuse a patch that lives outside the target and the bundle.** Citations say: "Iteration-2's patch lives in the INSTANCE repo: `/home/eddie/pdca/pdca-pdca-0.59/results/issue_855/iteration-v2/patch.diff` … reuse it, minus the mask". A sandboxed builder probably cannot read that path. If it can, the brief is pulling in a rejected design (the `masks` field and the mask-counted-as-protected docs table) that Do then has to remove by hand. That is review surface the brief does not limit. Either copy the relevant hunks into `sources/` with the mask parts marked, or drop the reuse instruction.
- [x] **Scope is still more than one fix.** The bundle covers four parts: the posture record (spawn path), `posture_reason` (config), doctor posture rows plus the widened `_sandbox_expected`, and a new Linux-only nested-userns probe (#526). The last one is a host-capability preflight, unrelated to recording or reporting reviewer posture. It also brings a by-hand BLOCKING criterion (e) that no gate can check. The planner kept it with a stated reason ("the preflight for exactly the refusals child-1 creates"). That reason actually ties it to child-1, not to this issue. The human should decide whether the namespaces row plus (e) is a separate bundle. Splitting it out would remove the only success criterion here that cannot be verified mechanically.
- [x] C3 Change — Decide whether failure to persist the new spawn marker should refuse an otherwise runnable Check leaf — it adds a startup requirement beyond the brief's policy-seed refusal. `brief.md:8`, `template/src/pdca_harness/leaves.py:5196`

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-11-30

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (issue_917 sign-off, B.1): file an issue to platform-gate doctor's `bwrap`/`socat` leaf-sandbox rows to Linux/WSL2 — since #917 they fire for every confined claude reviewer, so a default claude-reviewer instance on macOS (Seatbelt, no bwrap) now fails `pdca doctor` (review C5, `doctor.py:966`, docs 05:962).
- Follow-up (issue_917 sign-off, B.2): file an issue for the base failure of `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`PATH` differs, `test_leaf_workspace_admission.py:1462`) — fails on main independent of #917 (also issue_977 v3–v5), and also reds `test_render_then_slice` via the rendered suite; suspected trigger #950's leaf `sandbox_path`, not bisected.
- Follow-up (issue_917 sign-off, B.3): file an issue to harden the headless plan-advisory runner like Check leaves (#936) — `_run_plan_advisory_sandboxed` (`leaves.py:6023`) inherits the full env (no `_REFUSED_ENV` / `_unconfinable_env` refusal for `NODE_OPTIONS` / `CLAUDE_CODE_RESTRICTED`) and spawns the configured argv unscreened, so its seeded sandbox can be silently defeated; #917 only surfaces it in `pdca doctor`.
