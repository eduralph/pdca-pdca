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

Review #917’s change to make weak Check reviewer sandbox posture visible in doctor and in each bundle’s SUMMARY.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The offline brief defines observable outcomes for clean, widened, refused, stub, and unrecorded runs, including when a recorded reason changes how the operator sees the warning. `docs/05-check.md:1238` |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed and its tests retained, 242 tests ran and 55 assertion failures reproduced the missing doctor rows, reason diagnostics, spawn records, and SUMMARY warnings. `template/tests/test_doctor.py:588` `template/tests/test_driver_slice.py:2814` `template/tests/test_external_dependency_section6.py:479` |
| C3 Change | NEEDS-HUMAN | Decide whether failure to persist the spawn marker should prevent a command-mode review from running. That ties Check review availability to a new bundle write and extends the brief’s launch-refusal cases. `template/src/pdca_harness/leaves.py:5213` `docs/05-check.md:1262` |
| C4 Verification (red→green) | PASS | After the stash was popped, the same 242 tests passed. The frozen gate also ran all three suites on both legs and showed assertion failures only on the reverted leg. `gate-logs/C4-verify.log:173` `gate-logs/C4-verify.log:1211` |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve the posture disclosure when a review ends in failure. A retry that ended in startup failure hid an earlier widened attempt, and an interrupted advisory with a settled error log and a recorded reason reached sign-off with neither disclosure. `template/src/pdca_harness/assemble.py:549` `template/src/pdca_harness/assemble.py:735` |
| T1 Structure | PASS | Reviewer and advisory records and spawn markers are Check-owned and archive with their attempt, so the prior attempt’s evidence moves together when Do is repeated. `template/src/pdca_harness/state.py:207` `template/src/pdca_harness/state.py:250` `template/src/pdca_harness/state.py:328` |
| T2 Shape | PASS | The docs lint, 72-page render and link audit, six checker tests, and both base-sourced CI scanners passed locally. The frozen docs and host-parity logs agree on lint and render. `.github/workflows/docs-check.yml:40` `gate-logs/T2-docs.log:16` `gate-logs/host-ci-docs.log:15` |
| T3 Runtime | NEEDS-HUMAN | Confirm broad runtime on a host with trusted bwrap and tagged release history. The installed-bwrap check failed on both revisions here, the frozen publisher PATH failure reproduced on both with a trusted-path fixture, and the disposable checkout had no release tags for update compatibility. `template/tests/test_leaf_sandbox_install.py:1287` `template/tests/test_leaf_workspace_admission.py:1462` `tests/test_update_compat.py:245` `gate-logs/T3-suite.log:3529` |
| T4 Contribution | N/A | The Check-time audit deferred because the contribution artifacts are drafted later. The substantive audit runs at publish. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | PASS | Checked merged main history for all 13 affected filenames and the actual changed paths of all 10 closed, unmerged PRs. The overlapping work covers prerequisites and adjacent Check behavior. The search found no equivalent posture-reporting change. `reviewer-tmp/prior-art.log:1` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the named-minimum credential posture and the instance-wide reason give operators enough information to accept a weaker run, especially for Codex reviews with network access. `docs/05-check.md:1238` |

### Reproduced posture gaps

- A widened Claude reviewer returned a successful Bash result and then hit a transient failure. The retry could not launch. The production retry loop filed `startup-empty`, and SUMMARY showed zero posture warnings despite the earlier attempt. Keep the final attempt’s diagnosis and account for work done under the recorded posture across attempts. `template/src/pdca_harness/leaves.py:898` `template/src/pdca_harness/leaves.py:1056` `template/src/pdca_harness/assemble.py:519` `reviewer-tmp/posture-accounting.log:3`
- A Codex advisory with a recorded reason failed and settled its error log. Interrupting before the placeholder write and resuming Check through `driver.advance` reached sign-off without a §5 posture line or a §6 posture item. Account for the advisory’s recorded posture even when resume has only its settled error log. `template/src/pdca_harness/driver.py:123` `template/src/pdca_harness/leaves.py:5690` `template/src/pdca_harness/assemble.py:717` `reviewer-tmp/posture-accounting.log:4`

The production-path scanner reported zero new test files. The patch extends three existing test modules. The independent re-run exercised the production doctor, reviewer and advisory paths, driver resume, and SUMMARY assembly from those modules. `gate-logs/C5-prod-path.log:10` `template/tests/test_doctor.py:458` `template/tests/test_external_dependency_section6.py:341`

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #917 (reviewer-sandbox-posture-visible)

Lenses: correctness bugs the patch introduces; reuse, simplification and efficiency.
Grounded on `$PDCA_TARGET` (the patched head).

