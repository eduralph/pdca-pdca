Review of #1031, which removes the Codex Do builder’s default bundle write grant, screens the arguments it actually launches with, and isolates its temporary files.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm that only CLI-recognized keys should count as positive confinement evidence — the brief equates quoted and bare keys, but Codex 0.172.0 strict startup validation accepted the bare key and rejected the quoted key as unknown (`brief.md:31`, `template/src/pdca_harness/families.py:375`). |
| C2 Reproduction (red pre-fix) | PASS | With production stashed and all three test files retained, 84 assertions failed without import errors, including the unexpected bundle grant and missing warning (`template/tests/test_builder_sandbox_codex.py:205`, `template/tests/test_builder_sandbox_codex.py:272`, `gate-logs/C4-verify.log:1184`). |
| C3 Change | PASS | The change stays focused on Codex Do confinement, preserves Gemini’s bundle access, and documents the new override in the shipped template (`template/src/pdca_harness/leaves.py:5786`, `template/tests/test_builder_sandbox_codex.py:216`, `template/pdca.toml.jinja:772`). |
| C4 Verification (red→green) | PASS | Restoring production made all 70 focused tests pass after 84 pre-fix assertion failures, corroborating the frozen gate for driver behavior with stand-ins (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:1220`). |
| C5 Causal adequacy | PASS | Revoking the grant removes the original access path, and sharing argv construction removes the source of screen/spawn drift. The new tests import production and check both headless and interactive subprocess argv (`template/src/pdca_harness/leaves.py:5821`, `template/src/pdca_harness/leaves.py:817`, `template/tests/test_builder_sandbox_codex.py:429`, `gate-logs/C5-prod-path.log:10`). |
| T1 Structure | PASS | The regressions use real Git commits and lanes, are discovered by the rendered-instance CI suite, and retain the Gemini control that passes on both legs (`template/tests/test_builder_sandbox_codex.py:138`, `tests/test_render_and_run.py:81`, `template/tests/test_builder_sandbox_codex.py:216`). |
| T2 Shape | PASS | Docs lint, the 76-page render and internal-link audit, all six checker tests, and both base-commit checkers passed locally, consistent with the frozen docs gates (`.github/workflows/docs-check.yml:34`, `gate-logs/T2-docs.log:15`, `gate-logs/host-ci-docs.log:14`). |
| T3 Runtime | NEEDS-HUMAN | Confirm a clean full-suite run on a working host — both frozen suites failed on the Claude publisher’s PATH comparison, which passed locally on both trees. Both local suites instead rejected the installed bwrap copy, also reproduced on the pre-fix code. Local release-update coverage skipped on the tagless review copy (`gate-logs/T3-suite.log:2117`, `gate-logs/T3-suite.log:5925`, `template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_update_compat.py:245`). |
| T4 Contribution | N/A | The contribution artifacts are absent by design at Check. The substantive T4 audit is required at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Do not start a retry with stale scratch — an injected cleanup permission error left `left` visible to attempt 2 even though a fresh directory is promised. Require a verified empty directory or refuse the retry (`template/src/pdca_harness/leaves.py:5836`, `template/src/pdca_harness/leaves.py:6230`, `template/tests/test_builder_sandbox_codex.py:488`, `docs/04-do.md:1070`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm real CLI write isolation and decide whether the unpinned user-config residual is acceptable — Codex 0.172.0 was present, but its bubblewrap setup failed before any probe command ran, so the file-access evidence for this round is from stand-ins (`brief.md:107`, `docs/04-do.md:1061`, `docs/04-do.md:1112`). |

Prior art checked by affected file path against `main` and by matching closed PR file lists. The history confirms the original #230 grant and separate lane and Claude work. The overlapping closed-unmerged #1088 targeted `release/0.59`, and the brief records the rejected #977 v5 approach. The checked candidates did not show an earlier equivalent Codex change on `main`. [Original grant](https://github.com/eduralph/pdca-harness/pull/230), [lane isolation](https://github.com/eduralph/pdca-harness/pull/1039), [Claude work](https://github.com/eduralph/pdca-harness/pull/1065), [closed backport](https://github.com/eduralph/pdca-harness/pull/1088).

The local CLI help accepted `--yolo` and rejected `--full-auto`. Strict startup validation also rejected the upper-case sandbox-mode key. The live read/write probe stopped at the app-server socket-directory check. On a working host with Codex 0.172.0 and a clean profile, run the following against throwaway paths. Expect the brief read and cwd write to succeed and both outside writes to be denied.

```sh
probe=$(mktemp -d /tmp/pdca-codex-review.XXXXXX)
mkdir "$probe/edit" "$probe/bundle" "$probe/shared"
printf '%s\n' 'review fixture' > "$probe/bundle/brief.md"
TMPDIR="$probe/shared" codex sandbox -C "$probe/edit" \
  -c 'sandbox_mode="workspace-write"' \
  -c sandbox_workspace_write.exclude_slash_tmp=true \
  -c sandbox_workspace_write.exclude_tmpdir_env_var=true \
  -- sh -c '
    cat "$1/bundle/brief.md" || exit 1
    touch "$1/edit/cwd-write" || exit 1
    if touch "$1/bundle/bundle-write"; then exit 1; fi
    if touch "$1/shared/shared-write"; then exit 1; fi
  ' sh "$probe"
```

<!-- pdca:leaf-complete -->
