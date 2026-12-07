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

Review #1030 — move Claude builders out of the harness root and confine Do to its edited tree, permitted Git metadata, and its own output directory without losing bundle reads.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief and carried-forward rulings distinguish offline launch behavior from live enforcement and define the allowed writes, required reads, opt-out, and refusal behavior. The disposable base includes #1029 and #920. `brief.md:5`, `brief.md:43`, `brief.md:154`, `brief.md:181`. |
| C2 Reproduction (red pre-fix) | PASS | With the production changes stashed and the tests retained, the launch assertions failed on the old cwd and missing seed, not on setup or import errors. `template/tests/test_builder_sandbox_claude.py:543`, `gate-logs/C4-verify.log:505`. |
| C3 Change | PASS | The patch implements the approved Do confinement and the related lane, doctor, and template changes. Other cwd-discovery families get the new cwd without an implied Claude sandbox. The remaining lane rollback defect is under T5. `template/src/pdca_harness/leaves.py:5791`, `template/src/pdca_harness/leaves.py:5844`. |
| C4 Verification (red→green) | PASS | Independent offline rerun produced 28 assertion/subtest failures before the fix and passed all 27 selected tests after restoration. The wider frozen C4 run also passed with two live skips, which do not verify real confinement. `gate-logs/C4-verify.log:68`, `gate-logs/C4-verify.log:2782`. |
| C5 Causal adequacy | PASS | For the offline design, moving the cwd and turning off ambient Claude setting sources removes the project-discovery path rather than guarding it after loading. The production-import scan also passed; live enforcement remains for Validation. `template/src/pdca_harness/leaves.py:5812`, `gate-logs/C5-prod-path.log:10`. |
| T1 Structure | PASS | Driver code controls the policy, launch decision, and refusal. The model supplies work artifacts and does not decide admission or acceptance. `template/src/pdca_harness/leaves.py:4763`, `template/src/pdca_harness/leaves.py:5791`. |
| T2 Shape | PASS | The docs and shipped opt-out agree. Independent lint, the 72-page render and internal-link audit, and the namespaced Copier CLI render passed. Both frozen docs checks also passed. `docs/09-configuration-reference.md:166`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`. |
| T3 Runtime | PASS | No patch-caused runtime red was identified. Both frozen suite failures trace to the already-tracked publisher PATH assertion. It passes on both trees here and fails identically on both when the installed sandbox PATH prefix is simulated. The frozen T3 gate itself remains red. `template/tests/test_leaf_workspace_admission.py:1462`, `gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`. |
| T4 Contribution | N/A | Deferred by design because the contribution artifacts are drafted after Check. The substantive audit re-runs at publish. `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | NEEDS-HUMAN [impl] | Make the refused-Do rollback restore the prior branch's files as well as HEAD and the index. In the existing seed-write refusal fixture, when the held branch ignored the base-only file it had removed, that file was absent before Do but remained afterward despite a clean normal status. Stale input can survive a launch that never happened. `template/src/pdca_harness/worktree.py:201`, `template/src/pdca_harness/worktree.py:722`, `template/tests/test_builder_sandbox_claude.py:1573`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Require a passing `RealClaudeSandbox` sign-off run on the final patch before deciding whether the write boundary and required reads, commits, and STOP behavior are fit for use. Claude Code was installed, but this runner's real `bwrap` probe could not create the required user namespace, so the available evidence is from a fake builder. Use the brief's live suite on a host where the probe passes and require both cases to run without skips. `brief.md:43`, `brief.md:87`, `template/tests/test_builder_sandbox_claude.py:2640`, `template/tests/test_builder_sandbox_claude.py:2707`. |

Prior art was checked by all 20 affected paths against the base ancestry and the closed, unmerged PR list. The one-commit reviewer checkout was supplemented with GitHub's path history. The relevant merged work was #1039 (edited-tree and Git groundwork), #1022 (sandbox startup), and #1015 (staged Do output). The closed-unmerged search returned 11 PRs, eight with path overlap, but no competing Claude-builder solution. The closest path overlap, #967, concerns reopening merge-blocked review work. The previous #977 approach and later rulings are recorded in the brief.

