# Build notes — issue #917, iteration 6: the two gaps from the iteration-5 sign-off

This file is withheld from the reviewer and is for the human at sign-off.

## What this iteration does

The iteration-5 sign-off ruling (brief.md, "Iteration 5 — carry-forward") kept v5's production change and asked for two fixes, which override the brief where they conflict:

1. **`DoctorNestedUserns`** (`template/tests/test_leaf_sandbox_install.py`, cb3131b :1081-1162). Add a `posture_reason` to `_EXEMPTION`, so that only the nested-namespace row can make rc 1. Clear `NODE_OPTIONS` / `CLAUDE_CODE_RESTRICTED` in `setUp`, as `SandboxDeps` does.
2. **`_plan_leaf_posture` under `CLAUDE_CODE_RESTRICTED`** (v5 doctor.py :336-346). A claude plan advisory must not read OK while that variable is set. Make it MISSING, required, naming the variable, as the refused Check leaf is. Add a test. Use only existing leaves API; no `leaves.py` change.

Everything else in `patch.diff` is v5's patch, unchanged, per "Keep unchanged: the --strict-on-WARN contract, the instance-wide posture_reason, and all other scope". The delta against `iteration-v5/patch.diff` is exactly:
- the two fixes;
- three sentences that keep the docs, template and config comment in step with fix 2;
- the post-image `index` hashes and hunk offsets those edits shift.

Both patches carry the same cb3131b headers for `docs/08`.

## Target and base

- **Target:** eduralph/pdca-harness @ `main` = `cb3131b`. Every `leaves.py` line cited below is cb3131b's.
- **The harness's worktree is the stack base `0eb5675`, not cb3131b.** That base is `5f11cf1` plus the pdca-integrate merges of #932 and #950.
  - Every file the patch touches has a pre-image blob identical to cb3131b's. I checked all 9 `index` lines against `git rev-parse cb3131b:<path>`.
  - `docs/08` is the one touched file that differs on the stack base. #932 changes it from line :455 down; my hunk is at :397-409.
  - So `patch.diff`'s `docs/08` header names cb3131b's blobs: `index 6cfe788..92afd85`. I computed the post-image hash of cb3131b's file plus the hunk; it matches v5's header. A diff taken on the stack base would read `e28c04f..89115ab` there instead; the hunk text is the same.
- **Built and verified on cb3131b content, as the ruling asks.**
  - I temporarily set #932's 8 files to their cb3131b versions in the worktree, with my `docs/08` hunk re-applied.
  - `git diff cb3131b` was then byte-identical to `patch.diff`.
  - I ran C4 and T3 on that tree (Evidence, below), and wrote the final `patch.diff` from it as `git diff cb3131b`, so every header names cb3131b's blobs.
  - I then restored the 8 files from `HEAD` and re-applied the hunk. The worktree is back to stack base + patch: `git diff HEAD` differs from `patch.diff` only in the `docs/08` `index` line, nothing is staged, and C4 passes there.

## The changes, item by item (patched line numbers; cb3131b + patch)

### Fix 2 — `template/src/pdca_harness/doctor.py`, `_plan_leaf_posture` (:336-358)

