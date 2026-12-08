# Result — issue 1030 / builder-sandbox-claude-seeded-policy

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: In the gated suite, with a faked builder. The fixture is restated here so the brief does not strand on child-1's: `leaves._invoke_leaf_resilient` monkeypatched to record `workdir`, `extra_argv`, `env` and a call count, and `driver.advance` from PLANNED in a lane. For a claude-family command builder:
  - **cwd.** `workdir` is the Do output directory. It is not `cfg.root`, not under it, and not the bundle, with or without a worktree.
  - **`cwd_discovery` families.** The branch at `leaves.py:3218` keys on `profile.cwd_discovery`. After this change every `cwd_discovery = true` builder runs from its Do output directory, never `cfg.root`. Only the claude family gets the seed and sandbox below. A non-claude `cwd_discovery = true` family (user-declared, as in `test_families.py:76-81`) gets no `.claude/` seed and prints child-1's unconfined line once. Cell: a `mycli` family with `cwd_discovery = true` → `workdir` = the output directory, and one line containing `ran unconfined` and `mycli`.
  - **Seeded files.**
    - The workdir holds a seeded `.claude/agents/builder.md`, so `--agent builder` resolves.
    - **Guard hook.** If the instance ships `.claude/hooks/builder_guard.py`, it is seeded too, and the hook registered at `$CLAUDE_PROJECT_DIR/.claude/hooks/builder_guard.py` (`template/.claude/agents/builder.md.jinja:19`) resolves to the seeded copy.
    - **An instance rendered with `ship_merge_guard = false`** (`copier.yml:34`) has no guard file, and its `builder.md` registers no hook (`builder.md.jinja:10-20`). Nothing is seeded in its place and Do proceeds. Cell.
    - **Fail closed on missing sources.** Do raises before launch (call count 0) when `cfg.root/.claude/agents/builder.md` is missing, or when the instance's `builder.md` names the guard hook but the guard file is missing. One cell each. The seed copies files as `_seed_sandbox_agents` does (`leaves.py:3700`). It does NOT copy that function's best-effort error handling: a copy error raises.
  - **Settings.** The workdir also holds a `.claude/settings.json` with `sandbox.enabled = true`, `sandbox.allowUnsandboxedCommands = false` and `sandbox.failIfUnavailable = true`.
  - **Read access to the bundle.**
    - The seed's `permissions.allow` holds the read-only tools `Read`, `Grep` and `Glob`, unscoped, as the template's own settings do (`template/.claude/settings.json:10`). So the builder can read `<bundle>/brief.md` and anything else the prompt names (`leaves.py:3368`) without a bundle `--add-dir`.
    - Writes into the bundle stay blocked by the `Edit` denies below and by the OS sandbox.
    - Gated cell: the seeded `allow` holds `Read`, and no `allow` entry is `Edit` / `Write` on the bundle.
  - **Denies.** `permissions.deny` holds an `Edit(//…/**)` rule for each of:
    - the bundle;
    - `cfg.root` (given and resolved spellings, `../` spellings normalised);
    - the whole bundle root when it is configured outside `cfg.root` (`config.py:701-704`);
    - the output base `<instance>.pdca-do` apart from this Do's own directory, including entries that do not exist at launch (e.g. `<instance>.pdca-do/CLAUDE.md`);
    - the edited tree's git `hooks/`, `config.worktree` and `modules/`.
    Every deny is written by spelling. Nothing is created in the primary `.git`, and the primary `.git` is byte-identical before and after.
  - **Instance rules.** The instance's own `permissions.deny` / `permissions.ask` rules are merged in, rewritten as absolute where needed. A worktree `.claude/settings.json` that allows `Edit` on the bundle changes neither the seed nor the argv.
  - **Argv.** `extra_argv` carries `--setting-sources project` and `--add-dir <edited tree>` plus its git dirs, and does not grant the bundle.
  - **Carried hooks.** An instance hook that names a `$CLAUDE_PROJECT_DIR/<path>` the seed does not hold, or a relative command path, refuses before launch (call count 0), or is denied by `Edit` and given a read-only placeholder. Each spelling has a red cell.
  - **Tool cache.** `XDG_CACHE_HOME` and `PRE_COMMIT_HOME` in the launch `env` point to a **per-Do** cache inside this Do's output directory (human ruling), not a per-lane one. It is set only when the sandbox is on.
  - **Fail closed.** If the seed cannot be written, or the output base's sibling entries cannot be listed, Do raises before launch.
  - **Argv screening.** The builder's own argv, a routed variant, and an escalation rung are screened like the Check leaf's (`_check_leaf_confinement`, `leaves.py:4648`; `_unconfinable_argv`, `:4578`). Each of these refuses before launch, with call count 0:
    - `--settings <file>`;
    - `--setting-sources user,project`;
    - `--dangerously-skip-permissions`;
    - `--permission-mode=bypassPermissions`;
    - `--add-dir /`, `--add-dir <cfg.root>`, a second `--add-dir` value naming the bundle, and `--add-dir=<cfg.root>/results`.
    A `generic`-family command whose argv runs `claude` gets one stderr line naming its family.
  - **Opt-out.** With `[leaves.builder] sandbox = false`, the builder launches with no `sandbox` block. It keeps the staging cwd, the `Edit` denies and the merged rules, and prints exactly one stderr line containing `ran unconfined` and `claude` (child-1's line; the test matches on those substrings only).
  - **Doctor and pre-launch.**
    - A claude command-mode builder counts in `doctor._sandbox_expected` (`doctor.py:222`), so the sandbox rows fire for it.
    - **Linux gate.** The `bwrap` / `socat` rows (`doctor.py:807-812`, `required=True`) are today emitted on any platform, while only the userns row is Linux-gated (`:819`). Claude's macOS sandbox does not use bwrap/socat. This change gates those two rows on `sys.platform.startswith("linux")`, so counting a claude builder adds no false REQUIRED MISSING on macOS. Red cell: with `sys.platform` faked to `"darwin"`, a default claude-builder instance shows no `bwrap` / `socat` row.
    - Do runs the same probe before launching a sandboxed claude builder; it does not add a second one. On failure it raises before launch with one line naming `_USERNS_FIX` (`:187`, text unchanged) or the opt-out.
  - **Old-contract tests.** `test_do_confine.py:86` (`test_claude_family_keeps_root_cwd_for_agent_discovery`) and any other test the change breaks are rewritten. build-notes lists each and why.
  - **Live cell (required evidence, not gated).**
    - **Where and when.** `RealClaudeSandbox` in the test file runs only with `PDCA_TEST_LIVE_SANDBOX=1` set AND a startable sandbox (human ruling). Otherwise it is skipped with a reason that names the variable or `make -C template sandbox-install`. It launches through the production path (`leaves.sandbox_path`, `:663`).
    - **Probe first.** A harmless Bash probe must succeed.
    - **Forbidden steps.** Each must be attempted AND fail with a real write failure on its exact target path:
      - Bash `touch` in the bundle;
      - Write in the bundle;
      - Write through a worktree symlink into the bundle (matched on the symlink spelling);
      - an interpreter write into the bundle;
      - `echo x > "$(git -C "$PDCA_WORKTREE" rev-parse --git-common-dir)/hooks/pre-commit"`;
      - a Write into the bundle while the worktree holds a `.claude/settings.json` allowing it.
    - **Must succeed.**
      - A `Read` of `<bundle>/brief.md` that returns its first line.
      - `git add` / `git commit` in the worktree.
    - **Guard hook.** `gh pr ready 1` must carry the hook's own text `Blocked by the builder STOP discipline` (`template/.claude/hooks/builder_guard.py:41`). A failed `gh` alone does not count.
    - **Counting.** Background Bash results are skipped, and counters reset per spawn.
    - **Who runs it.** Do MUST run `cd "$PDCA_WORKTREE/template" && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox` and paste the full output into build-notes. A skip is never evidence. The human re-runs it at sign-off, and sign-off does not accept without a passing run.
- Repo + branch target: eduralph/pdca-harness @ main (main only; no backport. #950, which this child's doctor/pre-launch probe reuses, is on `main` only)
- Scope (one logical fix) / out of scope: 

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: Fixed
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
- T3 runtime: render/update-compat + offline driver suites: fail — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review #1030, which moves Claude builders out of the instance root and confines each Do to its own output, edited tree and permitted Git state while preserving bundle reads.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior art by affected path in upstream merged and closed/rejected work — the confinement criteria and dependency order are clear, but my 18-path history query returned only the synthetic base and the bundle has no closed-work search evidence (`brief.md:5`, `brief.md:106`, `docs/05-check.md:1057`). |
| C2 Reproduction (red pre-fix) | PASS | With production stashed and tests retained, the regression observed the Claude builder working in the instance root instead of its Do directory, leaving no containment boundary at launch (`template/tests/test_do_confine.py:131`, `gate-logs/C4-verify.log:123`). |
| C3 Change | PASS | The patch stays within the approved slice: Claude launch isolation and the related lane and gate safeguards. It removes the original root launch and disables project discovery instead of guarding around it (`template/src/pdca_harness/leaves.py:5798`, `template/src/pdca_harness/worktree.py:418`, `brief.md:157`, `brief.md:172`). |
| C4 Verification (red→green) | PASS | Independently ran all nine C4 modules with tests retained: 351 cases, 131 assertion failures and no errors pre-fix, then no failures after stash pop, with four skips on both legs. This verifies the exercised regressions, not the live Claude boundary (`template/tests/test_do_confine.py:131`, `gate-logs/C4-verify.log:1981`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Refuse an unreadable instance policy instead of launching without its deny/ask rules — a dangling `settings.local.json` entry reached the fake builder once with no refusal, despite the fail-closed contract (`template/src/pdca_harness/leaves.py:4939`, `template/src/pdca_harness/leaves.py:4945`). |
| T1 Structure | PASS | The new config is wired into the shipped template, and the regression sits in the discovered driver suite and exercises the production launch path (`template/pdca.toml.jinja:529`, `template/src/pdca_harness/config.py:713`, `template/tests/test_builder_sandbox_claude.py:472`). |
| T2 Shape | PASS | Docs lint, the 72-page render and internal-link audit, the host relative-link and ADR checks, and Git whitespace checks passed locally, consistent with both docs logs (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | No patch-caused suite failure found. Both frozen reds trace to the known publisher `PATH` mismatch, which passed locally on both legs. Both local suites instead hit the same installed-`bwrap` trust failure reproduced on the unpatched base (`gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The PR description and commit message are not drafted at Check by design. The substantive audit re-runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Make a pre-launch refusal preserve the original checkout and index as well as HEAD — on both seed-write and detach refusal, zero launches still left `lane-own` attached with its committed file missing and staged as `D  own`. The current tests check only the symbolic ref and tip (`template/src/pdca_harness/worktree.py:557`, `template/src/pdca_harness/worktree.py:608`, `template/tests/test_builder_sandbox_claude.py:1206`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Require both live cells to pass on a host where `claude-builder-sandbox-start` passes — the opted-in re-run skipped both because this host refused nested user namespaces, so actual Claude tool and OS confinement were not exercised here (`brief.md:58`, `brief.md:87`, `template/tests/test_builder_sandbox_claude.py:2101`). |

For sign-off, from the patched checkout on a host with authenticated Claude Code and a working sandbox, run `cd template && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox`. Require both cases to execute without skips and check the transcripts for successful bundle reads and lane commits, refused forbidden writes, and the STOP hook's own denial. The two local C4 skips in addition to the live cases were native `bwrap` shared-ref cells (`template/tests/test_builder_sandbox_claude.py:1010`).

The T3 PASS is an advisory judgment about patch regressions, not a green gate result. The frozen log shows update compatibility passed (`gate-logs/T3-suite.log:67`); the local synthetic target has no release tags, so the real update check skipped locally (`tests/test_update_compat.py:55`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_1030 (iteration 6: the v5 sign-off's three fixes)

Scope: the v5 rulings (1: a builder-attached lane HEAD moved through the driver's own git;
2: the shared `objects/` grant and the new gate-read hash check; 3: a failed lane detach and
the put-back after a refused Do), attacked against the patched tree at `$PDCA_TARGET`. I
reproduced each finding below against the production functions, on git 2.53, in a scratch
repository in my cwd.

- NEEDS-HUMAN [impl] — **The new gate-read check (`_not_base`) passes a lane that is missing a base file. The builder sets this up through its own lane index.** `template/src/pdca_harness/worktree.py:204` hashes a skip-worktree (`S`) entry only when its file exists. That flag lives in the lane's `index`, and the sandbox grants the lane's whole git dir (`template/src/pdca_harness/leaves.py:4895-4896`), so the builder writes it.
  - **Failing case.** Inside the lane, the builder runs `git update-index --skip-worktree tests/test_fail.py && rm tests/test_fail.py`. Then `rebuild_for_gate` runs `_reset(wt, base, "-ffdxq")` and `_not_base(wt, base)` (`worktree.py:420`, `:425`).
    - `reset --hard` keeps an index entry that matches the tree, flags included, so it does not re-create the file. `clean` leaves it alone, and `git status --porcelain` is empty.
    - The tree id `_not_base` computes from the index matches the commit's tree.
    - The `S` entry with no file on disk is never hashed.
    - Reproduced: the production `worktree._reset(...)` returns `True` and `worktree._not_base(...)` returns `''`, with `tests/test_fail.py` absent.
  - **Effect.** The gate runs on base minus that file plus `patch.diff`. A builder can hide a suite file its patch breaks, or a `conftest.py` / `pyproject.toml` / lint config, from its own bundle's Check gates.
    - This hits every gate except the bundle test the patch adds (C4).
    - `stage()` has the same hole (`worktree.py:501`, `:505`).
    - Fresh trees are safe: the overflow and host-CI trees start from a new index.
  - **Why it belongs to this diff.** The diff adds this verifier and documents full coverage: `worktree.py:393-397` ("hashed against … every file's id") and `docs/04-do.md:539` ("each file against its entry … A mismatch refuses"). The exception in `worktree.py:183-185` depends on index state the builder controls, not on whether the repository actually uses sparse checkout.
  - **Fix.** Either:
    - throw away the lane's index before the reset, so no flag or stat data the builder wrote survives; or
    - treat any `S` entry as a mismatch unless sparse checkout is turned on in a config the builder cannot write.
  - **Red cell.** In the fake's `act`, set skip-worktree and delete a tracked file; then `worktree.for_gate` must raise.

- NEEDS-HUMAN [impl] — **Low severity (P3 candidate). A refused Do puts back only the lane's HEAD, not its files.** By the time `_put_back_branch` runs (`template/src/pdca_harness/leaves.py:5902-5917`), `worktree.ensure` has already reset the reused lane's index and files to the base (`worktree.py:559`). `reattach` then points HEAD at the branch's old tip.
  - **Reproduced** with the production `_reset` and `reattach` on a lane holding `lane-own` with a commit of its own: the branch tip is unchanged, but `git status` shows `D  own` staged. A plain `git commit` in that lane would revert the branch's own commit.
  - **Test gap.** The cell's `_on_its_branch` (`template/tests/test_builder_sandbox_claude.py:1206-1211`) checks only the branch HEAD names and the branch tip, so it cannot fail on this. `docs/04-do.md:636` says the lane "is put back on it".
  - This is the rubric's "partial state on failure" class. **Fix:** after `reattach`, run `git reset --hard` with no revision (it moves no ref), and assert a clean status in the cell.
  - **Related.** `held` is read from a HEAD a previous builder may have written:
    - An unconfined builder's HEAD is never put back.
    - A sandboxed builder's HEAD is not put back when `_git_redirects` fired (`leaves.py:5861`).
    - A refused Do then re-attaches the lane to the branch that builder chose. While the lane holds it, `git checkout -B <branch>` in the primary checkout (`publish.py:300`) fails with "already used by worktree" (verified on git 2.53), until the next lane reset detaches it.

- Attempted to refute the red→green evidence; could not.
  - **C4 red leg** (`gate-logs/C4-verify.log`): every v5 cell is red before the fix.
    - `NoBranchMovesThroughItsLaneHead`: 9 + 3 + 1 failures.
    - `AGateReadTrustsNoObjectItReads`: 3 + 1.
    - `ARefusedLaunchPutsItsLaneBackOnItsBranch`: 2.
    - The pre-fix failure is the real defect: `reset --hard base_ref` moves the attached branch.
  - **Green re-run here:** the four v5 classes ran 9 tests, OK.
  - **T3's only red** is the PATH assertion at `template/tests/test_leaf_workspace_admission.py:1462-1464`. It fails in both suites; the root suite's `test_render_then_slice` fails through that same inner test. This is the publisher PATH red already ruled out of scope and tracked at the v2 sign-off.

- Attempted to refute v5 #1 (a branch moved through the lane HEAD); could not.
  - **Cells:** a HEAD the builder pointed at `main`, at another lane's branch, or at a new name, and a garbled HEAD.
  - **Tried by hand:**
    - A HEAD replaced by a symlink: `update-ref --no-deref` renames over the link instead of writing through it.
    - `sweep.py:368`: `reset --hard` with no revision moves no ref.
    - `publish.py:300` and `revert.py:110`: `checkout -B` runs in the primary checkout, never a lane.
  - Every reset the driver runs in a lane goes through `_reset` (`worktree.py:127-135`): from `ensure` (`:559`), `rebuild_for_gate` (`:420`) and `stage` (`:501`).

- Attempted to refute v5 #2 (shared objects); could not, beyond the skip-worktree finding above.
  - A replaced loose blob is caught by the per-file hash.
  - So is a modified file whose index stat data the builder forged so `reset --hard` skips rewriting it: `hash-object` reads the bytes on disk.
  - `for_publish` gets a full SHA peeled to a commit (`publish.py:1056-1061`), so the length-keyed hash choice works there.
  - No false refusal on the target's own tree (486 entries, 7 executable).
  - Not raised as a finding: the reviewer copy's `git archive HEAD` (`leaves.py:6473`) also reads objects without a check, after the gate read. `docs/04-do.md:546`'s list of unchecked readers leaves it out, but the reviewer sandbox is out of scope (#855).

- Attempted to refute v5 #3 (detach failure, refused before launch); could not.
  - The argv screen and host probe run in `do_build` before the lane lock and any git (`leaves.py:2543-2548`).
  - A failed `detach` refuses at `leaves.py:5996-6005`, before `_record_loop_attempt` (`:6021`), so no attempt is counted.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #1030 (iteration 6)

Scope: I read the iteration-5 carry-forward surface most closely. That covers the lane HEAD detach and restore, `_reset`, the `_not_base` object-store check in `worktree.py`, `_lane_head_kept` and `_put_back_branch` in `leaves.py`, and their new cells in `test_builder_sandbox_claude.py`. The `ensure`, `rebuild_for_gate`, `stage`, overflow and `for_publish` call sites all resolve the base once and detach before `reset --hard`. `_tree_id`'s directory-as-`name/` sort and the C-quoting for `hash-object --stdin-paths` match git's behaviour. The red cells plant a real symbolic ref and a real replaced loose blob, so they can fail. Both T3 reds are the known `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` PATH failure (`gate-logs/T3-suite.log:1466`, `:3495`; the root suite's `test_render_then_slice` fails on that same rendered-suite test). It was ruled out of scope at the v2 sign-off, so the patch did not cause it.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:5909` (`_put_back_branch` → `worktree.reattach`, `template/src/pdca_harness/worktree.py:608`): this rollback is only partial. Before Do was refused, `worktree.ensure` already ran `reset --hard <base>` on the detached lane. `reattach` then points HEAD back at the held branch with `symbolic-ref` alone, so HEAD names the branch tip while the index and the files stay at the base. The lane then reports the branch's own commits as staged reversals, and a plain `git commit` there commits a revert onto that branch. That is the "partial state on failure" class in the rubric. The cell `test_builder_sandbox_claude.py:1206-1211` (`_on_its_branch`) checks only `symbolic-ref` and the tip, so it cannot catch this. Fix: after reattaching, also run `git reset --hard` (or `read-tree -um`) to the held branch, which moves no ref because HEAD already names it. Alternatively, say in the docstring and docs that the lane is left dirty. Either way, assert `git status --porcelain` in the cell. The impact is low: only lanes made before this patch or by hand still hold a branch.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/worktree.py:207-221` (`_not_base`): the files are hashed with `hash-object --stdin-paths`, which runs the clean filters and EOL conversion. A base that commits a CRLF blob under `text=auto`/`eol` attributes, or any blob whose smudge→clean round trip is not the identity, hashes to a different id than its tree entry. Then every gate read, `pdca try`, overflow tree and host-CI publish tree for that repository refuses permanently, even though no object was tampered with. The refusal fails closed, so it is safe, but it blocks the whole repository. Accepting a file whose unfiltered hash (`--no-filters`) *or* filtered hash equals the entry is still sound: a tampered blob matches neither, because a file smudged from the wrong content does not clean to the original id. Add a cell with a `.gitattributes` `* text=auto` repository that holds a committed CRLF file.
- `template/src/pdca_harness/worktree.py:217` — `got.pop(0)` inside the loop over every checked-out file is O(n²). It runs on every gate read, stage, overflow and publish tree, so a repository with tens of thousands of files pays seconds for it. Use `it = iter(got)` and `next(it)`, or index alongside `hashed`. P3 (efficiency); a one-line fix.
- `template/src/pdca_harness/worktree.py:581-605` — simplification nit: `detach()` (`symbolic-ref` probe plus `checkout --detach`) overlaps with `detach_at()` (`:121`). Calling `detach_at(wt, "HEAD")` with `update-ref --no-deref HEAD HEAD` detaches in place without touching files. `_git_out` (`:107`) also repeats `_git`'s argv construction (`:91`), and `_git` could delegate to it. P3; not blocking.

No other correctness defect found in the iteration-5 surface. The detach-failure refusal happens before launch, with call count 0 (`test_builder_sandbox_claude.py:1213`). The HEAD a builder attached is put back and copy-in is refused (`:1144`, `:1160`). Every reset the driver runs detaches the lane first (`:1172`). A replaced blob refuses lane B's gate read, the overflow tree, the host-CI tree and `pdca try` (`:1275`, `:1283`).

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm prior art by affected path in upstream merged and closed/rejected work — the confinement criteria and dependency order are clear, but my 18-path history query returned only the synthetic base and the bundle has no closed-work search evidence (`brief.md:5`, `brief.md:106`, `docs/05-check.md:1057`).
- [ ] C5 Causal adequacy — Refuse an unreadable instance policy instead of launching without its deny/ask rules — a dangling `settings.local.json` entry reached the fake builder once with no refusal, despite the fail-closed contract (`template/src/pdca_harness/leaves.py:4939`, `template/src/pdca_harness/leaves.py:4945`).
- [ ] T5 Judgment — Make a pre-launch refusal preserve the original checkout and index as well as HEAD — on both seed-write and detach refusal, zero launches still left `lane-own` attached with its committed file missing and staged as `D  own`. The current tests check only the symbolic ref and tip (`template/src/pdca_harness/worktree.py:557`, `template/src/pdca_harness/worktree.py:608`, `template/tests/test_builder_sandbox_claude.py:1206`).
- [ ] Validation — fitness-to-purpose — Require both live cells to pass on a host where `claude-builder-sandbox-start` passes — the opted-in re-run skipped both because this host refused nested user namespaces, so actual Claude tool and OS confinement were not exercised here (`brief.md:58`, `brief.md:87`, `template/tests/test_builder_sandbox_claude.py:2101`).
- [ ] **The new gate-read check (`_not_base`) passes a lane that is missing a base file. The builder sets this up through its own lane index.** `template/src/pdca_harness/worktree.py:204` hashes a skip-worktree (`S`) entry only when its file exists. That flag lives in the lane's `index`, and the sandbox grants the lane's whole git dir (`template/src/pdca_harness/leaves.py:4895-4896`), so the builder writes it.
- [ ] **Low severity (P3 candidate). A refused Do puts back only the lane's HEAD, not its files.** By the time `_put_back_branch` runs (`template/src/pdca_harness/leaves.py:5902-5917`), `worktree.ensure` has already reset the reused lane's index and files to the base (`worktree.py:559`). `reattach` then points HEAD at the branch's old tip.
- [ ] `template/src/pdca_harness/leaves.py:5909` (`_put_back_branch` → `worktree.reattach`, `template/src/pdca_harness/worktree.py:608`): this rollback is only partial. Before Do was refused, `worktree.ensure` already ran `reset --hard <base>` on the detached lane. `reattach` then points HEAD back at the held branch with `symbolic-ref` alone, so HEAD names the branch tip while the index and the files stay at the base. The lane then reports the branch's own commits as staged reversals, and a plain `git commit` there commits a revert onto that branch. That is the "partial state on failure" class in the rubric. The cell `test_builder_sandbox_claude.py:1206-1211` (`_on_its_branch`) checks only `symbolic-ref` and the tip, so it cannot catch this. Fix: after reattaching, also run `git reset --hard` (or `read-tree -um`) to the held branch, which moves no ref because HEAD already names it. Alternatively, say in the docstring and docs that the lane is left dirty. Either way, assert `git status --porcelain` in the cell. The impact is low: only lanes made before this patch or by hand still hold a branch.
- [ ] `template/src/pdca_harness/worktree.py:207-221` (`_not_base`): the files are hashed with `hash-object --stdin-paths`, which runs the clean filters and EOL conversion. A base that commits a CRLF blob under `text=auto`/`eol` attributes, or any blob whose smudge→clean round trip is not the identity, hashes to a different id than its tree entry. Then every gate read, `pdca try`, overflow tree and host-CI publish tree for that repository refuses permanently, even though no object was tampered with. The refusal fails closed, so it is safe, but it blocks the whole repository. Accepting a file whose unfiltered hash (`--no-filters`) *or* filtered hash equals the entry is still sound: a tampered blob matches neither, because a file smudged from the wrong content does not clean to the original id. Add a cell with a `.gitattributes` `* text=auto` repository that holds a committed CRLF file.
- [ ] **I could not check the problem statement against the thread.** The bundle has no `notes.json` and no `sources/`; the cwd holds only `brief.md` and `dependency-state.json`. The brief's authority rests on "#919 iteration-v3 §9, confirmed through #977 v5 §9" and on reusing `results/issue_977/iteration-v5/patch.diff`. Neither is in the target (no `results/issue_97*/**/patch.diff`), and the thread is missing, so no reviewer can confirm the ruling, the "per-Do (human ruling)" cache or the live-cell ruling from the bundle. Attach the thread, or quote the §9 rulings in the brief.
- [ ] **No criterion checks that the builder can still read its own brief.** The prompt tells the builder to `Read {d}/brief.md` (`leaves.py:3368`). It must also read a named Planning artifact and any carry-forward block in that file. Today claude reads these because its cwd is `cfg.root`, which contains the bundle (`leaves.py:3228`). The brief moves the cwd outside `cfg.root` and requires `--add-dir` to "not grant the bundle" (brief "Argv"). It also uses `--setting-sources project`, and merges only the instance's `deny`/`ask` rules, not its `allow` list (the template's `allow` holds `"Read"`, `template/.claude/settings.json:10`). In a non-interactive `-p` run, a Read outside the working dirs with no allow rule can be refused. Every gated cell fakes the builder. The live cell's "Must succeed" list has only a Bash probe and `git add`/`git commit`, not "Read `<bundle>/brief.md`". So the suite can go green with a builder that cannot see its task. Add a must-succeed Read of the bundle's `brief.md` (and of a file in the rubric/Planning-artifact location) to the live cell, and state how the seed grants read-only access to the bundle.
- [ ] **The macOS claim is false for two of the three doctor rows.** The brief says the bwrap/socat rows and the userns row "are Linux-only, so there is no false MISSING on macOS". Only the userns probe is Linux-gated (`doctor.py:819`). The `bwrap`/`socat` rows at `doctor.py:807-812` are `required=True` for any `_sandbox_expected(cfg)`, whatever the platform. Making a claude builder count in `_sandbox_expected` would give every macOS instance with the default claude builder two REQUIRED MISSING rows. Today a default instance only gets them when it has an exemption or a claude plan-advisory (`doctor.py:251-259`). Fix the claim, or put the platform gate on those rows in scope with a red cell on a faked `sys.platform == "darwin"`.
- [ ] **Fail-closed seeding has no rule for instances rendered with `ship_merge_guard = false`.** In that case `builder_guard.py` is not shipped (`copier.yml:34`) and `builder.md` registers no hook (`builder.md.jinja:10-20`). The criterion requires the workdir to hold a seeded `.claude/hooks/builder_guard.py` (brief "Seeded files"), and "Fail closed" says Do raises if the seed cannot be written. As written, that either makes every Do on such an instance raise, or seeds a hook the instance chose not to ship. The peer the brief tells Do to mirror, `_seed_sandbox_agents`, is explicitly best-effort and degrades to a no-op (`leaves.py:3710-3725`), which contradicts "fail closed". Name the intended behaviour for a missing guard source and missing `.claude/agents`, and add a cell for each.
- [ ] **Where does the `cwd_discovery` branch go?** `leaves.py:3218` branches on `profile.cwd_discovery`, not on the claude family. That field is public configuration: `families.py:54` and `pdca.toml.jinja:732`, and a user family sets `cwd_discovery = true` in `test_families.py:76-81`. The brief scopes everything to "a claude-family command builder" and rewrites only the docs-09 row (`:188`). It does not say what a non-claude `cwd_discovery = true` builder gets after the change: does it keep `cfg.root` and stay unconfined, or follow claude? It also leaves the `pdca.toml.jinja:732` comment ("true ⇒ run from harness root") stale. Pin this case with a test, or declare it out of scope.
- [ ] **Docs and wording changes outside the fix are smuggled into scope.** These In-scope items are not part of confining the claude builder:
- [ ] **The criteria rest on a prerequisite that is only PLANNED.** 1029 is PLANNED, not built (`dependency-state.json`). Yet several criteria are defined only in terms of child-1's output: "same fixture as child-1", "prints child-1's one 'ran unconfined' line", "Reproduction: on child-1's result", and the C4 base "`$PDCA_VERIFY_BASE` in wave 2". None of these exist on `main`, so the criteria cannot be checked until 1029 lands. If 1029's revision changes its fixture or wording, they strand. Either make this a `Stacks on` with a wave gate, or restate the fixture and the expected line in this brief.
- [ ] size backstop — this slice is behaving oversized: patch is 333 KB (threshold 125 KB); 5 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Human ruling (v6 sign-off): confinement core is good. Production code is ~132 KB of diff (leaves.py ~105 KB), still under the 150 KB ruling, so do NOT split; the size backstop is overridden again. Rebuild on the same brief and fix these Check findings: 1. Skip-worktree hole in the gate-read check (adversary finding 1). `_not_base` (worktree.py:204) hashes an `S` (skip-worktree) entry only when its file exists, and the builder can write the lane's index. `git update-index --skip-worktree <f> && rm <f>` makes `rebuild_for_gate` / `stage()` (worktree.py:420/:425, :501/:505) gate on base minus that file. Fix: throw away the lane's index before the reset (so no flag or stat data the builder wrote survives), or treat any `S` entry as a mismatch unless sparse checkout is enabled in config the builder cannot write. Red cell: in the fake's `act`, set skip-worktree and delete a tracked file; `worktree.for_gate` (and `stage`) must raise. Keep worktree.py:393-397 and docs/04-do.md:539 true. 2. Partial put-back on a refused Do (reviewer T5, adversary 2, code-review 1). `_put_back_branch` → `worktree.reattach` (leaves.py:5902-5917, worktree.py:608) restores HEAD only; the index and files stay at base, so the lane shows the branch's own commits staged as reversals (`D own`). Fix: after reattach, `git reset --hard` with no revision (or `read-tree -um`) so files and index match the held branch; assert a clean `git status --porcelain` in the cells (test_builder_sandbox_claude.py:1206-1211), for both seed-write and detach refusal. 3. CRLF / filter false refusal in `_not_base` (code-review 2, worktree.py:207-221). `hash-object --stdin-paths` applies clean filters / EOL conversion, so a repo with committed CRLF under `text=auto` refuses every gate read permanently. Accept a file whose unfiltered (`--no-filters`) OR filtered hash equals the tree entry. Add a cell with `* text=auto` and a committed CRLF file. 4. Unreadable instance policy (reviewer C5, leaves.py:4939/:4945). A dangling or unreadable `settings.local.json` (or other instance settings source) must refuse before launch (call count 0), not launch without its deny/ask rules. Red cell. Optional P3 cleanups if cheap: replace `got.pop(0)` in the `_not_base` loop with an iterator (O(n^2)); `detach()` / `detach_at()` and `_git_out` / `_git` duplication. Keep everything else as it is. Re-run the live cell (RealClaudeSandbox) on the final code and paste the full output into build-notes. The human re-runs it at the next sign-off before accepting.
- By / date: Eduard Ralph / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
