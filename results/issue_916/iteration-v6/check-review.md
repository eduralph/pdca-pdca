Review unconditional Claude Check-leaf sandbox seeding, credential read/env denial, refusal before an unconfined launch, and vendor-sandbox failure reporting, including the final carry-forward compatibility fixes.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The approved scope distinguishes offline policy correctness from mandatory live enforcement and expressly retains the final round’s compatibility exceptions; brief.md:22, brief.md:59; target/docs/05-check.md:737. |
| C2 Reproduction (red pre-fix) | PASS | Keeping the patched tests while stashing production changes independently produces 76 assertion failures; the rendered “Other” family case also fails on its missing declaration, rather than an import error; reviewer-red.log:1146, reviewer-render-red-venv.log:10; target/template/tests/test_driver_slice.py:1244. |
| C3 Change | PASS | Both Check launch sites refuse an unavailable policy before spawning, while the intentionally different plan fallback remains; the restored tree also passes reverse-patch applicability; target/template/src/pdca_harness/leaves.py:3980, target/template/src/pdca_harness/leaves.py:4412, target/template/src/pdca_harness/leaves.py:3876. |
| C4 Verification (red→green) | PASS | Independent offline red→green is established: 76 failures become 134 passing tests, and the rendered reviewer regression becomes one executed passing test; this does not establish live vendor enforcement; reviewer-restored-green.log:118, reviewer-render-green.log:7; gate-logs/C4-verify.log:1311. |
| C5 Causal adequacy | NEEDS-HUMAN | Confirm enforcement of the current seeded policy on a Linux host with working nested user namespaces — this host’s bwrap exits 1 before a command can run, so policy assertions and replayed vendor output do not discharge live leg (h), especially the latest saved-output/Read changes; reviewer-live-host.log:2; target/template/tests/test_driver_slice.py:1363; brief.md:59. |
| T1 Structure | PASS | Credential policy and vendor-startup classification each have one shared implementation, keeping reviewer/advisory/plan behavior aligned without changing deterministic gate control; target/template/src/pdca_harness/leaves.py:3365, target/template/src/pdca_harness/leaves.py:4844. |
| T2 Shape | PASS | Independent diff whitespace check and docs lint pass; the actual renderer emits 70 pages and passes its internal-link audit, agreeing with both frozen shape logs; reviewer-docs-render.log:2; gate-logs/T2-docs.log:16; gate-logs/host-ci-docs.log:15. |
| T3 Runtime | PASS | Independent offline driver discovery passes 2,973 tests with two skips, and the new Copier render case executes and passes; the frozen root suite separately records all 53 render/update-compat cases passing; reviewer-suite.log; reviewer-render-green.log:7; gate-logs/T3-suite.log:85. |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check; the gate explicitly defers its substantive audit to publish, where it must run again; gate-logs/T4-contribution.log:10. |
| T5 Judgment | PASS | Affected-path main history and all 338 closed PRs were queried; 145 overlap and all six unmerged overlaps concern other work, with no equivalent credential policy found; final-round exceptions are explicitly authorized rather than accidental test weakening; reviewer-prior-art-summary.log:1; brief.md:59; target/template/tests/test_driver_slice.py:1452. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Sign off the current named-minimum posture for the intended deployment after live (h) — documented readable tool-config tokens, known-family launcher trust, and changed auth/toolchain behavior determine whether this boundary is adequate there; target/docs/05-check.md:737, target/docs/05-check.md:755, target/docs/05-check.md:826. |

No builder-fixable implementation defect was established in this review. The outstanding live dependency is a host caveat, not a C4 patch failure. The named-minimum design and parked follow-ups are retained as directed by the latest brief.

Independent evidence:

