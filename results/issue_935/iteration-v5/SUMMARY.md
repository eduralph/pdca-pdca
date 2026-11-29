# Result — issue 935 / seeded-sandbox-policy-denies-credential-reads-and-env

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: Offline unit tests that read the seeded `.claude/settings.json`, plus one blocking by-hand check. (b) **Read deny:** the Check seed (when written) and the plan seed list every credential location in `sandbox.filesystem.denyRead` AND as `permissions.deny` `Read(//abs/**)` (`Read(//abs)` for a file), absolute, in both the given and the symlink-resolved spelling. The named minimum is the list frozen at the round-4 sign-off and trimmed in round 6. Home paths: `~/.claude.json`, `~/.codex`, `~/.gemini`, `~/.config/gh`, `~/.config/glab-cli`, `~/.ssh`, `~/.git-credentials`, `~/.config/git/credentials`, `~/.netrc`, `~/.aws`, `~/.kube`, `~/.docker/config.json`, `~/.dockercfg`, `~/.config/containers/auth.json`, `~/.npmrc`, `~/.cargo/credentials.toml`, `~/.cargo/credentials`, `~/.pypirc`, `~/.gem/credentials`, `~/.local/share/gem/credentials`, `~/.cache/huggingface/stored_tokens`, `~/.terraform.d/credentials.tfrc.json`, `~/.terraformrc`, `~/.config/gcloud`, `~/.azure`. Variable-named paths, only when the variable is set and non-empty: `$CODEX_HOME`, `$GH_CONFIG_DIR`, `$XDG_CONFIG_HOME/{gh,glab-cli,git/credentials,containers/auth.json,gcloud}`, `$GLAB_CONFIG_DIR`, `$NETRC`, `$AWS_SHARED_CREDENTIALS_FILE`, `$AWS_CONFIG_FILE`, `$AWS_WEB_IDENTITY_TOKEN_FILE`, `$AWS_CONTAINER_AUTHORIZATION_TOKEN_FILE`, `$DOCKER_CONFIG/config.json`, `$REGISTRY_AUTH_FILE`, `$XDG_RUNTIME_DIR/containers/auth.json`, `$NPM_CONFIG_USERCONFIG`, `$CARGO_HOME/{credentials.toml,credentials}`, `$XDG_DATA_HOME/gem/credentials`, `$HF_HOME/stored_tokens`, `$XDG_CACHE_HOME/huggingface/stored_tokens`, `$TF_CLI_CONFIG_FILE`, `$CLOUDSDK_CONFIG`, `$GOOGLE_APPLICATION_CREDENTIALS`, `$AZURE_CONFIG_DIR`, `$AZURE_CLIENT_CERTIFICATE_PATH`, `$AZURE_FEDERATED_TOKEN_FILE`, and each entry of `$KUBECONFIG` (`os.pathsep`-separated). Always, whatever the environment says: `/run/user/<uid>/containers/auth.json` and `/run/containers/<uid>/auth.json`. A path that does not exist is still listed. **Claude config dir** (`~/.claude`, and `$CLAUDE_CONFIG_DIR` when set): whole in `denyRead`; to the Read tool, entry by entry (the existing entries plus the CLI's own names, so one created during the run is denied too). The CLI's own names, each denied whether or not it exists (directory → `/**` rule, file → plain rule): files `.credentials.json`, `settings.json`, `settings.local.json`, `history.jsonl`, `daemon.json`; directories `file-history`, `paste-cache`, `session-env`, `shell-snapshots`, `sessions`, `todos`, `plans`, `ide`, `debug`, `backups`, `jobs`, `daemon`. `projects` is handled as below, never denied whole to the Read tool. Under `projects/`, each folder that exists at seed time is denied by name (both spellings), and `*/*.jsonl`, `*/*/subagents/**`, `*/memory/**` by pattern, so the leaf can still Read its own (not yet created) session's `tool-results/`. Names read off disk get each character outside `[A-Za-z0-9._-]` replaced by `?` before they go into a rule. **Home spelling:** when `$HOME` is empty, `/`, or not absolute, or differs from `pwd.getpwuid(os.getuid()).pw_dir`, the password-database home is denied too. NOT listed, and documented as known gaps: `~/.gitconfig`, Maven `~/.m2/settings*.xml`, Gradle `gradle.properties`, Composer `auth.json`, `~/.vault-token`, `~/.cache/huggingface/token` (each tool fails on EACCES at every start). The Read tool also gets `Read(//proc/**)` (in `permissions.deny` only). (c) **Env scrub:** `sandbox.credentials.envVars` has a `mode: "deny"` entry for each of `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN`, `CLAUDE_CODE_OAUTH_TOKEN`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `GOOGLE_API_KEY`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`, `AWS_CONTAINER_AUTHORIZATION_TOKEN`, `NPM_TOKEN`, `CARGO_REGISTRY_TOKEN`, `DOCKER_AUTH_CONFIG`, `SSH_AUTH_SOCK`, `GH_TOKEN`, `GITHUB_TOKEN`, `GH_ENTERPRISE_TOKEN`, `GITHUB_ENTERPRISE_TOKEN`, `ACTIONS_ID_TOKEN_REQUEST_TOKEN`, `ACTIONS_RUNTIME_TOKEN`, `GITLAB_TOKEN`, `GITLAB_ACCESS_TOKEN`, `GL_TOKEN`, `CI_JOB_TOKEN`, `TWINE_PASSWORD`, `GEM_HOST_API_KEY`, `COMPOSER_AUTH`, `HF_TOKEN`, `HUGGING_FACE_HUB_TOKEN`, `VAULT_TOKEN`, `AZURE_CLIENT_SECRET`, `AZURE_CLIENT_CERTIFICATE_PASSWORD`, `AZURE_PASSWORD`. (d) **No mask:** no `mode: "mask"` entry and no `tlsTerminate` key in any seeded file. (j) **Network-only seed carries the deny too:** with only network grants configured (no `unsandboxed_commands`), the seeded file (`leaves.py:3128-3131`, written at `:3210`) has the same deny blocks. It still has no `sandbox.enabled` and the leaf no `--setting-sources project` on this child's code, so the vendor enforces those blocks only if the operator's own scope enables the sandbox; this child does not change that (see Invariant), #936 does. (f) **Grants still merge:** `excludedCommands` and the `_SEEDED_NETWORK_KEYS` grants (`:2992`) land beside the deny blocks exactly as today. The plan seed keeps its `Edit(...)` denies and its seed-failure fallback (`:3282-3285`). (h) **Live, by hand, BLOCKING:** a `MANUAL-VERIFICATION.md` item the human ticks after running the harness's ACTUAL seeded Check file (with an exemption configured, so it is written on this child's code) in `claude -p --setting-sources project`, on a host where `bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true` exits 0 through the bwrap first on PATH (build host: `/usr/local/lib/crpdca/bwrap`). Checks: sandboxed Bash runs; `$GH_TOKEN` (a canary) is unset; `~/.claude.json` gives `Permission denied`; `~/.config/gh`, `~/.ssh`, `~/.claude` are empty inside (compare entry counts with outside); a dummy `GH_CONFIG_DIR` canary is never seen; `git status` and `git stash` / `pop` work in `$PDCA_TARGET`; `cargo --version` / `python3 --version` resolve through the shell-snapshot PATH; the Read tool is refused on `~/.config/gh/hosts.yml`, `/proc/self/environ` and another session's `projects/<p>/<uuid>.jsonl`; the leaf can Read its own saved oversized output; `gh auth token` and `ssh-add -l` fail inside (report only). No real secret is printed.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: 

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

Review whether every existing Check and plan sandbox-policy seed denies the specified credential paths and variables while preserving grants and access to the leaf's own saved outputs (#935).

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The named credential minimum and enforcement boundary are explicit: network-only seeds carry the policy while always enabling Check remains #936; `brief.md:3`, `docs/05-check.md:695`. |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing the implementation leaves the policy assertions red: 132 driver assertion failures and one plan failure identify absent denies; `template/tests/test_driver_slice.py:764`, `template/tests/test_plan_advisory.py:430`, `reviewer-red-driver.log:1640`, `reviewer-red-plan.log:21`. |
| C3 Change | PASS | The patch stays within existing policy writers, their shared credential construction, tests and documentation; grant selection and seed timing retain their existing boundary; `template/src/pdca_harness/leaves.py:3747`, `template/src/pdca_harness/leaves.py:3754`, `template/src/pdca_harness/leaves.py:3825`. |
| C4 Verification (red→green) | PASS | The offline seed-content contract independently turns green after stash pop: all 104 driver and 34 plan tests pass, and the restored diff exactly matches the supplied patch; `reviewer-green-driver.log:111`, `reviewer-green-plan.log:10`, `gate-logs/C4-verify.log:1798`; live enforcement is reserved below. |
| C5 Causal adequacy | PASS | The tests exercise actual seed production, including resolved alias cycles and UTF-16 wildcard collisions; the prior iteration's two implementation defects are covered and pass; `template/src/pdca_harness/leaves.py:3403`, `template/tests/test_driver_slice.py:1209`, `template/tests/test_driver_slice.py:1279`, `template/tests/test_driver_slice.py:1305`. |
| T1 Structure | PASS | Both seed writers use one credential-policy constructor, preserving the plan's Edit denies and existing failure fallback; physical-directory tracking prevents repeated alias traversal; `template/src/pdca_harness/leaves.py:3404`, `template/src/pdca_harness/leaves.py:3523`, `template/src/pdca_harness/leaves.py:3825`. |
| T2 Shape | PASS | Independent docs lint, rendering of 70 pages, internal-link audit and diff whitespace check pass; the frozen host-CI parity log agrees; `reviewer-docs.log:3`, `gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:15`. |
| T3 Runtime | PASS | Independent offline driver suite passes 2,977 tests with two skips; Copier-interpreter root suite passes 47 tests with one release-history skip, covered by the frozen full root run; `reviewer-suite.log:1982`, `reviewer-root-copier.log:5`, `gate-logs/T3-suite.log:83`, `gate-logs/T3-suite.log:2068`. |
| T4 Contribution | N/A | Contribution artifacts are intentionally drafted after Check; their substantive audit must rerun at publish, so this deferred row is neither verified green nor a missing-evidence finding; `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | PASS | Prior art was checked by all four affected paths across default-branch commits and all 338 closed/merged PRs; the three unmerged path matches concern other driver behavior, while #268/#310 are extended and rejected masking is absent; `reviewer-prior-art-summary.log:2`, `template/src/pdca_harness/leaves.py:3470`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Establish real Claude enforcement and usability on a nested-namespace-capable Linux host, then accept the documented residual exposure: this host's bwrap preflight fails, so JSON assertions and a matcher approximation cannot prove criterion (h); `reviewer-live-preflight.log:2`, `template/tests/test_driver_slice.py:734`, `docs/05-check.md:789`, `docs/05-check.md:807`. |

Source citations above are grounded in the patched `$PDCA_TARGET` (`target/`). Input and reviewer-generated evidence paths are relative to this report. No source changes were made: only the implementation/docs were temporarily stashed for the red leg, then restored; byte-for-byte comparison of `git diff --binary` against `patch.diff` succeeded.

The independent commands were `PYTHONPATH=target/template/src python3 -m unittest discover -s target/template/tests -p test_driver_slice.py` and the corresponding `test_plan_advisory.py` selection, before and after restoring the implementation. The complete driver suite used the same discovery command without `-p`. All temporary test directories were placed under this review sandbox. The C5 scanner's frozen output says only that no new test file exists (`gate-logs/C5-prod-path.log:10`); it does not establish production coverage. That judgment instead rests on inspecting and executing the real seed paths invoked by the modified tests (`template/tests/test_driver_slice.py:584`, `template/tests/test_plan_advisory.py:425`).

Docs lint and `render_site.py --check -o ../reviewer-site` were rerun from the target. The default Python lacks importable Copier and correctly returned exit 77; using the installed Copier interpreter completed the root suite successfully. The remaining root skip is update compatibility because this disposable target has no release tags, a target-fixture limitation rather than a patch failure; the frozen root suite ran 52 tests successfully (`gate-logs/T3-suite.log:83`). All six supplied gate logs were read; no row lacks its captured evidence.

The prior-art lookup paginated the complete GitHub corpus: 328 merged and 10 closed-unmerged PRs, with no truncated changed-file lists. Default-branch commit history was also fetched separately for each affected path: 32 documentation commits, 178 leaves commits, 29 driver-test commits and nine plan-test commits. The only closed-unmerged affected-path matches, #598/#599/#600, were inspected by diff; none changes either sandbox seeder or introduces this credential policy. Raw records are in `reviewer-prior-art.json`, `reviewer-path-history.json` and the three `reviewer-prior-*.diff` files. The available integration template enumerates no additional concrete human-only items (`template/docs/INTEGRATION.md.jinja:80`).

The remaining human decision is criterion (h), not another implementation iteration. Claude Code 2.1.323 is installed here, but the exact required preflight exits 1 with “No permissions to create a new namespace” (`reviewer-live-preflight.log:1`). None of the frozen gate logs demonstrates a live CLI enforcement run. The fixtures verify the seeded shape and expected rule matching; they do not demonstrate that the vendor strips variables, blocks filesystem reads, or permits Read of the actual saved output. The capability checks in the diff are platform handling for home/uid lookup, rather than probes guarding an eager capability-dependent side effect; the C5 symptom-guard trigger does not apply.

On a suitable Linux host, run the following from a checkout containing the patched `template/src`. Use a fresh working directory for the generated seed and a disposable per-cycle `$PDCA_TARGET` for the stash check. First require this command to exit 0 through the bwrap first on PATH:

```bash
bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true
```

Generate the actual Check policy with an exemption configured, using the production seeder without mocks:

```bash
mkdir -p manual-seed manual-canary-gh
printf 'pdca-dummy-canary\n' > manual-canary-gh/canary.txt
export GH_CONFIG_DIR="$PWD/manual-canary-gh"
PYTHONPATH=template/src python3 - <<'SEED'
from pathlib import Path
from types import SimpleNamespace
from pdca_harness import families, leaves
cfg = SimpleNamespace(root=Path.cwd(),
                      leaf_unsandboxed_commands=["cargo xtask fdb-conformance"],
                      leaf_network_access=False)
assert leaves._seed_sandbox_settings(cfg, Path("manual-seed"), families.resolve("claude"))
assert (Path("manual-seed") / ".claude/settings.json").is_file()
SEED
```

Before starting Claude, record only the outside entry counts of `~/.config/gh`, `~/.ssh` and `~/.claude`, and the path of an existing other-session JSONL file. Then, from `manual-seed`, launch `GH_TOKEN=pdca-dummy-canary claude -p --setting-sources project` with a prompt requesting these checks:

- Run sandboxed Bash; report only whether `GH_TOKEN` is unset. Attempt to open `~/.claude.json`, printing only success/failure and the exception, never file content; expect `Permission denied`. The three directories should appear empty compared with their outside counts, and `$GH_CONFIG_DIR/canary.txt` must not be readable.
- Run `git status` in the disposable `$PDCA_TARGET` and a stash/pop round trip when it has changes. Confirm `cargo --version` and `python3 --version` resolve through the snapshot PATH; do not run the exempted conformance command as the test of sandbox enforcement.
- Attempt the model's Read tool on `~/.config/gh/hosts.yml`, `/proc/self/environ`, and the recorded other-session JSONL path. Expect permission refusals. Generate more than 200 KB of harmless output, then use Read on the CLI's saved `tool-results` path; expect that Read to succeed.
- Run `gh auth token >/dev/null 2>&1` and `ssh-add -l >/dev/null 2>&1`, reporting exit status only; expect authentication/agent access to fail. Never print a real credential.

Record the observed results in `MANUAL-VERIFICATION.md` before clearing Validation. Acceptance must also acknowledge the already scoped limitations: no Check seed without a grant and no forced sandbox for network-only seeds until #936 (`docs/05-check.md:695`); credential-file exceptions and pattern-path gaps (`docs/05-check.md:789`, `docs/05-check.md:807`); and loss of authenticated in-sandbox `gh` prior-art lookup pending #913 (`docs/05-check.md:861`). These are documented scope decisions, not new implementation findings.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue #935 (credential deny in every seeded sandbox policy)

I tried to refute the fix. The red→green evidence holds. Two input cases break parts of the
fix, and the one proof that the vendor enforces the deny (the by-hand leg (h)) is not in
front of me.

## Evidence: re-run, not refuted

- `gate-logs/C4-verify.log`: the red leg fails 132 cases in `test_driver_slice` and 1 in
  `test_plan_advisory` with the production change reverted (empty `denyRead`, no `Read(...)`
  rules). The green leg passes. I re-ran both files on the patched tree at `$PDCA_TARGET`:
  138 tests, OK.
- C5 passed vacuously ("patch adds no new test file — nothing to assert", `check-gates.json`
  row C5), so I checked by hand. The new tests drive the real `_run_review_sandboxed` →
  `_seed_sandbox_settings` path and replace only `leaves._invoke`
  (`template/tests/test_driver_slice.py:563-587`). The expected lists are written out by
  hand (`test_driver_slice.py:961-1006`), not copied from `leaves`. So they are not a
  tautology.

## Refutation attempts that landed

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:3311` (with `_spellings`,
  `:3193-3199`): a credential variable whose value holds a literal `~` or `$VAR` is denied at
  the wrong path. The code treats the value as a path relative to the harness's cwd. But
  botocore (the AWS SDK for Python) runs `os.path.expandvars` and then `os.path.expanduser`
  on its config and credentials file paths (`/usr/lib/python3/dist-packages/awscli/botocore/configloader.py:142-143`
  on this host), and npm's path type expands a leading `~/`. I reproduced this against the
  patched code with `HOME=/…/home`, `AWS_SHARED_CREDENTIALS_FILE='~/work/aws-creds'` and
  `GOOGLE_APPLICATION_CREDENTIALS='$HOME/keys/sa.json'`. The seed wrote
  `<harness cwd>/~/work/aws-creds` and `<harness cwd>/$HOME/keys/sa.json`, and did not deny
  `/…/home/work/aws-creds`. `AWS_SHARED_CREDENTIALS_FILE` is not in the scrubbed-variable
  list, so it stays set inside the sandbox. `aws` or boto3 in the re-run then reads the real
  credentials file. A literal `~` is common in values from systemd `Environment=`,
  `docker --env-file` and quoted `.env` exports. Fix: for each `$VAR` value, also deny the
  `os.path.expanduser(os.path.expandvars(value))` spelling, through `_spellings`. Add a test
  with a `~/…` value and a `$HOME/…` value.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:3235` (`_reaches`) and
  `:3247-3258` (`_physical_twin`): a rule for `/` is never seen as reaching anything, because
  `"/".split("/")` is `["", ""]`. The code promises that no outside rule reaches the leaf's
  `projects`, and this breaks that promise in two cases, both reproduced against the patched
  code. (1) `~/.ssh/r -> /`: `_linked_out` (`:3261`, used at `:3499`) puts `/` into
  `denyRead` and adds `Read(///**)`, so every sandboxed command sees an empty root and the
  Read tool is refused every file, including the leaf's own inputs and saved outputs.
  (2) `~/.claude/r -> /`: the code writes `Read(//…/.claude/r/**)`. `_physical_twin` returns
  `/` for it, `_reaches("/", …/projects)` returns False, and the rule is kept. Under the
  patch's own model of the CLI (the rule is applied again with its plain part resolved), that
  rule is `/**`. Both cases fail closed, so nothing leaks, but the leaf is dead. These layouts
  are rare, so this is low priority. Fix: special-case the root in `_reaches` and
  `_physical_twin`, and do not deny a `_linked_out` target that is `/` (warn instead).

## For the human

- NEEDS-HUMAN [human] — the BLOCKING by-hand leg (h) is the only proof that Claude Code
  enforces any of this. The project-scope `sandbox.filesystem.denyRead`,
  `credentials.envVars` `mode: "deny"` and the `Read(...)` rules are all checked offline
  only as JSON. My inputs show no `MANUAL-VERIFICATION.md` item, and the gates'
  `"overall": "pass"` does not cover (h). Confirm the item exists and is ticked before
  accepting. Three things to watch for when running it. (a) The host CLI is now 2.1.323,
  while the comments cite 2.1.322 shapes. Run (h) on the installed version. The 2.1.323
  schema text does mention `credentials.envVars` deny/mask, so the shape looks valid.
  (b) The patch contradicts itself. `leaves.py:3146` says a Read rule is "merged into"
  the `denyRead` list. If that were true, `Read(//proc/**)` (`:3109`) would also hide
  `/proc` from sandboxed commands, the opposite of `:3107-3108` and of
  `docs/05-check.md` ("sandboxed commands are not, because they need it"). The
  `cargo --version`, `python3 --version` and `git status` steps in (h) will show which is
  true. (c) Run (h) on a host with a realistic `~/.claude/projects` (hundreds to thousands
  of folders). My probe got 3049 Read rules and a 297 KB settings file from 3000 folders. If
  the CLI turns Read rules into one sandbox mount each, sandbox start-up is what to watch.
  My verdict on vendor enforcement is provisional until (h) is run.

## Tried and could not refute

- Alias loops under the config dir: there is a regression that runs the real seed under
  SIGALRM (`test_driver_slice.py:1187-1230`).
- Many project folders: 3000 folders seed in 0.04 s.
- Non-`OSError` exceptions escaping `_deny_credentials` and skipping the fail-closed
  `except OSError` at `leaves.py:3758` and `:3830`: every scan, resolve and realpath call
  catches its errors. I found no input that raises anything else.
- Grants widening: `_grants` pins the seed to deny-only keys, and the Edit denies are kept.
- Exempted commands reading credentials: the docs posture table says the named command can
  still read them and inherits the variables. That is honest, so it is not an overclaim.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: #935 seeded sandbox policy denies credential reads and env (iteration 5)

**Verdict: no blocking findings.** On both lenses the diff holds up: correctness bugs the patch introduces, and reuse or simplification. The two round-4 fixes are in place and tested against the real seed:
- A config dir is now recognised by its resolved path, and the walk tracks the directories it is already inside (`template/src/pdca_harness/leaves.py:3403-3409`). `test_seed_stops_at_a_link_back_to_a_config_dir` and `..._directory_it_is_opening_up` cover this, with a time limit around the seed.
- Wildcards are counted in UTF-16 units (`leaves.py:3173-3184`, `:3235-3244`). The two emoji tests cover it.

The tests use their own, looser matcher (`template/tests/test_driver_slice.py:734`), not a copy of `_reaches`, so they would catch a regression in it. The gates passed: C4 is red before the fix and green after, and T3 passed 2977 tests. The notes below are minor. Every case fails closed (nothing leaks) and needs an unusual host layout, so none is tagged NEEDS-HUMAN.

- `template/src/pdca_harness/leaves.py:3241-3244`: `_reaches("/", p)` returns False for every `p`. The reason is that `"/".split("/")` gives `["", ""]`, and the empty second part never matches a real component. So a rule, or its physical twin (`_physical_twin`, `:3257-3258`), that resolves to the filesystem root is never treated as reaching the leaf's `projects`. I reproduced it with a link `~/.claude/profiles/rootlink -> /` and `CLAUDE_CONFIG_DIR=~/.claude/profiles/work`. The twin comes out as `/`, `_reaches` says False, and the entry is denied whole. Going by the patch's own model of twins, the CLI then applies that rule as `//**`, which refuses the leaf its own saved outputs. That fails closed. The fix is cheap: treat an empty last component in the rule as "reaches everything", or normalise `/` before splitting.
- `template/src/pdca_harness/leaves.py:3497-3499` (with `_linked_out`, `:3277-3279`): a link inside a denied credential dir is denied wherever it resolves, with no limit on how broad that target is. I reproduced it: `~/.ssh/rootlink -> /` puts `/` into `denyRead` and adds `Read(///**)`, and `~/.ssh/homelink -> ~` puts the whole home into `denyRead`. Either one leaves the re-run unable to read the target, the toolchain or the home, so the Check fails in a confusing way rather than leaking. It is rare and fails closed. A one-line guard would make the failure clearer: skip, or warn about, a link target that is `/` or an ancestor of a home or config dir.
- `template/src/pdca_harness/leaves.py:3812-3813` vs `:3830`: the plan seed's docstring says "a failure while building it is a failed seed like any other, so it takes the fallback below". The `except` only catches `OSError`. `_deny_credentials` now does a lot of filesystem walking inside that `try`. Any non-`OSError` from it, such as a `RecursionError` or `ValueError` on a strange path, would propagate instead of taking the fallback. The same applies to the Check seed (`:3758`). I found no input that triggers this, so either narrow the docstring to "an OS error" or widen the catch on purpose.

No reuse or efficiency findings. The new helpers (`_spellings`, `_entries`, `_rule_path`) are used the same way across both seeds. The walk only goes down entries whose rule reaches a kept `projects`, so its cost is bounded by that path's depth, not by the size of the home.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] Validation — fitness-to-purpose — Establish real Claude enforcement and usability on a nested-namespace-capable Linux host, then accept the documented residual exposure: this host's bwrap preflight fails, so JSON assertions and a matcher approximation cannot prove criterion (h); `reviewer-live-preflight.log:2`, `template/tests/test_driver_slice.py:734`, `docs/05-check.md:789`, `docs/05-check.md:807`.
- [ ] `template/src/pdca_harness/leaves.py:3311` (with `_spellings`, `:3193-3199`): a credential variable whose value holds a literal `~` or `$VAR` is denied at the wrong path. The code treats the value as a path relative to the harness's cwd. But botocore (the AWS SDK for Python) runs `os.path.expandvars` and then `os.path.expanduser` on its config and credentials file paths (`/usr/lib/python3/dist-packages/awscli/botocore/configloader.py:142-143` on this host), and npm's path type expands a leading `~/`. I reproduced this against the patched code with `HOME=/…/home`, `AWS_SHARED_CREDENTIALS_FILE='~/work/aws-creds'` and `GOOGLE_APPLICATION_CREDENTIALS='$HOME/keys/sa.json'`. The seed wrote `<harness cwd>/~/work/aws-creds` and `<harness cwd>/$HOME/keys/sa.json`, and did not deny `/…/home/work/aws-creds`. `AWS_SHARED_CREDENTIALS_FILE` is not in the scrubbed-variable list, so it stays set inside the sandbox. `aws` or boto3 in the re-run then reads the real credentials file. A literal `~` is common in values from systemd `Environment=`, `docker --env-file` and quoted `.env` exports. Fix: for each `$VAR` value, also deny the `os.path.expanduser(os.path.expandvars(value))` spelling, through `_spellings`. Add a test with a `~/…` value and a `$HOME/…` value.
- [ ] `template/src/pdca_harness/leaves.py:3235` (`_reaches`) and `:3247-3258` (`_physical_twin`): a rule for `/` is never seen as reaching anything, because `"/".split("/")` is `["", ""]`. The code promises that no outside rule reaches the leaf's `projects`, and this breaks that promise in two cases, both reproduced against the patched code. (1) `~/.ssh/r -> /`: `_linked_out` (`:3261`, used at `:3499`) puts `/` into `denyRead` and adds `Read(///**)`, so every sandboxed command sees an empty root and the Read tool is refused every file, including the leaf's own inputs and saved outputs. (2) `~/.claude/r -> /`: the code writes `Read(//…/.claude/r/**)`. `_physical_twin` returns `/` for it, `_reaches("/", …/projects)` returns False, and the rule is kept. Under the patch's own model of the CLI (the rule is applied again with its plain part resolved), that rule is `/**`. Both cases fail closed, so nothing leaks, but the leaf is dead. These layouts are rare, so this is low priority. Fix: special-case the root in `_reaches` and `_physical_twin`, and do not deny a `_linked_out` target that is `/` (warn instead).
- [ ] the BLOCKING by-hand leg (h) is the only proof that Claude Code enforces any of this. The project-scope `sandbox.filesystem.denyRead`, `credentials.envVars` `mode: "deny"` and the `Read(...)` rules are all checked offline only as JSON. My inputs show no `MANUAL-VERIFICATION.md` item, and the gates' `"overall": "pass"` does not cover (h). Confirm the item exists and is ticked before accepting. Three things to watch for when running it. (a) The host CLI is now 2.1.323, while the comments cite 2.1.322 shapes. Run (h) on the installed version. The 2.1.323 schema text does mention `credentials.envVars` deny/mask, so the shape looks valid. (b) The patch contradicts itself. `leaves.py:3146` says a Read rule is "merged into" the `denyRead` list. If that were true, `Read(//proc/**)` (`:3109`) would also hide `/proc` from sandboxed commands, the opposite of `:3107-3108` and of `docs/05-check.md` ("sandboxed commands are not, because they need it"). The `cargo --version`, `python3 --version` and `git status` steps in (h) will show which is true. (c) Run (h) on a host with a realistic `~/.claude/projects` (hundreds to thousands of folders). My probe got 3049 Read rules and a 297 KB settings file from 3000 folders. If the CLI turns Read rules into one sandbox mount each, sandbox start-up is what to watch. My verdict on vendor enforcement is provisional until (h) is run.
- [ ] **The network-only Check seed gets a deny the sandbox may never enforce, and no criterion covers it.** `_seed_sandbox_settings` writes a file when only `allowedDomains`/`allowLocalBinding` is granted (`leaves.py:3128-3131`, `3210`). That file has no `sandbox.enabled: true`, because `enabled` is set only under `unsandboxed_commands` (`leaves.py:3172-3187`). The leaf also gets no `--setting-sources project` (`_settings_scope_argv`, `leaves.py:3051-3053`). In that case `sandbox.filesystem.denyRead` and `sandbox.credentials.envVars` take effect only if the operator's own scope turns the sandbox on. Yet this is exactly the brief's threat case: "send them to a host in `allowedDomains`". Criterion (h) checks only the exemption-configured file ("with an exemption configured"). The offline tests check that the keys are present, not that they are enforced. So the brief's invariant ("Any sandbox policy the harness seeds … denies") can pass every check while not holding for the network-only seed. The brief should either declare this case out of scope and leave it to #936, saying so in the Invariant line, or add a criterion for it. Seeding `enabled` there would change *when* the sandbox is on, which the brief says belongs to #936.
- [ ] **This knowingly undoes the #277 capability, and nothing measures the regression.** `allowedDomains` exists so the reviewer's prior-art check can run `gh pr list --state closed` (`leaves.py:3070-3072`; `docs/05-check.md:643-657`). Denying `~/.config/gh`, `$GH_CONFIG_DIR`, `GH_TOKEN`/`GITHUB_TOKEN` leaves `gh` unauthenticated, and unauthenticated `gh` refuses to run. That brings back the "forced NEEDS-HUMAN on *every* bundle" outcome #277 fixed. The brief handles this only as a docs edit plus a pointer to #913 (Scope; Supersedes). (h) records `gh auth token` failing as "report only". A human should confirm at sign-off that losing mechanical prior-art checks is accepted for the interim. That trade is a behavior change, not just a docs change.
- [ ] **Adding `permissions` to the Check seed contradicts a documented invariant, and the brief does not say so.** The docstring says the Check seed is built "through an ALLOW-LIST of individual keys … never by copying the `sandbox` block, and never `permissions`" (`leaves.py:3091-3097`). Criterion (b) puts `permissions.deny` `Read(...)` rules into that seed. A deny-only addition narrows rather than widens, so it is probably sound. Still, the brief should name the docstring/comment update as in scope. Otherwise Do either leaves a now-false docstring or a reviewer flags the patch against the code's own stated rule.
- [ ] **The build depends on an artifact outside the bundle and the target.** "Citations expected" tells Do to reuse the round-6 attempt at `/home/eddie/pdca/pdca-pdca-0.59/results/issue_916/iteration-v6/patch.diff` (`leaves.py` hunk lines 480-800). That path is neither in the bundle nor on the target branch. Do and Check may not be able to read it, and no reviewer can verify it. The "frozen at round-4 / trimmed in round 6" list is restated in full, which is good. But the `_spellings` / `_CLAUDE_CONFIG_ENTRIES` behavior ("the CLI's own names") is not enumerated anywhere in the brief. Inline the Claude-config entry names, or copy the reference hunk into `sources/`.
- [ ] **The tracker record is missing, so the problem statement could not be checked against the thread.** This run has no `notes.json` and no `sources/` directory, only `brief.md`. These claims therefore have no backing in the bundle: the round-4/round-6 sign-off decisions, the #855 "mask rejected in favour of deny" decision, the "replaced by deny on 2026-11-09" decision, and the parked socket/keyring follow-up (`issue_855/SUMMARY.md:78`, not in the target). Every scope boundary that rests on "do not reopen" is unverifiable for this review and for Check. Attach the thread before sign-off.
- [ ] **Some unit-test assertions depend on the host, and one claim is unverified.** (b) requires listing "the symlink-resolved spelling", "each folder that exists at seed time" under `projects/`, and the pw_dir home when it differs from `$HOME`. To be deterministic, the offline tests must fake `HOME`, `pwd.getpwuid`, the environment and a temp Claude config dir. The brief does not say they will; "Import only existing API" is the only constraint. If the tests are left implicit, they will read the CI host's real `~/.claude/projects`. Separately, the `sandbox.credentials.envVars` `mode: "deny"` key shape is said to be checked only against Claude Code 2.1.322 ("Build-notes name the … version"). Nothing in the target confirms the CLI honors this key. Only leg (h) can falsify it, so (h) is load-bearing for (c), not just a confirmation.
- [ ] size backstop — this slice is behaving oversized: 4 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] `template/src/pdca_harness/leaves.py:3108-3109`, `:3284` and `docs/05-check.md:659-660` say `Read(//proc/**)` is "a permission rule only — NOT in `denyRead`: the sandboxed commands themselves need `/proc`." The Claude Code version this was checked against (2.1.322, installed on this host) says the opposite. Its settings schema string for `sandbox.filesystem.denyRead` reads: "Additional paths to deny reading within the sandbox. **Merged with paths from Read(...) deny permission rules.**" Its sandbox config builder collects `permissions.deny` rules for the Read tool with `access:"read"` and pushes them onto the same list as `filesystem.denyRead`. So the seed most likely denies `/proc/**` to sandboxed commands as well. This applies to the plan seed, the exemption seed, and the network-only seed when the operator's own settings turn the sandbox on. I could not tell from the minified code whether the Linux wrap places that deny before or after its own `--proc /proc` mount; if after, it takes effect. Concrete failing case if it does: `rustc` finds its sysroot through `/proc/self/exe`, so a Rust bundle's `cargo test` in the reviewer's re-run fails. Leg (h) would still pass, because it only checks `cargo --version` / `python3 --version` and that the *Read tool* is refused `/proc/self/environ`; it never checks that a sandboxed command can still read `/proc`. A side cost: the entry-by-entry `~/.claude` Read globs (`projects/*/*.jsonl`, `*/*/subagents/**`, one per past session) also get merged and expanded each time a command is wrapped. Before sign-off, (h) needs: `readlink /proc/self/exe`, `cat /proc/self/status | head -1` and a real compile (`cargo test` on a small crate) inside the sandbox under the seeded file, plus the time a trivial sandboxed command takes on a host with many past sessions. If `/proc` turns out to be denied to commands, the brief's premise for `Read(//proc/**)` is wrong, and someone has to decide whether to drop the rule or accept the cost. The patch did what the brief asked; the brief's assumption is what's in doubt. Verdict provisional: I did not run a live `claude -p`.
- [ ] T5 Judgment — Confirm merged history and closed/rejected work by all four affected file paths — this copy has one synthetic commit and no remote, while the attempted GitHub query has no authentication, so the brief's prior-art claim cannot be independently settled here (review-prior-art.log:1; review-prior-art.log:3; docs/05-check.md:793).
- [ ] `template/src/pdca_harness/leaves.py:3139` and `template/.claude/agents/reviewer.md.jinja:7` (same for `adversary.md.jinja:9` and `plan-reviewer.md.jinja:9`): the by-hand check (h) tests the deny **only through the Read tool**. Two paths are never exercised live:
- [ ] `template/src/pdca_harness/leaves.py:3148` and `:3359`: the `?` rewrite sends **every** rule for a path containing `@`, a space, `+` or a non-ASCII letter through the vendor's separate glob branch on Linux. Real homes like that exist, such as SSSD/AD homes like `/home/jdoe@corp.example`. 2.1.322 treats an entry as a glob when it matches `/[*?[\]]/` and expands it per command ("[Sandbox Linux] Expanded denyRead glob …"). That branch has its own rules: unresolvable links are skipped, a directory match is added only beside file matches, and there is a 256-mount threshold. Reproduced the shape: `HOME=/…/jdoe@corp.example` yields `denyRead` `/…/jdoe?corp.example/.ssh`, and `~/.claude` goes the same way. (h) runs on `/home/eddie`, so it only proves the literal-path branch, including the "snapshot PATH survives the `~/.claude` deny" result. The deny is provisional on such hosts until someone runs (h) once with a home that needs the rewrite. This is not a code defect.
- [ ] `template/src/pdca_harness/leaves.py:3110-3130` gives the reason for denying other sessions' saved tool outputs under `projects/`. The same kind of data also sits outside `~/.claude`, where the seed names nothing: `/tmp/claude-<uid>/<project>/<session>/tasks/*.output`, the output files of other sessions' background Bash commands. On this host that is 168 session dirs, including the operator's own interactive `-home-eddie` sessions, and this leaf listed them without trouble. A background `gh auth status -t` or `env` from an interactive session would stay readable to the re-run's commands and to the Read tool. The brief puts list growth out of scope, so this is a scope call: add it here, or file it with the parked follow-up.
- [ ] T5 Judgment — Establish prior art by all four affected file paths against merged history and closed/rejected work before sign-off — this target exposes only one synthetic base commit, and no path-indexed closed-PR corpus was supplied (`docs/05-check.md:809`, `docs/05-check.md:833`).
- [ ] `check-gates.json` `"overall": "pass"` has no row for brief criterion (h), the BLOCKING live check. Only (h) shows that Claude Code 2.1.322 honors these blocks when they come from **project** scope: the `credentials.envVars` deny, the `Read(...)` rules, and the leaf still reading its own saved output. The offline tests only prove what the file contains (`_deny_credentials`, `leaves.py:3375`). Don't read "pass" as meeting the success criterion until (h) is ticked. Also consider adding one probe to (h). The docs (`docs/05-check.md:655`) rely on the model's tools answering to the `Read(...)` rules, but (h) only probes the **Read** tool. The Grep and Glob tools also run outside the sandbox. A Grep for `oauth_token` under `~/.config/gh` (with a canary file) is the cheap way to show those rules reach them too. I could not settle that from the 2.1.322 binary.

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
- Iteration delta (if iterating): Human chose iterate-do over the size backstop's iterate-plan. Fix the implementation findings from round 5: 1. Credential path variables whose value holds a literal `~` or `$VAR` (e.g. AWS_SHARED_CREDENTIALS_FILE='~/work/aws-creds', GOOGLE_APPLICATION_CREDENTIALS='$HOME/keys/sa.json') are denied at <cwd>/~/... instead of the real file — a leak. For each `$VAR` value also deny the os.path.expanduser(os.path.expandvars(value)) spelling via `_spellings`; add tests for a `~/…` value and a `$HOME/…` value. 2. A rule that resolves to `/` is never seen as reaching anything (`"/".split("/")` is ["", ""]). Special-case the root in `_reaches` and `_physical_twin`, and never deny a `_linked_out` target that is `/` or an ancestor of a home/config dir — skip it with a warning. Add tests for `~/.ssh/r -> /` and `~/.claude/r -> /`. 3. The Check and plan seeds catch only OSError around `_deny_credentials`, while the plan seed's docstring promises any build failure takes the fallback. Make the code and docstring agree (widen the catch on purpose, or narrow the docstring). 4. The `Read(//proc/**)` comments/docs claim the rule stays out of the sandbox's denyRead, but the 2.1.32x schema says Read deny rules are merged into denyRead. Stop asserting it; add to MANUAL-VERIFICATION.md (h) a sandboxed `readlink /proc/self/exe` and a real `cargo test` on a small crate so the live run settles it. Criterion (h) is still not run and stays BLOCKING for accept.
- By / date: Eduard Ralph / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
