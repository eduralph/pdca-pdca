# Result — issue 1195 / leaves-publisher-confine-module

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: the publisher leaf's copy and env-scrubbing code (`leaves.py:11125-11621` on
  `origin/main`) lives inside the 11.8k-line `leaves.py`. It is the trust boundary of
  publish (#931/#932): no forge or git credential and no checkout with an `origin`. Yet it
  can't be reviewed or imported without the whole leaf module. `sweep.py:45` imports all of
  `leaves` only to read `PUBLISH_COPY_INFIX`/`PUBLISH_COPY_MARKER` and call
  `_remove_publisher_copy` (`sweep.py:120,133,334`).
- Success criterion: `pdca_harness.publisher_confine` exists and DEFINES every
  top-level name of the cluster, which is all 17 defined at `leaves.py:11147-11621`:
  - `_PUBLISHER_DROP_NAMES`, `_PUBLISHER_DROP_PREFIXES`, `_PUBLISHER_MIN_GIT`,
    `_GIT_VERSION_LINE`, `_CMD_PATHEXT`, `PUBLISH_COPY_INFIX`, `PUBLISH_COPY_MARKER`;
  - `_publisher_drop_keys`, `_publisher_scrub_env`, `_writable`, `_unlink_writable`,
    `_rmtree_writable`, `_remove_publisher_copy`, `_discard_publisher_copy`,
    `_publisher_copy`, `_publisher_gits`, `_publisher_git_refusal`;
  - plus `_primary_checkout`, moved from `leaves.py:1627` (see Scope).

  `leaves.py`'s AST has no top-level `def`/assignment of ANY of these 18 names; `leaves`
  only imports them. The test asserts the full list, so no second copy can survive. A fresh
  interpreter that imports `pdca_harness.publisher_confine` has neither
  `pdca_harness.leaves` nor `pdca_harness.publish` in `sys.modules`, and the module source
  names `leaves` in no import. Every `leaves.<name>` the existing tests and `sweep.py` use
  still resolves. Both target suites pass with no existing test file modified.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: move the publisher copy / env-scrub / git-refusal cluster
  (`leaves.py:11140-11621`, the `PUBLISH_COPY_*` comment block included) into
  `template/src/pdca_harness/publisher_confine.py`, with no behaviour or message change.
  - **Banner (`leaves.py:11120-11139`) is split, not duplicated.** The separator and the
    "Leaf 5 — Publish … the deterministic `publish` module does the git/draft-PR" header
    (11120-11123) stay in `leaves`, above `run_publish`. The #931/#932 trust-boundary
    rationale (11125-11139) moves verbatim to the head of `publisher_confine.py`. `leaves`
    keeps a one-line pointer to it in its place.
  - **`_primary_checkout` moves with the cluster.** It is the cluster's only dependency
    on the rest of `leaves`: `_publisher_copy` calls it at 11398. Move it from
    `leaves.py:1627-1650` into `publisher_confine.py` as-is, keeping its function-level
    `from . import publish  # lazy: …` (1644). `leaves` imports it back, so its other
    callers (`_bundle_targets` 1660, 1687) are unchanged. The target-resolution rule then
    keeps ONE copy. Do NOT copy its body into the new module. The section comment above
    it (`leaves.py:1592-1626`, which documents `_plan_grant` and its siblings) stays in `leaves`.

  / out of scope: `run_publish`, `_publish_prompt` and `_stub_publish` (leaf logic, they
  stay); `sweep.py` (#1076 repoints it); `integrate.py`; any change to what the publisher
  is denied.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — 1 added driver-suite test(s) import the production package 'pdca_harness'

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

Extract the publisher leaf’s checkout copy, environment scrubbing, and Git checks into an independently importable module while preserving the publish contract.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The 18 named exports, the fresh-import boundary, and existing caller compatibility give the extraction measurable acceptance criteria (`brief.md:8`, `template/tests/test_publisher_confine_boundary.py:48`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, all seven tests executed and failed by assertion. The `leaves` ownership check found all 18 original bindings (`template/tests/test_publisher_confine_boundary.py:193`, `gate-logs/C4-verify.log:54`). |
| C3 Change | PASS | All 18 moved definitions and the remaining `leaves` function bodies match the base source. The operator guide points to the new location of the environment rules (`template/src/pdca_harness/leaves.py:11110`, `docs/03-plan.md:509`). |
| C4 Verification (red→green) | PASS | Restoring the patch changed seven assertion failures to seven passes on the same tests, matching the frozen verification (`template/tests/test_publisher_confine_boundary.py:180`, `gate-logs/C4-verify.log:127`). |
| C5 Causal adequacy | PASS | The standalone import removes the load-time coupling. Reintroducing the prior lazy `leaves` import failed the source test, and all seven tests stayed green with `sweep.leaves` absent (`template/tests/test_publisher_confine_boundary.py:204`, `template/tests/test_publisher_confine_boundary.py:219`, `template/tests/test_publisher_confine_boundary.py:257`). |
| T1 Structure | PASS | Existing package discovery includes the new module. The 18 compatibility exports resolve to its objects, including the three used by `sweep` (`template/pyproject.toml.jinja:19`, `template/src/pdca_harness/leaves.py:79`, `template/src/pdca_harness/sweep.py:120`). |
| T2 Shape | PASS | The operator-guide correction passed local docs lint, the 76-page render, and link checks, agreeing with both frozen docs gates (`docs/03-plan.md:509`, `gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | The frozen run passed 61 root tests and the 4,086-test driver suite with five skips. Both local suite reruns hit the same installed-bwrap failure, which reproduced on the base as well as the patch (`gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3891`, `template/tests/test_leaf_sandbox_install.py:1293`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The substantive audit re-runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | PASS | Merged history and changed-file lists for all 14 closed-unmerged PRs showed no equivalent extraction. The patch addresses one scoped part of #505, with `sweep`’s existing callers still supported (`brief.md:75`, `template/docs/fork-discipline.md.jinja:133`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm this module is the right boundary for auditing publisher confinement under #505 §1 — that boundary determines where maintainers review future changes to the publisher’s checkout and environment (`template/src/pdca_harness/publisher_confine.py:4`). |

The snapshot matched `main` at `3192c4459d3a`. The changed-path check confirmed #932 introduced the copy code and found seven closed-unmerged PRs touching the reviewed paths, including the `sweep` caller. None introduced this extraction.

The snapshot has no release tags, so the local update-compatibility check recorded zero executed tests. The frozen T3 log shows all five update cases passing (`tests/test_update_compat.py:243`, `gate-logs/T3-suite.log:77`). The optional local bwrap test failed at the host installation trust check on both trees. The rendered-suite child replaced its environment and used system temp for its own fixtures (`template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_render_and_run.py:79`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue 1195 (leaves-publisher-confine-module)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Lines are cited on the patched target at `$PDCA_TARGET`.

**Verdict: clean on both lenses. No NEEDS-HUMAN items.**

What I checked:

- **The move is verbatim.** I compared every line the patch removes from `leaves.py` with the lines it adds in `template/src/pdca_harness/publisher_confine.py`. The only differences are:
  - the new module docstring and stdlib imports (`publisher_confine.py:1-24`);
  - two separator rules around the moved #931/#932 rationale (`publisher_confine.py:27,42`);
  - a three-line lead-in comment above `_primary_checkout` (`publisher_confine.py:525-527`), which correctly names its other callers `_bundle_targets` and `_known_targets` (`leaves.py:1643,1670`).

  Behaviour and messages are unchanged, including the `leaves:` prefixes at `publisher_confine.py:236,423`. There is still only one copy of `_primary_checkout`.
- **No unresolved globals.** I ran an AST pass over the new module. Every name it loads is bound locally, comes from the stdlib or `.config`, or comes from the lazy `publish` import (`publisher_confine.py:304,545`). The banner split is done as the brief asks: the header stays in `leaves.py:11103-11109`, and a one-line pointer replaces the rationale.
- **Patches still reach the moved code.** No test patches a cluster name on `leaves`, either with `patch.object` or with a `"pdca_harness.leaves.<name>"` string. If one did, it would no longer reach calls made inside the cluster. The existing patches on `leaves.subprocess`, `leaves.shutil`, `leaves.tempfile` and `leaves.os` change attributes of shared stdlib module objects, so they still reach the moved functions. For example, `tests/test_driver_slice.py:2160` patches `leaves.tempfile.TemporaryDirectory`. T3 ran 4086 tests: OK.
- **Re-exports in `leaves.py:76-86`.** `leaves` imports eight of the names only so that `leaves.<name>` still resolves. One example is `_rmtree_writable`, whose only occurrence in `leaves.py` is the import. No lint workflow in `.github/workflows/` would flag these as unused imports, and the comment at `leaves.py:76-78` explains why they are there. This is not a defect.
- **The test can fail.** The C4 log shows 7/7 tests failing before the fix and passing after it. Each test loads the module with `importlib`, so before the fix the run fails on assertions, not on an import error. The audit at `template/tests/test_publisher_confine_boundary.py:113-146` errs towards false positives: a bare `leaves` name or a string that is exactly a module name counts as reaching `leaves`. Lines 224-240 prove the audit can catch an added import in every function body and at module level. The subprocess probe at 257-272 checks that the fresh interpreter loaded this copy of the module (268), so another installed copy cannot mask a failure.
- **Not a finding (stale cross-references).** The moved comments still use Sphinx-style references to `leaves` symbols that the new module does not bind: `:data:_DENIED_ENV_VARS` and `:func:run_publish` (`publisher_confine.py:47,49,292`), and `:func:_plan_fallback_target` and `:func:_reviewer_target` (531-538). The brief requires the text to move verbatim, and nothing renders these references, so I'm noting it here only.
- **Out of scope (not a finding).** `sweep.py:120,133,334` still reads these names through `leaves`. Repointing it is left to #1076 under the brief.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] Validation — fitness-to-purpose — Confirm this module is the right boundary for auditing publisher confinement under #505 §1 — that boundary determines where maintainers review future changes to the publisher’s checkout and environment (`template/src/pdca_harness/publisher_confine.py:4`).
- [x] **The success criterion conflicts with the brief's own instruction for `_publisher_copy`'s one real dependency on `leaves`.** In code, the cluster calls only one helper defined elsewhere in `leaves.py`: `_primary_checkout`. It is called at `leaves.py:11398` and defined at `leaves.py:1627`. Its other references (`_leaf_env`, `_reviewer_repo`, `_DENIED_ENV_VARS`, `run_publish`) appear only in comments and docstrings. `_primary_checkout` must stay in `leaves`, which calls it from other places (e.g. `_bundle_targets`, `leaves.py:1655`). The criterion also says the new module "names `leaves` in no import", so a lazy `from . import leaves` is ruled out too. The brief's guidance is "Mirror its existing function-level `from . import publish` (`leaves.py:1644`) rather than importing `leaves` back". That leaves two readings: (a) copy `_primary_checkout`'s body (`publish._resolve_target` → `publish._checkout_path` → `is_dir`) into the new module, or (b) move `_primary_checkout` into `publisher_confine` and have `leaves` import it. (a) creates a second, separately maintained copy of the target-resolution rule at the publish trust boundary. Its docstring says it is resolved "the way `_plan_fallback_target` resolves it", so a third copy could drift. (b) moves a function that is not in the criterion's list and falls outside the stated range `11125-11621`. That is a hidden scope widening. The brief should pick one, name it in Scope, and add `_primary_checkout` to the criterion's list if (b).
- [x] **The line range cuts through the section banner, so it is unclear which comment block moves.** `leaves.py:11120-11139` is one banner. Lines 11121-11123 describe "Leaf 5 — Publish … Writes the two contribution artifacts", which is `run_publish` and stays. Lines 11125-11139 are the #931/#932 trust-boundary rationale. The brief's `11125` starts partway through that banner. The brief should say whether the banner is split (Leaf-5 header stays, trust-boundary text moves) or duplicated. This is a "no message change" move, and the banner is the operator-facing rationale docs/03-plan.md points at.
- [x] **The criterion lists 9 names, but the range defines 17 top-level names.** It does not list `_PUBLISHER_DROP_NAMES`, `_PUBLISHER_DROP_PREFIXES`, `_PUBLISHER_MIN_GIT`, `_GIT_VERSION_LINE`, `_CMD_PATHEXT`, `_writable`, `_unlink_writable` or `_rmtree_writable` (`leaves.py:11147-11284`). Leaving them behind is not possible: the new module cannot import `leaves`, so the import check would fail. But the "no top-level def/assignment in `leaves`" check does not cover them either. A Do that moves them and then also re-defines one in `leaves` (e.g. `_PUBLISHER_MIN_GIT`, which `run_publish`'s message path uses indirectly) would pass the gate while two copies exist. This is cheap to fix: extend the AST assertion to every name defined in the range. I found no test that patches any of these names on `leaves` (grepped `template/tests`), so the move itself is safe for monkeypatching.
- [x] **I could not check the tracker record or the declared dependencies.** There is no `notes.json`, no `sources/` and no `dependency-state.json` in the bundle given to this reviewer. So I could not check `Conflicts with: 1196, 1197`, "#1076 depends on this child" or the #505 §1 citation, and I could not look for a maintainer constraint or a failed earlier attempt in the thread. The brief's prior-art list (PRs 1088, 983, 975, 967, 600, 599, 598) is also unverified from here. Someone should confirm these before sign-off.
- [x] T5 Judgment — Confirm the affected-path prior-art search rules out an earlier extraction — the brief records merged and closed-unmerged work for `leaves.py` and `sweep.py`, but the single-commit target cannot corroborate the history or PR search. `brief.md:75`, `template/docs/INTEGRATION.md.jinja:90`.
- [x] T5 Judgment — Confirm the merged and closed/rejected prior-art search covers the affected paths before signing off. The brief records searches for `leaves.py` and `sweep.py`, but the supplied checkout has one synthetic base commit and no remote, so the claimed #932 history and closed PRs could not be independently confirmed (`brief.md:75`).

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
- By / date: Eduard Ralph / 2026-12-15

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- #505 §1: break the run-time cycle publisher_confine → publish → leaves — move `publish._resolve_target`/`_checkout_path` to a low-level module (also gives `_primary_checkout` a proper home) (issue_1195, P2)
- #505: replace the per-child hand-rolled "never reaches leaves" AST audits (1195/1196/1197) with one shared import-graph check (issue_1195, P3)
