# Result — issue 1053 / doctor-sandbox-deps-linux-gate

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: In the gated suite (`template/tests/test_doctor.py`):
  - **darwin (red).** With `sys.platform` faked to `"darwin"`, `_have` faked False for both tools, and an instance where `_sandbox_expected` is true (a claude plan-advisory leaf), doctor's output holds no `bwrap (` row, no `socat (` row, and no REQUIRED MISSING from either. The `== leaf sandbox ==` header is still printed: it is NOT gated by this change, and no row replaces the dropped ones.
  - **linux (guard).** With `sys.platform` faked to `"linux"` and `_have` faked False for both, both rows are REQUIRED MISSING with the existing apt hint, as today.
  - **win32 (guard).** With `sys.platform` faked to `"win32"` and `_have` faked False for both, both rows are REQUIRED MISSING, as today.
  - The nested-userns row is unchanged on all three platforms: still only on Linux with a `bwrap` present (`:978`).
  - **Existing cells stay host-independent.** Every existing cell asserting the bwrap/socat rows goes through the `_deps` helper (`test_doctor.py:302-313`), which `_ready` (`:351-358`) also calls. None of them pins the platform today: `:383-384`, `:398`, `:408-409`, `:497-498`, `:629`, `:714` and `:741-742` don't, and only `:506` and `:521` patch it themselves. `_deps` pins `doctor.sys.platform` to `"linux"` by default, through a `platform: str = "linux"` parameter that the new cells set to `"darwin"` / `"win32"`. The existing cells then assert the Linux behaviour on any host, macOS included. The `test_doctor.py` suite passes.
- Repo + branch target: eduralph/pdca-harness @ main (main only; no backport)
- Scope (one logical fix) / out of scope: 

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: Fixed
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

