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
- T3 runtime: render/update-compat + offline driver suites: pass — root suite OK, driver suite OK
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Make weaker Check reviewer and advisory sandboxes visible in `pdca doctor` and the bundle’s SUMMARY, with an explicit reason when the operator accepts the weaker posture.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines which leaves are covered, what counts as a weaker posture, and when §5 or §6 is owed. Its offline criteria distinguish a refused spawn from a launched leaf whose sandbox failed to start (`brief.md:3`, `brief.md:19`, `brief.md:25`). |
| C2 Reproduction (red pre-fix) | PASS | Stashing production changes while retaining the tests produced 42 assertion failures across 230 tests, including missing spawn records, doctor rows, invalid-reason diagnostics, and §6 warnings (`reviewer-tmp/red.log:805`, `template/tests/test_driver_slice.py:2794`, `template/tests/test_doctor.py:558`). |
| C3 Change | PASS | The patch covers the scoped spawn record, doctor preflight, and SUMMARY reporting. The inherited namespace probe stays in its existing Linux check, with its eligibility widened as specified (`template/src/pdca_harness/leaves.py:5158`, `template/src/pdca_harness/doctor.py:849`, `template/src/pdca_harness/doctor.py:872`, `template/src/pdca_harness/assemble.py:426`). |
| C4 Verification (red→green) | PASS | The same 230 tests passed after restoring the patch. The frozen gate also shows passing suites with the fix and assertion failures with production reverted (`reviewer-tmp/green.log:144`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:169`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve the posture decision for the run that produced the review. After a record-write failure, changing the configuration before Check resumed erased two §6 warnings for completed command-mode reviews. The reverse change created two false warnings for completed stubs (`template/src/pdca_harness/assemble.py:507`, `template/src/pdca_harness/assemble.py:512`, `template/src/pdca_harness/driver.py:128`, `reviewer-tmp/posture-accounting.log:4`). |
| T1 Structure | PASS | The posture records are Check-owned evidence and archive with their reviews, preserving the link between a verdict and its attempt (`template/src/pdca_harness/state.py:162`, `template/src/pdca_harness/state.py:201`, `template/src/pdca_harness/state.py:279`, `template/tests/test_driver_slice.py:2867`). |
| T2 Shape | PASS | The target’s docs lint, 72-page render, link audit, checker tests, and whitespace check passed locally. The frozen docs and host-parity logs agree on lint, render, and links (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | Local runs passed 3,319 driver tests with 3 skips and 47 root tests. The disposable checkout has no release tags, so the five update-compat cases were verified from their individual passes in the frozen log (`reviewer-tmp/driver.log:2012`, `reviewer-tmp/root.log:57`, `gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2098`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate recorded the expected deferral and names publish as the point of substantive audit (`check-gates.json:101`, `gate-logs/T4-contribution.log:10`). |
| T5 Judgment | PASS | Exact-path checks across main’s merged history and all 10 closed, unmerged PRs found the prerequisite confinement work and no equivalent posture-reporting change (`docs/05-check.md:1055`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide at sign-off whether one instance-wide reason gives operators sufficient control over every weaker reviewer or advisory posture it accepts, since that reason turns each affected §6 acknowledgment into a §5 disclosure (`docs/09-configuration-reference.md:173`, `template/src/pdca_harness/assemble.py:610`). |

### C5 reproduction

Using the patched target and the existing recording-leaf fixture, I injected a failure limited to writing posture records. The Codex reviewer and advisory both finished, left their reviews, and initially produced two §6 posture items. I then changed the reviewer to stub mode, removed the advisory from configuration, and resumed the bundle from CHECKED. The driver reused both review files and assembled SUMMARY with zero posture items. In the reverse experiment, the driver reused two real stub reviews after both leaves were configured for command mode and produced two posture items. Stubs also produced two items when stale directories occupied the record paths. The current tests exercise configuration drift with a successful record and failed writes with stable configuration. Add regression coverage for their combination and make the distinction between a stub and an unrecorded command run survive Check resume (`template/tests/test_external_dependency_section6.py:446`, `template/tests/test_external_dependency_section6.py:529`, `template/tests/test_driver_slice.py:2856`, `reviewer-tmp/posture-accounting.log:4`).

### Gate and prior-art evidence

- The production-path scanner’s frozen result is informational here because all three test files were modified in place. I checked their production imports and confirmed through the stash run that the tests depend on production behavior. The patch’s policy-presence checks support reporting the effective sandbox posture, and the network check reuses the existing grant condition (`gate-logs/C5-prod-path.log:10`, `template/tests/test_doctor.py:16`, `template/tests/test_driver_slice.py:29`, `template/tests/test_external_dependency_section6.py:23`, `template/src/pdca_harness/leaves.py:4725`, `template/src/pdca_harness/leaves.py:5065`).
- The disposable target has one synthetic base commit. I queried main’s merged history by each of the 12 affected paths and compared all 10 closed-unmerged PR file lists, then checked the six overlapping diffs. The relevant merged changes establish the launch and credential policy that this patch reports. [Confinement PR](https://github.com/eduralph/pdca-harness/pull/996), [credential policy PR](https://github.com/eduralph/pdca-harness/pull/979), [startup classification PR](https://github.com/eduralph/pdca-harness/pull/978).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: #917 reviewer-sandbox-posture-visible

Lenses: correctness bugs the patch introduces, and reuse / simplification / efficiency. I grounded every citation on `$PDCA_TARGET` (the patched tree) and read the patch, the brief and the gate rows. All the gating rows pass (C4, host-ci-docs). T4 is deferred to publish.

**Verdict: no correctness defect that needs a rebuild.** I checked:
- The spawn-time record path, including a refused spawn, a failed write, a directory at the record path, and a stub clearing a stale record.
- The fail-closed reader for the reviewer and for each advisory, now twinned (the iteration-1 finding is addressed at `template/src/pdca_harness/assemble.py:483-519`).
- The stood-in rounds (close and dependency-halt).
- The §5 line's handling of `<!--`.
- The `DOWNSTREAM_OF_BRIEF` / `DOWNSTREAM_GLOBS` archive entries.
- The strict `posture_reason` parse.
- The widened `_sandbox_expected`, which keeps the codex exclusion.

The tests drive the real spawn functions with only `_invoke` faked, read `posture_reason` through `Config.load`, and check the record by file name. They can fail.

Minor findings, advisory only, none blocking:

- `template/src/pdca_harness/leaves.py:5082` vs `template/src/pdca_harness/leaves.py:5141`: doctor and the spawn can disagree on `seeded` for a codex or gemini leaf. Doctor's prediction is `seeded = held or confine.deny_always`, which is False for codex and gemini. The spawn's record reads `seeded` from the written policy file (`bool(denyRead)`). For a codex leaf on a project whose `.claude/settings.json` carries a network grant, `_seed_sandbox_settings` still writes a policy, and `_deny_credentials` puts a `denyRead` in it (`leaves.py:4841`, codex is not `deny_always`, so the grant is read). The record then says `seeded: true`, while the doctor row for the same leaf says "no deny policy seeded" (`state.py:335`). The verdict is the same either way, because `denies_reads` is False in both. Only the gap text differs, which goes against the "the row says before a run what the bundle says after it" contract in `_posture_rows`' docstring. P3. If it is wanted, a fix is to also gate the record's `seeded` on `confine.confined or confine.deny_always`, or to predict the network-grant seed in `sandbox_posture`.
- `template/src/pdca_harness/assemble.py:510` and `:518` (reuse): the reader rebuilds the advisory record name (`check-advisory-{id}.posture.json`) by hand. The writer gets the same name from `leaves.advisory_posture` (`leaves.py:5478`). The reviewer's name is shared through `state.REVIEW_POSTURE`, but the advisory twin has only a glob in `state`. A small `state.advisory_posture_name(leaf_id)` helper used by both sides would keep writer and reader from drifting. P3.
- `template/src/pdca_harness/leaves.py:5050` (reuse): `_leaf_family` repeats the family-key expression at `leaves.py:4670` inside `_check_leaf_confinement`. Calling `_leaf_family(leaf)` there would make "the family a leaf is judged by" one definition. The not-spawned record literal is also built twice, at `leaves.py:5136` and `leaves.py:5166`, and could be one helper. P3, simplification only.

No NEEDS-HUMAN items from this lens.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Preserve the posture decision for the run that produced the review. After a record-write failure, changing the configuration before Check resumed erased two §6 warnings for completed command-mode reviews. The reverse change created two false warnings for completed stubs (`template/src/pdca_harness/assemble.py:507`, `template/src/pdca_harness/assemble.py:512`, `template/src/pdca_harness/driver.py:128`, `reviewer-tmp/posture-accounting.log:4`).
- [ ] Validation — fitness-to-purpose — Decide at sign-off whether one instance-wide reason gives operators sufficient control over every weaker reviewer or advisory posture it accepts, since that reason turns each affected §6 acknowledgment into a §5 disclosure (`docs/09-configuration-reference.md:173`, `template/src/pdca_harness/assemble.py:610`).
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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve the posture decision for the run that produced the review. After a record-write failure, changing the configuration before Check resumed erased two §6 warnings for completed command-mode reviews. The reverse change created two false warnings for completed stubs (`template/src/pdca_harness/assemble.py:507`, `template/src/pdca_harness/assemble.py:512`, `template/src/pdca_harness/driver.py:128`, `reviewer-tmp/posture-accounting.log:4`).. Deferred, not addressed here: 4 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-11-30

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
