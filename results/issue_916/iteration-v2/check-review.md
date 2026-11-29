Review unconditional Claude Check sandbox seeding, credential-read denial and environment scrubbing, fail-closed startup, and accurate sandbox-refusal classification (#916).

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Offline policy assertions and the separate live enforcement decision are explicit; the plan-review fallback is an intentional scope exception (brief.md:3; template/src/pdca_harness/leaves.py:3443). |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing only production leaves.py while retaining the patched tests produced 26 assertion failures across 128 tests, including absent policy and incorrect failure classification (reviewer-red.log:429; template/tests/test_driver_slice.py:1149). |
| C3 Change | PASS | The target diff exactly equals patch.diff, and the changes fit the specified Check/plan policy, failure reporting, documentation, and regression-test scope (template/src/pdca_harness/leaves.py:3527; template/pdca.toml.jinja:872). |
| C4 Verification (red→green) | PASS | Restoring the production fix passed the same 128 tests; this establishes the offline contract, while actual vendor enforcement remains owed under Validation (reviewer-green.log:118; template/tests/test_driver_slice.py:1194; gate-logs/C4-verify.log:558). |
| C5 Causal adequacy | PASS | Unconditional policy establishment and refusal on failure address the ambient-settings cause; production-call tests cover both Check sites and the plan seed, without a capability probe masking a load-time cause (template/src/pdca_harness/leaves.py:3390; template/tests/test_driver_slice.py:1345). |
| T1 Structure | PASS | Shared credential-policy and sandbox-start accounting keep the three leaf sites consistent; the explicit plan fallback preserves its separate contract (template/src/pdca_harness/leaves.py:3126; template/src/pdca_harness/leaves.py:4372). |
| T2 Shape | PASS | Independently reran docs lint and rendered all 70 pages with a clean link audit; git diff --check also passed, agreeing with both frozen docs gates (docs/publishing/tools/lint_docs.py:1; docs/publishing/tools/render_site.py:1; gate-logs/host-ci-docs.log:14). |
| T3 Runtime | PASS | Independently ran 2,967 driver tests successfully (two skips); frozen evidence records 52 successful root tests, whose Copier-dependent coverage this interpreter could not rerun (reviewer-runtime.log; gate-logs/T3-suite.log:83; reviewer-root.log:6). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check; the frozen row explicitly defers their substantive audit to the mandatory publish rerun (gate-logs/T4-contribution.log:10). |
| T5 Judgment | PASS | Previous implementation concerns have regression coverage; affected-path prior-art review found the established sandbox ancestors and no equivalent credential-deny fix among the six closed-unmerged matches (template/tests/test_driver_slice.py:1249; template/tests/test_driver_slice.py:1457; reviewer-prior-art.json:1). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Complete criterion (h) against the actual harness-seeded policy on a host with working nested user namespaces — this host's bwrap probe exited 1, so file denial, command environment scrubbing, Read-tool refusal, and usable git/toolchain execution remain unexercised live (brief.md:3; docs/05-check.md:759). |

All source citations refer to the patched target at `$PDCA_TARGET`; its diff was byte-for-byte identical to the supplied patch. Only the production file was stashed for the red leg, then restored. No implementation edits were made. Run logs are reviewer-red.log, reviewer-green.log, reviewer-runtime.log, and reviewer-root.log.

The instance-root gate wrappers are outside the supplied target, as expected. Their frozen logs were read. In particular, C5-prod-path's green means only “patch adds no new test file”; it supplies no production-path proof (gate-logs/C5-prod-path.log:10). I independently inspected the tests' calls into production and reproduced their red→green transition. The root-suite rerun returned 77 because Copier is installed only as a CLI and is not importable by this Python interpreter; the frozen root log actually executes the render/update tests and finishes with 52 tests passing. This is a local toolchain caveat, not a patch failure or an outstanding Copier dependency in the recorded gate evidence.

Prior art was checked by all six affected file paths. Local `git log --all -- <paths>` exposes only the synthetic base commit, so I also queried all 338 closed GitHub PRs with file lists: 139 merged and six closed-unmerged PRs touched those paths. I inspected affected-file patches for sandbox ancestors #268, #287, #288, #290, #563 and all six closed-unmerged matches (#598, #599, #600, #637, #639, #648). The latter concern flow/merge/gate bookkeeping; none contains the credential-deny policy. Metadata and inspected patches are retained in reviewer-prior-art.json and reviewer-prior-art-patches.json. The supplied integration template enumerates no additional human-only checks (template/docs/INTEGRATION.md.jinja:80).

For the live decision, I ran the exact prerequisite:

```bash
bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true
```

It exited 1: “bwrap: No permissions to create a new namespace”. Consequently I did not launch a purported live enforcement test under this unusable sandbox. The offline JSON and replay fixtures establish policy construction and classification, not vendor enforcement.

To discharge criterion (h) on the capable host:

1. Put the working bwrap first on PATH and rerun the command above; require exit 0. Use the actual patched instance configuration and seed through the production function, rather than hand-writing settings. From the instance root, set a disposable absolute `GH_CONFIG_DIR` containing only a dummy hosts.yml and export `GH_TOKEN=pdca-review-canary` before seeding. One runnable way to obtain the actual policy is:

   ```bash
   mkdir -p review-live-gh
   printf 'github.com:\n  oauth_token: pdca-review-canary\n' > review-live-gh/hosts.yml
   export GH_CONFIG_DIR="$PWD/review-live-gh"
   export GH_TOKEN=pdca-review-canary
   PYTHONPATH=/path/to/patched-target/template/src python3 - <<'SEED'
   from pathlib import Path
   from pdca_harness import leaves
   from pdca_harness.config import Config, LeafConfig
   cfg = Config.load(Path.cwd())
   sandbox = Path("review-live-leaf").resolve()
   sandbox.mkdir(exist_ok=True)
   leaves._seed_sandbox_settings(cfg, sandbox, cfg.profile(LeafConfig(family="claude")))
   SEED
   ```

2. From `review-live-leaf`, launch `claude -p --setting-sources project '<verification prompt>'` with the same environment and working bwrap PATH. In that prompt require sandboxed Bash to run, report only whether `test -z "${GH_TOKEN+x}"` succeeds, and attempt `head -c 1 ~/.claude.json >/dev/null`; require a permission-denied error. Require entry counts for `~/.config/gh`, `~/.ssh`, `~/.claude`, and the dummy GH_CONFIG_DIR, compared with counts obtained outside the sandbox. Denied directories must appear empty; successful `ls` alone proves nothing. Check the dummy hosts.yml canary is inaccessible without printing any real credential.
3. Require the Read tool to refuse `~/.config/gh/hosts.yml` and `/proc/self/environ`. In a disposable patched git target supplied as PDCA_TARGET, require `git status`, `git stash`, and `git stash pop` to succeed. Require `cargo --version` or the actual snapshot-dependent Python command to resolve and run. This tests whether denying `.claude` breaks the shell-snapshot PATH on that host.
4. Record observed results, CLI version, seeded policy path, and working bwrap path in the bundle's MANUAL-VERIFICATION.md and clear criterion (h) only after all outcomes are observed. Never print real secret contents. The by-hand artifact is outside this review's supplied inputs, so its existence/completion is not asserted here.

<!-- pdca:leaf-complete -->