- **:350-352.** If the plan advisory's profile has a `settings_scope_argv` (so its runner would seed it) and `leaves._unconfinable_env(os.environ)` returns a reason, the row is `MISSING`, required, and a recorded `posture_reason` does not soften it.
- **The text** quotes `_unconfinable_env`'s own message: "the flow's environment sets \`CLAUDE_CODE_RESTRICTED\`, which stops Claude Code loading the seeded project settings; unset it for the flow". It names the variable, never its value (cb3131b leaves.py :4620-4626).
- **:348.** `leaves` is imported lazily, as the other doctor functions do (:82, :248, :267).
- **Why this is right, from the code on cb3131b:**
  - `_REFUSED_ENV` (leaves.py :4538-4542) is "the flow environment a confined leaf is refused under". `_check_leaf_confinement` refuses a confined Check leaf there (:4680-4681).
  - The plan runner never checks it. `_run_plan_advisory_sandboxed` (:6023-6090) seeds by `settings_scope_argv` alone (`_seed_plan_sandbox_settings` :5014).
  - That runner passes `--setting-sources project` iff the seed landed (:6065-6066). It spawns with `env = {"PDCA_TARGET": …}` (:6062) and no `drop_env`, through `_LeafHarvest.run` (:1046-1056) → `_invoke_leaf_resilient` (:837-901) → `_invoke` (:773). `_leaf_env` (:590-597) then lays that over this process's whole environment, both variables included.
  - So under `CLAUDE_CODE_RESTRICTED` the claude plan reviewer loads none of the seeded settings. With `--setting-sources project` it also drops the operator's user-scope sandbox. It runs with no sandbox and no deny, while v5's row said "plan seed: named-minimum deny".

### Fix 2 — test: `template/tests/test_doctor.py`, `SandboxDeps.test_posture_a_claude_plan_advisory_in_a_refused_environment_is_required` (:767-803)

- **Control first.** Each fixture (with and without a recorded reason) reads `OK` with rc 0 in a clean environment. A red below is therefore caused by the variable alone.
- **The fault.** For each of `NODE_OPTIONS` and `CLAUDE_CODE_RESTRICTED`, set in the real `os.environ`, with and without a reason:
  - the row is `MISSING`;
  - it names the variable in backticks;
  - the value never appears in the output;
  - rc is 1.

  Deps and probe are faked present (`_ready()`), so the posture row is the only thing that can fail the run.
- **Over-reach guard.** A codex plan advisory with a reason, under each variable, stays `WARN` with rc 0. Both variables bear on a claude seed, and codex has none.

### Fix 1 — `template/tests/test_leaf_sandbox_install.py`, `DoctorNestedUserns` (:1081-1101)

- **:1086-1087.** `_EXEMPTION` gains `posture_reason = "cargo xtask conformance needs the Docker socket"`. A comment says why.
- **:1093, :1098-1101.** `_REFUSED_ENV = ("NODE_OPTIONS", "CLAUDE_CODE_RESTRICTED")` is cleared in `setUp` with the same `mock.patch.dict(…, clear=True)` that `SandboxDeps.setUp` uses (test_doctor.py :278-286). `addCleanup` undoes it after the cells' own `_patch_path` patches, because cleanups run in reverse order.
- **On cb3131b**, `Config.load` ignores a `[leaves.sandbox]` key it does not know (config.py :660-677 reads only its two keys). So the class stays green there too. In C4's red leg the module ran 59 tests, all OK.

### Docs, template and config comment, kept in step with fix 2

- **`docs/05-check.md` :1269-1272.** A claude plan reviewer under either variable stays `MISSING` whatever the reason says, with a link to the trust boundary (#the-leaf-sandbox, whose :926-929 names those two variables), and the fix: "Unset the variable for the flow".
- **`template/pdca.toml.jinja` :924-926.** The `posture_reason` comment names the same exception.
- **`template/src/pdca_harness/config.py` :256-258.** The field comment names the same exception.

## Decisions, and the alternatives ruled out

1. **Both `_REFUSED_ENV` variables, via `_unconfinable_env`, rather than `CLAUDE_CODE_RESTRICTED` alone.** The ruling names `CLAUDE_CODE_RESTRICTED` and says "as the refused Check leaf is". The refused Check leaf is refused by `_unconfinable_env`, for either variable.
   - **Reading the API:** calling it is reading the existing leaves API, as the ruling requires. Checking one name means hard-coding a subset of `_REFUSED_ENV` in doctor: one more line, `os.environ.get("CLAUDE_CODE_RESTRICTED")` plus `leaves._REFUSED_ENV[...]` for the text. That re-derivation goes stale the day the table grows.
   - **`NODE_OPTIONS` on its own merits:** docs 05:926-929 puts any `NODE_OPTIONS` outside the harness's trust boundary ("any value: a list of safe ones would be a denylist", leaves.py :4540-4541). A row saying "named-minimum deny" there would claim what the harness itself refuses to claim for a Check leaf.
   - **The brief's fail-closed rule** also covers it: "a leaf whose posture the doctor cannot show is confined … is MISSING".
   - **Cost:** a benign `NODE_OPTIONS` (say `--max-old-space-size`) now fails a claude plan advisory's row too. The claude reviewer is already refused for the same variable, so the operator has to unset it anyway.
   - **If you want `CLAUDE_CODE_RESTRICTED` only,** it is a 3-line change to :350-352, plus removing `NODE_OPTIONS` from the new test's loop.
2. **Not softened by `posture_reason`.** I read "as the refused Check leaf is" as also meaning "with or without a reason" (the brief's refused rule).
   - The reason is instance-wide and is recorded for a configured posture, such as this instance's codex `network_access`. Letting it accept a flow variable that undoes a seed's guarantee would turn a stale flow environment into a WARN that nobody chose.
   - The remedy is to unset the variable, which the row says.
   - The test pins this (MISSING and rc 1 with a reason). If you rule otherwise, the change is to route this case through `_posture(...)` instead of returning early.
3. **Only plan leaves that have a seed (`settings_scope_argv`).** Both variables bear on a seed. A codex plan advisory has none and is already `MISSING`/`WARN` for "no read deny", which the codex control in the test pins.
   - "Has a seed" also covers a custom family whose `[families.<name>]` declares a `settings_scope_argv`. Such a family is seeded exactly as claude is (leaves.py :5014), and the seed is a Claude Code settings file. Doctor cannot show it loads under these variables either, so the row fails closed.
   - The docs say "claude plan reviewer" because that is the shipped case.
4. **`_sandbox_expected`'s plan branch is left unchanged** (patched doctor.py :395-398; brief: "The existing unconditional plan-advisory branch … stays").
   - Under `CLAUDE_CODE_RESTRICTED`, the claude plan advisory's `bwrap` / `socat` rows still print, although its seed would not load.
   - **Not changed because:** the run already fails on the posture row, and those deps are exactly what the leaf needs once the operator applies the row's fix, so the rows give the next step early.
   - **The cost of changing it:** about 4 lines in `_sandbox_expected`, plus an asymmetry to explain against `NODE_OPTIONS`, under which the seed does load and its sandbox must start.
   - The test does not assert on these rows either way.
5. **`DoctorNestedUserns` hard-codes the two names** rather than reading `tuple(leaves._REFUSED_ENV)`. The ruling says "as SandboxDeps does", and `SandboxDeps` hard-codes them (it imports only `doctor` and `Config`, per the brief). If the table grows, both classes go red visibly, not silently green.

## Evidence (red → green)

All runs used the project's gate scripts or the documented `unittest` invocation (the same command C4 uses), under `timeout`.

### Fix 1 — `DoctorNestedUserns` and the host environment

| tree | env | result |
|---|---|---|
| v5 patch (test unchanged) | `NODE_OPTIONS=--x` | 11 ran, **16 failures** (the ruling's finding, reproduced) |
| v5 patch (test unchanged) | `CLAUDE_CODE_RESTRICTED=--x` | 11 ran, **16 failures** |
| cb3131b production (v5 production hunks reverted) | either variable | 11 ran, OK, as the ruling says |
| this patch | clean / `NODE_OPTIONS` / `CLAUDE_CODE_RESTRICTED` | `test_doctor` + `test_families` + `test_leaf_sandbox_install`: **171 ran, OK** in each of the three |

### Fix 1 — the rc==1 assertion is bound to the probe

The assertion is `test_a_failing_probe_is_a_required_failure`: cb3131b :1159-1162, patched :1171-1174. I ran the class's own `setUp` and `_run` with `probe_rc` forced to each value:

| fixture | probe passes | probe fails |
|---|---|---|
| new `_EXEMPTION` (with `posture_reason`) | **rc 0** | rc 1; the only MISSING row is `nested user namespaces (bwrap)` |
| old `_EXEMPTION` (no reason) | rc 1 (posture row MISSING) | rc 1 |

With the old fixture, rc was 1 whatever the probe did, which is the over-determination the ruling describes. With the new one, the namespace row decides it.

### Fix 2 — the new test against the rejected approach

With v5's `_plan_leaf_posture` body restored in place and everything else unchanged, the new test gives **4 failures** (`'OK' != 'MISSING'`): one per variable, with and without a reason. Both controls pass. With the fix it passes.

### C4 (`engine/scripts/run-verify.sh`), on the final `patch.diff`

| tree | green leg | red leg | verdict |
|---|---|---|---|
| stack base `0eb5675` + patch | `test_doctor` 74 OK, `test_families` 38 OK, `test_leaf_sandbox_install` 59 OK | 32 failures, 9 failures, 59 OK; 0 load failures | `C4 PASS`, rc 0 |
| cb3131b + patch | 74 OK, 38 OK, 59 OK | 32 failures, 9 failures, 59 OK | `C4 PASS`, rc 0 |
| stack base + final `patch.diff` (after the comment-only edits below) | 74 OK, 38 OK, 59 OK | 32 failures, 9 failures, 59 OK | `C4 PASS`, rc 0 |

`test_doctor` has 32 red-leg failures (v5 had 31); the extra one is the new test.

`test_leaf_sandbox_install` stays green on the red leg by design: its change makes the class independent of the host environment and adds a key the base ignores. The red comes from the other two modules, and nothing failed to import.

### T2 (`run-docs-check.sh`)

- `lint_docs` OK.
- 72 pages rendered.
- Link audit OK; the new `#the-leaf-sandbox` link resolves.

