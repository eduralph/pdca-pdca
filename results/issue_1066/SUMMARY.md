# Result — issue 1066 / publisher-git-check-sandbox-bin-path

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: Before the publisher leaf starts, `run_publish` asks each `git` the leaf's shell would run whether it is new enough. It looks those gits up, and runs `git --version`, with `leaf_env = _leaf_env(merged, drop)` (`template/src/pdca_harness/leaves.py:10258-10259`, main `7bd3061`). The leaf itself is spawned by `_invoke` with `run_env = _with_sandbox_bin(_leaf_env(env, drop_env), profile)` (`leaves.py:840`), and for a family with `settings_scope_argv` (claude only) that function puts the trusted `SANDBOX_BIN_DIR` (`/usr/local/lib/pdca-harness/sandbox-bin`, `leaves.py:659`, #950) first on `PATH` (`leaves.py:735-750`, via `sandbox_path` `:716-732`). So on any host where `make sandbox-install` put a trusted copy there, the check runs with a different `PATH` from the leaf's. The git it vets can differ from the git the leaf runs, and the driver's no-remote copy is built with that same unprepended environment (`_publisher_gits(leaf_env, …)` / `_publisher_copy(d, cfg, leaf_env, …)`, `leaves.py:10270-10278`). The visible symptom: `template/tests/test_leaf_workspace_admission.py::PublisherLeafEnvironment::test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`:1431`) fails on unpatched main on such a host with `AssertionError: Lists differ: ['PATH'] != []` in the `family='claude', interactive=True` cell. That reds T3 in every bundle of this instance and drove #1098's Check to be skipped. Re-verified at Plan on this host: sandbox-bin installed, the module run on a clean `origin/main` snapshot gives `Ran 62 tests … FAILED (failures=1)` with exactly that cell. Hosts without the install (CI, reviewers) get no prepend and pass, which is why it looked host-dependent. codex and generic never get the prepend.
- Success criterion: With the patch applied, in `template/tests/test_leaf_workspace_admission.py`: (a) a NEW cell in `PublisherLeafEnvironment` builds a fake sandbox-bin layout (`_make_layout`) and points `leaves.SANDBOX_BIN_DIR` / `leaves.SYSTEM_BWRAP` at it. It ALSO fakes the uid-0 ownership with `_FakeOwner(<layout dir>).patch(self)`, exactly as `LaunchPath.setUp` does (`test_leaf_sandbox_install.py:906-916`), so the REAL `leaves.sandbox_bin_dir()` trust check (ownership `:704-706`, lone `bwrap`, executable, same bytes) passes on ANY host and the runner's own install, or lack of one, decides nothing. `sandbox_bin_dir` / `sandbox_path` / `_with_sandbox_bin` must NOT be stubbed: the trust path is part of what the cell exercises. Under that one layout it runs two legs, each a real publish via `_real_publish`. (a1) claude family: the `PATH` the `git --version` probe recorded equals the `PATH` the spawned leaf recorded, and the sandbox-bin dir is present in both. (a2) codex family (with the gh shim, as the existing cell's codex subTest sets it up): probe `PATH` == leaf `PATH`, and the sandbox-bin dir is ABSENT from both. (a2) is what fails a wrong fix that prepends for every family, ignoring `profile.settings_scope_argv` (`leaves.py:742`), on any host. (b) The existing `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` passes unchanged on this (sandbox-bin-installed) host. (c) The whole module passes. (d) On this host, `tests/test_render_and_run.py::RenderAndRun::test_render_then_slice` (root suite, run by T3's `engine/scripts/run-suite.sh`) no longer fails on this cell: the issue's rendered-suite red has the same cause, since the rendered `tests/` includes this module, and `sandbox_path` prepends whatever `PATH` the rendered run is given (`/usr/bin:/bin`). With the production change reverted, (a1) fails on every host, and (b) also fails on this one. (a2) is green both ways (it guards against the over-broad fix, it does not reproduce). (d) is confirmed by T3 (advisory), not by the C4 red leg.
- Repo + branch target: eduralph/pdca-harness @ main   (main only: `v0.59.1` / `release/0.59` has the test, `8d0a447`, but not #950's prepend, `5f11cf1`. There is no `_with_sandbox_bin` on `origin/release/0.59`, so the bug does not reproduce there and no backport is needed.)
- Scope (one logical fix) / out of scope: The publisher leaf's pre-spawn git vetting, and the copy-build git chosen from it, must resolve in the same environment `_invoke` will spawn the publisher with, sandbox-bin prepend included, for every publisher family. Add the host-independent test cell described in the success criterion. / out of scope: changing what `_with_sandbox_bin` / `sandbox_path` / `sandbox_bin_dir` trust or prepend; the builder, reviewer or any other leaf's environment; sandbox-bin version stamping (#1102); a test-only fix that neutralises `SANDBOX_BIN_DIR` in `PublisherLeafEnvironment` (option 1 in the issue thread). That would hide the mismatch rather than remove it, and on its own it is C4-unverifiable.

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

Review #1066, which aligns the publisher’s Git preflight and no-remote copy with the environment the publisher leaf actually starts with.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a falsifiable contract for a stable install, with a Claude reproduction and a Codex negative control that protect against fixing one family at another’s expense (brief.md:10, template/src/pdca_harness/leaves.py:840). |
| C2 Reproduction (red pre-fix) | PASS | With only the production fix stashed, the new Claude leg alone failed among 63 tests because sandbox-bin appeared only at spawn. The installed gate host also reproduced the original Claude failure (template/tests/test_leaf_workspace_admission.py:1554, gate-logs/C4-verify.log:19). |
| C3 Change | PASS | The driver vets the Git it uses for the no-remote copy. An independent trace observed one version probe and 13 real copy calls sharing the same executable and PATH per family, with the Claude-only entry intact (template/src/pdca_harness/leaves.py:10261, template/src/pdca_harness/leaves.py:10281). |
| C4 Verification (red→green) | PASS | Restoring the production fix passed all 63 tests locally. On the installed gate host, both Claude failures cleared with the fix (gate-logs/C4-verify.log:10, gate-logs/C4-verify.log:40, gate-logs/C4-verify.log:88). |
| C5 Causal adequacy | PASS | Matching the spawn’s environment composition removes the mismatch without a new runtime guard. The fixture exercises the real trust check, and forcing the prepend for all families independently failed the Codex leg (template/src/pdca_harness/leaves.py:840, template/tests/test_leaf_workspace_admission.py:1536, template/tests/test_leaf_workspace_admission.py:1557). |
| T1 Structure | PASS | The fix stays in command-mode publishing and keeps the old-Git refusal ahead of copy creation and spawn, with no change to the STOP boundary or sandbox trust policy (template/src/pdca_harness/leaves.py:10262, template/src/pdca_harness/leaves.py:10287). |
| T2 Shape | PASS | The patch has no whitespace errors, and independent docs lint, site rendering, link checks and ADR indexing passed. The frozen lint and site checks also passed (gate-logs/T2-docs.log:10, gate-logs/host-ci-docs.log:10). |
| T3 Runtime | PASS | Frozen T3 passed the rendered-instance test, all 52 root tests and the 3,779-test driver suite with four skips. All 63 publisher-module tests also passed in my rendered instance. The full local render rerun failed only on the host caveat below (gate-logs/T3-suite.log:39, gate-logs/T3-suite.log:83, gate-logs/T3-suite.log:3863). |
| T4 Contribution | N/A | The contribution texts are absent by design during Check. The contribution gate reruns the substantive audit at publish (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Confirm no competing publisher fix on the affected paths and that #1089 and #918 can stay in the same wave — Plan records path-based prior-art results and disjoint hunks, but the one-commit, no-remote review copy cannot corroborate merged or rejected work or the wave fold (brief.md:16, brief.md:34). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether parity on a stable install is sufficient for #1066 — a concurrent sandbox install or bubblewrap upgrade can still make the preflight and spawn see different PATHs (template/src/pdca_harness/leaves.py:10258, template/src/pdca_harness/leaves.py:840). |

Reviewer-host caveat. The full local rendered run reached all 3,779 tests and failed only the optional real-bubblewrap case. The installed directory and executable here are owned by uid 65534, so the existing uid-0 trust check refused them. The case failed identically with the production change stashed, which isolates it from this patch (template/tests/test_leaf_sandbox_install.py:1299, template/src/pdca_harness/leaves.py:673).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1066 (publisher-git-check-sandbox-bin-path)

**Result: no findings on either lens. The diff is clean, and there are no NEEDS-HUMAN items.**

## Correctness

- `template/src/pdca_harness/leaves.py:10261`: the check's environment is now `_with_sandbox_bin(_leaf_env(merged, drop), profile)`. This is the same composition as `_invoke`'s spawn at `leaves.py:840`.
  - The `profile` is the one `_invoke` will resolve: it comes from `families.resolve(cfg.publisher.family, cfg.families)` at `:10233`. `_invoke` is called at `:10286` with no explicit `profile=`, so it re-resolves the same way at `:823`.
  - `merged` is never None, because it always carries the scrub keys. So `_with_sandbox_bin` gets a dict and hands one back. A `drop` that removes `PATH` returns the environment unchanged, as on the spawn side (`:745-747`).
  - The same `leaf_env` also feeds `_publisher_gits` (`:10272`) and `_publisher_copy` (`:10281`). This means the copy-build git follows the fix with no further edits.
- The comment at `leaves.py:10255-10260` names the residual: `sandbox_bin_dir()` is read twice, once at the check and once at the spawn. It does not claim that gap is closed, which is what the brief asks.
- `template/tests/test_leaf_workspace_admission.py:1525-1558`: the new cell fakes only the uid-0 owner (`_FakeSandboxOwner`, `:904`). It does not stub `sandbox_bin_dir`, `sandbox_path` or `_with_sandbox_bin`, so the real trust check decides. Specifically:
  - `os.path.islink` goes through `lstat`, which is not patched, and is correctly False for the real files.
  - The sandbox-bin check at `:1555` tests whether the directory is an entry of the split PATH list, not a substring of the PATH string.
  - The codex leg (a2) catches a fix that prepends sandbox-bin for every family.
  - The C4 log shows the cell failing with the fix reverted (`FAILED (failures=2)`: the new claude leg plus the existing cell on this host) and passing with it. T3 passes in both the root and driver suites.

## Reuse / simplification

- `test_leaf_workspace_admission.py:889-924`: `_make_sandbox_layout` and `_FakeSandboxOwner` copy `_make_layout` and `_FakeOwner` from `test_leaf_sandbox_install.py:891`/`:116`. I am not raising this as a finding, for two reasons. The brief explicitly allows copying ("Import them from that module or copy them into this one; either is fine"). And `tests/` is not an importable package.
- The new cell repeats the setup of `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`:1469`): the fake git, the `asked` record and the single-call assertion. The repetition is small, and the brief wants this kept as a separate cell. Nothing to change.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T5 Judgment — Confirm no competing publisher fix on the affected paths and that #1089 and #918 can stay in the same wave — Plan records path-based prior-art results and disjoint hunks, but the one-commit, no-remote review copy cannot corroborate merged or rejected work or the wave fold (brief.md:16, brief.md:34).
- [x] Validation — fitness-to-purpose — Decide whether parity on a stable install is sufficient for #1066 — a concurrent sandbox install or bubblewrap upgrade can still make the preflight and spawn see different PATHs (template/src/pdca_harness/leaves.py:10258, template/src/pdca_harness/leaves.py:840).
- [x] **The "fail-closed" rule promises more than the planned fix delivers.** The brief says (Cases): "the environment the check and the copy build use is byte-for-byte the environment handed to the spawn. If the two cannot be made equal, the leaf is not started." But the Citations slice tells Do to *mirror* `_invoke`, calling `_with_sandbox_bin(...)` again in `run_publish`. Then `sandbox_bin_dir()` (`leaves.py:688-713`, which runs ownership, listdir and byte-compare checks on the filesystem at call time) is evaluated twice: once for the check and once inside `_invoke` at `:840`. Nothing makes the two equal by construction, and nothing refuses when they differ, for example when `make sandbox-install` or a bubblewrap upgrade lands between them. Either drop or soften the "byte-for-byte / leaf is not started" sentence, or make the slice deliver it. One way: pass the already-prepended environment through. `sandbox_path` is idempotent, because it strips `d` and reinserts it (`:726-731`). Otherwise Check cannot hold the patch to a rule that no gate tests.
- [x] **The family rule is checked host-independently only for claude.** Criterion (a) fakes a trusted layout for a claude publish only. A wrong fix that prepends sandbox-bin for every family's check, ignoring `profile.settings_scope_argv` (`leaves.py:742`), still passes (a). On any host without the install it also passes (b) and (c): there `sandbox_bin_dir()` is None, so the codex and generic subTests of `:1439` cannot see the difference. Only the C4 host would catch it. To make the "codex / generic: never prepended" case fail on every host, add a codex (or generic) leg under the same fake trusted layout. Its assertion: probe PATH == leaf PATH, and the sandbox-bin dir is absent from both.
- [x] **The success criterion leaves out a symptom the thread names.** The issue body says: "Through the rendered suite it also reds `test_render_then_slice`." The brief's criterion stops at the module ("(c) The whole module passes"), and its Defect and Falsifiability only talk about T3 through this module. If the rendered-suite red has the same cause, add "and `test_render_then_slice` passes on this host" to the criterion, so Check confirms the T3 red is fully cleared. That clearing is the brief's main payoff ("clears the T3 red every other bundle's review spends a §6 row on"). If it has a different cause, say so and leave it out of scope.
- [x] **(Minor) The "fake trusted layout" needs a fake owner too, and the brief only implies it.** The criterion says to point `SANDBOX_BIN_DIR` / `SYSTEM_BWRAP` at a fake layout. But `sandbox_bin_dir()` also requires the directory and its `bwrap` to be owned by uid 0 (`leaves.py:704-706`). The prior art only works because it also patches `_FakeOwner(self.bin)` (`template/tests/test_leaf_sandbox_install.py:914-915`). The Citations line names `_FakeOwner`, but criterion (a) itself does not. If Do misses it, the cell fails on every host whether or not the fix is applied, or Do weakens it. Spell out in (a) that the trust check must pass through ownership faking, not through stubbing `sandbox_bin_dir`. A stub would also leave the real trust path unexercised.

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
- By / date: Eduard Ralph / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