Review #1053, which removes false `pdca doctor` sandbox dependency failures on macOS while preserving the section header and non-macOS behavior.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the macOS-only exception to the earlier Linux-only wording — preserving native Windows’ missing-tool failures avoids weakening today’s preflight, but is not a Windows sandbox-support check (`brief.md:12`, `docs/05-check.md:959`, `template/tests/test_doctor.py:953`). |
| C2 Reproduction (red pre-fix) | PASS | With only the production fix stashed, the Darwin plan reviewer emitted two REQUIRED MISSING dependency rows beneath the header, reproducing the false failure (`template/tests/test_doctor.py:936`, `gate-logs/C4-verify.log:52`). |
| C3 Change | PASS | The scope is confined to the false dependency rows and their tests and docs. The header still marks an expected sandbox and the Linux namespace check is unchanged (`template/src/pdca_harness/doctor.py:956`, `template/src/pdca_harness/doctor.py:983`). |
| C4 Verification (red→green) | PASS | The same 78 tests had exactly two Darwin failures with production stashed and all passed after restoration. Linux and Windows guards passed both legs, matching the frozen run (`template/tests/test_doctor.py:936`, `gate-logs/C4-verify.log:109`). |
| C5 Causal adequacy | PASS | The platform-specific prerequisites were the root cause. The patch stops requiring them on Darwin without probing for a capability, and an in-memory differently named replacement row failed the regression test (`template/src/pdca_harness/doctor.py:970`, `template/tests/test_doctor.py:942`). |
| T1 Structure | PASS | `git diff --check` was clean and the patch matched the four affected target files. It stays in the existing doctor module, test suite and operator docs without changing config or workflows (`template/src/pdca_harness/doctor.py:956`, `template/tests/test_doctor.py:316`). |
| T2 Shape | PASS | Both docs preserve the header contract and qualify the prerequisites. Local docs lint, the 72-page render and link audit, and the base link and ADR scanners passed (`docs/05-check.md:972`, `docs/08-command-reference.md:405`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | NEEDS-HUMAN | Decide whether to refresh the broad runtime evidence on a clean host — both frozen legs failed the Claude publisher PATH assertion, and both local suite legs failed only the optional real-bwrap check, which also failed on the production base (`gate-logs/T3-suite.log:3519`, `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check. The substantive audit of `commit-msg.txt` and `pr-description.md` runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Isolate the Darwin test from unrelated REQUIRED core checks — making only `make` unavailable left the sandbox section correctly empty but broke the whole-command exit-code assertion, so test success depends on host tooling unrelated to this contract (`template/tests/test_doctor.py:948`, `template/src/pdca_harness/doctor.py:870`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that a header-only macOS diagnostic is useful to operators without implying sandbox startup was checked. The production doctor emitted no section rows with the tools simulated both absent and present, but that is not a live Claude sandbox launch (`docs/05-check.md:972`, `template/tests/test_doctor.py:936`). |

Prior art checked by all four affected paths in canonical `main` and across all 11 closed unmerged PRs. The only closed matches were unrelated Check docs hunks in #598, #599 and #600. No equivalent merged or rejected change was found. All four disposable base blobs matched the brief’s `main` revision. [Main revision](https://github.com/eduralph/pdca-harness/commit/03043522f2e10cd11672d58b69373e8da43b9e55), [#598](https://github.com/eduralph/pdca-harness/pull/598/files), [#599](https://github.com/eduralph/pdca-harness/pull/599/files), [#600](https://github.com/eduralph/pdca-harness/pull/600/files).

The local publisher PATH test passed with the production fix stashed, and the local broad runs did not reproduce the frozen PATH mismatch. The local rendered and offline legs each ran 3,409 tests. The only failure in each was the installed `bwrap` trust check, which failed before the namespace probe even with the base doctor code. The disposable checkout had no release tags, so the local update-compat cases skipped. All five update-compat cases passed in the frozen root leg (`gate-logs/T3-suite.log:67`, `template/tests/test_update_compat.py:245`). The frozen C5 scanner had no new test file to scan, so the direct execution above supplies the production-path evidence (`gate-logs/C5-prod-path.log:10`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #1053 (doctor bwrap/socat rows skipped on macOS)

I found no correctness bugs from either angle: correctness, or reuse/simplification. Nothing here needs a human, and there are no NEEDS-HUMAN items.

## What I checked

- **The production gate is correct and small.** In `template/src/pdca_harness/doctor.py:970`, `deps = {} if sys.platform == "darwin" else _SANDBOX_DEPS` drops only the two rows, and only on darwin. The `== leaf sandbox ==` header (`doctor.py:958`) is still printed. The userns gate at `doctor.py:983` (`sys.platform.startswith("linux") and _have("bwrap")`) is unchanged. On win32 and every other platform the rows stay REQUIRED, which is what the brief's Cases table asks for.
- **The test helper swap is safe.** `_PlatformSys` (`template/tests/test_doctor.py:38-46`) replaces only `doctor.sys`. Every attribute except `platform` is passed through to the real `sys`, so `doctor.py:861` (`sys.version_info`) still works and `shutil.which` never takes its Windows branch on a POSIX host. Two existing cells patch `doctor.sys.platform` *inside* `_deps`/`_ready` (`test_doctor.py:528`, `:543`). Inside those helpers that name is now the `_PlatformSys` instance. The patch is still applied and restored correctly, so nothing breaks. `test_leaf_sandbox_install.py:1144` does not use `_deps` and is unaffected.
- **The tests can fail, and they check the right things.** C4 shows the darwin cell red with the production hunk reverted and green with it (`gate-logs/C4-verify.log`). The darwin cell (`test_doctor.py:936-948`) asserts three things that close the iteration-1 gap ("a differently named REQUIRED row under the header still passed"):
  - `body == []`: no printed line under the header;
  - `rows == []`: no `_Report.row` call while that header was the last one printed;
  - `rc == 0`.

  The linux and win32 guards check status, the `required=True` flag (captured through the spy, because it is never printed), the apt hint prefix and the row count. The userns cell covers all three platforms with `bwrap` present.
- **The T3 failures are not from this diff.** `test_render_then_slice` failed on `overloaded_error 529` (`gate-logs/T3-suite.log:83-94`). The publisher PATH check failed at `test_leaf_workspace_admission.py:1462` (`gate-logs/T3-suite.log:1466`). Neither file imports the changed code path. No `test_doctor` cell fails in T3.
- **The docs match the code.** `docs/05-check.md:976` and `docs/08-command-reference.md:406` describe the macOS skip and keep "prints the header" true, as the brief requires. The production change does not touch `template/` docs or `pdca.toml`, so the template-sync rule does not apply.

## Optional cleanups (P3, not blocking, no follow-up needed)

- `template/tests/test_doctor.py:528` and `:543`: their own `mock.patch.object(doctor.sys, "platform", "linux")` is now redundant. `_ready()`/`_deps()` already pin `"linux"` by default (`test_doctor.py:316`, `:334`). Dropping those two patches would leave one place that sets the platform. This is cosmetic only and does not change behaviour.
- `template/tests/test_doctor.py:902-903`: the spy re-splits the whole captured stdout on every `row` call (quadratic). Doctor output is a few dozen lines, so the cost is negligible. Noted only as an efficiency point; no change is needed.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm the macOS-only exception to the earlier Linux-only wording — preserving native Windows’ missing-tool failures avoids weakening today’s preflight, but is not a Windows sandbox-support check (`brief.md:12`, `docs/05-check.md:959`, `template/tests/test_doctor.py:953`).
- [ ] T3 Runtime — Decide whether to refresh the broad runtime evidence on a clean host — both frozen legs failed the Claude publisher PATH assertion, and both local suite legs failed only the optional real-bwrap check, which also failed on the production base (`gate-logs/T3-suite.log:3519`, `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`).
- [ ] T5 Judgment — Isolate the Darwin test from unrelated REQUIRED core checks — making only `make` unavailable left the sandbox section correctly empty but broke the whole-command exit-code assertion, so test success depends on host tooling unrelated to this contract (`template/tests/test_doctor.py:948`, `template/src/pdca_harness/doctor.py:870`).
- [ ] Validation — fitness-to-purpose — Confirm that a header-only macOS diagnostic is useful to operators without implying sandbox startup was checked. The production doctor emitted no section rows with the tools simulated both absent and present, but that is not a live Claude sandbox launch (`docs/05-check.md:972`, `template/tests/test_doctor.py:936`).
- [ ] **"The existing `test_doctor.py` cells still pass" holds only on a Linux host, and the brief says nothing about that.** Neither test helper pins the platform. `_deps` (`test_doctor.py:302-313`) patches only `_have`, and `_ready` (`:351-358`) adds only the probe. About a dozen existing cells assert `"bwrap ("` / `"socat ("` without patching `sys.platform`: `:383-384`, `:398`, `:408-409`, `:497-498`, `:512-513`, `:613`, `:629`, `:714`, `:741-742`. CI is `ubuntu-latest` only (`.github/workflows/*`), so the gate stays green. But once the fix lands, all of those cells go red on a macOS developer's machine, which is the platform this fix is for. The brief should say how to handle it. One option is to pin `"linux"` in `_deps`/`_ready`. That edits existing tests, but the brief says "Test file: … (appended)" only. The other option is to accept host-dependent tests explicitly.
- [ ] **The docs scope is wrong: it is not "one line … if it claims otherwise".** Two docs describe the bwrap/socat rows for every platform, and both are already wrong for macOS. `docs/05-check.md:972-975` says "It prints `== leaf sandbox ==` … There it looks up `bwrap` and `socat`" with no platform qualifier, and only the next sentence (`:976`) says "On Linux". `docs/08-command-reference.md:405-410` says "the leaf sandbox's dependencies (`bubblewrap`, `socat`) when a run will seed a sandbox … REQUIRED", also with no platform qualifier. The brief should name both files and make the doc edit required, not conditional. Otherwise Do may edit one, or neither.
- [ ] **"Emitted only on Linux" also removes a correct failure on native Windows, and the brief does not consider it.** `docs/05-check.md:962-963`: "That sandbox runs on macOS, Linux and WSL2 only: on native Windows it is every claude Check leaf". There, a seeded `failIfUnavailable` leaf always refuses to start. Today doctor at least fails with REQUIRED MISSING rows, though their apt hint is wrong. With a `startswith("linux")` gate, `win32` gets no rows at all, and doctor passes while every claude leaf refuses to run. That is the "false security claim" the comment at `doctor.py:959-965` says these rows exist to prevent. The brief should either gate on darwin only (skip on `darwin`, keep the rows elsewhere) or record the win32 regression as accepted and out of scope. A `win32` cell would make that decision testable.
- [ ] **The criterion does not say what happens to the empty `== leaf sandbox ==` header on darwin.** The header is printed at `doctor.py:957-958` before the loop. With both dependency rows gated and the probe already Linux-only, a darwin run prints a section heading with no rows under it. Existing cells key on the bare words "leaf sandbox" (`test_doctor.py:273`, `:463` `assertIn("leaf sandbox", out)`, `:486` `assertNotIn`). The brief should say whether the header stays on darwin. That matters for `05-check.md:972`'s "It prints `== leaf sandbox ==`" sentence, and it keeps Do from adding a header gate as an unreviewed second change.
- [ ] **The tracker record is missing, so the thread and the dependency edges cannot be checked.** The bundle has no `notes.json`, no `sources/` and no `dependency-state.json`. Only `brief.md` (plus `.claude/`) is present. I could not check the defect statement against the thread, or check for an ignored maintainer comment or failed attempt. I also could not check the claims "wave 1 of #1030's split, parallel with #1052 (no shared file)" and "#1054 depends on it". If #1052 also touches `doctor.py` or `test_doctor.py`, the "parallel" claim is false. A human should confirm this from the tracker. I could also not confirm the target commit `0304352`, because `git` needs Bash. The cited line numbers do match the checkout I was given.
- [ ] T5 Judgment — Confirm that no merged fix or closed/rejected PR supersedes this approach — the path-scoped log over all four affected files returned only the synthetic base and the bundle supplies no closed-PR corpus (`docs/05-check.md:1058`).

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — T3 Runtime — Decide whether to refresh the broad runtime evidence on a clean host — both frozen legs failed the Claude publisher PATH assertion, and both local suite legs failed only the optional real-bwrap check, which also failed on the production base (`gate-logs/T3-suite.log:3519`, `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`).; T5 Judgment — Isolate the Darwin test from unrelated REQUIRED core checks — making only `make` unavailable left the sandbox section correctly empty but broke the whole-command exit-code assertion, so test success depends on host tooling unrelated to this contract (`template/tests/test_doctor.py:948`, `template/src/pdca_harness/doctor.py:870`).. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
