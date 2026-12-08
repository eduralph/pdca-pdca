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

Review #1053 — Stop `pdca doctor` from falsely requiring `bwrap` and `socat` on macOS while preserving the sandbox header and existing checks elsewhere.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a header-only macOS result, unchanged Linux and Windows requirements, and no section when no sandbox is expected. The platform and scope boundaries are testable (`brief.md:5`, `brief.md:28`). |
| C2 Reproduction (red pre-fix) | PASS | Stashing only the production hunk reproduced both false REQUIRED MISSING rows under the Darwin sandbox header with the tests retained (`template/tests/test_doctor.py:929`, `review-evidence/c4-red.log:120`). |
| C3 Change | PASS | The exception is limited to the two macOS dependency rows. The header, sandbox expectation, non-macOS REQUIRED behavior, and Linux namespace probe retain their contracts (`template/src/pdca_harness/doctor.py:956`, `template/src/pdca_harness/doctor.py:970`, `template/src/pdca_harness/doctor.py:983`). |
| C4 Verification (red→green) | PASS | Both Darwin assertions failed before the production fix and all 78 doctor tests passed after restoring it. The Linux and Win32 guards passed on both legs (`template/tests/test_doctor.py:963`, `review-evidence/c4-red.log:174`, `review-evidence/c4-green.log:86`, `gate-logs/C4-verify.log:109`). |
| C5 Causal adequacy | PASS | The patch removes the inapplicable macOS preflight requirement at its source, without a capability probe or fallback. The real doctor run rejects a simulated replacement REQUIRED row in the Darwin section (`template/src/pdca_harness/doctor.py:970`, `template/tests/test_doctor.py:907`, `review-evidence/t5-judgment.log:4`). |
| T1 Structure | PASS | The shipped preflight remains in the existing report path, with no change to leaf startup, driver state, config, or workflows. The test substitutes the platform only inside doctor (`template/src/pdca_harness/doctor.py:956`, `template/tests/test_doctor.py:316`). |
| T2 Shape | PASS | Both user guides describe the macOS exception consistently. The local docs lint, 72-page render and link audit, checker tests, and base link and ADR scanners passed, corroborating the frozen docs gates (`docs/05-check.md:976`, `docs/08-command-reference.md:405`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | NEEDS-HUMAN | Decide whether to refresh the broad runtime evidence on a clean, release-tagged Linux checkout. Both frozen legs failed the Claude publisher PATH assertion, while both local legs failed only a host `bwrap` trust check reproduced without the fix (`gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The Check-time gate deferred by design because the contribution artifacts are drafted later. Publish must rerun the substantive audit (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the macOS-only exception to #1030’s Linux-only wording. Keeping the REQUIRED rows on native Windows preserves a preflight failure when the tools are absent, even though Windows sandbox startup itself remains unsupported (`brief.md:12`, `docs/05-check.md:959`, `template/src/pdca_harness/doctor.py:966`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether header-only output gives macOS operators sufficient preflight feedback. The production doctor path was exercised with platform substitution, but native macOS behavior was not observed on this Linux runner (`docs/05-check.md:972`, `template/tests/test_doctor.py:929`). |

**Runtime evidence.** The publisher PATH test passed locally on both production legs. The optional real-`bwrap` test failed on both legs before attempting the namespace probe because the installed copy and its directory were not owned by UID 0. Both broad local reruns reached the same failure, and the rendered root run skipped update compatibility because the disposable target has no release tags. The frozen root log does show all five update-compat cases passing. This leaves an advisory host caveat, not a C4 patch defect (`review-evidence/runtime-base.log:1`, `review-evidence/runtime-patched.log:1`, `template/src/pdca_harness/leaves.py:610`, `review-evidence/t3-driver.log:1999`, `review-evidence/t3-root.log:57`, `review-evidence/t3-root.log:1447`, `gate-logs/T3-suite.log:67`). To refresh on a host with release tags and working sandbox tooling, run `python -m tests.run_root_suite -v` at the repository root and `PYTHONPATH=src python -m unittest discover -s tests` from `template/` with the same environment.

**Test isolation.** With only `make` made unavailable, the Darwin cell passed and doctor returned 1 for the same unrelated REQUIRED failure whether the sandbox tools were present or absent. The production-path scanner’s frozen result is a no-op because the patch adds no test file. The independent rerun used the existing test module’s production import and confirmed it goes red without the fix (`review-evidence/t5-judgment.log:1`, `gate-logs/C5-prod-path.log:10`, `template/tests/test_doctor.py:17`).

**Prior art.** Checked merged history by all four affected paths at the reviewed base, then checked file lists for all 11 closed unmerged PRs. The only overlaps were three unrelated edits to the Check guide. The base contains two commits beyond the brief’s `main` ref, neither of which changes any of the four reviewed paths. The snapshot diff matched the supplied patch. [Linux namespace predecessor](https://github.com/eduralph/pdca-harness/commit/5f11cf1a5134afad1b3fb4621aab8360649cf5fa) · [Closed #598](https://github.com/eduralph/pdca-harness/pull/598) · [Closed #599](https://github.com/eduralph/pdca-harness/pull/599) · [Closed #600](https://github.com/eduralph/pdca-harness/pull/600) · [Base comparison](https://github.com/eduralph/pdca-harness/compare/03043522f2e10cd11672d58b69373e8da43b9e55...23aab39bc0b285d03841e3ed83425caeef7ce943).

**Native smoke check.** The real Linux CLI still printed the two dependency rows and reported that this host cannot create the nested namespace (`review-evidence/cli-linux.log:17`). On macOS, run `pdca doctor` in a patched, rendered instance with a command-mode Claude plan reviewer configured and neither dependency on PATH. Confirm that `== leaf sandbox ==` is followed by `== workspace ==` with no sandbox rows between them. Unrelated REQUIRED failures do not change that result.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_1053 (doctor bwrap/socat rows skipped on macOS)

**Verdict: clean on both lenses.** I found no correctness bug introduced by the patch and no NEEDS-HUMAN item. The notes below are optional and need no decision.

## Correctness (checked, no defect)

- `template/src/pdca_harness/doctor.py:970`: `deps = {} if sys.platform == "darwin" else _SANDBOX_DEPS` drops only the two rows. The `== leaf sandbox ==` header (`:958`) still prints, and the userns probe gate (`:983`, `startswith("linux")`) is unchanged, so darwin never probed and still doesn't. `sys.platform` is exactly `"darwin"` on macOS, so the exact comparison is correct. win32 and every other value keep the REQUIRED rows, as the brief's Cases table requires.
- `template/tests/test_doctor.py:314-335`: `_deps` changed from returning a `mock.patch.object` patcher to a `@contextlib.contextmanager` generator. Every call site on the head uses it as `with self._deps(...)` or `stack.enter_context(self._deps(True))` (`:377`, `:403`…`:801`). None calls `.start()` or uses it as a decorator, so the change breaks no caller. The `"linux"` default pins every existing bwrap/socat assertion to Linux behaviour on any host.
- `template/tests/test_doctor.py:38-46`: `_PlatformSys` forwards every attribute except `platform` to the real `sys`. That covers `doctor.py:861` (`sys.version_info`), and `print` still reaches the `redirect_stdout` target. Only the doctor module's `sys` binding is swapped, so `shutil.which` (used by the real `_have` for non-sandbox tools) keeps the real POSIX branch. This avoids the win32 crash described in the docstring.
- `template/tests/test_doctor.py:930-948`: the darwin cell can fail, and it is not tied to host tooling. The section must be empty both in printed lines and in spied `_Report.row` calls under the header, which closes iteration 1's finding. It compares the REQUIRED-failure set and rc against a `present=True` run instead of a fixed exit code, which closes iteration 2's finding. `gate-logs/C4-verify.log` shows it, and the darwin subTest of the userns cell, red with the production hunk reverted and green with it applied.
- The T3 failures in `gate-logs/T3-suite.log` are `test_render_then_slice` (`:83`, an `overloaded_error 529` from a live leaf) and `PublisherLeafEnvironment…` (`:1466`, `:3495`). Neither imports the changed `doctor` code path, and no `test_doctor` failure appears. They are not caused by this diff.

## Reuse / simplification (optional, no decision needed)

- `template/tests/test_doctor.py:528` and `:543`: these two pre-existing cells still add `mock.patch.object(doctor.sys, "platform", "linux")` next to `self._ready()` / `self._deps(True)`. That patch now has no effect, because `_deps` already pins `"linux"`. It only patches the `_PlatformSys` instance's attribute. It is harmless and could be dropped in a later cleanup. This is P3-level and outside the lines the diff touches.
- `template/tests/test_doctor.py:945-948`: the darwin cell runs `doctor.run` twice, once to get a baseline from the host. A run is cheap and this is what makes the exit-code check host-independent, so I see nothing to simplify.

No finding on the docs edits (`docs/05-check.md:976`, `docs/08-command-reference.md:406`). Both state the macOS exception, and 05 keeps "prints `== leaf sandbox ==`" true. No `template/` copy of either doc exists, so the template-sync convention is not triggered.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T3 Runtime — Decide whether to refresh the broad runtime evidence on a clean, release-tagged Linux checkout. Both frozen legs failed the Claude publisher PATH assertion, while both local legs failed only a host `bwrap` trust check reproduced without the fix (`gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`, `template/tests/test_leaf_sandbox_install.py:1299`).
- [ ] T5 Judgment — Confirm the macOS-only exception to #1030’s Linux-only wording. Keeping the REQUIRED rows on native Windows preserves a preflight failure when the tools are absent, even though Windows sandbox startup itself remains unsupported (`brief.md:12`, `docs/05-check.md:959`, `template/src/pdca_harness/doctor.py:966`).
- [ ] Validation — fitness-to-purpose — Decide whether header-only output gives macOS operators sufficient preflight feedback. The production doctor path was exercised with platform substitution, but native macOS behavior was not observed on this Linux runner (`docs/05-check.md:972`, `template/tests/test_doctor.py:929`).
- [ ] **"The existing `test_doctor.py` cells still pass" holds only on a Linux host, and the brief says nothing about that.** Neither test helper pins the platform. `_deps` (`test_doctor.py:302-313`) patches only `_have`, and `_ready` (`:351-358`) adds only the probe. About a dozen existing cells assert `"bwrap ("` / `"socat ("` without patching `sys.platform`: `:383-384`, `:398`, `:408-409`, `:497-498`, `:512-513`, `:613`, `:629`, `:714`, `:741-742`. CI is `ubuntu-latest` only (`.github/workflows/*`), so the gate stays green. But once the fix lands, all of those cells go red on a macOS developer's machine, which is the platform this fix is for. The brief should say how to handle it. One option is to pin `"linux"` in `_deps`/`_ready`. That edits existing tests, but the brief says "Test file: … (appended)" only. The other option is to accept host-dependent tests explicitly.
- [ ] **The docs scope is wrong: it is not "one line … if it claims otherwise".** Two docs describe the bwrap/socat rows for every platform, and both are already wrong for macOS. `docs/05-check.md:972-975` says "It prints `== leaf sandbox ==` … There it looks up `bwrap` and `socat`" with no platform qualifier, and only the next sentence (`:976`) says "On Linux". `docs/08-command-reference.md:405-410` says "the leaf sandbox's dependencies (`bubblewrap`, `socat`) when a run will seed a sandbox … REQUIRED", also with no platform qualifier. The brief should name both files and make the doc edit required, not conditional. Otherwise Do may edit one, or neither.
- [ ] **"Emitted only on Linux" also removes a correct failure on native Windows, and the brief does not consider it.** `docs/05-check.md:962-963`: "That sandbox runs on macOS, Linux and WSL2 only: on native Windows it is every claude Check leaf". There, a seeded `failIfUnavailable` leaf always refuses to start. Today doctor at least fails with REQUIRED MISSING rows, though their apt hint is wrong. With a `startswith("linux")` gate, `win32` gets no rows at all, and doctor passes while every claude leaf refuses to run. That is the "false security claim" the comment at `doctor.py:959-965` says these rows exist to prevent. The brief should either gate on darwin only (skip on `darwin`, keep the rows elsewhere) or record the win32 regression as accepted and out of scope. A `win32` cell would make that decision testable.
- [ ] **The criterion does not say what happens to the empty `== leaf sandbox ==` header on darwin.** The header is printed at `doctor.py:957-958` before the loop. With both dependency rows gated and the probe already Linux-only, a darwin run prints a section heading with no rows under it. Existing cells key on the bare words "leaf sandbox" (`test_doctor.py:273`, `:463` `assertIn("leaf sandbox", out)`, `:486` `assertNotIn`). The brief should say whether the header stays on darwin. That matters for `05-check.md:972`'s "It prints `== leaf sandbox ==`" sentence, and it keeps Do from adding a header gate as an unreviewed second change.
- [ ] **The tracker record is missing, so the thread and the dependency edges cannot be checked.** The bundle has no `notes.json`, no `sources/` and no `dependency-state.json`. Only `brief.md` (plus `.claude/`) is present. I could not check the defect statement against the thread, or check for an ignored maintainer comment or failed attempt. I also could not check the claims "wave 1 of #1030's split, parallel with #1052 (no shared file)" and "#1054 depends on it". If #1052 also touches `doctor.py` or `test_doctor.py`, the "parallel" claim is false. A human should confirm this from the tracker. I could also not confirm the target commit `0304352`, because `git` needs Bash. The cited line numbers do match the checkout I was given.
- [ ] T5 Judgment — Confirm that no merged fix or closed/rejected PR supersedes this approach — the path-scoped log over all four affected files returned only the synthetic base and the bundle supplies no closed-PR corpus (`docs/05-check.md:1058`).
- [ ] C1 Spec — Confirm the macOS-only exception to the earlier Linux-only wording — preserving native Windows’ missing-tool failures avoids weakening today’s preflight, but is not a Windows sandbox-support check (`brief.md:12`, `docs/05-check.md:959`, `template/tests/test_doctor.py:953`).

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
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — T3 Runtime — Decide whether to refresh the broad runtime evidence on a clean, release-tagged Linux checkout. Both frozen legs failed the Claude publisher PATH assertion, while both local legs failed only a host `bwrap` trust check reproduced without the fix (`gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`, `template/tests/test_leaf_sandbox_install.py:1299`).. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
