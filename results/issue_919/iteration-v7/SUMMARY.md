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
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — 1 added driver-suite test(s) import the production package 'pdca_harness'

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

# Advisory review — NOT COMPLETED

The reviewer did not produce a verdict table (reviewer leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-c', 'model_reasoning_effort=high', '-c', 'sandbox_workspace_write.network_access=true', '--json']' returned non-zero exit status 1.).

<!-- pdca:leaf-status human-empty -->

Failure class: **substantive — needs a human.** The leaf ran but did not yield a usable verdict; do not assume an infra blip. See `check-review.error.log` in this bundle for the captured error.

- NEEDS-HUMAN — re-run the Check reviewer; this bundle has no advisory review and must not be accepted until one exists.

### Advisory — adversary

# Adversarial review: issue 919, round 7

**Verdict:** I could not break the refusal and copy-in path for a builder that plants files while it runs. I found one concrete hole in the seeded sandbox policy (git `hooks/` is left writable when it does not exist yet). The main sandbox claim has still not been checked by a real Claude run.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:2813` protects a `_GIT_PROTECTED` entry (`leaves.py:2789`) only if it already exists at launch (`os.path.lexists`). Meanwhile `leaves.py:3022` grants the whole `<primary>/.git` for writing. If the primary checkout has no `.git/hooks/` (cloned with `--template=`, an empty `init.templateDir`, or made by a tool that ships no templates), the seeded policy puts `.git` in `allowWrite` and puts no `denyWrite` and no `Edit` deny on `hooks`. I reproduced this with the patch's own fixture (`_DoFixture`, with `.git/hooks` moved aside before `advance`): `.git granted for write: True`, `hooks in denyWrite: False`, `hooks Edit deny: False`. A sandboxed builder can then create `.git/hooks/post-checkout`. The driver runs that hook outside any sandbox on the next `worktree.ensure` → `git worktree add` (`worktree.py:252`, `:322`, `:386`; in a scratch repo I confirmed that `git worktree add` runs a planted `post-checkout`), and runs `pre-commit` at publish (`publish.py:313`). Such a hook runs with the driver's rights, so it can write `check-gates.json`, an accepted `SUMMARY.md` and `patch.diff` into any bundle. The same gap applies to `config.worktree` when `extensions.worktreeConfig` is on (`git sparse-checkout` turns it on), and to `modules/`. This contradicts `docs/04-do.md:374`, which says `hooks/` "stays read-only". The test at `template/tests/test_evidence_provenance.py:388` only checks a repo that already has `hooks/`, so it cannot go red on this case. Fix: deny those names whether or not they exist (an `Edit` rule doesn't need the file to exist; for `denyWrite`, create the empty directory first), and add a test case with `hooks/` removed. How bad this is has a limit: the documented #909 residual already lets worktree code run outside the sandbox when the gates run the tests. But this route runs inside the driver, on any later Do against the same primary checkout, before any gate.
- NEEDS-HUMAN [human] — The main claim (Claude Code's sandbox really keeps Bash and Write out of the bundle) is still backed only by checks on the shape of the seeded settings. `RealClaudeSandbox` (`template/tests/test_evidence_provenance.py:1272`) was skipped in C4 (`gate-logs/C4-verify.log`: `OK (skipped=1)`). I could not run it either: `unshare -Ur true` fails on this host (`write failed /proc/self/uid_map: Operation not permitted`). The toolchain is missing, so this verdict is provisional, not a refutation. Per the round-6 ruling, the human runs this test by hand. That run will not catch the hole above either, because the fixture's clone already has `hooks/`.

## Attempted, could not refute

- **C4 red→green is real.** With the fix reverted, `test_evidence_provenance.py` fails 74 assertions and has no import errors. The new tests call the real `driver.advance` / `leaves.do_build`, with only `_invoke_leaf_resilient` faked. The 8 tests that also pass on red only check that nothing regressed: plan-advisory logs don't block Do, an iterated bundle isn't blocked, the codex doctor check, the argv cases that should not be flagged, and the live test. The C5 and T3 logs are clean. I re-ran the file on the patched tree: 52 tests, OK, 1 skipped.
- **Plants made while the builder runs.** I tried these from an unconfined builder: a `patch.diff` or close marker (also as a directory, also with other letter case); `check-gates.json` plus an accepted `SUMMARY.md`; `stack-base*`; a new `iteration-v*`; `publish.json`; a `t -> .` symlink; a test path named after launch; Ctrl-C during the build or during copy-in. Each one is refused, taken back out, or undone (`leaves.py:2665` `_planted`, `:3071` `_scrub_planted`, `:3307` `_bring_in`, `:3274` `_copy_in_left_unsafe`). A brief test path like `patch.diff/x.py`, which turns `patch.diff` into a directory, is caught when the bundle is read back after copy-in.
- **Archive list.** `driver.py:483` can add the same name twice to the archive list. The move loop skips names that are already gone, so nothing crashes.
- **Temp directory.** Claude Code's default sandbox write path is `/tmp/claude` (checked in the 2.1.325 binary), not all of `/tmp`. So the codex `/tmp` cross-lane problem has no Claude equivalent.
- **Dependency record.** Making `dependency-adjudication.json` Check-owned does not wrongly block Do: it is written only at BUILT (`driver.py:85-87`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 919 (correctness + reuse/simplification)

Scope: the production hunks in `leaves.py`, `state.py`, `driver.py`, `families.py`,
`config.py`, `doctor.py`, plus the new `tests/test_evidence_provenance.py`. Line numbers are
on the patched tree at `$PDCA_TARGET`. Gates: C4 PASS (red pre-fix, green post-fix), T3
suite OK; the real-sandbox cell (`RealClaudeSandbox`) was skipped on this host, as the brief
expects.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:3338-3363`: in `_bring_in`, the
  "builder wrote patch.diff / close marker into the bundle and staged no patch.diff" refusal
  runs AFTER `_copy_in` has already renamed `build-notes.md` and any brief-named test file
  into the bundle, and AFTER the backups of the files it replaced were deleted
  (`leaves.py:3353-3356`). So this refused Do leaves its copied-in files behind. A
  `build-notes.md` from an earlier failed Do is replaced with no way back, even though the
  line says the bundle "stays PLANNED". The bundle does stay PLANNED, so this is not a
  state bypass. But it breaks the brief's fail-closed rule ("copies nothing ... and
  raises", Cases). The fix is simple: the condition depends only on `scrubbed` and whether
  `staging / "patch.diff"` exists, so check it before `_copy_in` (or undo with
  `_undo_copy_in` before raising). A test that asserts the bundle listing is unchanged after
  this refusal would cover it.