**Result: neither lens turned up a defect that needs a human decision or a rebuild.** I filed no NEEDS-HUMAN items.

## What I checked and found sound

- **Partial state on failure / persistence order.** `_confine_and_seed` (`template/src/pdca_harness/leaves.py:5198`) writes the spawn marker first. If that write fails, the leaf is not spawned and goes the existing `_FAIL_STARTUP` route. The posture record carries the marker's token, so a stale record that could be neither replaced nor removed cannot stand in for this run (`template/src/pdca_harness/assemble.py:537`). A failed record write fails closed: the leaf has a marker and no record, which reads as `unknown`. This closes the gaps from iterations 1–3: advisory fail-open, reading live config, and a stale record being accepted.
- **Fail closed where the design says so.** `posture_reason` parses strictly. A non-string, empty or whitespace value counts as absent and prints a `config:` line (`template/src/pdca_harness/config.py:686-697`). A posture marked `unknown` gets a §6 item even when a reason is set (`assemble.py:584`). Doctor shows a leaf that will not be spawned as MISSING whatever the reason (`template/src/pdca_harness/doctor.py:295`).
- **Template and docs stay in step.** The new key is in `template/pdca.toml.jinja` (commented example plus the "ONE table, ALL its keys" note) and in docs 09. Both record files and both spawn markers are in `DOWNSTREAM_OF_BRIEF` / `DOWNSTREAM_GLOBS` and `EVIDENCE_OWNERS` (`template/src/pdca_harness/state.py`).
- **Markdown injection.** The §5 line collapses whitespace in the operator's reason, so it cannot open a new `- [ ]` line, and it defuses `<!--` (`assemble.py:595`). Doctor quotes the reason with `!r`.
- **Doctor and Check stay in step.** `_leaf_postures` (`doctor.py:264`) builds each advisory through the same `leaves._advisory_leaf` and `spec.get("id") or kind` the spawn uses (`leaves.py:5689`, `:5933`). It goes through `leaves.sandbox_posture` → `_check_leaf_confinement`, so a leaf the spawn would refuse cannot read OK in doctor. `_sandbox_expected` (`doctor.py:224`) keeps the unconditional plan-advisory branch and still excludes codex.
- **The tests can fail.** C4 is red without the production hunks (24 failures) and green with them (`gate-logs/C4-verify.log`). Each part has its own tests: record, `posture_reason`, doctor rows, §6/§5.

## Minor notes (advisory, no action required)

- `template/src/pdca_harness/assemble.py:733-738` — `_weaker_posture` runs twice for each leaf on the assemble path: once through `collect_needs_human` → `_posture_items` (`assemble.py:426`) and again in `_posture_line`. Each run re-reads the marker, the record and the artifact. That is a few small file reads per bundle, so the cost does not matter, and computing the postures once and passing them to both callers would make the code more coupled. I mention it only as an optional simplification.
- `template/src/pdca_harness/doctor.py:264` — `_leaf_postures` keeps a command-mode leaf with an empty `argv`, which `_command_leaves` (`doctor.py:345`) drops. So that misconfigured leaf gets a posture row but no CLI row. This does no harm, since the spawn fails on it anyway, and the row is still accurate.
- **The T3 failure has nothing to do with this diff** (`gate-logs/T3-suite.log:83`, `:1483`, `:3529`). It has two causes:
  - `test_render_then_slice`: a live vendor `overloaded_error 529`.
  - `test_publisher_git_check_asks_with_the_environment_the_leaf_gets`: a `PATH` mismatch in the publisher leaf's environment.

  This diff touches neither the publisher leaf nor render-and-run. Iteration 3's carry-forward already reproduced both failures on the base.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C3 Change — Decide whether failure to persist the spawn marker should prevent a command-mode review from running. That ties Check review availability to a new bundle write and extends the brief’s launch-refusal cases. `template/src/pdca_harness/leaves.py:5213` `docs/05-check.md:1262`
