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

Review issue #1139 on `release/0.60`: ship the root v11 secret guard in rendered instances and make CI catch future drift in either copy.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Both shipped files must match the root byte for byte and the named CI check must fail on drift, so the release criterion is observable without relying on a manual soak (`tests/test_secret_guard_sync.py:36`, `.github/workflows/render-check.yml:55`). |
| C2 Reproduction (red pre-fix) | PASS | Stashing just the two template files reproduced two assertion failures with the test retained. It named both root/template pairs and identified template v10 versus root v11 (`tests/test_secret_guard_sync.py:103`, `gate-logs/C4-verify.log:16`). |
| C3 Change | PASS | Both restored template files compared byte-identical to their unchanged root counterparts, and a fresh Copier render shipped both as-is with an executable activation script (`template/.secret-guard/activate.sh:61`, `template/.pre-commit-config.yaml:22`). |
| C4 Verification (red→green) | PASS | The independent stash/pop run went from two expected subtest failures to all nine tests passing, matching the frozen gate’s assertion-level evidence (`tests/test_secret_guard_sync.py:103`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:39`). |
| C5 Causal adequacy | PASS | Shipping the reviewed source itself removes the stale-copy cause, and CI now checks the actual render inputs. The Git capability check is an inherited activation prerequisite, not a workaround for an eager load-time failure (`tests/test_secret_guard_sync.py:36`, `.github/workflows/render-check.yml:55`, `template/.secret-guard/activate.sh:68`). The production-path scanner excluded this root suite and did not verify that judgment (`gate-logs/C5-prod-path.log:10`). |
| T1 Structure | PASS | The existing render-check job runs the root test by name, so CI can catch drift without a new job, changed workflow pins, or a change to the driver (`.github/workflows/render-check.yml:43`, `.github/workflows/render-check.yml:54`). |
| T2 Shape | PASS | Patch and shell syntax checks, workflow tests, docs lint, the local site render and link audit, and the host docs checkers passed. The two frozen docs logs also show clean renders and link audits (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | All 78 doctor tests passed on the patched tree, and real Copier updates using local candidate tags delivered v11 to stock v10 and hand-carried v11 instances. The frozen gate also ran 61 root tests and 3,910 driver tests with four driver skips (`template/tests/test_doctor.py:994`, `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3879`). |
| T4 Contribution | N/A | The contribution artifacts are absent by design at Check. The substantive T4 audit is required at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the recorded prior-art check is sufficient for sign-off — the brief records merged-history and closed-unmerged checks by guard path, but the one-commit target has no original base object, remote refs, or closed-PR evidence to independently rule out a competing or previously rejected change (`brief.md`, Prior-art check). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to ship v11 on `release/0.60` with full-file parity — this prevents the downgrade, but activation requires Git 2.36 or newer and future repo-only config changes would need an explicit exception (`template/.secret-guard/activate.sh:68`, `tests/test_secret_guard_sync.py:41`). |

The previous implementation finding is resolved. An injected read refusal on an existing, excepted template file now fails the repository check, and the test suite also covers missing and unreadable files on both sides of the comparison (`tests/test_secret_guard_sync.py:153`, `tests/test_secret_guard_sync.py:174`). ShellCheck’s sole note on the intentionally literal hook command is present on the pre-fix template and the unchanged root script (`.secret-guard/activate.sh:63`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1139 / template-secret-guard-v11

Lenses: correctness bugs introduced by the patch, and reuse/simplification/efficiency.
Grounded on `$PDCA_TARGET` (patched `release/0.60` tree).

**Verdict: clean on both lenses. No NEEDS-HUMAN findings.**

What I checked (no findings raised):

- `template/.secret-guard/activate.sh` and `template/.pre-commit-config.yaml` are byte-identical to the root `.secret-guard/activate.sh` and `.pre-commit-config.yaml` (`cmp` on the target tree). These are verbatim copies, not re-edits, as the brief requires.
- `tests/test_secret_guard_sync.py:53-72` (`drift`) reads both files before it looks at `EXCEPTIONS`. So an exception can never cover a missing file or a read error (`OSError`, including `IsADirectoryError` and `PermissionError`). This fixes the round-1 T5 finding. `tests/test_secret_guard_sync.py:163-185` proves it at the module level and at the repository-check level. The nested `SecretGuardSync(...).run(result)` collects subTest failures into `result.failures`, so that test can fail. The test does no text decoding (it compares bytes, and `mark()` decodes only an ASCII `v\d+` match), so the brief's "decode error" fail-closed case cannot come up.
- The pair list at `tests/test_secret_guard_sync.py:36-39` is literal, with no glob, as the brief's Cases require. `exception_problems` (`:75-85`) rejects an entry that names an unlisted copy or gives a blank reason.
- The red leg works: `gate-logs/C4-verify.log` shows both pairs failing on the reverted tree. The failures name the template path, the root path and `template v10, root v11`. With the patch, 9 of 9 tests pass. I re-ran the module on the target and got `OK`.
- CI coverage (rubric: "Tests CI does not run"): the new step at `.github/workflows/render-check.yml:53-55` runs the module by name. The workflow has no `paths:` filter (`render-check.yml:10-13`), so a change to only the root guard still triggers the check. That meets the invariant that "a root change not carried to the template fails CI". The step uses plain `python -m unittest`, which is correct here: the module never skips, so the run_root_suite "all-skips is green" wrapper isn't needed.
- Reuse/simplification: `filecmp.cmp(shallow=False)` could replace the byte compare, but the test also needs the bytes for the `managed hook vN` message the brief requires, so the hand-rolled read is justified. The test follows the peer shape (`REPO = Path(__file__).resolve().parents[1]`, read-only, module docstring) from `tests/test_workflows.py`. Nothing here sits in a hot path.
- The template↔rendered-output rule doesn't apply: the two files are not `.jinja` and `copier.yml` names neither. No new `pdca.toml` key is added.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T5 Judgment — Confirm the recorded prior-art check is sufficient for sign-off — the brief records merged-history and closed-unmerged checks by guard path, but the one-commit target has no original base object, remote refs, or closed-PR evidence to independently rule out a competing or previously rejected change (`brief.md`, Prior-art check).
- [x] Validation — fitness-to-purpose — Decide whether to ship v11 on `release/0.60` with full-file parity — this prevents the downgrade, but activation requires Git 2.36 or newer and future repo-only config changes would need an explicit exception (`template/.secret-guard/activate.sh:68`, `tests/test_secret_guard_sync.py:41`).
- [x] **The Falsifiability argument rests on a gate script that does not exist in the target.** The brief says "`engine/scripts/run-verify.sh` classifies `template/.secret-guard/activate.sh` and `template/.pre-commit-config.yaml` as PROD (its `case` falls through to `*) PROD+=`)" and describes the red leg as `git apply -R --exclude=tests/*`. On `release/0.60` the only such file is `template/engine/scripts/run-verify.sh`. It is a 94-line SKELETON that has no `case`, `PROD` or `TESTS` and ends in `exit 1` (`template/engine/scripts/run-verify.sh:91-94`). The classifier the brief quotes must belong to the instance that runs the cycle, so it cannot be checked from the target. Someone should confirm against the gate that will actually run C4 that:
- [x] **The success criterion is stricter than the thread, and that is a policy choice.** The issue's "Done when" says the template files must "match the root v11 guard (or differ only where the template must, with the reason stated)". It also says the test fails "when the template's guard **version or protected-name pattern** falls behind". The brief instead requires the whole `template/.pre-commit-config.yaml` to be byte-identical to the root `.pre-commit-config.yaml` (Success criterion (1), Invariant).
- [x] **After this fix, a known gap between the guard and doctor ships unrecorded.** After the sync, rendered instances run v11, which refuses activation on `includeIf` hooksPath divergence. `pdca doctor` still uses the v10 rule:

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
- By / date: Eduard Ralph / 2026-12-11

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 3 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
