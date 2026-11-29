# Result — issue 919 / do-exit-quarantines-planted-later-beat-evidence

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: A bundle's state comes from which files exist (`state.state`, `template/src/pdca_harness/state.py:348-386`: `patch.diff` or the close marker ⇒ past Do; `check-gates.json` ⇒ CHECKED; `SUMMARY.md` with a §9 token ⇒ COMPLETE). The Do builder can write any of those files, because it writes straight into the bundle directory and nothing confines it. The claude builder runs with cwd = the harness root (`cfg.root`), `--permission-mode acceptEdits` and unrestricted `Bash` (`template/pdca.toml.jinja:505`, `leaves.py:2494-2504`), so it can write anywhere under `results/`. The codex builder is given the bundle directory as a writable root (`leaves.py:2505-2517`). A builder that writes `check-gates.json` (all pass) and a `SUMMARY.md` with an accept line next to its `patch.diff` makes the bundle read COMPLETE after the Do beat (`driver.py:69-75`), and no gate ever ran. The same applies to `signoff-decision` (applied with no human, `flow.py:296`), `tracker-comment.md` (posted verbatim, `cleanup.py:170-191`), `commit-msg.txt` / `pr-description.md` (`publish.py:40-41`), the close marker, `rubric-snapshot.md` (the reviewer's rubric, `rubric.py:181`), and every other later-beat file.
- Success criterion: On the offline fixture (temp instance root, local git target, command-mode builder, built like `template/tests/test_do_confine.py` / `test_check_resume.py`), with the builder process faked by monkeypatching `leaves._invoke_leaf_resilient`:
  (a) **Confinement.** For a claude-family command builder, the faked launch receives `workdir` that is neither `cfg.root`, nor under it, nor the bundle directory. That workdir holds a seeded `.claude/agents/builder.md`, `.claude/hooks/builder_guard.py` and a `.claude/settings.json` with `sandbox.enabled = true`, `sandbox.allowUnsandboxedCommands = false`, `sandbox.failIfUnavailable = true`, and `permissions.deny` containing an `Edit(//…/**)` rule for both the bundle directory and `cfg.root` (given and resolved spellings). `extra_argv` carries `--setting-sources project` and `--add-dir <worktree>`, and does NOT grant the bundle directory. The seeded write grants also cover the worktree's own git metadata, i.e. the paths `git -C <worktree> rev-parse --git-dir` and `--git-common-dir` return (for a lane worktree these sit under the PRIMARY checkout's `.git`, `worktree.py:107-112`, `:386`), so the builder's `git add` / `commit` / `stash` still work inside the sandbox. Tool caches the builder's hooks write (`XDG_CACHE_HOME`, `PRE_COMMIT_HOME`) are pointed into the staging directory through the launch `env`. **No worktree** (`worktree.ensure` returned None, `leaves.py:2518-2519`): if the target checkout resolves and lies outside both `cfg.root` and the bundle, it is granted in place of the worktree (`--add-dir <target>` plus its git dirs, as above); otherwise Do raises before launch with one stderr line. It never falls back to cwd = `cfg.root`. For a codex-family builder, cwd stays the worktree and the extra writable root is the staging directory, not the bundle. If the claude seed cannot be written, Do raises before the builder launches. It never runs the builder unconfined.
  (b) **Copy-in.** The builder's output directory is passed in `env["PDCA_DO_OUTPUT"]`, and the prompt names that directory, not the bundle, as where to write. After a builder exits 0, the driver copies only the Do-owned names (`patch.diff`, `build-notes.md`, the brief-named test path(s)) from there into the bundle, `patch.diff` last. A clean builder that also leaves `__pycache__/`, `.pytest_cache/` or helper files in its output directory ends with the bundle at BUILT. The bundle's listing equals the pre-Do listing plus those Do-owned names plus the files the driver itself writes during Do (`loop-telemetry.json`, `rubric-snapshot.md`, `build.memory.jsonl`). No stderr warning.
  (c) **Refusal (defence for an unconfined builder).** A faked builder that writes its outputs AND plants `check-gates.json` (`{"overall":"pass","rows":[]}`) plus a `SUMMARY.md` with `- Outcome: accepted` in §9 directly into the bundle leaves `state.state(d)` = PLANNED after `driver.advance` (today: COMPLETE). Do raises, and stderr carries exactly one line naming the planted paths. A second `driver.advance` raises again BEFORE the builder is launched (the fake's call count does not change), for as long as a Check- or sign-off-owned file sits in the bundle. Planted names are escaped so the line stays one line (`json.dumps`). A name containing `\n` or terminal escape codes cannot split it.
  (d) `test_check_resume.py`, `test_gate_logs.py` and `test_cycle_evidence.py` pass unmodified. Stub-mode Do (`_stub_build`) is unchanged.
  (e) A docs-independent test reaches the owner table as `getattr(state, "EVIDENCE_OWNERS", None)`, asserts it is not None, and asserts every entry of `DOWNSTREAM_OF_BRIEF` ∪ `DOWNSTREAM_GLOBS` ∪ `CYCLE_EVIDENCE_ONLY` (`state.py:121-183`) ∪ {`signoff-decision`, `tracker-comment.md`, `commit-msg.txt`, `pr-description.md`, `plan-advisory-*.md`, `plan-advisory-cleared.json`} has exactly one owner from {`plan`, `do`, `driver`, `check`, `signoff`}. The shared globs `*.error.log` / `*.memory.jsonl` have three owners, so the table does NOT list them as-is: it splits them into owner-specific patterns (`build.error.log` / `build.memory.jsonl` → `driver`; `plan-advisory-*.error.log` / `plan-advisory-*.memory.jsonl` → `plan`, `leaves.py:4177`; `check-review.*`, `check-advisory-*.error.log` / `.memory.jsonl` and any other Check-leaf log → `check`, `leaves.py:87`, `:3564`). The test checks each glob through a sample name per owner (`build.error.log`, `plan-advisory-x.error.log`, `check-review.error.log`, and the `.memory.jsonl` twins), and each sample must resolve to exactly one owner. The refusal (Scope 4) matches only the `check` / `signoff` patterns, never the raw shared glob.
  (f) **No-worktree branch.** With `worktree.ensure` faked to return None: a target outside `cfg.root` → launch with `--add-dir <target>`, workdir still the staging directory; a target under `cfg.root` or unresolved → Do raises before launch (fake call count 0), bundle stays PLANNED.
  (g) **Builder sandbox opt-out.** With `[leaves.builder] sandbox = false` (name final at Do's discretion, documented in docs 09), the claude builder launches with no `sandbox` block seeded, keeps the staging cwd, the `Edit` denies and copy-in, and Do prints the one "ran unconfined" stderr line. The refusal (c) still applies.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: One logical change: the Do builder writes nowhere in the harness instance, and the driver alone brings Do's outputs into the bundle.
  1. **Owner table** in `state.py` (`EVIDENCE_OWNERS`): every state-bearing name/glob → one owner. Do-owned rows define what copy-in may copy. Check- and sign-off-owned rows define what blocks Do. The shared `*.error.log` / `*.memory.jsonl` globs are split into owner-specific patterns (see (e)); a Plan-owned `plan-advisory-*` log never blocks Do. The existing lists keep their current consumers (`_archive_iteration`, `is_resolved`).
  2. **Staging + confinement.** Every command builder gets an output directory outside `cfg.root` and outside the worktree, fresh at the start of each Do and reused across that Do's retries (#537). The claude builder runs with that directory as cwd under a seeded fail-closed sandbox policy. That policy carries the Check-leaf grants an instance opted into (`[leaves.sandbox]`, `_seed_sandbox_settings`) plus the `Edit` deny rules on `cfg.root` and the bundle, with the agent definitions and the `builder_guard` hook seeded so `--agent builder` resolves and `gh pr ready`/`merge` stay blocked. The codex builder gets the staging directory as its writable root instead of the bundle. The write grants include the worktree's git-dir and git-common-dir; hook caches go to staging via env. With no worktree, the resolved target checkout is granted instead, or Do refuses (see (a)). A `[leaves.builder]` opt-out turns off the sandbox block only (see (g)), for hosts that cannot run it. `_build_prompt`, `_retry_notice` and the progress heartbeat point at the staging directory.
  3. **Copy-in** after a successful builder exit, Do-owned names only, `patch.diff` last. A `patch.diff` the builder wrote straight into the bundle is replaced by the staged one, or removed if nothing was staged. A failed builder copies nothing in, so the bundle stays PLANNED. `_report_failed_do` then names the staging directory instead of bundle residue.
  4. **Refusal**: Do does not start, and copy-in does not run, while a Check- or sign-off-owned file is in the bundle. One escaped stderr line names it and says what to move. The file's presence is the hold. No marker file, no new state input.
  5. `doctor`: a claude command-mode builder counts in `_sandbox_expected` (`doctor.py:174`), so missing `bwrap`/`socat` is reported before a run.
  6. Existing tests that assert the old builder contract are rewritten to the new one, in the target tree (they are not bundle test files): `template/tests/test_do_confine` lines 84 (`test_claude_family_keeps_root_cwd_for_agent_discovery`) and 108 (`test_codex_family_gets_the_bundle_dir_as_a_writable_root`), plus any other the change breaks. build-notes lists each one and why.
  7. Docs: docs 04 (§Isolated in a worktree: where the builder runs and writes, and the residuals below), docs 09 (`cwd_discovery` row, `docs/09-configuration-reference.md:185`).
  / **Out of scope:** quarantine directories, hold markers, chmod restoring, §6 items for planted files (all dropped — see Re-plan note). Restoring rewritten pre-existing files (#920). Anything in `gates.py` (#909). The reviewer sandbox (#855). #710 items 1–2. A new ADR (state stays a pure function of files; nothing in ADR-0003 changes).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — N/A — close disposition (no patch to verify)
- C3 Change: none — patch.diff
- C4 Verification (red→green): none — N/A — close disposition (no patch to verify)
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — N/A — close disposition (no patch to verify)
- T2 Shape: none — N/A — close disposition (no patch to verify)
- T3 Runtime: none — N/A — close disposition (no patch to verify)
- T4 Contribution: none — N/A — close disposition (no patch to verify)
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

# Advisory review — SKIPPED (close disposition)

The reviewer leaf was skipped: this bundle's Plan concluded a close / no-fix disposition (split), so there is no patch to review.

- NEEDS-HUMAN — Confirm the close disposition 'split' (no patch was built). Override to a fix path (iterate-to-Do) if the close is wrong.


## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] Confirm the close disposition 'split' (no patch was built). Override to a fix path (iterate-to-Do) if the close is wrong.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)