- [ ] C5 Causal adequacy — Preserve the posture disclosure when a review ends in failure. A retry that ended in startup failure hid an earlier widened attempt, and an interrupted advisory with a settled error log and a recorded reason reached sign-off with neither disclosure. `template/src/pdca_harness/assemble.py:549` `template/src/pdca_harness/assemble.py:735`
- [ ] T3 Runtime — Confirm broad runtime on a host with trusted bwrap and tagged release history. The installed-bwrap check failed on both revisions here, the frozen publisher PATH failure reproduced on both with a trusted-path fixture, and the disposable checkout had no release tags for update compatibility. `template/tests/test_leaf_sandbox_install.py:1287` `template/tests/test_leaf_workspace_admission.py:1462` `tests/test_update_compat.py:245` `gate-logs/T3-suite.log:3529`
- [ ] Validation — fitness-to-purpose — Decide whether the named-minimum credential posture and the instance-wide reason give operators enough information to accept a weaker run, especially for Codex reviews with network access. `docs/05-check.md:1238`
- [ ] **The dependency the plan names doesn't match the one it declares.** The brief's text names its prerequisite as **916** throughout: "this bundle depends on 916, so the driver builds and verifies it in the wave after 916" (Falsifiability), and "`Depends on: 916` puts this bundle in the wave after 916" (Plan-review response). But the declaration line says `- **Depends on:** 936`, and `dependency-state.json` resolves only `"936": {"declared": "Depends on", "exists": true, "state": "PLANNED"}`. The whole plan relies on "child-1" being folded in first. On the target, the Check seed has no read-deny or env-scrub and only enables the sandbox when an exemption is set (`leaves.py:3172-3187`). The plan seed has no read-deny or env-scrub either (`leaves.py:3269-3276`). Without child-1, the record fields `denies_reads` / `scrubs_env` / `seeded` and criterion (c)'s "claude plan-advisory leaf is OK … child-1 adds the read-deny and env-scrub blocks" have nothing to read. The "widened `_sandbox_expected` to match child-1's unconditional seed" has nothing to match either. Either 936 is a typo for 916 (then the declared prerequisite is wrong and the bundle may build on a base without child-1), or 916 was renumbered or split into 936 (then the prose is stale). Someone has to confirm which bundle is child-1 and make the line and the prose agree before Do runs. Also note that 936 is only PLANNED, so this bundle is blocked until it is accepted.
- [ ] **The tracker thread is not in the review inputs, so I could not check the root cause against it.** The cwd has no `notes.json` and no `sources/` directory, only `brief.md` and `dependency-state.json`. The brief points elsewhere: "Tracker thread: `/home/eddie/pdca/pdca-pdca-0.59/results/issue_855/notes.json`". I could not test the brief's claims about the thread against it: "decided 2026-11-09" for an instance-wide `posture_reason`, the mask design being "rejected on 2026-11-09", and the "Planner check 2026-11-09 on the build host". If the planner's bundle also lacks these files, Do and Check will not have them either.
- [ ] **Do is told to reuse a patch that lives outside the target and the bundle.** Citations say: "Iteration-2's patch lives in the INSTANCE repo: `/home/eddie/pdca/pdca-pdca-0.59/results/issue_855/iteration-v2/patch.diff` … reuse it, minus the mask". A sandboxed builder probably cannot read that path. If it can, the brief is pulling in a rejected design (the `masks` field and the mask-counted-as-protected docs table) that Do then has to remove by hand. That is review surface the brief does not limit. Either copy the relevant hunks into `sources/` with the mask parts marked, or drop the reuse instruction.
- [ ] **Scope is still more than one fix.** The bundle covers four parts: the posture record (spawn path), `posture_reason` (config), doctor posture rows plus the widened `_sandbox_expected`, and a new Linux-only nested-userns probe (#526). The last one is a host-capability preflight, unrelated to recording or reporting reviewer posture. It also brings a by-hand BLOCKING criterion (e) that no gate can check. The planner kept it with a stated reason ("the preflight for exactly the refusals child-1 creates"). That reason actually ties it to child-1, not to this issue. The human should decide whether the namespaces row plus (e) is a separate bundle. Splitting it out would remove the only success criterion here that cannot be verified mechanically.
- [ ] size backstop — this slice is behaving oversized: patch is 130 KB (threshold 125 KB); 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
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
- Outcome: iterated-to-Plan
- Iteration delta (if iterating): Human ruling at sign-off (2026-12-03): descope, no split. Remove criterion (d) — the post-run SUMMARY accounting (§6 NEEDS-HUMAN posture item / §5 reason line in assemble.collect_needs_human). Every round's C5 finding (missing advisory record, config changed mid-run, stale record, retry/resume losing the disclosure) lives there, and it drove the patch from 77 KB to 133 KB without converging. Keep: (b) the `[leaves.sandbox] posture_reason` key with its strict parse + `config:` line; (c) the doctor "reviewer sandbox posture" rows (OK / MISSING / WARN-with-reason) and the widened `_sandbox_expected`; (f) the docs entries. Planner to confirm with the human: the per-spawn `*.posture.json` record and the spawn marker (criterion (a)) exist only to feed (d) — drop them too unless something else should read them. Dropping the marker also moots the open C3 question (should a failed marker write refuse the launch).
- By / date: Eduard Ralph / 2026-11-30

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
