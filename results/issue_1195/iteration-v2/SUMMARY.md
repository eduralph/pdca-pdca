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

Extract the publisher’s checkout-copy, environment-scrubbing and Git-refusal code into an independently importable module while preserving the existing behavior and callers.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a falsifiable boundary for all 18 names, a fresh-interpreter import check, and compatibility for existing callers (`brief.md:8`, `brief.md:39`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, six tests asserted that the standalone module was absent and the seventh found all 18 definitions still in `leaves.py` (`template/tests/test_publisher_confine_boundary.py:179`, `template/tests/test_publisher_confine_boundary.py:194`). |
| C3 Change | PASS | All 18 moved definitions and the trust-boundary rationale match the base, and the publish and workspace-admission entry points retain their behavior (`template/src/pdca_harness/publisher_confine.py:28`, `template/src/pdca_harness/leaves.py:79`, `template/src/pdca_harness/leaves.py:11110`). |
| C4 Verification (red→green) | PASS | The same seven tests failed by assertion on the stashed base and passed after the patch was restored. The frozen gate recorded the same results (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:124`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep the compatibility test focused on the 18 `leaves` exports so #1076 can switch `sweep.py` to direct imports. Repointing its three references in memory produced three `AttributeError`s because the test requires `sweep.leaves` (`template/tests/test_publisher_confine_boundary.py:212`, `template/src/pdca_harness/sweep.py:45`, `brief.md:55`). |
| T1 Structure | PASS | The extracted code has one definition per name, keeps the publish banner with its entry point, and loads without importing `leaves` or `publish` in a fresh interpreter (`template/src/pdca_harness/leaves.py:11103`, `template/tests/test_publisher_confine_boundary.py:182`, `template/tests/test_publisher_confine_boundary.py:258`). |
| T2 Shape | PASS | The updated docs point to the owner of the scrub policy. Local lint, site rendering, 720 relative-link checks and the ADR index passed, consistent with the lint and render evidence in both frozen docs logs (`docs/03-plan.md:509`, `gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:11`). |
| T3 Runtime | PASS | All 157 affected tests and all seven boundary tests in a fresh Copier render passed locally. The frozen log records 61 root tests including release-update cases and 4,086 driver tests with five skips. The supplied snapshot has no release tags for a local update rerun (`gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3878`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate deferred the audit to its required publish rerun (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the merged and closed/rejected prior-art search covers the affected paths before signing off. The brief records searches for `leaves.py` and `sweep.py`, but the supplied checkout has one synthetic base commit and no remote, so the claimed #932 history and closed PRs could not be independently confirmed (`brief.md:75`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether an independently importable, behavior-preserving publisher boundary meets this slice of #505’s reviewability goal, with the sweep dependency change assigned to #1076 (`template/src/pdca_harness/publisher_confine.py:4`, `template/src/pdca_harness/sweep.py:45`, `brief.md:35`). |

The production-path scanner recognized the added test’s production import. An in-memory check also confirmed that the source audit now catches the prior round’s lazy `from pdca_harness import leaves` case (`gate-logs/C5-prod-path.log:10`, `template/tests/test_publisher_confine_boundary.py:124`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — #1195 leaves-publisher-confine-module

Lenses: bugs the patch introduces, and reuse, simplification and efficiency. Every citation is against the patched tree at `$PDCA_TARGET`.

## Verdict: clean on both lenses. No NEEDS-HUMAN items.

What I checked:

- **The move is verbatim.** I diffed the `-` lines of both `leaves.py` hunks against the `+` lines of `publisher_confine.py`. The only differences are the new module docstring and imports (`template/src/pdca_harness/publisher_confine.py:1-24`), the two `# ---` separators around the #931/#932 banner (`:27`, `:42`), and the 3-line lead-in comment above `_primary_checkout` (`:525-527`). Every function body, constant and message is byte-identical, so the patch changes no behaviour or message, as the brief requires.
- **No undefined names in the new module.** An AST pass over `publisher_confine.py` finds no load of a name it does not bind or import. The cluster's only dependency on the rest of `leaves` was `_primary_checkout`, and it moved too. The two `publish` imports are both lazy, inside functions (`publisher_confine.py:304`, `:545`), so the module docstring's "imported only inside the two functions that call it" is accurate.
- **One copy of the target-resolution rule.** `leaves` imports `_primary_checkout` back (`template/src/pdca_harness/leaves.py:82`), and its two callers are unchanged (`leaves.py:1643`, `:1670`). `sweep.py:120,133,334` still resolve through `leaves.` via the re-import block (`leaves.py:76-86`).
- **No monkeypatch is silently bypassed.** The tests that patch `leaves.subprocess` (`template/tests/test_leaf_memory_cap.py:109`, `template/tests/test_leaf_sandbox_install.py:868`) cover `_invoke` only, not the moved code. `template/tests/test_evidence_provenance.py:447` patches `leaves.shutil.rmtree`, which is an attribute of the shared `shutil` module, so it still reaches `_rmtree_writable`. No test patches a cluster name on `leaves`.
- **Banner split as scoped.** The Leaf 5 header stays above `run_publish`, with a one-line pointer to the moved rationale (`leaves.py:11105-11110`). The #494 admission comment stays in `leaves` above `_bundle_targets` (`leaves.py:1602-1637`). The docs pointer is updated (`docs/03-plan.md:508`).
- **The test can fail.** In C4, all 7 tests fail on assertions on the base (`gate-logs/C4-verify.log`), not on an import error. The audit's self-check (`template/tests/test_publisher_confine_boundary.py:215-236`) inserts each way of reaching `leaves` into every function body and at module level, and asserts that the audit reports it. This closes the lazy-`from pdca_harness import leaves` gap that iteration 1 was sent back for.

Non-blocking nits, for information only:

- Some cross-references in the moved comments now point into another module: `:data:\`_DENIED_ENV_VARS\`` and `:func:\`run_publish\`` (`publisher_confine.py:47`, `:49`, `:292`), and `_plan_fallback_target` / `_reviewer_target` in `_primary_checkout`'s docstring (`:531-536`). All of these live in `leaves`. They are unqualified because the brief requires a verbatim move. A `leaves.` qualifier could be added in a later pass; there is no functional effect.
- Efficiency: `test_the_audit_catches_a_leaves_import_in_every_function` (`template/tests/test_publisher_confine_boundary.py:215`) re-parses the whole module once for each pair of snippet (16) and insertion site. That is a few hundred `ast.parse` calls on a 553-line file. It is acceptable for an offline suite (T3 green), and it is the cost of the "a test must be able to fail" property, so I am not filing it.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Keep the compatibility test focused on the 18 `leaves` exports so #1076 can switch `sweep.py` to direct imports. Repointing its three references in memory produced three `AttributeError`s because the test requires `sweep.leaves` (`template/tests/test_publisher_confine_boundary.py:212`, `template/src/pdca_harness/sweep.py:45`, `brief.md:55`).
- [ ] T5 Judgment — Confirm the merged and closed/rejected prior-art search covers the affected paths before signing off. The brief records searches for `leaves.py` and `sweep.py`, but the supplied checkout has one synthetic base commit and no remote, so the claimed #932 history and closed PRs could not be independently confirmed (`brief.md:75`).
- [ ] Validation — fitness-to-purpose — Decide whether an independently importable, behavior-preserving publisher boundary meets this slice of #505’s reviewability goal, with the sweep dependency change assigned to #1076 (`template/src/pdca_harness/publisher_confine.py:4`, `template/src/pdca_harness/sweep.py:45`, `brief.md:35`).
- [ ] **The success criterion conflicts with the brief's own instruction for `_publisher_copy`'s one real dependency on `leaves`.** In code, the cluster calls only one helper defined elsewhere in `leaves.py`: `_primary_checkout`. It is called at `leaves.py:11398` and defined at `leaves.py:1627`. Its other references (`_leaf_env`, `_reviewer_repo`, `_DENIED_ENV_VARS`, `run_publish`) appear only in comments and docstrings. `_primary_checkout` must stay in `leaves`, which calls it from other places (e.g. `_bundle_targets`, `leaves.py:1655`). The criterion also says the new module "names `leaves` in no import", so a lazy `from . import leaves` is ruled out too. The brief's guidance is "Mirror its existing function-level `from . import publish` (`leaves.py:1644`) rather than importing `leaves` back". That leaves two readings: (a) copy `_primary_checkout`'s body (`publish._resolve_target` → `publish._checkout_path` → `is_dir`) into the new module, or (b) move `_primary_checkout` into `publisher_confine` and have `leaves` import it. (a) creates a second, separately maintained copy of the target-resolution rule at the publish trust boundary. Its docstring says it is resolved "the way `_plan_fallback_target` resolves it", so a third copy could drift. (b) moves a function that is not in the criterion's list and falls outside the stated range `11125-11621`. That is a hidden scope widening. The brief should pick one, name it in Scope, and add `_primary_checkout` to the criterion's list if (b).
- [ ] **The line range cuts through the section banner, so it is unclear which comment block moves.** `leaves.py:11120-11139` is one banner. Lines 11121-11123 describe "Leaf 5 — Publish … Writes the two contribution artifacts", which is `run_publish` and stays. Lines 11125-11139 are the #931/#932 trust-boundary rationale. The brief's `11125` starts partway through that banner. The brief should say whether the banner is split (Leaf-5 header stays, trust-boundary text moves) or duplicated. This is a "no message change" move, and the banner is the operator-facing rationale docs/03-plan.md points at.
- [ ] **The criterion lists 9 names, but the range defines 17 top-level names.** It does not list `_PUBLISHER_DROP_NAMES`, `_PUBLISHER_DROP_PREFIXES`, `_PUBLISHER_MIN_GIT`, `_GIT_VERSION_LINE`, `_CMD_PATHEXT`, `_writable`, `_unlink_writable` or `_rmtree_writable` (`leaves.py:11147-11284`). Leaving them behind is not possible: the new module cannot import `leaves`, so the import check would fail. But the "no top-level def/assignment in `leaves`" check does not cover them either. A Do that moves them and then also re-defines one in `leaves` (e.g. `_PUBLISHER_MIN_GIT`, which `run_publish`'s message path uses indirectly) would pass the gate while two copies exist. This is cheap to fix: extend the AST assertion to every name defined in the range. I found no test that patches any of these names on `leaves` (grepped `template/tests`), so the move itself is safe for monkeypatching.
- [ ] **I could not check the tracker record or the declared dependencies.** There is no `notes.json`, no `sources/` and no `dependency-state.json` in the bundle given to this reviewer. So I could not check `Conflicts with: 1196, 1197`, "#1076 depends on this child" or the #505 §1 citation, and I could not look for a maintainer constraint or a failed earlier attempt in the thread. The brief's prior-art list (PRs 1088, 983, 975, 967, 600, 599, 598) is also unverified from here. Someone should confirm these before sign-off.
- [ ] T5 Judgment — Confirm the affected-path prior-art search rules out an earlier extraction — the brief records merged and closed-unmerged work for `leaves.py` and `sweep.py`, but the single-commit target cannot corroborate the history or PR search. `brief.md:75`, `template/docs/INTEGRATION.md.jinja:90`.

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Keep the compatibility test focused on the 18 `leaves` exports so #1076 can switch `sweep.py` to direct imports. Repointing its three references in memory produced three `AttributeError`s because the test requires `sweep.leaves` (`template/tests/test_publisher_confine_boundary.py:212`, `template/src/pdca_harness/sweep.py:45`, `brief.md:55`).. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-15

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
