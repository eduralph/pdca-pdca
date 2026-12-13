# Result — issue 1139 / template-secret-guard-v11

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: #972 (`df948a5`) moved this repository's own secret guard to v11 but not the copy the template renders into every instance. On `release/0.60` (= `v0.60.0-rc1` + 0, an ancestor of `main`) the root `.secret-guard/activate.sh:61` reads `mark="# secret-guard managed hook v11"` while `template/.secret-guard/activate.sh:53` still reads `… v10`, and the root `.pre-commit-config.yaml:21-22` carries the `(?i)` protected-name pattern while `template/.pre-commit-config.yaml:21` does not. The template copy is byte-for-byte the pre-#972 file: `diff template/.secret-guard/activate.sh .secret-guard/activate.sh` is exactly #972's hunks (v11's `--porcelain -z` worktree listing with its Git ≥ 2.36 refusal at root `:71`, the per-git-dir effective-`core.hooksPath` comparison that also catches `includeIf`, the newline-in-hooksPath refusal, two added limitation notes), and the pre-commit diff is exactly the `files:` line plus its one-line `(?i)` comment. So every instance rendered or updated from 0.60 gets v10: it compares a worktree's `core.hooksPath` only for `extensions.worktreeConfig` overrides (not an `includeIf "gitdir:"/"onbranch:"`), and it matches protected names case-sensitively, so `.Claude/Settings.local.json` is not refused on case-insensitive file systems (macOS, Windows). Shown by the pdca-pdca 0.60 candidate soak: `copier update --vcs-ref v0.60.0-rc1` offered to replace this instance's hand-carried v11 with v10; an instance with no hand-carried copy takes v10 silently.
- Success criterion: On the patched `release/0.60` tree, (1) `template/.secret-guard/activate.sh` is byte-identical to `.secret-guard/activate.sh` (so it carries `managed hook v11`), and `template/.pre-commit-config.yaml` is byte-identical to `.pre-commit-config.yaml` (so its protected-name `files:` pattern carries `(?i)`); and (2) a new root test `tests/test_secret_guard_sync.py`, run as `python -m unittest tests.test_secret_guard_sync` from the target root, asserts (1) and FAILS on the unpatched tree, naming each template file that differs from its root counterpart. The C4 gate proves this: with the two template files reverted to v10 the test runs and fails; with the patch it passes.
- Repo + branch target: eduralph/pdca-harness @ release/0.60 (release first, then merged forward to `main`; see Ordering note)
- Scope (one logical fix) / out of scope: Bring the template's secret guard to the root's v11 (both template files byte-identical to the root's), and make the root↔template equality a test that runs in CI (`render-check.yml`), so the two cannot drift again. / out of scope: any change to the root guard itself; shipping the root's `.secret-guard/test-activate.sh` scenario suite into the template; aligning `pdca doctor`'s own `_worktree_overrides` with v11's effective-hooksPath rule. On `release/0.60`, `template/src/pdca_harness/doctor.py:716-720` mirrors v10's narrower `extensions.worktreeConfig` check, used at `:799`. This slice ships that guard↔doctor divergence knowingly, and accepts it: v11 itself refuses activation on an `includeIf` divergence, so the guard is stricter than doctor's report, never looser. Doctor alignment is tracked as #1149 (filed at Plan revision, targets `main`); documenting v11's Git ≥ 2.36 floor elsewhere in the template; the INTEGRATION §2 staleness about `release/0.60` (instance-side, outside the cycle).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — no new driver-suite test in this patch — 1 added test file(s) out of scope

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

Review #1139 — sync the release/0.60 template’s secret guard to the root v11 copies and prevent future drift in CI.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Byte parity for the two named files and a CI test that fails for either mismatch give the release a falsifiable success criterion (`brief.md:10`, `brief.md:25`). |
| C2 Reproduction (red pre-fix) | PASS | With the fix stashed and the new test retained, seven tests ran and the parity test failed on both files, naming the v10/v11 script marks and both config paths (`tests/test_secret_guard_sync.py:76`). |
| C3 Change | PASS | Both template files match the unchanged root bytes and the same v11 files reached a real Copier output, so the fix stays within the release sync scope (`template/.secret-guard/activate.sh:61`, `template/.pre-commit-config.yaml:22`). |
| C4 Verification (red→green) | PASS | On restoring the patch, the same seven tests passed with no skips and both byte comparisons succeeded, independently corroborating `gate-logs/C4-verify.log:40` (`tests/test_secret_guard_sync.py:69`). |
| C5 Causal adequacy | PASS | Restoring parity removes the source of the downgrade rather than masking it at activation. The Git capability check refuses unsupported versions and does not guard a path where support was already guaranteed (`copier.yml:13`, `template/.secret-guard/activate.sh:68`). |
| T1 Structure | PASS | The check compares a literal pair list against the actual source tree, and the pull-request render job names the module explicitly, so neither file can disappear from coverage by discovery or omission (`tests/test_secret_guard_sync.py:28`, `.github/workflows/render-check.yml:55`). |
| T2 Shape | PASS | Shell syntax, pre-commit config validation, workflow checks, docs lint, the 76-page render/link audit and both host docs checkers passed on rerun, consistent with `gate-logs/T2-docs.log:16` and `gate-logs/host-ci-docs.log:15` (`.github/workflows/docs-check.yml:40`). |
| T3 Runtime | PASS | All 78 doctor tests passed locally, and `gate-logs/T3-suite.log:90` and `gate-logs/T3-suite.log:3877` show 59 root tests including update compatibility and 3,910 driver tests with four skips (`template/tests/test_doctor.py:994`). |
| T4 Contribution | N/A | The contribution artifacts are absent by design at Check, so the substantive audit must rerun at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Make the named exception waive only content differences — an injected PermissionError on an existing template file failed without an exception but all three repository checks passed with one, contrary to the brief’s fail-closed rule (`tests/test_secret_guard_sync.py:63`, `tests/test_secret_guard_sync.py:72`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm whole-file parity and the inherited Git ≥ 2.36 floor are right for 0.60, with doctor alignment left to #1149, and clear the affected-path prior-art check whose merged and closed/rejected results cannot be replayed from this bundle (`template/.secret-guard/activate.sh:71`, `template/src/pdca_harness/doctor.py:718`, `brief.md:27`). |

The brief records a merged-history query by all four guard paths and no closed-unmerged matches for those same paths. An independent path-scoped Git query returned only the synthetic base commit for the six reviewed paths, including the two root reference files. The target has no remote or tags, so it cannot corroborate the tracker search or replay prior-release update compatibility. The frozen T3 log shows the update tests ran. The C5 production-path log marks this root-suite test out of scope for its driver-import scan, so the C5 verdict rests on byte comparisons and the actual Copier render instead.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1139 / template-secret-guard-v11

Lens: correctness bugs the patch introduces, plus reuse/simplification/efficiency. Grounded on `$PDCA_TARGET` (patched working tree over `479b82f`).

## Correctness — clean

- `template/.secret-guard/activate.sh:61` and `template/.pre-commit-config.yaml:21-22`: `cmp` against `.secret-guard/activate.sh` and `.pre-commit-config.yaml` on the target shows both pairs are byte-identical. The git index mode is `100755` on both `activate.sh` copies, so the executable bit is unchanged too. No `managed hook v10` literal is left anywhere in the tree. `grep` finds only the v11 marks and the generic `^# secret-guard managed hook` matchers at `:215`/`:263`, which accept any version.
- `.github/workflows/render-check.yml:53-55`: the new step runs plain `python -m unittest`, and that is right here. The module has no copier-dependent skip, so the vacuous "0 tests ran / OK" risk that `tests/run_root_suite.py` exists for (`render-check.yml:36-41`) does not apply. The workflow has no `paths:` filter (`render-check.yml:10-13`), so a PR that touches only a root guard file still runs the sync test. The invariant "a root change not carried to the template fails CI" holds.
- `tests/test_secret_guard_sync.py:45-59` (`drift`) fails closed. An unreadable or missing file on either side returns a failure string and never `None`. The pair list is literal (`:28-31`), so a renamed file fails. This matches the brief's Cases.
- The test can fail: the C4 log (`gate-logs/C4-verify.log`) shows the red leg failing both subtests. The message names the template path, the root path and `template v10, root v11` for `activate.sh`. The green leg passes all 7 tests. T3 also picks up the module in the root suite (3910 tests OK).

## Reuse / simplification — nits only, not blocking

- `tests/test_secret_guard_sync.py:63-67` (`test_pairs_exist_in_repo`) repeats a check that `drift()` already makes at `:49-53`: a missing file is reported by both tests. This is harmless and gives a clearer per-file message, so I'm noting it only. It is not worth a round.
- `tests/test_secret_guard_sync.py:70-72`: an `EXCEPTIONS` entry `continue`s silently inside its `subTest`. That is fine while the dict is empty, and `test_exceptions_name_a_listed_pair_with_a_reason` (`:78-83`) keeps entries honest. Nothing to change.

No NEEDS-HUMAN findings: both lenses found nothing in this diff that needs a human decision or a builder iteration.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Make the named exception waive only content differences — an injected PermissionError on an existing template file failed without an exception but all three repository checks passed with one, contrary to the brief’s fail-closed rule (`tests/test_secret_guard_sync.py:63`, `tests/test_secret_guard_sync.py:72`).
- [ ] Validation — fitness-to-purpose — Confirm whole-file parity and the inherited Git ≥ 2.36 floor are right for 0.60, with doctor alignment left to #1149, and clear the affected-path prior-art check whose merged and closed/rejected results cannot be replayed from this bundle (`template/.secret-guard/activate.sh:71`, `template/src/pdca_harness/doctor.py:718`, `brief.md:27`).
- [ ] **The Falsifiability argument rests on a gate script that does not exist in the target.** The brief says "`engine/scripts/run-verify.sh` classifies `template/.secret-guard/activate.sh` and `template/.pre-commit-config.yaml` as PROD (its `case` falls through to `*) PROD+=`)" and describes the red leg as `git apply -R --exclude=tests/*`. On `release/0.60` the only such file is `template/engine/scripts/run-verify.sh`. It is a 94-line SKELETON that has no `case`, `PROD` or `TESTS` and ends in `exit 1` (`template/engine/scripts/run-verify.sh:91-94`). The classifier the brief quotes must belong to the instance that runs the cycle, so it cannot be checked from the target. Someone should confirm against the gate that will actually run C4 that:
- [ ] **The success criterion is stricter than the thread, and that is a policy choice.** The issue's "Done when" says the template files must "match the root v11 guard (or differ only where the template must, with the reason stated)". It also says the test fails "when the template's guard **version or protected-name pattern** falls behind". The brief instead requires the whole `template/.pre-commit-config.yaml` to be byte-identical to the root `.pre-commit-config.yaml` (Success criterion (1), Invariant).
- [ ] **After this fix, a known gap between the guard and doctor ships unrecorded.** After the sync, rendered instances run v11, which refuses activation on `includeIf` hooksPath divergence. `pdca doctor` still uses the v10 rule:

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — T5 Judgment — Make the named exception waive only content differences — an injected PermissionError on an existing template file failed without an exception but all three repository checks passed with one, contrary to the brief’s fail-closed rule (`tests/test_secret_guard_sync.py:63`, `tests/test_secret_guard_sync.py:72`).. Deferred, not addressed here: 3 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-11

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 3 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
