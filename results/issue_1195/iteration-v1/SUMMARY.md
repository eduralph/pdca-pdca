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
- C5 added test exercises production, not a copy: unverifiable — test file(s) add no import of the production package 'pdca_harness' — may exercise a copy, not production: template/test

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

Extract the publisher’s checkout-copy, environment-scrubbing and Git-refusal logic into an independently importable module while preserving the existing behavior and callers.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a falsifiable import boundary, all 18 names, and the behavior and caller compatibility the extraction must preserve. `brief.md:8`, `brief.md:39`. |
| C2 Reproduction (red pre-fix) | PASS | On the stashed base, Git found the confinement code in `leaves.py` and no separate module. All five tests ran and failed on the missing-module assertion. `template/tests/test_publisher_confine_boundary.py:85`, `gate-logs/C4-verify.log:16`. |
| C3 Change | PASS | All 18 moved definitions match the base line for line, the trust-boundary rationale moved verbatim, and the retained leaf and sweep callers still resolve the same objects. `template/src/pdca_harness/publisher_confine.py:9`, `template/src/pdca_harness/leaves.py:77`, `template/tests/test_publisher_confine_boundary.py:107`. |
| C4 Verification (red→green) | PASS | The same five tests produced five assertion failures with the patch stashed and passed after it was restored. The frozen verifier recorded the same outcomes. `template/tests/test_publisher_confine_boundary.py:82`, `gate-logs/C4-verify.log:82`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the regression test reject a lazy `from pdca_harness import leaves` — an in-memory insertion passed the source audit because it recorded only the package name, and a fresh import cannot observe an uncalled function. `template/tests/test_publisher_confine_boundary.py:74`, `template/tests/test_publisher_confine_boundary.py:120`. |
| T1 Structure | PASS | The confinement module can be imported independently. A fresh process loaded neither leaf orchestration nor publishing, and the moved code added no capability probe or guard. `template/src/pdca_harness/publisher_confine.py:24`, `template/tests/test_publisher_confine_boundary.py:130`. |
| T2 Shape | PASS | Local docs lint and the 76-page render and internal-link audit passed, as did the workflow’s relative-link and ADR checks. Both frozen docs logs show passing lint and render audits. `.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`. |
| T3 Runtime | PASS | All 88 focused tests passed locally, including publisher copy, environment and sweep coverage. The frozen suites report 61 root tests and 4,084 driver tests, with five driver skips. `template/tests/test_leaf_workspace_admission.py:927`, `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3879`. |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The substantive audit runs at publish. `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | NEEDS-HUMAN | Confirm the affected-path prior-art search rules out an earlier extraction — the brief records merged and closed-unmerged work for `leaves.py` and `sweep.py`, but the single-commit target cannot corroborate the history or PR search. `brief.md:75`, `template/docs/INTEGRATION.md.jinja:90`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the independently importable confinement module meets this slice of #505 §1 with the sweep migration scheduled under #1076. `template/src/pdca_harness/publisher_confine.py:1`, `brief.md:55`. |

The production-path scanner reported no static `pdca_harness` import. I reproduced that result and confirmed separately that the test’s `importlib` calls load the production module from the target source tree. The brief declares no external dependencies. `gate-logs/C5-prod-path.log:10`, `template/tests/test_publisher_confine_boundary.py:109`, `brief.md:63`.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue_1195 (leaves-publisher-confine-module)

Lenses: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Grounded on `$PDCA_TARGET` (pre-fix base `cb43aad` with the patch applied in the working tree).

**Verdict: clean on both lenses. No NEEDS-HUMAN items.**

What I checked:

- **The move is verbatim.** I extracted the removed lines of `leaves.py` and the added lines of `template/src/pdca_harness/publisher_confine.py` from `patch.diff` and diffed them. The only differences are the new module docstring, the import block (`publisher_confine.py:24-36`) and the position of `_primary_checkout` (`publisher_confine.py:90-116`, now after the constants and not before the banner). No code or message text changed, which matches the brief.
- **No dangling names.** An AST pass over `publisher_confine.py` finds no loaded name that the module leaves unbound, so nothing in the cluster still depends on a `leaves` global. The one cross-cluster call, `_publisher_copy` → `_primary_checkout` (`publisher_confine.py:324`), now resolves inside the module. `_primary_checkout` keeps its lazy `from . import publish` (`publisher_confine.py:109`), and that still matters: `publish` → `leaves` → `publisher_confine` would cycle at load.
- **`leaves` callers are unchanged.** `_bundle_targets` and its sibling (`leaves.py:1640`, `leaves.py:1667`) and `run_publish` (`leaves.py:11116`, `_publisher_drop_keys()`) resolve through the re-export at `leaves.py:76-83`. Every stdlib import in `leaves.py` (`contextlib`, `stat`, `shutil`, `tempfile`, `re`, `subprocess`, `sys`) still has other uses there, so the move leaves no dead import.
- **Monkeypatch drift.** No test patches a cluster name on `leaves`, so a re-export could not silently stop a patch from taking effect. The only `patch.object(leaves, "subprocess", …)` stubs (`tests/test_leaf_sandbox_install.py:868`, `tests/test_leaf_memory_cap.py:109`) drive `leaves._invoke`, not the moved functions. T3 is green: 4084 tests OK (`gate-logs/T3-suite.log`).
- **Banner split.** `leaves.py:11099-11104` keeps the separator and the Leaf 5 header and adds a one-line pointer to `publisher_confine`. The #931/#932 rationale appears once, at `publisher_confine.py:8-22`. Nothing is duplicated.
- **The new test can fail, and it exercises the production package.** `template/tests/test_publisher_confine_boundary.py` loads `pdca_harness.publisher_confine`, `pdca_harness.leaves` and `pdca_harness.sweep` through `importlib` inside each test, and C4 shows it red before the fix and green after. C5 returned `unverifiable` (`gate-logs/C5-prod-path.log`) because its static scan looks for an `import pdca_harness` statement and these imports are strings passed to `importlib`. The test does run against production, so this is a false alarm and does not need a human.

Optional nits (P3; no action needed this round):

- `publisher_confine.py:42`, `:44`, `:93-100` and `:315`: the moved comments and docstrings still use bare Sphinx-style references (`:func:\`run_publish\``, `:data:\`_DENIED_ENV_VARS\``, `:func:\`_plan_fallback_target\``, `:func:\`_reviewer_target\``) to names that now live in `leaves`, not in this module. Nothing breaks: T2 docs and host-CI docs pass, and the brief asks for a verbatim move. A later pass could qualify them as `leaves.…`. This is not raised as NEEDS-HUMAN.
- `test_publisher_confine_boundary.py:69-81` (`_imported_modules`) catches `import` statements only. It would miss a dynamic `importlib.import_module("pdca_harness.leaves")` inside the new module. The subprocess probe at `:128-140` does catch a load-time import of either module, so the remaining gap is only a lazy dynamic import. That is acceptable for this scope.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Make the regression test reject a lazy `from pdca_harness import leaves` — an in-memory insertion passed the source audit because it recorded only the package name, and a fresh import cannot observe an uncalled function. `template/tests/test_publisher_confine_boundary.py:74`, `template/tests/test_publisher_confine_boundary.py:120`.
- [ ] T5 Judgment — Confirm the affected-path prior-art search rules out an earlier extraction — the brief records merged and closed-unmerged work for `leaves.py` and `sweep.py`, but the single-commit target cannot corroborate the history or PR search. `brief.md:75`, `template/docs/INTEGRATION.md.jinja:90`.
- [ ] Validation — fitness-to-purpose — Decide whether the independently importable confinement module meets this slice of #505 §1 with the sweep migration scheduled under #1076. `template/src/pdca_harness/publisher_confine.py:1`, `brief.md:55`.
- [ ] C5 added test exercises production, not a copy unverifiable — test file(s) add no import of the production package 'pdca_harness' — may exercise a copy, not production: template/test
- [ ] **The success criterion conflicts with the brief's own instruction for `_publisher_copy`'s one real dependency on `leaves`.** In code, the cluster calls only one helper defined elsewhere in `leaves.py`: `_primary_checkout`. It is called at `leaves.py:11398` and defined at `leaves.py:1627`. Its other references (`_leaf_env`, `_reviewer_repo`, `_DENIED_ENV_VARS`, `run_publish`) appear only in comments and docstrings. `_primary_checkout` must stay in `leaves`, which calls it from other places (e.g. `_bundle_targets`, `leaves.py:1655`). The criterion also says the new module "names `leaves` in no import", so a lazy `from . import leaves` is ruled out too. The brief's guidance is "Mirror its existing function-level `from . import publish` (`leaves.py:1644`) rather than importing `leaves` back". That leaves two readings: (a) copy `_primary_checkout`'s body (`publish._resolve_target` → `publish._checkout_path` → `is_dir`) into the new module, or (b) move `_primary_checkout` into `publisher_confine` and have `leaves` import it. (a) creates a second, separately maintained copy of the target-resolution rule at the publish trust boundary. Its docstring says it is resolved "the way `_plan_fallback_target` resolves it", so a third copy could drift. (b) moves a function that is not in the criterion's list and falls outside the stated range `11125-11621`. That is a hidden scope widening. The brief should pick one, name it in Scope, and add `_primary_checkout` to the criterion's list if (b).
- [ ] **The line range cuts through the section banner, so it is unclear which comment block moves.** `leaves.py:11120-11139` is one banner. Lines 11121-11123 describe "Leaf 5 — Publish … Writes the two contribution artifacts", which is `run_publish` and stays. Lines 11125-11139 are the #931/#932 trust-boundary rationale. The brief's `11125` starts partway through that banner. The brief should say whether the banner is split (Leaf-5 header stays, trust-boundary text moves) or duplicated. This is a "no message change" move, and the banner is the operator-facing rationale docs/03-plan.md points at.
- [ ] **The criterion lists 9 names, but the range defines 17 top-level names.** It does not list `_PUBLISHER_DROP_NAMES`, `_PUBLISHER_DROP_PREFIXES`, `_PUBLISHER_MIN_GIT`, `_GIT_VERSION_LINE`, `_CMD_PATHEXT`, `_writable`, `_unlink_writable` or `_rmtree_writable` (`leaves.py:11147-11284`). Leaving them behind is not possible: the new module cannot import `leaves`, so the import check would fail. But the "no top-level def/assignment in `leaves`" check does not cover them either. A Do that moves them and then also re-defines one in `leaves` (e.g. `_PUBLISHER_MIN_GIT`, which `run_publish`'s message path uses indirectly) would pass the gate while two copies exist. This is cheap to fix: extend the AST assertion to every name defined in the range. I found no test that patches any of these names on `leaves` (grepped `template/tests`), so the move itself is safe for monkeypatching.
- [ ] **I could not check the tracker record or the declared dependencies.** There is no `notes.json`, no `sources/` and no `dependency-state.json` in the bundle given to this reviewer. So I could not check `Conflicts with: 1196, 1197`, "#1076 depends on this child" or the #505 §1 citation, and I could not look for a maintainer constraint or a failed earlier attempt in the thread. The brief's prior-art list (PRs 1088, 983, 975, 967, 600, 599, 598) is also unverified from here. Someone should confirm these before sign-off.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the regression test reject a lazy `from pdca_harness import leaves` — an in-memory insertion passed the source audit because it recorded only the package name, and a fresh import cannot observe an uncalled function. `template/tests/test_publisher_confine_boundary.py:74`, `template/tests/test_publisher_confine_boundary.py:120`.. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-15

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