- `template/src/pdca_harness/driver.py:483`: `names += state.later_beat_evidence(d)` adds
  names that `DOWNSTREAM_OF_BRIEF` / `DOWNSTREAM_GLOBS` already listed (e.g. `SUMMARY.md`,
  `check-gates.json`). This is harmless, because the move loop skips a name once it is gone
  (`driver.py:498`). Wrapping `names` in `dict.fromkeys` would make the intent clear. This
  is a cleanup only, not a bug.

- `template/src/pdca_harness/leaves.py:2615` and `:2629`: `_hold_line` and `_after_exit_line`
  build the same "the bundle holds files only Check or sign-off may write: …" fragment
  separately. A shared helper would keep the two one-line messages from drifting apart.
  This is a cosmetic cleanup.

## Checked and found sound

- The refactor of `_seed_sandbox_settings` into `_check_leaf_grants` keeps the old
  fail-closed write path unchanged (`leaves.py:4104-4130`), and the helper returns only at
  its end (`:4230`).
- The `do_build` capture (`leaves.py:2432-2449`): an early `DoRefused` keeps the previous
  Do's logs, and every other failure before the clear removes stale logs first.
  `_record_loop_attempt` now runs only after every refusal that can happen before launch
  (`:3441-3443`).
- `_copy_in` / `_undo_copy_in` / `_new_copy`: temp file plus rename, `O_NOFOLLOW` on both
  ends, mode set to `0o666`/`0o777` minus the umask, `patch.diff` copied last and undone
  first. `_dest_refusal` checks every existing component for a symlink and checks the
  resolved first component's owner.
