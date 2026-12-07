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

Review #1053 — stop `pdca doctor` from falsely requiring bwrap and socat on macOS while preserving the leaf-sandbox header and non-macOS checks.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the macOS-only exception in place of the earlier “Linux-only” wording — a Linux-only check would remove the existing missing-tool signal on native Windows, where confined Claude leaves cannot start (`brief.md:12`, `docs/05-check.md:959`). |
| C2 Reproduction (red pre-fix) | PASS | With only the production fix stashed, the Darwin regression reproduced both unwanted MISSING rows under the sandbox header (`template/tests/test_doctor.py:929`, `review-c4-red.log:120`, `gate-logs/C4-verify.log:52`). |
| C3 Change | PASS | The patch stays within the requested diagnostic scope. It keeps the original section trigger and Linux user-namespace check without changing how leaves are launched or tools installed (`template/src/pdca_harness/doctor.py:956`, `template/src/pdca_harness/doctor.py:983`). |
| C4 Verification (red→green) | PASS | The production-only stash produced exactly two Darwin failures, then all 78 doctor tests passed after pop, including the Linux and native Windows controls (`review-c4-red.log:174`, `review-c4-green.log:86`, `template/tests/test_doctor.py:963`, `gate-logs/C4-verify.log:105`). |
| C5 Causal adequacy | PASS | The false failure is removed where requirements are assigned to platforms. The fix neither masks a failed probe nor introduces a fallback, and bwrap still triggers the nested-userns probe only on Linux (`template/src/pdca_harness/doctor.py:970`, `template/src/pdca_harness/doctor.py:983`, `template/tests/test_doctor.py:971`). |
| T1 Structure | PASS | The change belongs in the shipped doctor module, its existing test suite, and both operator references. It needs no new registration or workflow changes (`template/src/pdca_harness/doctor.py:956`, `template/tests/test_doctor.py:929`, `docs/05-check.md:972`, `docs/08-command-reference.md:405`). |
| T2 Shape | PASS | Both docs agree on the platform exception. Independent lint, the 72-page render and link audit, both base checkers, and six checker tests passed (`docs/05-check.md:976`, `docs/08-command-reference.md:406`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | NEEDS-HUMAN | Decide whether to refresh the broader runtime evidence on a clean, release-tagged Linux host — both frozen legs failed the Claude publisher PATH comparison, while both local legs failed only a host bwrap trust check that also fails with baseline production code (`gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check. The required substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | PASS | The Darwin test rejected an injected replacement row and passed when unrelated `make` was missing. The affected-path history and closed PR review found no conflicting precedent (`template/tests/test_doctor.py:929`, `docs/05-check.md:1058`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the header-only macOS diagnostic is enough for operators — it removes two false failures without attesting that a Claude sandbox can start (`docs/05-check.md:959`, `docs/05-check.md:972`, `brief.md:24`). |

The local driver and Copier-rendered suites each ran 3,409 tests. The only test failure in either leg was the real-bwrap check. The host copy and its directory are not owned by UID 0, so the existing trust rule rejects them before probing. The targeted baseline run reproduced that failure and passed the publisher PATH assertion. The local snapshot has no release tags, so the update-compat cases could not rerun here. All five passed in the frozen root log. None of these limits the focused red→green. (`review-t3-driver.log:1999`, `review-t3-root-copier.log:1447`, `template/src/pdca_harness/leaves.py:639`, `review-t3-base-probes.log:1`, `review-t3-update.log:1`, `gate-logs/T3-suite.log:67`.)

Prior art was checked by exact affected path. The merged history through the snapshot base had 36 entries for `docs/05-check.md`, 8 for `docs/08-command-reference.md`, 25 for `template/src/pdca_harness/doctor.py`, and 18 for `template/tests/test_doctor.py`. Of 373 closed PRs, all 11 unmerged PRs were checked by file list. Only #598, #599, and #600 matched, all in `docs/05-check.md`, and their hunks concern gate retries or iteration policy rather than platform checks. [Snapshot base](https://github.com/eduralph/pdca-harness/commit/23aab39bc0b285d03841e3ed83425caeef7ce943), [#598](https://github.com/eduralph/pdca-harness/pull/598/files), [#599](https://github.com/eduralph/pdca-harness/pull/599/files), [#600](https://github.com/eduralph/pdca-harness/pull/600/files).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — #1053 (doctor bwrap/socat rows skipped on macOS)

Lenses: correctness bugs the patch introduces; reuse, simplification and efficiency. Cited lines are in the target tree at `$PDCA_TARGET`.

**Verdict: clean on both lenses.** I found no correctness defect and nothing that needs a human or another Do round. The notes below are informational only.

- `template/src/pdca_harness/doctor.py:970-971`: the gate is right. `deps = {} if sys.platform == "darwin" else _SANDBOX_DEPS` drops only the two rows on darwin. The `== leaf sandbox ==` header (`:958`) is still printed, as the brief requires. The userns probe at `:983` keeps its own `startswith("linux")` gate, so nothing changes on linux or win32 or on any other value. It matches the brief's Cases table, and the fix lives in the production code, not only in the tests.
- `template/tests/test_doctor.py:38-46,314-335`: turning `_deps` into a `@contextlib.contextmanager` is safe. Every caller uses it as `with self._deps(...)` or through `ExitStack.enter_context` (`_ready`, `:377`), and no caller binds the old `mock` return value with `as`. Swapping only `doctor.sys` for a `_PlatformSys` that delegates every other attribute keeps `shutil.which` (used by the real `_have`) and `redirect_stdout` (which sets the real `sys.stdout`) on the real `sys`. That avoids the problem the docstring describes, where faking win32 on a POSIX host would crash.
- `template/tests/test_doctor.py:528,543` (lines the diff does not touch; not a defect): these cells still run `mock.patch.object(doctor.sys, "platform", "linux")` inside `_ready()` / `_deps(True)`. That now patches the `_PlatformSys` stand-in, which is already pinned to "linux". The patch is harmless and restored on exit, just redundant. I'm not filing it, because the patch didn't make those lines wrong.
- `template/tests/test_doctor.py:933-948`: the darwin cell compares the run against the same run with both tools installed, on rc and on the list of REQUIRED failures, instead of a fixed exit code. That fixes the round-2 host-dependence finding without weakening the contract. The `_leaf_sandbox` body/rows emptiness check also fixes the round-1 finding that a differently named REQUIRED row could pass. If the production hunk is reverted, two REQUIRED MISSING rows appear under the header and the cell goes red. C4 confirms this (`gate-logs/C4-verify.log`, "red without the fix, green with it").
- Gate evidence: the T3 failures do not come from this diff. One is a `529 overloaded_error` from a live leaf in `test_render_then_slice` (`gate-logs/T3-suite.log:83-99`). The other is the publisher `PATH` assertion at `test_leaf_workspace_admission.py:1462` (`gate-logs/T3-suite.log:1466,3495`). Neither touches `doctor.py` or `test_doctor.py`, and no `test_doctor` case fails in either leg.
- Docs (`docs/05-check.md:976`, `docs/08-command-reference.md:406`) match the code: the dependencies are skipped on macOS and the header is printed alone. The `template/` rule does not apply: the change adds no config key and does not touch a workflow pin or a rendered doc under `template/`.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Confirm the macOS-only exception in place of the earlier “Linux-only” wording — a Linux-only check would remove the existing missing-tool signal on native Windows, where confined Claude leaves cannot start (`brief.md:12`, `docs/05-check.md:959`).
- [x] T3 Runtime — Decide whether to refresh the broader runtime evidence on a clean, release-tagged Linux host — both frozen legs failed the Claude publisher PATH comparison, while both local legs failed only a host bwrap trust check that also fails with baseline production code (`gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`, `template/tests/test_leaf_sandbox_install.py:1299`).
- [x] Validation — fitness-to-purpose — Decide whether the header-only macOS diagnostic is enough for operators — it removes two false failures without attesting that a Claude sandbox can start (`docs/05-check.md:959`, `docs/05-check.md:972`, `brief.md:24`).
- [x] **"The existing `test_doctor.py` cells still pass" holds only on a Linux host, and the brief says nothing about that.** Neither test helper pins the platform. `_deps` (`test_doctor.py:302-313`) patches only `_have`, and `_ready` (`:351-358`) adds only the probe. About a dozen existing cells assert `"bwrap ("` / `"socat ("` without patching `sys.platform`: `:383-384`, `:398`, `:408-409`, `:497-498`, `:512-513`, `:613`, `:629`, `:714`, `:741-742`. CI is `ubuntu-latest` only (`.github/workflows/*`), so the gate stays green. But once the fix lands, all of those cells go red on a macOS developer's machine, which is the platform this fix is for. The brief should say how to handle it. One option is to pin `"linux"` in `_deps`/`_ready`. That edits existing tests, but the brief says "Test file: … (appended)" only. The other option is to accept host-dependent tests explicitly.
- [x] **The docs scope is wrong: it is not "one line … if it claims otherwise".** Two docs describe the bwrap/socat rows for every platform, and both are already wrong for macOS. `docs/05-check.md:972-975` says "It prints `== leaf sandbox ==` … There it looks up `bwrap` and `socat`" with no platform qualifier, and only the next sentence (`:976`) says "On Linux". `docs/08-command-reference.md:405-410` says "the leaf sandbox's dependencies (`bubblewrap`, `socat`) when a run will seed a sandbox … REQUIRED", also with no platform qualifier. The brief should name both files and make the doc edit required, not conditional. Otherwise Do may edit one, or neither.
- [x] **"Emitted only on Linux" also removes a correct failure on native Windows, and the brief does not consider it.** `docs/05-check.md:962-963`: "That sandbox runs on macOS, Linux and WSL2 only: on native Windows it is every claude Check leaf". There, a seeded `failIfUnavailable` leaf always refuses to start. Today doctor at least fails with REQUIRED MISSING rows, though their apt hint is wrong. With a `startswith("linux")` gate, `win32` gets no rows at all, and doctor passes while every claude leaf refuses to run. That is the "false security claim" the comment at `doctor.py:959-965` says these rows exist to prevent. The brief should either gate on darwin only (skip on `darwin`, keep the rows elsewhere) or record the win32 regression as accepted and out of scope. A `win32` cell would make that decision testable.
- [x] **The criterion does not say what happens to the empty `== leaf sandbox ==` header on darwin.** The header is printed at `doctor.py:957-958` before the loop. With both dependency rows gated and the probe already Linux-only, a darwin run prints a section heading with no rows under it. Existing cells key on the bare words "leaf sandbox" (`test_doctor.py:273`, `:463` `assertIn("leaf sandbox", out)`, `:486` `assertNotIn`). The brief should say whether the header stays on darwin. That matters for `05-check.md:972`'s "It prints `== leaf sandbox ==`" sentence, and it keeps Do from adding a header gate as an unreviewed second change.
- [x] **The tracker record is missing, so the thread and the dependency edges cannot be checked.** The bundle has no `notes.json`, no `sources/` and no `dependency-state.json`. Only `brief.md` (plus `.claude/`) is present. I could not check the defect statement against the thread, or check for an ignored maintainer comment or failed attempt. I also could not check the claims "wave 1 of #1030's split, parallel with #1052 (no shared file)" and "#1054 depends on it". If #1052 also touches `doctor.py` or `test_doctor.py`, the "parallel" claim is false. A human should confirm this from the tracker. I could also not confirm the target commit `0304352`, because `git` needs Bash. The cited line numbers do match the checkout I was given.
- [x] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] T5 Judgment — Confirm that no merged fix or closed/rejected PR supersedes this approach — the path-scoped log over all four affected files returned only the synthetic base and the bundle supplies no closed-PR corpus (`docs/05-check.md:1058`).
- [x] C1 Spec — Confirm the macOS-only exception to the earlier Linux-only wording — preserving native Windows’ missing-tool failures avoids weakening today’s preflight, but is not a Windows sandbox-support check (`brief.md:12`, `docs/05-check.md:959`, `template/tests/test_doctor.py:953`).
- [x] T5 Judgment — Confirm the macOS-only exception to #1030’s Linux-only wording. Keeping the REQUIRED rows on native Windows preserves a preflight failure when the tools are absent, even though Windows sandbox startup itself remains unsupported (`brief.md:12`, `docs/05-check.md:959`, `template/src/pdca_harness/doctor.py:966`).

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
- By / date: Eduard Ralph / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Sign-off (issue_1053): flaky T3 publisher PATH test (`test_leaf_workspace_admission.py:1462`) failed unrelated to the patch and drove 3 auto-iterate rounds, which then tripped the size backstop as a false positive — auto-iterate should not rebuild on an advisory T3 failure that also fails on base.