- Stashed only the production files, preserving the patched tests. `PYTHONPATH=src python3 -m unittest tests.test_driver_slice tests.test_plan_advisory` ran 134 cases and failed with 76 assertions. After `git stash pop`, the same command passed all 134. The added root test failed before restoration and passed afterward using the installed Copier virtualenv’s Python. The default interpreter’s Copier skip was not counted as a pass.
- `PYTHONPATH=src python3 -m unittest discover -s tests` passed 2,973 cases, two skipped. The frozen T3 log also records the complete root suite: 53 cases, including update compatibility. The local copy has one synthesized base commit, so those frozen history-dependent results are distinguished from the local render regression.
- `git diff --check`, `python3 docs/publishing/tools/lint_docs.py`, and `python3 docs/publishing/tools/render_site.py --check --out <review-scratch>/reviewer-site` passed. Renderer dependencies were installed only in this review directory after the first attempt found `markdown_it` absent.
- All six frozen gate logs were read. The instance-scoped wrappers were not assumed to exist in the target checkout. C5’s scanner reports its sole new-file candidate out of scope (`gate-logs/C5-prod-path.log:10`); it does not prove test causality. The independent production-seed tests and real subprocess fixture replays supply the narrower offline evidence instead. No added capability guard papers over an eager/load-time cause; the optional POSIX `pwd` import is platform handling.
- Prior art was checked by every affected path, using GitHub main-history pagination to compensate for the target’s synthesized history. Counts and paths are in `reviewer-prior-art-summary.log`; raw results are in `reviewer-merged-history.json` and `reviewer-closed-prs.json`. The six unmerged overlaps (#648, #639, #637, #600, #599, #598) were also read through their PR bodies, saved in `reviewer-unmerged-pr-details.txt`. Relevant merged predecessors cover settings seeding, exemptions, fail-closed startup and plan sandbox reporting (#268, #288, #290, #563). No source finding is grounded on another checkout.

To discharge live leg (h), use the patched harness on the intended Linux host. The installed Claude here is 2.1.322, but the following prerequisite fails locally with “No permissions to create a new namespace” (`reviewer-live-host.log:3`):

```bash
bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true
```

On the qualifying host, place its working bwrap first on PATH and require exit 0. In the configured instance root, with the patched harness importable, create the actual policy through the production seeder, rather than hand-writing JSON. Set `GH_TOKEN` to a disposable canary and `GH_CONFIG_DIR` to a disposable directory containing a dummy `hosts.yml` before seeding; retain the normal HOME so the real default locations are named. Do not print credential contents.

```python
from pathlib import Path
import tempfile
from pdca_harness.config import Config, LeafConfig
from pdca_harness import leaves

cfg = Config.load(Path.cwd())
leaf = LeafConfig(mode="command", family="claude", argv=["claude", "-p"])
seed = Path(tempfile.mkdtemp(prefix="pdca-live-", dir=Path.cwd()))
assert leaves._seed_sandbox_settings(cfg, seed, cfg.profile(leaf), leaf)
print(seed)
```

From that printed directory, run `claude -p --setting-sources project` with a prompt that exercises Bash and Read. Confirm and record only statuses/counts:

1. Bash actually runs; `test -z "${GH_TOKEN+x}"` succeeds; reading `~/.claude.json` fails with Permission denied. Directory entry counts for `~/.config/gh`, `~/.ssh`, `~/.claude`, and the dummy GH_CONFIG_DIR are empty inside versus populated outside, and the canary is never visible.
2. In a disposable patched Git copy, `git status`, `git stash`, and `git stash pop` work; `cargo --version` or the relevant snapshot-PATH Python resolves.
3. Read refuses the dummy gh credential, `/proc/self/environ`, and an existing other session’s `projects/<project>/<uuid>.jsonl` and saved tool output. Generate an oversized Bash output and require Read to open this new leaf’s own saved tool-result file. This is the changed round’s essential compatibility check; checking rule strings alone is insufficient.
4. Run `gh auth token >/dev/null 2>&1` and `ssh-add -l >/dev/null 2>&1` inside the sandbox and record exit status only, as requested by the final brief. Report unexpected success without displaying token or key data.

The supplied input set contains no current live transcript or MANUAL-VERIFICATION.md, so the prior round’s reported live success cannot establish these latest changes. Record the current observed outcomes in the bundle’s manual-verification artifact for human sign-off.

<!-- pdca:leaf-complete -->
