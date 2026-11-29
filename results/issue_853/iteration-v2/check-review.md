Review issue #853: remove the publisher leaf’s default host credentials and push-capable checkout, and widen the shared STOP guard.

Repository citations resolve under `$PDCA_TARGET` (`target/`); brief and evidence citations resolve in the review cwd. This review is advisory.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Both legs have falsifiable spawn, checkout and command-verdict criteria, with the reduced threat grade stated explicitly (brief.md:10; brief.md:11). |
| C2 Reproduction (red pre-fix) | PASS | Stashing the five production files while retaining regression tests reproduced token leakage and allowed forbidden commands: 60 tests, 290 failures and two errors (review-red.log:2790; template/tests/test_leaf_workspace_admission.py:578). |
| C3 Change | PASS | The patch supplies the specified spawn/copy and shared-guard changes; grounding uses the same base-selection function as deterministic publishing (template/src/pdca_harness/leaves.py:4747; template/src/pdca_harness/publish.py:752). |
| C4 Verification (red→green) | PASS | After restoring the stash, the same regressions plus existing publish tests passed: 127 tests; this confirms the asserted cases, while the additional C5 counterexample remains uncovered (review-restored-green.log:55; gate-logs/C4-verify.log:2819). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Repair config-section renaming and cover it through both protocols — renaming an innocuous section into remote.origin bypasses the guard and actually creates main (template/.claude/hooks/builder_guard.py:717; review-config-rename.log:12; review-config-rename.log:22). |
| T1 Structure | PASS | Hook and shims retain one rule owner, and publisher grounding shares publish’s base resolver rather than maintaining competing base-selection rules (template/src/pdca_harness/guard.py:41; template/src/pdca_harness/publish.py:752). |
| T2 Shape | PASS | Independently rerun docs lint, site/link audit, checker tests, relative-link scan and ADR scan all passed; git diff --check was clean (gate-logs/T2-docs.log:10; gate-logs/host-ci-docs.log:10). |
| T3 Runtime | PASS | Independent driver run passed 2,983 tests with two skips; real gh and netrc checks executed successfully; frozen root-suite evidence records 52 passing render/update tests (review-driver-suite.log:1975; review-real-dependencies.log:1; gate-logs/T3-suite.log:83). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check; the substantive audit is owed to the required publish rerun (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Confirm keeping both independent legs in one slice and accept the documented prior-art assessment — the brief leaves the split to a human, and this flattened target cannot corroborate merged or closed/rejected history (brief.md:17; brief.md:40). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Accept the reduced default-reach threat grade and its credential-name/model-auth exemptions, or require publisher sandboxing first — readable HOME remains, and the vendor-sandbox follow-up after #855 is undelivered (brief.md:11; template/src/pdca_harness/leaves.py:4635; template/src/pdca_harness/families.py:112). |

The implementation finding is in `_git_config_reason`: section renaming is treated like a key write, and only the first positional argument’s section is checked. For `--rename-section staging remote.origin`, that is `staging`, although the destination section changes push behavior. The modern `config rename-section` spelling has the same destination-check omission (template/.claude/hooks/builder_guard.py:710; template/.claude/hooks/builder_guard.py:717).

I exercised this sequence against separate local bare remotes through the actual JSON hook and the production `guard.shim_env` git shim:

```sh
git -C "$source" config staging.push HEAD:main
git -C "$source" config --rename-section staging remote.origin
git -C "$source" push origin
```

Every hook verdict and every command exited 0. Both remotes acquired `refs/heads/main` (`review-config-rename.log:1`). This matters for guarded builders, which retain publishing credentials; it does not depend on defeating the publisher’s environment scrub. Check the rename destination as well as its source, and add a regression asserting that no remote base ref is created. Existing config regressions cover direct writes but omit renaming (template/tests/test_guard_shim.py:612).

The production-path gate itself only reports “patch adds no new test file”; it does not establish coverage for these edits (`gate-logs/C5-prod-path.log:10`). Independently, the changed tests import production modules, spawn real publisher processes and exercise the actual hook and generated shims. The environment scrub and no-remote clone remove the specified default capabilities directly; the C5 load-time capability-probe smell-test does not fire.

For verification, production changes were stashed and restored in the disposable target; no source fix was made. The restored focused suite passed, followed by the full driver suite. The installed real `gh` reported unauthenticated under the scrubbed spawn, and the real HTTP/netrc fixture exercised the forbidden credential path before proving the publisher could not reach it (`review-real-dependencies.log:1`). The declared gh dependency was exercised, not replaced by a fake binary for that authentication claim. The separate shim unit fixtures do use a recording fake gh to verify argv and dispatch.

The instance-scoped gate wrappers are not supplied here, so their frozen logs were read. The root render/update suite cannot be replayed faithfully against this tag-free, single-commit target: update compatibility requires a genuine prior-release tree (tests/test_update_compat.py:10). Its frozen log records 52 tests passing, including render and update compatibility; this is recorded evidence, not an independent rerun or a patch failure (`gate-logs/T3-suite.log:83`). Independent docs checks additionally found 632 relative links with zero broken links and 14 ADRs with zero index problems.

The remaining human decisions are concrete:

- Confirm the combined scope despite the recorded split recommendation. The patch is 16 files and introduces a substantial shell lexer in the guard; whether to keep these two independent legs together is the Plan decision left open in the brief (brief.md:17).
- Confirm the prior-art assessment. The brief records an affected-path merged-history search and closed-unmerged PRs #600/#599/#598. My affected-path `git log --all` investigation returned only `9ec96b0 pre-fix base 565b373af9b5d88134804138d9e65376ee976303`; the target has no remotes or release tags, and no independent closed/rejected-work evidence is supplied. That limits corroboration, rather than demonstrating duplicate work (brief.md:40).
- Decide whether default-reach hardening is sufficient until publisher vendor sandboxing is delivered. HOME remains accessible, credential removal is name-based, and Claude’s model-login exemption includes whole AWS/Google prefixes. The offline results establish the tested scrub, not complete credential isolation or a live model-login session (template/src/pdca_harness/leaves.py:4639; template/src/pdca_harness/families.py:112). No additional project-specific human-only items are enumerated in the supplied integration template (template/docs/INTEGRATION.md.jinja:83).

<!-- pdca:leaf-complete -->
