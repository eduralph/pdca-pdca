Review issue #855: confine credential reads during reviewer/advisory test reruns, and expose weakened sandbox postures in doctor and bundle summaries.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief separates offline policy/record requirements from a mandatory live acceptance check and names scope and migration costs; brief.md:9, brief.md:19, brief.md:37. |
| C2 Reproduction (red pre-fix) | PASS | With production hunks stashed and the regression tests retained, 200 tests produced 39 failures and 18 errors from missing policy fields/records and missing posture rows; review-red.log:1100; template/tests/test_driver_slice.py:1129. |
| C3 Change | PASS | The patch covers the specified reviewer/advisory boundary, strict reason parsing, per-spawn records and iteration ownership; template/src/pdca_harness/leaves.py:3559, template/src/pdca_harness/config.py:696, template/src/pdca_harness/state.py:174. |
| C4 Verification (red→green) | PASS | Restoring the production hunks made all 200 affected tests pass; this confirms the stated offline policy/summary contract, not live vendor enforcement; review-green.log:144; gate-logs/C4-verify.log:1294. |
| C5 Causal adequacy | NEEDS-HUMAN | Establish live Claude enforcement on a working bubblewrap host — this host rejects namespace creation, so evidence establishes seeded configuration rather than actual credential denial, masking and environment scrubbing; template/src/pdca_harness/leaves.py:3075, template/src/pdca_harness/doctor.py:186; brief.md:37. |
| T1 Structure | PASS | Spawn and doctor share the posture calculation, SUMMARY consumes the recorded run, and posture sidecars archive with their reviews; template/src/pdca_harness/leaves.py:3137, template/src/pdca_harness/doctor.py:229, template/src/pdca_harness/assemble.py:491, template/src/pdca_harness/state.py:174. |
| T2 Shape | PASS | Independently passed diff whitespace checks, docs lint, 70-page render/link audit, six checker tests, 632 relative-link checks and the ADR index audit; docs/publishing/tools/lint_docs.py:85, .github/workflows/docs-check.yml:47; gate-logs/T2-docs.log:11. |
| T3 Runtime | PASS | Independently passed 2,987 driver tests (two skips) and the Copier root suite (47 tests, one history-dependent skip); the frozen gate additionally records all 52 root tests passing; review-suite.log:1994, review-root-copier.log:5, gate-logs/T3-suite.log:83. |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check; the captured gate explicitly defers their substantive audit to the required publish rerun; gate-logs/T4-contribution.log:10. |
| T5 Judgment | NEEDS-HUMAN | Decide whether conditional loss of reviewer GitHub authentication is an acceptable scope change or requires Plan re-entry — the brief promises authenticated prior-art queries, but the new docs require managed TLS termination and describe platform-dependent denial; docs/05-check.md:662; brief.md:9. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Accept deployment fitness only after the live check and review of the operator's credential inventory, auth migration and stronger default confinement — offline configuration tests cannot establish those outcomes; docs/05-check.md:655, docs/05-check.md:681; brief.md:9. |

Source citations above are relative to `$PDCA_TARGET` (`/tmp/pdca-review-cye11trc/target`); evidence-log citations are relative to this review directory. The target applied cleanly and its original dirty patch was restored after the independent stash/pop rerun. No production or test source was edited.

The regression failures were substantive: for example, the old seed lacked `filesystem`/`credentials`, the old doctor lacked required posture rows, and no posture sidecars were written. There were assertion failures as well as missing-field/file errors, rather than a test-import or missing-tool failure. The production-path scanner was rerun; its added-file heuristic has nothing substantive to check here because the patch edits existing test modules. Inspection and execution confirm those modules call the production seed, spawn, doctor and summary paths (template/tests/test_driver_slice.py:1129; template/tests/test_external_dependency_section6.py:410). The capability-probe smell test does not identify a symptom guard: the new namespace probe diagnoses host readiness, while the policy directly changes the missing read boundary.

All six supplied gate logs were read. The root suite first reported Copier unimportable under system Python; using the already installed Copier interpreter allowed the render tests to execute. This disposable one-commit repository has no release tags, so its prior-release update class skipped. That is a target-history limitation, not a patch defect; the frozen T3 log records the complete root suite passing. The independent doc checks also cover the checker steps beyond lint/render in the target's CI workflow.

Prior art was independently searched by every affected file path: GitHub commit history (up to 50 commits per path, saved in prior-art-history.json) and 100 closed PRs with file lists (prior-art-closed.json), including merged and closed-unmerged work. Relevant earlier confinement work includes 2b447c615 / PR #563 and 5223533bd. Closed-unmerged #600, #599 and #598 concern size signals, gate retries and deferred findings, respectively. No equivalent credential-confinement fix appeared in the inspected results. These are bounded searches, supplemented by the brief's earlier path-based search record at brief.md:40; they do not prove semantic absence from all historical work. INTEGRATION.md's supplied template enumerates no additional concrete human-only items (template/docs/INTEGRATION.md.jinja:80).

The live investigation was actually attempted: `claude --version` returned `2.1.319 (Claude Code)`. The exact nested probe from template/src/pdca_harness/doctor.py:186, `bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true`, exited 1 with `bwrap: No permissions to create a new namespace`. This is a host caveat; it does not invalidate the offline red→green. No real credential values were printed or used in an exfiltration test.

For the outstanding live check, use a Linux host where that probe succeeds and an updated rendered instance with GitHub domains allowed. From its root, create a review directory and seed the actual policy:

```bash
PYTHONPATH=src python3 - <<'PYSETUP'
from pathlib import Path
from pdca_harness import families, leaves
from pdca_harness.config import Config
sandbox = Path('credential-review-live').resolve()
sandbox.mkdir(exist_ok=True)
assert leaves._seed_sandbox_settings(Config.load(), sandbox, families.resolve('claude'))
print(sandbox)
PYSETUP
cd credential-review-live
claude --setting-sources project --tools Bash,Read --allowedTools Bash Read
```

In that session, request these checks, reporting only statuses:

1. Run Bash `printf 'sandbox-started\n'` and `test -z "${ANTHROPIC_API_KEY-}"`. Bash must execute while the credential environment variable is absent. Attempt a native Read of a denied credential path such as `~/.claude.json`; it must be refused without exposing contents.
2. For a safe file test, set `GH_CONFIG_DIR` to a disposable directory containing a known dummy `oauth_token` before both seeding and launching the session. Have sandboxed Python assert that reading its `hosts.yml` either raises a denial or lacks that known canary; print no file contents. Also verify denial/redaction of the default `~/.config/gh/hosts.yml` without printing its contents.
3. Inside the same seeded session, run `env -u GH_CONFIG_DIR gh pr list --repo eduralph/pdca-harness --state closed --limit 1 --json number` using the operator's normal authorized GitHub authentication. Success is required by the brief. If it fails because TLS termination is absent or masking becomes denial on the platform, resolve the T5 scope decision explicitly; a documentation caveat alone does not demonstrate the promised authenticated query.
4. Record the live results in the bundle's required manual-verification item and §9, and approve the instance's credential coverage and migration consequences before clearing Validation.

<!-- pdca:leaf-complete -->
