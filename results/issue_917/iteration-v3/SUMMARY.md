# Result — issue 917 / reviewer-sandbox-posture-visible

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: Checked offline by unit tests on the record, the doctor output and `collect_needs_human`. (a) **Posture record:** every spawned Check reviewer writes `check-review.posture.json` and every spawned Check advisory `check-advisory-<name>.posture.json` beside its output, recording: `family`, `seeded` (#935's deny policy landed, seeded by #936 for every claude Check leaf), `denies_reads`, `scrubs_env`, `widened_by` (list: `unsandboxed_commands`, `network_access` when in effect), and `posture_reason` as read at spawn. A refused spawn (#936's criterion (e): the seed could not be written, the leaf is not launched and a `_FAIL_STARTUP` error log names the seed failure) writes `spawned: false`, and is never reported as a weaker posture (that placeholder already reports it). A leaf that launched but whose vendor sandbox could not start (#934's criteria (1)/(2), `_FAIL_SANDBOX`) did spawn: its record shows what was seeded, and the `sandbox-empty` placeholder is its §6 report. A stub reviewer writes none and removes a stale one. The record files are listed in `state.DOWNSTREAM_OF_BRIEF` (`state.py:121`) so an iterate archives them. (b) **`posture_reason`:** a new instance-wide `[leaves.sandbox] posture_reason` key. A non-string, empty or whitespace value is treated as absent with a `config:` line saying so (fail closed, mirroring `network_access`'s strict parse, `config.py:666-677`). (c) **doctor:** a "reviewer sandbox posture" row for each command-mode Check reviewer / advisory AND plan-advisory leaf: OK for a claude leaf with no widening, its text naming the read posture "named-minimum deny" (never "read-denying" alone: the deny list is a fixed list, not all of `$HOME` — decided at #855 sign-off, `sources/parent-855-SUMMARY.md` §10); MISSING (required) for a family with no read deny (codex, gemini) or a widened sandbox, unless `posture_reason` is set, in which case WARN quoting the reason. A claude plan-advisory leaf is OK by the same rule, not by exemption: #935 adds the read-deny and env-scrub blocks to `_seed_plan_sandbox_settings`, and the plan seed takes no `[leaves.sandbox]` widening. The `bwrap` / `socat` rows fire for EVERY claude command-mode reviewer (widen `_sandbox_expected` to match #936's unconditional seed, KEEPING its existing unconditional plan-advisory branch, `doctor.py:197-206`, #301 review round 8, and its codex exclusion via `settings_scope_argv`), alongside #950's nested user-namespace row, which this bundle does NOT add or change: #950 owns that row, its probe and its hint (built first; see `Depends on`). Widening `_sandbox_expected` here also widens when #950's row shows, which is intended. The existing `bwrap` / `socat` rows keep today's platform behaviour. (d) **SUMMARY:** `assemble.collect_needs_human` (`assemble.py:389`) yields one §6 NEEDS-HUMAN item naming the posture when a spawned leaf's record is anything other than seeded + read-denying + env-scrubbed + un-widened and no reason was recorded; with a reason recorded, §5's reviewer block gets one line stating the posture and the reason, no §6 item. It reads the record, never live config. A command-mode Check reviewer that spawned but has no record counts as weaker. (e) moved to #950 (2026-11-12): the nested-namespace probe and its by-hand check now ship there. (f) docs 09 has a `posture_reason` entry in the `[leaves.sandbox]` row (`docs/09-configuration-reference.md:173`); docs 05's posture table points to the doctor row.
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

Review #917 adds reviewer sandbox posture reporting to `pdca doctor` and Check summaries so operators can see when a review runs under weaker protections.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines which leaves owe a posture, how an operator acknowledges a weaker posture, and which startup failures already have a §6 report. `brief.md:3` |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed and its tests retained, 49 assertions failed, including the missing doctor row, spawn record, §6 item, and invalid-reason diagnostic. `reviewer-tmp/red.log:1179`, `gate-logs/C4-verify.log:172` |
| C3 Change | NEEDS-HUMAN | Decide whether failure to persist the new spawn marker should refuse an otherwise runnable Check leaf — it adds a startup requirement beyond the brief's policy-seed refusal. `brief.md:8`, `template/src/pdca_harness/leaves.py:5196` |
| C4 Verification (red→green) | PASS | Restoring the patch took all 238 tests across doctor, Check spawn and §6 assembly to green. The frozen C4 log shows the same assertion failures with production reverted. `reviewer-tmp/green.log:412`, `gate-logs/C4-verify.log:1088` |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the record prove it belongs to the current run — when replacing and removing the old records both failed, a Codex reviewer and advisory ran and §6 reported neither because it accepted their previous clean Claude records. `template/src/pdca_harness/leaves.py:5141`, `template/src/pdca_harness/assemble.py:546`, `reviewer-tmp/posture-accounting.log:6` |
| T1 Structure | PASS | Posture evidence follows Check ownership and archives with its attempt, and the new instance setting is present in the shipped template. `template/src/pdca_harness/state.py:185`, `template/src/pdca_harness/state.py:309`, `template/pdca.toml.jinja:923` |
| T2 Shape | PASS | The rerun passed docs lint, the 72-page render and internal-link audit, and the host workflow's relative-link and ADR checks. `reviewer-tmp/docs.log:1`, `reviewer-tmp/docs.log:16`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15` |
| T3 Runtime | NEEDS-HUMAN | Confirm broad runtime on a host with trusted `bwrap` and release history — the installed-copy check failed on base and patch here, and the frozen publisher PATH failure reproduced on both with a trusted-path fixture. `template/tests/test_leaf_sandbox_install.py:1283`, `template/tests/test_leaf_workspace_admission.py:1462`, `gate-logs/T3-suite.log:3528`, `reviewer-tmp/runtime-base.log:4` |
| T4 Contribution | N/A | Publication drafts the contribution artifacts after Check. The contribution gate runs its substantive audit at publish. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | NEEDS-HUMAN [impl] | Make doctor judge the configuration Check will use — a Claude advisory with a model value starting with a dash showed OK in doctor and produced `startup-empty` in Check because the preflight dropped the model field. `template/src/pdca_harness/doctor.py:369`, `template/src/pdca_harness/leaves.py:4690`, `template/src/pdca_harness/leaves.py:5547`, `reviewer-tmp/posture-accounting.log:9` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the named-minimum credential protections and the instance-wide reason for accepting a weaker posture meet the workflow host's requirements for running patch tests. `docs/05-check.md:1238` |

The reference production-path scanner reproduced the frozen result of zero new test files. The appended tests are outside that scanner's coverage. The red-to-green run exercised the real spawn, config and summary paths with vendor invocation mocked, as specified by the offline brief. `reviewer-tmp/prod-path.log:1`, `gate-logs/C5-prod-path.log:10`, `template/tests/test_external_dependency_section6.py:340`, `template/tests/test_external_dependency_section6.py:389`

The local driver suite ran 3,327 cases with the installed-copy failure and two skips. The render reached the generated suite and hit the same failure. The local target's one-commit history had no release tags, so Copier update skipped locally. The frozen suite ran its update cases successfully before recording the publisher failure in both the generated and offline suites. To reproduce the full runtime tier from a patched checkout with release tags, run `python3 -m tests.run_root_suite -v` at the repository root and `PYTHONPATH=src python3 -m unittest discover -s tests` from `template/`. `reviewer-tmp/driver.log:2015`, `reviewer-tmp/root.log:3`, `gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:1483`

Prior-art review checked merged history for all 13 affected paths and matched related closed PRs by their changed filenames. The overlapping work established the seeded deny, startup classification, forced Check confinement, and Check artifact ownership. The brief records the rejected credential-mask approach. The search found no closed PR that already delivered the posture report. `brief.md:27` [Parent issue #855](https://github.com/eduralph/pdca-harness/issues/855), [PR #978](https://github.com/eduralph/pdca-harness/pull/978), [PR #979](https://github.com/eduralph/pdca-harness/pull/979), [PR #996](https://github.com/eduralph/pdca-harness/pull/996), [PR #997](https://github.com/eduralph/pdca-harness/pull/997)

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: correctness and reuse/simplification (issue #917)

**Result: I found nothing to fix on either lens.** I raised no NEEDS-HUMAN items. The notes below explain what I checked and why each item is not a finding.

## Correctness: checked, no defect found

- `template/src/pdca_harness/leaves.py:5182` (`_confine_and_seed`): the order of writes is safe if any step fails. The spawn marker is written before anything else. If the marker write fails, the leaf is not spawned and a `spawned: false` record is written. If the posture write fails, the stale record is deleted, so a missing record beside the marker counts as "unknown" (`template/src/pdca_harness/assemble.py:535`). Placeholder detection runs before the record is read (`assemble.py:554`), so a refused spawn or a vendor sandbox that could not start is never also reported as a weaker posture. This matches brief cases 10, 11 and 12, and the iteration-2 carry-forward (the decision is read from the bundle, not from config that may have changed since the run).
- `leaves.py` (`_seeded_posture`): the record reads exactly the keys the #935/#936 seed writes: `sandbox.filesystem.denyRead` and `sandbox.credentials.envVars` (`leaves.py:4368-4369`), and `excludedCommands`. It reads what was seeded rather than working it out again from config, as the brief requires. Doctor's prediction (`sandbox_posture`) and the spawn build `widened_by` through the same `_widened_by`/`_network_widened` code path, so they cannot drift apart.
- `template/src/pdca_harness/state.py:363` (`posture_gap`): fails closed. Only a literal `true` or a list counts as clean. The new advisory globs (`*.posture.json`, `*.spawn`) do not collide with the existing `check-advisory-*.md` globs (`assemble.py:408`, `:708`, `size_signal.py:363`), so no new file can be mistaken for an advisory review.
- `template/src/pdca_harness/config.py:690-697`: the strict parse of `posture_reason` follows the `network_access` pattern. A non-string, empty or whitespace-only value is treated as absent and reported with a `config:` line.
- `assemble.py:586` (`_posture_line`): operator text is collapsed to one line and `<!--` is neutralised, so a reason cannot hide the rest of §5 or fake the leaf-complete marker.
- Tests: each part (record, key, doctor rows, §6/§5) has its own assertions, including the cases where the reviewer or an advisory has no record or an unreadable one, a directory sits at the record path, and the config changes before a resumed Check. C4 is red before the fix and green after it.

## Reuse, simplification and efficiency

- `assemble.py:426` and `assemble.py:724`: `_posture_leaves`/`_weaker_posture` are evaluated twice per assemble, once for §6 and once for §5. That is a few small file reads per bundle, so it is not worth the coupling it would take to share the result. Not a finding.
- The shared helpers are used instead of copies: `_leaf_family` is factored out of `_check_leaf_confinement`, `_network_widened` out of `_sandbox_argv`, and `_replace_record` is reused for atomic writes.

## Gate evidence

- The non-gating T3 "fail" (`gate-logs/T3-suite.log:1483`) is not caused by this diff. It is one test, `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`, failing on a `PATH` value mismatch in the publisher leaf's environment. That test touches no symbol this patch adds or changes, and the publisher is out of scope for this issue. `test_render_and_run.test_render_then_slice` failed only because it runs the same inner suite (`gate-logs/T3-suite.log:1504-1512`). Not a finding against this diff.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C3 Change — Decide whether failure to persist the new spawn marker should refuse an otherwise runnable Check leaf — it adds a startup requirement beyond the brief's policy-seed refusal. `brief.md:8`, `template/src/pdca_harness/leaves.py:5196`
- [ ] C5 Causal adequacy — Make the record prove it belongs to the current run — when replacing and removing the old records both failed, a Codex reviewer and advisory ran and §6 reported neither because it accepted their previous clean Claude records. `template/src/pdca_harness/leaves.py:5141`, `template/src/pdca_harness/assemble.py:546`, `reviewer-tmp/posture-accounting.log:6`
- [ ] T3 Runtime — Confirm broad runtime on a host with trusted `bwrap` and release history — the installed-copy check failed on base and patch here, and the frozen publisher PATH failure reproduced on both with a trusted-path fixture. `template/tests/test_leaf_sandbox_install.py:1283`, `template/tests/test_leaf_workspace_admission.py:1462`, `gate-logs/T3-suite.log:3528`, `reviewer-tmp/runtime-base.log:4`
- [ ] T5 Judgment — Make doctor judge the configuration Check will use — a Claude advisory with a model value starting with a dash showed OK in doctor and produced `startup-empty` in Check because the preflight dropped the model field. `template/src/pdca_harness/doctor.py:369`, `template/src/pdca_harness/leaves.py:4690`, `template/src/pdca_harness/leaves.py:5547`, `reviewer-tmp/posture-accounting.log:9`
- [ ] Validation — fitness-to-purpose — Decide whether the named-minimum credential protections and the instance-wide reason for accepting a weaker posture meet the workflow host's requirements for running patch tests. `docs/05-check.md:1238`
- [ ] **The dependency the plan names doesn't match the one it declares.** The brief's text names its prerequisite as **916** throughout: "this bundle depends on 916, so the driver builds and verifies it in the wave after 916" (Falsifiability), and "`Depends on: 916` puts this bundle in the wave after 916" (Plan-review response). But the declaration line says `- **Depends on:** 936`, and `dependency-state.json` resolves only `"936": {"declared": "Depends on", "exists": true, "state": "PLANNED"}`. The whole plan relies on "child-1" being folded in first. On the target, the Check seed has no read-deny or env-scrub and only enables the sandbox when an exemption is set (`leaves.py:3172-3187`). The plan seed has no read-deny or env-scrub either (`leaves.py:3269-3276`). Without child-1, the record fields `denies_reads` / `scrubs_env` / `seeded` and criterion (c)'s "claude plan-advisory leaf is OK … child-1 adds the read-deny and env-scrub blocks" have nothing to read. The "widened `_sandbox_expected` to match child-1's unconditional seed" has nothing to match either. Either 936 is a typo for 916 (then the declared prerequisite is wrong and the bundle may build on a base without child-1), or 916 was renumbered or split into 936 (then the prose is stale). Someone has to confirm which bundle is child-1 and make the line and the prose agree before Do runs. Also note that 936 is only PLANNED, so this bundle is blocked until it is accepted.
- [ ] **The tracker thread is not in the review inputs, so I could not check the root cause against it.** The cwd has no `notes.json` and no `sources/` directory, only `brief.md` and `dependency-state.json`. The brief points elsewhere: "Tracker thread: `/home/eddie/pdca/pdca-pdca-0.59/results/issue_855/notes.json`". I could not test the brief's claims about the thread against it: "decided 2026-11-09" for an instance-wide `posture_reason`, the mask design being "rejected on 2026-11-09", and the "Planner check 2026-11-09 on the build host". If the planner's bundle also lacks these files, Do and Check will not have them either.
- [ ] **Do is told to reuse a patch that lives outside the target and the bundle.** Citations say: "Iteration-2's patch lives in the INSTANCE repo: `/home/eddie/pdca/pdca-pdca-0.59/results/issue_855/iteration-v2/patch.diff` … reuse it, minus the mask". A sandboxed builder probably cannot read that path. If it can, the brief is pulling in a rejected design (the `masks` field and the mask-counted-as-protected docs table) that Do then has to remove by hand. That is review surface the brief does not limit. Either copy the relevant hunks into `sources/` with the mask parts marked, or drop the reuse instruction.
- [ ] **Scope is still more than one fix.** The bundle covers four parts: the posture record (spawn path), `posture_reason` (config), doctor posture rows plus the widened `_sandbox_expected`, and a new Linux-only nested-userns probe (#526). The last one is a host-capability preflight, unrelated to recording or reporting reviewer posture. It also brings a by-hand BLOCKING criterion (e) that no gate can check. The planner kept it with a stated reason ("the preflight for exactly the refusals child-1 creates"). That reason actually ties it to child-1, not to this issue. The human should decide whether the namespaces row plus (e) is a separate bundle. Splitting it out would remove the only success criterion here that cannot be verified mechanically.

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
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the record prove it belongs to the current run — when replacing and removing the old records both failed, a Codex reviewer and advisory ran and §6 reported neither because it accepted their previous clean Claude records. `template/src/pdca_harness/leaves.py:5141`, `template/src/pdca_harness/assemble.py:546`, `reviewer-tmp/posture-accounting.log:6`; T3 Runtime — Confirm broad runtime on a host with trusted `bwrap` and release history — the installed-copy check failed on base and patch here, and the frozen publisher PATH failure reproduced on both with a trusted-path fixture. `template/tests/test_leaf_sandbox_install.py:1283`, `template/tests/test_leaf_workspace_admission.py:1462`, `gate-logs/T3-suite.log:3528`, `reviewer-tmp/runtime-base.log:4`; T5 Judgment — Make doctor judge the configuration Check will use — a Claude advisory with a model value starting with a dash showed OK in doctor and produced `startup-empty` in Check because the preflight dropped the model field. `template/src/pdca_harness/doctor.py:369`, `template/src/pdca_harness/leaves.py:4690`, `template/src/pdca_harness/leaves.py:5547`, `reviewer-tmp/posture-accounting.log:9`. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-11-30

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