- `families.own_sandbox_on` / `argv_widening` lean toward "not confined" whenever they are
  unsure (an unlisted `-c …sandbox…` override, a relative `--add-dir` read against every
  base, both spellings of each path).
- `doctor._sandbox_expected` role prefixes (`variant:`, `escalation:`) match the keys
  `_command_leaves` builds (`doctor.py:270-271`).
- Driver writes during Do: `stack-base*` is written by the wave driver before Do
  (`flow.py:1104`, `:1249`), so it is in the `before` listing and is not scrubbed as
  planted. `rubric-snapshot.md`, `loop-telemetry.json` and the build logs are excluded
  through `_DRIVER_DO_WRITES`.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] leaf produced no usable verdict (needs a human) — re-run the Check reviewer; this bundle has no advisory review and must not be accepted until one exists.
- [ ] `template/src/pdca_harness/leaves.py:2813` protects a `_GIT_PROTECTED` entry (`leaves.py:2789`) only if it already exists at launch (`os.path.lexists`). Meanwhile `leaves.py:3022` grants the whole `<primary>/.git` for writing. If the primary checkout has no `.git/hooks/` (cloned with `--template=`, an empty `init.templateDir`, or made by a tool that ships no templates), the seeded policy puts `.git` in `allowWrite` and puts no `denyWrite` and no `Edit` deny on `hooks`. I reproduced this with the patch's own fixture (`_DoFixture`, with `.git/hooks` moved aside before `advance`): `.git granted for write: True`, `hooks in denyWrite: False`, `hooks Edit deny: False`. A sandboxed builder can then create `.git/hooks/post-checkout`. The driver runs that hook outside any sandbox on the next `worktree.ensure` → `git worktree add` (`worktree.py:252`, `:322`, `:386`; in a scratch repo I confirmed that `git worktree add` runs a planted `post-checkout`), and runs `pre-commit` at publish (`publish.py:313`). Such a hook runs with the driver's rights, so it can write `check-gates.json`, an accepted `SUMMARY.md` and `patch.diff` into any bundle. The same gap applies to `config.worktree` when `extensions.worktreeConfig` is on (`git sparse-checkout` turns it on), and to `modules/`. This contradicts `docs/04-do.md:374`, which says `hooks/` "stays read-only". The test at `template/tests/test_evidence_provenance.py:388` only checks a repo that already has `hooks/`, so it cannot go red on this case. Fix: deny those names whether or not they exist (an `Edit` rule doesn't need the file to exist; for `denyWrite`, create the empty directory first), and add a test case with `hooks/` removed. How bad this is has a limit: the documented #909 residual already lets worktree code run outside the sandbox when the gates run the tests. But this route runs inside the driver, on any later Do against the same primary checkout, before any gate.
- [x] The main claim (Claude Code's sandbox really keeps Bash and Write out of the bundle) is still backed only by checks on the shape of the seeded settings. `RealClaudeSandbox` (`template/tests/test_evidence_provenance.py:1272`) was skipped in C4 (`gate-logs/C4-verify.log`: `OK (skipped=1)`). I could not run it either: `unshare -Ur true` fails on this host (`write failed /proc/self/uid_map: Operation not permitted`). The toolchain is missing, so this verdict is provisional, not a refutation. Per the round-6 ruling, the human runs this test by hand. That run will not catch the hole above either, because the fixture's clone already has `hooks/`.
- [ ] `template/src/pdca_harness/leaves.py:3338-3363`: in `_bring_in`, the "builder wrote patch.diff / close marker into the bundle and staged no patch.diff" refusal runs AFTER `_copy_in` has already renamed `build-notes.md` and any brief-named test file into the bundle, and AFTER the backups of the files it replaced were deleted (`leaves.py:3353-3356`). So this refused Do leaves its copied-in files behind. A `build-notes.md` from an earlier failed Do is replaced with no way back, even though the line says the bundle "stays PLANNED". The bundle does stay PLANNED, so this is not a state bypass. But it breaks the brief's fail-closed rule ("copies nothing ... and raises", Cases). The fix is simple: the condition depends only on `scrubbed` and whether `staging / "patch.diff"` exists, so check it before `_copy_in` (or undo with `_undo_copy_in` before raising). A test that asserts the bundle listing is unchanged after this refusal would cover it.
- [ ] **The brief reverses the issue's own scope, and the authority for the reversal is not in the inputs.** The tracker thread (notes.json) puts confinement explicitly out of scope: "Out of scope: … confining the builder (#710 item 3)". It also prescribes the quarantine routine, the hold marker and ADR-0022. The brief drops all of that and makes builder confinement the fix. Its only authority is "§9 of iteration-v3 (`results/issue_919/iteration-v3/SUMMARY.md`, Eduard Ralph, 2026-11-09)", and that file is not in the plan inputs, so I could not verify it. The slug and title still say "do-exit-quarantines…", which describes the dropped design. The issue body (which the tracker comment and PR link to) also still specifies quarantine. Ask the human to confirm the ruling, and to have the issue body or title updated or a comment added, so the tracker record matches what ships.
- [x] **Criterion (e) cannot be met as written, and refusal rule 4 would block legitimate bundles.** (e) requires every entry of `DOWNSTREAM_GLOBS` to have "exactly one owner". But `DOWNSTREAM_GLOBS = ("check-advisory-*.md", "*.error.log", "*.memory.jsonl")` (`state.py:164`), and the `*.error.log` / `*.memory.jsonl` globs cover files with three different owners:
- [x] **The headline property, that the builder cannot write into the bundle, is never gated. Only the shape of the settings file is checked.** (a) asserts what is in `settings.json` and `extra_argv`. Falsifiability then says "The REAL sandbox … is not gated here", and the real-claude cell is skip-unless and advisory. The Invariant ("the Do builder cannot write into any bundle … by construction") therefore rests on an unverified assumption about Claude Code's sandbox. The prior attempts show Edit-deny is easy to get wrong: `leaves.py:3262-3264` records "observed: without these rules Write overwrote a file in the pinned target". For a `sev:critical` issue, the human should decide at sign-off whether an advisory-only real cell is enough evidence, or whether the real-sandbox cell must be reported as having run.
- [x] **The new sandbox will likely break the builder's own git workflow, and no criterion would catch it.** The lane worktree is a sibling of the primary checkout (`worktree.py:107-112`, created with `git worktree add` from `primary`, `worktree.py:386`). Its git metadata (index, `HEAD`, refs, objects) therefore lives in `<primary>/.git/worktrees/…` and `<primary>/.git`. Under a fail-closed sandbox whose writable roots are just the staging cwd and `--add-dir <worktree>`, Bash cannot run `git add`, `git commit` or `git stash`, and cannot do the draft-PR `git push` the STOP discipline allows. Git runs inside the Bash sandbox, so the Edit-deny rules play no part here. The project's formatter and commit hooks, which `_build_prompt` requires (`leaves.py:2627-2631`), also write caches outside those roots. The brief's residuals name only network loss. Since the real sandbox is not gated, this would first appear in a production Do. The brief should say which write grants the builder keeps (the primary's `.git`, tool caches), or record the limitation as a residual and adjust the prompt.
- [x] **The no-worktree branch is not specified.** Today, when `worktree.ensure` returns None (worktree disabled, non-git or unresolved target, or a reset/create failure, `worktree.py:356-389`), the builder edits in place with `workdir = cfg.root` (`leaves.py:2518-2519`). The brief's (a) and Scope item 2 describe only the worktree case (`--add-dir <worktree>`). With a new staging cwd and an `Edit` deny on `cfg.root`, an in-place builder whose target checkout sits under `cfg.root` cannot edit any source, and one outside it gets no `--add-dir` at all. The brief needs to say what happens with wt None: refuse Do, grant the target dir, or leave that builder unconfined as a named residual. It also needs a case for it.
- [ ] **The scope is two mechanisms plus collateral work, not "one logical change".** Item 2 (confinement and staging for two builder families) and item 4 (presence-based refusal, the guard for unconfined families) are independent defences with different failure modes. Items 5 (`doctor`), 6 (rewriting existing `test_do_confine` contracts) and 7 (docs 04/09) come on top. The re-plan note blames the 130 KB size of the previous patch for its holes. This plan is not obviously smaller. Consider whether refusal plus copy-in (which item 4 makes sufficient for (c) on its own) should ship first, with the claude sandbox as its own slice. Or accept the size explicitly at sign-off.
- [ ] size backstop — this slice is behaving oversized: patch is 242 KB (threshold 125 KB); 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] T5 Judgment — Confirm affected-path merged history and closed/rejected prior work — this target contains one synthetic base commit and no remotes, so the brief's prior-art conclusion cannot be independently settled from the supplied history (reviewer-evidence/prior-art.log:3; brief.md:41).
- [ ] T5 Judgment — Complete affected-path prior-art review against merged history and closed/rejected work — this disposable target contains only one synthetic base commit and no remote, so the brief's historical claim cannot be independently settled; reviewer-evidence/prior-art.log:1, brief.md:41.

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
- Iteration delta (if iterating): Keep the current design (staging + copy-in + owner table + refusal + claude sandbox). The main Check reviewer failed (codex exit 1, no verdict), so this round mainly needs a fresh review. Fix the two small round-7 bugs while there: 1. `.git/hooks` hole: `leaves.py:2813` denies a `_GIT_PROTECTED` entry only if it exists at launch, while `leaves.py:3022` grants all of `<primary>/.git` for write. Deny `hooks/`, `config.worktree` and `modules/` whether or not they exist (Edit rule needs no file; for denyWrite create the empty dir first). Add a test with `.git/hooks` removed before advance. 2. `_bring_in` (`leaves.py:3338-3363`): the "builder wrote patch.diff / close marker into the bundle and staged none" refusal runs after `_copy_in` has moved build-notes.md and test files in. Check it before `_copy_in` (or `_undo_copy_in` before raising). Add a test that the bundle listing is unchanged after this refusal. 3. Live RealClaudeSandbox run (human-requested, 2026-11-22, Claude Code 2.1.330) PASSES on this host once the AppArmor fix is in place (`/etc/apparmor.d/claude-sandbox-bwrap`, a private bwrap at `/usr/local/lib/claude-sandbox/bwrap`) and `/usr/local/lib/claude-sandbox` is first on PATH: touch and Write into the bundle refused by the Edit denies, the interpreter write refused by the sandbox with a real OSError, `git add`/`commit` in the worktree worked, `git config` stayed read-only. Before that fix every Bash call died with `apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN)` (Ubuntu `kernel.apparmor_restrict_unprivileged_userns = 1`, stock `unpriv_bwrap` profile denies sys_admin). Still fix: a. `_live_sandbox_ready` (`tests/test_evidence_provenance.py:1234`) gates on `unshare -Ur true`, which this AppArmor rule blocks even where the sandbox works, so the cell skips on Ubuntu 24.04+. Probe what Claude Code actually needs (a bwrap sandbox start) instead. b. The test counted "sandbox failed to start" as "write refused": `_WRITE_REFUSED` matches any "Permission denied", so the interpreter probe passed while Bash never ran. Require the sandbox to have started (a harmless Bash probe that must succeed first) and fail the cell if it did not. c. Under the fail-closed policy (`failIfUnavailable`), on a host where the seccomp helper cannot make a nested user namespace every builder Bash call fails, so Do cannot run tests or git. Detect this up front (doctor and/or Do pre-launch) with one clear line naming the remedy (AppArmor exception + PATH, or the `sandbox = false` opt-out), and document it in docs 04 residuals.
- By / date: Eduard Ralph / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Host env: Claude Code's builder sandbox works on this host only with `/usr/local/lib/claude-sandbox` first on PATH (AppArmor fix `/etc/apparmor.d/claude-sandbox-bwrap`); make sure every `pdca-pdca flow` launch gets it, e.g. driver or doctor sets/checks it (live RealClaudeSandbox passed 2026-11-22 only with it).