### T3 (`run-suite.sh`) on cb3131b + patch

The only failure is the pre-existing one the ruling says not to chase.

- **Driver suite:** 3283 tests, 1 failure, 2 skipped. The failure is `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`family='claude', interactive=True`, `['PATH'] != []`).
- **Root suite:** 52 tests, 1 failure. It is `test_render_then_slice`, whose rendered instance's suite hit that same single failure (3283 tests, 10 skipped).
- **Same shape as iteration 5:** its T3 log has these two failing tests and no others (there 3310 tests, on the stack base, which carries #932's extra tests).

Three later edits are comment and docstring wording only, made while T3 ran:
- the config.py field comment;
- the last sentence of the `_plan_leaf_posture` docstring;
- one test comment.

They change no test outcome. After them I re-ran C4 (still `C4 PASS`, the same 32 + 9 red-leg failures) and the three-environment run (171 OK each).

### The brief's revert falsifiers

All four still go red on the C4 red leg (unchanged from v5):

| falsifier | test that goes red |
|---|---|
| codex + `network_access` | `test_posture_a_codex_reviewer_with_network_access_names_both` |
| claude without an exemption gets no deps rows | `test_a_confined_claude_reviewer_needs_the_deps_without_an_exemption` |
| a blank `posture_reason` passes silently | `test_a_non_string_or_blank_posture_reason_is_absent_and_reported` |
| a valid reason is absent from the output | `test_posture_a_recorded_reason_warns_and_is_not_required` |

## Forced refutation of my own tests

**(a) Genuine red? Yes.**
- With all production hunks reverted (C4 red leg, on both trees): 32 + 9 failures, 0 load failures.
- The new test is also red against the rejected v5 body: 4 failures, each `'OK' != 'MISSING'`, with its controls green.
- `DoctorNestedUserns`' change is not a production fix; it makes the class independent of the host environment. Its red is the v5 test code under either variable (16 failures), green with this patch in all three environments.
- Its rc==1 assertion is shown to be falsifiable: rc 0 when the probe passes.

**(b) Production path? Yes.**
- The new test writes a real `pdca.toml`, loads it with `Config.load`, and runs the real `doctor.run`.
- That reaches the real `_plan_review_leaves` → `leaves._advisory_leaf` → `_plan_leaf_posture` → `leaves._unconfinable_env`, which reads the real `os.environ` (the variable is set with `mock.patch.dict`).
- Only host probes are faked: `_have` for `bwrap`/`socat`, and `_nested_userns_probe`.
- `DoctorNestedUserns` runs the real `doctor.run` against the real `leaves._check_leaf_confinement`, faking only the probe's `subprocess.run` and `_have`, as on cb3131b.

**(c) Fixture includes the fault? Yes.**
- The new test's fault is the real variable in the real environment, on a real command-mode claude plan advisory. Both variables are covered, each with and without a recorded reason. The codex leaf is included as the no-seed case.
- For fix 1 the fault is the host environment itself. The red runs set each variable in the runner's environment rather than curating it out.

## Commit-readiness

- **Hooks.** The target's hooks (`.pre-commit-config.yaml`) are `forbid-machine-local-files` plus two gitleaks hooks. There is no formatter and no Python linter in the hooks or in `.github/workflows`.
- **`forbid-machine-local-files`:** none of the 9 paths matches its regex.
- **gitleaks:** I ran the hook's own pinned build from the pre-commit cache (rev `83d9cd68` = v8.30.1) as `stdin --no-banner --redact --ignore-gitleaks-allow` over each changed file's content and over `patch.diff`. rc 0, "no leaks found", for all 10.
- **Line width:** no added Python line exceeds 100 columns.

## Residual notes for the human

1. **A slip on my side, harmless to the gates.** My first C4 run wrote its log to `.git-c4.log` in the worktree root (untracked). I did not delete it; the rules forbid rm-style cleanup. It is not in `patch.diff`, and `worktree.py` :260/:330 (`reset --hard` + `clean -ffdxq`) sweeps it when the driver rebuilds base + `patch.diff` for the gates.
2. **The T3 publisher PATH failure is pre-existing; I did not chase it, per the ruling.** The test is `test_publisher_git_check_asks_with_the_environment_the_leaf_gets`.
3. **The visible behaviour change at upgrade is v5's, unchanged.** `pdca doctor` exits 1 for an instance with a command-mode codex or gemini Check/plan leaf, or a claude exemption, until `posture_reason` is recorded. This instance's codex reviewer is one. New in this iteration: a flow environment with `CLAUDE_CODE_RESTRICTED` or `NODE_OPTIONS` now also fails a claude plan advisory's row, as it already refused a claude reviewer.
4. **The tracker body still needs its descope annotation** before publish: the posture record and §6/§5 items were dropped by ruling. That is a publish or human step.

No external dependency beyond the brief's (none) was needed; nothing to declare for §6.
