Review #1031, which removes the Codex Do builder’s writable bundle grant, isolates its temporary files, and warns when its launch arguments do not show confinement.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether quoted keys should trigger conservative warnings only — Codex 0.172.0 left its effective sandbox mode unset for a quoted key that the brief treats as affirmative evidence (`brief.md:31`, `docs/04-do.md:1082`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed and its tests retained, 66 assertions failed on the pre-fix tree, including the unwanted bundle grant and missing warning (`template/tests/test_builder_sandbox_codex.py:188`, `gate-logs/C4-verify.log:817`). |
| C3 Change | PASS | The grant reversal stays on the Codex Do path, and the Gemini control retains its existing access (`template/src/pdca_harness/leaves.py:5761`, `template/tests/test_builder_sandbox_codex.py:202`). |
| C4 Verification (red→green) | PASS | Both regression modules independently went red with the fix stashed and passed all 17 tests after restoration, matching the frozen gate’s fake-builder evidence (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:944`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Count only actual sandbox-mode keys as confinement evidence — the screen accepted a case-mismatched key that Codex ignores, so it can miss the intended warning when no recognized mode is present (`template/src/pdca_harness/families.py:344`). |
| T1 Structure | PASS | Launch assessment is deterministic and advisory, the temporary-directory cleanup precedes copy-in, and no new capability probe masks the root cause (`template/src/pdca_harness/leaves.py:5792`, `template/src/pdca_harness/leaves.py:6233`). |
| T2 Shape | PASS | Independent lint, site render, link audit, and host checker runs passed, and the new profile key appears in the shipped template (`template/pdca.toml.jinja:771`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | NEEDS-HUMAN | Clear the host-dependent runtime failures before treating the full matrix as green — both frozen suites hit a Claude publisher PATH mismatch that passed here before and after the patch, while both local suite legs rejected this host’s installed bwrap copy, which also failed on the pre-fix tree (`gate-logs/T3-suite.log:2106`, `gate-logs/T3-suite.log:5913`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit runs at publish by design (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Screen the arguments actually spawned for accepted interactive Codex configurations — the driver emitted no warning when a stream-only mode appeared in the screen but not the subprocess argv (`template/src/pdca_harness/leaves.py:5831`, `template/src/pdca_harness/leaves.py:815`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether argv-only evidence and the documented user-config residual meet the threat model — the real CLI was present, but its sandbox could not start here, so bundle write denial and retained edit access still rest on fake-builder tests for this round (`brief.md:107`, `docs/04-do.md:1102`). |

**Independent checks**

- The target matched the patch, and I restored it after the stash test. The production-path scanner confirmed that the added test imports production, and the test drives `driver.advance` while replacing only the builder invocation (`template/tests/test_builder_sandbox_codex.py:161`, `gate-logs/C5-prod-path.log:10`).
- Codex 0.172.0 help and alias probes accepted `--yolo` and rejected `--full-auto`. The real CLI’s local `config/read` returned `workspace-write` for the canonical key and the whitespace variant, but no sandbox mode for either a quoted key or an uppercase key. Strict startup validation rejected both spellings. This was configuration inspection only, with no model or sandboxed command started. Help also lists `--approve-for-me` as a separate automatic approval route using workspace-write. Decide whether that route belongs in the policy table rather than assuming it bypasses confinement.
- In the interactive probe, one Do called the builder and emitted zero warnings. Capturing the argv at `_invoke` showed that the stream-only mode did not reach the subprocess. The shipped template comment also still tells readers the builder writes artifacts in the bundle, contrary to its new grants (`template/pdca.toml.jinja:527`).
- The local 3,737-case offline suite and the Copier-rendered slice each had the single bwrap trust failure. The one-commit reviewer snapshot has no release tags, so the local update cases skipped. The five frozen update-compat cases passed (`gate-logs/T3-suite.log:67`).
- Prior art was checked using main-branch history for all seven affected paths and changed-file lists from related closed PRs. The bundle grant in #230 is the deliberate reversal, #997 already stages output, and #1039 and #1065 establish the base and Claude policies. The closed, unmerged #1088 is a release backport of #1039, not an earlier disposition of this Codex fix. No matching closed replacement surfaced. [#230](https://github.com/eduralph/pdca-harness/pull/230), [#997](https://github.com/eduralph/pdca-harness/pull/997), [#1039](https://github.com/eduralph/pdca-harness/pull/1039), [#1065](https://github.com/eduralph/pdca-harness/pull/1065), [#1088](https://github.com/eduralph/pdca-harness/pull/1088).
- For live sign-off, the three brief probes all exited before the command because the app-server socket directory was unusable. A separate bwrap check also could not create a user namespace. On a host where the nested sandbox starts, run these from a disposable directory under the host’s shared temp root with Codex 0.172.0. The sample read and edit-tree write should succeed. The write next to the sample brief should be denied by the filesystem sandbox, not by a sandbox-startup error.

```bash
review_probe=$(mktemp -d "$PWD/codex-check.XXXXXX")
mkdir "$review_probe/edit" "$review_probe/bundle"
printf 'sample brief\n' > "$review_probe/bundle/brief.md"
(
  cd "$review_probe/edit"
  sandbox=(codex sandbox -c 'sandbox_mode="workspace-write"'
    -c sandbox_workspace_write.exclude_slash_tmp=true
    -c sandbox_workspace_write.exclude_tmpdir_env_var=true)
  "${sandbox[@]}" /usr/bin/cat "$review_probe/bundle/brief.md"
  "${sandbox[@]}" /usr/bin/touch "$review_probe/bundle/marker"
  "${sandbox[@]}" /usr/bin/touch "$review_probe/edit/marker"
)
```

<!-- pdca:leaf-complete -->
