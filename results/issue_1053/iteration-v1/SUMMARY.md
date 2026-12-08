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

Review #1053 — stop `pdca doctor` from falsely requiring `bwrap` and `socat` on macOS while preserving the sandbox diagnostics on other platforms.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief gives a falsifiable macOS header-only outcome, preserves the existing Linux and Windows results, and leaves sandbox launch policy out of scope (`template/tests/test_doctor.py:895`, `docs/05-check.md:959`). |
| C2 Reproduction (red pre-fix) | PASS | With only the production fix stashed, 78 tests ran and only the Darwin case failed, showing both false MISSING rows and the REQUIRED failure message (`template/tests/test_doctor.py:899`, `gate-logs/C4-verify.log:19`). |
| C3 Change | PASS | Darwin alone loses the two dependency rows. The section, posture checks, Linux namespace probe, and fail-closed leaf policy retain their existing behavior (`template/src/pdca_harness/doctor.py:945`, `template/src/pdca_harness/doctor.py:970`, `template/src/pdca_harness/doctor.py:983`). |
| C4 Verification (red→green) | PASS | The same 78 doctor tests went from one expected Darwin failure to all passing, and all four platform regression tests passed in a fresh Copier render (`template/tests/test_doctor.py:895`, `gate-logs/C4-verify.log:10`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Protect the header-only contract in the Darwin test — the patch removes the false requirement at its source, but the test still passed when I inserted a differently named REQUIRED MISSING row under that header (`template/src/pdca_harness/doctor.py:970`, `template/tests/test_doctor.py:895`). |
| T1 Structure | PASS | The change stays in the existing doctor and its CI-discovered test suite, with both operator docs updated and no driver, configuration, or workflow change (`template/src/pdca_harness/doctor.py:956`, `template/tests/test_doctor.py:313`, `.github/workflows/render-check.yml:43`). |
| T2 Shape | PASS | Both guides distinguish macOS from the retained checks. Independent lint, the 72-page render and link audit, and the host workflow’s relative-link and ADR checks passed (`docs/05-check.md:972`, `docs/08-command-reference.md:405`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | NEEDS-HUMAN | Decide whether to refresh the broad runtime evidence on a clean host — both frozen legs failed the publisher PATH assertion, while the local suite failed only an untrusted host `bwrap` check that also fails on the unpatched base (`template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`, `gate-logs/T3-suite.log:3519`). |
| T4 Contribution | N/A | The contribution artifacts are absent by design at Check. The gate deferred the substantive audit to publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm that no merged fix or closed/rejected PR supersedes this approach — the path-scoped log over all four affected files returned only the synthetic base and the bundle supplies no closed-PR corpus (`docs/05-check.md:1058`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm the macOS-only exception is the intended reading of #1030 — making the rows Linux-only would remove the existing warning signal on native Windows, where Claude sandboxed leaves cannot start (`docs/05-check.md:959`, `template/src/pdca_harness/doctor.py:970`). |

The production-path scanner reported no new test file and made no substantive assertion (`gate-logs/C5-prod-path.log:10`). I traced the existing suite to `doctor.run`, verified the actual Darwin sandbox section has an empty body, and tested the replacement-row case in memory without editing the patch (`template/tests/test_doctor.py:299`, `template/tests/test_doctor.py:883`).

The frozen T3 root render and offline runs failed on the same `PATH` mismatch (`gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`). That test passed locally on both the base and patch, including with `PATH=/usr/bin:/bin`. The local offline run executed 3,409 tests and failed only because the reviewer host's installed `bwrap` directory and executable are not root-owned. The same trust assertion failed on the base, before the live namespace probe could run. Neither failure implicates the Darwin change.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue_1053 (doctor bwrap/socat rows skipped on macOS)

**Verdict: no blocking issues on either lens.** No NEEDS-HUMAN items.

## Correctness

- `template/src/pdca_harness/doctor.py:970`: the gate `deps = {} if sys.platform == "darwin" else _SANDBOX_DEPS` follows the Cases table. darwin drops both rows. linux, win32 and every other value keep them. The `== leaf sandbox ==` header (`:958`) is still printed. The userns gate at `:983` is unchanged. Doctor has no other `sys.platform` reader (only `:970` and `:983`), so nothing else changes behaviour.
- `template/tests/test_doctor.py:38-46,331-332`: the `_PlatformSys` proxy replaces only `doctor.sys`. Every other attribute (for example `sys.version_info` at `doctor.py:861`) still reaches the real `sys`. `shutil.which` keeps the host's real platform, so the win32 cell avoids crashing in the Windows branch of `which`.
  - The existing cells at `test_doctor.py:526` and `:541` patch `doctor.sys.platform` after entering `_ready()`/`_deps()`. They now patch the proxy's attribute, and that still works.
  - The other suite that drives `doctor.run` (`test_leaf_sandbox_install.py:1126-1146`) patches `doctor.sys.platform` itself and defaults to `"linux"`. Its darwin cell (`:1184-1188`) asserts only the header and the absence of the userns row, and both still hold under the patch.
  - So both suites that import the changed code stay host-independent.
- The new cells can fail. The darwin cell spies on `_Report.row`, whose signature matches `doctor.py:63`, and asserts there are no dep rows. C4 (`gate-logs/C4-verify.log`) confirms that cell goes red when the production hunk is reverted. The linux and win32 cells guard against over-gating, and the userns subTest covers all three platforms.
- T3 is red (`gate-logs/T3-suite.log`), but neither failure is in code this diff touches:
  - `test_render_and_run.RenderAndRun.test_render_then_slice`;
  - `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (a `PATH` difference).
  - Neither imports the doctor sandbox rows or the `_deps` helper, so I don't attribute either to this patch.

## Reuse / simplification (optional, non-blocking)

- `template/tests/test_doctor.py:526` and `:541`: now that `_deps` pins `"linux"` by default, these cells' own `mock.patch.object(doctor.sys, "platform", "linux")` is redundant. The patch didn't touch these lines, so leaving them is fine. Dropping them later would be a small cleanup, not a defect.
- `template/tests/test_doctor.py:331-333`: `_deps` builds and enters an `ExitStack` when it is *called*, not in `__enter__`. So the patches are live before the `with` statement takes ownership. `_ready` (`:374-378`) already works the same way, and every call site enters the result straight away, so nothing leaks today. Noted only for consistency, not as a finding.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Protect the header-only contract in the Darwin test — the patch removes the false requirement at its source, but the test still passed when I inserted a differently named REQUIRED MISSING row under that header (`template/src/pdca_harness/doctor.py:970`, `template/tests/test_doctor.py:895`).
- [ ] T3 Runtime — Decide whether to refresh the broad runtime evidence on a clean host — both frozen legs failed the publisher PATH assertion, while the local suite failed only an untrusted host `bwrap` check that also fails on the unpatched base (`template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`, `gate-logs/T3-suite.log:3519`).
- [ ] T5 Judgment — Confirm that no merged fix or closed/rejected PR supersedes this approach — the path-scoped log over all four affected files returned only the synthetic base and the bundle supplies no closed-PR corpus (`docs/05-check.md:1058`).
- [ ] Validation — fitness-to-purpose — Confirm the macOS-only exception is the intended reading of #1030 — making the rows Linux-only would remove the existing warning signal on native Windows, where Claude sandboxed leaves cannot start (`docs/05-check.md:959`, `template/src/pdca_harness/doctor.py:970`).
- [ ] **"The existing `test_doctor.py` cells still pass" holds only on a Linux host, and the brief says nothing about that.** Neither test helper pins the platform. `_deps` (`test_doctor.py:302-313`) patches only `_have`, and `_ready` (`:351-358`) adds only the probe. About a dozen existing cells assert `"bwrap ("` / `"socat ("` without patching `sys.platform`: `:383-384`, `:398`, `:408-409`, `:497-498`, `:512-513`, `:613`, `:629`, `:714`, `:741-742`. CI is `ubuntu-latest` only (`.github/workflows/*`), so the gate stays green. But once the fix lands, all of those cells go red on a macOS developer's machine, which is the platform this fix is for. The brief should say how to handle it. One option is to pin `"linux"` in `_deps`/`_ready`. That edits existing tests, but the brief says "Test file: … (appended)" only. The other option is to accept host-dependent tests explicitly.
- [ ] **The docs scope is wrong: it is not "one line … if it claims otherwise".** Two docs describe the bwrap/socat rows for every platform, and both are already wrong for macOS. `docs/05-check.md:972-975` says "It prints `== leaf sandbox ==` … There it looks up `bwrap` and `socat`" with no platform qualifier, and only the next sentence (`:976`) says "On Linux". `docs/08-command-reference.md:405-410` says "the leaf sandbox's dependencies (`bubblewrap`, `socat`) when a run will seed a sandbox … REQUIRED", also with no platform qualifier. The brief should name both files and make the doc edit required, not conditional. Otherwise Do may edit one, or neither.
- [ ] **"Emitted only on Linux" also removes a correct failure on native Windows, and the brief does not consider it.** `docs/05-check.md:962-963`: "That sandbox runs on macOS, Linux and WSL2 only: on native Windows it is every claude Check leaf". There, a seeded `failIfUnavailable` leaf always refuses to start. Today doctor at least fails with REQUIRED MISSING rows, though their apt hint is wrong. With a `startswith("linux")` gate, `win32` gets no rows at all, and doctor passes while every claude leaf refuses to run. That is the "false security claim" the comment at `doctor.py:959-965` says these rows exist to prevent. The brief should either gate on darwin only (skip on `darwin`, keep the rows elsewhere) or record the win32 regression as accepted and out of scope. A `win32` cell would make that decision testable.
- [ ] **The criterion does not say what happens to the empty `== leaf sandbox ==` header on darwin.** The header is printed at `doctor.py:957-958` before the loop. With both dependency rows gated and the probe already Linux-only, a darwin run prints a section heading with no rows under it. Existing cells key on the bare words "leaf sandbox" (`test_doctor.py:273`, `:463` `assertIn("leaf sandbox", out)`, `:486` `assertNotIn`). The brief should say whether the header stays on darwin. That matters for `05-check.md:972`'s "It prints `== leaf sandbox ==`" sentence, and it keeps Do from adding a header gate as an unreviewed second change.
- [ ] **The tracker record is missing, so the thread and the dependency edges cannot be checked.** The bundle has no `notes.json`, no `sources/` and no `dependency-state.json`. Only `brief.md` (plus `.claude/`) is present. I could not check the defect statement against the thread, or check for an ignored maintainer comment or failed attempt. I also could not check the claims "wave 1 of #1030's split, parallel with #1052 (no shared file)" and "#1054 depends on it". If #1052 also touches `doctor.py` or `test_doctor.py`, the "parallel" claim is false. A human should confirm this from the tracker. I could also not confirm the target commit `0304352`, because `git` needs Bash. The cited line numbers do match the checkout I was given.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Protect the header-only contract in the Darwin test — the patch removes the false requirement at its source, but the test still passed when I inserted a differently named REQUIRED MISSING row under that header (`template/src/pdca_harness/doctor.py:970`, `template/tests/test_doctor.py:895`).; T3 Runtime — Decide whether to refresh the broad runtime evidence on a clean host — both frozen legs failed the publisher PATH assertion, while the local suite failed only an untrusted host `bwrap` check that also fails on the unpatched base (`template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`, `gate-logs/T3-suite.log:3519`).. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