The review target was restored after the reruns and reverse-checked against the supplied patch. Its synthetic history lacks the release tags needed to repeat Copier update compatibility here. The frozen root-suite log records the update cases passing before the publisher PATH failure (`gate-logs/T3-suite.log:68`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_1030 (iteration 7)

Scope: the v6 carry-forward fixes in this diff — the skip-worktree hole, put-back of a refused
Do, the CRLF/filter false refusal, and unreadable instance policy — plus the gate evidence.
Every path:line below is on the target at `$PDCA_TARGET`.

## Refutations

- NEEDS-HUMAN [impl] — **The filtered fallback in `_not_base` lets swapped objects through again** (`template/src/pdca_harness/worktree.py:321-325`). The v7 rule accepts a file when its *unfiltered or filtered* hash equals its entry. The clean filter maps many inputs to one output, so a builder that writes the shared `objects/` store can put content under a base blob's id that differs on disk and still cleans back to that blob. Two cases I reproduced:
  - **`text eol=lf`.** Base `.gitattributes` holds `*.sh text eol=lf` (a common line), and `gate.sh` is `set -e\nfalse\necho green\n`. In the fake builder's `act`, lane A rewrites that blob's loose object as `set -e\r\nfalse\necho green\n`. Then `worktree.for_gate(d, cfg)` raises nothing, and the tree it hands the gate holds the CRLF script. `bash gate.sh` exits **0**; the base script exits **1**, because bash reads `set -e\r` as an invalid option, so `set -e` is off. A red gate turns green on content that is not base + patch.diff. I ran this through the production `for_gate` path, using the suite's own `_Lane` / `_Fake` fixture (`tests/test_builder_sandbox_claude.py:413`, `_launched` `:503`).
  - **`ident`.** With `*.py ident`, base `V = "$Id$"\nassert False\n`, and swapped content `V = "$Id: "; import sys; sys.exit(0); _ = "$"\nassert False\n`, `_not_base` returns `""`. The swapped file exits 0, so arbitrary code passes the check.
  - **What still holds.** A control swap that no filter can erase (`set +e`) is still refused.
  - **Wrong claims.** The docstring at `worktree.py:288-289` ("content swapped in under that id matches neither") and `docs/04-do.md:559-562` are both false for these attributes.
  - **The tests miss it.** The only negative cell (`tests/test_builder_sandbox_claude.py:1815-1826`) swaps LF content under a CRLF id, which neither hash accepts. No cell tries a swap the filtered pass would admit.
  - **The fallback isn't needed for the motivating case.** The CRLF-under-`text=auto` file (`:1769`) is checked out byte for byte (`:1795`), so the unfiltered hash already matches it. The fallback is only needed for filters that rewrite on checkout (`ident`, `eol=crlf`/`autocrlf=true`, `working-tree-encoding`, LFS).
  - **Suggested fix.** Accept a filtered match only if checking the cleaned content out again gives back the bytes on disk, read from a private object dir and not the shared store. For example: `GIT_OBJECT_DIRECTORY=<tmp> git hash-object -w --path=<p> <file>`, then `git cat-file --filters --path=<p> <id>` against the same dir, and compare. Add red cells for the `eol=lf` and `ident` swaps.
  - **Severity: P2.** This reopens, for a common attribute class, the `objects/` remedy (b) the human prescribed in v5 and kept in v6.

## Attempted, could not refute

- **Skip-worktree.** `_checkout` (`worktree.py:201-219`) unlinks the lane's `index` and the `_LANE_STATE` files before `read-tree --reset -u --no-sparse-checkout`, so no flag the builder planted survives. `_not_base` also rejects any `S` entry (`worktree.py:311-313`).
  - I checked git 2.53 directly. With no index, `read-tree --reset -u` overwrites modified files that are now untracked. It also replaces a directory symlink the builder planted (`tests -> ../outside`) with a real directory, so nothing is written through the link.
  - The cell at `test_builder_sandbox_claude.py:1732` asserts that the gate read *holds* the file rather than "must raise". That fits the ruling's first remedy (discard the index). The unit cell at `:1741-1752` pins the `S`-is-a-mismatch half.
- **Put-back of a refused Do.** Both pre-launch `except BaseException` blocks call `_put_back_branch` (`leaves.py:5976-5978`, `:6044-6047`). `held` is read before `ensure` (`:5960`). `reattach` (`worktree.py:722-731`) restores HEAD, the index and the files, then cleans. The cells assert an empty `git status --porcelain`, the branch tip unchanged and `base-only` gone, for both the detach refusal and the seed-write refusal (`test_builder_sandbox_claude.py:1567-1595`).
- **Unreadable instance settings.** Each of these raises inside `_instance_rules` (`leaves.py:4950-4962`): a dangling link, a directory, a FIFO, a file the driver can't read, malformed JSON (a `ValueError`), and a `.claude` that isn't a directory. `:5734-5738` catches them as `(OSError, ValueError)` and calls `_refuse`, before the attempt is counted (`:6036`).
- **Base-ref forms.** `_commit_id` does not peel an annotated tag, but `_target` only ever yields a remote-tracking branch or the default branch (`worktree.py:357-362`), so the old `reset --hard` behaviour isn't lost.
- **T3 red is pre-existing.** I extracted the pre-fix tree with `git archive HEAD` and ran `tests.test_leaf_workspace_admission.PublisherLeafEnvironment` there. It fails exactly as it does on the patched tree (1 failure of 17). The root-suite red is the same test inside the rendered instance (`gate-logs/T3-suite.log:1466-1477`), so it is the publisher PATH red already ruled out of scope.
- **C4 evidence.** The red leg reverts the *whole* production change against the pristine base (`gate-logs/C4-verify.log:73`, 190 failures, no errors). So it does not show that the v7-specific cells would fail against v6's code. Reading them, each would plausibly be red on v6: v6 put back HEAD only, v6 skipped `S` entries whose file was missing, and v6 hashed through filters only. I count this as weaker falsifiability, not as a refutation.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_1030 (iteration 7)

Two lenses on `patch.diff`: correctness bugs the patch introduces, and reuse, simplification or efficiency. Every cited line is in `$PDCA_TARGET`.

## Gate evidence (adjudicated from gate-logs/)

- T3 (`gate-logs/T3-suite.log`): the driver suite fails on one test only, `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`['PATH'] != []`). That is the pre-existing publisher PATH failure that v2 sign-off already ruled out of scope. The root-suite `test_render_then_slice` fails because it runs the same rendered driver suite, so it is the same failure. The patch causes no T3 failure.

## Findings

- NEEDS-HUMAN [impl] — **Do's lane reuse keeps stale tracked-then-ignored files** (`template/src/pdca_harness/worktree.py:201-219`, `:222-229`, used at `:673`; also `reattach` `:722-730`). `_checkout` deletes the lane index before `read-tree --reset -u`. A file the old index tracked that the new tree lacks therefore stays on disk as an untracked file. The docstring says "for the caller's clean" (`:208-209`). But `ensure` cleans with `-ffdq` and `reattach` cleans with `clean -ffdq`, and neither uses `-x`. So such a file survives if the new tree's `.gitignore` ignores it. The old `reset --hard` removed it. A common way to get one: a newer base stops tracking a generated file and adds it to `.gitignore`. Another: a builder force-adds an ignored artifact and commits it in its lane. I reproduced this in a scratch repo. After `rm .git/index; git read-tree --reset -u B2; git clean -ffdq`, `gen.out` is still there. After `reset --hard B2; clean -ffdq`, it is gone. The gate read and `stage()` are not affected, because they clean with `-ffdxq`. Only the tree Do's builder starts from, and a lane put back after a refused launch, can hold such a stale file. That breaks the docstring's contract and the "return to a clean base" comment (`:672`). Options: (a) before deleting the index, list the paths the previous HEAD commit tracked (from `ls-tree`, not from the untrusted index) and remove those the new tree lacks; or (b) state this as a residual in the `ensure` and `reattach` docstrings and in docs 04. Add a cell either way.
- **Efficiency, P3, no action needed:** `_not_base` (`worktree.py:279-337`) hashes every file of the base on each gate read, `stage()`, overflow add and `for_publish`. It runs `hash-object` once over all paths, then a second time with filters on the mismatches only, and works out the tree id in Python. On a very large repository each gate read costs O(repo size). This follows from the v5 ruling (remedy (b)) and is noted only so the cost is known. The v6 optional cleanups are done: `got.pop(0)` is gone, `_git` now delegates to `_git_out` (`:92-111`), and `detach` delegates to `detach_at` (`:697-703`).
- **Test nit, P3:** `_holds_the_suite` (`template/tests/test_builder_sandbox_claude.py:1711`) checks for skip-worktree with `assertNotIn("S ", flags)` on the whole `ls-files -t` output. A path that contains `"S "` would match falsely. Testing whether any line starts with `"S "` would be exact. The fixture paths here do not trigger it.

## Checked and clean

- Unreadable instance policy (v6 item 4): `_instance_rules` (`leaves.py:4934-4976`) raises on a dangling link, a non-regular file, a `.claude` that is not a directory, and on JSON or decode errors (`ValueError`). An unreadable file raises `OSError`. The caller catches both and refuses before launch (`leaves.py:5735-5739`).
- Put-back on a refused Do (v6 item 2): both pre-launch `except` paths call `_put_back_branch` (`leaves.py:5976-5978`, `:6045-6046`). `reattach` restores the index and files as well as HEAD. The cells assert an empty `git status --porcelain` for a detach refusal and for a seed-write refusal (`test_builder_sandbox_claude.py:1567-1595`).
- Skip-worktree (v6 item 1) and CRLF/filters (v6 item 3): `_not_base` treats any `S` entry as a mismatch. It accepts a file whose unfiltered or filtered hash matches its entry. Both have cells (`test_builder_sandbox_claude.py:1732-1752`, `:1755+`).
- `_tree_id` sorts tree entries the way git does (a directory's name compares as if it ended in `/`). `_c_quoted` produces lines that `hash-object --stdin-paths` unquotes. `_clear_head_log` unlinks only a non-directory `logs` or a non-regular `logs/HEAD`, and fails closed on a directory there.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Make the refused-Do rollback restore the prior branch's files as well as HEAD and the index. In the existing seed-write refusal fixture, when the held branch ignored the base-only file it had removed, that file was absent before Do but remained afterward despite a clean normal status. Stale input can survive a launch that never happened. `template/src/pdca_harness/worktree.py:201`, `template/src/pdca_harness/worktree.py:722`, `template/tests/test_builder_sandbox_claude.py:1573`.
- [ ] Validation — fitness-to-purpose — Require a passing `RealClaudeSandbox` sign-off run on the final patch before deciding whether the write boundary and required reads, commits, and STOP behavior are fit for use. Claude Code was installed, but this runner's real `bwrap` probe could not create the required user namespace, so the available evidence is from a fake builder. Use the brief's live suite on a host where the probe passes and require both cases to run without skips. `brief.md:43`, `brief.md:87`, `template/tests/test_builder_sandbox_claude.py:2640`, `template/tests/test_builder_sandbox_claude.py:2707`.
- [ ] **The filtered fallback in `_not_base` lets swapped objects through again** (`template/src/pdca_harness/worktree.py:321-325`). The v7 rule accepts a file when its *unfiltered or filtered* hash equals its entry. The clean filter maps many inputs to one output, so a builder that writes the shared `objects/` store can put content under a base blob's id that differs on disk and still cleans back to that blob. Two cases I reproduced:
- [ ] **Do's lane reuse keeps stale tracked-then-ignored files** (`template/src/pdca_harness/worktree.py:201-219`, `:222-229`, used at `:673`; also `reattach` `:722-730`). `_checkout` deletes the lane index before `read-tree --reset -u`. A file the old index tracked that the new tree lacks therefore stays on disk as an untracked file. The docstring says "for the caller's clean" (`:208-209`). But `ensure` cleans with `-ffdq` and `reattach` cleans with `clean -ffdq`, and neither uses `-x`. So such a file survives if the new tree's `.gitignore` ignores it. The old `reset --hard` removed it. A common way to get one: a newer base stops tracking a generated file and adds it to `.gitignore`. Another: a builder force-adds an ignored artifact and commits it in its lane. I reproduced this in a scratch repo. After `rm .git/index; git read-tree --reset -u B2; git clean -ffdq`, `gen.out` is still there. After `reset --hard B2; clean -ffdq`, it is gone. The gate read and `stage()` are not affected, because they clean with `-ffdxq`. Only the tree Do's builder starts from, and a lane put back after a refused launch, can hold such a stale file. That breaks the docstring's contract and the "return to a clean base" comment (`:672`). Options: (a) before deleting the index, list the paths the previous HEAD commit tracked (from `ls-tree`, not from the untrusted index) and remove those the new tree lacks; or (b) state this as a residual in the `ensure` and `reattach` docstrings and in docs 04. Add a cell either way.
- [ ] **I could not check the problem statement against the thread.** The bundle has no `notes.json` and no `sources/`; the cwd holds only `brief.md` and `dependency-state.json`. The brief's authority rests on "#919 iteration-v3 §9, confirmed through #977 v5 §9" and on reusing `results/issue_977/iteration-v5/patch.diff`. Neither is in the target (no `results/issue_97*/**/patch.diff`), and the thread is missing, so no reviewer can confirm the ruling, the "per-Do (human ruling)" cache or the live-cell ruling from the bundle. Attach the thread, or quote the §9 rulings in the brief.
- [ ] **No criterion checks that the builder can still read its own brief.** The prompt tells the builder to `Read {d}/brief.md` (`leaves.py:3368`). It must also read a named Planning artifact and any carry-forward block in that file. Today claude reads these because its cwd is `cfg.root`, which contains the bundle (`leaves.py:3228`). The brief moves the cwd outside `cfg.root` and requires `--add-dir` to "not grant the bundle" (brief "Argv"). It also uses `--setting-sources project`, and merges only the instance's `deny`/`ask` rules, not its `allow` list (the template's `allow` holds `"Read"`, `template/.claude/settings.json:10`). In a non-interactive `-p` run, a Read outside the working dirs with no allow rule can be refused. Every gated cell fakes the builder. The live cell's "Must succeed" list has only a Bash probe and `git add`/`git commit`, not "Read `<bundle>/brief.md`". So the suite can go green with a builder that cannot see its task. Add a must-succeed Read of the bundle's `brief.md` (and of a file in the rubric/Planning-artifact location) to the live cell, and state how the seed grants read-only access to the bundle.
- [ ] **The macOS claim is false for two of the three doctor rows.** The brief says the bwrap/socat rows and the userns row "are Linux-only, so there is no false MISSING on macOS". Only the userns probe is Linux-gated (`doctor.py:819`). The `bwrap`/`socat` rows at `doctor.py:807-812` are `required=True` for any `_sandbox_expected(cfg)`, whatever the platform. Making a claude builder count in `_sandbox_expected` would give every macOS instance with the default claude builder two REQUIRED MISSING rows. Today a default instance only gets them when it has an exemption or a claude plan-advisory (`doctor.py:251-259`). Fix the claim, or put the platform gate on those rows in scope with a red cell on a faked `sys.platform == "darwin"`.
- [ ] **Fail-closed seeding has no rule for instances rendered with `ship_merge_guard = false`.** In that case `builder_guard.py` is not shipped (`copier.yml:34`) and `builder.md` registers no hook (`builder.md.jinja:10-20`). The criterion requires the workdir to hold a seeded `.claude/hooks/builder_guard.py` (brief "Seeded files"), and "Fail closed" says Do raises if the seed cannot be written. As written, that either makes every Do on such an instance raise, or seeds a hook the instance chose not to ship. The peer the brief tells Do to mirror, `_seed_sandbox_agents`, is explicitly best-effort and degrades to a no-op (`leaves.py:3710-3725`), which contradicts "fail closed". Name the intended behaviour for a missing guard source and missing `.claude/agents`, and add a cell for each.
- [ ] **Where does the `cwd_discovery` branch go?** `leaves.py:3218` branches on `profile.cwd_discovery`, not on the claude family. That field is public configuration: `families.py:54` and `pdca.toml.jinja:732`, and a user family sets `cwd_discovery = true` in `test_families.py:76-81`. The brief scopes everything to "a claude-family command builder" and rewrites only the docs-09 row (`:188`). It does not say what a non-claude `cwd_discovery = true` builder gets after the change: does it keep `cfg.root` and stay unconfined, or follow claude? It also leaves the `pdca.toml.jinja:732` comment ("true ⇒ run from harness root") stale. Pin this case with a test, or declare it out of scope.
- [ ] **Docs and wording changes outside the fix are smuggled into scope.** These In-scope items are not part of confining the claude builder:
- [ ] **The criteria rest on a prerequisite that is only PLANNED.** 1029 is PLANNED, not built (`dependency-state.json`). Yet several criteria are defined only in terms of child-1's output: "same fixture as child-1", "prints child-1's one 'ran unconfined' line", "Reproduction: on child-1's result", and the C4 base "`$PDCA_VERIFY_BASE` in wave 2". None of these exist on `main`, so the criteria cannot be checked until 1029 lands. If 1029's revision changes its fixture or wording, they strand. Either make this a `Stacks on` with a wave gate, or restate the fixture and the expected line in this brief.
- [ ] size backstop — this slice is behaving oversized: patch is 389 KB (threshold 125 KB); 6 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Plan
- Iteration delta (if iterating): Human ruling (v7 sign-off): split the slice. The size backstop now applies: production source is ~146 KB (~151 KB with the .jinja templates), at or over the 150 KB ruling, after 7 rounds that are not converging. The Claude-builder confinement core has been stable since about v2. Each round's fixes added new shared-git-store hardening, and the next round found a hole in it (v7's P2 is in v6's own fix: the filtered-hash fallback in `_not_base`, worktree.py:321-325, admits `eol=lf` / `ident` object swaps). Re-plan with `pdca split` into separate outcomes: (a) Claude builder confinement: cwd moves to the Do output dir, seeded .claude (agent, guard hook when shipped, sandbox settings, read-only allow, Edit denies, merged instance rules, carried-hook screen), per-Do cache, argv screening, the opt-out, the pre-launch probe, and the live RealClaudeSandbox cell. (b) Gate-input integrity: the tree gated / staged / published must be exactly base + patch.diff even when a builder can write the shared objects/ store, its lane index and its lane HEAD. This covers `_not_base` (fix the filtered-match hole: accept a filtered match only if re-checkout from a private object dir reproduces the on-disk bytes; add red cells for the `eol=lf` and `ident` swaps), lane HEAD detach/put-back, and `ensure` / `reattach` removing stale tracked-then-ignored files (list the previous HEAD's tree via ls-tree, not the untrusted index; add a cell). (c) Possibly separate: the doctor bwrap/socat rows gated on Linux (doctor.py:807-812), with its darwin red cell. Carry forward: T3's publisher PATH red stays out of scope. The live cell must pass, re-run by the human, before accepting any confinement child.
- By / date: Eduard Ralph / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
