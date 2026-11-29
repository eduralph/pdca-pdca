# Build notes — issue 920, iteration 2: not built (fiftieth iteration-2 launch, same stop)

**Result: stopped before building, as the brief tells Do to.** No `patch.diff`, no test file, and
no edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The
bundle stays PLANNED.

Why: the brief builds on "the folded #976 + #977 result". Under *Citations expected* it names four
#976 interfaces that Do must re-check on the base, and says a missing one "is a Plan gap, not
something Do invents". All four are still missing on the base, #977 still has no build, and the
ordering note still says "Wait for #977 (human, 2026-11-25)".

What I read at this launch: the brief; the bundle listing, `loop-telemetry.json`,
`build.memory.jsonl`, `stack-base` and `stack-base-tip`; the previous notes' first 139 lines and
their section headings; `pdca-pdca status` (filtered to #909, #920, #950, #976, #977); the #976,
#977 and #950 bundle listings; this session's parent chain; on the base,
`template/src/pdca_harness/leaves.py:2340-2700`, a symbol grep of `template/src/pdca_harness` and
the lines cited below; ref and log searches in this clone and `git ls-remote --heads origin`; both
marker parsers (base `template/src/pdca_harness/assemble.py:1043-1064`, pdca-pdca-0.59
`src/pdca_harness/assemble.py:947-968`).

## 1. Re-checked at this launch (2026-11-29, from 13:40:37)

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. `stack-base` names
  `pdca-integration/main-r940f92e39f76`; `stack-base-tip` is the same commit. `brief.md` is
  unchanged (SHA-256 `b76c6927…0686893`, 22268 bytes, last written 2026-11-25 03:25:28).
- **The four #976 interfaces are still missing.** A grep of `template/src/pdca_harness` for
  `EVIDENCE_OWNERS|DoRefused|PDCA_DO_OUTPUT` finds nothing. One by one:
  1. `state.EVIDENCE_OWNERS` is not defined. The nearest name, `CYCLE_EVIDENCE_ONLY`
     (`template/src/pdca_harness/state.py:183`), is a tuple of three driver-owned file names, not
     an owner table.
  2. No Do refusal. `do_build` (`template/src/pdca_harness/leaves.py:2394`) catches `Exception`
     only (`:2424`). `_do_build_command` (`:2487`) returns when `err is None` (`:2574-2575`) and
     otherwise re-raises the builder's own error (`:2582`). There is no refusal line and no
     `DoRefused`-style raise.
  3. No scrub and no output directory. The prompt tells the builder to write its artifacts
     straight into the bundle (`:2615-2616`).
  4. No pre-launch listing of survivors. The only SHA-256 uses in `leaves.py` are the retry
     wrapper's residue digests (`_read_residue`, `:1089`, hash at `:1102`; `_artifact_digest`,
     `:1143`), the sizer cache key (`_sizer_key`, `:2042`, hash at `:2054`) and the brief hash
     for the benefit signal (`:4511-4513`).
- **No ref carries #976 or #977, here or on the remote.** `git log --all -S'EVIDENCE_OWNERS'` and
  `git log --all -S'PDCA_DO_OUTPUT'` print nothing. `git ls-remote --heads origin` lists no head
  whose name contains 976, 977, 920 or 950.
- **#977 is not on the base.** The sandbox keys in `config.py` are the Check leaves'
  (`[leaves.sandbox]`, `template/src/pdca_harness/config.py:221-234`); `git grep 'ran unconfined'
  -- template` finds nothing.
- **Criterion (f)'s tests.** `test_check_resume.py`, `test_gate_logs.py` and
  `test_cycle_evidence.py` are in `template/tests/`; `test_evidence_provenance.py` (#976) and
  `test_builder_sandbox.py` (#977) are not.
- **The dependencies have not moved.** `pdca-pdca status` prints
  `PLANNED issue_920 [blocked-by: 977] [oversized]`, `PLANNED issue_977 [blocked-by: 950]
  [oversized]`, `PLANNED issue_950`, `COMPLETE issue_976 [unpublished] [oversized]` and
  `PLANNED issue_909 [blocked-by: 920] [oversized]`. The newest file in `results/issue_976/` is
  still `SUMMARY.md` (2026-11-25 15:56:30). `results/issue_977/` has no `patch.diff` (newest file
  2026-11-24 02:17:42). `results/issue_950/` holds only `brief.md` (2026-11-12 14:06:17).
- **Who launched this session.** This builder (PID 2158281, started 13:40:37) is a child of PID
  1886470, `pdca-pdca flow 854 855 864 897 898`, started 2026-11-09 03:55:49: the same flow as
  every earlier launch.
- **Telemetry.** `loop-telemetry.json` now has 51 entries (one `n: 1`, fifty `n: 2`) and
  `"iterations_to_pass": 51`, for a bundle that has never been built. There is no
  `build.error.log` in the bundle.

## 2. New at this launch

Nothing that changes the outcome.

- **A long gap before this launch.** The previous notes were written at 04:09:38. This launch's
  telemetry entry is stamped 13:40:37, 9 h 31 min later. Before that, launches came about every
  14 minutes. I did not trace why the flow paused; it does not change what Do can do here.
- **The remote moved, without #976 or #977.** `FETCH_HEAD` was written at 13:40:37, the same
  second as this launch's telemetry entry, so a fetch ran as this Do started. `origin/main` moved
  from `237379a` (the previous launch's reading) to `f8ca4d5` (2026-11-29 13:40:14). The four
  first-parent commits in between are the merges of #939 and #980 (dependabot CI bumps), #951
  (architecture-review proposal) and #970 (proposal 0005). `git diff --stat 237379a origin/main --
  template/src` prints nothing. This worktree's base did not move: it is still `f4df6fb` on the
  integration line, which meets `origin/main` at `43b112c` (#900).

## 3. For the human

- **Nothing for Do to decide.** #920 can be built only after #976's accepted patch is folded into
  this bundle's base and #977 (which waits for #950) has been built, accepted and folded too.
- **To stop the empty launches, take #920 out of flow PID 1886470, or stop that flow, until that
  fold.** The forty-fourth launch traced why the flow keeps starting Do here (appendix, the
  forty-fourth launch's section 2, item 2): each wave pass starts a beat for every bundle outside
  `state.HALTED`, PLANNED is outside it, and nothing on that path reads `Depends on`. `pdca-pdca
  status` does print `[blocked-by: 977]` for this bundle, so the status view knows the dependency
  and the path that starts Do does not. I did not re-trace it.
- **The follow-ups from earlier launches still stand** (appendix, the forty-fourth launch's
  section 3): a blocking pre-Do check that each `Depends on` bundle's accepted patch is already on
  the base; re-checking `Depends on` on every pass, not only when the wave opens; and not counting
  a Do that leaves the bundle PLANNED with no `patch.diff` toward `iterations_to_pass` (now 51).
- **This file was 386105 bytes before this launch.** Nothing under `results/issue_920` is tracked
  in git (`git ls-files results/issue_920` in pdca-pdca-0.59 prints nothing), so the appendix is
  the only copy of the earlier launches' reasoning. I kept it unchanged. Trimming it is your call.

## 4. Alternatives ruled out

The same seven as the earlier launches; the forty-fourth launch's section 4 (appendix) gives each
reason in full.

- Build on my own stand-ins for #976's pieces: the brief says a missing one "is a Plan gap, not
  something Do invents".
- Apply #976's `patch.diff` locally and build on top: #977 has no build, criterion (f) needs its
  test, the verify base does not exist, and the human said "Wait for #977".
- Build only the `brief.py` and `drive_claim.py` helpers: adjacent work, not the Success
  criterion.
- Write a placeholder file so the driver moves or holds this bundle: a write made to steer the
  driver's state is what this issue exists to stop, and a `patch.diff` would send a non-build to
  Check.
- Stop or signal the flow myself, or end with a deliberate error: it is your process and this
  session's parent, and a model would be steering control flow.
- Drop the appendix: it deletes the only copy of the earlier reasoning.
- Add the builder's external-dependency marker line: that marker is for a dependency Plan did not
  list. Plan listed this one (`Depends on: 977, 976`) and named the response: stop with a
  build-notes finding. And while Do builds nothing the bundle never reaches Check, so §6 would
  not show the line anyway.

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. One
command put this file together in memory, wrote it under a temp name in the bundle and renamed it
over the old one, only after checking three things: the old file was the one examined above
(SHA-256 `5d3c21ba…48dcafc5`); both marker parsers (named above, each loaded from its real source
and each first shown to flag a probe line) find nothing in the whole new text, appendix included;
and the appendix is the previous file byte for byte. The rename leaves no temp file behind.

## Appendix — the previous `build-notes.md` (386105 bytes, SHA-256 `5d3c21ba794789963cdba44cd98c5a45cb60346ccba4f33834cb921d48dcafc5`, written 2026-11-29 04:09:38), carried unchanged

# Build notes — issue 920, iteration 2: not built (forty-ninth iteration-2 launch, same stop)

**Result: stopped before building, as the brief tells Do to.** No `patch.diff`, no test file, and
no edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The
bundle stays PLANNED.

Why: the brief builds on "the folded #976 + #977 result". Under *Citations expected* it names four
#976 interfaces that Do must re-check on the base, and says a missing one "is a Plan gap, not
something Do invents". All four are still missing on the base, #977 still has no build, and the
ordering note still says "Wait for #977 (human, 2026-11-25)".

What I read at this launch: the brief; the bundle listing, `loop-telemetry.json`,
`build.memory.jsonl`, `stack-base` and `stack-base-tip`; the previous notes' first 148 lines and
their appendix headings; `pdca-pdca status`; the #976, #977 and #950 bundle listings; this
session's parent chain; on the base, a symbol grep of `template/src/pdca_harness` and the lines
cited below; ref and log searches in this clone; both marker parsers (base
`template/src/pdca_harness/assemble.py:1043-1064`, pdca-pdca-0.59
`src/pdca_harness/assemble.py:947-968`).

## 1. Re-checked at this launch (2026-11-29, from 04:05:48)

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. `stack-base` names
  `pdca-integration/main-r940f92e39f76`; `stack-base-tip` is the same commit. `brief.md` is
  unchanged (SHA-256 `b76c6927…0686893`, 22268 bytes, last written 2026-11-25 03:25:28).
- **The four #976 interfaces are still missing.** A grep of `template/src/pdca_harness` for
  `EVIDENCE_OWNERS|DoRefused|PDCA_DO_OUTPUT|_do_refuse|def _scrub|survivor` finds only the word
  "survivor" in unrelated code (process clean-up in `progress.py:176`, `:372`, `:447`, `:449`;
  wave scheduling in `waves.py:391`, `:395`, `:397`). `git log --all -S'EVIDENCE_OWNERS' --
  template/src/pdca_harness` prints nothing. The anchors the earlier launches cited have not
  moved: `CYCLE_EVIDENCE_ONLY` (`template/src/pdca_harness/state.py:183`) is still a list of three
  driver-owned names, not an owner table; `do_build` (`template/src/pdca_harness/leaves.py:2394`)
  still catches `Exception` only (`:2424`); `_do_build_command` (`:2487`) still returns when
  `err is None` (`:2574-2575`).
- **No ref carries #976 or #977, here or on the remote.** The newest refs are
  `origin/pdca-integration/main-r8f5923d99dfc` (`df39215`, 2026-11-29 03:17, "pdca-integrate:
  issue_926"), which sits on `origin/main` (`237379a`, 02:18). Both meet the base at `43b112c`
  (#900). Past that point `origin/main` has the merges of #914, #915, #925, #930 and #937 and the
  squash commits of #954, #956, #959 and #972; the integration line adds the #926 fix. A
  `git fetch --dry-run` printed nothing, so the remote has no ref update this clone lacks.
  Nothing was fetched.
- **#977 is not on the base.** The sandbox keys in `config.py` are the Check leaves'
  (`[leaves.sandbox]`, `template/src/pdca_harness/config.py:221-234`); `git grep 'ran unconfined'
  -- template` finds nothing.
- **Criterion (f)'s tests.** `test_check_resume.py`, `test_gate_logs.py` and
  `test_cycle_evidence.py` are in `template/tests/`; `test_evidence_provenance.py` (#976) and
  `test_builder_sandbox.py` (#977) are not.
- **The dependencies have not moved.** `pdca-pdca status` prints
  `PLANNED issue_920 [blocked-by: 977] [oversized]`, `PLANNED issue_977 [blocked-by: 950]
  [oversized]`, `PLANNED issue_950`, `COMPLETE issue_976 [unpublished] [oversized]` and
  `PLANNED issue_909 [blocked-by: 920] [oversized]`. The newest file in `results/issue_976/` is
  still `SUMMARY.md` (2026-11-25 15:56:30). `results/issue_977/` has no `patch.diff` (newest file
  2026-11-24 02:17:42). `results/issue_950/` holds only `brief.md` (2026-11-12 14:06:17).
- **Who launched this session.** This builder (PID 3098153, started 04:05:48) is a child of PID
  1886470, `pdca-pdca flow 854 855 864 897 898`, started 2026-11-09 03:55:49: the same flow as
  every earlier launch.
- **Telemetry.** `loop-telemetry.json` now has 50 entries (one `n: 1`, forty-nine `n: 2`) and
  `"iterations_to_pass": 50`, for a bundle that has never been built. There is no
  `build.error.log` in the bundle.

## 2. New at this launch

Nothing that changes the outcome.

- **The remote was checked** (the `--dry-run` fetch above). The earlier launches looked only at
  local refs.
- **How often the flow starts a Do here.** The gap before this launch was 16 seconds: the previous
  notes were renamed into place at 04:05:32 and this launch's telemetry entry is stamped 04:05:48.
  That is not new. The appendix headings show the last seven launches' notes written at
  02:40:54, 03:01:01, 03:05:26, 03:13:45, 03:17:17, 03:40:51 and 04:05:32: one launch about every
  14 minutes, some back to back, some about 20 minutes apart. At that rate the flow starts about
  four max-effort builder sessions an hour here, each changing nothing but this file and the
  telemetry.

## 3. For the human

- **Nothing for Do to decide.** #920 can be built only after #976's accepted patch is folded into
  this bundle's base and #977 (which waits for #950) has been built, accepted and folded too.
- **To stop the empty launches, take #920 out of flow PID 1886470, or stop that flow, until that
  fold.** The forty-fourth launch traced why the flow keeps starting Do here (appendix, the
  forty-fourth launch's section 2, item 2): each wave pass starts a beat for every bundle outside
  `state.HALTED`, PLANNED is outside it, and nothing on that path reads `Depends on`. I did not
  re-trace it.
- **The follow-ups from earlier launches still stand** (appendix, the forty-fourth launch's
  section 3): a blocking pre-Do check that each `Depends on` bundle's accepted patch is already on
  the base; re-checking `Depends on` on every pass, not only when the wave opens; and not counting
  a Do that leaves the bundle PLANNED with no `patch.diff` toward `iterations_to_pass` (now 50).
- **This file was 377252 bytes before this launch.** Nothing under `results/issue_920` is tracked
  in git (`git ls-files results/issue_920` in pdca-pdca-0.59 prints nothing), so the appendix is
  the only copy of the earlier launches' reasoning. I kept it unchanged. Trimming it is your call.

## 4. Alternatives ruled out

The same seven as the earlier launches; the forty-fourth launch's section 4 (appendix) gives each
reason in full.

- Build on my own stand-ins for #976's pieces: the brief says a missing one "is a Plan gap, not
  something Do invents".
- Apply #976's `patch.diff` locally and build on top: #977 has no build, criterion (f) needs its
  test, the verify base does not exist, and the human said "Wait for #977".
- Build only the `brief.py` and `drive_claim.py` helpers: adjacent work, not the Success
  criterion.
- Write a placeholder file so the driver moves or holds this bundle: a write made to steer the
  driver's state is what this issue exists to stop, and a `patch.diff` would send a non-build to
  Check.
- Stop or signal the flow myself, or end with a deliberate error: it is your process and this
  session's parent, and a model would be steering control flow.
- Drop the appendix: it deletes the only copy of the earlier reasoning.
- Add the builder's external-dependency marker line: that marker is for a dependency Plan did not
  list. Plan listed this one (`Depends on: 977, 976`) and named the response: stop with a
  build-notes finding. And while Do builds nothing the bundle never reaches Check, so §6 would
  not show the line anyway.

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. One
script put this file together in memory, wrote it under a temp name in the bundle and renamed it
over the old one, only after checking three things: the old file was the one examined above
(SHA-256 `34e6eedb…296b76e2`); both marker parsers (named above, each loaded from its real source
and each first shown to flag a probe line) find nothing in the whole new text, appendix included;
and the appendix is the previous file byte for byte. The rename leaves no temp file behind.

## Appendix — the previous `build-notes.md` (377252 bytes, SHA-256 `34e6eedbb78939dd27d8c98cee3a9e9937c173d92ef45979fc2873ae296b76e2`, written 2026-11-29 04:05:32), carried unchanged

# Build notes — issue 920, iteration 2: not built (forty-eighth iteration-2 launch, same stop)

**Result: stopped before building, as the brief tells Do to.** No `patch.diff`, no test file, and
no edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The
bundle stays PLANNED.

Why: the brief builds on "the folded #976 + #977 result". Under *Citations expected* it names four
#976 interfaces that Do must re-check on the base, and says a missing one "is a Plan gap, not
something Do invents". All four are still missing on the base, #977 still has no build, and the
ordering note still says "Wait for #977 (human, 2026-11-25)". The brief itself says that base
"does not exist until #976 and #977 are accepted".

What I read at this launch: the brief; the bundle listing, `loop-telemetry.json`,
`build.memory.jsonl`, `stack-base` and `stack-base-tip`; the previous notes' first 110 lines (the
forty-seventh launch's notes, without its appendix); the #976, #977 and #950 bundle listings;
`pdca-pdca status`; this session's parent chain; on the base, `do_build` and `_do_build_command`
(`template/src/pdca_harness/leaves.py:2394-2582`), the `sha256` sites in `leaves.py`, and symbol
greps in `state.py`, `config.py`, `drive_claim.py` and `brief.py`; symbol searches on every ref in
this repo and in the `/home/eddie/pdca/pdca-harness` clone; both marker parsers (base
`template/src/pdca_harness/assemble.py:1043-1064`, pdca-pdca-0.59
`src/pdca_harness/assemble.py:947-968`).

## 1. Re-checked at this launch (2026-11-29, from 04:00)

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fbd0cad…` ("pdca-integrate: issue_935") and clean. `stack-base` names
  `pdca-integration/main-r940f92e39f76` and `stack-base-tip` is the same commit. It does not
  contain the brief's anchor `df948a5`; the two lines meet at `43b112c` (#900). `brief.md` is
  unchanged (SHA-256 `b76c6927…0686893`).
- **The four #976 interfaces, each looked up by symbol on the base, are missing:**
  1. `state.EVIDENCE_OWNERS`: not there. The nearest thing is `CYCLE_EVIDENCE_ONLY`
     (`template/src/pdca_harness/state.py:183`), a list of three driver-owned file names, not a
     table of owning beats.
  2. One `json.dumps`-escaped refusal line and a `DoRefused`-style raise on a `BaseException`
     path: not there. `do_build` (`template/src/pdca_harness/leaves.py:2394`) catches `Exception`
     only (`:2424`), to write `build.error.log` and re-raise. `_do_build_command` (`:2487`)
     returns when `err is None` (`:2574-2575`) without looking at the bundle.
  3. A scrub, and copy-in from a `PDCA_DO_OUTPUT` output directory: not there. `_build_prompt`
     tells the builder to write its outputs straight into the bundle (`:2615-2616`), and the only
     variable Do puts in the builder's environment is `PDCA_WORKTREE` (`:2511`, `:2523`).
  4. A pre-launch listing (name + size + hash) of survivors: not there. The `sha256` sites in
     `leaves.py` are #541's artifact check (`_read_residue` `:1089`, `_artifact_digest` `:1143`),
     the sizer cache key (`_sizer_key` `:2042`) and the brief digest (`:4511`).

  `git grep -nE 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused|DO_OUTPUT|evidence_owner'` exits 1 on the
  base. `git log --all -S` for `EVIDENCE_OWNERS` and for `PDCA_DO_OUTPUT` prints nothing, in this
  repo and in the `/home/eddie/pdca/pdca-harness` clone. `origin/main` (`237379a`) and
  `origin/pdca-integration/main-r8f5923d99dfc` (`df39215`) have none of `EVIDENCE_OWNERS`,
  `PDCA_DO_OUTPUT` or `DoRefused` under `template/src`.
- **#977 is not on the base either.** `config.py` has no builder sandbox key; its
  `[leaves.sandbox]` keys (`template/src/pdca_harness/config.py:221-247`, `:660-674`) are for the
  Check leaves. `git grep 'ran unconfined'` finds nothing under `template`.
- **Criterion (f)'s tests.** `test_check_resume.py`, `test_gate_logs.py` and
  `test_cycle_evidence.py` are in `template/tests/`; `test_evidence_provenance.py` (#976) and
  `test_builder_sandbox.py` (#977) are not.
- **The dependencies have not moved.** `pdca-pdca status` prints
  `PLANNED issue_920 [blocked-by: 977] [oversized]`, `PLANNED issue_977 [blocked-by: 950]
  [oversized]`, `PLANNED issue_950` and `COMPLETE issue_976 [unpublished] [oversized]`. The
  newest file in `results/issue_976/` is still `SUMMARY.md` (2026-11-25 15:56:30).
  `results/issue_977/` has no `patch.diff` (newest file 2026-11-24 02:17:42).
  `results/issue_950/` holds only `brief.md` (2026-11-12 14:06:17).
- **Who launched this session.** This builder (PID 3096029, started 04:00:01) is a child of PID
  1886470, `pdca-pdca flow 854 855 864 897 898` from pdca-pdca-0.59, started 2026-11-09
  03:55:49: the same flow as the earlier launches. `status` itself shows `[blocked-by: 977]`, and
  that flow started Do here anyway.
- **Telemetry.** `loop-telemetry.json` now has 49 entries (one `n: 1`, forty-eight `n: 2`) and
  `"iterations_to_pass": 49`, for a bundle that has never been built.

## 2. New at this launch

Nothing that changes the outcome. The gap before this launch was again about 20 minutes (the
previous notes were written at 03:40:51; this builder started at 04:00:01). No integration ref has
appeared locally since the forty-seventh launch; I did not contact the remote.

## 3. For the human

- **Nothing for Do to decide.** #920 can be built only after #976's accepted patch is folded into
  this bundle's base and #977 (which waits for #950) has been built, accepted and folded too.
- **To stop the empty launches, take #920 out of flow PID 1886470, or stop that flow, until that
  fold.** The forty-fourth launch traced why the flow keeps starting Do here (appendix, its
  section 2, item 2): each wave pass starts a beat for every bundle outside `state.HALTED`,
  PLANNED is outside it, and nothing on that path reads `Depends on`. I did not re-trace it. Each
  launch is a max-effort builder session that changes nothing but this file and the telemetry;
  this is the forty-eighth.
- **The follow-ups from earlier launches still stand** (appendix, the forty-fourth launch's
  section 3): a blocking pre-Do check that each `Depends on` bundle's accepted patch is already on
  the base; re-checking `Depends on` on every pass, not only when the wave opens; and not counting
  a Do that leaves the bundle PLANNED with no `patch.diff` toward `iterations_to_pass` (now 49).
- **This file was 368176 bytes before this launch.** Nothing under `results/issue_920` is tracked
  in git (`git ls-files results/issue_920` in pdca-pdca-0.59 prints nothing), so the appendix is
  the only copy of the earlier launches' reasoning. I kept it unchanged. Trimming it is your call.

## 4. Alternatives ruled out

The same seven as the earlier launches; the forty-fourth launch's section 4 (appendix) gives each
reason in full.

- Build on my own stand-ins for #976's pieces: the brief says a missing one "is a Plan gap, not
  something Do invents".
- Apply #976's `patch.diff` locally and build on top: #977 has no build, criterion (f) needs its
  test, the verify base does not exist, and the human said "Wait for #977".
- Build only the `brief.py` and `drive_claim.py` helpers: adjacent work, not the Success
  criterion.
- Write a placeholder file so the driver moves or holds this bundle: a write made to steer the
  driver's state is what this issue exists to stop, and a `patch.diff` would send a non-build to
  Check.
- Stop or signal the flow myself, or end with a deliberate error: it is your process and this
  session's parent, and a model would be steering control flow.
- Drop the appendix: it deletes the only copy of the earlier reasoning.
- Add the builder's external-dependency marker line: that marker is for a dependency Plan did not
  list. Plan listed this one (`Depends on: 977, 976`) and named the response: stop with a
  build-notes finding.

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. One
script put this file together in memory, wrote it under a temp name in the bundle and renamed it
over the old one, only after checking three things: the old file was the one examined above
(SHA-256 `7d95a1d8…c0ae005d`); both marker parsers (named above, each loaded from its real source
and each first shown to flag a probe line) find nothing in the whole new text, appendix included;
and the appendix is the previous file byte for byte. The rename leaves no temp file behind.

## Appendix — the previous `build-notes.md` (368176 bytes, SHA-256 `7d95a1d82e519ea87d7b292dedd42cb33f1d6448823cc5ee80978243c0ae005d`, written 2026-11-29 03:40:51), carried unchanged

# Build notes — issue 920, iteration 2: not built (forty-seventh iteration-2 launch, same stop)

**Result: stopped before building, as the brief tells Do to.** No `patch.diff`, no test file, and
no edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The
bundle stays PLANNED.

Why: the brief builds on "the folded #976 + #977 result". Under *Citations expected* it names four
#976 interfaces that Do must re-check on the base, and says a missing one "is a Plan gap, not
something Do invents". All four are still missing on the base, #977 still has no build, and the
ordering note still says "Wait for #977 (human, 2026-11-25)".

What I read at this launch: the brief; the bundle listing, `loop-telemetry.json`,
`build.memory.jsonl`, `stack-base` and `stack-base-tip`; the previous notes' first 92 lines and
lines 196-325 (the forty-fourth launch's notes, which trace why the flow keeps starting a Do); the
#976, #977 and #950 bundle listings; `pdca-pdca status`; this session's parent chain; symbol
searches in the worktree, on `origin/main` and on the new integration branch (section 2); both
marker parsers (base `template/src/pdca_harness/assemble.py:1043-1064`, pdca-pdca-0.59
`src/pdca_harness/assemble.py:947-968`).

## 1. Re-checked at this launch (2026-11-29, from 03:38)

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. `stack-base` names
  `pdca-integration/main-r940f92e39f76`, and `stack-base-tip` is `f4df6fbd0cad…`, the same
  commit. `brief.md` is unchanged (SHA-256 `b76c6927…0686893`).
- **The four #976 interfaces are missing.**
  `git grep -nE 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused|DO_OUTPUT|evidence_owner'` in the
  worktree exits 1, and `git log --all -S` for `EVIDENCE_OWNERS` and for `PDCA_DO_OUTPUT` prints
  nothing.
- **Criterion (f)'s tests are not on the base.** `template/tests/test_evidence_provenance.py`
  (#976) and `template/tests/test_builder_sandbox.py` (#977) do not exist there.
- **The dependencies have not moved.** `pdca-pdca status` prints
  `PLANNED issue_920 [blocked-by: 977] [oversized]`, `PLANNED issue_977 [blocked-by: 950]
  [oversized]`, `PLANNED issue_950` and `COMPLETE issue_976 [unpublished] [oversized]`. The
  newest file in `results/issue_976/` is still `SUMMARY.md` (2026-11-25 15:56:30).
  `results/issue_977/` has no `patch.diff` (newest file 2026-11-24 02:17:42).
  `results/issue_950/` holds only `brief.md` (2026-11-12 14:06:17).
- **Who launched this session.** This builder (PID 1653256, started 03:37:40) is a child of
  PID 1886470, `pdca-pdca flow 854 855 864 897 898` from pdca-pdca-0.59, started 2026-11-09
  03:55:49: the same flow as the earlier launches.
- **Telemetry.** `loop-telemetry.json` now has 48 entries (one `n: 1`, forty-seven `n: 2`) and
  `"iterations_to_pass": 48`, for a bundle that has never been built.

## 2. New at this launch

- **One new integration branch, not this bundle's base.** `git ls-remote origin` now lists a
  fourth one, `pdca-integration/main-r8f5923d99dfc` -> `df39215` ("pdca-integrate: issue_926",
  committed 2026-11-29 03:17:42). It was already in the local clone as a remote-tracking ref, so
  I did not fetch. It is `origin/main` (`237379a`, unchanged) plus `251f85a` ("Hold a flow run
  whose accepted fix never reached a PR") and the integrate commit. `git grep -qE
  'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused'` exits 1 on both `df39215` and `237379a` under
  `template/src`, and neither criterion (f) test is in `df39215`'s tree. So it holds neither
  #976 nor #977, and it does not change the outcome.
- **The gap before this launch was longer.** The forty-sixth launch wrote its notes at 03:17:17;
  this one started at 03:37:40, about 20 minutes later. Earlier gaps were seconds. I did not trace
  what the flow ran in between.

## 3. For the human

- **Nothing for Do to decide.** #920 can be built only after #976's accepted patch is folded into
  this bundle's base and #977 (which waits for #950) has been built, accepted and folded too.
- **To stop the empty launches, take #920 out of flow PID 1886470 until that fold.** The
  forty-fourth launch traced the cause in the running driver (appendix, its section 2, item 2):
  each wave pass starts a beat for every bundle outside `state.HALTED`, PLANNED is outside it,
  and nothing on that path reads `Depends on`. So the launches continue until the wave's passes
  run out or the flow is stopped. Each one is a max-effort builder session that changes nothing
  but this file and the telemetry.
- **The follow-ups from earlier launches still stand** (appendix, the forty-fourth launch's
  section 3): a blocking pre-Do check that each `Depends on` bundle's accepted patch is already on
  the base; re-checking `Depends on` on every pass, not only when the wave opens; and not counting
  a Do that leaves the bundle PLANNED with no `patch.diff` toward `iterations_to_pass` (now 48).
- **This file was 360881 bytes before this launch.** Nothing under `results/issue_920` is
  tracked in git, so the appendix is the only copy of the earlier launches' reasoning. I kept it
  unchanged. Trimming it is your call.

## 4. Alternatives ruled out

The same seven as the earlier launches; the forty-fourth launch's section 4 (appendix) gives each
reason in full. In short: build on my own stand-ins for #976's pieces (the brief forbids it);
apply #976's `patch.diff` locally and build on top (#977 has no build, criterion (f) needs its
test, the verify base does not exist, and the human said "Wait for #977"); build only the
`brief.py` and `drive_claim.py` helpers (adjacent work, not the Success criterion); write a
placeholder file so the driver holds this bundle (a write made to steer the driver's state is
what this issue exists to stop); stop or signal the flow myself, or end with a deliberate error
(your process and this session's parent, and a model steering control flow); drop the appendix
(deletes the only copy of the earlier reasoning); add the builder's external-dependency marker
line (Plan named this dependency in `Depends on: 977, 976`, and the #341 halt runs only for a
BUILT bundle).

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. One
script put this file together in memory, wrote it under a temp name in the bundle and renamed it
over the old one, only after checking two things: both marker parsers (named above, each loaded
from its real source and each first shown to flag a probe line) find nothing in the whole new
text, appendix included; and the appendix is the previous file byte for byte. The rename leaves no
temp file behind.

## Appendix — the previous `build-notes.md` (360881 bytes, SHA-256 `28bee18e6c549ed78b8c406b2f4dc981f80369d3df9f29bc8831aa485bb86804`, written 2026-11-29 03:17:17), carried unchanged

# Build notes — issue 920, iteration 2: not built (forty-sixth iteration-2 launch, same stop)

**Result: stopped before building, as the brief tells Do to.** No `patch.diff`, no test file, and
no edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The
bundle stays PLANNED.

Why: the brief builds on "the folded #976 + #977 result". Under *Citations expected* it names four
#976 interfaces that Do must re-check on the base, and says a missing one "is a Plan gap, not
something Do invents". All four are still missing on the base, #977 still has no build, and the
ordering note still says "Wait for #977 (human, 2026-11-25)". Nothing that decides this has
changed since the forty-fifth launch wrote its notes (03:13:45 today).

What I read at this launch: the brief; the bundle listing, `loop-telemetry.json`,
`build.memory.jsonl`, `stack-base` and `stack-base-tip`; the previous notes' heading list, their
first 104 lines and lines 146-170 (the forty-fourth launch's section 2); the #976, #977 and #950
bundle listings; `pdca-pdca status`; the process list and this session's parent chain; symbol
searches in the worktree; both marker parsers (base `template/src/pdca_harness/assemble.py:1043-1064`,
pdca-pdca-0.59 `src/pdca_harness/assemble.py:947-968`).

## 1. Re-checked at this launch (2026-11-29, from 03:14)

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. `stack-base` names
  `pdca-integration/main-r940f92e39f76`, and `stack-base-tip` is `f4df6fbd0cad…`, the same
  commit. `git ls-remote origin` shows `main` at `237379a` and the three integration branches
  unchanged (`r547f8028520f` → `2d18208`, `r779a4b382b38` → `3abc3af`, `r940f92e39f76` →
  `f4df6fb`). I used `ls-remote` instead of `git fetch` this time, so nothing was written to the
  shared git directory. `brief.md` is unchanged (SHA-256 `b76c6927…0686893`).
- **The four #976 interfaces are missing.** A search of the worktree for
  `EVIDENCE_OWNERS|DoRefused|PDCA_DO_OUTPUT|_do_output|do_output|evidence_owner` finds nothing,
  and `git log --all -S'EVIDENCE_OWNERS'` prints nothing.
- **Criterion (f)'s tests are not on the base.** `template/tests/test_evidence_provenance.py`
  (#976) and `template/tests/test_builder_sandbox.py` (#977) do not exist there.
- **The dependencies have not moved.** `pdca-pdca status` prints
  `PLANNED issue_920 [blocked-by: 977] [oversized]`, `PLANNED issue_977 [blocked-by: 950]
  [oversized]`, `PLANNED issue_950` and `COMPLETE issue_976 [unpublished] [oversized]`.
  `results/issue_977/` has no `patch.diff` (newest file 2026-11-24 02:17:42).
  `results/issue_950/` holds only `brief.md` (2026-11-12 14:06:17). The newest file in
  `results/issue_976/` is still `SUMMARY.md` (2026-11-25 15:56:30).
- **Who launched this session.** This builder (PID 1080306, started 03:13:55) is a child of
  PID 1886470, `pdca-pdca flow 854 855 864 897 898` from pdca-pdca-0.59, started 2026-11-09
  03:55:49: the same flow as before. The other flow (PID 3183786, `pdca-pdca flow 926 927 928 844
  893 894 921 922 923`, started 02:39:48 today) is not this session's parent.
- **Telemetry.** `loop-telemetry.json` now has 47 entries (one `n: 1`, forty-six `n: 2`) and
  `"iterations_to_pass": 47`, for a bundle that has never been built.

## 2. For the human

- **Nothing for Do to decide.** #920 can be built only after #976's accepted patch is folded into
  this bundle's base and #977 (which waits for #950) has been built, accepted and folded too.
- **To stop the empty launches, take #920 out of flow PID 1886470 until that fold.** The fortieth
  to forty-fifth launches wrote their notes at 01:58:09, 02:03:04, 02:40:54, 03:01:01, 03:05:26 and
  03:13:45 today, and this one started at 03:13:55: seven max-effort builder sessions since before
  01:58, each changing nothing but this file and the telemetry. Why the flow keeps starting a Do
  here is traced in the forty-fourth launch's notes (appendix, its section 2, item 2). I did not
  re-trace it.
- **The follow-ups from earlier launches still stand** (appendix, the forty-fifth launch's
  section 2, third item).
- **This file was 354875 bytes before this launch.** Nothing under `results/issue_920` is tracked
  in git, so the appendix is the only copy of the earlier launches' reasoning. I kept it unchanged.
  Trimming it is your call.

## 3. Alternatives ruled out

The same seven as the earlier launches (appendix, the forty-fifth launch's section 3): build on
stand-ins for #976's pieces; apply #976's `patch.diff` locally and build on top; build only the
two helpers that don't need #976; write a placeholder so the driver holds this bundle; stop or
signal the flow myself, or end with a deliberate error; drop the appendix; add the builder's
external-dependency marker line. The reasons given there have not changed.

## 4. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 5. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. One
script put this file together in memory, wrote it under a temp name in the bundle and renamed it
over the old one, only after checking two things: both marker parsers (named above, each taken
from its real source and each first shown to flag a probe line) find nothing in the whole new
text, appendix included; and the appendix is the previous file byte for byte. The rename leaves no
temp file behind.

## Appendix — the previous `build-notes.md` (354875 bytes, SHA-256 `8f90068d75324aa82192583c091bf24f30d717c59ce9009f0405d16045831759`, written 2026-11-29 03:13:45), carried unchanged

# Build notes — issue 920, iteration 2: not built (forty-fifth iteration-2 launch, same stop)

**Result: stopped before building, as the brief tells Do to.** No `patch.diff`, no test file, and
no edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The
bundle stays PLANNED.

Why: the brief builds on "the folded #976 + #977 result". Under *Citations expected* it names four
#976 interfaces that Do must re-check on the base, and says a missing one "is a Plan gap, not
something Do invents". All four are still missing on the base, #977 still has no build, and the
ordering note still says "Wait for #977 (human, 2026-11-25)". Nothing that decides this has
changed since the forty-fourth launch wrote its notes (03:05:26 today).

What I read at this launch: the brief; the bundle listing, `loop-telemetry.json`,
`build.memory.jsonl`, `stack-base` and `stack-base-tip`; the previous notes' first 175 lines; the
#976, #977 and #950 bundle listings; `pdca-pdca status`; the process list and this session's
parent chain; symbol searches in the worktree; the base marker parser
(`template/src/pdca_harness/assemble.py:1043-1064`).

## 1. Re-checked at this launch (2026-11-29, from 03:11)

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. `stack-base` names
  `pdca-integration/main-r940f92e39f76`, and `stack-base-tip` is `f4df6fbd0cad…`, the same
  commit. After a fresh `git fetch`, `origin` still has only `r547f8028520f` → `2d18208`,
  `r779a4b382b38` → `3abc3af` and `r940f92e39f76` → `f4df6fb`, and `origin/main` is still
  `237379a`. `brief.md` is unchanged (SHA-256 `b76c6927…0686893`).
- **The four #976 interfaces are missing.**
  `git grep -nE 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused|DO_OUTPUT'` in the worktree exits 1.
  `git log --all -S` for `EVIDENCE_OWNERS`, `PDCA_DO_OUTPUT` and `DoRefused` prints nothing.
- **Criterion (f)'s tests are not on the base.** `template/tests/test_evidence_provenance.py`
  (#976) and `template/tests/test_builder_sandbox.py` (#977) do not exist there.
- **The dependencies have not moved.** `pdca-pdca status` prints
  `PLANNED issue_920 [blocked-by: 977] [oversized]`, `PLANNED issue_977 [blocked-by: 950]
  [oversized]`, `PLANNED issue_950` and `COMPLETE issue_976 [unpublished] [oversized]`.
  `results/issue_977/` has no `patch.diff` (newest file 2026-11-24 02:17:42).
  `results/issue_950/` holds only `brief.md` (2026-11-12 14:06:17).
  `results/issue_976/patch.diff` (2026-11-25 14:07:40) and `SUMMARY.md` (2026-11-25 15:56:30)
  are older than the forty-fourth launch.
- **Who launched this session.** This builder (PID 1079099) is a child of PID 1886470,
  `pdca-pdca flow 854 855 864 897 898` from pdca-pdca-0.59, started 2026-11-09 03:55:49: the same
  flow the earlier launches named. A second flow (PID 3183786,
  `pdca-pdca flow 926 927 928 844 893 894 921 922 923`, from `/home/eddie/pdca/pdca-pdca`,
  started 02:39:48 today) is not this session's parent.
- **Telemetry.** `loop-telemetry.json` now has 46 entries (one `n: 1`, forty-five `n: 2`) and
  `"iterations_to_pass": 46`, for a bundle that has never been built.

## 2. For the human

- **Nothing for Do to decide.** #920 can be built only after #976's accepted patch is folded into
  this bundle's base and #977 (which waits for #950) has been built, accepted and folded too.
- **To stop the empty launches, take #920 out of flow PID 1886470 until that fold.** The
  forty-fourth launch's notes (appendix, its section 2, item 2) trace why that flow starts a Do
  for this bundle on every pass: its pooled sweep accepts any bundle outside `state.HALTED`, and
  nothing on that path reads `Depends on`. I did not re-trace it. Each launch is a max-effort
  builder session that changes nothing but this file and the telemetry.
- **The follow-ups from earlier launches still stand:** a blocking pre-Do check that each
  `Depends on` bundle's accepted patch is already on the base (a blocking `plan_policy` reason
  raises `PolicyHold` before Do, at no builder cost); re-checking `Depends on` on every pass, not
  only when the wave opens; not counting a Do that leaves the bundle PLANNED with no `patch.diff`
  toward `iterations_to_pass` (now 46); and, for the re-plan or the fold, #782's
  `same-wave-refusal.json` and `same-wave-replan-parked` are not in #976's owner table, so the
  sibling list in criterion (c) would miss them (carried, not re-checked).
- **This file was 347907 bytes before this launch.** Nothing under `results/issue_920` is
  tracked in git, so the appendix is the only copy of the earlier launches' reasoning. I kept it
  unchanged and kept this section short. Trimming it is your call.

## 3. Alternatives ruled out

The same seven as the earlier launches (appendix, the forty-fourth launch's section 4):

1. Build on stand-ins for #976's pieces. The brief forbids it ("not something Do invents").
2. Apply #976's `patch.diff` locally and build on top. #977 has no build, criterion (f) needs its
   test, and the verify base (folded #976 + #977) does not exist.
3. Build only the two helpers that don't need #976 (`brief.py`, `drive_claim.py`). That is
   adjacent work, not the Success criterion.
4. Write a placeholder file so the driver holds this bundle. A write made to steer driver state
   is what this issue exists to stop.
5. Stop or signal the flow myself, or end this session with a deliberate error. That would be a
   model steering control flow, and the flow is the human's process.
6. Drop the appendix so the file stops growing. That deletes the only copy.
7. Add the builder's external-dependency marker line. Plan already named this dependency
   (`Depends on: 977, 976`), and the #341 halt runs only for a BUILT bundle.

## 4. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 5. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. This
file was written under a temp name in the bundle and renamed over the old one only after a script
checked two things: both marker parsers (base `template/src/pdca_harness/assemble.py:1043` and
pdca-pdca-0.59 `src/pdca_harness/assemble.py`, each compiled from its real source and each first
shown to flag a probe line) find nothing in the whole new text, appendix included; and the
appendix is the previous file byte for byte. The rename leaves no temp file behind.

## Appendix — the previous `build-notes.md` (347907 bytes, SHA-256 `3f002b4d4bf7bbd9c8b824336655a8debee64f6e7f1d90f76a62ce56f85e95a3`, written 2026-11-29 03:05:26), carried unchanged

# Build notes — issue 920, iteration 2: not built (forty-fourth iteration-2 launch, same stop)

**Result: stopped before building, as the brief tells Do to.** No `patch.diff`, no test file, and
no edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The
bundle stays PLANNED.

Why: the brief builds on "the folded #976 + #977 result". Under *Citations expected* it lists four
#976 interfaces that Do must re-check on the base, and says that if one is missing, "it is a Plan
gap, not something Do invents". All four are still missing on the base, #977 still has no build,
and the ordering note still says "Wait for #977 (human, 2026-11-25)". Nothing that decides this has
changed since the forty-third launch wrote its notes (03:01:01 today).

What I read at this launch: the brief; the bundle listing, `build.memory.jsonl`,
`loop-telemetry.json`, `stack-base` and `stack-base-tip`; the previous notes' first 170 lines and
last 3000 bytes; the #976, #977 and #950 bundle listings; the files under `results/` changed since
02:55 today; `pdca-pdca status`; the process list; symbol searches in the worktree; on the base,
`driver.py:58-72` and the marker parser (`assemble.py:1043`); in pdca-pdca-0.59's
`src/pdca_harness/`, `flow.py:500-620` and `:1740-1812`, plus single greps of `state.py`,
`config.py` and `pdca.toml`.

## 1. Re-checked at this launch

Code lines are on `f4df6fb` under `template/src/pdca_harness/` unless marked pdca-pdca-0.59.

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. `stack-base` names
  `pdca-integration/main-r940f92e39f76`, and `stack-base-tip` is `f4df6fbd0cad…`, the same
  commit. After a fresh `git fetch`, `origin` has the same three integration branches
  (`r547f8028520f` → `2d18208`, `r779a4b382b38` → `3abc3af`, `r940f92e39f76` → `f4df6fb`) and
  `origin/main` is still `237379a`. `brief.md` is unchanged (SHA-256 `b76c6927…0686893`).
- **The four #976 interfaces are missing.**
  `git grep -nE 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused|DO_OUTPUT'` in the worktree exits 1.
  `git log --all -S` for `EVIDENCE_OWNERS`, `PDCA_DO_OUTPUT` and `DoRefused` prints nothing after
  the fetch.
- **The dependencies have not moved.** `pdca-pdca status` prints
  `COMPLETE issue_976 [unpublished] [oversized]`, `PLANNED issue_977 [blocked-by: 950]
  [oversized]`, `PLANNED issue_950`, and for this bundle `PLANNED issue_920 [blocked-by: 977]
  [oversized]`. `results/issue_977/` still holds only `brief.md`, the plan-advisory files and
  `split-lineage.json` (newest 2026-11-24 02:17:42). `results/issue_950/` still holds only
  `brief.md` (2026-11-12 14:06:17).

## 2. New at this launch

1. **No trigger this time.** The forty-third launch expected to be the last of its sweep, because
   #936 had just reached AWAITING_SIGNOFF. It was not the last. This builder (PID 877129) started
   at 03:01:15, 14 seconds after the forty-third launch wrote its notes. Under `results/`, the only
   files changed between #936's `SUMMARY.md` (02:57:36) and this launch are this bundle's.
2. **Why the launches keep coming, read in the running driver.** The flow (PID 1886470,
   `pdca-pdca flow 854 855 864 897 898`, started 2026-11-09) runs pdca-pdca-0.59's
   `src/pdca_harness/`, whose `flow.py`, `state.py`, `config.py` and `driver.py` are dated
   2026-11-02, so the code on disk is the code it runs. Each wave pass (`flow.py:1774`,
   `for _ in range(max_passes)`) calls `_build_all` (`flow.py:1777`). The pooled sweep starts a
   beat for every bundle that `_running` (`flow.py:520`) accepts (`flow.py:573`), and `_running`
   accepts anything outside `state.HALTED` (pdca-pdca-0.59 `state.py:32`). PLANNED is outside it,
   and nothing on that path reads `Depends on`. So every pass gives #920 at least one Do, whatever
   the other bundles do. Since no other bundle's files changed during the forty-third launch, its
   round made no progress, so this launch is most likely the next pass rather than another round
   of the same one. The launches end only when the wave's pass budget is spent (`max_passes = 20`,
   pdca-pdca-0.59 `pdca.toml:52`) or every bundle in it is terminal. I cannot see how many passes
   this wave has left.
3. **This Do's own writes do not extend the loop.** Progress is a change in `state.state(d)`
   (`_advance_one`, pdca-pdca-0.59 `flow.py:510`), and this bundle stays PLANNED, so rewriting
   `build-notes.md` does not count as progress.
4. **Telemetry.** `loop-telemetry.json` now has 45 entries (one `n: 1`, forty-four `n: 2`) and
   `"iterations_to_pass": 45`, for a bundle that has never been built.

## 3. For the human

- **Nothing for Do to decide.** #920 can be built only after #976's accepted patch is folded into
  this bundle's base and #977 (which waits for #950) has been built, accepted and folded too.
- **To stop the empty launches, take #920 out of the running flow (PID 1886470) until that
  fold.** Per section 2, item 2, they will not stop on their own before the wave's passes run out.
  Each one is a max-effort builder session of a few minutes that changes nothing.
- **The three follow-ups from earlier launches still stand:** a blocking pre-Do check that each
  `Depends on` bundle's accepted patch is already on the base (a blocking `plan_policy` reason
  raises `PolicyHold` before Do, `driver.py:64-68`, at no builder cost); re-checking `Depends on`
  on every pass, not only when the wave opens; and not counting a Do that leaves the bundle
  PLANNED with no `patch.diff` toward `iterations_to_pass` (now 45).
- **Still open for the re-plan or the fold** (carried from the forty-second launch's section 2,
  item 5, in the appendix; not re-checked at this launch): on `origin/main`, #782 added
  `same-wave-refusal.json` and `same-wave-replan-parked`, which #976's owner table does not name,
  so the sibling list in criterion (c) would not cover them.
- **These notes keep growing** (339107 bytes before this launch). Nothing under
  `results/issue_920` is tracked in git, so the appendix is the only copy of the earlier launches'
  reasoning. I kept it unchanged. Trimming it is your call.

## 4. Alternatives ruled out

The same seven as the forty-third launch (its section 4, in the appendix), in short:

1. Build on `f4df6fb` with my own stand-ins for #976's pieces. The brief forbids it ("not
   something Do invents"), and the stand-ins would clash with #976's accepted patch at the fold.
2. Apply #976's `patch.diff` locally and build on top. #977 has no build, criterion (f) needs its
   `test_builder_sandbox.py`, the C4 verify base (folded #976 + #977) does not exist, and the
   human said "Wait for #977".
3. Build only the two helpers that don't need #976 (`brief.py`, `drive_claim.py`). That is
   adjacent work, not the Success criterion.
4. Write a placeholder `patch.diff`, or any other file, so the driver holds this bundle. A write
   made to steer the driver's state is exactly what this issue exists to stop.
5. Stop or signal the flow myself. It is your process and this session's parent. For the same
   reason I did not end this session with a deliberate error to make the driver drop the bundle:
   that would be a model steering control flow.
6. Drop the appendix so the file stops growing. That deletes the only copy of the earlier
   launches' reasoning.
7. Add the external-dependency marker line so the #341 halt holds this bundle. It cannot: the
   halt runs only for a BUILT bundle, and the marker is for a dependency Plan did not name, while
   Plan named this one (`Depends on: 977, 976`).

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. This
file was written under a temp name in the bundle and renamed over the old one only after a script
checked two things: both marker parsers (base `template/src/pdca_harness/assemble.py:1043` and
pdca-pdca-0.59 `src/pdca_harness/assemble.py`, each compiled from its real source and each first
shown to flag a probe line) find nothing in the whole new text, appendix included; and the
appendix is the previous file byte for byte. The rename leaves no temp file behind.

## Appendix — the previous `build-notes.md` (339107 bytes, SHA-256 `50bb17736c2946fc452be49cc985a890be46d5a569a4f1f0c74be653506e8002`, written 2026-11-29 03:01:01), carried unchanged

# Build notes — issue 920, iteration 2: not built (forty-third iteration-2 launch, same stop)

**Result: stopped before building, as the brief tells Do to.** No `patch.diff`, no test file, and
no edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The
bundle stays PLANNED.

Why: the brief builds on "the folded #976 + #977 result". Under *Citations expected* it lists four
#976 interfaces that Do must re-check on the base, and says that if one is missing, "it is a Plan
gap, not something Do invents". All four are still missing on the base, #977 still has no build,
and the ordering note still says "Wait for #977 (human, 2026-11-25)". Nothing that decides this has
changed since the forty-second launch ended (02:40:54 today): not the base, not `origin/main`, and
not the #976, #977 or #950 bundles.

What I read at this launch: the brief; the bundle listing with exact times, `loop-telemetry.json`,
`build.memory.jsonl`, `stack-base` and `stack-base-tip`; the previous notes' first 160 lines,
lines 466-505 and two greps; the #976, #977, #950, #909 and #936 bundle listings (plus #936's
`iteration-v*` times, `auto-iterate.json` and telemetry); the files under `results/` changed since
02:40 today; `pdca-pdca status`; the process list; symbol searches in the worktree and in the other
harness clone; and the two marker parsers (base `template/src/pdca_harness/assemble.py:1043`,
pdca-pdca-0.59 `src/pdca_harness/assemble.py:947`).

## 1. Re-checked at this launch

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. `stack-base` names
  `pdca-integration/main-r940f92e39f76`, which still resolves to `f4df6fbd0cad…`, the same commit
  as `stack-base-tip`. After a fresh `git fetch`, `origin` still has only `r547f8028520f` →
  `2d18208`, `r779a4b382b38` → `3abc3af` and `r940f92e39f76` → `f4df6fb`, and `origin/main` is
  still `237379a`. `brief.md` is unchanged (SHA-256 `b76c6927…0686893`).
- **The four #976 interfaces are missing.**
  `git grep -nE 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused|do_output|DO_OUTPUT'` in the worktree
  exits 1. `git log --all -S` for `EVIDENCE_OWNERS`, `PDCA_DO_OUTPUT` and `DoRefused` prints
  nothing, both in this worktree's repo (after the fetch) and in `/home/eddie/pdca/pdca-harness`
  (HEAD `7e0bb97`). A wider grep for `Refused|_refuse|scrub|survivor` under `template/src` finds
  only unrelated code (`flow._report_refused`, `merge._refuse`, `publish._refuse`, the process
  reaper in `progress.py`): no Do refusal line, no Do scrub, no pre-launch survivor listing.
- **#976 is accepted, but its patch is not on any base.** `pdca-pdca status` prints
  `COMPLETE issue_976 [unpublished] [oversized]`. `results/issue_976/SUMMARY.md` still has mtime
  2026-11-25 15:56:30 and SHA-256 `b7c36526…19851`.
- **#977 has no build.** `pdca-pdca status` prints `PLANNED issue_977 [blocked-by: 950]
  [oversized]`. `results/issue_977/` still holds only `brief.md`, the plan-advisory files and
  `split-lineage.json` (newest 2026-11-24 02:17:42). `results/issue_950/` still holds only
  `brief.md` (2026-11-12 14:06:17). Neither `template/tests/test_evidence_provenance.py` nor
  `template/tests/test_builder_sandbox.py` exists on the base, and criterion (f) needs both to
  pass unmodified.
- **The driver's own status still marks this bundle blocked:** `PLANNED issue_920 [blocked-by:
  977] [oversized]`. The flow launched its Do anyway, as at every earlier launch.

## 2. New at this launch

1. **What started it.** #936's Check finished. Its last advisory (`check-advisory-code-review.md`)
   was written at 02:57:26, its `SUMMARY.md` has mtime 02:57:36.165, and `pdca-pdca status` now
   prints `AWAITING_SIGNOFF issue_936 [22 NEEDS-HUMAN]`. This bundle's new telemetry entry has
   mtime 02:57:36.162, and this builder (PID 412923) started at 02:57:36 under the same flow (PID
   1886470, `pdca-pdca flow 854 855 864 897 898`, started 2026-11-09). Same pattern as before:
   when #936 moves, the flow runs another round, and #920 gets another Do beat.
2. **Where the relaunches come from.** #936 is on its tenth attempt: it has `iteration-v1/` to
   `iteration-v9/`, and `iteration-v9/` was archived at 01:53:14 today. Since then this bundle has
   had three Do launches (01:58:24, 02:35:03, 02:57:36), one per flow round while #936 moved
   through Do and Check. #936 is now at AWAITING_SIGNOFF, so, as at the thirty-ninth launch (in
   the appendix), this should be the last launch of this sweep. The thirty-ninth launch's
   prediction held for its sweep, but the next iterate of #936 started more launches. Expect the
   same after #936's next iterate.
3. **Cost.** The forty-second launch ran from 02:35:03 to 02:40:54, about 5 minutes 50 seconds of
   a max-effort builder session, and changed nothing.
4. **Telemetry.** `loop-telemetry.json` now has 44 entries (one `n: 1`, forty-three `n: 2`) and
   `"iterations_to_pass": 44`, for a bundle that has never been built.

## 3. For the human

The same as the forty-second launch's section 3 (in the appendix):

- **Nothing for Do to decide.** #920 can be built only after #976's accepted patch is folded into
  this bundle's base and #977 (which waits for #950) has been built, accepted and folded too.
- **To stop the relaunches,** take #920 out of the running flow (PID 1886470) until that fold. In
  that flow, each iterate of #936 has been costing #920 a few empty Do launches (section 2,
  item 2).
- **The three follow-ups still stand:** a blocking pre-Do check that each `Depends on` bundle's
  accepted patch is already on the base (a blocking `plan_policy` reason raises `PolicyHold`
  before Do, `driver.py:64-68`, which costs no builder session); re-checking `Depends on` every
  round, not only when the wave opens; and not counting a Do that leaves the bundle PLANNED with
  no `patch.diff` toward `iterations_to_pass` (now 44).
- **Still open for the re-plan or the fold:** the forty-second launch's section 2, item 5. On
  `origin/main`, #782 added `same-wave-refusal.json` and `same-wave-replan-parked`, which #976's
  owner table does not name, so the sibling list in criterion (c) would not cover them.
- **These notes keep growing** (330114 bytes before this launch). Nothing under
  `results/issue_920` is tracked in git (`git ls-files results/issue_920` in pdca-pdca-0.59
  prints nothing), so the appendix is the only copy of the earlier launches' reasoning. I kept it
  unchanged. Trimming it is your call.

## 4. Alternatives ruled out

The same seven as the forty-second launch (its section 4, in the appendix), in short:

1. Build on `f4df6fb` with my own stand-ins for #976's pieces. The brief forbids it ("not
   something Do invents"), and the stand-ins would clash with #976's accepted patch at the fold.
2. Apply #976's `patch.diff` locally and build on top. #977 has no build, criterion (f) needs its
   `test_builder_sandbox.py`, the C4 verify base (folded #976 + #977) does not exist, and the
   human said "Wait for #977".
3. Build only the two helpers that don't need #976 (`brief.py`, `drive_claim.py`). That is
   adjacent work, not the Success criterion.
4. Write a placeholder `patch.diff`, or any other file, so the driver holds this bundle. A write
   made to steer the driver's state is exactly what this issue exists to stop.
5. Stop or signal the flow myself. It is your process and this session's parent.
6. Drop the appendix so the file stops growing. That deletes the only copy of the earlier
   launches' reasoning.
7. Add the external-dependency marker line so the #341 halt holds this bundle. It cannot: the
   halt runs only for a BUILT bundle, and the marker is for a dependency Plan did not name, while
   Plan named this one (`Depends on: 977, 976`).

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. This
file was written under a temp name in the bundle and renamed over the old one only after a script
checked two things: both marker parsers (base `template/src/pdca_harness/assemble.py:1043` and
pdca-pdca-0.59 `src/pdca_harness/assemble.py:947`, each compiled from its real source and each
first shown to flag a probe line) find nothing in the whole new text, appendix included; and the
appendix is the previous file byte for byte. The rename leaves no temp file behind.

## Appendix — the previous `build-notes.md` (330114 bytes, SHA-256 `96c11d7cd25a41779dd944cb97f770dd84488da20210c3ec042dc589d89dd686`, written 2026-11-29 02:40:54), carried unchanged

# Build notes — issue 920, iteration 2: not built (forty-second iteration-2 launch, same stop)

**Result: stopped before building, as the brief tells Do to.** No `patch.diff`, no test file, and
no edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The
bundle stays PLANNED.

Why: the brief builds on "the folded #976 + #977 result". Under *Citations expected* it lists four
#976 interfaces that Do must re-check on the base, and says that if one is missing, "it is a Plan
gap, not something Do invents". All four are still missing on the base, #977 still has no build,
and the ordering note still says "Wait for #977 (human, 2026-11-25)". The base and both
dependencies are as they were at the forty-first launch. The one change since then is on
`origin/main`, which this wave's base does not follow (section 2, item 4), and it brings in neither
#976 nor #977.

What I read at this launch: the brief; the bundle listing with exact times, `loop-telemetry.json`,
`build.memory.jsonl`, `stack-base` and `stack-base-tip`; the previous notes' first 120 lines and a
few greps; the #976, #977, #950 and #909 bundle listings; a grep of #976's `patch.diff`; the files
under `results/` changed since 02:03 today; the process list; symbol searches in the worktree and
in the other harness clone; `git log` and `git diff --stat` of `df948a5..origin/main`; on the base,
`driver.py:55-124`, `dependency_halt.py:1-120` and the marker parser at `assemble.py:1043`; on
`origin/main`, the `state.py` diff against `df948a5` and `flow.py:505-530`, `:540-560`,
`:608-618`; and the pdca-pdca-0.59 marker parser (`src/pdca_harness/assemble.py:947`).

## 1. Re-checked at this launch

Code lines are on `f4df6fb` under `template/src/pdca_harness/` unless marked `origin/main` or
pdca-pdca-0.59.

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. `stack-base` names
  `pdca-integration/main-r940f92e39f76`, which still resolves to `f4df6fbd0cad…`, the same commit
  as `stack-base-tip`. There is no newer integration branch: `origin` has `r547f8028520f` →
  `2d18208`, `r779a4b382b38` → `3abc3af` and `r940f92e39f76` → `f4df6fb`. `brief.md` is unchanged
  (SHA-256 `b76c6927…0686893`).
- **The four #976 interfaces are missing.** `git grep -nE 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused'`
  in the worktree exits 1. `git log --all -S` for each of the three names prints nothing, both in
  this worktree's repo (which now includes the freshly fetched `origin/main`, `237379a`) and in
  `/home/eddie/pdca/pdca-harness`. The by-symbol detail and the anchor table in the appendix still
  hold, because the base has not moved.
- **#976 is accepted, but its patch is not on the base.** `results/issue_976/SUMMARY.md` still has
  mtime 2026-11-25 15:56:30 (SHA-256 `b7c36526…19851`), and no top-level file in that bundle is
  newer. Its §9 reads `Outcome: merged-wider` (`results/issue_976/SUMMARY.md:173`, as the earlier
  launches cite it).
- **#977 has no build.** `results/issue_977/` still holds only `brief.md`, the plan-advisory files
  and `split-lineage.json` (newest 2026-11-24 02:17:42). `results/issue_950/`, which #977 waits
  for, still holds only `brief.md` (2026-11-12 14:06:17). Neither
  `template/tests/test_evidence_provenance.py` nor `template/tests/test_builder_sandbox.py` exists
  on the base, and criterion (f) needs both to pass unmodified.
- **A marker line would not stop the relaunches.** I re-read the #341 Do-exit halt, since the brief
  lists it among the paths that must stay unchanged. It runs only in the BUILT branch of
  `driver.advance` (`driver.py:76-102`). It is off unless `[driver].dependency_halt` is on
  (`dependency_halt.py:34-36`), and it acts only when a detect command confirms the dependency is
  absent (`dependency_halt.py:21-25`). A PLANNED bundle with no `patch.diff` never reaches it. So
  the earlier launches' reading holds, and this file still has no marker line.

## 2. New at this launch

1. **What started it.** #936's builder finished (its `build-notes.md` at 02:34:46,
   `build.memory.jsonl` at 02:34:56). Its `dependency-adjudication.json` was written at
   02:35:03.388, and this bundle's new telemetry entry at 02:35:03.394. This builder (PID 2970243)
   started at 02:35:03 under the same flow (PID 1886470, `pdca-pdca flow 854 855 864 897 898`,
   started 2026-11-09). #936's first gate logs (`gate-logs/C4-verify.log`, `gate-logs/T2-docs.log`)
   appeared at 02:35:19. Same pattern as before: when #936 moves, the flow runs another round, and
   #920 gets another Do beat.
2. **Cost.** The forty-first launch ran from 01:58:24 to 02:03:04, about 4 minutes 40 seconds of a
   max-effort builder session, and changed nothing. #936 is in its Check gates now, so expect one
   more launch like this for every round in which #936, or any other bundle in this flow, moves.
3. **Telemetry.** `loop-telemetry.json` now has 43 entries (one `n: 1`, forty-two `n: 2`) and
   `"iterations_to_pass": 43`, for a bundle that has never been built.
4. **`origin/main` moved; this wave's base did not.** The earlier launches saw `origin/main` at
   `df948a5`. It is now `237379a`, the merge of PR #937, committed 2026-11-29 02:18:49 (the repo's
   `FETCH_HEAD` was written at 02:35:04). `df948a5..origin/main` is 14 commits: PRs #914, #915,
   #925, #930 and #937, for issues #671, #782, #865, #911 and #912. Under
   `template/src/pdca_harness/` they change `cleanup.py`, `flow.py`, `integrate.py`, `merged.py`,
   `publish.py`, `signoff.py` and `state.py` (1808 lines added, 184 removed). They do not touch
   `leaves.py`, `driver.py`, `brief.py` or `drive_claim.py`, the four files this slice changes, and
   they add none of the #976 names. On `origin/main`, `state.state` is at `state.py:370`; the
   brief's `:348` still holds on the base. The brief's other anchors are in files these commits did
   not touch.
5. **For whoever re-plans or folds this: #782 adds two bundle files that #976's owner table does
   not name.** On `origin/main`, `state.py:74` adds `same-wave-refusal.json` (archived with the
   attempt, `state.py:178`), and `state.py:84` adds `same-wave-replan-parked`, which outlives the
   run that wrote it. The flow reads both to decide what a wave does next. `flow._parked`
   (`flow.py:505-517`) stops offering sign-off sessions to a bundle whose refusal record says it
   was offered one and whose refusal row is still open. `flow._replan_parked` (`flow.py:612-618`)
   keeps `_drive_wave` from building an ITERATE_PLAN bundle that has the marker.
   `grep -c 'same-wave\|SAME_WAVE'` on #976's accepted `patch.diff` prints 0. That is expected:
   #976 was accepted on 2026-11-25 and #782 merged on 2026-11-29. What it means for this brief: the
   own-bundle copy in (a) holds "every regular file in the bundle that Do does not own", so it
   covers both files as written. The sibling copy in (c) holds only `brief.md` plus #976's
   `EVIDENCE_OWNERS` names. So on a base with both #976 and #782, a builder could plant or delete
   `same-wave-replan-parked`, or forge `same-wave-refusal.json`, in an unheld sibling, and nothing
   would put it back. Neither file changes what `state.state` returns: `state.py` gained only
   constants and one `DOWNSTREAM_OF_BRIEF` entry, and `state()` itself moved 22 lines with no other
   change. Whether (c) should cover them is Plan's call. I only flag it.

## 3. For the human

The same as the forty-first launch's section 3 (in the appendix), plus item 5 above:

- **Nothing for Do to decide.** #920 can be built only after #976's accepted patch is folded into
  this bundle's base and #977 (which waits for #950) has been built, accepted and folded too.
- **To stop the relaunches,** take #920 out of the running flow (PID 1886470) until that fold.
- **The three follow-ups still stand:** a blocking pre-Do check that each `Depends on` bundle's
  accepted patch is already on the base (a blocking `plan_policy` reason raises `PolicyHold` before
  Do, `driver.py:64-68`, which costs no builder session); re-checking `Depends on` every round, not
  only when the wave opens; and not counting a Do that leaves the bundle PLANNED with no
  `patch.diff` toward `iterations_to_pass`.
- **New:** section 2, item 5 (the two #782 files and the sibling list in (c)), for the re-plan or
  the fold.
- **These notes keep growing** (318884 bytes before this launch). Nothing under
  `results/issue_920` is in git, so the appendix is the only copy of the earlier launches'
  reasoning. I kept it unchanged. Trimming it is your call.

## 4. Alternatives ruled out

The same six as the earlier launches (the forty-first launch's section 4, in the appendix), plus
one checked at this launch:

1. Build on `f4df6fb` with my own stand-ins for #976's pieces. The brief forbids it ("not
   something Do invents"), and the stand-ins would clash with #976's accepted patch at the fold.
2. Apply #976's `patch.diff` locally and build on top. #977 has no build, criterion (f) needs its
   `test_builder_sandbox.py`, the C4 verify base (folded #976 + #977) does not exist, and the human
   said "Wait for #977". The new `origin/main` changes none of this: it has neither patch.
3. Build only the two helpers that don't need #976 (`brief.py`, `drive_claim.py`). That is
   adjacent work, not the Success criterion.
4. Write a placeholder `patch.diff`, or any other file, so the driver holds this bundle. A write
   made to steer the driver's state is exactly what this issue exists to stop.
5. Stop or signal the flow myself. It is your process and this session's parent, and #936 is in
   its Check gates in it.
6. Drop the appendix so the file stops growing. That deletes the only copy of the earlier
   launches' reasoning.
7. Add the external-dependency marker line so the #341 halt holds this bundle. It cannot: the halt
   runs only for a BUILT bundle (section 1). The marker is also for a dependency Plan did not name,
   and Plan named this one (`Depends on: 977, 976`).

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. This
file was written under a temp name in the bundle and renamed over the old one only after a script
checked two things: both marker parsers (base `template/src/pdca_harness/assemble.py:1043` and
pdca-pdca-0.59 `src/pdca_harness/assemble.py:947`, each compiled from its real source and each
first shown to flag a probe line) find nothing in the whole new text, appendix included; and the
appendix is the previous file byte for byte. The rename leaves no temp file behind.

## Appendix — the previous `build-notes.md` (318884 bytes, SHA-256 `e78efaeba3ef17d0329ed35c6a21cb26c1f27a4cc63999b9093d986e1fafec6a`, written 2026-11-29 02:03:04), carried unchanged

# Build notes — issue 920, iteration 2: not built (forty-first iteration-2 launch, same stop)

**Result: stopped before building, as the brief tells Do to.** No `patch.diff`, no test file, and
no edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The
bundle stays PLANNED.

Why: the brief builds on "the folded #976 + #977 result". Under *Citations expected* it lists four
#976 interfaces that Do must re-check on the base, and says that if one is missing, "it is a Plan
gap, not something Do invents". All four are still missing on the base, #977 still has no build,
and the ordering note still says "Wait for #977 (human, 2026-11-25)". Nothing about the base or the
two dependencies has changed since the fortieth launch, which ended 15 seconds before this one
started.

What I read at this launch: the brief; the bundle listing with exact times, `loop-telemetry.json`,
`build.memory.jsonl`, `stack-base` and `stack-base-tip`; the previous notes' first 160 lines, last
3000 bytes and two greps; the #976, #977 and #950 bundle listings; #976's `SUMMARY.md` lines
120-179 and one line of its `iteration-v1/SUMMARY.md`; the files under `results/` changed since
01:40 today; the process list; symbol searches in the worktree and in the other harness clone; and,
in pdca-pdca-0.59, the `merged-wider` mapping (`src/pdca_harness/signoff.py:18-22`,
`src/pdca_harness/state.py:179`) and both `_declared_external_deps` parsers.

## 1. Re-checked at this launch

Code lines are on `f4df6fb` under `template/src/pdca_harness/` unless marked pdca-pdca-0.59.

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. `stack-base` names
  `pdca-integration/main-r940f92e39f76`, which still resolves to `f4df6fb`, the same commit as
  `stack-base-tip`. `brief.md` is unchanged (SHA-256 `b76c6927…0686893`).
- **The four #976 interfaces are missing.** `git grep -nE 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused'`
  in the worktree exits 1. `git log --all -S EVIDENCE_OWNERS` and `git log --all -S PDCA_DO_OUTPUT`
  print nothing, both in this worktree's repo and in `/home/eddie/pdca/pdca-harness`. The
  by-symbol detail and the anchor table in the appendix still hold, because the base has not moved.
- **#976 is accepted, but its patch is not on the base.** Its §9 reads `Outcome: merged-wider`
  (`results/issue_976/SUMMARY.md:173`). That is the value an accept writes (pdca-pdca-0.59
  `signoff.py:22`), and it reads as COMPLETE (pdca-pdca-0.59 `state.py:179`). No top-level file in
  that bundle is newer than its `SUMMARY.md` (2026-11-25 15:56:30).
- **#977 has no build.** `results/issue_977/` still holds only `brief.md`, the plan-advisory files
  and `split-lineage.json` (newest 2026-11-24 02:17:42). `results/issue_950/`, which #977 waits
  for, still holds only `brief.md` (2026-11-12 14:06). Neither
  `template/tests/test_evidence_provenance.py` nor `template/tests/test_builder_sandbox.py` exists
  on the base, and criterion (f) needs both to pass unmodified.

## 2. New at this launch

1. **What started it.** The fortieth launch wrote its notes at 01:58:09.74. This launch's
   telemetry entry was written at 01:58:24.43, and this builder process (PID 1948610) started at
   01:58:24 under the same flow (PID 1886470, started 2026-11-09). In the same round #936 began its
   rebuild: its `sizing.json` and `loop-telemetry.json` at 01:58:40.90, `rubric-snapshot.md` at
   01:58:41.28 and `build.memory.jsonl` at 01:59:26. That matches the fortieth launch's account
   (its section 2): #936 moved in the previous round (its iterate, 01:53:14), so the sweep ran
   another round, and every running bundle got a beat, #920 included.
2. **Cost.** The fortieth launch ran from 01:53:14 to 01:58:09, about five minutes of a max-effort
   builder session, and changed nothing. Expect one more launch like it for every round in which
   #936, or any other bundle in this flow, moves. #936 is in Do now, with Check and assembly still
   ahead of it.
3. **Telemetry.** `loop-telemetry.json` now has 42 entries (one `n: 1`, forty-one `n: 2`) and
   `"iterations_to_pass": 42`, for a bundle that has never been built.

## 3. For the human

The same as the fortieth launch's section 3 (in the appendix):

- **Nothing for Do to decide.** #920 can be built only after #976's accepted patch is folded into
  this bundle's base and #977 (which waits for #950) has been built, accepted and folded too.
- **To stop the relaunches,** take #920 out of the running flow (PID 1886470) until that fold.
- **The three follow-ups still stand:** a blocking pre-Do check that each `Depends on` bundle's
  accepted patch is already on the base (a blocking `plan_policy` reason raises `PolicyHold` before
  Do, which costs no builder session); re-checking `Depends on` every round, not only when the wave
  opens; and not counting a Do that leaves the bundle PLANNED with no `patch.diff` toward
  `iterations_to_pass`.
- **These notes keep growing** (311072 bytes before this launch). Nothing under
  `results/issue_920` is in git, so the appendix is the only copy of the earlier launches'
  reasoning. I kept it unchanged and kept this section short. Trimming it is your call.

There is no external-dependency marker line in this file, on purpose. That marker is for a
dependency Plan did not name, and Plan named this one (`Depends on: 977, 976`). It would not stop
the relaunches either: the assembler reads it only at Check, and this bundle never gets past
PLANNED without a `patch.diff`.

## 4. Alternatives ruled out

The same six as the earlier launches (the fortieth launch's section 4, in the appendix):

1. Build on `f4df6fb` with my own stand-ins for #976's pieces. The brief forbids it ("not
   something Do invents"), and the stand-ins would clash with #976's accepted patch at the fold.
2. Apply #976's `patch.diff` locally and build on top. #977 has no build, criterion (f) needs its
   `test_builder_sandbox.py`, the C4 verify base (folded #976 + #977) does not exist, and the human
   said "Wait for #977".
3. Build only the two helpers that don't need #976 (`brief.py`, `drive_claim.py`). That is
   adjacent work, not the Success criterion.
4. Write a placeholder `patch.diff`, or any other file, so the driver holds this bundle. A write
   made to steer the driver's state is exactly what this issue exists to stop.
5. Stop or signal the flow myself. It is your process and this session's parent, and #936 is
   mid-rebuild in it.
6. Drop the appendix so the file stops growing. That deletes the only copy of the earlier
   launches' reasoning.

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. This
file was first written under a temp name in the bundle and renamed over the old one, only after a
script checked three things: both marker parsers (pdca-pdca-0.59 `src/pdca_harness/assemble.py:947`
and base `template/src/pdca_harness/assemble.py:1043`, each compiled from its real source and each
first shown to flag a probe line) find nothing in the whole new text, appendix included; the
appendix is the previous file byte for byte; and no temp file was left behind.

## Appendix — the previous `build-notes.md` (311072 bytes, SHA-256 `b313e15e2df016d2a15a3685ab6b2e89083cf24479773a33f1b9679b00dfca80`, written 2026-11-29 01:58:09), carried unchanged

# Build notes — issue 920, iteration 2: not built (fortieth iteration-2 launch, same stop)

**Result: stopped before building, as the brief tells Do to.** No `patch.diff`, no test file, and
no edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The
bundle stays PLANNED.

Why: the brief builds on "the folded #976 + #977 result". Under *Citations expected* it lists four
#976 interfaces that Do must re-check on the base, and says that if one is missing, "it is a Plan
gap, not something Do invents". All four are still missing on the base, and #977 still has no
build. The ordering note says the same: "Wait for #977 (human, 2026-11-25)". Nothing about the base
has changed since the thirty-ninth launch. What is new is what started this launch, and a
correction to what the thirty-ninth launch predicted (section 2).

What I read at this launch: the brief; the bundle listing, `loop-telemetry.json`,
`build.memory.jsonl`, `stack-base` and `stack-base-tip`; the previous notes' first 145 lines, last
1200 bytes and headings; the #976, #977 and #950 bundle listings; the `Outcome` lines of
`results/issue_936/iteration-v9/SUMMARY.md`; the files under `results/` changed since 22:40
yesterday; the process list; symbol searches in the worktree and in the other harness clone; and,
in pdca-pdca-0.59, `flow.py:505-584` and `:1750-1811`, `driver.py:40-79`, the function list of
`plan_policy.py`, `pdca.toml:52`, `:77` and `:255-260`, and both `_declared_external_deps` parsers.

## 1. Re-checked at this launch

Code lines are on `f4df6fb` under `template/src/pdca_harness/` unless marked pdca-pdca-0.59.

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. That is this bundle's `stack-base-tip`, and
  `pdca-integration/main-r940f92e39f76` (`stack-base`) still points at it. `brief.md` is unchanged
  (SHA-256 `b76c6927…0686893`, the same as at the last launch).
- **The four #976 interfaces are missing.** `git grep -nE 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused'`
  in the worktree exits 1. `git log --all -S EVIDENCE_OWNERS` and `git log --all -S PDCA_DO_OUTPUT`
  print nothing, both in the worktree's repo (`/home/eddie/pdca/pdca-harness-0.59/.git`) and in the
  other clone (`/home/eddie/pdca/pdca-harness`), so no local ref in either repo carries #976's
  patch. By symbol:
  1. No `state.EVIDENCE_OWNERS`.
  2. No refusal line and no `DoRefused`-style raise on a `BaseException` path. `do_build`
     (`leaves.py:2394`) catches only `Exception` (`:2424`). In `_do_build_command` (`:2487`) the
     launch (`_invoke_leaf_resilient`, called at `:2557`, defined at `:708`) has only
     `except OSError` (`:2565`).
  3. No output directory and no scrub. `_build_prompt` (`:2585`) still tells the builder to write
     its files "in the bundle directory" (`:2615`).
  4. No pre-launch listing of survivors.
- **#977 has no build.** `results/issue_977/` still holds only `brief.md`, the plan-advisory files
  and `split-lineage.json` (newest 2026-11-24 02:17). `results/issue_950/` holds only `brief.md`.
  Neither `template/tests/test_evidence_provenance.py` nor `template/tests/test_builder_sandbox.py`
  exists on the base, and criterion (f) needs both to pass unmodified.
- **#976's bundle** has not changed since 2026-11-25 15:56 (its `SUMMARY.md`). It is accepted, as
  the earlier launches read from its §9, but its patch is not on the base.

## 2. New at this launch

1. **What started it.** #936 was signed off `iterated-to-Do`
   (`results/issue_936/iteration-v9/SUMMARY.md:157`). In the next sweep round, #936's iterate (its
   `iteration-v9/` archive, new `brief.md` and `deferred-findings.json`, written from 01:53:14.473
   to .493) and this launch (its telemetry entry, 01:53:14.487) ran side by side. That round comes
   from the wave loop's next pass, whose `_build_all` (`flow.py:1777` in pdca-pdca-0.59) advances
   every bundle not in `state.HALTED`.
2. **Correction: #920 is relaunched once per sweep round, not once per pass.** The thirty-ninth
   launch expected its sweep to end after it. It did, but that does not end the relaunches.
   `_running` (`flow.py:520-523` in pdca-pdca-0.59) is true for any state outside `state.HALTED`,
   PLANNED included, and both sweeps give every running bundle one beat per round
   (`_beat_sweep_serial`, `flow.py:550-556`; `_beat_sweep_pooled`, `:572-577`). A sweep stops only
   after a round in which no bundle moved. So while #936 goes through its rebuild, Check and
   assembly, each round is one more full #920 builder session, and each later pass of the wave (a
   new #936 sign-off, for example) starts another sweep. The wave's pass cap is
   `max_passes = 20` (`pdca.toml:52`).
3. **The dependency halt is on in this instance, but cannot catch this.** The thirty-ninth launch
   said `[driver].dependency_halt` defaults to off. Here it is on (`pdca.toml:260`). It still runs
   only for a BUILT bundle (`driver.py:76-92` in pdca-pdca-0.59), and #920 never reaches BUILT
   without a `patch.diff`.
4. **Telemetry.** `loop-telemetry.json` has 41 entries (one `n: 1`, forty `n: 2`) and
   `"iterations_to_pass": 41`, for a bundle that has never been built.

## 3. For the human

- **Nothing for Do to decide.** #920 can be built only after #976 is folded into this bundle's
  base and #977 (which waits for #950) has been built, accepted and folded too. Every launch until
  then ends here, and each one costs a full builder session.
- **To stop the relaunches:** take #920 out of the running flow (PID 1886470, started 2026-11-09,
  the parent of this builder session) until that fold. Going by section 2, it will otherwise be
  launched again on each sweep round while #936 is moving.
- **Follow-ups worth filing** (the earlier launches' three; the first is now more concrete):
  1. A blocking pre-Do check for a `Depends on` bundle whose accepted patch is not on the base
     yet. The driver already has the place for it: a blocking `plan_policy` reason raises
     `PolicyHold` before Do (`driver.py:51-68` in pdca-pdca-0.59), which costs no builder
     session. Today `plan_policy.evaluate` (`plan_policy.py:282`) blocks only on an unregistered
     external dependency (`dependency_reasons`, `:219`). "Is the dependency COMPLETE" is not
     enough: #976 is accepted and still missing from the base. Checking that the base already
     carries the dependency's accepted patch would catch both #976 and #977.
  2. Re-check `Depends on` on every round, not only when the wave opens.
  3. Don't count a Do that leaves the bundle PLANNED with no `patch.diff` toward
     `iterations_to_pass` (now 41).
- **These notes grow by one section per launch** (301442 bytes before this one). Nothing under
  `results/issue_920` is in git (`git status` in pdca-pdca-0.59 lists the whole directory as
  untracked), so the appendix is the only copy of the earlier launches' reasoning. I kept it
  unchanged and kept this section short; trimming the chain is your call.

There is no external-dependency marker line in this file, on purpose. That marker is for a
dependency Plan did not name, and Plan named this one (`Depends on: 977, 976`). It would not stop
the relaunches either (section 2, item 3).

## 4. Alternatives ruled out

The same six as the earlier launches (the appendix has the longer reasoning):

1. **Build on `f4df6fb` with my own stand-ins for #976's pieces.** The brief forbids it ("not
   something Do invents"), and the stand-ins would clash with #976's accepted patch at the fold.
2. **Apply #976's `patch.diff` locally and build on top.** #977 has no build, criterion (f) needs
   #977's `test_builder_sandbox.py`, the C4 verify base (folded #976 + #977) does not exist, and
   the human said "Wait for #977".
3. **Build only the two helpers that don't need #976** (`brief.py`, `drive_claim.py`). That is
   adjacent work, not the Success criterion, and a `patch.diff` would send a slice that cannot
   meet (a)-(d) through a full Check.
4. **Write a placeholder `patch.diff`, or any other file, so the driver holds this bundle.** A
   write made to steer the driver's state is exactly what this issue exists to stop.
5. **Stop or signal the flow myself.** It is your process and this session's parent, and #936 in
   the same flow is mid-iteration.
6. **Drop the appendix so the file stops growing.** That deletes the only copy of the earlier
   launches' reasoning.

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. This
file was first written as a temp file in the bundle and renamed over the old one, and only after a
script checked three things: both marker parsers find nothing in the whole new text, appendix
included (pdca-pdca-0.59 `src/pdca_harness/assemble.py:947`, base
`template/src/pdca_harness/assemble.py:1043`, each compiled from its real source and each first
shown to flag a probe line); the appendix is the previous file byte for byte; and no other file was
left behind.

## Appendix — the previous `build-notes.md` (301442 bytes, SHA-256 `a9e3a4d455e9ae153416722686f379cf06e1224b6cf6f90f1f14678cd65c26d6`, written 2026-11-28 22:44:23), carried unchanged

# Build notes — issue 920, iteration 2: not built (thirty-ninth iteration-2 launch, same stop)

**Result: stopped before building, as the brief tells Do to.** No `patch.diff`, no test file, and
no edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The
bundle stays PLANNED.

Why: the brief builds on "the folded #976 + #977 result". Under *Citations expected* it lists four
#976 interfaces that Do must re-check on the base, and says that if one is missing, "it is a Plan
gap, not something Do invents". All four are still missing on the base, #976's accepted patch is
still not on it, and #977 still has no build. The ordering note says the same: "Wait for #977
(human, 2026-11-25)". Nothing has changed since the thirty-eighth launch.

What I read at this launch: the brief; the bundle listing, `loop-telemetry.json`,
`build.memory.jsonl`, `stack-base` and `stack-base-tip`; parts of the previous notes (first and
last 3000 bytes, the headings, lines 20-143, which are the thirty-eighth launch's own sections, and
two greps); the #976, #977, #950 and #936 bundle listings, #976's §9, #936's §9 and the head of its
brief; the process list; the files under `results/` changed since 20:00; symbol searches, two
`git apply --check` dry runs and `assemble.py:1043-1064` in the worktree; and, in pdca-pdca-0.59,
`flow.py:500-600`, `driver.py:70-110`, `dependency_halt.py:1-64`, `config.py:452-470`,
`assemble.py:947-968`, and greps for `merged-wider` and `HALTED`.

## 1. Re-checked at this launch

Code lines are on `f4df6fb` under `template/src/pdca_harness/` unless marked pdca-pdca-0.59.

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. That is this bundle's `stack-base-tip`;
  `stack-base` is `pdca-integration/main-r940f92e39f76`. `$PDCA_VERIFY_BASE` is unset in this
  session. `brief.md` is unchanged since 2026-11-25 03:25 (SHA-256 `b76c6927…0686893`).
- **The four #976 interfaces are missing.** `git grep -nE 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused'`
  in the worktree exits 1, and `git log --all -S` finds no commit on any ref for
  `EVIDENCE_OWNERS` or `PDCA_DO_OUTPUT`. By symbol:
  1. No `state.EVIDENCE_OWNERS`.
  2. No refusal line and no `DoRefused`-style raise on a `BaseException` path. `do_build`
     (`leaves.py:2394`) catches only `Exception` (`:2424`). In `_do_build_command` (`:2487`) the
     launch (`_invoke_leaf_resilient`, `:2557`) has only `except OSError` (`:2565`).
  3. No output directory and no scrub. `_build_prompt` (`:2585`) still tells the builder to write
     its files "in the bundle directory" (`:2615`).
  4. No pre-launch listing of survivors. In `_do_build_command`, `_record_loop_attempt` (`:2495`)
     and `worktree.ensure` (`:2499`) are followed only by setup, the first prompt (`:2545`),
     `prompt_for` (`:2548-2553`) and the launch (`:2557`).
- **#976 is accepted but not on the base.** Its §9 reads `Outcome: merged-wider`, which is the
  accept outcome (`signoff.py:22`, `state.py:179` in pdca-pdca-0.59). In the worktree,
  `git apply --check` of `results/issue_976/patch.diff` (SHA-256 `ec66446a…7409554`) succeeds and
  `git apply --check -R` fails (`template/tests/test_evidence_provenance.py: No such file or
  directory`). Both are dry runs; `git status --short` still prints nothing.
- **#977 has no build.** `results/issue_977/` still holds only `brief.md`, the plan-advisory
  files and `split-lineage.json` (newest 2026-11-24 02:17). `results/issue_950/` holds only
  `brief.md`. Neither `template/tests/test_evidence_provenance.py` nor
  `template/tests/test_builder_sandbox.py` exists on the base, and criterion (f) needs both to
  pass unmodified.

## 2. New at this launch

1. **This is the relaunch the thirty-eighth launch predicted.** #936 reached AWAITING_SIGNOFF at
   22:34:24, which counted as progress for that sweep round. This launch's telemetry entry was
   written at 22:38:45.
2. **This should be the last launch of this sweep.** Under `results/`, only #936 and #920 have
   files changed since 20:00 today, and #936 is at AWAITING_SIGNOFF, which is in `state.HALTED`
   (`state.py:32` in pdca-pdca-0.59). So #920 is the only bundle still running in this round
   (`_running`, `flow.py:520`). This launch leaves #920 PLANNED, which is no progress
   (`_advance_one`, `flow.py:510-517`), so the sweep returns (`_beat_sweep_pooled`, `:573-577`,
   or `_beat_sweep_serial`, `:555-556`). I did not trace what the flow does after that, so a
   later pass may still launch #920 again. The flow process (PID 1886470) started 2026-11-09 and
   `flow.py` was last changed 2026-11-02, so the running code is the code I read.
3. **Telemetry.** `loop-telemetry.json` now has 40 entries (one `n: 1`, thirty-nine `n: 2`) and
   `"iterations_to_pass": 40`, for a bundle that has never been built.

## 3. For the human

- **Nothing for Do to decide.** #920 can be built only after #976 is folded into this bundle's
  base and #977 (which waits for #950) has been built, accepted and folded too. Every launch
  until then ends here.
- **To stop the relaunches:** leave #920 out of the flow until that fold. This sweep should end
  after this launch (section 2, item 2), but I can't rule out a later pass starting it again.
- **Follow-ups worth filing** (from the earlier launches, still open):
  1. A blocking pre-Do check for a `Depends on` bundle whose work is not on the base yet. "Is it
     COMPLETE" is not enough: #976 is COMPLETE and still missing from the base. A check that the
     base already carries the dependency's accepted patch (the `git apply --check -R` in
     section 1) would catch both #976 and #977.
  2. Re-check `Depends on` on every round, not only when the wave opens.
  3. Don't count a Do that leaves the bundle PLANNED with no `patch.diff` toward
     `iterations_to_pass` (now 40).
- **These notes grow by one section per launch** (291875 bytes before this one; the appendix
  chain holds 28 sections, launches 11 to 38). Nothing under `results/issue_920` is in git, so
  the appendix is the only copy of the earlier launches' reasoning. I kept it unchanged; trimming
  it is your call.

There is no external-dependency marker line in this file, on purpose. That marker is for a tool,
service or topology Plan did not list, and Plan did list this dependency (`Depends on: 977, 976`).
As the earlier launches found, it would not stop the relaunches either: the #341 halt runs only in
the `elif s == state.BUILT:` branch of `driver.advance` (`driver.py:76` in pdca-pdca-0.59), only
when `[driver].dependency_halt` is on (`config.py:467`, default `False`), and this bundle never
reaches BUILT without a `patch.diff`.

## 4. Alternatives ruled out

The same six as the earlier launches:

1. **Build on `f4df6fb` with my own stand-ins for #976's pieces** (owner table, refusal path,
   output directory, pre-launch listing). The brief forbids it ("not something Do invents"), and
   the stand-ins would clash with #976's accepted patch when that is folded.
2. **Apply #976's `patch.diff` locally and build on top.** It applies cleanly and #976 is
   accepted, but #977 has no build, criterion (f) needs #977's `test_builder_sandbox.py`, and the
   C4 verify base (`$PDCA_VERIFY_BASE` = folded #976 + #977) does not exist, so the gate could
   not run the red legs the brief asks for. It also goes against "Wait for #977".
3. **Build only the two helpers that don't need #976** (the exact-path helper in `brief.py`, the
   three-state claim helper in `drive_claim.py`). That is adjacent work, not the Success
   criterion, and a `patch.diff` would send the bundle through a full Check for a slice that
   cannot meet (a)-(d).
4. **Write a placeholder `patch.diff`, or any other file, so the driver holds this bundle.** A
   write made to steer the driver's state is exactly what this issue exists to stop.
5. **Stop or signal the flow myself.** It is your process and this session's parent, and #936 in
   the same flow is waiting for your sign-off.
6. **Drop the appendix so the file stops growing.** That deletes the only copy of the earlier
   launches' reasoning.

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. The
script that wrote this file refused to write unless both marker parsers returned `[]` for the
whole new text, appendix included: the instance's (`assemble._declared_external_deps`,
`src/pdca_harness/assemble.py:947` in pdca-pdca-0.59) and the base's
(`template/src/pdca_harness/assemble.py:1043`). Each was compiled from its real source file, and
each first flagged a probe marker line, so an empty result is a real check. The script also
checked that the appendix below is the previous file byte for byte (291875 bytes, SHA-256
`ab9092a5…b8d8ed8`). The only other file it wrote was a temp file in the bundle, renamed over this
one; Python ran with `-B`, so no bytecode was written.

## Appendix — the previous `build-notes.md` (291875 bytes, SHA-256 `ab9092a5164ed9c8e9eeaa125c9761fe66e72d67460d12f846d4796e8b0d8ed8`, written 2026-11-28 22:38:31), carried unchanged

# Build notes — issue 920, iteration 2: not built (thirty-eighth iteration-2 launch, same stop)

**Result: stopped before building, as the brief tells Do to.** No `patch.diff`, no test file, and
no edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The
bundle stays PLANNED.

Why: the brief builds on "the folded #976 + #977 result". Under *Citations expected* it lists four
#976 interfaces that Do must re-check on the base, and says that if one is missing, "it is a Plan
gap, not something Do invents". All four are still missing on the base, and #977 still has no
build. The brief's ordering note says the same: "Wait for #977 (human, 2026-11-25)". None of this
has changed since the thirty-seventh launch.

What I read at this launch: the brief; the bundle listing, `loop-telemetry.json`,
`build.memory.jsonl`, `stack-base` and `stack-base-tip`; the headings and lines 1-160 of the
previous notes (the thirty-seventh launch's own sections, not the appendix chain); the Do launch
code on the base (`leaves.py:2487-2576`) and symbol searches; the #976, #977, #950 and #936 bundle
listings and states; the process list; and, in pdca-pdca-0.59, `flow.py:495-590`, `state.py:32`
and `assemble._declared_external_deps` (`src/pdca_harness/assemble.py:947`).

## 1. Re-checked at this launch

Code lines are on `f4df6fb` under `template/src/pdca_harness/` unless marked pdca-pdca-0.59.

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. That is this bundle's `stack-base-tip`;
  `stack-base` is `pdca-integration/main-r940f92e39f76`. Local `main` (`565b373`) is an ancestor
  of it (`git log f4df6fb..main` prints nothing). `$PDCA_VERIFY_BASE` is unset in this session.
- **The four #976 interfaces are missing.** `git grep -nE 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused'`
  in the worktree finds nothing (exit 1), and `git log --all -S` finds no commit for any of the
  three names. By symbol:
  1. No `state.EVIDENCE_OWNERS`.
  2. No refusal line and no `DoRefused`-style raise on a `BaseException` path. `do_build`
     (`leaves.py:2394`) catches only `Exception` (`:2424`). In `_do_build_command` (`:2487`) the
     launch (`_invoke_leaf_resilient`, `:2557`) has only `except OSError` (`:2565`).
  3. No output directory and no scrub. `_build_prompt` (`:2585`) still tells the builder to write
     its files "in the bundle directory" (`:2615`).
  4. No pre-launch listing of survivors. In `_do_build_command`, `_record_loop_attempt` (`:2495`)
     and `worktree.ensure` (`:2499`) are followed only by the worktree and guard setup
     (`:2500-2530`), the first prompt (`:2545`), `prompt_for` (`:2548-2553`) and the launch
     (`:2557`).
- **#976's patch is still not on the base.** In the worktree, `git apply --check` of
  `/home/eddie/pdca/pdca-pdca-0.59/results/issue_976/patch.diff` succeeds, and `git apply --check -R`
  fails (`template/tests/test_evidence_provenance.py: No such file or directory`;
  `template/tests/test_do_confine.py:11` does not apply). Both are dry runs; `git status --short`
  still prints nothing after them.
- **#977 has no build.** `results/issue_977/` holds only `brief.md`,
  `plan-advisory-plan-reviewer.md` (and its `.memory.jsonl`), `plan-advisory-benefit.json` and
  `split-lineage.json`; the newest is from 2026-11-24 02:17:42. `results/issue_950/` holds only
  `brief.md`. Criterion (f) needs #976's `test_evidence_provenance.py` and #977's
  `test_builder_sandbox.py` to pass unmodified; neither file is in `template/tests/`.
- **States** (`state.state` in pdca-pdca-0.59): #920 PLANNED, #976 COMPLETE, #977 PLANNED, #950
  PLANNED, #936 AWAITING_SIGNOFF. The order is still: #950, then #977 (with #976 folded in), then
  this bundle.

## 2. New at this launch

1. **#936 is waiting for sign-off.** Its `SUMMARY.md` was written at 22:34:24.194 and
   `state.state` reads AWAITING_SIGNOFF. This launch's `loop-telemetry.json` entry was written at
   22:34:24.190, so this launch and #936's move to AWAITING_SIGNOFF fall in the same sweep round.
   The thirty-seventh launch predicted this relaunch. I only listed #936's bundle; I did not touch
   it.
2. **Telemetry.** `loop-telemetry.json` has 39 entries (one `n: 1`, thirty-eight `n: 2`) and
   `"iterations_to_pass": 39`, for a bundle that has never been built.
3. **When the relaunches should stop.** In pdca-pdca-0.59, `_beat_sweep_pooled` (`flow.py:559`)
   starts a new round as long as the last one made progress (`:576`). A bundle makes progress when
   its state changes (`_advance_one`, `:510-517`). Only bundles outside `state.HALTED` take part
   (`_running`, `:520`; `eligible`, `:573`), and `HALTED` includes AWAITING_SIGNOFF
   (`state.py:32`). #936's move to AWAITING_SIGNOFF counts as progress for this round, so expect
   one more #920 launch. #936 will not be in that round. If no other bundle in the wave is still
   running, that launch makes no progress either and the sweep returns. I did not trace what the
   flow does after the sweep returns; `_advance_one`'s docstring says "a later `_drive_and_act`
   pass re-drives it".

## 3. For the human

- **Nothing for Do to decide.** #920 can be built only after #976 is folded into this bundle's
  base and #977 (which waits for #950) has finished a cycle and is folded too. Every launch until
  then ends here.
- **To stop the relaunches:** #936 now waits for your sign-off in the same flow (PID 1886470).
  That is the natural point to restart the flow without #920, or to leave #920 out until the fold.
  If you leave the flow running, see section 2, item 3.
- **Follow-ups worth filing** (from the earlier launches, still open):
  1. A blocking pre-Do check for a `Depends on` bundle whose work is not on the base yet. A plain
     "is it COMPLETE" check would hold #920 for #977, but not for #976, which is COMPLETE and still
     missing from the base. A check that the base already carries the dependency's accepted patch
     (a `git apply --check -R` like the one in section 1) would catch both. Each of these launches
     would then be one "held before Do" line instead of a full builder session.
  2. Re-check `Depends on` on every round, not only when the wave opens.
  3. Don't count a Do that leaves the bundle PLANNED with no `patch.diff` toward
     `iterations_to_pass` (now 39).
- **These notes grow by one section per launch** (282083 bytes before this one, 27 sections:
  launches 11 to 37). Nothing under `results/issue_920` is tracked in git (`git ls-files
  results/issue_920` in pdca-pdca-0.59 lists nothing), so the appendix is the only copy of the
  earlier launches' reasoning. I kept it unchanged; trimming is your call.

There is no external-dependency marker line in this file, on purpose. That marker is for a tool,
service or topology Plan did not list, and Plan did list this dependency (`Depends on: 977, 976`).

## 4. Alternatives ruled out

The same six as the earlier launches:

1. **Build on `f4df6fb` with my own stand-ins for #976's pieces** (owner table, refusal path,
   output directory, pre-launch listing). The brief forbids it ("not something Do invents"), and
   the stand-ins would clash with #976's accepted patch when that is folded.
2. **Apply #976's `patch.diff` locally and build on top.** It applies cleanly (section 1) and #976
   is accepted, but #977 has no build, criterion (f) needs #977's `test_builder_sandbox.py`, and
   the C4 verify base (`$PDCA_VERIFY_BASE` = folded #976 + #977) does not exist, so the gate could
   not run the red legs the brief asks for. It also goes against "Wait for #977".
3. **Build only the two helpers that don't need #976** (the exact-path helper in `brief.py`, the
   three-state claim helper in `drive_claim.py`). That is adjacent work, not the Success criterion,
   and any `patch.diff` would send the bundle through a full Check for a slice that cannot meet
   (a)-(d).
4. **Write a placeholder `patch.diff`, or any other file, so the driver holds this bundle.** A write
   made to steer the driver's state is exactly what this issue exists to stop.
5. **Stop or signal the flow myself.** It is your process, it is about to hand #936 to you for
   sign-off, and it is this session's parent.
6. **Drop the appendix so the file stops growing.** That deletes the only copy of the earlier
   launches' reasoning (27 sections, 282083 bytes; nothing under `results/issue_920` is in git).

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. The
script that wrote this file refused to write unless both marker parsers returned `[]` for the whole
new text, appendix included: the instance's (`assemble._declared_external_deps`,
`src/pdca_harness/assemble.py:947` in pdca-pdca-0.59) and the base's
(`template/src/pdca_harness/assemble.py:1043`). Each ran in its own Python process, and each first
flagged a probe marker line fed to it the same way, so an empty result is a real check. The script
also checked that the appendix below is the previous file byte for byte (282083 bytes, SHA-256
`00eaa964…dd2a43a`). It wrote no other file; Python ran with `-B`, so no bytecode was written.

## Appendix — the previous `build-notes.md` (282083 bytes, SHA-256 `00eaa9640560a520e66c1f990bf5acd56909c1f027d3590dff78638dddf2a43a`, written 2026-11-28 22:13:01), carried unchanged

# Build notes — issue 920, iteration 2: not built (thirty-seventh iteration-2 launch, same stop)

**Result: stopped before building, as the brief tells Do to.** No `patch.diff`, no test file, and
no edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The
bundle stays PLANNED.

Why: the brief builds on "the folded #976 + #977 result". Under *Citations expected* it lists four
#976 interfaces that Do must re-check on the base, and says that if one is missing, "it is a Plan
gap, not something Do invents". All four are still missing on the base, and #977 has still not
been built. The brief's ordering note says the same: "Wait for #977 (human, 2026-11-25)".

What I read at this launch: the brief; the bundle listing, `loop-telemetry.json`,
`build.memory.jsonl`, `stack-base` and `stack-base-tip`; lines 1-152 of the previous notes (the
thirty-sixth launch's own sections, not the appendix chain); the Do launch code on the base
(`leaves.py:2487-2575`, `:2608-2620`) and symbol searches; the #976, #977, #950 and #936 bundle
listings and states; #976's `SUMMARY.md` §9; the process list; and, in pdca-pdca-0.59,
`assemble._declared_external_deps` (`src/pdca_harness/assemble.py:947`), `signoff.py:16-23` and
`state.py:177-180`.

## 1. Re-checked at this launch

Code lines are on `f4df6fb` under `template/src/pdca_harness/` unless marked pdca-pdca-0.59.

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. That is this bundle's `stack-base-tip`.
  `stack-base` is `pdca-integration/main-r940f92e39f76`, committed 2026-11-24 02:34, a day before
  #976 was built. `$PDCA_VERIFY_BASE` is unset in this session.
- **The four #976 interfaces are missing.** `git grep -nE 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused'`
  in the worktree finds nothing (exit 1), and `git log --all -S` finds no commit for any of the
  three names. By symbol:
  1. No `state.EVIDENCE_OWNERS`. The only tables of bundle names are `DOWNSTREAM_OF_BRIEF`
     (`state.py:121`), `DOWNSTREAM_GLOBS` (`state.py:164`) and `CYCLE_EVIDENCE_ONLY`
     (`state.py:183`).
  2. No refusal line and no `DoRefused`-style raise on a `BaseException` path. `do_build`
     (`leaves.py:2394`) catches only `Exception` (`:2424`). In `_do_build_command` (`:2487`) the
     launch (`_invoke_leaf_resilient`, `:2557`) has only `except OSError` (`:2565`).
  3. No output directory and no scrub. `_build_prompt` (`:2585`) still tells the builder to write
     its files "in the bundle directory" (`:2615-2616`).
  4. No pre-launch listing of survivors. In `_do_build_command`, after `_record_loop_attempt`
     (`:2495`) and `worktree.ensure` (`:2499`) come only the worktree and guard setup
     (`:2500-2530`), the first prompt (`:2545`) and `prompt_for` (`:2548-2553`), then the launch
     (`:2557`).
- **#976's patch is not on the base.** In the worktree, `git apply --check` of
  `/home/eddie/pdca/pdca-pdca-0.59/results/issue_976/patch.diff` succeeds and `git apply --check -R`
  fails (`template/tests/test_evidence_provenance.py: No such file or directory`). Both are dry
  runs; `git status --short` still prints nothing after them.
- **#977 has not been built.** `results/issue_977/` holds only `brief.md`,
  `plan-advisory-benefit.json`, `plan-advisory-plan-reviewer.md` (and its `.memory.jsonl`) and
  `split-lineage.json`, the newest from 2026-11-24 02:17:42. `template/tests/` has neither
  `test_evidence_provenance.py` (#976) nor `test_builder_sandbox.py` (#977). Criterion (f) needs
  both to pass unmodified.
- **States** (`state.state` in pdca-pdca-0.59): #920 PLANNED, #976 COMPLETE, #977 PLANNED, #950
  PLANNED (`results/issue_950/` holds only `brief.md`), #936 BUILT. The order is still: #950, then
  #977 (with #976 folded in), then this bundle.

## 2. New at this launch

1. **#936 has left Do and is in Check.** Its `patch.diff` is from 22:01:37, `build-notes.md` from
   22:08:06, `dependency-adjudication.json` from 22:08:23, and `gate-logs/` (`C4-verify.log`,
   `T2-docs.log`) from 22:08:37; `state.state` reads BUILT. A `engine/scripts/run-suite.sh`
   (PID 3103369) and its `unittest discover -s tests` child (PID 3103371), both started 22:08:37,
   run in lane l1's worktree (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l1`), which fits #936's
   gate run. This session (PID 3102060, started 22:08:23) is again a child of flow PID 1886470. I
   only listed #936's bundle; I did not touch it.
2. **What #976's "Outcome: merged-wider" means.** `results/issue_976/SUMMARY.md:173` reads
   `- Outcome: merged-wider`. That is the token an accept writes (`signoff.py:22`, pdca-pdca-0.59)
   and it reads as COMPLETE (`state.py:179`, pdca-pdca-0.59). So #976 is accepted, but its patch
   is still on no commit of the target repo (section 1). Being accepted does not put it on this
   bundle's base; only a fold does.
3. **Telemetry.** `loop-telemetry.json` has 38 entries (one `n: 1`, thirty-seven `n: 2`) and
   `"iterations_to_pass": 38`, for a bundle that has never been built.
4. **When the relaunches should stop.** Going by the thirty-sixth launch's reading of the sweep
   (`flow.py:510-517`, `:572-577`, pdca-pdca-0.59; I did not re-read it), #920 is relaunched once
   per round for as long as another bundle in the sweep changes state. #936's next move out of
   BUILT is such a change, so at least one more #920 launch is likely after this one.
5. **A side observation, not traced.** The `By / date` line of #976's accept
   (`results/issue_976/SUMMARY.md:175`) and of its three iterate rounds (`iteration-v1..v3`) all
   read 2026-11-09, but the bundle was created on 2026-11-24 and built on 2026-11-25. Flow PID
   1886470 started on 2026-11-09 03:55:49. The date may be taken once when the flow starts. That
   would make sign-off records carry a wrong date; worth a look, but it is outside this slice.

## 3. For the human

- **Nothing for Do to decide.** #920 can be built only after #976 is folded into this bundle's
  base and #977 (which waits for #950) has finished a cycle and is folded too. Every launch until
  then ends here.
- **To stop the relaunches now:** stop flow PID 1886470 and restart it without #920, or restart it
  after the fold. #936 is in Check in the same flow, so the cleanest moment is when the flow next
  stops for #936's sign-off. If you leave it, the relaunches should end by themselves once #936
  halts (section 2, item 4).
- **Follow-ups worth filing** (from the earlier launches, still open):
  1. A blocking pre-Do reason in `plan_policy` for a `Depends on` bundle whose work is not on the
     base yet. Per the thirty-sixth launch, the only blocking codes today come from the brief's
     *External dependencies* field (`plan_policy.py:63`, `:219`, pdca-pdca-0.59), and nothing reads
     `Depends on`. A plain "is it COMPLETE" check would hold #920 for #977, but not for #976, which
     is COMPLETE and still missing from the base. A check that the base already carries the
     dependency's accepted patch (a `git apply --check -R` like the one in section 1) would catch
     both. Each of these launches would then be one "held before Do" line instead of a full
     builder session.
  2. Re-check `Depends on` on every round, not only when the wave opens.
  3. Don't count a Do that leaves the bundle PLANNED with no `patch.diff` toward
     `iterations_to_pass` (now 38).
- **These notes grow by one section per launch** (271129 bytes before this one). Nothing under
  `results/issue_920` is tracked in git (`git ls-files results/issue_920` in pdca-pdca-0.59 lists
  nothing), so the appendix is the only copy of the earlier launches' reasoning. It holds 26
  sections (launches 11 to 36). I kept it unchanged; trimming is your call.

There is no external-dependency marker line in this file, on purpose. That marker is for a tool,
service or topology Plan did not list, and Plan did list this dependency (`Depends on: 977, 976`).
Per the earlier launches, the driver also reads the marker only once a bundle is BUILT (the #341
adjudication sits in the `elif s == state.BUILT:` branch of `driver.advance`), and this bundle
stays PLANNED.

## 4. Alternatives ruled out

The same six as the earlier launches:

1. **Build on `f4df6fb` with my own stand-ins for #976's pieces** (owner table, refusal path,
   output directory, pre-launch listing). The brief forbids it ("not something Do invents"), and
   the stand-ins would clash with #976's accepted patch when that is folded.
2. **Apply #976's `patch.diff` locally and build on top.** It applies cleanly (section 1) and #976
   is now accepted, but #977 has no build, criterion (f) needs #977's `test_builder_sandbox.py`,
   and the C4 verify base (`$PDCA_VERIFY_BASE` = folded #976 + #977) does not exist, so the gate
   could not run the red legs the brief asks for. It also goes against "Wait for #977".
3. **Build only the two helpers that don't need #976** (the exact-path helper in `brief.py`, the
   three-state claim helper in `drive_claim.py`). That is adjacent work, not the Success criterion,
   and any `patch.diff` would send the bundle through a full Check for a slice that cannot meet
   (a)-(d).
4. **Write a placeholder `patch.diff`, or any other file, so the driver holds this bundle.** A write
   made to steer the driver's state is exactly what this issue exists to stop.
5. **Stop or signal the flow myself.** It is your process, it is driving #936's Check right now,
   and it is this session's parent.
6. **Drop the appendix so the file stops growing.** That deletes the only copy of the earlier
   launches' reasoning (26 sections, 271129 bytes; nothing under `results/issue_920` is in git).

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. The
script that wrote this file refused to write unless both marker parsers returned `[]` for the whole
new text, appendix included: the instance's (`assemble._declared_external_deps`,
`src/pdca_harness/assemble.py:947` in pdca-pdca-0.59) and the base's
(`template/src/pdca_harness/assemble.py:1043`). Just before, both parsers flagged a probe marker
line fed to them the same way, so an empty result is a real check. The script also checked that the
appendix below is the previous file byte for byte (271129 bytes, SHA-256 `2d551234…6d10311`).

## Appendix — the previous `build-notes.md` (271129 bytes, SHA-256 `2d5512345d4a75ac3a41d4541ca6347f144c9746d9e80161052685b7d6d10311`, written 2026-11-28 21:50:09), carried unchanged

# Build notes — issue 920, iteration 2: not built (thirty-sixth iteration-2 launch, same stop)

**Result: stopped before building, as the brief tells Do to.** No `patch.diff`, no test file, and
no edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The
bundle stays PLANNED.

Why: the brief builds on "the folded #976 + #977 result". Under *Citations expected* it lists four
#976 interfaces that Do must re-check on the base, and says that if one is missing, "it is a Plan
gap, not something Do invents". All four are still missing on the base, and #977 has never been
built. The brief's ordering note says the same: "Wait for #977 (human, 2026-11-25)".

What I read at this launch: the brief; the bundle listing with full timestamps, `stack-base`,
`stack-base-tip`, `build.memory.jsonl` and `loop-telemetry.json`; lines 1-137 of the previous notes
(the thirty-fifth launch's own sections, not the appendix chain); the Do code on the base
(`leaves.py:2394-2588`); the #976, #977, #950 and #936 bundle listings and states; the process
list; and, in pdca-pdca-0.59, the flow's sweep (`flow.py:510-577`), the head of `driver.advance`
(`driver.py:38-76`) and a search of `plan_policy.py`.

## 1. Re-checked at this launch

Code lines are on `f4df6fb` under `template/src/pdca_harness/` unless marked pdca-pdca-0.59.

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. That is this bundle's `stack-base-tip`.
  `stack-base` is `pdca-integration/main-r940f92e39f76`, committed 2026-11-24 02:34, a day before
  #976 was built. `$PDCA_VERIFY_BASE` is unset in this session.
- **The four #976 interfaces are missing.** `git grep -nE 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused'`
  in the worktree finds nothing, and `git log --all -S` finds no commit for any of the three names.
  A wider search of `template/src/pdca_harness/*.py` for `OWNERS`, `DO_OUTPUT`, `Refused`, `scrub`
  and `survivor` finds only unrelated lines (`integrate.py:780`, `merge.py:839`, `progress.py`,
  `rubric.py:126`, `waves.py:391-397`). By symbol:
  1. No `state.EVIDENCE_OWNERS`. The only tables of bundle names are `DOWNSTREAM_OF_BRIEF`
     (`state.py:121`), `DOWNSTREAM_GLOBS` (`state.py:164`) and `CYCLE_EVIDENCE_ONLY`
     (`state.py:183`).
  2. No refusal line and no `DoRefused`-style raise on a `BaseException` path. `do_build`
     (`leaves.py:2394`) catches only `Exception` (`:2424`). In `_do_build_command` (`:2487`) the
     launch (`_invoke_leaf_resilient`, `:2557`) has only `except OSError` (`:2565`).
  3. No output directory and no scrub. `_build_prompt` (`:2585`) still tells the builder to write
     its files into the bundle directory (`:2615-2616`).
  4. No pre-launch listing of survivors. Between `worktree.ensure` (`:2499`) and the launch
     (`:2557`) there is only the worktree and guard setup (`:2500-2530`), the first prompt
     (`:2545`) and `prompt_for` (`:2548-2553`).
- **#976's patch is not on the base.** In the worktree, `git apply --check` of
  `/home/eddie/pdca/pdca-pdca-0.59/results/issue_976/patch.diff` succeeds and `git apply --check -R`
  fails (`template/tests/test_evidence_provenance.py: No such file or directory`). Both are dry
  runs; the worktree is still clean after them.
- **#977 has not been built.** `results/issue_977/` holds only `brief.md`,
  `plan-advisory-benefit.json`, `plan-advisory-plan-reviewer.md` (and its `.memory.jsonl`) and
  `split-lineage.json`, the newest from 2026-11-24 02:17:42. `template/tests/` has neither
  `test_evidence_provenance.py` (#976) nor `test_builder_sandbox.py` (#977). Criterion (f) needs
  both to pass unmodified.
- **States** (`state.state` in pdca-pdca-0.59): #920 PLANNED, #976 COMPLETE, #977 PLANNED, #950
  PLANNED (`results/issue_950/` holds only `brief.md`), #936 PLANNED. The order is still: #950,
  then #977 (with #976 folded in), then this bundle.

## 2. New at this launch

1. **Two builders now run side by side in the same flow.** This session (PID 2591820, started
   21:45:00) and #936's iteration-8 Do (PID 2592111, started 21:45:16, the same second #936's
   `loop-telemetry.json` and `rubric-snapshot.md` were written) are both children of flow PID
   1886470. At the thirty-fifth launch #936's Do had not started. I only listed #936's bundle; I
   did not touch it.
2. **Telemetry.** `loop-telemetry.json` has 37 entries (one `n: 1`, thirty-six `n: 2`) and
   `"iterations_to_pass": 37`, for a bundle that has never been built.
3. **Why the relaunches go on, and when they stop.** The flow counts a beat as progress only when
   the bundle's state changes (`_advance_one`, `flow.py:510-517`, pdca-pdca-0.59). Each of these
   Dos leaves #920 PLANNED, so #920 never counts as progress. The pooled sweep runs another round
   as long as any bundle progressed (`flow.py:572-577`), and #936 keeps progressing. So #920 is
   relaunched once per round until #936 halts (AWAITING_SIGNOFF or COMPLETE). The round after that
   makes no progress and the sweep returns. I did not trace whether a later `_drive_and_act` pass
   starts it again; `_advance_one`'s docstring says a later pass re-drives a bundle that dropped
   out.
4. **Nothing before Do looks at `Depends on`.** `driver.advance` runs a blocking pre-Do policy
   (`plan_policy.evaluate`, `driver.py:56`); a blocking reason prints one "held before Do" line and
   raises `PolicyHold` (`driver.py:66-68`). But the only blocking codes are
   `unregistered-dependency` and `failed-dependency` (`plan_policy.py:63`), and both come from the
   brief's *External dependencies* field (`dependency_reasons`, `plan_policy.py:219`). Nothing
   there reads `Depends on`. The `_build_all` docstring assumes "a prior wave's accepted work has
   already been folded onto the base this wave builds on" (`flow.py:534-535`). For #920 that is
   not true: its base was cut on 2026-11-24, and its `Depends on: 977, 976` came with the
   2026-11-25 re-plan. (All pdca-pdca-0.59.)

## 3. For the human

- **Nothing for Do to decide.** #920 can be built only after #950 and then #977 each finish a
  cycle and #976 + #977 are folded into this bundle's base. Every launch until then ends here.
- **To stop the relaunches now:** stop flow PID 1886470 and restart it without #920, or restart it
  after #976 + #977 are folded. #936 is in the middle of its iteration-8 Do in the same flow, so
  the cleanest moment is between #936's beats, for example when the flow next asks for #936's
  sign-off. If you leave it, the relaunches should end by themselves once #936 halts (section 2,
  item 3).
- **Follow-up worth filing:** a blocking pre-Do reason in `plan_policy` for a `Depends on` bundle
  that is not COMPLETE yet (for #920: #977, and #950 behind it). It is a plain yes/no check of the
  same kind the comment at `driver.py:59-63` (pdca-pdca-0.59) says earns a block, and it would turn
  each of these launches into one "held before Do" line instead of a full builder session. The
  earlier launches' follow-ups still hold: re-check `Depends on` on every round, not only when the
  wave opens, and don't count a Do that leaves the bundle PLANNED with no `patch.diff` toward
  `iterations_to_pass`.
- **These notes grow by one section per launch** (260390 bytes before this one). Nothing under
  `results/issue_920` is tracked in git, so the appendix is the only copy of the earlier launches'
  reasoning. It holds 25 sections (launches 11 to 35); launches 1 to 10 were already dropped from
  the chain before launch 11. I kept it unchanged; trimming is your call.

There is no external-dependency marker line in this file, on purpose. That marker is for a tool,
service or topology Plan did not list, and Plan did list this dependency (`Depends on: 977, 976`).
The driver also reads the marker only once a bundle is BUILT (the #341 adjudication is in the
`elif s == state.BUILT:` branch of `driver.advance`, `driver.py:76` on the base), and this bundle
stays PLANNED.

## 4. Alternatives ruled out

The same six as the earlier launches:

1. **Build on `f4df6fb` with my own stand-ins for #976's pieces** (owner table, refusal path,
   output directory, pre-launch listing). The brief forbids it ("not something Do invents"), and
   the stand-ins would clash with #976's accepted patch when that is folded.
2. **Apply #976's `patch.diff` locally and build on top.** It applies cleanly (section 1), but #977
   has no build, criterion (f) needs #977's `test_builder_sandbox.py`, and the C4 verify base
   (`$PDCA_VERIFY_BASE` = folded #976 + #977) does not exist, so the gate could not run the red legs
   the brief asks for. It also goes against "Wait for #977".
3. **Build only the two helpers that don't need #976** (the exact-path helper in `brief.py`, the
   three-state claim helper in `drive_claim.py`). That is adjacent work, not the Success criterion,
   and any `patch.diff` would send the bundle through a full Check for a slice that cannot meet
   (a)-(d).
4. **Write a placeholder `patch.diff`, or any other file, so the driver holds this bundle.** A write
   made to steer the driver's state is exactly what this issue exists to stop.
5. **Stop or signal the flow myself.** It is your process, it is driving #936's Do right now, and
   it is this session's parent.
6. **Drop the appendix so the file stops growing.** That deletes the only copy of the earlier
   launches' reasoning (25 sections, 260390 bytes; nothing under `results/issue_920` is in git).

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. The
script that wrote this file refused to write unless both marker parsers returned `[]` for the whole
new text, appendix included: the instance's (`assemble._declared_external_deps`,
`src/pdca_harness/assemble.py:947` in pdca-pdca-0.59) and the base's
(`template/src/pdca_harness/assemble.py:1043`). Just before, both parsers flagged a probe marker
line fed to them the same way, so an empty result is a real check. The script also checked that the
appendix below is the previous file byte for byte (260390 bytes, SHA-256 `8f36842d…88f0ac47`).

## Appendix — the previous `build-notes.md` (260390 bytes, SHA-256 `8f36842d64f74ab1d4e7eb7ec44f0cd9a0a45fdc45b3c1cdfa336a9a88f0ac47`, written 2026-11-28 21:44:45), carried unchanged

# Build notes — issue 920, iteration 2: not built (thirty-fifth iteration-2 launch, same stop)

**Result: stopped before building, as the brief says Do must.** No `patch.diff`, no test file, no
edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The
bundle stays PLANNED.

The brief builds on "the folded #976 + #977 result". Under *Citations expected* it lists four #976
interfaces and says that if one is missing on the base, "it is a Plan gap, not something Do
invents". All four are still missing, and #977 has still never been built. The ordering note says
the same: "Wait for #977 (human, 2026-11-25)".

What I read at this launch, in order: the brief; the bundle listing with full timestamps,
`stack-base`, `stack-base-tip`, `build.memory.jsonl` and `loop-telemetry.json`; the previous
notes' list of headings and their lines 1-150 (the thirty-fourth launch's own sections); my own
checks of the base and the #976 patch (section 1); the #936 / #950 / #977 bundle listings and the
bundle states; the process list; the flow's eligibility check (`flow.py:520-523`, `:573`) and
`state.HALTED` (`state.py:32`) in pdca-pdca-0.59; and the marker parser
(`src/pdca_harness/assemble.py:947` in pdca-pdca-0.59, `template/src/pdca_harness/assemble.py:1043`
on the base). I did not read the rest of the chain.

## 1. Re-checked at this launch

All code lines are on `f4df6fb`, under `template/src/pdca_harness/`, unless marked as
pdca-pdca-0.59. Nothing here differs from the thirty-fourth launch.

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. That is this bundle's `stack-base-tip`
  (`stack-base`: `pdca-integration/main-r940f92e39f76`). `$PDCA_VERIFY_BASE` is unset in this
  session.
- **The four #976 interfaces are missing.** `git grep -nE 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused'`
  in the worktree finds 0 lines. `git log --all --oneline -S EVIDENCE_OWNERS` and `git log --all
  --oneline -S PDCA_DO_OUTPUT` find 0 commits. By symbol on the base:
  1. no `state.EVIDENCE_OWNERS`; the only tables of bundle names are `DOWNSTREAM_OF_BRIEF`
     (`state.py:121`), `DOWNSTREAM_GLOBS` (`state.py:164`) and `CYCLE_EVIDENCE_ONLY`
     (`state.py:183`);
  2. no refusal line and no `DoRefused`-style raise: in `_do_build_command` (`leaves.py:2487`) the
     launch (`_invoke_leaf_resilient`, `:2557`) has only an `except OSError` (`:2565`), and
     `do_build` (`:2394`) has only an `except Exception` (`:2424`);
  3. no output directory and no scrub: `_build_prompt` (`:2585`) still tells the builder to write
     its files into the bundle directory (`:2615-2616`);
  4. no pre-launch listing: lines `:2500-2546` of `leaves.py` (from just after `worktree.ensure`,
     `:2499`, up to `prompt_for`, `:2548`) contain none of `hashlib`, `sha256`, `listing`,
     `snapshot`, `EVIDENCE` or `scrub`.
- **#976's accepted patch is not on the base.** In the worktree, `git apply --check
  /home/eddie/pdca/pdca-pdca-0.59/results/issue_976/patch.diff` succeeds, and `git apply --check -R`
  on the same file fails (`template/tests/test_evidence_provenance.py: No such file or directory`;
  `patch failed: template/tests/test_do_confine.py:11`). Both are dry runs; `git status --short`
  still prints nothing after them.
- **#977 has not been built.** `results/issue_977/` still holds only `brief.md`,
  `plan-advisory-benefit.json`, `plan-advisory-plan-reviewer.md` (and its `.memory.jsonl`) and
  `split-lineage.json`, the newest from 2026-11-24 02:17:42. `template/tests/` has neither
  `test_evidence_provenance.py` (#976) nor `test_builder_sandbox.py` (#977), which criterion (f)
  needs to pass unmodified.
- **States** (`state.state`, `src/pdca_harness/state.py:339` in pdca-pdca-0.59): #920 PLANNED,
  #976 COMPLETE, #977 PLANNED, #950 PLANNED (`results/issue_950/` holds only `brief.md`), #936
  PLANNED. The order is still: #950, then #977 (with #976 folded in), then this bundle.

## 2. New at this launch

1. **This relaunch came with one of #936's beats.** At the thirty-fourth launch #936 was
   AWAITING_SIGNOFF. It now reads PLANNED: at 21:40:30 its `iteration-v8/` was created and its
   `brief.md`, `auto-iterate.json` (now `{"count": 3}`) and `deferred-findings.json` were
   rewritten; it has no `signoff-decision` file. In the same second, this builder session
   (PID 2590285, child of flow PID 1886470) started and this bundle's `loop-telemetry.json` was
   written, 20 seconds after the thirty-fourth launch wrote its notes (21:40:10). So the
   thirty-fourth launch's case, a relaunch with no other bundle moving, did not repeat this time.
2. **Telemetry.** `loop-telemetry.json` now has 36 entries (one `n: 1`, thirty-five `n: 2`) and
   `"iterations_to_pass": 36`, for a bundle that has never been built.
3. **#936's iteration-8 Do had not started** when I read the process list (21:41:47): this
   session was the only `claude -p` child of flow PID 1886470. I did not look into why.

## 3. For the human

- **Nothing for Do to decide.** #920 can be built only after #950 and then #977 each finish a
  cycle and #976 + #977 are folded into this bundle's base. Every launch until then ends here.
- **To stop the relaunches:** stop flow PID 1886470 and restart it without #920, or restart it once
  #976 + #977 are folded. #936 has just started its iteration 8 in that same flow, so the cleanest
  moment is between #936's beats, for example when the flow next asks you for #936's sign-off.
- **Follow-ups worth filing** (from earlier launches, still true): re-check `Depends on` on every
  round of a wave, not only when the wave opens; don't re-advance a bundle after a Do that left it
  PLANNED with no `patch.diff`; don't count such a Do toward `iterations_to_pass`. A Do that makes
  no progress leaves its bundle eligible for every later round and pass (`_running`,
  `flow.py:520-523`, used at `:573`; PLANNED is not in `state.HALTED`, `state.py:32`; all in
  pdca-pdca-0.59), so nothing in the flow stops on the unmet dependency itself.
- **These notes grow with every launch** (250815 bytes before this section). `results/issue_920`
  is not tracked in git (`git ls-files results/issue_920` in pdca-pdca-0.59 prints nothing), so the
  appendix chain is the only copy of the earlier launches' reasoning. I kept it unchanged;
  trimming is your call.

There is no builder-contract external-dependency marker line here, on purpose. That marker is for a
tool, service or topology Plan did not list, and Plan did list this dependency (`Depends on: 977,
976`). The driver also reads it only once a bundle is BUILT: the #341 adjudication is in the
`elif s == state.BUILT:` branch of `driver.advance` (`driver.py:76`, `:85` on the base), and this
bundle stays PLANNED.

## 4. Alternatives ruled out

The same six as the thirty-fourth launch:

1. **Build on `f4df6fb` with stand-ins for #976's pieces** (owner table, refusal path, output
   directory, pre-launch listing). The brief forbids it ("not something Do invents"), and the
   stand-ins would clash with #976's accepted patch when that is folded.
2. **Apply `results/issue_976/patch.diff` locally and build on it.** It applies cleanly (section 1),
   but #977 has no build, criterion (f) still needs `test_builder_sandbox.py`, and the C4 verify
   base (`$PDCA_VERIFY_BASE` = folded #976 + #977) does not exist, so the gate could not run the
   red legs the brief asks for. It also goes against "Wait for #977".
3. **Build only the two helpers that don't need #976** (the exact-path helper in `brief.py`, the
   three-state claim helper in `drive_claim.py`). That is adjacent work, not the Success criterion,
   and any `patch.diff` sends the bundle through a full Check for a slice that cannot meet (a)-(d).
4. **Write a placeholder `patch.diff` or any other file so the driver holds this bundle.** A write
   made to steer the driver's state is exactly what this issue exists to stop.
5. **Stop or signal the flow myself.** It is the human's process, it is driving #936's iteration 8
   right now, and it is this session's own parent.
6. **Drop the appendix chain so the file stops growing.** That deletes the only copy of
   thirty-four launches' reasoning (250815 bytes; nothing under `results/issue_920` is in git).
   Trimming stays the human's call.

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. The
script that wrote this file refused to write unless both marker parsers returned `[]` for the whole
new text, appendix included: the instance's (`assemble._declared_external_deps`,
`src/pdca_harness/assemble.py:947` in pdca-pdca-0.59) and the base's
(`template/src/pdca_harness/assemble.py:1043`). Just before, both parsers flagged a probe marker
line fed on stdin, so an empty result is a real check. The script also checked that the appendix
below is the previous file byte for byte (250815 bytes, SHA-256 `18bb8dce…0c849d00`).

## Appendix — the previous `build-notes.md` (250815 bytes, SHA-256 `18bb8dcec71111c40a71958db177085d89638e99c8a9cc0c3ca2d6e30c849d00`, written 2026-11-28 21:40:10), carried unchanged

# Build notes — issue 920, iteration 2: not built (thirty-fourth iteration-2 launch, same stop)

**Result: stopped before building, as the brief says Do must.** No `patch.diff`, no test file, no
edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The
bundle stays PLANNED.

The brief builds on "the folded #976 + #977 result". Under *Citations expected* it lists four #976
interfaces and says that if one is missing on the base, "it is a Plan gap, not something Do
invents". All four are still missing, and #977 has still never been built. The ordering note says
the same: "Wait for #977 (human, 2026-11-25)".

What I read at this launch, in order: the brief; the bundle listing with full timestamps,
`stack-base`, `stack-base-tip`, `build.memory.jsonl` and `loop-telemetry.json`; the previous
notes' list of headings and their lines 1-136 (the thirty-third launch's own sections); my own
checks of the base, the #976 patch and the #976 / #977 / #950 / #936 bundles (section 1); the
instance's flow loop, `state.HALTED` and the `[driver]` settings in `pdca.toml` (section 2); and
the marker parser (`src/pdca_harness/assemble.py:947` in pdca-pdca-0.59,
`template/src/pdca_harness/assemble.py:1043` on the base). I did not read the rest of the chain.

## 1. Re-checked at this launch

All code lines are on `f4df6fb`, under `template/src/pdca_harness/`. Nothing here differs from the
thirty-third launch.

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. That is this bundle's `stack-base-tip`
  (`stack-base`: `pdca-integration/main-r940f92e39f76`). `$PDCA_VERIFY_BASE` is unset in this
  session.
- **The four #976 interfaces are missing.** `git grep -nE 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused'`
  in the worktree finds 0 lines. `git log --all --oneline -S EVIDENCE_OWNERS` and `git log --all
  --oneline -S PDCA_DO_OUTPUT` find 0 commits. By symbol on the base:
  1. no `state.EVIDENCE_OWNERS`; the only tables of bundle names are `DOWNSTREAM_OF_BRIEF`
     (`state.py:121`), `DOWNSTREAM_GLOBS` (`state.py:164`) and `CYCLE_EVIDENCE_ONLY`
     (`state.py:183`);
  2. no refusal line and no `DoRefused`-style raise: in `_do_build_command` (`leaves.py:2487`) the
     launch (`_invoke_leaf_resilient`, `:2557`) has only an `except OSError` (`:2565`), and
     `do_build` (`:2394`) has only an `except Exception` (`:2424`);
  3. no output directory and no scrub: `_build_prompt` (`:2585`) still tells the builder to write
     its files into the bundle directory (`:2615-2616`);
  4. no pre-launch listing: between `worktree.ensure` (`:2499`) and the launch (`:2557`) there is
     only the profile / env setup and the prompt (`prompt_for`, `:2548`).
- **#976's accepted patch is not on the base.** In the worktree, `git apply --check
  /home/eddie/pdca/pdca-pdca-0.59/results/issue_976/patch.diff` succeeds, and `git apply --check -R`
  on the same file fails (`template/tests/test_evidence_provenance.py: No such file or directory`;
  `patch failed: template/tests/test_do_confine.py:11`). Both are dry runs; `git status --short`
  still prints nothing after them.
- **#977 has not been built.** `results/issue_977/` still holds only `brief.md`,
  `plan-advisory-benefit.json`, `plan-advisory-plan-reviewer.md` (and its `.memory.jsonl`) and
  `split-lineage.json`, the newest from 2026-11-24 02:17. `template/tests/` has neither
  `test_evidence_provenance.py` (#976) nor `test_builder_sandbox.py` (#977), which criterion (f)
  needs to pass unmodified.
- **States** (`state.state`, the instance's code): #920 PLANNED, #976 COMPLETE, #977 PLANNED,
  #950 PLANNED (`results/issue_950/` holds only `brief.md`), #936 AWAITING_SIGNOFF. The order is
  still: #950, then #977 (with #976 folded in), then this bundle.

## 2. New at this launch

1. **This launch came 23 seconds after the last one, with nothing else moving in between.** The
   thirty-third launch wrote its notes at 21:34:41. This launch's `loop-telemetry.json` write and
   this builder process (PID 2493779) are from 21:35:04. No file under `results/` changed in
   between: #936's newest file is still its `SUMMARY.md` (21:30:27), and #936 has no
   `signoff-decision` file. The two earlier relaunches today each came with one of #936's beats
   (its Do ending at 21:05:16, its Check ending at 21:30:27).
2. **Why a blocked PLANNED bundle keeps being relaunched** (instance code, under
   `src/pdca_harness/` in pdca-pdca-0.59). With `lanes = 2` (`pdca.toml:44`) the flow uses the
   pooled sweep. Each round advances every bundle not in `state.HALTED` (`flow.py:573`), and
   PLANNED is not in that set (`state.py:32`). A beat counts as progress only if `state.state`
   changed (`flow.py:510-517`), so a Do that leaves #920 PLANNED is "no progress", but #920 stays
   eligible for every later round and pass. Each pass of `_drive_wave` (`flow.py:1774`) runs the
   sweep, then offers sign-off for the wave's AWAITING_SIGNOFF bundles (`:1789`, `:1817-1833`),
   then starts the next pass. It ends early only when a pass with nothing pending changed no state
   (`:1801-1805`) or when every bundle in the wave is terminal (`:1834`); otherwise it runs up to
   `max_passes = 20` (`pdca.toml:52`). So if #936 is in #920's wave and its sign-off keeps ending
   with no decision, each further pass relaunches #920 once more. The files do not show which of
   these branches ran in those 23 seconds.
3. **Telemetry.** `loop-telemetry.json` now has 35 entries (one `n: 1`, thirty-four `n: 2`) and
   `"iterations_to_pass": 35`, for a bundle that has never been built.
4. **The flow is still the same process.** PID 1886470 (`pdca-pdca flow 854 855 864 897 898`,
   started 2026-11-09 03:55:49) is still running. This builder session (`claude -p --agent
   builder --effort max`, PID 2493779) is its only child.

## 3. For the human

- **Nothing for Do to decide.** #920 can be built only after #950 and then #977 each finish a
  cycle and #976 + #977 are folded into this bundle's base. Every launch until then ends here.
- **To stop the relaunches:** stop flow PID 1886470 and restart it without #920, or restart it once
  #976 + #977 are folded. This is more pressing now: the relaunches no longer wait for another
  bundle's beat (section 2, items 1-2), and each one is a full builder session. #936 is waiting at
  AWAITING_SIGNOFF; if the flow asks you for that sign-off next, that is a good moment to stop it.
- **Follow-ups worth filing** (from earlier launches, still true): re-check `Depends on` on every
  round of a wave, not only when the wave opens; don't re-advance a bundle in the same sweep after
  a Do that left it PLANNED with no `patch.diff`; don't count such a Do toward
  `iterations_to_pass`. New at this launch: a Do that makes no progress leaves its bundle eligible
  for every later round and pass (`flow.py:573`, `state.py:32`), so nothing in the flow stops on
  the unmet dependency itself; only the pass-level stops in section 2 do.
- **These notes grow with every launch** (240221 bytes before this section). `results/issue_920`
  is not tracked in git (`git ls-files results/issue_920` prints nothing), so the appendix chain is
  the only copy of the earlier launches' reasoning. I kept it unchanged; trimming is your call.

There is no builder-contract external-dependency marker line here, on purpose. That marker is for a
tool, service or topology Plan did not list, and Plan did list this dependency (`Depends on: 977,
976`). The driver also reads it only once a bundle is BUILT: the #341 adjudication is in the
`elif s == state.BUILT:` branch of `driver.advance` (`driver.py:76`, `:85`, the same lines in the
instance and on the base), and this bundle stays PLANNED.

## 4. Alternatives ruled out

The same six as the thirty-third launch:

1. **Build on `f4df6fb` with stand-ins for #976's pieces** (owner table, refusal path, output
   directory, pre-launch listing). The brief forbids it ("not something Do invents"), and the
   stand-ins would clash with #976's accepted patch when that is folded.
2. **Apply `results/issue_976/patch.diff` locally and build on it.** It applies cleanly (section 1),
   but #977 has no build, criterion (f) still needs `test_builder_sandbox.py`, and the C4 verify
   base (`$PDCA_VERIFY_BASE` = folded #976 + #977) does not exist, so the gate could not run the
   red legs the brief asks for. It also goes against "Wait for #977".
3. **Build only the two helpers that don't need #976** (the exact-path helper in `brief.py`, the
   three-state claim helper in `drive_claim.py`). That is adjacent work, not the Success criterion,
   and any `patch.diff` sends the bundle through a full Check for a slice that cannot meet (a)-(d).
4. **Write a placeholder `patch.diff` or any other file so the driver holds this bundle.** A write
   made to steer the driver's state is exactly what this issue exists to stop. That holds even now
   that the relaunches come back to back.
5. **Stop or signal the flow myself.** It is the human's process, it holds #936 at sign-off, and it
   is this session's own parent.
6. **Drop the appendix chain so the file stops growing.** That deletes the only copy of
   thirty-three launches' reasoning (240221 bytes; nothing under `results/issue_920` is in git).
   Trimming stays the human's call.

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. The
script that wrote this file refused to write unless both marker parsers returned `[]` for the whole
new text, appendix included: the instance's (`assemble._declared_external_deps`,
`src/pdca_harness/assemble.py:947` in pdca-pdca-0.59) and the base's
(`template/src/pdca_harness/assemble.py:1043`). Just before, both parsers flagged a probe marker
line fed on stdin, so an empty result is a real check. The script also checked that the appendix
below is the previous file byte for byte (240221 bytes, SHA-256 `e05aa073…611f5892`).

## Appendix — the previous `build-notes.md` (240221 bytes, SHA-256 `e05aa07331fa86da53ebc09e3917c7c24db2947a68bbae3f7da27bae611f5892`, written 2026-11-28 21:34:41), carried unchanged

# Build notes — issue 920, iteration 2: not built (thirty-third iteration-2 launch, same stop)

**Result: stopped before building, as the brief says Do must.** No `patch.diff`, no test file, no
edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The
bundle stays PLANNED.

The brief builds on "the folded #976 + #977 result". Under *Citations expected* it lists four #976
interfaces and says that if one is missing on the base, "it is a Plan gap, not something Do
invents". All four are still missing, and #977 has still never been built. The ordering note says
the same: "Wait for #977 (human, 2026-11-25)".

What I read at this launch, in order: the brief; the bundle listing, `stack-base`,
`stack-base-tip`, `split-lineage.json`, `build.memory.jsonl` and `loop-telemetry.json`; the
previous notes' list of headings and their lines 1-130 (the thirty-second launch's own sections);
my own checks of the base, the refs and the #976 / #977 / #950 / #936 bundles (section 1); and the
marker parser on the base (`template/src/pdca_harness/assemble.py:1043-1064`). I did not read the
rest of the chain.

## 1. Re-checked at this launch

All code lines are on `f4df6fb`, under `template/src/pdca_harness/`.

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. That is this bundle's `stack-base-tip`
  (`stack-base`: `pdca-integration/main-r940f92e39f76`). `$PDCA_VERIFY_BASE` is unset in this
  session.
- **The four #976 interfaces are missing.** `git grep -nE 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused'`
  in the worktree finds 0 lines. `git log --all --oneline -S EVIDENCE_OWNERS --
  template/src/pdca_harness/state.py` and `git log --all --oneline -S PDCA_DO_OUTPUT` find 0
  commits. By symbol on the base:
  1. no `state.EVIDENCE_OWNERS`; the only tables of bundle names are `DOWNSTREAM_OF_BRIEF`
     (`state.py:121`), `DOWNSTREAM_GLOBS` (`state.py:164`) and `CYCLE_EVIDENCE_ONLY`
     (`state.py:183`);
  2. no refusal line and no `DoRefused`-style raise: in `_do_build_command` (`leaves.py:2487`) the
     launch (`_invoke_leaf_resilient`, `:2557`) has only an `except OSError` (`:2565`), and
     `do_build` (`:2394`) has only an `except Exception` (`:2424`);
  3. no output directory and no scrub: `_build_prompt` (`:2585`) still tells the builder to write
     its files into the bundle directory (`:2615-2616`);
  4. no pre-launch listing: between `worktree.ensure` (`:2499`) and the launch (`:2557`) there is
     only the profile / env setup and the prompt (`:2545`, `prompt_for` `:2548`).
- **#976's accepted patch is not on the base.** In the worktree, `git apply --check
  /home/eddie/pdca/pdca-pdca-0.59/results/issue_976/patch.diff` succeeds, and `git apply --check -R`
  on the same file fails (`template/tests/test_evidence_provenance.py: No such file or directory`;
  `patch failed: template/tests/test_do_confine.py:11`). Both are dry runs; `git status --short`
  still prints nothing after them.
- **#977 has not been built.** `results/issue_977/` still holds only `brief.md`,
  `plan-advisory-benefit.json`, `plan-advisory-plan-reviewer.md` (and its `.memory.jsonl`) and
  `split-lineage.json`; its newest file is from 2026-11-24 02:17:42. `template/tests/` has neither
  `test_evidence_provenance.py` (#976) nor `test_builder_sandbox.py` (#977), which criterion (f)
  needs to pass unmodified.
- **States** (`state.state`, the instance's code): #920 PLANNED, #976 COMPLETE, #977 PLANNED,
  #950 PLANNED (`results/issue_950/` holds only `brief.md`, from 2026-11-12). The order is still:
  #950, then #977 (with #976 folded in), then this bundle.

## 2. New at this launch

1. **This launch came straight after #936's Check, in the same sweep.** The thirty-second launch
   started right after #936's Do (21:05:16) and wrote its notes at 21:09:00. #936's Check then ran:
   gates (`check-gates.json`, 21:10:06), review (`check-review.md`, 21:16:24), the two advisories
   (21:27:30 and 21:30:19), and `SUMMARY.md` at 21:30:27. This launch's `loop-telemetry.json` write
   and this builder process (PID 2276307) are from that same second, 21:30:27. #936 now reads
   AWAITING_SIGNOFF. So the flow re-advanced #920 when #936's Check closed, as it did when #936's
   Do closed.
2. **Telemetry.** `loop-telemetry.json` now has 34 entries (one `n: 1`, thirty-three `n: 2`) and
   `"iterations_to_pass": 34`, for a bundle that has never been built.
3. **The flow is still the same process.** PID 1886470 (`pdca-pdca flow 854 855 864 897 898`,
   started 2026-11-09 03:55:49) is still running. This builder session (`claude -p --agent
   builder`, PID 2276307) is its only child.

## 3. For the human

- **Nothing for Do to decide.** #920 can be built only after #950 and then #977 each finish a
  cycle and #976 + #977 are folded into this bundle's base. Every launch until then ends here.
- **To stop the relaunches:** stop flow PID 1886470 and restart it without #920, or restart it once
  #976 + #977 are folded. #936 is waiting at AWAITING_SIGNOFF now; if the flow asks you for that
  sign-off next, that is a good moment to stop it.
- **Follow-ups worth filing** (from earlier launches, still true): re-check `Depends on` on every
  round of a wave, not only when the wave opens; don't re-advance a bundle in the same sweep after
  a Do that left it PLANNED with no `patch.diff`; don't count such a Do toward
  `iterations_to_pass`.
- **These notes grow with every launch** (231045 bytes before this section). `results/issue_920` is
  not tracked in git (`git ls-files results/issue_920` prints nothing), so the appendix chain is the
  only copy of the earlier launches' reasoning. I kept it unchanged; trimming is your call.

There is no builder-contract external-dependency marker line here, on purpose. That marker is for a
tool, service or topology Plan did not list, and Plan did list this dependency (`Depends on: 977,
976`). The driver also reads it only once a bundle is BUILT: the #341 adjudication is in the
`elif s == state.BUILT:` branch of `driver.advance` (`driver.py:76`, `:85`), and this bundle stays
PLANNED.

## 4. Alternatives ruled out

The same five as the earlier stops, plus one more:

1. **Build on `f4df6fb` with stand-ins for #976's pieces** (owner table, refusal path, output
   directory, pre-launch listing). The brief forbids it ("not something Do invents"), and the
   stand-ins would clash with #976's accepted patch when that is folded.
2. **Apply `results/issue_976/patch.diff` locally and build on it.** It applies cleanly (section 1),
   but #977 has no build, criterion (f) still needs `test_builder_sandbox.py`, and the C4 verify
   base (`$PDCA_VERIFY_BASE` = folded #976 + #977) does not exist, so the gate could not run the
   red legs the brief asks for. It also goes against "Wait for #977".
3. **Build only the two helpers that don't need #976** (the exact-path helper in `brief.py`, the
   three-state claim helper in `drive_claim.py`). That is adjacent work, not the Success criterion,
   and any `patch.diff` sends the bundle through a full Check for a slice that cannot meet (a)-(d).
4. **Write a placeholder `patch.diff` or any other file so the driver holds this bundle.** A write
   made to steer the driver's state is exactly what this issue exists to stop.
5. **Stop or signal the flow myself.** It is the human's process, it holds #936 at sign-off, and it
   is this session's own parent.
6. **Drop the appendix chain so the file stops growing.** That deletes the only copy of thirty-two
   launches' reasoning (231045 bytes; nothing under `results/issue_920` is in git). This launch's
   own sections add 9176 bytes on top. Trimming stays the human's call.

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. The
script that wrote this file refused to write unless both marker parsers returned `[]` for the whole
new text, appendix included: the instance's (`assemble._declared_external_deps`,
`src/pdca_harness/assemble.py:947` in pdca-pdca-0.59) and the base's
(`template/src/pdca_harness/assemble.py:1043`). Just before, both parsers flagged a probe marker
line fed on stdin, so an empty result is a real check. The script also checked that the appendix
below is the previous file byte for byte (231045 bytes, SHA-256 `ca02aed4…0e675eee`). After the
write I re-ran both parsers on the file on disk, `state.state` (still PLANNED), and a listing (no
`patch.diff`, no `test_do_input_hold.py` in the bundle, 0 changes in the worktree at `f4df6fb`).

## Appendix — the previous `build-notes.md` (231045 bytes, SHA-256 `ca02aed4d5dc9a08ce90c5c0b916adc227dbaa76f05048dd3e777a780e675eee`, written 2026-11-28 21:09:00), carried unchanged

# Build notes — issue 920, iteration 2: not built (thirty-second iteration-2 launch, same stop)

**Result: stopped before building, as the brief says Do must.** No `patch.diff`, no test file, no
edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The
bundle stays PLANNED.

The brief builds on "the folded #976 + #977 result". Under *Citations expected* it lists four #976
interfaces and says that if one is missing on the base, "it is a Plan gap, not something Do
invents". All four are still missing, and #977 has still never been built. The ordering note says
the same: "Wait for #977 (human, 2026-11-25)".

What I read at this launch, in order: the brief; the bundle listing and `loop-telemetry.json`; the
first 6000 bytes of the previous notes and their list of headings; my own checks of the base, the
refs and the #976 / #977 / #950 bundles (section 1); then lines 60-129 of the previous notes. I did
not read the rest of the chain.

## 1. Re-checked at this launch

All code lines are on `f4df6fb`, under `template/src/pdca_harness/`.

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. That is this bundle's `stack-base-tip`
  (`stack-base`: `pdca-integration/main-r940f92e39f76`).
- **The four #976 interfaces are missing.** `git grep -nE 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused'`
  in the worktree finds 0 lines, and `git log --all --oneline -S` finds 0 commits for each name. By
  symbol on the base:
  1. no `state.EVIDENCE_OWNERS`; the only tables of bundle names are `DOWNSTREAM_OF_BRIEF`
     (`state.py:121`), `DOWNSTREAM_GLOBS` (`state.py:164`) and `CYCLE_EVIDENCE_ONLY`
     (`state.py:183`);
  2. no refusal line and no `DoRefused`-style raise: in `_do_build_command` (`leaves.py:2487`) the
     launch (`_invoke_leaf_resilient`, `:2557`) has only an `except OSError` (`:2565`), and
     `do_build` (`:2394`) has only an `except Exception` (`:2424`);
  3. no output directory and no scrub: `_build_prompt` (`:2585`) still tells the builder to write
     its files into the bundle directory (`:2615-2616`);
  4. no pre-launch listing: between `worktree.ensure` (`:2499`) and the launch (`:2557`) there is
     only the profile / env setup and the prompt (`:2545`, `prompt_for` `:2548`).
- **#976's accepted patch is not on the base.** In the worktree, `git apply --check
  /home/eddie/pdca/pdca-pdca-0.59/results/issue_976/patch.diff` succeeds, and `git apply --check -R`
  on the same file fails (`template/tests/test_evidence_provenance.py: No such file or directory`;
  `patch failed: template/tests/test_do_confine.py:11`). Both are dry runs; the worktree is still
  clean. So the brief's other case ("if #976's accepted form names these differently, follow the
  base") does not apply.
- **#977 has not been built.** `results/issue_977/` still holds only `brief.md`,
  `plan-advisory-benefit.json`, `plan-advisory-plan-reviewer.md` (and its `.memory.jsonl`) and
  `split-lineage.json`; its newest file is from 2026-11-24 02:17:42. `template/tests/` has
  `test_check_resume.py`, `test_cycle_evidence.py` and `test_gate_logs.py`, but not
  `test_evidence_provenance.py` (#976) or `test_builder_sandbox.py` (#977), which criterion (f)
  needs to pass unmodified.
- **States** (`state.state`, the instance's code): #920 PLANNED, #976 COMPLETE, #977 PLANNED,
  #950 PLANNED (`results/issue_950/` holds only `brief.md`, from 2026-11-12). The order is still:
  #950, then #977 (with #976 folded in), then this bundle.

## 2. New at this launch

1. **This launch came straight after #936's Do, in the same sweep.** The previous launch wrote its
   notes at 20:37:22. #936's Do then wrote `patch.diff` and `test_driver_slice.py` (21:01:42),
   `build-notes.md` (21:04:54) and `dependency-adjudication.json` (21:05:16). This launch's
   `loop-telemetry.json` entry is from the same second, 21:05:16. #936 now reads BUILT, and its
   C4 / T2 gate logs started at 21:05:29. So the flow re-advanced #920 as soon as #936's Do closed,
   as the earlier launches forecast.
2. **Telemetry.** `loop-telemetry.json` now has 33 entries (one `n: 1`, thirty-two `n: 2`) and
   `"iterations_to_pass": 33`, for a bundle that has never been built.
3. **The flow is still the same process.** PID 1886470 (`pdca-pdca flow 854 855 864 897 898`,
   started 2026-11-09 03:55:49) is still running, and this builder session (`claude -p --agent
   builder`, PID 640312) is its child.

## 3. For the human

- **Nothing for Do to decide.** #920 can be built only after #950 and then #977 each finish a
  cycle and #976 + #977 are folded into this bundle's base. Every launch until then ends here.
- **To stop the relaunches:** stop flow PID 1886470 and restart it without #920, or restart it once
  #976 + #977 are folded. That flow is also running #936's Check right now (gates since 21:05:29),
  so the cheapest moment is while it waits at #936's sign-off.
- **Follow-ups worth filing** (from earlier launches, still true): re-check `Depends on` on every
  round of a wave, not only when the wave opens; don't re-advance a bundle in the same sweep after
  a Do that left it PLANNED with no `patch.diff`; don't count such a Do toward
  `iterations_to_pass`.
- **These notes grow with every launch** (222364 bytes before this section). `results/issue_920` is
  not tracked in git (`git ls-files results/issue_920` prints nothing), so the appendix chain is the
  only copy of the earlier launches' reasoning. I kept it unchanged; trimming is your call.

There is no builder-contract external-dependency marker line here, on purpose. That marker is for a
tool, service or topology Plan did not list, and Plan did list this dependency (`Depends on: 977,
976`). The driver also reads it only once a bundle is BUILT: the #341 adjudication is in the
`elif s == state.BUILT:` branch of `driver.advance` (`driver.py:76`, `:85`), and this bundle stays
PLANNED.

## 4. Alternatives ruled out

The same five as the earlier stops:

1. **Build on `f4df6fb` with stand-ins for #976's pieces** (owner table, refusal path, output
   directory, pre-launch listing). The brief forbids it ("not something Do invents"), and the
   stand-ins would clash with #976's accepted patch when that is folded.
2. **Apply `results/issue_976/patch.diff` locally and build on it.** It applies cleanly (section 1),
   but #977 has no build, criterion (f) still needs `test_builder_sandbox.py`, and the C4 verify
   base (`$PDCA_VERIFY_BASE` = folded #976 + #977) does not exist, so the gate could not run the
   red legs the brief asks for. It also goes against "Wait for #977".
3. **Build only the two helpers that don't need #976** (the exact-path helper in `brief.py`, the
   three-state claim helper in `drive_claim.py`). That is adjacent work, not the Success criterion,
   and any `patch.diff` sends the bundle through a full Check for a slice that cannot meet (a)-(d).
4. **Write a placeholder `patch.diff` or any other file so the driver holds this bundle.** A write
   made to steer the driver's state is exactly what this issue exists to stop.
5. **Stop or signal the flow myself.** It is the human's process, it is running #936's Check right
   now, and it is this session's own parent.

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. The
script that wrote this file refused to write unless both marker parsers returned `[]` for the whole
new text, appendix included: the instance's (`assemble._declared_external_deps`,
`src/pdca_harness/assemble.py:947` in pdca-pdca-0.59) and the base's
(`template/src/pdca_harness/assemble.py:1043`). So nothing here would be lifted into §6 if the
bundle later reached BUILT with this file. It also checked that the appendix below is the previous
file byte for byte (222364 bytes, SHA-256 `fd49ab27…f7c46d9c`). After the write I re-ran both
parsers on the file on disk, `state.state` (still PLANNED), and a listing (no `patch.diff`, no
`test_do_input_hold.py` in the bundle, 0 changes in the worktree at `f4df6fb`).

## Appendix — the previous `build-notes.md` (222364 bytes, SHA-256 `fd49ab27dbc4b268ee362856173292cb495ec442ad10fe189735bf36f7c46d9c`, written 2026-11-28 20:37:22), carried unchanged

# Build notes — issue 920, iteration 2: not built (thirty-first iteration-2 launch, same stop)

**Result: stopped before building, as the brief says Do must.** No `patch.diff`, no test file, no
edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The bundle
stays PLANNED.

The brief builds on "the folded #976 + #977 result". Under *Citations expected* it lists four #976
interfaces and says that if one is missing on the base, "it is a Plan gap, not something Do
invents". All four are still missing, and #977 has still never been built. The ordering note says
the same: "Wait for #977 (human, 2026-11-25)".

Order of my reading at this launch (builder PID 3133939, started 2026-11-28 20:31:34, parent flow
PID 1886470): the brief; then my own checks of the base and of every ref (section 1); then the
#976 / #977 bundle listings and states; only then the previous launch's sections 1-6 (lines 1-175
of the old file) and its list of headings. I did not read the rest of the chain.

## 1. Re-checked at this launch

All code lines are on `f4df6fb`, under `template/src/pdca_harness/`.

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. That is this bundle's `stack-base-tip`
  (`stack-base`: `pdca-integration/main-r940f92e39f76`).
- **The four #976 interfaces are missing.** `git grep -E 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused'`
  in the worktree finds 0 lines, and `git log --all --oneline -S` finds 0 commits for each name. By
  symbol on the base:
  1. no `state.EVIDENCE_OWNERS`; the only tables of bundle names are `DOWNSTREAM_OF_BRIEF`
     (`state.py:121`), `DOWNSTREAM_GLOBS` (`state.py:164`) and `CYCLE_EVIDENCE_ONLY`
     (`state.py:183`);
  2. no refusal line and no `DoRefused`-style raise: in `_do_build_command` (`leaves.py:2487`) the
     launch (`_invoke_leaf_resilient`, `:2557`) has only an `except OSError` (`:2565`), and
     `do_build` (`:2394`) has only an `except Exception` (`:2424`);
  3. no output directory and no scrub: the prompt still tells the builder to write its files into
     the bundle directory (`leaves.py:2615-2616`);
  4. no pre-launch listing: between `worktree.ensure` (`:2499`) and the launch (`:2557`) there is
     `prompt_for` (`:2548`) and nothing that lists files.
- **#976's accepted patch is not on the base.** In the worktree, `git apply --check
  /home/eddie/pdca/pdca-pdca-0.59/results/issue_976/patch.diff` succeeds and `git apply --check -R`
  on the same file fails (`template/tests/test_evidence_provenance.py: No such file or directory`).
  Both are dry runs; the worktree is still clean. So the brief's other case ("if #976's accepted
  form names these differently, follow the base") does not apply.
- **#977 has not been built.** `results/issue_977/` holds only `brief.md`,
  `plan-advisory-benefit.json`, `plan-advisory-plan-reviewer.md` (and its `.memory.jsonl`) and
  `split-lineage.json`. The base's sandbox settings are for Check leaves only (`config.py:221-246`);
  there is no builder sandbox. `template/tests/` has `test_check_resume.py`,
  `test_cycle_evidence.py` and `test_gate_logs.py`, but not `test_evidence_provenance.py` (#976) or
  `test_builder_sandbox.py` (#977), which criterion (f) needs to pass unmodified.
- **States** (`state.state`, the instance's code): #976 COMPLETE (its §9 Outcome is
  `merged-wider`), #977 PLANNED, #950 PLANNED, #920 PLANNED. No file under `results/issue_976`,
  `results/issue_977` or `results/issue_950` was written after 20:15 today. #977 says
  `Depends on: 976, 950` (`results/issue_977/brief.md:19`); #950 says `none`
  (`results/issue_950/brief.md:19`). So the order is still: #950, then #977 (with #976 folded in),
  then this bundle.

## 2. New at this launch

1. **The relaunch did not wait for any other bundle.** The previous launch wrote its notes at
   20:31:16.999. This launch's `loop-telemetry.json` entry came at 20:31:34.756, 18 seconds later,
   with no other bundle file written in between. #936's eighth Do started alongside it under the
   same flow: its `sizing.json` and its builder (PID 3148687) both at 20:31:51. So the flow gives
   #920 a Do in every round, whatever the other bundles do. The previous launch's forecast (more
   #920 launches while #936 goes through its eighth Do, Check and sign-off) holds.
2. **Telemetry.** `loop-telemetry.json` now has 32 entries (one `n: 1`, thirty-one `n: 2`) and
   `"iterations_to_pass": 32`, for a bundle that has never been built.

## 3. For the human

- **Nothing for Do to decide.** #920 can be built only after #950 and then #977 each finish a
  cycle and #976 + #977 are folded into this bundle's base. Every launch until then ends here, at
  about six minutes of a max-effort builder session each.
- **To stop the relaunches:** stop flow PID 1886470 (`pdca-pdca flow 854 855 864 897 898`, running
  since 2026-11-09 03:55:49) and restart it without #920, or restart it once #976 + #977 are
  folded. Stopping it right now would also end #936's running Do (builder PID 3148687); the
  cheapest moment is while the flow waits in #936's next sign-off.
- **Follow-ups worth filing** (from earlier launches, still true): re-check `Depends on` on every
  round of a wave, not only when the wave opens; don't re-advance a bundle in the same sweep after
  a Do that left it PLANNED with no `patch.diff`; don't count such a Do toward
  `iterations_to_pass`.
- **These notes grow with every launch** (213679 bytes before this section). `results/issue_920` is
  not tracked in git (`git ls-files results/issue_920` prints nothing), so the appendix chain is the
  only copy of the earlier launches' reasoning. I kept it unchanged; trimming is your call.

There is no builder-contract external-dependency marker line here, on purpose. That marker is for a
tool, service or topology Plan did not list, and Plan did list this dependency (`Depends on: 977,
976`). The driver also reads it only once a bundle is BUILT: the #341 adjudication is in the
`elif s == state.BUILT:` branch of `driver.advance` (`driver.py:76`, `:85`), and this bundle stays
PLANNED.

## 4. Alternatives ruled out

The same five as the earlier stops:

1. **Build on `f4df6fb` with stand-ins for #976's pieces** (owner table, refusal path, output
   directory, pre-launch listing). The brief forbids it ("not something Do invents"), and the
   stand-ins would clash with #976's accepted patch when that is folded.
2. **Apply `results/issue_976/patch.diff` locally and build on it.** It applies cleanly (section 1),
   but #977 has no build, criterion (f) still needs `test_builder_sandbox.py`, and the C4 verify
   base (`$PDCA_VERIFY_BASE` = folded #976 + #977) does not exist, so the gate could not run the
   red legs the brief asks for. It also goes against "Wait for #977".
3. **Build only the two helpers that don't need #976** (the exact-path helper in `brief.py`, the
   three-state claim helper in `drive_claim.py`). That is adjacent work, not the Success criterion,
   and any `patch.diff` sends the bundle through a full Check for a slice that cannot meet (a)-(d).
4. **Write a placeholder `patch.diff` or any other file so the driver holds this bundle.** A write
   made to steer the driver's state is exactly what this issue exists to stop.
5. **Stop or signal the flow myself.** It is the human's process, and it is running #936's Do right
   now.

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. After
writing this file I re-ran, in order: the base's marker parser (`assemble._declared_external_deps`,
`assemble.py:1043`) over the whole file, appendix included, which returned `[]`, so nothing here
would be lifted into §6 if the bundle later reached BUILT with this file; a byte check of the
appendix below, which is the previous file unchanged (213679 bytes, SHA-256 `a159f7ea…c5f1d1ef`);
`state.state`, which still reads PLANNED; and a listing showing no `patch.diff` and no
`test_do_input_hold.py` in the bundle, and 0 changes in the worktree at `f4df6fb`.

## Appendix — the previous `build-notes.md` (213679 bytes, SHA-256 `a159f7ea75947efc0c5a4c3826dfed6926f93601c06882cdec3cd53dc5f1d1ef`, written 2026-11-28 20:31:16), carried unchanged

# Build notes — issue 920, iteration 2: not built (thirtieth iteration-2 launch, same stop)

**Result: stopped before building, as the brief says Do must.** No `patch.diff`, no test file, no
edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The bundle
stays PLANNED.

The brief builds on "the folded #976 + #977 result" and says that if one of the four #976
interfaces it lists is missing on the base, "it is a Plan gap, not something Do invents"
(*Citations expected*). All four are still missing, and #977 has still never been built. The
brief's ordering note says the same: "Wait for #977 (human, 2026-11-25)".

Order of my reading at this launch (builder session started 2026-11-28 20:25:46, parent PID
1886470): the brief; then my own checks of the base and of every ref (section 1); only then the
old notes' sections 1-6 (one screen), their list of headings, and a search of them for
`eligib|blocked-by|re-advance|iterations_to_pass`. I did not read the rest of the chain.

## 1. Re-checked at this launch

Code lines are on `f4df6fb`, under `template/src/pdca_harness/`.

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. That is this bundle's `stack-base-tip`
  (`stack-base`: `pdca-integration/main-r940f92e39f76`).
- **The four #976 interfaces are missing.** A search of the worktree for `EVIDENCE_OWNERS`,
  `PDCA_DO_OUTPUT` and `DoRefused` finds nothing. `git log --all --oneline -S` for each prints 0
  commits, both in this repo and in `/home/eddie/pdca/pdca-harness` and its three worktrees. On the
  base:
  1. no `state.EVIDENCE_OWNERS`; the only tables of bundle names are `DOWNSTREAM_OF_BRIEF`
     (`state.py:121`) and `CYCLE_EVIDENCE_ONLY` (`state.py:183`);
  2. no refusal line and no `DoRefused`-style raise: in `_do_build_command` (`leaves.py:2487`) the
     launch (`:2557`) sits in a `try` (`:2555`) whose only handler is `except OSError` (`:2565`);
     the caller `do_build` (`:2394`) catches `except Exception` (`:2424`);
  3. no scrub and no output directory: the prompt still tells the builder to write its files
     straight into the bundle directory (`leaves.py:2615`);
  4. no pre-launch listing: `_do_build_command` goes from `_record_loop_attempt` (`:2495`) and
     `worktree.ensure` (`:2499`) to the first `_build_prompt` (`:2545`), `prompt_for`
     (`:2548-2553`) and the launch (`:2557`), with nothing in between that lists files.
- **New check: #976's accepted patch is not in the base under any name.** In the worktree,
  `git apply --check /home/eddie/pdca/pdca-pdca-0.59/results/issue_976/patch.diff` succeeds and
  `git apply --check -R` on the same file fails (`template/tests/test_evidence_provenance.py: No
  such file or directory`). Both are dry runs; the worktree is still clean. So the brief's other
  case ("if #976's accepted form names these differently, follow the base") does not apply: the
  accepted form is not on the base at all.
- **#977 is missing too.** The base's sandbox settings are for Check leaves only
  (`[leaves.sandbox]` `unsandboxed_commands` and `network_access`, read at `config.py:663` and
  `:672`); there is no builder sandbox key. `template/tests/` has `test_check_resume.py`,
  `test_gate_logs.py` and `test_cycle_evidence.py`, but no `test_evidence_provenance.py` (#976) and
  no `test_builder_sandbox.py` (#977). Criterion (f) needs both to pass unmodified.
- **Prerequisites unchanged.** `state.state` (`state.py:348`, imported from the base's
  `template/src`): #976 COMPLETE, #977 PLANNED, #950 PLANNED, #920 PLANNED. No file under
  `results/issue_976`, `results/issue_977` or `results/issue_950` was written after 20:15 today.
  #977 says `Depends on: 976, 950` (`results/issue_977/brief.md:19`), #950 says `none`
  (`results/issue_950/brief.md:19`). So the order is still: #950, then #977, then this bundle, with
  #976 folded in before #977 builds.
- **Brief citation defect still there.** The sign-off quote the brief cites as
  `results/issue_976/SUMMARY.md:133` is at `results/issue_976/iteration-v1/SUMMARY.md:133`. Today's
  `results/issue_976/SUMMARY.md:133` is about kept output directories.
- **Anchors have moved** (for whoever re-plans). On `f4df6fb`: `_resolved_builder_family` is at
  `leaves.py:4248` (brief: `:3618` on df948a5), `_build_prompt` at `:2585` (brief: `:2578`),
  `prompt_for` at `:2548-2553` (brief: `:2541-2546`), the launch at `:2557` (brief: `:2550`).
  Folding #976 will move them again.

## 2. New at this launch

1. **Launch count, and what it does to telemetry.** `loop-telemetry.json` has 31 entries: one
   `n: 1` and thirty `n: 2`. `_record_loop_attempt` (`leaves.py:2355`) sets `iterations_to_pass`
   to the number of entries (`leaves.py:2387`), so the file now says `"iterations_to_pass": 31`
   for a bundle that has never been built. Nothing under `template/src/pdca_harness/` reads that
   key on the base, but a human or an Act review reading the file would see a 31-iteration bundle.
   Treat this bundle's telemetry as noise, or reset it when #920 is re-planned.
2. **The twenty-ninth launch's forecast was wrong.** It said there would be no further #920 launch
   in this sweep and the flow would move on to #936's sign-off, and: "If a thirtieth iteration-2
   launch arrives with nothing changed, that reading is wrong and the relaunch loop has no natural
   end in this flow." This is that launch. What triggered it: #936's sign-off ended in an iterate.
   The flow wrote #936's archive (`results/issue_936/iteration-v7/SUMMARY.md`, 20:25:46.407) and
   its new `brief.md` (20:25:46.418); this bundle's `loop-telemetry.json` entry came 2 ms later
   (20:25:46.420). #936 now reads PLANNED, waiting for its eighth Do. While I run, this builder is
   the flow's only child process (`ps --ppid 1886470`).
3. **What comes next.** The last three launches fit one pattern: each sweep round relaunches #920
   once (the twenty-eighth; the twenty-ninth 22 seconds later with no other bundle written; then
   #936's sign-off; then this one, right after it). So expect more #920 launches while #936 goes
   through its eighth Do, Check and sign-off, and after every further #936 iterate. The loop ends
   only when the flow has nothing else to drive, or when it is stopped. I did not re-read the sweep
   code; earlier launches cite `_running` (`flow.py:520-523`) and `eligible` (`flow.py:573`).

## 3. For the human

- **Nothing for Do to decide.** #920 can be built only after #950 and then #977 each finish a cycle
  and #976 + #977 are folded into a base. Every relaunch until then ends here.
- **To stop the relaunches:** stop flow PID 1886470 (`pdca-pdca flow 854 855 864 897 898`, running
  since 2026-11-09 03:55:49) and restart it without #920, or restart it once #976 and #977 are
  folded. The cheapest moment is while it waits in #936's next sign-off session, because no builder
  or Check leaf runs then.
- **Follow-ups worth filing** (from earlier launches, unchanged): re-check `Depends on` on every
  pass of a wave, not only when the wave opens; don't re-advance a bundle in the same sweep after a
  Do that left it PLANNED with no `patch.diff`; make the sweep's per-round eligibility test honour
  the `[blocked-by: …]` block that `pdca-pdca status` already prints for this bundle. New at this
  launch: don't count a Do that wrote no `patch.diff` toward `iterations_to_pass` (section 2,
  item 1).
- **These notes grow with every launch** (202772 bytes before this section). They are not tracked
  in git, so the appendix chain is the only copy of the earlier launches' reasoning. I kept it
  unchanged; trimming is your call.

There is no builder-contract external-dependency marker line here, on purpose. That marker is for a
tool, service or topology Plan did not list, and Plan did list this dependency (`Depends on: 977,
976`). The driver also reads it only once a bundle is BUILT: the #341 adjudication sits in the
`elif s == state.BUILT:` branch of `driver.advance` (`driver.py:76-77`), and this bundle stays
PLANNED. After writing this file I ran the base's own marker parser
(`assemble._declared_external_deps`, `assemble.py:1043`) over the whole file, appendix included;
the result is in section 6.

## 4. Alternatives ruled out

The same five as the earlier stops:

1. **Build on `f4df6fb` with stand-ins for #976's pieces** (owner table, refusal path, output
   directory, pre-launch listing). The brief forbids it ("not something Do invents"), and the
   stand-ins would clash with #976's accepted patch when that is folded.
2. **Apply #976's accepted `results/issue_976/patch.diff` locally and build on it.** It does apply
   cleanly (section 1), but #977 has no build at all, so "#977's folded result" does not exist,
   criterion (f) still needs `test_builder_sandbox.py`, and the verify base the brief names
   (`$PDCA_VERIFY_BASE` = folded #976 + #977) does not exist, so the C4 gate could not run the red
   legs the brief asks for. It would also go against the "Wait for #977" ordering note.
3. **Build only the two helpers that don't need #976** (the exact-path helper in `brief.py`, the
   three-state claim helper in `drive_claim.py`). That is adjacent work, not the Success criterion,
   and any `patch.diff` sends the bundle through all of Check for a slice that cannot meet (a)-(d).
4. **Write a placeholder `patch.diff` or any other file so the driver holds this bundle.** A write
   made to steer the driver's state is exactly what this issue exists to stop.
5. **Stop or signal the flow myself.** It is the human's process, and it is about to drive #936's
   eighth iteration.

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check.
`assemble._declared_external_deps` over this whole file, appendix included, re-run after my last
edit, returned `[]`, so nothing here would be lifted into §6 if the bundle later reached BUILT with this file. The
appendix below is byte-identical to the previous file: from its first heading to the end it is
202772 bytes with SHA-256 `4bf71f36…c2cdaedf2`, the same as before this launch. After writing:
`state.state` still reads PLANNED, there is no `patch.diff` and no `test_do_input_hold.py`, and the
worktree has 0 changes at `f4df6fb`.

## Appendix — the previous `build-notes.md` (202772 bytes, SHA-256 `4bf71f3646fd6a01978915d51f93f58e9e92c49dd190df157f4484272cdaedf2`, written 2026-11-28 20:18:58), carried unchanged

# Build notes — issue 920, iteration 2: not built (twenty-ninth iteration-2 launch, same stop)

**Result: stopped before building, as the brief says Do must.** No `patch.diff`, no test file, no
edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The bundle
stays PLANNED.

The brief builds on "the folded #976 + #977 result" and tells Do to stop with a build-notes finding
if one of the four #976 interfaces it lists is missing on the base ("if one is missing, it is a Plan
gap, not something Do invents", *Citations expected*). All four are still missing, and #977 has
still never been built.

Order of my reading at this launch (builder session PID 3114285, started 2026-11-28 20:16:03): the
brief; then my own grep of the base for `EVIDENCE_OWNERS`, `PDCA_DO_OUTPUT` and `DoRefused` and a
branch search for 976/977 (all empty); only then the first ~6000 bytes of the old notes (the
twenty-eighth launch's sections 1-3) and the list of their headings, then section 3 to the end of
section 6. I did not read the rest of the chain.

## 1. Re-checked at this launch

All code lines below are on `f4df6fb`, under `template/src/pdca_harness/`.

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. That is this bundle's `stack-base-tip`
  (`stack-base`: `pdca-integration/main-r940f92e39f76`).
- **The four #976 interfaces are missing on that base:**
  1. `state.EVIDENCE_OWNERS`: not in `state.py`. The only tables of bundle names there are
     `DOWNSTREAM_OF_BRIEF` (`state.py:121`) and `CYCLE_EVIDENCE_ONLY` (`state.py:183`).
  2. One `json.dumps`-escaped refusal line plus a `DoRefused`-style raise on a `BaseException`
     path: no `DoRefused` under `template/src`. In `_do_build_command` (`leaves.py:2487`) the
     launch (`:2557`) sits in a `try` whose only handler is `except OSError` (`:2565`); the caller
     `do_build` catches `except Exception` (`:2424`).
  3. A scrub plus copy-in from an output directory (`PDCA_DO_OUTPUT`): no `PDCA_DO_OUTPUT` under
     `template/src`. The prompt still tells the builder to write its files straight into the
     bundle directory (`leaves.py:2615-2616`).
  4. A pre-launch listing (name + size + hash) of survivors: none in `_do_build_command`
     (`leaves.py:2487-2582`); it goes from `_record_loop_attempt` (`:2495`) and `worktree.ensure`
     (`:2499`) to the first `_build_prompt` (`:2545`), `prompt_for` (`:2548-2553`) and the launch.
- **#977 is missing too.** The base's sandbox settings cover the Check leaves only
  (`[leaves.sandbox]`, `config.py:221-247`); there is no builder sandbox key. `template/tests/` has
  no `test_evidence_provenance.py` (#976) and no `test_builder_sandbox.py` (#977). Criterion (f)
  needs both to pass unmodified.
- **No ref carries either.** `git log --all --oneline -S` for `EVIDENCE_OWNERS`, `PDCA_DO_OUTPUT`
  and `DoRefused` prints 0 commits each. The newest ref is still
  `origin/dependabot/github_actions/ossf/scorecard-action-2.6.0` (2026-11-26 10:15:06 +0000).
- **Prerequisites unchanged.** `state.state` (imported from the base's `template/src`) at this
  launch: #976 COMPLETE, #977 PLANNED, #950 PLANNED, #920 PLANNED. `find results/issue_976
  results/issue_977 results/issue_950 -newermt '2026-11-28 20:11'` prints nothing. #977's brief
  says `Depends on: 976, 950` (`results/issue_977/brief.md:19`), #950's says `none`
  (`results/issue_950/brief.md:19`). So the order is still: #950, then #977, then this bundle, with
  #976 folded in before #977 builds.
- **Brief defect still there.** The sign-off quote the brief cites as
  `results/issue_976/SUMMARY.md:133` is at `results/issue_976/iteration-v1/SUMMARY.md:133`
  (`grep -rn "unconfined cases go to #920" results/issue_976`).

## 2. New at this launch

1. **Launch count.** `loop-telemetry.json` has 30 entries: one `n: 1` and twenty-nine `n: 2`.
2. **This is the "only #920 runs" round the twenty-eighth launch forecast.** Its `build-notes.md`
   was written at 20:15:41.699; this launch's `loop-telemetry.json` entry at 20:16:03.315, 22
   seconds later. No other file under `results/*/` was written between #936's `SUMMARY.md`
   (20:11:09.857) and this launch. This builder session's parent is the same flow, PID 1886470
   (`pdca-pdca flow 854 855 864 897 898`, running since 2026-11-09 03:55:49).
3. **What comes next**, if the earlier launches' reading of the sweep holds (I did not re-derive
   it): no further #920 launch in this sweep; the flow moves on to its sign-off steps, where #936
   (AWAITING_SIGNOFF since 20:11:09) is waiting. If a thirtieth iteration-2 launch arrives with
   nothing changed, that reading is wrong and the relaunch loop has no natural end in this flow.

## 3. For the human

- **Nothing for Do to decide.** #920 can be built only after #950 and then #977 each finish a cycle
  and #976 + #977 are folded into a base. Every relaunch until then ends here.
- **To stop the relaunches** (unchanged advice): stop flow PID 1886470 and restart it without
  #920, or restart it once #976 and #977 are folded. The cheapest moment is while that flow waits
  in a sign-off session, because no builder or Check leaf runs then. If section 2 item 3 holds,
  that moment is now or very soon.
- **Follow-ups worth filing** (unchanged, from the twenty-sixth launch's section 3): re-check
  `Depends on` on every pass of a wave, not only when the wave opens; don't re-advance a bundle in
  the same sweep after a Do that left it PLANNED with no `patch.diff`; and make the sweep's
  per-round eligibility test honour the `[blocked-by: …]` block that `pdca-pdca status` already
  prints for this bundle.
- **These notes grow with every launch** (194178 bytes before this section). They are not tracked
  in git, so the appendix chain is the only copy of the earlier launches' reasoning. I kept it
  unchanged; trimming is your call.

There is no builder-contract external-dependency marker line here, on purpose. That marker is for a
tool, service or topology Plan did not list, and Plan did list this dependency (`Depends on: 977,
976`). The driver also reads it only once a bundle is BUILT: the #341 adjudication sits in the
`elif s == state.BUILT:` branch (`driver.py:76-87` on the base), and this bundle stays PLANNED.
Before writing this file I ran the base's own marker parser (`assemble._declared_external_deps`,
`assemble.py:1043`) over the whole new text, appendix included. It returned `[]`, so nothing here
or in the carried chain would be lifted into §6 if the bundle later reached BUILT with this file.

## 4. Alternatives ruled out

The same five as the earlier stops:

1. **Build on `f4df6fb` with stand-ins for #976's pieces** (owner table, refusal path, output
   directory, pre-launch listing). The brief forbids it ("not something Do invents"), and the
   stand-ins would clash with #976's accepted patch when that is folded.
2. **Apply #976's accepted `results/issue_976/patch.diff` locally and build on it.** #977 has no
   build at all, so "#977's folded result" still does not exist, criterion (f) still needs
   `test_builder_sandbox.py`, and the verify base the brief names (`$PDCA_VERIFY_BASE` = folded
   #976 + #977) does not exist, so the C4 gate could not run the red legs the brief asks for.
3. **Build only the two helpers that don't need #976** (the exact-path helper in `brief.py`, the
   three-state claim helper in `drive_claim.py`). That is adjacent work, not the Success criterion,
   and any `patch.diff` sends the bundle through all of Check for a slice that cannot meet (a)-(d).
4. **Write a placeholder `patch.diff` or any other file so the driver holds this bundle.** A write
   made to steer the driver's state is exactly what this issue exists to stop.
5. **Stop or signal the flow myself.** It is the human's process, and it is driving #936's
   sign-off path.

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check.

## Appendix — the previous `build-notes.md` (194178 bytes, SHA-256 `5d6ad589bfa2adc80a9661a1a0afccbda9c2617d83ad136d64f57ed712a438ff`, written 2026-11-28 20:15:41), carried unchanged

# Build notes — issue 920, iteration 2: not built (twenty-eighth iteration-2 launch, same stop)

**Result: stopped before building, as the brief says Do must.** No `patch.diff`, no test file, no
edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The bundle
stays PLANNED.

The brief builds on "the folded #976 + #977 result" and tells Do to stop with a build-notes finding
if one of the four #976 interfaces it lists is missing on the base ("if one is missing, it is a Plan
gap, not something Do invents", *Citations expected*). All four are still missing, and #977 has
still never been built. I checked the base myself at this launch (builder session started
2026-11-28 20:11:09) before reading any earlier notes. After that I read only the first 120 lines of
the old file (the twenty-seventh launch's own sections) and the list of its headings, not the rest
of the chain.

## 1. Re-checked at this launch

All code lines below are on `f4df6fb`, under `template/src/pdca_harness/`.

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. That is this bundle's `stack-base-tip`
  (`stack-base`: `pdca-integration/main-r940f92e39f76`).
- **The four #976 interfaces are missing on that base:**
  1. `state.EVIDENCE_OWNERS`: not in `state.py`. The only tables of bundle names there are
     `DOWNSTREAM_OF_BRIEF` (`state.py:121`) and `CYCLE_EVIDENCE_ONLY` (`state.py:183`).
  2. One `json.dumps`-escaped refusal line plus a `DoRefused`-style raise on a `BaseException`
     path: no `DoRefused` under `template/src`. `_do_build_command` (`leaves.py:2487`) records the
     attempt (`:2495`), runs `worktree.ensure` (`:2499`), builds the first prompt (`:2545`), defines
     `prompt_for` (`:2548-2553`) and launches the builder (`:2557`) in a `try` whose only handler is
     `except OSError` (`:2565`). Its caller `do_build` catches `except Exception` (`:2424`).
  3. A scrub plus copy-in from an output directory (`PDCA_DO_OUTPUT`): no `PDCA_DO_OUTPUT` under
     `template/src`. The prompt still tells the builder to write its three files straight into the
     bundle directory (`leaves.py:2615-2618`).
  4. A pre-launch listing (name + size + hash) of survivors: none in `_do_build_command`
     (`leaves.py:2487-2582`).
- **#977 is missing too.** The base's sandbox settings cover the Check leaves only
  (`[leaves.sandbox]`, `config.py:221-247`); there is no builder sandbox key. `template/tests/` has
  no `test_evidence_provenance.py` (#976) and no `test_builder_sandbox.py` (#977). Criterion (f)
  needs both to pass unmodified.
- **No ref carries either.** `git log --all --oneline -S'EVIDENCE_OWNERS'`, `-S'PDCA_DO_OUTPUT'`
  and `-S'DoRefused'` print nothing. The newest ref in the clone is still
  `origin/dependabot/github_actions/ossf/scorecard-action-2.6.0` (2026-11-26 10:15:06 +0000).
- **Prerequisites unchanged.** `find results/issue_976 results/issue_977 results/issue_950
  -newermt '2026-11-28 19:06'` prints nothing. I asked `state.state` directly at this launch:
  #976 COMPLETE, #977 PLANNED, #950 PLANNED. #977's brief says `Depends on: 976, 950`
  (`results/issue_977/brief.md:19`) and #950's says `none` (`results/issue_950/brief.md:19`). So the
  order is still: #950, then #977, then this bundle, with #976 folded in before #977 builds.
- **Brief defect still there.** The sign-off quote the brief cites as
  `results/issue_976/SUMMARY.md:133` is at `results/issue_976/iteration-v1/SUMMARY.md:133` (found
  with `grep -n "unconfined cases go to #920"` at this launch).

## 2. New at this launch

1. **Launch count.** `loop-telemetry.json` has 29 entries: one `n: 1` and twenty-eight `n: 2`.
2. **The twenty-seventh launch's forecast came true.** It expected the next #920 launch "in #936's
   assemble round". This launch's `loop-telemetry.json` entry was written at 20:11:09.848 and
   #936's `SUMMARY.md` at 20:11:09.857. This builder session (PID 3113010) started at 20:11:09, a
   child of the same flow, PID 1886470 (`pdca-pdca flow 854 855 864 897 898`, running since
   2026-11-09 03:55:49). #936 now reads AWAITING_SIGNOFF.
3. **What comes next**, if the earlier launches' reading of the sweep holds (I did not re-derive
   it): one more #920 launch in a last round where only #920 runs and nothing changes, ending in
   this same note. After that the flow reaches its sign-off steps, where #936 is waiting.

## 3. For the human

- **Nothing for Do to decide.** #920 can be built only after #950 and then #977 each finish a cycle
  and #976 + #977 are folded into a base. Every relaunch until then ends here.
- **To stop the relaunches** (unchanged advice): stop flow PID 1886470 and restart it without
  #920, or restart it once #976 and #977 are folded. The cheapest moment is while that flow waits
  in a sign-off session, because no builder or Check leaf runs then. #936 reached AWAITING_SIGNOFF
  at 20:11:09, so that moment may be close.
- **Follow-ups worth filing** (unchanged, from the twenty-sixth launch's section 3): re-check
  `Depends on` on every pass of a wave, not only when the wave opens; don't re-advance a bundle in
  the same sweep after a Do that left it PLANNED with no `patch.diff`; and make the sweep's
  per-round eligibility test honour the `[blocked-by: …]` block that `pdca-pdca status` already
  prints for this bundle.
- **These notes grow with every launch** (185586 bytes before this section). They are not tracked
  in git, so the appendix chain is the only copy of the earlier launches' reasoning. I kept it
  unchanged; trimming is your call.

There is no builder-contract external-dependency marker line here, on purpose. That marker is for a
tool, service or topology Plan did not list, and Plan did list this dependency (`Depends on: 977,
976`). The driver also reads it only once a bundle is BUILT: the #341 adjudication sits in the
`elif s == state.BUILT:` branch (`driver.py:76-87` on the base; the running instance's
`src/pdca_harness/driver.py` has it at the same lines, `:76`, `:85`), and this bundle stays PLANNED.
Before writing this file I ran the base's own marker parser (`assemble._declared_external_deps`,
`assemble.py:1043`) over the whole new text, appendix included. It returned `[]`, so nothing here
or in the carried chain would be lifted into §6 if the bundle later reached BUILT with this file.

## 4. Alternatives ruled out

The same five as the earlier stops:

1. **Build on `f4df6fb` with stand-ins for #976's pieces** (owner table, refusal path, output
   directory, pre-launch listing). The brief forbids it ("not something Do invents"), and the
   stand-ins would clash with #976's accepted patch when that is folded.
2. **Apply #976's accepted `results/issue_976/patch.diff` locally and build on it.** #977 has no
   build at all, so "#977's folded result" still does not exist, criterion (f) still needs
   `test_builder_sandbox.py`, and the verify base the brief names (`$PDCA_VERIFY_BASE` = folded
   #976 + #977) does not exist, so the C4 gate could not run the red legs the brief asks for.
3. **Build only the two helpers that don't need #976** (the exact-path helper in `brief.py`, the
   three-state claim helper in `drive_claim.py`). That is adjacent work, not the Success criterion,
   and any `patch.diff` sends the bundle through all of Check for a slice that cannot meet (a)-(d).
4. **Write a placeholder `patch.diff` or any other file so the driver holds this bundle.** A write
   made to steer the driver's state is exactly what this issue exists to stop.
5. **Stop or signal the flow myself.** It is the human's process, and it is driving #936's
   sign-off path right now.

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check.
`git status --short` in the worktree prints nothing (the `__pycache__/` directories that importing
the parser touched are ignored, `.gitignore:1`). This file is the only thing this launch writes.

## Appendix — the previous `build-notes.md` (185586 bytes, SHA-256 `8e4d856ec3b950ad96431163e6d5d8e1620f6cb2d0b9ba96be98b423c0b2ef8a`, written 2026-11-28 19:52:45), carried unchanged

# Build notes — issue 920, iteration 2: not built (twenty-seventh iteration-2 launch, same stop)

**Result: stopped before building, as the brief says Do must.** No `patch.diff`, no test file, no
edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The bundle
stays PLANNED.

The brief builds on "the folded #976 + #977 result" and tells Do to stop with a build-notes finding
if one of the four #976 interfaces it lists is missing on the base ("if one is missing, it is a Plan
gap, not something Do invents", *Citations expected*). Its Ordering note says "Wait for #977 (human,
2026-11-25)". All four interfaces are still missing and #977 has still never been built. I checked
the base myself at this launch (session started 2026-11-28 19:46:30) before reading any earlier
notes, and then read only the twenty-sixth launch's own sections (lines 1-152 of the old file), not
the rest of the chain. The full reasoning and the options for the human are in the twenty-first
launch's sections 1 to 4 and the twenty-fourth launch's sections 2 and 3 (appendix chain below).

## 1. Re-checked at this launch

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. That is this bundle's `stack-base-tip`
  (`stack-base`: `pdca-integration/main-r940f92e39f76`). `origin/main` (`df948a5`, the commit the
  brief's line numbers are on) is not an ancestor of it (`git merge-base --is-ancestor` fails).
- **The four #976 interfaces are missing on that base:**
  1. `state.EVIDENCE_OWNERS`: not in `template/src/pdca_harness/state.py`. The only tables of bundle
     names there are `DOWNSTREAM_OF_BRIEF` (`state.py:121`) and `CYCLE_EVIDENCE_ONLY`
     (`state.py:183`).
  2. One `json.dumps`-escaped refusal line plus a `DoRefused`-style raise on a `BaseException` path:
     no `DoRefused` anywhere under `template/src`. `_do_build_command`
     (`template/src/pdca_harness/leaves.py:2487`) records the attempt (`:2495`), calls
     `worktree.ensure` (`:2499`), builds the first prompt (`:2545`), defines `prompt_for`
     (`:2548-2553`) and launches the builder (`:2557`) in a `try` whose only handler is
     `except OSError` (`:2565`). Its caller `do_build` catches `except Exception` (`:2424`).
  3. A scrub plus copy-in from an output directory (`PDCA_DO_OUTPUT`): no `PDCA_DO_OUTPUT` under
     `template/src`. The prompt still tells the builder to write its three files straight into the
     bundle directory (`leaves.py:2615-2618`).
  4. A pre-launch listing (name + size + hash) of survivors: none in `_do_build_command`
     (`leaves.py:2487-2582`).
- **#977 is missing too.** The base's sandbox config is for the Check leaves only
  (`[leaves.sandbox]`, `template/src/pdca_harness/config.py:221-247`); there is no builder sandbox
  key. `template/tests/` has no `test_evidence_provenance.py` (#976) and no `test_builder_sandbox.py`
  (#977); criterion (f) needs both to pass unmodified.
- **No ref carries either.** `git log --all --oneline -S'EVIDENCE_OWNERS'`, `-S'PDCA_DO_OUTPUT'`
  and `-S'DoRefused'` print nothing. The newest ref in the clone is still
  `origin/dependabot/github_actions/ossf/scorecard-action-2.6.0` (2026-11-26 10:15:06 +0000), so no
  ref moved since the twenty-sixth launch.
- **Prerequisites unchanged.** `find results/issue_976 results/issue_977 results/issue_950
  -newermt '2026-11-28 18:55'` prints nothing, so the twenty-sixth launch's `pdca-pdca status`
  table still describes them (#976 `COMPLETE [unpublished] [oversized]`, #977
  `PLANNED [blocked-by: 950] [oversized]`, #950 `PLANNED`). I did not re-run `status`.
- **Brief defect still there.** The quote the brief cites as `results/issue_976/SUMMARY.md:133` is
  at `results/issue_976/iteration-v1/SUMMARY.md:133`. Line 133 of the top-level `SUMMARY.md` is
  about something else (re-checked at this launch).

## 2. New at this launch

1. **Launch count.** `loop-telemetry.json` has 28 entries: one `n: 1` and twenty-seven `n: 2`.
2. **The twenty-sixth launch's forecast came true.** It expected a #920 relaunch "in #936's Check
   round" (its section 2, item 4). #936's builder wrote `patch.diff` at 19:45:13 and
   `build-notes.md` at 19:45:39. #936's Do-exit record `dependency-adjudication.json` was written at
   19:46:30.011, and this builder session (PID 2728544) started at 19:46:30, a child of the same
   flow, PID 1886470 (`pdca-pdca flow 854 855 864 897 898`, running since 2026-11-09 03:55:49).
   #936's `gate-logs/` was written at 19:46:45, so #936 is in its Check beat while this Do runs.
3. **What comes next in this pass**, if the twenty-sixth launch's reading of the sweep holds: two
   more #920 launches, one in #936's assemble round and one in a last round where only #920 runs and
   nothing changes. Each will end in this same note. The twenty-sixth launch took about 7 to 8
   minutes (18:59:49 to its notes at 19:06:28). After that pass, the auto-iterate and sign-off
   steps the twenty-fifth launch described apply again.

## 3. For the human

- **Nothing for Do to decide.** #920 can be built only after #950 and then #977 each finish a cycle
  and #976 + #977 are folded into a base. Each relaunch until then ends here.
- **To stop the relaunches** (unchanged): stop flow PID 1886470 and restart it without #920, or
  once #976 and #977 are folded. The cheapest moment is while that flow waits in a sign-off
  session, because no builder or Check leaf runs then. Stopping it now would also end #936's Check,
  which is running under the same flow.
- **Follow-ups worth filing** are the three in the twenty-sixth launch's section 3: re-check
  `Depends on` on every pass of a wave, not only when the wave opens; don't re-advance a bundle in
  the same sweep after a Do that left it PLANNED with no `patch.diff`; and make the sweep's
  per-round eligibility test honour the `[blocked-by: …]` block that `pdca-pdca status` already
  prints for this bundle.
- **These notes grow with every launch** (177258 bytes before this section). They are not tracked
  in git (`git ls-files results/issue_920` prints nothing), so the appendix chain is the only copy
  of the earlier launches' reasoning. I kept it unchanged rather than trim it; trimming is your
  call.

There is no builder-contract external-dependency marker line here, on purpose. That marker is for a
tool, service or topology Plan did not list, and Plan did list this dependency (`Depends on: 977,
976`) (twenty-first launch, section 3). On the base the driver reads the marker only once a bundle
has reached BUILT (`driver.py:76-87`; assembly, `assemble.py:1047-1059`), and this bundle stays
PLANNED. The appendix chain does quote an early launch's marker inside nested `> > > ` blockquotes;
that line is inert, because the parser strips only spaces, `-` and `*` before it matches
(`assemble.py:1057`).

## 4. Alternatives ruled out

The same five as the earlier stops (twenty-sixth launch, section 4, below): build on `f4df6fb` with
stand-ins for #976's pieces (the brief forbids it); apply #976's accepted patch locally and build on
it (#977 has no build, and the verify base does not exist); build only the two helpers that don't
need #976 (adjacent work, not the Success criterion, and any `patch.diff` sends the bundle through
all of Check); write a placeholder `patch.diff` or any other file to make the driver hold this
bundle (a write made to steer the driver is what this issue exists to stop); stop or signal the flow
myself (it belongs to the human, and it is running #936's Check right now).

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. This file
is the only thing this launch writes.

## Appendix — the previous `build-notes.md` (177258 bytes, SHA-256 `e136cec12212641983d924c446a588ab24e400d6441ca616a487c4846a4f907f`, written 2026-11-28 19:06:28), carried unchanged

# Build notes — issue 920, iteration 2: not built (twenty-sixth iteration-2 launch, same stop)

**Result: stopped before building, as the brief says Do must.** No `patch.diff`, no test file, no
edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The bundle
stays PLANNED.

The brief builds on "the folded #976 + #977 result" and tells Do to stop with a build-notes finding
if one of the four #976 interfaces it lists is missing on the base ("if one is missing, it is a Plan
gap, not something Do invents", *Citations expected*). Its Ordering note says "Wait for #977 (human,
2026-11-25)". I re-checked the base myself at this launch (2026-11-28, from 18:59:49) before reading
the earlier notes. Nothing has changed since the twenty-fifth launch (2026-11-25, about 20:03): all
four interfaces are still missing and #977 has still never been built. The full reasoning and the
options for the human are in the twenty-first launch's notes, sections 1 to 4, and the
twenty-fourth launch's sections 2 and 3 (all in the appendix chain below).

## 1. Re-checked at this launch

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. That is this bundle's `stack-base-tip`
  (`stack-base`: `pdca-integration/main-r940f92e39f76`, which folds #864, #934 and #935 only).
- **The four #976 interfaces the brief lists are missing on that base:**
  1. `state.EVIDENCE_OWNERS`: not in `template/src/pdca_harness/state.py`. The only tables of bundle
     names there are `DOWNSTREAM_OF_BRIEF` (`state.py:121`) and `CYCLE_EVIDENCE_ONLY`
     (`state.py:183`).
  2. One `json.dumps`-escaped refusal line plus a `DoRefused`-style raise on a `BaseException` path:
     no `DoRefused` anywhere under `template/src`. `_do_build_command`
     (`template/src/pdca_harness/leaves.py:2487`) records the attempt (`:2495`), calls
     `worktree.ensure` (`:2499`), builds the first prompt (`:2545`), defines `prompt_for`
     (`:2548-2553`) and calls `_invoke_leaf_resilient` (`:2557`) in a `try` whose only handler is
     `except OSError` (`:2565`). Its caller `do_build` catches `except Exception` (`:2424`).
  3. A scrub plus copy-in from an output directory (`PDCA_DO_OUTPUT`): no `PDCA_DO_OUTPUT` under
     `template/src`. The prompt still tells the builder to write its three files straight into the
     bundle directory (`leaves.py:2615-2618`).
  4. A pre-launch listing (name + size + hash) of survivors: none in `_do_build_command`
     (`leaves.py:2487-2582`).
- **#977 is missing too.** The sandbox code on the base is for the Check leaves only
  (`[leaves.sandbox]`, `template/src/pdca_harness/config.py:221-247`); there is no builder sandbox
  key. `template/tests/` has no `test_evidence_provenance.py` (#976) and no `test_builder_sandbox.py`
  (#977); criterion (f) needs both to pass unmodified.
- **No ref carries either.** `git log --all -S'EVIDENCE_OWNERS'` and `git log --all
  -S'PDCA_DO_OUTPUT'` print nothing. `git grep -lE 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused' <sha>
  -- template/src` finds nothing on any of the 26 heads that `git ls-remote origin 'refs/heads/*'`
  lists (all 26 commits are local, so none was skipped). The only ref that moved since the last stop
  is `origin/dependabot/github_actions/ossf/scorecard-action-2.6.0` (2026-11-26 10:15).
- **Prerequisites (`pdca-pdca status`, 2026-11-28 about 19:05):**

  | Bundle | Status | Meaning |
  |---|---|---|
  | #976 | `COMPLETE [unpublished] [oversized]` | Accepted but never published, so its patch is on no ref. |
  | #977 | `PLANNED [blocked-by: 950] [oversized]` | Never built. |
  | #950 | `PLANNED` | Never launched. |
  | #920 | `PLANNED [blocked-by: 977] [oversized]` | This bundle. |

- **No input of #920 or its prerequisites changed.** This bundle's `brief.md` is unchanged since
  2026-11-25 03:25:28. `find results/issue_976 results/issue_977 results/issue_950 -newermt
  '2026-11-25 20:00'` prints nothing.

## 2. New at this launch

1. **Launch count.** `loop-telemetry.json` has 27 entries: one `n: 1` and twenty-six `n: 2`.
2. **Three days after the last one, from the same flow.** This session (`claude -p --agent
   builder`, PID 2185328, started 2026-11-28 18:59:49) is a child of flow PID 1886470 (`pdca-pdca
   flow 854 855 864 897 898`, running since 2026-11-09 03:55), the same parent as the earlier
   launches.
3. **The trigger was the one the twenty-fifth launch named** (its section 2, item 3: "the next pass
   relaunches #920's Do at least once more"). A sign-off session ran: at 17:26:58 #931's
   `SUMMARY.md` was written (#931 now reads `COMPLETE [unpublished]`), and #936 was archived to
   `iteration-v6/` and re-planned (`plan-advisory-plan-reviewer.md` 18:09:36, `brief.md` 18:19:11).
   The next pass opened at 18:59:49: #936's `plan-advisory-benefit.json` at 18:59:49.680, this
   bundle's `loop-telemetry.json` 24 ms later, and #936's own Do from 19:00:05 (`sizing.json`,
   `loop-telemetry.json`, `rubric-snapshot.md`). So #920's Do and #936's Do are running side by side
   in this round.
4. **What comes next in this pass** (instance `src/pdca_harness/flow.py` and `state.py`, read only,
   not changed). The pooled sweep re-advances every bundle that is not halted, every round
   (`_running`, `flow.py:520-523`; `eligible`, `flow.py:573`; `HALTED` is UNPLANNED,
   AWAITING_SIGNOFF, COMPLETE, DISCONTINUED and RESOLVED, `state.py:32`). It ends only after a round
   in which no bundle's state changed (`_advance_one`, `flow.py:510-517`; `flow.py:576-577`). #920
   stays PLANNED, so its Do is relaunched in every round. If #936 moves one state per round (Do
   now, then Check, then assemble to AWAITING_SIGNOFF), expect three more #920 launches in this
   pass: in #936's Check round, in its assemble round, and in a last round where only #920 runs and
   nothing changes. Each is one max-effort builder session (this one ran from 18:59:49 to about
   19:08) that ends in this same note. After that, the auto-iterate and sign-off steps the
   twenty-fifth launch described apply again.

## 3. For the human

- **Nothing for Do to decide.** #920 can be built only after #950 and then #977 each finish a cycle
  and #976 + #977 are folded into a base. Each relaunch until then ends here.
- **To stop the relaunches:** stop flow PID 1886470 and restart it without #920 (or once #976 and
  #977 are folded). The cheapest moment is while that flow waits in a sign-off session, because no
  builder or Check leaf is running then. Stopping it now would also end #936's Do, which is running
  under the same flow. #936 keeps its state in its files, so after its sign-off it can continue
  outside this flow (`pdca-pdca run 936`, `pdca-pdca signoff 936`).
- **Follow-ups worth filing.** Two carried from the twenty-first and twenty-fourth launches: re-check
  `Depends on` on every pass of a wave, not only when the wave opens (`_runnable`, `flow.py:681`, is
  called once per wave); and don't re-advance a bundle in the same sweep after a Do that left it
  PLANNED with no `patch.diff`. One more, seen at this launch: `pdca-pdca status` already prints
  `[blocked-by: 977]` for this bundle, but the sweep's per-round eligibility test (`_running`,
  `flow.py:520-523`) asks only for the state, so the block the status line knows about never stops
  a relaunch.
- **Brief defect for the next plan pass** (unchanged; nothing under `results/issue_976` changed
  since the twenty-fifth launch checked it): the quote the brief cites as
  `results/issue_976/SUMMARY.md:133` is at `results/issue_976/iteration-v1/SUMMARY.md:133`.
- **Anchors for whoever builds this later** (re-checked at this launch on `f4df6fb`):
  `_do_build_command` `leaves.py:2487` (the brief says `:2480`, on `df948a5`), `prompt_for`
  `leaves.py:2548`, launch `leaves.py:2557`, `_build_prompt` `leaves.py:2585`,
  `_record_loop_attempt` `leaves.py:2355`, `do_build` `leaves.py:2394` (stub return
  `leaves.py:2407-2409`), `_do_residue` `leaves.py:2445`, `_stub_build` `leaves.py:2674`,
  `_resolved_builder_family` `leaves.py:4248` (the brief says `:3618`). `brief.test_files`
  (`template/src/pdca_harness/brief.py:181-193`) and `drive_claim.held`
  (`template/src/pdca_harness/drive_claim.py:260`, with `_claim_file` `:88`, `_contended` `:98` and
  `_PEEK_RETRIES` `:112`) are where the brief says. The folded #976 + #977 base will move the
  `leaves.py` lines again.

No `NEEDS-HUMAN external dependency:` line. That marker is for a tool, service or topology Plan did
not list. Plan did register this dependency (`Depends on: 977, 976`), so the marker does not apply
(twenty-first launch, section 3).

## 4. Alternatives ruled out

The same five as the earlier stops (twenty-fifth launch, section 4, below):

1. Build on `f4df6fb` with stand-ins for #976's pieces: the brief forbids it ("not something Do
   invents"), and #976 rewrites the same function (`leaves.py:2487`).
2. Apply #976's accepted `patch.diff` locally and build on it: #977 has no build, the Ordering note
   says to wait for #977, criterion (f) needs #977's `test_builder_sandbox.py`, and the C4 verify base
   ("the folded #976 + #977 result") does not exist.
3. Build only the two helpers that don't need #976 (next to `brief.test_files`, `brief.py:181`, and
   next to `drive_claim.held`, `drive_claim.py:260`): adjacent work, not the Success criterion, and
   any `patch.diff` makes the bundle read BUILT and sends it through all of Check.
4. A placeholder `patch.diff`, or any file written to make the driver hold this bundle: a write made
   to steer the driver is the kind of write this issue exists to stop.
5. Stop or signal the flow process myself: it belongs to the human, and it is driving #936's Do right
   now.

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. This file is
the only thing this launch writes.

## Appendix — the previous `build-notes.md` (166741 bytes, SHA-256 `6606c88e86c9d9a84da0e3b64204f1a4d8b919db0664c12c964288c17533e25a`, written 2026-11-25 20:02:32), carried unchanged

# Build notes — issue 920, iteration 2: not built (twenty-fifth iteration-2 launch, same stop)

**Result: stopped before building, as the brief says Do must.** No `patch.diff`, no test file, no
edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The bundle
stays PLANNED.

The brief builds on "the folded #976 + #977 result" and tells Do to stop with a build-notes finding
if one of the four #976 interfaces it lists is missing on the base ("if one is missing, it is a Plan
gap, not something Do invents", *Citations expected*). Its Ordering note says "Wait for #977 (human,
2026-11-25)". I re-checked the base myself at this launch (2026-11-25, 19:58:58 to about 20:03)
before reading the earlier notes. Nothing has changed: all four interfaces are still missing and #977
has still never been built. The full reasoning and the options for the human are in the twenty-first
launch's notes, sections 1 to 4, and the twenty-fourth launch's sections 2 and 3 (both in the
appendix chain below).

## 1. Re-checked at this launch

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. That is this bundle's `stack-base-tip` and
  origin's `pdca-integration/main-r940f92e39f76`.
- **The four #976 interfaces are missing.**
  - By name: `git grep -lE 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused' <sha> -- template/src` finds
    nothing on any of the 25 branch heads that `git ls-remote origin 'refs/heads/*'` lists (all 25
    commits are local, so none was skipped). `git log --all -S'EVIDENCE_OWNERS'` and
    `git log --all -S'PDCA_DO_OUTPUT'` print nothing.
  - By meaning:
    `git grep -nE 'OWNER|_owner|planted|_audit_bundle|_scrub|copy_in|copy-in|DO_OUTPUT|pre.launch' HEAD -- template/src/pdca_harness/{state,leaves,driver}.py`
    prints nothing. On the base, `_do_build_command` (`template/src/pdca_harness/leaves.py:2487`)
    records the attempt (`:2495`), calls `worktree.ensure` (`:2499`), builds the first prompt
    (`:2545`), defines `prompt_for` (`:2548`) and calls `_invoke_leaf_resilient` (`:2557`) in a `try`
    whose only handler is `except OSError` (`:2565`). No pre-launch listing, no refusal line, no
    output directory, no `BaseException` path. Its caller `do_build` (`:2394`) catches
    `except Exception` (`:2424`).
- **Tests named in criterion (f).** `template/tests/` has `test_check_resume.py`,
  `test_gate_logs.py` and `test_cycle_evidence.py`. It has no `test_evidence_provenance.py` (#976)
  and no `test_builder_sandbox.py` (#977).
- **The prerequisites, as the driver reports them** (`pdca-pdca status`, about 20:00):

  | Bundle | Status line | What it means |
  |---|---|---|
  | #976 | `COMPLETE [unpublished] [oversized]` | Accepted (`results/issue_976/SUMMARY.md:173`: `Outcome: merged-wider`) but never published, so its patch is on no ref. |
  | #977 | `PLANNED [blocked-by: 950] [oversized]` | Never built: `brief.md`, `plan-advisory-*`, `split-lineage.json` only. |
  | #950 | `PLANNED` | `brief.md` only. Never launched. |
  | #920 | `PLANNED [blocked-by: 977] [oversized]` | This bundle. |

- **No input of #920 changed since the previous stop (19:58:42).** This bundle's `brief.md` is
  unchanged since 03:25:28. The only `results/` files newer than the previous notes are #936's
  `SUMMARY.md` (19:58:58.801) and this bundle's driver-written `loop-telemetry.json` (19:58:58.819)
  and `build.memory.jsonl` (19:59:59). Nothing under #976, #977 or #950.

## 2. New at this launch

1. **Launch count.** `loop-telemetry.json` has 26 entries: one `n: 1` and twenty-five `n: 2`.
2. **The trigger was the one the twenty-fourth launch predicted.** #936's assemble wrote its
   `SUMMARY.md` at 19:58:58.801 (CHECKED to AWAITING_SIGNOFF), and this launch's attempt was written
   to `loop-telemetry.json` 18 ms later. The previous launch wrote its notes at 19:58:42, 16 seconds
   before this one began. This session (`claude -p --agent builder`, PID 3244829, started 19:58:58)
   is a child of flow PID 1886470 (`pdca-pdca flow 854 855 864 897 898`), the same parent as the
   earlier launches.
3. **What comes next** (instance `src/pdca_harness/flow.py`, read only, not changed):
   - #931 and #936 are both AWAITING_SIGNOFF now. The pooled sweep runs rounds over the bundles
     still running (`flow.py:573`) and returns when a round moves nothing (`flow.py:577`). If #920
     is the only running bundle left in this wave, this round moves nothing and the sweep ends
     after this launch.
   - The pass then tries auto-iterate (`flow.py:1783-1788`). `pdca.toml:76-77` sets
     `auto_iterate = true` and `max_auto_iters = 3`. #931's `auto-iterate.json` reads
     `{"count": 3}` (spent); #936's reads `{"count": 2}` (one left). If auto-iterate sends #936 to
     ITERATE_DO, the next pass starts with no human step, and #920's Do runs again in each round of
     that pass (one each for #936's Do, Check and assemble).
   - Otherwise #931 and #936 go to a sign-off session (`flow.py:1789`, `:1826`). After it, the wave
     is not terminal while #920 is PLANNED (`flow.py:1834`), so the next pass relaunches #920's Do
     at least once more.

## 3. For the human

- **Nothing for Do to decide.** #920 can be built only after #950 and then #977 each finish a cycle
  and #976 + #977 are folded into a base. Each relaunch until then ends here and costs one max-effort
  builder session (this one ran from 19:58:58 to about 20:03).
- **To stop the relaunches:** stop flow PID 1886470 and restart it without #920 (or once #976 and
  #977 are folded). If the flow is waiting in the sign-off session for #931 and #936 when you read
  this, that is the cheapest moment: no builder is running, and both bundles keep their state in
  their files, so `pdca-pdca signoff 931` and `pdca-pdca signoff 936` can continue them outside this
  flow.
- **Follow-ups worth filing** (carried from the twenty-first and twenty-fourth launches): re-check
  `Depends on` on every pass of a wave, not only when the wave opens (`_runnable`, `flow.py:681`,
  is called once per wave); and don't re-advance a bundle in the same sweep after a Do that left it
  PLANNED with no `patch.diff`.
- **Brief defect for the next plan pass (re-checked):** the quote the brief cites as
  `results/issue_976/SUMMARY.md:133` is at `results/issue_976/iteration-v1/SUMMARY.md:133`
  (`grep -c 'forged set into ANOTHER bundle'`: 1 there; 0 in the top-level `SUMMARY.md`,
  `iteration-v2/SUMMARY.md` and `iteration-v3/SUMMARY.md`).
- **Anchors for whoever builds this later:** on `f4df6fb`, `_do_build_command` is at
  `template/src/pdca_harness/leaves.py:2487` (the brief says `:2480`, on `df948a5`) and
  `_resolved_builder_family` is at `leaves.py:4248` (the brief says `:3618`). `brief.test_files`
  (`template/src/pdca_harness/brief.py:181`) and `drive_claim.held`
  (`template/src/pdca_harness/drive_claim.py:260`) are where the brief says. The folded #976 + #977
  base will move the `leaves.py` lines again.

No `NEEDS-HUMAN external dependency:` line. That marker is for a tool, service or topology Plan did not
list. Plan did register this dependency (`Depends on: 977, 976`), so the marker does not apply
(twenty-first launch, section 3).

## 4. Alternatives ruled out

The same five as the earlier stops (twenty-first launch, section 4; twenty-fourth launch, section 4):

1. Build on `f4df6fb` with stand-ins for #976's pieces: the brief forbids it ("not something Do
   invents"), and #976 rewrites the same function (`leaves.py:2487`).
2. Apply #976's accepted `patch.diff` locally and build on it: #977 has no build, the Ordering note
   says to wait for #977, criterion (f) needs #977's `test_builder_sandbox.py`, and the C4 verify base
   ("the folded #976 + #977 result") does not exist.
3. Build only the two helpers that don't need #976 (next to `brief.test_files`, `brief.py:181`, and
   next to `drive_claim.held`, `drive_claim.py:260`): adjacent work, not the Success criterion, and
   any `patch.diff` makes the bundle read BUILT and sends it through all of Check.
4. A placeholder `patch.diff`, or any file written to make the driver hold this bundle: a write made
   to steer the driver is the kind of write this issue exists to stop.
5. Stop or signal the flow process myself: it belongs to the human and drives #931 and #936.

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. This file is
the only thing this launch writes.

## Appendix — the previous `build-notes.md` (157727 bytes, written 19:58:42), carried unchanged

# Build notes — issue 920, iteration 2: not built (twenty-fourth iteration-2 launch, same stop)

**Result: stopped before building, as the brief says Do must.** No `patch.diff`, no test file, no
edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The bundle
stays PLANNED.

The brief builds on "the folded #976 + #977 result" and says Do "re-checks each on the base before
building, and stops with a build-notes finding if one does not hold … if one is missing, it is a Plan
gap, not something Do invents" (*Citations expected*). Its Ordering note adds "Wait for #977 (human,
2026-11-25)". None of the four #976 interfaces is on the base, and #977 has never been built. I
re-checked all of this myself at this launch (2026-11-25, 19:52:35 to about 20:00), before reading the
earlier analysis. The full reasoning and the options for the human are in the twenty-first launch's
notes, sections 1 to 4 (in the appendix chain below; search for "twenty-first iteration-2 launch").

## 1. Re-checked at this launch

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` ("pdca-integrate: issue_935") and clean. That is this bundle's `stack-base-tip` and
  origin's `pdca-integration/main-r940f92e39f76`.
- **The four #976 interfaces are missing, by name and by meaning.**
  - By name: `git grep -qE 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused' <sha> -- template/src` finds
    nothing on any branch head origin has (`git ls-remote origin 'refs/heads/*'`; every head is
    present locally, so none was skipped). New at this launch: this covers every origin branch, not
    only the ones named for an issue. `git log --all -S'EVIDENCE_OWNERS'` and
    `git log --all -S'PDCA_DO_OUTPUT'` print nothing.
  - By meaning (the brief allows #976 to have used other names):
    `git grep -nE 'OWNER|_owner|planted|_audit_bundle|_scrub|copy_in|copy-in|DO_OUTPUT|pre.launch' HEAD -- template/src/pdca_harness/{state,leaves,driver}.py`
    prints nothing. On the base, `_do_build_command`
    (`template/src/pdca_harness/leaves.py:2487-2582`) records the attempt (`:2495`), calls
    `worktree.ensure` (`:2499`), builds the first prompt (`:2545`), defines `prompt_for` (`:2548`)
    and calls `_invoke_leaf_resilient` (`:2557`) in a `try` whose only handler is `except OSError`
    (`:2565`). It has no listing before launch, no refusal line, no output directory and no
    `BaseException` path. Its caller `do_build` catches `except Exception` (`:2424`).
  - No PR either: `gh pr list --repo eduralph/pdca-harness --state all --limit 15` shows nothing for
    #976, #977 or #920 (the newest is #979, for #935).
- **Tests named in criterion (f).** `template/tests/` has `test_check_resume.py`,
  `test_gate_logs.py` and `test_cycle_evidence.py`. It has no `test_evidence_provenance.py` (#976)
  and no `test_builder_sandbox.py` (#977).
- **This builder's environment** has only `PDCA_WORKTREE` and `PDCA_FLOW_INHIBITED`: no
  `PDCA_DO_OUTPUT` (#976's copy-in directory) and no `PDCA_VERIFY_BASE`.
- **The prerequisites, as the driver reports them** (`pdca-pdca status`, 19:56:19):

  | Bundle | Status line | What it means |
  |---|---|---|
  | #976 | `COMPLETE [unpublished] [oversized]` | Accepted: §9 reads `Outcome: merged-wider` (`results/issue_976/SUMMARY.md:173`), which is the outcome `--accept` records (instance `src/pdca_harness/signoff.py:22`, `state.py:179`). Never published, so its patch is only in `results/issue_976/patch.diff` and on no ref. |
  | #977 | `PLANNED [blocked-by: 950] [oversized]` | Never built: `brief.md`, `plan-advisory-*` and `split-lineage.json` only (last write 2026-11-24 02:17). |
  | #950 | `PLANNED` | `brief.md` only (2026-11-12). Never launched. |
  | #920 | `PLANNED [blocked-by: 977] [oversized]` | This bundle. The driver's own status knows it is blocked. |

- **Nothing on #920's path changed since the previous stop (19:25:09).**
  `find results -newer results/issue_920/build-notes.md -type f` lists only #931's and #936's Check
  files (gate logs 19:25:38 to 19:30:51, reviews and advisories 19:32:39 to 19:52:30, #931's
  `SUMMARY.md` at 19:52:35.434) and this bundle's driver-written `loop-telemetry.json` and
  `build.memory.jsonl`. Nothing under #976, #977 or #950. This bundle's `brief.md` is unchanged since
  03:25:28.

## 2. New at this launch

1. **Launch count.** `loop-telemetry.json` has 25 entries: one `n: 1` and twenty-four `n: 2`.
2. **What triggered it.** The flow wrote this launch to `loop-telemetry.json` at 19:52:35.441, 6 ms
   after #931's `SUMMARY.md` (19:52:35.434). This session (PID 3142577, started 19:52:35) is a child
   of flow PID 1886470 (`pdca-pdca flow 854 855 864 897 898`, started 2026-11-09 03:55:49), the same
   parent as the earlier launches. It is that flow's only child process right now
   (`ps --ppid 1886470`).
3. **Why the count passed the 20-pass budget** (the question the twenty-second launch left open).
   The flow relaunches this Do once per sweep *round*, not once per pass. With `lanes = 2`
   (`pdca.toml:44`), `_build_all` runs the pooled sweep (instance `flow.py:540-543`). Each round
   advances every bundle that is still running, and a PLANNED bundle counts as running (`_running`,
   `flow.py:520-523`). Rounds repeat as long as any bundle moved in the last one
   (`flow.py:572-577`). So one pass has a round for each Do, Check or assemble beat of the other
   bundles, and #920's Do runs in every one of them. `[driver].max_passes = 20` (`pdca.toml:52`)
   caps passes, not rounds. #976's sign-off already lists this mechanism as a finding
   (`results/issue_976/SUMMARY.md:160`: "a refused PLANNED bundle gets Do again as soon as any other
   bundle in the wave made progress").
4. **What to expect next.** At 19:56:19, #931 is AWAITING_SIGNOFF and #936 is CHECKED. If #936's
   next beat moves it, that round counts as progress, and the next round launches #920's Do again.
   When a round moves nothing, the sweep ends and the flow offers the sign-off session for #931 and
   #936 (`flow.py:1789-1833`). Every later pass of this wave starts with a sweep, so each relaunches
   #920 at least once. The wave ends only when a full pass moves nothing and nothing waits for
   sign-off (`flow.py:1801-1805`), or when its pass budget runs out (`flow.py:1841-1843`). The "every
   bundle terminal" exit (`flow.py:1834-1835`) cannot fire while #920 stays PLANNED.

## 3. For the human

- **Nothing for Do to decide.** #920 can be built only after #950 and then #977 each finish a cycle
  and #976 + #977 are folded into a base. #976 is accepted but not yet published or folded. Until
  then every relaunch ends here. Each one costs a max-effort builder session of about 4 to 6 minutes
  (18:19:20 to 18:25:14, 18:25:27 to 18:29:19, 19:21:03 to 19:25:09).
- **To stop the relaunches:** stop flow PID 1886470, then restart it without #920 (or once #976 and
  #977 are folded). At 19:56 this was a cheap moment: only this builder ran under the flow, #931 was
  waiting for sign-off and #936 was CHECKED. Both keep their state in their bundle files, so
  `pdca-pdca run 936` and `pdca-pdca signoff 931` (with your decision) can continue them outside
  this flow.
- **Follow-ups worth filing** (carried, with the code site sharpened):
  1. Re-check `Depends on` on every pass of a wave, not only when it opens. `_runnable` is called
     once per wave (instance `flow.py:2164`), and `_build_all` assumes a wave has no in-wave
     dependency (`flow.py:533-535`). A re-plan inside the wave added `Depends on: 977, 976` to #920
     after the wave opened.
  2. Don't re-advance a bundle in the same sweep after a Do that left it PLANNED with no
     `patch.diff` (`_beat_sweep_serial` / `_beat_sweep_pooled`, `flow.py:546-577`). That caps such a
     bundle at one Do per pass instead of one per round. Launches 17 to 24 all started with no input
     of #920 changed.
- **Brief defect for the next plan pass (re-checked):** the brief cites
  `results/issue_976/SUMMARY.md:133` for the #976 sign-off quote. The sentence is at
  `results/issue_976/iteration-v1/SUMMARY.md:133` (`grep -c 'forged set into ANOTHER bundle'`: 1
  there; 0 in the top-level `SUMMARY.md`, `iteration-v2/SUMMARY.md` and `iteration-v3/SUMMARY.md`).

No `NEEDS-HUMAN external dependency:` line. That marker is for a tool, service or topology Plan did not
list. Plan did register this dependency (`Depends on: 977, 976`), and the driver reads the marker only
for a BUILT bundle (twenty-first launch, section 3), so it would not stop the relaunches either.

## 4. Alternatives ruled out

The same five as the earlier stops (twenty-first launch, section 4), weighed again now that #976 is
accepted:

1. Build on `f4df6fb` with stand-ins for #976's pieces: the brief forbids it ("not something Do
   invents"), and #976 rewrites the same function (`leaves.py:2487`).
2. Apply #976's accepted `patch.diff` locally and build on it. #976's acceptance does not change this:
   the human's Ordering note says to wait for #977, #977 has no build and touches the same Do launch
   code in `leaves.py` (brief, *Ordering note*), criterion (f) needs #977's
   `test_builder_sandbox.py`, and the C4 verify base ("the folded #976 + #977 result") does not exist.
3. Build only the two helpers that don't need #976 (next to `brief.test_files`,
   `template/src/pdca_harness/brief.py:181`, and next to `drive_claim.held`,
   `template/src/pdca_harness/drive_claim.py:260`): adjacent work, not the Success criterion, and any
   `patch.diff` makes the bundle read BUILT and sends it through all of Check.
4. A placeholder `patch.diff`, or any file written to make the driver hold this bundle: a write made to
   steer the driver is the kind of write this issue exists to stop.
5. Stop or signal the flow process myself: it belongs to the human and drives #931 and #936.

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. This file is
the only thing this launch writes.

## Appendix — the previous `build-notes.md` (147198 bytes, written 19:25:09), carried unchanged

# Build notes — issue 920, iteration 2: not built (twenty-third iteration-2 launch, same stop)

**Result: stopped before building, as the brief says Do must.** No `patch.diff`, no test file, no
edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The bundle
stays PLANNED.

The brief builds on "the folded #976 + #977 result" and says Do "re-checks each on the base before
building, and stops with a build-notes finding if one does not hold … if one is missing, it is a Plan
gap, not something Do invents" (*Citations expected*). None of the four #976 interfaces is on the
base, and #977 has never been built. I reached that stop on my own at this launch (2026-11-25, from
19:21:03), with the checks in section 1, before I opened the previous notes. The full reasoning, the
trace of why the flow keeps relaunching this Do, and the options for the human are in the
twenty-first launch's notes (nested in the appendix, its sections 1 to 4).

## 1. Re-checked at this launch

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb` and clean. That is this bundle's `stack-base-tip` and origin's
  `pdca-integration/main-r940f92e39f76` (`git ls-remote origin`). Origin still has the same three
  integration tips (`2d18208`, `3abc3af`, `f4df6fb`) and no ref named for 976, 977, 950 or 920.
- **All four #976 interfaces are still missing.**
  `git grep -lE 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused' <ref> -- template/src` prints nothing for
  every local branch and remote-tracking ref, for `2d18208`, for `3abc3af` and for origin `main`
  (`df948a5`). `git log --all -S'EVIDENCE_OWNERS'` and `git log --all -S'PDCA_DO_OUTPUT'` print
  nothing. On the base, `_do_build_command` (`template/src/pdca_harness/leaves.py:2487`) defines
  `prompt_for` (`:2548`) and calls `_invoke_leaf_resilient` (`:2557`) in a `try` whose only handler is
  `except OSError` (`:2565`). Lines 2487-2580 have no `finally`, no pre-launch listing and no refusal
  line, and the word `BaseException` appears nowhere in `leaves.py`. Its caller `do_build` (`:2394`)
  catches `except Exception` (`:2424`).
- **Tests named in criterion (f).** `template/tests/` has `test_check_resume.py`, `test_gate_logs.py`
  and `test_cycle_evidence.py`. It has no `test_evidence_provenance.py` (#976) and no
  `test_builder_sandbox.py` (#977), on `HEAD`, `2d18208`, `3abc3af` or `df948a5`.
- **This builder's environment** has only `PDCA_WORKTREE` and `PDCA_FLOW_INHIBITED`: no
  `PDCA_DO_OUTPUT` (#976's copy-in directory) and no `PDCA_VERIFY_BASE`.
- **Prerequisite bundles unchanged.** Newest file in #976: `SUMMARY.md`, 2026-11-25 15:56. In #977:
  `plan-advisory-benefit.json`, 2026-11-24 02:17; it still holds only `brief.md`, `plan-advisory-*`
  and `split-lineage.json`, so it was never built. In #950: `brief.md`, 2026-11-12.
- **This brief** is unchanged since 03:25:28.
- **The two helper sites the brief names are where it says:** `brief.test_files` at
  `template/src/pdca_harness/brief.py:181`, `drive_claim.held` at
  `template/src/pdca_harness/drive_claim.py:260`. Neither helps without #976 (section 4).

## 2. New at this launch

1. **Launch count.** `loop-telemetry.json` now has 24 entries: one `n: 1` and twenty-three `n: 2`.
2. **What happened between the previous stop and this launch.** The previous notes were written at
   18:29:19. Since then (`find results -newer results/issue_920/build-notes.md`): #936's Do ran
   (`sizing.json` at 18:29:52, `patch.diff` at 19:09:05, `build.memory.jsonl` at 19:20:53), and #931
   got a `patch.diff` (18:39:11) and started its Check gates (`gate-logs/C4-verify.log` at 19:21:18).
   This launch was recorded in `loop-telemetry.json` at 19:21:02.9, nine seconds after #936's builder
   ended. Apart from the two files the driver writes at launch (`loop-telemetry.json`,
   `build.memory.jsonl`), no file of #920 changed, and nothing under #976, #977 or #950 changed.
3. **The loop will keep going.** #931 and #936 are still changing state, so the "a full pass made no
   progress" exit traced in the twenty-first launch's notes (section 2) will not fire yet.
4. **Same parent.** This session (`claude -p --agent builder`, PID 1944326, started 19:21:03) is a
   child of flow PID 1886470 (`pdca-pdca flow 854 855 864 897 898`, started 2026-11-09 03:55:49).

## 3. For the human

Unchanged from the earlier notes:

- #920 can be built only after #950 and then #977 each finish a cycle, and #976 + #977 are folded into
  the base this bundle builds on. Until then every relaunch ends here. Each one costs a max-effort
  builder session; the previous two took about 6 minutes (18:19:20 to 18:25:14) and 4 minutes
  (18:25:27 to 18:29:19).
- To stop paying for relaunches: stop flow PID 1886470 and restart it without #920, or restart it once
  #976 and #977 are folded. Stopping it also stops #931 (now in Check) and #936 (just built), which it
  is driving.
- Follow-ups worth filing (carried from the twenty-first launch, section 3): re-check `Depends on` on
  every pass of a wave, not only when the wave opens; and don't relaunch a Do that ended with no
  `patch.diff` unless its inputs changed. Launches 17 to 23 all started with no input of #920 changed.
- **Brief defect for the next plan pass (re-checked):** the brief cites
  `results/issue_976/SUMMARY.md:133` for the #976 sign-off quote. The sentence is at
  `results/issue_976/iteration-v1/SUMMARY.md:133` (`grep -c 'forged set into ANOTHER bundle'`: 1
  there; 0 in the top-level `SUMMARY.md`, `iteration-v2/SUMMARY.md` and `iteration-v3/SUMMARY.md`).

No `NEEDS-HUMAN external dependency:` line. That marker is for a tool, service or topology Plan did not
list. Plan did register this dependency (`Depends on: 977, 976`), and the marker would not stop the
relaunches anyway (twenty-first launch, section 3).

## 4. Alternatives ruled out

The same five as the earlier stops (twenty-first launch, section 4):

1. Build on `f4df6fb` with stand-ins for #976's pieces: the brief forbids it ("not something Do
   invents"), and #976 rewrites the same function (`leaves.py:2487`).
2. Apply #976's `patch.diff` locally and build on it: #977 is still unbuilt, the Ordering note says to
   wait for #977, and criterion (f) needs #977's `test_builder_sandbox.py`.
3. Build only the two helpers in `brief.py` and `drive_claim.py`: adjacent work, not the Success
   criterion, and any `patch.diff` makes the bundle read BUILT and sends it through all of Check.
4. A placeholder `patch.diff`, or any file written to make the driver hold this bundle: a write made to
   steer the driver is the kind of write this issue exists to stop.
5. Stop or signal the flow process myself: it belongs to the human and drives other bundles.

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so the target's formatter and commit hooks have nothing to check. This file is
the only thing this launch writes.

## Appendix — the previous `build-notes.md` (139787 bytes, written 18:29:19), carried unchanged

# Build notes — issue 920, iteration 2: not built (twenty-second iteration-2 launch, same stop)

**Result: stopped before building, as the brief says Do must.** No `patch.diff`, no test file, no
edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The bundle
stays PLANNED.

The full reasons, the trace of why the flow keeps relaunching this Do, and the options for the human
are in the previous launch's notes (appendix, sections 1 to 4). I re-checked each fact below myself at
this launch (2026-11-25, 18:25:27 to 18:29). All still hold, and nothing on #920's path changed.

## 1. Re-checked at this launch

- **Base.** `$PDCA_WORKTREE` (`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`) is detached at
  `f4df6fb`. That is this bundle's `stack-base-tip` and origin's
  `pdca-integration/main-r940f92e39f76` (`git ls-remote origin`).
- **All four #976 interfaces are still missing.**
  `git grep -lE 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused' <ref> -- template/src` prints nothing on
  `HEAD`, `origin/main`, `2d18208`, `3abc3af`, or any local or remote-tracking branch.
  `git ls-remote origin` has no ref named for 976, 977, 950 or 920.
- **New check: no uncommitted copy either.** Refs don't show uncommitted work, so I also ran a plain
  `grep -r` for the same names over the working trees of the other local checkouts
  (`pdca-harness` @ `7e0bb97`, `pdca-harness.pdca-wt` @ `3abc3af`, `pdca-harness.pdca-wt-l0` and
  `pdca-harness.pdca-wt-l1` @ `8268424`). Nothing. None of them has
  `template/tests/test_builder_sandbox.py` or `template/tests/test_evidence_provenance.py`. Only
  this instance has `results/issue_976` and `results/issue_977` (`ls -d
  /home/eddie/pdca/*/results/issue_97[67]`).
- **Tests named in criterion (f).** `git ls-tree HEAD template/tests/` has `test_check_resume.py`,
  `test_gate_logs.py` and `test_cycle_evidence.py`, but no `test_evidence_provenance.py` (#976) and
  no `test_builder_sandbox.py` (#977).
- **This builder's environment** has only `PDCA_WORKTREE` and `PDCA_FLOW_INHIBITED`: no
  `PDCA_DO_OUTPUT` (#976's copy-in directory) and no `PDCA_VERIFY_BASE`.
- **Prerequisite bundles unchanged.** #977 still holds only `brief.md`, `plan-advisory-*` and
  `split-lineage.json` (last write 2026-11-24 02:17:42): never built. #950 holds only `brief.md`
  (2026-11-12). #976's last write is `SUMMARY.md` at 15:56:30. `find results -newer
  results/issue_920/build-notes.md -type f` lists only this bundle's driver-written
  `loop-telemetry.json` and `build.memory.jsonl`, and files of #931 and #936.
- **This brief** is unchanged since 03:25.

## 2. New at this launch

1. **The relaunch is now immediate.** The previous launch wrote its notes at 18:25:14.6. The flow
   wrote #936's `brief.md` and `deferred-findings.json` at 18:25:26.945, recorded this launch in
   `loop-telemetry.json` at 18:25:26.969, and started this session at 18:25:27: 13 seconds after
   the previous stop, not the hour-long gap before it. At 18:26:00 it also started #931's Do
   (`sizing.json`, `loop-telemetry.json`, `rubric-snapshot.md`). The wave's other bundles are still
   changing state, so its "a full pass made no progress" exit (instance `flow.py:1801-1805`) will
   not fire while they do. (File times; the order fits the trace in the appendix, section 2.)
2. **The pass budget has not ended the loop.** `[driver].max_passes = 20` (`pdca.toml:52`), and the
   flow process has no `PDCA_MAX_PASSES` in its environment (`/proc/1886470/environ`).
   `loop-telemetry.json` now has 23 entries: one `n: 1` and twenty-two `n: 2`. Twenty-two
   iteration-2 launches is more than one wave's 20-pass allowance, so either the launches span more
   than one wave or one pass can launch this Do more than once. I can't tell which from here: I
   can't see the flow's terminal output.
3. **Same parent.** This session (`claude -p --agent builder`, PID 1934895, started 18:25:27) is a
   child of flow PID 1886470 (`pdca-pdca flow 854 855 864 897 898`, started 2026-11-09 03:55:49).
4. **No in-band way to park this bundle.** Re-checked in the instance's own code
   (`/home/eddie/pdca/pdca-pdca-0.59/src/pdca_harness/`): the `NEEDS-HUMAN external dependency:`
   line is read only for a BUILT bundle (`driver.py:76-102`); a bundle with no `patch.diff` goes
   back to the builder (`driver.py:69-75`). The CLI has no command that parks one bundle
   (subcommands at `cli.py:156-417`: init-issue, run, flow, size, split, status, waves, queue,
   gates, registry-check, contribcheck, revalidate, try, drift, act, triage, cleanup, sweep,
   signoff, publish, record, doctor, revert).

## 3. For the human

Unchanged from the previous notes (appendix, section 3):

- #920 can be built only after #950 and then #977 each finish a cycle and #976 + #977 are folded
  into the base this bundle builds on. Until then every relaunch ends here.
- To stop paying for relaunches: stop flow PID 1886470 and restart it without #920, or restart it
  once #976 and #977 are folded. Stopping it also stops #931 and #936, which it is driving right now
  (#931's builder started at 18:26:00).
- Follow-ups worth filing: re-check `Depends on` on every pass of a wave, not only when the wave
  opens (`_runnable` is called at instance `flow.py:2164`; `_build_all` assumes "there is no in-wave
  dependency to gate on", `flow.py:533-535`). And don't relaunch a Do that ended with no
  `patch.diff` unless its inputs changed.
- **Brief defect for the next plan pass (re-checked):** the brief cites
  `results/issue_976/SUMMARY.md:133` for the #976 sign-off quote. The quote is at
  `results/issue_976/iteration-v1/SUMMARY.md:133` (`grep -c 'forged set into ANOTHER bundle'`: 1
  there; 0 in the top-level `SUMMARY.md`, `iteration-v2/SUMMARY.md` and `iteration-v3/SUMMARY.md`).

No `NEEDS-HUMAN external dependency:` line, for the reason the appendix gives (section 3): Plan
registered this dependency (`Depends on: 977, 976`), and the line would not stop the relaunches
(point 4 above).

## 4. Alternatives ruled out

The same five as the earlier stops (appendix, section 4): stand-ins for #976's pieces (the brief
forbids it); building on #976's patch alone (#977 is unbuilt and criterion (f) needs its test);
building only the two helpers in `brief.py` and `drive_claim.py` (adjacent work, not the Success
criterion); a placeholder `patch.diff` or any other file written to steer the driver (the kind of
write this issue exists to stop); and stopping or signalling the flow myself (it is the human's and
drives other bundles).

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits, so there is nothing for the target's formatter or commit hooks to check.
This file is the only thing this launch writes.

## Appendix — the previous `build-notes.md` (132593 bytes, written 18:25:14), carried unchanged

# Build notes — issue 920, iteration 2: not built (twenty-first iteration-2 launch, same stop)

**Result: stopped before building, as the brief says Do must.** No `patch.diff`, no test file, no
edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The bundle
stays PLANNED.

I re-checked every fact below at this launch (2026-11-25, 18:19 to 18:25). I read the top section
of the previous launch's notes (written 17:14:06) and then checked each point again myself. Those
notes follow unchanged in the appendix, because the bundle is not tracked in git and this file is the
only record of the earlier stops.

**New at this launch:** why the flow keeps relaunching this Do, traced to lines in the instance's
`flow.py` (section 2), and a sharper follow-up issue built on it (section 3).

## 1. Why this Do stopped

The brief requires the stop. *Citations expected*: Do "re-checks each on the base before building,
and stops with a build-notes finding if one does not hold … if one is missing, it is a Plan gap, not
something Do invents." *Ordering note*: "Wait for #977 (human, 2026-11-25)". The Success criterion
and the C4 verify base are both "the folded #976 + #977 result", and that base does not exist.

- **Base.** `$PDCA_WORKTREE` (`pdca-harness-0.59.pdca-wt-l0`) is detached at `f4df6fb`
  ("pdca-integrate: issue_935"). That is this bundle's `stack-base-tip` and the tip of
  `pdca-integration/main-r940f92e39f76` on origin (`git ls-remote`). Origin `main` is `df948a5`,
  which is not an ancestor of `f4df6fb` (`git merge-base --is-ancestor` fails).
- **All four #976 interfaces are missing.**
  `git grep -nE 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused' <ref> -- template/src` prints nothing on
  `HEAD`, on `origin/main`, on every local and remote-tracking branch, and on the two other
  integration tips origin has (`2d18208` = `pdca-integration/main-r547f8028520f`, `3abc3af` =
  `pdca-integration/main-r779a4b382b38`; both objects are local). `git ls-remote origin` lists no
  ref named for 976, 977, 950 or 920. This builder's own environment has no `PDCA_DO_OUTPUT` either
  (only `PDCA_WORKTREE` and `PDCA_FLOW_INHIBITED`), so the driver that launched it has no copy-in
  directory. Interface 4 (a pre-launch listing) is absent too: on the base, `_do_build_command`
  (`template/src/pdca_harness/leaves.py:2487`) records the attempt (`:2495`), calls
  `worktree.ensure` (`:2499`), builds the first prompt (`:2545`), defines `prompt_for` (`:2548`)
  and calls `_invoke_leaf_resilient` (`:2557`) in a `try` whose only handler is `except OSError`
  (`:2565`). No listing, no `finally`, no refusal line, no output directory. Its caller `do_build`
  (`:2394`) catches `except Exception` (`:2424`), not `BaseException`.
- **#977 is missing, and so are two of the five tests criterion (f) names.**
  `git ls-tree HEAD template/tests/` has `test_check_resume.py`, `test_gate_logs.py` and
  `test_cycle_evidence.py`, but no `test_evidence_provenance.py` (#976) and no
  `test_builder_sandbox.py` (#977).
- **Prerequisite bundles** (directory listings, read-only):

  | Bundle | What is there |
  |---|---|
  | #976 | A full cycle. §9 reads `Outcome: merged-wider` (`results/issue_976/SUMMARY.md:171-175`), but its patch is on no ref (above) |
  | #977 | `brief.md`, `plan-advisory-*`, `split-lineage.json` only: never built |
  | #950 | `brief.md` only |

- **Nothing on #920's path changed since the previous stop.**
  `find results -newer results/issue_920/build-notes.md -type f` lists files of #931 and #936 and
  this bundle's own `loop-telemetry.json` and `build.memory.jsonl` (both driver-written at this
  launch). Nothing under #976, #977 or #950. This bundle's `brief.md` is unchanged since 03:25:28.

## 2. Why the flow keeps relaunching this Do (new)

This session's parent process is flow PID 1886470 (`pdca-pdca flow 854 855 864 897 898`, started
2026-11-09 03:55:49), read from the `ps` parent chain. The code it runs is the code on disk:
`/home/eddie/pdca/pdca-pdca-0.59/src/pdca_harness/` was last changed 2026-11-02 12:49,
`git status --short src` there is clean, and `git log --since='2026-11-09 03:55'` on `flow.py`,
`driver.py` and `leaves.py` prints nothing. The `flow.py` lines below are in that directory.

1. The flow checks `Depends on` once, when a wave opens: `_runnable` (`flow.py:681`) is called at
   `flow.py:2164`. Run today, it would skip #920: #977 is not COMPLETE (`flow.py:731-733`), which
   prints "skipped — prerequisite(s) not ready" (`flow.py:762-764`).
2. #920 entered its wave under its old brief, `Depends on: 919`
   (`results/issue_920/iteration-v1/brief.md:41`; I read that one field for this diagnosis, not for
   the build). The iterate-plan re-plan then wrote the current `Depends on: 977, 976` while the wave
   was still running.
3. Inside a wave, nothing re-checks it. `_build_all`'s docstring says "there is no in-wave
   dependency to gate on" (`flow.py:533-535`). `_running` treats PLANNED as still running
   (`flow.py:520-523`). `_drive_wave` starts another pass while other bundles in the wave still
   wait for sign-off or iterate (`flow.py:1774-1806`), and because #920 stays PLANNED, the
   "every bundle terminal" exit (`flow.py:1834-1835`) can never fire while #920 is in the wave.
4. So each new pass relaunches #920's Do. At this launch, sign-off results were applied to #931 and
   #936 at 18:19:20.731 to .765 (#931 `iteration-v5/SUMMARY.md`, `brief.md`,
   `deferred-findings.json`; #936 `SUMMARY.md`), and this launch's attempt was written to
   `loop-telemetry.json` at 18:19:20.758. The hour since the previous stop (17:14:06) was that
   sign-off. (Read from file times; the timing fits the path above.)
5. The loop ends on its own only when the wave's other bundles stop changing state
   ("a full pass made no progress", `flow.py:1801-1805`) or the wave's pass budget runs out
   (`flow.py:1841-1843`).

`loop-telemetry.json` now has 22 entries: one `n: 1` and twenty-one `n: 2`.

## 3. For the human

Do has nothing to decide here. #920 can be built only after #950 and then #977 each finish a full
cycle and #976 + #977 are folded into the base this bundle builds on. Until then every relaunch ends
here.

Your choices (I did not touch the flow):

- Stop flow PID 1886470 and restart it without #920, or restart it once #976 and #977 are folded.
  This also stops the other bundles it drives (#931 and #936 moved at 18:19:20).
- Or let it run: one max-effort builder session per pass, until #931 and #936 stop changing state or
  the wave's pass budget runs out (section 2, point 5).

Follow-up issues worth filing:

1. **(Sharper than before.)** Re-check `Depends on` on every pass of a wave, not only when the wave
   opens. A re-plan inside a wave can add a prerequisite that `_runnable` (`flow.py:2164`) never
   sees, because `_build_all` assumes a wave has no in-wave dependency (`flow.py:533-535`). One way:
   run the `_runnable` check over the wave at the top of each `_drive_wave` pass (`flow.py:1774`),
   so a bundle whose new prerequisite is not ready drops out with the existing "skipped —
   prerequisite(s) not ready" line (`flow.py:762-764`).
2. (Carried.) Do not relaunch a Do that ended with no `patch.diff` unless its inputs changed.
   Launches 17 to 21 all started with no input of #920 changed.

**Brief defect for the next plan pass (still open, re-checked):** the brief cites
`results/issue_976/SUMMARY.md:133` for the #976 sign-off text that assigns sibling bundles to this
issue. The quoted sentence is at `results/issue_976/iteration-v1/SUMMARY.md:133`
(`grep -c 'forged set into ANOTHER bundle'`: 1 there; 0 in the top-level `SUMMARY.md`,
`iteration-v2/SUMMARY.md` and `iteration-v3/SUMMARY.md`).

**Why there is no `NEEDS-HUMAN external dependency:` line.** That marker is for a dependency Plan did
not register (a tool, a service, a topology). Plan registered this one (`Depends on: 977, 976`), and
the brief lists `External dependencies: none`. The marker would not stop the relaunches either: the
driver reads it only for a BUILT bundle, and only with the opt-in `[driver].dependency_halt`
(`template/src/pdca_harness/driver.py:76-85`). A bundle with no `patch.diff` stays PLANNED and goes
back to the builder (`driver.py:69-75`).

## 4. Alternatives ruled out

The same five as the earlier stops (full reasons in the appendix):

1. Build on `f4df6fb` with stand-ins for #976's pieces: the brief forbids it ("not something Do
   invents"), and #976 rewrites the same function (`leaves.py:2487`).
2. Apply #976's accepted `patch.diff` locally and build on it: #977 still has no build, the Ordering
   note says to wait for #977, and criterion (f) needs #977's `test_builder_sandbox.py`.
3. Build only the two helpers that do not need #976 (next to `brief.test_files`,
   `template/src/pdca_harness/brief.py:181`, and next to `drive_claim.held`,
   `template/src/pdca_harness/drive_claim.py:260`): adjacent work, not the Success criterion, and any
   `patch.diff` makes the bundle read BUILT and sends it through all of Check.
4. A placeholder `patch.diff`, or any file written to make the driver hold this bundle: a write made
   to steer the driver is the kind of write this issue exists to stop. This also rules out using a
   bundle write to break the relaunch loop in section 2.
5. Stop or signal the flow process myself: it belongs to the human and drives other bundles.

## 5. Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## 6. Commit-ready

No target-source edits (`git status --short` in `$PDCA_WORKTREE` prints nothing at `f4df6fb`), so
there is nothing for the target's formatter or commit hooks to check. This file is the only thing this
launch writes.

## Appendix — the previous `build-notes.md` (122450 bytes, written 17:14:06), carried unchanged

# Build notes — issue 920, iteration 2: not built (twentieth iteration-2 launch, same stop)

**Result: stopped before building, as the brief says Do must.** No `patch.diff`, no test file, no
edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The bundle
stays PLANNED.

Every fact below was re-checked at this launch (2026-11-25, 17:12 to 17:15). I read the top section
of the previous launch's notes (written 17:10:59) and then checked each point again myself. Those
notes follow unchanged in the appendix, because the bundle is not tracked in git and this file is the
only record of the earlier stops.

## Why this Do stopped

The brief requires the stop. *Citations expected*: Do "re-checks each on the base before building,
and stops with a build-notes finding if one does not hold … if one is missing, it is a Plan gap, not
something Do invents." *Ordering note*: "Wait for #977 (human, 2026-11-25)". The Success criterion
and the C4 verify base are both "the folded #976 + #977 result", and that base does not exist.

- **Base.** `$PDCA_WORKTREE` (`pdca-harness-0.59.pdca-wt-l0`) is detached at `f4df6fb`
  ("pdca-integrate: issue_935"). That is this bundle's `stack-base-tip` and the tip of
  `pdca-integration/main-r940f92e39f76` on origin (`git ls-remote`). Origin `main` is `df948a5`.
  `git ls-remote origin` lists no ref whose name contains 976, 977, 950 or 920.
- **All four #976 interfaces are missing**, on `HEAD` and on `origin/main`.
  `git grep -nE 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused' <ref> -- template/src` prints nothing
  for either ref (interfaces 1-3). Interface 4 (a pre-launch listing) is absent too.
  `_do_build_command` (`template/src/pdca_harness/leaves.py:2487`) records the attempt (`:2495`),
  calls `worktree.ensure` (`:2499`), builds the first prompt (`:2545`), defines `prompt_for`
  (`:2548`) and calls `_invoke_leaf_resilient` (`:2557`) in a `try` whose only handler is
  `except OSError` (`:2565`). There is no listing, no `finally`, no refusal line and no output
  directory. Its caller `do_build` catches `except Exception` (`:2424`), not `BaseException`.
- **#977 is missing, and so are two of the five tests criterion (f) names.**
  `git ls-tree HEAD template/tests/` has `test_check_resume.py`, `test_gate_logs.py` and
  `test_cycle_evidence.py`, but no `test_evidence_provenance.py` (#976) and no
  `test_builder_sandbox.py` (#977).
- **Prerequisite states**, from `pdca-pdca status` at 17:13 (read-only):

  | Bundle | status line |
  |---|---|
  | #976 | `COMPLETE [unpublished] [oversized]`: accepted, but its patch is on no branch |
  | #977 | `PLANNED [blocked-by: 950] [oversized]`: plan files only, no build |
  | #950 | `PLANNED`: `brief.md` only |
  | #920 | `PLANNED [blocked-by: 977] [oversized]` |
  | #909 | `PLANNED [blocked-by: 920] [oversized]` |

## What changed since the previous stop (17:10:59)

- **Nothing on #920's path.** `find results -newer results/issue_920/build-notes.md -type f` lists
  only `results/issue_936/SUMMARY.md` and this bundle's own `loop-telemetry.json` and
  `build.memory.jsonl`. Nothing under #976, #977 or #950.
- **The relaunch came about 10 seconds after the previous stop.** The previous notes were written at
  17:10:59.76, #936's `SUMMARY.md` at 17:11:09.18, and this launch's `loop-telemetry.json` entry at
  17:11:09.19, 12 ms later. Same pattern as the previous launch: a lane frees up and picks #920 again
  with no input changed. Read from file times only.
- **Same flow process:** PID 1886470, `pdca-pdca flow 854 855 864 897 898`, started
  2026-11-09 03:55:49 (`ps`).
- **Launch count.** `loop-telemetry.json` has 21 entries: one `n: 1` and twenty `n: 2`.

## For the human

Do has nothing to decide here. #920 can be built only after #950 and then #977 each finish a full
cycle and #976 + #977 are folded into the base. Until then every relaunch ends here, and flow PID
1886470 keeps relaunching it, about 10 seconds after each stop.

Your choices (I did not touch the flow):

- Stop flow PID 1886470 and restart it without #920, or restart it once #976 and #977 are folded.
  This also stops the other bundles it drives (#936 wrote its `SUMMARY.md` at 17:11:09).
- Or let it run and pay one max-effort builder session per relaunch (twenty so far in iteration 2).

Follow-up issues worth filing (carried from the earlier stops; I did not re-diagnose them):

1. Check `Depends on` right before Do launches, and hold a bundle unless every prerequisite is
   COMPLETE **and** on its base. `pdca-pdca status` already prints `[blocked-by: 977]` for #920, yet
   the flow launches it.
2. Do not relaunch a Do that ended with no `patch.diff` unless its inputs changed. Launches 17 to 20
   all started with no input changed.

**Brief defect for the next plan pass (still open, re-checked):** the brief cites
`results/issue_976/SUMMARY.md:133` for the #976 sign-off text that assigns sibling bundles to this
issue. The quoted sentence is in `results/issue_976/iteration-v1/SUMMARY.md` (`grep -c 'forged set
into ANOTHER bundle'`: 1 there, 0 in the top-level `SUMMARY.md`).

**Why there is no `NEEDS-HUMAN external dependency:` line.** That marker is for a dependency Plan did
not register (a tool, a service, a topology). Plan registered this one (`Depends on: 977, 976`), and
the brief lists `External dependencies: none`. The marker would not stop the relaunches either: the
driver reads it only in its BUILT branch (`template/src/pdca_harness/driver.py:76`,
`dependency_halt.adjudicate` at `:85`), and a bundle with no `patch.diff` stays PLANNED.

## Alternatives ruled out

The same five as the earlier stops (full reasons in the appendix):

1. Build on `f4df6fb` with stand-ins for #976's pieces: the brief forbids it ("not something Do
   invents"), and #976 rewrites the same function (`leaves.py:2487`).
2. Apply #976's accepted `patch.diff` locally and build on it: #977 still has no build, the Ordering
   note says to wait for #977, and criterion (f) needs #977's `test_builder_sandbox.py`.
3. Build only the two helpers that do not need #976 (next to `brief.test_files`,
   `template/src/pdca_harness/brief.py:181`, and next to `drive_claim.held`,
   `template/src/pdca_harness/drive_claim.py:260`): adjacent work, not the Success criterion, and any
   `patch.diff` makes the bundle read BUILT and sends it through all of Check.
4. A placeholder `patch.diff`, or any file written to make the driver hold this bundle: a write made
   to steer the driver is the kind of write this issue exists to stop.
5. Stop or signal the flow process myself: it belongs to the human and drives other bundles.

## Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## Commit-ready

No target-source edits (`git status --short` in `$PDCA_WORKTREE` prints nothing at `f4df6fb`), so
there is nothing for the target's formatter or commit hooks to check. This file is the only thing this
launch writes.

## Appendix — the previous `build-notes.md` (115097 bytes, written 17:10:59), carried unchanged

# Build notes — issue 920, iteration 2: not built (nineteenth iteration-2 launch, same stop)

**Result: stopped before building, as the brief says Do must.** No `patch.diff`, no test file, no
edits in `$PDCA_WORKTREE` (`git status --short` there prints nothing; HEAD is `f4df6fb`). The bundle
stays PLANNED: a fresh `pdca-pdca status` at 17:07 printed `PLANNED issue_920 [blocked-by: 977]
[oversized]`.

Every fact below was re-checked at this launch (2026-11-25, 17:05:35 to 17:10:29). I read the top
section of the previous launch's notes (written 16:34:21) to see what it had found, then checked each
point again myself. Those notes follow unchanged in the appendix, so the record of the earlier stops is
kept: the bundle is not tracked in git (`git status --short results/issue_920` in the instance prints
`?? results/issue_920/`), so this file is the only copy.

## Why this Do stopped

The brief makes the stop mandatory. *Citations expected*: Do "re-checks each on the base before
building, and stops with a build-notes finding if one does not hold … if one is missing, it is a Plan
gap, not something Do invents." *Ordering note*: "Wait for #977 (human, 2026-11-25)". The Success
criterion and the C4 verify base are both "the folded #976 + #977 result". That base does not exist:

- **Base.** `$PDCA_WORKTREE` (`pdca-harness-0.59.pdca-wt-l0`) is detached at `f4df6fb`
  ("pdca-integrate: issue_935"). That is this bundle's `stack-base-tip` and the tip of
  `pdca-integration/main-r940f92e39f76` on origin (`git ls-remote`). Origin's `main` is `df948a5`, the
  commit the brief's anchors are on. `git ls-remote origin` has no ref named for 976, 977, 950 or 920.
- **All four #976 interfaces are missing**, on both `HEAD` and `origin/main`:
  `git grep -E 'EVIDENCE_OWNERS|PDCA_DO_OUTPUT|DoRefused' <ref> -- template/src` finds nothing
  (interfaces 1-3). For (4), the Do launch code has no pre-launch listing: `_do_build_command`
  (`template/src/pdca_harness/leaves.py:2487`) calls `worktree.ensure` (`:2499`), defines `prompt_for`
  (`:2548`) and calls `_invoke_leaf_resilient` (`:2557`) in a `try` whose only handler is
  `except OSError` (`:2565`). `do_build` captures with `except Exception` (`:2424`), not
  `BaseException`. No `finally`, no refusal line, no output directory.
- **#977 is missing, and so are two of the tests criterion (f) names.** `git ls-tree` of `HEAD` and
  `origin/main` under `template/tests/` has no `test_evidence_provenance.py` (#976) and no
  `test_builder_sandbox.py` (#977). The other three (f) tests exist.
- **Prerequisite states**, from a fresh `pdca-pdca status` at 17:07 (read-only):

  | Bundle | status line |
  |---|---|
  | #976 | `COMPLETE [unpublished] [oversized]`: accepted, but its patch is on no branch |
  | #977 | `PLANNED [blocked-by: 950] [oversized]`: plan files only, no build |
  | #950 | `PLANNED`: `brief.md` only |
  | #920 | `PLANNED [blocked-by: 977] [oversized]` |
  | #909 | `PLANNED [blocked-by: 920] [oversized]` |

## What changed since the previous stop (16:34:21)

- **Nothing on #920's path.** `find results -newer results/issue_920/build-notes.md` lists writes
  under #936 and #931, and this bundle's own `loop-telemetry.json` and `build.memory.jsonl`. Nothing
  under #976, #977 or #950.
- **What came right before this launch:** #936's `check-advisory-code-review.md` was written at
  17:05:28.04 (its Check advisories finishing). This launch's `loop-telemetry.json` entry came at
  17:05:35.57, 7.5 s later; #931's `SUMMARY.md` was written at 17:05:35.58. So a lane picked #920 up
  again as soon as it was free, with no prerequisite change. Read from file times only.
- **Same flow process:** PID 1886470, `pdca-pdca flow 854 855 864 897 898`, started 2026-11-09
  03:55:49 (`ps`). It is not running stale code: the instance's driver source
  (`pdca-pdca-0.59/src/pdca_harness/{flow,driver,state}.py`) was last modified 2026-11-02.
- **Launch count.** `loop-telemetry.json` has 20 entries: one `n: 1` and nineteen `n: 2`.

## Two facts the earlier notes did not have (neither changes the stop)

1. **#976's accepted patch applies cleanly to this base.** `git apply --check
   results/issue_976/patch.diff` in `$PDCA_WORKTREE` exits 0 (a dry run: nothing written,
   `git status --short` still empty). It is 2,390 lines: 9 files, +1,915 / -89 (`git apply
   --numstat`). That removes one obstacle, but not the deciding one: #977 has no build, so there is no
   #976 + #977 fold, and criterion (f) needs #977's `test_builder_sandbox.py`.
2. **Correction on `dependency_halt`.** The earlier notes cited only the default (`config.py:477`,
   false). This instance turns it on: `pdca-pdca-0.59/pdca.toml:260` reads `dependency_halt = true`.
   The conclusion stands. The driver reads the halt only in its BUILT branch (`driver.py:76`
   `elif s == state.BUILT:`, `dependency_halt.adjudicate` at `:85`; same lines in the instance's
   running copy and on the target base), and a bundle with no `patch.diff` stays PLANNED (instance
   `state.py:351`, `:366`; target base `template/src/pdca_harness/state.py:360`, `:375`).

## For the human

Do has nothing to decide here. #920 can be built only after #950 and then #977 each finish a full
cycle and #976 + #977 are folded into the base. Until then every relaunch ends here, and the flow
keeps relaunching it.

Your choices (I did not touch the flow):

- Stop flow PID 1886470 and restart it without #920, or restart it once #976 and #977 are folded.
  This also stops the other bundles it drives (#931 and #936 both wrote Check files in the last
  30 minutes).
- Or let it run and pay one max-effort builder session per relaunch (nineteen so far in iteration 2).

Follow-up issues worth filing (carried from the earlier stops):

1. Check `Depends on` right before Do launches, and hold a bundle unless every prerequisite is
   COMPLETE **and** on its base. The instance's flow does read `Depends on` (its
   `src/pdca_harness/flow.py:720-721` and `:895`, in the wave and carry logic), and its
   `cli.py:994-996` prints `[blocked-by: ...]` in `status`. I did not read further, so I can't say why
   the flow still launches #920. Treat that as a pointer, not a diagnosis.
2. Do not relaunch a Do that ended with no `patch.diff` unless its inputs changed. Launches 17, 18
   and 19 all started with no input changed.
3. The flow stamps a sign-off with the day the flow started, not the day of the sign-off (earlier
   notes cite `flow.py:2367`, `:2497`; I did not re-check those lines).

**Brief defect for the next plan pass (still open):** the brief cites
`results/issue_976/SUMMARY.md:133` for the #976 sign-off text that assigns sibling bundles to this
issue. The quoted sentence ("an unconfined builder can write a forged set into ANOTHER bundle") is at
`results/issue_976/iteration-v1/SUMMARY.md:133` (`grep -c`: 1 hit there, 0 in the top-level
`SUMMARY.md`, whose line 133 is about #976's output directory).

**Why there is no `NEEDS-HUMAN external dependency:` line.** That marker is for a dependency Plan did
not register (a tool, a service, a topology). Plan registered this one (`Depends on: 977, 976`), and
the brief lists `External dependencies: none`. The marker would not stop the relaunches either: the
driver reads it only for a BUILT bundle (fact 2 above), and this one has no `patch.diff`.

## Alternatives ruled out

The same five as the earlier stops:

1. **Build on `f4df6fb` with stand-ins for #976's pieces.** The brief forbids it ("not something Do
   invents"), and #976 rewrites the same function (`leaves.py:2487`), so stand-ins would collide with
   the real code when the fold lands.
2. **Apply #976's accepted `patch.diff` locally and build on it.** It does apply (fact 1), but #977
   still has no build, the Ordering note says to wait for #977, and criterion (f) needs #977's
   `test_builder_sandbox.py`. #977 also changes the same Do launch code in `leaves.py` (brief,
   *Ordering note*), so a build on #976 alone would have to be redone. And my `patch.diff` would
   either carry #976's 2,390 lines as its own, mixing two contributions, or leave them out and not
   apply to `f4df6fb`, which is what Check's verify resets to.
3. **Build only the two helpers that do not need #976** (the exact-path helper next to
   `brief.test_files`, `template/src/pdca_harness/brief.py:181`; the three-state claim helper next to
   `drive_claim.held`, `template/src/pdca_harness/drive_claim.py:260`). That is adjacent work, not the
   Success criterion. Any `patch.diff` makes the bundle read BUILT (target `state.py:360`, `:377`) and
   sends a patch that cannot meet (a)-(d) through all of Check.
4. **A placeholder `patch.diff`, or any other file written to make the driver hold this bundle.** A
   file written to steer the driver is the kind of write this issue exists to stop. With
   `dependency_halt = true`, a placeholder patch plus the marker would be exactly that: a made-up
   input routing the driver.
5. **Stop or signal the flow process myself.** It belongs to the human and drives other bundles.

## Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## Commit-ready

No target-source edits (`git status --short` in `$PDCA_WORKTREE` prints nothing at `f4df6fb`), so
there is nothing for the target's formatter or commit hooks to check. This file is the only thing this
launch writes.

## Appendix — the previous `build-notes.md` (105332 bytes, written 16:34:21), carried unchanged

# Build notes — issue 920, iteration 2: not built (eighteenth iteration-2 launch, same stop)

**Result: stopped before building, as the brief says Do must.** No `patch.diff`, no test file, no
edits in `$PDCA_WORKTREE` (`git status --short` there is empty at `f4df6fb`). The bundle stays
PLANNED: the instance's own `state.state` returned PLANNED for `results/issue_920` at 16:31:49.

Every fact below was re-checked at this launch (2026-11-25, 16:29:29–16:34). I read the previous
launch's notes (written 16:03:58) only to see what had changed since. They follow unchanged in the
appendix, so the record of the earlier stops is kept: the bundle is not tracked in git
(`git ls-files results/issue_920` in the instance prints nothing), so this file is the only copy.

## Why this Do stopped

The brief makes the stop mandatory. *Citations expected* says Do "re-checks each on the base before
building, and stops with a build-notes finding if one does not hold … if one is missing, it is a
Plan gap, not something Do invents." The *Ordering note* says "Wait for #977 (human, 2026-11-25)".
The Success criterion and the C4 verify base are both "the folded #976 + #977 result". That base
does not exist yet:

- **Base.** `$PDCA_WORKTREE` (`pdca-harness-0.59.pdca-wt-l0`) is detached at `f4df6fbd0cad`
  ("pdca-integrate: issue_935"), the same commit as this bundle's `stack-base-tip`.
  `git ls-remote origin` at this launch: `pdca-integration/main-r940f92e39f76` at `f4df6fb`,
  `main` at `df948a5`, no branch named for 976 or 977.
- **All four #976 interfaces are missing.** `git grep -l <name> HEAD -- template docs` finds 0 files
  for `EVIDENCE_OWNERS` (interface 1), `DoRefused` (2) and `PDCA_DO_OUTPUT` (3).
  `git log --all -S EVIDENCE_OWNERS -- template/src` finds 0 commits. For (4), the Do launch code
  has no pre-launch listing: `_do_build_command` (`template/src/pdca_harness/leaves.py:2487`) calls
  `_record_loop_attempt` (`:2495`), `worktree.ensure` (`:2499`) and the first `_build_prompt`
  (`:2545`), defines `prompt_for` (`:2548`), then calls `_invoke_leaf_resilient` (`:2557`) inside a
  `try` (`:2555`) whose only handler is `except OSError` (`:2565`). The caller's capture in
  `do_build` is `except Exception` (`:2424`), not `BaseException`. There is no `finally`, no
  refusal line and no output directory.
- **#977 is missing.** `git grep -l 'ran unconfined' HEAD -- template docs` finds 0 files.
- **Criterion (f) names two tests the base does not have.** `git ls-tree -r --name-only HEAD
  template/tests` lists no `test_evidence_provenance.py` (#976) and no `test_builder_sandbox.py`
  (#977).
- **What is on the base is only the part that does not need #976:** `drive_claim.held`
  (`template/src/pdca_harness/drive_claim.py:260`), `_claim_file` (`:88`), `_PEEK_RETRIES`
  (`:112`) and `brief.test_files` (`template/src/pdca_harness/brief.py:181`).
- **Prerequisite states** at 16:31:49, read with the instance's own `state.state` and
  `brief.depends_on` (`pdca-pdca-0.59/.venv/bin/python3 -B`, read-only):

  | Bundle | `depends_on` | `state.state` | Newest file |
  |---|---|---|---|
  | #920 | `['977', '976']` | PLANNED | `build.memory.jsonl` (this launch) |
  | #976 | `[]` | COMPLETE | `SUMMARY.md`, 11-25 15:56:30; its patch is not on the base |
  | #977 | `['976', '950']` | PLANNED | `plan-advisory-benefit.json`, 11-24 02:17:42 (plan files only) |
  | #950 | `[]` | PLANNED | `brief.md`, 11-12 14:06:17 |
  | #909 | `['919', '920']` | PLANNED | waits on this bundle |

## What changed since the previous stop (16:03:58)

- **Nothing on #920's path.** `find results -newer results/issue_920/build-notes.md` lists writes
  under #931 and #936 and this bundle only. Nothing under #976, #977 or #950 changed.
- **What came right before this launch:** lane l0 finished #936's Do. #936's `build.memory.jsonl`
  was last written at 16:29:26.85; this launch's `loop-telemetry.json` entry came at 16:29:29.64,
  2.8 s later. So the lane took #920 again as its next bundle with no prerequisite change. This is
  read from file times; I did not read `flow.py`.
- **Same flow process:** PID 1886470, `pdca-pdca flow 854 855 864 897 898 …`, started
  2026-11-09 03:55:49 (`ps`). Lane l1's #931 reads BUILT and was writing gate logs from 16:29:38.
- **Launch count.** `loop-telemetry.json` has 19 entries: one `n: 1` and eighteen `n: 2`. Every
  iteration-2 entry is opus at `--effort max`.

## For the human

Do has nothing to decide here. #920 can be built only after #950 and then #977 each finish a full
cycle, and #976 + #977 are folded into the base. Until then every relaunch ends here, and the flow
keeps relaunching it.

Your choices (I did not touch the flow):

- Stop the flow and restart it without #920, or restart it once #976 and #977 are folded. This also
  stops the other bundles it drives (#931 is in Check on lane l1 right now).
- Or let it run and pay one max-effort builder session per relaunch.

Follow-up issues worth filing (carried from the earlier stops):

1. Check `Depends on` right before Do launches, and hold a bundle unless every prerequisite is
   COMPLETE **and** on its base.
2. Do not relaunch a Do that ended with no `patch.diff` unless its inputs changed. Launches 17 and
   18 both started with no input changed.
3. The flow stamps a sign-off with the day the flow started, not the day of the sign-off (earlier
   notes cite `flow.py:2367`, `:2497`; I did not re-check those lines).

**Brief defect for the next plan pass (still open):** the brief cites
`results/issue_976/SUMMARY.md:133` for the #976 sign-off text that assigns sibling bundles to this
issue. That line is now about #976's output directory. The quote is at
`results/issue_976/iteration-v1/SUMMARY.md:133` (re-checked with `grep -n` at this launch).

**Why there is no `NEEDS-HUMAN external dependency:` line.** That marker is for a dependency Plan
did not register, and Plan registered this one (`Depends on: 977, 976`). It would not stop the
relaunches either: the driver acts on it only when the bundle is BUILT
(`template/src/pdca_harness/driver.py:76`, `:85`), only when `[driver].dependency_halt` is on
(`template/src/pdca_harness/config.py:477`, default false), and this bundle stays PLANNED because it
has no `patch.diff` (`template/src/pdca_harness/state.py:360`, `:375`).

## Alternatives ruled out

The same five as the earlier stops. None of the facts behind them changed.

1. **Build on `f4df6fb` with stand-ins for #976's pieces.** The brief forbids it ("not something Do
   invents"), and #976 rewrites the same function (`leaves.py:2487`), so stand-ins would collide
   with the real code when the fold lands.
2. **Apply #976's accepted `patch.diff` locally and build on it.** #977 still has no build, the
   Ordering note says to wait for #977, and criterion (f) needs #977's `test_builder_sandbox.py`.
   Check's verify resets to the base the driver gives it (`f4df6fb`). The cost is concrete: #976's
   `patch.diff` is 2,390 lines (9 files, +1,915 / −89, re-counted at this launch with
   `git apply --numstat`). My `patch.diff` would either carry those hunks as its own, mixing two
   contributions, or leave them out and not apply to `f4df6fb`.
3. **Build only the two helpers that do not need #976** (the exact-path helper next to
   `brief.test_files`, `brief.py:181`; the three-state claim helper next to `drive_claim.held`,
   `drive_claim.py:260`). That is adjacent work, not the Success criterion. Any `patch.diff` makes
   the bundle read BUILT (`state.py:360`, `:377`) and sends a patch that cannot meet (a)–(d) through
   all of Check.
4. **A placeholder `patch.diff`, or any other file written to make the driver hold this bundle.** A
   file written to steer the driver is the kind of write this issue exists to stop, and an empty
   patch would buy a full Check beat for nothing.
5. **Stop or signal the flow process myself.** It belongs to the human and drives other bundles.

## Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## Commit-ready

No target-source edits (`git status --short` in `$PDCA_WORKTREE` is empty at `f4df6fb`), so there is
nothing for the target's formatter or commit hooks to check. This file is the only thing this launch
writes.

## Appendix — the previous `build-notes.md` (96688 bytes, written 16:03:58), carried unchanged

# Build notes — issue 920, iteration 2: not built (seventeenth iteration-2 launch, same stop)

**Result: stopped before building, as the brief says Do must.** No `patch.diff`, no test file, no
edits in `$PDCA_WORKTREE` (`git status --short` there is empty at `f4df6fb`). The bundle stays
PLANNED: the instance's own `state.state` returned PLANNED for `results/issue_920` at 16:02:32.

Every fact below was re-checked at this launch (2026-11-25, 16:00:54–16:03). I read the previous
launch's notes (written 16:00:12) only to see what had changed. They are carried unchanged in the
appendix, so the record of the earlier stops is kept.

## Why this Do stopped

Same reason as every earlier stop. The brief's *Ordering note* says "Wait for #977 (human,
2026-11-25)". The Success criterion is stated "on #977's folded result", and the C4 verify base is
"the folded #976 + #977 result". *Citations expected* says Do "stops with a build-notes finding if
one does not hold … if one is missing, it is a Plan gap, not something Do invents." On the base
Do was given, none of it is there:

- **Base.** `$PDCA_WORKTREE` is detached at `f4df6fbd0cad` ("pdca-integrate: issue_935"), this
  bundle's `stack-base-tip`. `git ls-remote origin` shows `pdca-integration/main-r940f92e39f76`
  still at `f4df6fb`, `main` at `df948a5`, and no branch whose name contains `976` or `977`.
- **All four #976 interfaces are missing on the base.** `git grep -l <name> HEAD -- template docs`
  finds 0 files for `EVIDENCE_OWNERS` (interface 1), `DoRefused` (2) and `PDCA_DO_OUTPUT` (3).
  `git log --all -S EVIDENCE_OWNERS -- template/src` is empty. For (4): `_do_build_command`
  (`template/src/pdca_harness/leaves.py:2487`) runs `_record_loop_attempt` (`:2495`),
  `worktree.ensure` (`:2499`) and the first `_build_prompt` (`:2545`), defines `prompt_for`
  (`:2548`), then calls `_invoke_leaf_resilient` (`:2557`) inside a `try` (`:2555`) whose only
  handler is `except OSError` (`:2565`). No pre-launch listing, no `finally`, no `BaseException`
  path, no refusal line, no output directory.
- **#977 is missing.** `git grep -l 'ran unconfined' HEAD -- template docs` finds 0 files.
- **Criterion (f) names two tests the base does not have:**
  `template/tests/test_evidence_provenance.py` (#976) and `template/tests/test_builder_sandbox.py`
  (#977).
- **Prerequisite states**, read at 16:02:32 with the instance's own `state.state` and
  `brief.depends_on` (`pdca-pdca-0.59/.venv/bin/python3 -B`, read-only):

  | Bundle | `depends_on` | `state.state` | Newest file |
  |---|---|---|---|
  | #920 | `['977', '976']` | PLANNED | this bundle |
  | #976 | `[]` | COMPLETE | `SUMMARY.md`, 11-25 15:56:30 (the accept); not on the base |
  | #977 | `['976', '950']` | PLANNED | `brief.md` + plan advisories only, 11-24 01:05:58 |
  | #950 | `[]` | PLANNED | `brief.md` only, 11-12 14:06:17 |
  | #909 | `['919', '920']` | PLANNED | waits on this bundle |

## What changed since the previous stop (16:00:12)

- **Nothing on #920's path.** This launch's `loop-telemetry.json` entry was written at
  16:00:25.00, 12.3 s after the previous notes (16:00:12.73). In between, the only writes under
  `results/` were `issue_936/brief.md` (16:00:24.99) and that bundle's directory. Nothing under
  #976, #977 or #950 changed.
- **So the relaunches do not wait for a prerequisite to change.** The previous notes read #976's
  accept (15:56:30.68) as the trigger for launch 16. Launch 17 had no such trigger. Both launches
  follow the same pattern: launch 16's telemetry entry (15:56:32.28, per the previous notes) came
  0.11 s after the flow rewrote `issue_931/brief.md` (15:56:32.17), and launch 17's came 0.02 s
  after it rewrote `issue_936/brief.md`. That fits a flow that relaunches #920 on every pass over
  its bundles, whatever `Depends on` says. This is an inference from file times; I did not read
  `flow.py` to confirm it.
- **#977 has still not started.** The flow's other lane (`pdca-harness-0.59.pdca-wt-l1`) is
  building #931: builder PID 3315141 started at 16:00:58, right after #931's `loop-telemetry.json`
  (16:00:57.96), and #931's `build.memory.jsonl` is being written. Nothing is building #950 or
  #977.
- **Launch count.** `loop-telemetry.json` has 18 entries: one `n: 1` and seventeen `n: 2`. Every
  iteration-2 entry is opus at `--effort max`.

## For the human

Do has nothing to decide here. #920 can be built only after #950 and then #977 each finish a full
cycle, and #976 + #977 are folded into the base. Until then every relaunch ends here, and the flow
(PID 1886470, `pdca-pdca flow 854 855 864 897 898 …`, running since 2026-11-09 03:55:49) looks set
to relaunch it on every pass.

The choices are yours (I did not touch the flow):

- Stop the flow and restart it without #920, or once #976 and #977 are folded. This also stops the
  other bundles it drives (#931 is building on lane l1 right now).
- Or let it run and pay one max-effort builder session per pass.

Follow-up issues worth filing (carried from the earlier stops; the second now has a direct case):

1. Check `Depends on` right before Do launches, and hold a bundle unless every prerequisite is
   COMPLETE **and** on its base.
2. Do not relaunch a Do that ended with no `patch.diff` unless its inputs changed. Launch 17 is a
   relaunch where no input had changed.
3. The flow stamps a sign-off with the day the flow started, not the day of the sign-off (the
   previous notes cite `flow.py:2367`, `:2497`; I did not re-check those lines).

**Brief defect for the next plan pass (still open):** the brief cites
`results/issue_976/SUMMARY.md:133` for the #976 sign-off text that assigns sibling bundles to this
issue. Line 133 of that file is unrelated text (about #976's output directory, `leaves.py:3174`),
and the file no longer contains the quote. The quoted text is at
`results/issue_976/iteration-v1/SUMMARY.md:133` (re-checked with `grep -n` at this launch).

No `NEEDS-HUMAN external dependency:` line: that marker is for a dependency Plan did not register.
Plan did register this one (`Depends on: 977, 976`). It is a wait on other bundles, not a missing
tool or service.

## Alternatives ruled out

The same five as the earlier stops (full reasoning in the appendix). None of the facts behind them
changed:

1. **Build on `f4df6fb` with stand-ins for #976's pieces.** The brief forbids it ("not something
   Do invents"), and #976 rewrites the same function (`_do_build_command`, `leaves.py:2487`).
2. **Build on #976's accepted `patch.diff`, applied locally.** #977 still has no build, the
   Ordering note says to wait for #977, and criterion (f) needs #977's `test_builder_sandbox.py`.
   Check's verify also resets to the base the driver gives it (`f4df6fb`). The cost is concrete:
   #976's `patch.diff` is 2,390 lines (9 files, +1,915 / −89, re-counted at this launch). My
   `patch.diff` would either carry those hunks as its own, mixing two contributions, or leave them
   out and not apply to `f4df6fb`.
3. **Build only the two helpers that do not need #976** (the exact-path helper next to
   `brief.test_files`, `brief.py:181`; the three-state claim helper next to `drive_claim.held`,
   `drive_claim.py:260`). That is adjacent work, not the Success criterion. Any `patch.diff` makes
   the bundle read BUILT and sends a patch that cannot meet (a)–(d) through all of Check.
4. **Write a placeholder `patch.diff`, or any other file meant to make the driver hold this
   bundle.** A file written to steer the driver is the kind of write this issue exists to stop.
5. **Stop or signal the flow process myself.** It belongs to the human and drives other bundles.

## Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## Commit-ready

No target-source edits (`git status --short` in `$PDCA_WORKTREE` is empty at `f4df6fb`), so there
is nothing for the target's formatter or commit hooks to check. This file is the only thing this
launch writes.

## Appendix — the previous `build-notes.md` (88339 bytes, written 16:00:12), carried unchanged

# Build notes — issue 920, iteration 2: not built (sixteenth iteration-2 launch, same stop)

**Result: stopped before building, as the brief says Do must.** No `patch.diff`, no test file, no
edits in `$PDCA_WORKTREE` (`git status --short` there is empty at `f4df6fb`). The bundle stays
PLANNED: the instance's own `state.state` returned PLANNED for `results/issue_920` at 15:59:43.

Every fact below was re-checked at this launch (2026-11-25, 15:56:32–16:00). I read the previous
launch's notes (written 14:43:17) only to see what had changed since. They are carried unchanged
in the appendix, so the record of the earlier stops is kept.

## Why this Do stopped

Same reason as every earlier stop. The brief's *Ordering note* says "Wait for #977 (human,
2026-11-25)". The Success criterion is stated "on #977's folded result", and the C4 verify base is
"the folded #976 + #977 result". *Citations expected* says Do "stops with a build-notes finding if
one does not hold … if one is missing, it is a Plan gap, not something Do invents." On the base
Do was given, none of it is there:

- **Base.** `$PDCA_WORKTREE` is detached at `f4df6fbd0cad` ("pdca-integrate: issue_935"), this
  bundle's `stack-base-tip`. The integration branch `pdca-integration/main-r940f92e39f76` is
  still at `f4df6fb`, both locally and on `origin`. `origin/main` is `df948a5` and is not an
  ancestor of HEAD.
- **All four #976 interfaces are missing on the base.** `git grep -l HEAD -- template docs` finds
  0 files for `EVIDENCE_OWNERS` (interface 1), `DoRefused` (2) and `PDCA_DO_OUTPUT` (3).
  `git log --all -S EVIDENCE_OWNERS -- template/src` in the target repo is empty, so no branch
  anywhere carries #976's code. For (4): `_do_build_command`
  (`template/src/pdca_harness/leaves.py:2487`) runs `_record_loop_attempt` (`:2495`),
  `worktree.ensure` (`:2499`), the first `_build_prompt` (`:2545`), defines `prompt_for`
  (`:2548`), then calls `_invoke_leaf_resilient` (`:2557`) inside a `try` (`:2555`) whose only
  handler is `except OSError` (`:2565`). No pre-launch listing, no `finally`, no `BaseException`
  path, no refusal line, no output directory.
- **#977 is missing.** `git grep -l 'ran unconfined' HEAD -- template docs` finds 0 files. Its
  bundle holds only `brief.md` and plan advisories.
- **Criterion (f) names two tests the base does not have:**
  `template/tests/test_evidence_provenance.py` (#976) and `template/tests/test_builder_sandbox.py`
  (#977). `test_check_resume.py`, `test_gate_logs.py` and `test_cycle_evidence.py` exist.
- **Prerequisite states**, read at 15:59:43 with the instance's own `state.state` and
  `brief.depends_on` (`pdca-pdca-0.59/src/pdca_harness`, imported read-only under `python3 -B`):

  | Bundle | `depends_on` | `state.state` | Notes |
  |---|---|---|---|
  | #920 | `['977', '976']` | PLANNED | this bundle |
  | #976 | `[]` | **COMPLETE** (was AWAITING_SIGNOFF) | accepted 15:56:30; not on the base |
  | #977 | `['976', '950']` | PLANNED | `brief.md` and plan advisories only |
  | #950 | `[]` | PLANNED | `brief.md` only |
  | #909 | `['919', '920']` | PLANNED | waits on this bundle |

## What changed since the previous stop (14:43:17)

- **#976 was accepted, and the accept triggered this launch.** #976's `SUMMARY.md` §9 now reads
  `Outcome: merged-wider`, the accept token (`pdca-pdca-0.59/src/pdca_harness/signoff.py:22`),
  which maps to COMPLETE (`state.py:179`). The file was written at 15:56:30.68. At 15:56:32.28
  the same flow process as every earlier stop (PID 1886470, `pdca-pdca flow 854 855 864 897 898 …`,
  running since 2026-11-09 03:55:49) appended entry 17 to this bundle's `loop-telemetry.json` and
  started this builder (PID 3280765).
- **The §9 date reads 2026-11-09, not today. That is the flow's start date, not a sign of a forged
  accept.** `flow_batch` and `flow_ids` set `today` once when the run starts
  (`pdca-pdca-0.59/src/pdca_harness/flow.py:2367`, `:2497`), and the sign-off write uses it
  (`flow.py:185-186`). So a flow started on 11-09 records a 11-25 accept as 11-09.
- **Accepting #976 did not put its code on the base.** As the previous notes predicted, it only
  triggered one more launch. The integration branch did not move, and #976's bundle has no
  publish artifacts yet.
- **The brief's interface names match #976's accepted form.** The previous notes worried they
  might differ. A grep of #976's accepted `results/issue_976/patch.diff` finds all four under the
  brief's names: `EVIDENCE_OWNERS` (added to `state.py`), `class DoRefused` with `_refuse`,
  `DO_OUTPUT_ENV = "PDCA_DO_OUTPUT"` with a `.pdca-do` output directory and `_scrub_planted`, and
  `_bundle_listing` / `_fingerprint` for the pre-launch listing. So once #976 is folded into the
  base, the interface check should pass. I only grepped the patch; I did not build on it.
- **Launch count.** `loop-telemetry.json` has 17 entries: one `n: 1` and sixteen `n: 2`.
  Iteration 2 has now cost sixteen builder sessions at opus / `--effort max`, all ending here.

## For the human

Do has nothing to decide here. #920 can be built only after #950 and then #977 each finish a full
cycle, and #976 + #977 are folded into the base. #976's accept was one of those steps; the rest
remain. Until then, every relaunch of #920 ends here.

The choices are yours (I did not touch the flow):

- Stop the flow (PID 1886470) and restart it once #976 and #977 are folded. This also stops the
  other bundles it drives.
- Or let it run and pay one max-effort builder session per relaunch.

Follow-up issues worth filing (the first two are the same as the earlier stops):

1. Check `Depends on` right before Do launches, so a bundle is held unless every prerequisite is
   COMPLETE **and** on its base. This launch shows COMPLETE alone is not enough: #976 went
   COMPLETE and #920 launched 1.6 s later on a base without #976's code.
2. Do not relaunch a Do that ended with no `patch.diff` unless its inputs changed.
3. The flow stamps every sign-off with the day the flow started (`flow.py:2367`, `:2497`), not
   the day of the sign-off.

With no `patch.diff`, no Check runs and no `SUMMARY.md` is assembled, so this file (and whatever
the flow logs of the builder's last message) is the only record of these stops.

**Brief defects for the next plan pass.**

- Still open: the brief cites `results/issue_976/SUMMARY.md:133` for the #976 sign-off text that
  assigns sibling bundles to this issue. Line 133 of that file is unrelated text (about #976's
  output directory). The quoted text is at `results/issue_976/iteration-v1/SUMMARY.md:133`.
- Closed: the interface-naming worry (see above).

No `NEEDS-HUMAN external dependency:` line: that marker is for a dependency Plan did not
register. Plan did register this one (`Depends on: 977, 976`); it is a wait on other bundles, not
a missing tool or service.

## Alternatives ruled out

The same five as the earlier stops (full reasoning in the appendix). #976's accept changes the
facts behind the second one only, and it still fails:

1. **Build on `f4df6fb` with stand-ins for #976's pieces.** The brief forbids it ("not something
   Do invents"). #976 rewrites the same function (`_do_build_command`, `leaves.py:2487`).
2. **Build on #976's accepted `patch.diff`, applied locally.** #976 is now accepted, but #977
   still has no build, the brief's Ordering note says to wait for #977, and criterion (f) needs
   #977's `test_builder_sandbox.py`. Check's verify also resets to the base the driver gives it
   (`f4df6fb`). The cost is concrete: #976's patch is 2,390 lines (+1,915 / −89 across 9 files;
   production `leaves.py` +700 / −59 and `state.py` +113 / −0). My `patch.diff` would either have
   to carry those hunks as its own, mixing two contributions, or leave them out and not apply to
   `f4df6fb`.
3. **Build only the two helpers that do not need #976** (the exact-path helper next to
   `brief.test_files`, `brief.py:181`; the three-state claim helper next to `drive_claim.held`,
   `drive_claim.py:260`). That is adjacent work, not the Success criterion. Any `patch.diff`
   makes the bundle read BUILT and sends a patch that cannot meet (a)–(d) through all of Check.
4. **Write a placeholder `patch.diff`, or any other file meant to make the driver hold this
   bundle.** A file written to steer the driver is the kind of write this issue exists to stop.
5. **Stop or signal the flow process myself.** It belongs to the human and drives other bundles.

## Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## Commit-ready

No target-source edits (`git status --short` in `$PDCA_WORKTREE` is empty at `f4df6fb`), so there
is nothing for the target's formatter or commit hooks to check. This file is the only thing this
launch writes.

## Appendix — the previous `build-notes.md` (79164 bytes, written 14:43:17), carried unchanged

# Build notes — issue 920, iteration 2: not built (fifteenth iteration-2 launch, same stop)

**Result: stopped before building, as the brief says Do must.** No `patch.diff`, no test file, no
edits in `$PDCA_WORKTREE` (`git status --short` there is empty at `f4df6fb`). The bundle stays
PLANNED: the instance's own `state.state` returned PLANNED for `results/issue_920` at 14:43.

Every fact below was re-checked at this launch (2026-11-25, 14:40:50–14:46). I read the previous
launch's notes (written 14:40:32) only to see what had changed since. They are carried unchanged
in the appendix, so the record of the earlier stops is kept.

## Why this Do stopped

The brief, under *Citations expected*: "Do re-checks each on the base before building, and stops
with a build-notes finding if one does not hold … if one is missing, it is a Plan gap, not
something Do invents." The Success criterion is stated "on #977's folded result", and the C4
verify base is "the folded #976 + #977 result". That base still does not exist.

- **Base.** `$PDCA_WORKTREE` is detached at `f4df6fbd0cad` ("pdca-integrate: issue_935"), which is
  the bundle's `stack-base-tip` (`stack-base` = `pdca-integration/main-r940f92e39f76`). Same commit
  as every earlier stop. `origin/main` is still `df948a5` (the commit the brief's line numbers are
  on), and it is not an ancestor of HEAD. Neither has #976 or #977.
- **All four #976 interfaces are missing.** `git grep -l HEAD -- template docs` finds 0 files for
  `EVIDENCE_OWNERS` (interface 1), `DoRefused` (2) and `PDCA_DO_OUTPUT` (3). For (4):
  `_do_build_command` (`template/src/pdca_harness/leaves.py:2487`) runs `_record_loop_attempt`
  (`:2495`), `worktree.ensure` (`:2499`), the first `_build_prompt` (`:2545`), defines
  `prompt_for` (`:2548`), then calls `_invoke_leaf_resilient` (`:2557`) inside a `try` (`:2555`)
  whose only handler is `except OSError` (`:2565`). There is no pre-launch listing, no `finally`,
  no `BaseException` path, no refusal line and no output directory. The builder still writes
  straight into the bundle.
- **#977 is missing.** `git grep -l 'ran unconfined' HEAD -- template docs` finds 0 files.
- **Criterion (f) names two tests the base does not have:**
  `template/tests/test_evidence_provenance.py` (#976) and `template/tests/test_builder_sandbox.py`
  (#977). `test_check_resume.py`, `test_gate_logs.py` and `test_cycle_evidence.py` exist.
- **The prerequisites are not done.** Read at 14:43 with the instance's own `state.state` and
  `brief.depends_on` (`pdca-pdca-0.59/src/pdca_harness`, imported read-only under `python3 -B`):

  | Bundle | `depends_on` | `state.state` | Notes |
  |---|---|---|---|
  | #920 | `['977', '976']` | PLANNED | this bundle |
  | #976 | `[]` | AWAITING_SIGNOFF | `SUMMARY.md` 14:37:40, no `signoff-decision` |
  | #977 | `['976', '950']` | PLANNED | `brief.md` (11-24 01:05) and plan advisories only |
  | #950 | `[]` | PLANNED | `brief.md` only (11-12 14:06:17) |
  | #909 | `['919', '920']` | PLANNED | waits on this bundle |

## What changed since the previous stop (14:40:32)

- **Nothing that affects this bundle.** #976, #977 and #950 are exactly as the previous launch
  found them.
- **The flow relaunched this Do 18 seconds after the previous stop.** At 14:40:50 #936's
  `SUMMARY.md` was written; in the same second the flow appended entry 16 to this bundle's
  `loop-telemetry.json` and started this builder (PID 1924521). Its parent is the same flow
  process as every earlier stop: PID 1886470, `pdca-pdca flow 854 855 864 897 898 …`, running
  since 2026-11-09 03:55:49. The previous launch lined up with #931's and #976's `SUMMARY.md`
  (both 14:37:40). So the pattern holds: each time another bundle finishes a beat, the flow
  launches #920's Do again.
- **Launch count.** `loop-telemetry.json` has 16 entries: one `n: 1` (iteration 1) and fifteen
  `n: 2`. Each is one `_do_build_command` call (it appends its entry first, `leaves.py:2495`).
  Iteration 2 has now cost fifteen builder sessions at opus / `--effort max`, two of them in the
  last four minutes, and every one ended at this stop.

## For the human

Do has nothing to decide here. This bundle can't be built until #976 and #977 are both accepted
and folded into the base. Signing off #976 does not unblock it on its own: #950 and then #977
each still need a full cycle, and then a fold. Until then, every relaunch of #920 ends here.

The relaunches are getting closer together because several bundles are finishing Check at the
same time, and each one that does triggers another #920 launch.

The choices are yours (I did not touch the flow):

- Stop the flow (PID 1886470) and restart it once #976 and #977 are folded. This also stops the
  other bundles it drives.
- Or let it run and pay one max-effort builder session per relaunch.

Follow-up issues worth filing (same as the earlier stops):

1. Check `Depends on` right before Do launches, so a bundle whose prerequisites are not COMPLETE
   is held instead of built.
2. Do not relaunch a Do that ended with no `patch.diff` unless its inputs changed.

With no `patch.diff`, no Check runs and no `SUMMARY.md` is assembled, so this file (and whatever
the flow logs of the builder's last message) is the only record of these stops.

**Brief defects for the next plan pass (re-checked, still open).**

- The brief cites `results/issue_976/SUMMARY.md:133` for the #976 sign-off text that assigns
  sibling bundles to this issue. Line 133 of that file is now unrelated text (#976's current
  summary, about its output directory). `grep` finds the quoted text at
  `results/issue_976/iteration-v1/SUMMARY.md:133`. The citation should point there.
- The brief assumes the names `EVIDENCE_OWNERS`, `DoRefused` and `PDCA_DO_OUTPUT`. The previous
  launch saw that #976's current summary names `_audit_bundle` and an output directory under
  `<instance>.pdca-do/` instead. The re-plan should check all four interfaces against #976's
  accepted form, so the next Do does not stop on a naming gap. (I did not re-read #976's patch.)

No `NEEDS-HUMAN external dependency:` line: that marker is for a dependency Plan did not
register. Plan did register this one (`Depends on: 977, 976`); it is a wait on other bundles, not
a missing tool or service.

## Alternatives ruled out

The same five as the earlier stops (full reasoning in the appendix). No new fact changes any of
them:

1. **Build on `f4df6fb` with stand-ins for #976's pieces.** The brief forbids it ("not something
   Do invents"). #976 rewrites the same function (`_do_build_command`, `leaves.py:2487`), so
   stand-ins would compete with whatever #976 lands as.
2. **Build on #976's current `patch.diff`.** It is not accepted, and #977 has no build at all;
   criterion (f) needs #977's `test_builder_sandbox.py`. Check's verify resets to the base the
   driver gives it (`f4df6fb`), where a patch stacked on an unfolded #976 diff would not apply.
3. **Build only the two helpers that do not need #976** (the exact-path helper next to
   `brief.test_files`, `brief.py:181`; the three-state claim helper next to `drive_claim.held`,
   `drive_claim.py:260`). That is adjacent work, not the Success criterion. Any `patch.diff`
   makes the bundle read BUILT and sends a patch that cannot meet (a)–(d) through all of Check.
4. **Write a placeholder `patch.diff`, or any other file meant to make the driver hold this
   bundle.** A file written to steer the driver is the kind of write this issue exists to stop.
5. **Stop or signal the flow process myself.** It belongs to the human and drives other bundles.

## Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## Commit-ready

No target-source edits (`git status --short` in `$PDCA_WORKTREE` is empty at `f4df6fb`), so there
is nothing for the target's formatter or commit hooks to check. This file is the only thing this
launch writes.

## Appendix — the previous `build-notes.md` (70868 bytes, written 14:40:32), carried unchanged

# Build notes — issue 920, iteration 2: not built (fourteenth iteration-2 launch, same stop)

**Result: stopped before building, as the brief says Do must.** No `patch.diff`, no test file, no
edits in `$PDCA_WORKTREE` (`git status --short` there is empty at `f4df6fb`). The bundle stays
PLANNED: the instance's own `state.state` returned PLANNED for `results/issue_920` at 14:39.

Every fact below was re-checked at this launch (2026-11-25, 14:37–14:41). I read the previous
launch's notes (written 14:11) only to see what had changed since. They are carried unchanged in
the appendix, so the record of the earlier stops is kept.

## Why this Do stopped

The brief, under *Citations expected*: "Do re-checks each on the base before building, and stops
with a build-notes finding if one does not hold … if one is missing, it is a Plan gap, not
something Do invents." The Success criterion is stated "on #977's folded result", and the C4
verify base is "the folded #976 + #977 result". That base still does not exist.

- **Base.** `$PDCA_WORKTREE` is detached at `f4df6fbd0cad` ("pdca-integrate: issue_935"), which is
  the bundle's `stack-base-tip` (`stack-base` = `pdca-integration/main-r940f92e39f76`). Same commit
  as every earlier stop. `origin/main` is still `df948a5` (the commit the brief's line numbers are
  on), and it is not an ancestor of HEAD. Neither has #976 or #977.
- **All four #976 interfaces are missing.** `git grep -l` over `template` and `docs` at HEAD finds
  0 files for `EVIDENCE_OWNERS` (interface 1), `DoRefused` (2) and `PDCA_DO_OUTPUT` (3). For (4):
  `_do_build_command` (`template/src/pdca_harness/leaves.py:2487`) runs `_record_loop_attempt`
  (`:2495`), `worktree.ensure` (`:2499`), the first `_build_prompt` (`:2545`), defines
  `prompt_for` (`:2548`), then calls `_invoke_leaf_resilient` (`:2557`) inside a `try` (`:2555`)
  whose only handler is `except OSError` (`:2565`). There is no pre-launch listing, no `finally`,
  no `BaseException` path, no refusal line and no output directory. The builder still writes
  straight into the bundle.
- **#977 is missing.** `git grep -l 'ran unconfined'` over `template` and `docs` finds 0 files.
- **Criterion (f) names two tests the base does not have:**
  `template/tests/test_evidence_provenance.py` (#976) and `template/tests/test_builder_sandbox.py`
  (#977). `test_check_resume.py`, `test_gate_logs.py` and `test_cycle_evidence.py` exist.
- **The prerequisites are not done.** Read at 14:39 with the instance's own `state.state` and
  `brief.depends_on` (`pdca-pdca-0.59/src/pdca_harness`, read-only):

  | Bundle | `depends_on` | `state.state` | Notes |
  |---|---|---|---|
  | #920 | `['977', '976']` | PLANNED | this bundle |
  | #976 | `[]` | AWAITING_SIGNOFF | Check finished: `SUMMARY.md` written 14:37:40. No `signoff-decision`. Its §6 has open NEEDS-HUMAN items. |
  | #977 | `['976', '950']` | PLANNED | `brief.md` (11-24 01:05) and plan advisories only |
  | #950 | `[]` | PLANNED | `brief.md` only, dated 2026-11-12 14:06:17 |
  | #909 | `['919', '920']` | PLANNED | waits on this bundle |

## What changed since the previous stop (14:11)

- **#976 finished Check and now waits for sign-off.** Its `SUMMARY.md` was written at 14:37:40,
  so it reads AWAITING_SIGNOFF. It is still not accepted and not in any base.
- **The flow launched this Do in that same second.** This builder (PID 1921388) started at
  14:37:40 as a child of the same flow process as every earlier stop: PID 1886470,
  `pdca-pdca flow 854 855 864 897 898 …`, running since 2026-11-09 03:55:49. The pattern from the
  earlier notes holds: when another bundle moves, the flow launches #920's Do in the same sweep.
- **Launch count.** `loop-telemetry.json` now has 15 entries: one `n: 1` (iteration 1) and
  fourteen `n: 2`. Each is one `_do_build_command` call (it appends its entry first,
  `leaves.py:2495`). So iteration 2 has now cost fourteen builder sessions at opus /
  `--effort max`, and every one ended at this stop.
- **Correction to the previous notes.** They said #950's `brief.md` was "rewritten at 14:06:17"
  today. The file is dated 2026-11-12 14:06:17 (`stat`). #950 has not moved today.
- #977, #950 and #909 are unchanged.

## For the human

Do has nothing to decide here. This bundle can't be built until #976 and #977 are both accepted
and folded into the base. Signing off #976 does not unblock it on its own: #950 and then #977
each still need a full cycle, and then a fold. Until then, every relaunch of #920 ends here.

The choices are yours (I did not touch the flow):

- Stop the flow (PID 1886470) and restart it once #976 and #977 are folded. This also stops the
  other bundles it drives.
- Or let it run and pay one max-effort builder session per relaunch. Going by the pattern above,
  your #976 sign-off will probably trigger the next one.

Follow-up issues worth filing (same as the earlier stops):

1. Check `Depends on` right before Do launches, so a bundle whose prerequisites are not COMPLETE
   is held instead of built.
2. Do not relaunch a Do that ended with no `patch.diff` unless its inputs changed.

With no `patch.diff`, no Check runs and no `SUMMARY.md` is assembled, so this file (and whatever
the flow logs of the builder's last message) is the only record of these stops.

**Brief defects for the next plan pass.**

- The brief cites `results/issue_976/SUMMARY.md:133` for the #976 sign-off text that assigns
  sibling bundles to this issue. That file exists again now (#976's round-4 summary, written
  14:37:40), but its line 133 is unrelated text. The quoted text is at
  `results/issue_976/iteration-v1/SUMMARY.md:133` (and in #976's current `brief.md:43-47`). The
  citation should point there, or a reader lands on the wrong line.
- Seen in passing (one grep of #976's `SUMMARY.md`; I did not read #976's patch): #976's round-4
  summary names `_audit_bundle` (line 160) and an output directory "under `<instance>.pdca-do/`"
  (line 133). The brief assumes `EVIDENCE_OWNERS`, `DoRefused` and `PDCA_DO_OUTPUT`. The brief
  already says to follow #976's accepted names, but the re-plan should check all four interfaces
  against #976's accepted form, so the next Do does not stop on a naming gap.

No `NEEDS-HUMAN external dependency:` line: that marker is for a dependency Plan did not
register. Plan did register this one (`Depends on: 977, 976`); it is a wait on other bundles, not
a missing tool or service.

## Alternatives ruled out

The same five as the earlier stops (full reasoning in the appendix), re-checked against the one
new fact, that #976 is now at AWAITING_SIGNOFF:

1. **Build on `f4df6fb` with stand-ins for #976's pieces.** The brief forbids it ("not something
   Do invents"). #976 rewrites the same function (`_do_build_command`, `leaves.py:2487`), so
   stand-ins would compete with whatever #976 lands as.
2. **Build on #976's current `patch.diff`.** It is not accepted; its sign-off can still send it
   back (three earlier rounds were). #977 has no build at all, and criterion (f) needs its
   `test_builder_sandbox.py`. Check's verify resets to the base the driver gives it (`f4df6fb`),
   where a patch stacked on an unfolded #976 diff would not apply.
3. **Build only the two helpers that do not need #976** (the exact-path helper next to
   `brief.test_files`, `brief.py:181`; the three-state claim helper next to `drive_claim.held`,
   `drive_claim.py:260`). That is adjacent work, not the Success criterion. Any `patch.diff`
   makes the bundle read BUILT and sends a patch that cannot meet (a)–(d) through all of Check.
4. **Write a placeholder `patch.diff`, or any other file meant to make the driver hold this
   bundle.** A file written to steer the driver is the kind of write this issue exists to stop.
5. **Stop or signal the flow process myself.** It belongs to the human and drives other bundles.

## Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## Commit-ready

No target-source edits (`git status --short` in `$PDCA_WORKTREE` is empty at `f4df6fb`), so there
is nothing for the target's formatter or commit hooks to check. This file is the only thing this
launch writes.

## Appendix — the previous `build-notes.md` (62309 bytes, written 14:11), carried unchanged

# Build notes — issue 920, iteration 2: not built (thirteenth iteration-2 launch, same stop)

**Result: stopped before building, as the brief says Do must.** No `patch.diff`, no test file, no
edits in `$PDCA_WORKTREE` (`git status --short` there is empty at `f4df6fb`). The bundle stays
PLANNED: the instance's own `state.state` returned PLANNED for `results/issue_920` at 14:10.

Every fact below was re-checked at this launch (2026-11-25, 14:08–14:15). I read the previous
launch's notes (written 13:15) only to see what had changed since. They are carried unchanged in
the appendix, so the record of the earlier stops is kept.

## Why this Do stopped

The brief, under *Citations expected*: "Do re-checks each on the base before building, and stops
with a build-notes finding if one does not hold … if one is missing, it is a Plan gap, not
something Do invents." The Success criterion is stated "on #977's folded result", and the C4
verify base is "the folded #976 + #977 result". That base still does not exist.

- **Base.** `$PDCA_WORKTREE` is detached at `f4df6fbd0cad` ("pdca-integrate: issue_935"), which is
  the bundle's `stack-base-tip` (`stack-base` = `pdca-integration/main-r940f92e39f76`). Same commit
  as every earlier stop. `git log origin/main..HEAD` is the folds of #864, #934 and #935 on top of
  `43b112c`. `git log HEAD..origin/main` is the four secret-guard commits up to `df948a5`, the
  commit the brief's line numbers are on. Neither range has #976 or #977.
- **All four #976 interfaces are missing.** `git grep -l` over `template` and `docs` at HEAD finds
  0 files for `EVIDENCE_OWNERS` (interface 1), `DoRefused` (2) and `PDCA_DO_OUTPUT` (3). For (4):
  `_do_build_command` (`template/src/pdca_harness/leaves.py:2487`) runs `_record_loop_attempt`
  (`:2495`), `worktree.ensure` (`:2499`), the first `_build_prompt` (`:2545`), defines
  `prompt_for` (`:2548`), then calls `_invoke_leaf_resilient` (`:2557`) inside a `try` (`:2555`)
  whose only handler is `except OSError` (`:2565`). There is no pre-launch listing, no `finally`,
  no `BaseException` path, no refusal line and no output directory. The builder still writes
  straight into the bundle.
- **#977 is missing.** `git grep -l 'ran unconfined'` over `template` and `docs` finds 0 files.
- **Criterion (f) names two tests the base does not have:**
  `template/tests/test_evidence_provenance.py` (#976) and `template/tests/test_builder_sandbox.py`
  (#977). `test_check_resume.py`, `test_gate_logs.py` and `test_cycle_evidence.py` exist.
- **The prerequisites are not done.** Read at 14:10 with the instance's own `state.state` and
  `brief.depends_on` (`pdca-pdca-0.59/src/pdca_harness`, read-only):

  | Bundle | `depends_on` | `state.state` | Notes |
  |---|---|---|---|
  | #920 | `['977', '976']` | PLANNED | this bundle |
  | #976 | `[]` | BUILT | fourth round: `patch.diff` 14:07:40, `build-notes.md` 14:07:55; Check's `gate-logs/` written 14:08:18. Not signed off. Three earlier rounds archived (`iteration-v1..v3`). |
  | #977 | `['976', '950']` | PLANNED | `brief.md` (11-24 01:05) and plan advisories only |
  | #950 | `[]` | PLANNED | `brief.md` only (rewritten 14:06:17) |
  | #909 | `['919', '920']` | PLANNED | waits on this bundle |

## What changed since the previous stop (13:15)

- **#976 was rebuilt and is now in Check.** It was sent back to PLANNED at 13:06:15. Its fourth
  Do wrote `patch.diff` at 14:07:40 and last wrote its build log at 14:08:11. Check started on it
  (`gate-logs/` 14:08:18). It is still not accepted and not in any base.
- **The flow started this Do two seconds after #976's Do ended.** This builder (PID 309890)
  started at 14:08:13 as a child of the same flow process as every earlier stop: PID 1886470,
  `pdca-pdca flow 854 855 864 897 898 …`, running since 2026-11-09 03:55:49. The pattern from the
  earlier notes holds: when another bundle moves, the flow launches #920's Do in the same sweep.
- **Launch count.** `loop-telemetry.json` now has 14 entries: one `n: 1` (iteration 1) and
  thirteen `n: 2`. Each is one `_do_build_command` call (it appends its entry first,
  `leaves.py:2495`). So iteration 2 has now cost thirteen builder sessions at opus /
  `--effort max`, and every one ended at this stop.
- **#977 and #950 have no build.** #950's brief was rewritten at 14:06:17; it is still PLANNED.

## For the human

Do has nothing to decide here. This bundle can't be built until #976 and #977 are both accepted
and folded into the base. Even if #976 is accepted from the Check running now, #950 and then #977
each still need a full cycle, and then a fold. Until then, every relaunch of #920 ends here.

The choices are yours (I did not touch the flow):

- Stop the flow (PID 1886470) and restart it once #976 and #977 are folded. This also stops the
  other bundles it drives.
- Or let it run and pay one max-effort builder session per relaunch.

Follow-up issues worth filing (same as the earlier stops):

1. Check `Depends on` right before Do launches, so a bundle whose prerequisites are not COMPLETE
   is held instead of built.
2. Do not relaunch a Do that ended with no `patch.diff` unless its inputs changed.

With no `patch.diff`, no Check runs and no `SUMMARY.md` is assembled, so this file (and whatever
the flow logs of the builder's last message) is the only record of these stops.

**Brief defect for the next plan pass (still open).** The brief cites
`results/issue_976/SUMMARY.md:133` for the #976 sign-off text that assigns sibling bundles to
this issue. That file does not exist. The quoted text is at
`results/issue_976/iteration-v1/SUMMARY.md:133` (and in #976's current `brief.md:47`). The
citation should point there.

No `NEEDS-HUMAN external dependency:` line: that marker is for a dependency Plan did not
register. Plan did register this one (`Depends on: 977, 976`); it is a wait on other bundles, not
a missing tool or service.

## Alternatives ruled out

The same five as the earlier stops (full reasoning in the appendix), re-checked against the one
new fact, that #976 is now BUILT:

1. **Build on `f4df6fb` with stand-ins for #976's pieces.** The brief forbids it ("not something
   Do invents"). #976 rewrites the same function (`_do_build_command`, `leaves.py:2487`), so
   stand-ins would compete with whatever #976 lands as.
2. **Build on #976's current `patch.diff` (14:07:40).** It is BUILT, not accepted, and its Check
   can still send it back (three earlier rounds were). #977 has no build at all, and criterion (f)
   needs its `test_builder_sandbox.py`. Check's verify resets to the base the driver gives it
   (`f4df6fb`), where a patch stacked on an unfolded #976 diff would not apply.
3. **Build only the two helpers that do not need #976** (the exact-path helper next to
   `brief.test_files`, `brief.py:181`; the three-state claim helper next to `drive_claim.held`,
   `drive_claim.py:260`). That is adjacent work, not the Success criterion. Any `patch.diff`
   makes the bundle read BUILT and sends a patch that cannot meet (a)–(d) through all of Check.
4. **Write a placeholder `patch.diff`, or any other file meant to make the driver hold this
   bundle.** A file written to steer the driver is the kind of write this issue exists to stop.
5. **Stop or signal the flow process myself.** It belongs to the human and drives other bundles.

## Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## Commit-ready

No target-source edits (`git status --short` in `$PDCA_WORKTREE` is empty at `f4df6fb`), so there
is nothing for the target's formatter or commit hooks to check. This file is the only thing this
launch writes.

## Appendix — the previous `build-notes.md` (54276 bytes, written 13:15), carried unchanged

# Build notes — issue 920, iteration 2: not built (twelfth iteration-2 launch, same stop)

**Result: stopped before building.** No `patch.diff`, no test file, no edits in
`$PDCA_WORKTREE` (`git status --short` there is empty at `f4df6fb`). The bundle stays PLANNED:
the instance's own `state.state` returned PLANNED for `results/issue_920` at this launch.

Every fact below was re-checked at this launch (2026-11-25, 13:12–13:17). Before writing, I read
the previous launch's notes (13:11:25) to decide whether to replace them. They are carried
unchanged in the appendix, so the record of the earlier stops is kept.

## Why this Do stopped

The brief, under *Citations expected*: "Do re-checks each on the base before building, and stops
with a build-notes finding if one does not hold … if one is missing, it is a Plan gap, not
something Do invents." The Success criterion is stated "on #977's folded result", and the C4
verify base is "the folded #976 + #977 result". That base does not exist yet.

- **Base.** `$PDCA_WORKTREE` is detached at `f4df6fbd0cad` ("pdca-integrate: issue_935"). The
  bundle's `stack-base` is `pdca-integration/main-r940f92e39f76` and `stack-base-tip` is
  `f4df6fbd0cad…`, the same commit as every earlier stop. `git log origin/main..HEAD` is the
  folds of #864 (`56a61c9`, `a36826c`), #934 (`1e87081`, `cfe08bb`) and #935 (`f32078d`,
  `f4df6fb`). `git log HEAD..origin/main` is the four secret-guard commits up to `df948a5`, the
  commit the brief's line numbers are on. Neither range has #976 or #977.
- **#976's four interfaces are missing.** `git grep -l` over `template` and `docs` at HEAD finds
  0 files for `EVIDENCE_OWNERS` (interface 1), `DoRefused` (2) and `PDCA_DO_OUTPUT` (3). For (4):
  `_do_build_command` (`template/src/pdca_harness/leaves.py:2487`) runs `_record_loop_attempt`
  (`:2495`), `worktree.ensure` (`:2499`), the first `_build_prompt` (`:2545`), then
  `_invoke_leaf_resilient` (`:2557`) inside a `try` (`:2555`) whose only handler is
  `except OSError` (`:2565`). There is no pre-launch listing, no `finally`, no `BaseException`
  path, no refusal line and no output directory.
- **#977 is missing.** `git grep -l 'ran unconfined'` over `template` and `docs` finds 0 files.
- **Criterion (f) names two tests that do not exist on the base:**
  `template/tests/test_evidence_provenance.py` (#976) and `template/tests/test_builder_sandbox.py`
  (#977). `test_check_resume.py`, `test_gate_logs.py` and `test_cycle_evidence.py` exist.
- **The prerequisites are not done.** Read with the instance's own `state.state` and
  `brief.depends_on` (`pdca-pdca-0.59/.venv`, read-only):

  | Bundle | `depends_on` | `state.state` | Notes |
  |---|---|---|---|
  | #920 | `['977', '976']` | PLANNED | this bundle |
  | #976 | `[]` | PLANNED | sent back at 13:06:15; last round archived in `iteration-v3/`; no top-level `SUMMARY.md` |
  | #977 | `['976', '950']` | PLANNED | `brief.md` (2026-11-24 01:05) and plan advisories only |
  | #950 | `[]` | PLANNED | `brief.md` only |

## What changed since the previous stop (13:11:25)

Nothing that affects this bundle: #976, #977 and #950 have not moved. One other bundle did, and
that is what started this launch.

- 13:11:25 — the previous launch wrote its stop notes.
- 13:11:46 — the driver archived #936's round to `results/issue_936/iteration-v3/` and rewrote
  its `brief.md`. In the same second it appended entry 13 to #920's `loop-telemetry.json` and
  started this builder (PID 35648, started 13:11:46). That is 21 seconds after the previous stop.
- 13:12:19 — #931's Do started (its `loop-telemetry.json` and `rubric-snapshot.md`).

This builder's parent is the same flow process as the earlier stops: PID 1886470,
`pdca-pdca flow 854 855 864 897 898 …`, running since 2026-11-09 03:55:49.

`loop-telemetry.json` now has 13 entries: one `n: 1` (iteration 1) and twelve `n: 2`. Each is one
`_do_build_command` call (it appends the entry first, `leaves.py:2495`), so one builder session at
opus / `--effort max`.

## For the human

Do has nothing to decide here. Every launch before #976 and #977 are accepted and folded into the
base ends at this stop. What has to happen first: #976 needs another Do, Check and sign-off;
#950 and then #977 each need a full cycle; then a fold. Signing off #976 alone does not unblock
#920.

The choices are yours (I did not touch the flow):

- Stop the flow (PID 1886470) and restart it once #976 and #977 are accepted and folded. This
  also stops the other bundles it is driving.
- Or let it run and pay one max-effort builder session per relaunch. The two relaunches I checked
  each came in the same second another bundle was sent back to Plan: 13:06:15 (#931 and #976)
  and 13:11:46 (#936). With several bundles cycling, that can happen many more times.

Two follow-up issues are worth filing (same as the earlier stops):

1. Check `Depends on` right before Do launches, so a bundle whose prerequisites are not COMPLETE
   is held instead of built.
2. Do not relaunch a Do that ended with no `patch.diff` unless its inputs changed.

**Brief defect for the next plan pass (still open).** The brief cites
`results/issue_976/SUMMARY.md:133` for the #976 sign-off text that assigns sibling bundles to
this issue. #976 has no top-level `SUMMARY.md`. `grep -rn` finds the quoted text at
`results/issue_976/iteration-v1/SUMMARY.md:133`. The citation should point there.

No external-dependency marker line: that marker is for a dependency Plan did not register, and
Plan did register this one (`Depends on: 977, 976`). With no `patch.diff`, no Check runs and no
`SUMMARY.md` is assembled, so this file is how the finding reaches you.

## Alternatives ruled out

Same as the previous launch, re-checked against this launch's facts:

1. **Build on `f4df6fb` with stand-ins for #976's pieces.** The brief forbids it ("not something
   Do invents"). #976 rewrites the same function (`_do_build_command`, `leaves.py:2487`), so
   stand-ins would compete with #976's accepted versions.
2. **Build on #976's last `patch.diff` (`results/issue_976/iteration-v3/patch.diff`).** That
   round was sent back at 13:06:15, so its interfaces can still change. #977 has no build at all,
   and criterion (f) needs its `test_builder_sandbox.py`. Check's verify resets to the base the
   driver gives it (`f4df6fb`), where a patch stacked on an unfolded #976 diff would not apply.
3. **Build only the two helpers that do not need #976** (the exact-path helper next to
   `brief.test_files`, `brief.py:181`; the three-state claim helper next to `drive_claim.held`,
   `drive_claim.py:260`). That is adjacent work, not the Success criterion. Any `patch.diff`
   makes the bundle read BUILT and sends a patch that cannot meet (a)–(d) through all of Check.
4. **Write a placeholder `patch.diff`, or any other file meant to make the driver hold this
   bundle.** A file written to steer the driver is the kind of write this issue exists to stop.
5. **Stop or signal the flow process myself.** It belongs to the human and drives other bundles.

## Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? No: there is no fix to revert and no test to run.
- (b) Production path? No: no production code changed.
- (c) Fixture includes the fault? No: there is no fixture.

The Success criterion does not hold, and nothing here claims it does.

## Commit-ready

No target-source edits (`git status --short` in `$PDCA_WORKTREE` is empty at `f4df6fb`), so there
is nothing for the target's formatter or commit hooks to check. This file is the only thing this
launch writes.

## Appendix — the previous `build-notes.md` (46511 bytes, written 13:11:25), carried unchanged

# Build notes — issue 920, iteration 2: not built (eleventh iteration-2 launch, same stop)

**Result: stopped before building.** No `patch.diff`, no test file, no edits in
`$PDCA_WORKTREE` (`git status --short` there is empty at `f4df6fb`). The bundle stays PLANNED:
it has no `patch.diff` and no close marker (`state.py:360`) and an authored brief, so
`state.state` returns PLANNED (`state.py:375`).

## Why this Do stopped

The brief tells Do to stop here. Under *Citations expected* it lists four #976 interfaces and
says "Do re-checks each on the base before building, and stops with a build-notes finding if
one does not hold … if one is missing, it is a Plan gap, not something Do invents." Its
*Ordering note* says "Wait for #977 (human, 2026-11-25)". The Success criterion is stated "on
#977's folded result", and the C4 verify base is "the folded #976 + #977 result". That base
does not exist yet.

Re-checked at this launch (2026-11-25, 13:06–13:12):

- **Base.** `$PDCA_WORKTREE` is detached at `f4df6fb` ("pdca-integrate: issue_935"). The
  bundle's `stack-base` is `pdca-integration/main-r940f92e39f76`, `stack-base-tip`
  `f4df6fbd0cad…`. Same commit as every earlier stop. `git log origin/main..HEAD` is the folds
  of #864 (`56a61c9`, `a36826c`), #934 (`1e87081`, `cfe08bb`) and #935 (`f32078d`, `f4df6fb`);
  `git log HEAD..origin/main` is the 4 secret-guard commits up to `df948a5`, the commit the
  brief's line numbers are on.
- **#976's four interfaces are all missing.** `git grep -l` at HEAD over `template` and `docs`
  matches 0 files for `EVIDENCE_OWNERS` (1), `DoRefused` (2) and `PDCA_DO_OUTPUT` (3).
  `_do_build_command` (def `leaves.py:2487`) still runs `_record_loop_attempt` (`:2495`) →
  `worktree.ensure` (`:2499`) → first `_build_prompt` (`:2545`) → `prompt_for` (`:2548`) →
  `_invoke_leaf_resilient` (`:2557`) inside one `try` (`:2555`) whose only handler is
  `except OSError` (`:2565`). No pre-launch listing (4), no `finally`, no `BaseException` path,
  no refusal line, no output directory: the builder still writes straight into the bundle
  (`_build_prompt`, `leaves.py:2615-2616`). Two near-name hits are unrelated:
  `drive_claim.Refusal` (`drive_claim.py:155`) is a flow run refusing a bundle another run
  holds, and "sandbox" at `leaves.py:2974` is the Check reviewer's temp directory.
- **#977 is missing.** `ran unconfined` matches 0 files. `[leaves.sandbox]` configures the
  Check leaves only (`config.py:221-247`, `:660-674`); there is no builder sandbox key.
- **Two of the five tests criterion (f) says must "pass unmodified" do not exist:**
  `template/tests/test_evidence_provenance.py` (#976) and `template/tests/test_builder_sandbox.py`
  (#977). `test_check_resume.py`, `test_gate_logs.py` and `test_cycle_evidence.py` are present.
- **The prerequisites are not done.** Read at 13:08 with the instance's own `state.state` and
  `brief.depends_on` (`pdca-pdca-0.59/src`, read-only):

  | Bundle | `depends_on` | `state.state` | What is in it |
  |---|---|---|---|
  | #920 | `['977', '976']` | PLANNED | `brief.md` 03:25 |
  | #976 | `[]` | PLANNED | `brief.md` rewritten 13:06:15; last round archived to `iteration-v3/` 13:06:15 |
  | #977 | `['976', '950']` | PLANNED | `brief.md` (11-24 01:05) and plan advisories only |
  | #950 | `[]` | PLANNED | `brief.md` only (11-12) |

## What changed since the previous stop (its notes were written 07:09:08)

1. **#976 went back to PLANNED at 13:06:15.** The 07:09 notes found it AWAITING_SIGNOFF. At
   13:06:15 its round (`SUMMARY.md`, gate and review files, `patch.diff`,
   `test_evidence_provenance.py`) was archived to `results/issue_976/iteration-v3/` and its
   `brief.md` was rewritten, in the same second. It is not accepted and not in any base. It now
   needs another Do, Check and sign-off.
2. **The flow relaunched #920's Do in that same second, and not #976's.** This builder (PID
   4157350) started at 13:06:15 as a child of the same flow process as every earlier stop (PID
   1886470, `pdca-pdca flow 854 855 864 897 898 …`, running since 2026-11-09 03:55:49). At
   13:09:32 it was that process's only child. #976's `loop-telemetry.json` was last written at
   06:00:01, so no Do had started on #976 since it was sent back. Lane l0's owner file names
   `issue_920` (13:06:15); lane l1's still names `issue_976` from 06:35:55. I did not read the
   flow code at this launch, so I can't say why it picked #920.
3. **#977 and #950 have not moved.**
4. **Launch count.** `loop-telemetry.json` has 12 entries: one `n: 1` (iteration 1) and eleven
   `n: 2`. Each `_do_build_command` call appends one before anything else (`leaves.py:2495`).

## For the human

Do has nothing to decide here. Every launch before #976 and #977 are accepted and folded ends
at this stop. The choices are the same as before:

- Stop the flow (PID 1886470) and restart it once #976 and #977 are both accepted and folded
  into the base. This also stops the other bundles that flow is driving.
- Or let it run, and pay one builder session (opus, `--effort max`) per round that can only end
  here. The pattern held again: when another bundle moved (this time #976 being sent back at
  13:06:15), the flow launched #920's Do in the same second.

The wait is longer than it was at 07:09: #976 needs another Do, Check and sign-off; #950 and
then #977 each need a full cycle; then a fold. Signing off #976 alone does not unblock #920.

The two follow-up issues from the earlier notes still stand: re-check `Depends on` right before
Do (next to `plan_policy.evaluate`, `driver.py:56` in the running copy), and drop a bundle whose
beat made no progress from the rest of the sweep.

**Brief defect for the next plan pass (still open).** The brief cites
`results/issue_976/SUMMARY.md:133` for the #976 sign-off text that assigns sibling bundles to
this issue. #976 has no top-level `SUMMARY.md` now. `grep -rn` finds the quoted text at
`results/issue_976/iteration-v1/SUMMARY.md:133`. Point the citation there.

These notes carry no external-dependency marker line, for the same reason as the last two
launches: that marker is for a dependency Plan did not register, and Plan did register this one
(`Depends on: 977, 976`). Without a `patch.diff` no Check runs and no `SUMMARY.md` is
assembled, so this file is how the finding reaches you either way.

## Alternatives ruled out (re-checked against the new facts)

1. **Build #920 on `f4df6fb` with stand-ins for #976's pieces.** The brief forbids it ("not
   something Do invents"). #976 and #920 both rewrite `_do_build_command` (`leaves.py:2487`), so
   stand-ins would compete with #976's accepted versions.
2. **Build on #976's last `patch.diff` (`iteration-v3/patch.diff`).** That round was just sent
   back, so its interface can still change. #977, which changes the same Do launch code, has no
   build, and criterion (f) needs its `test_builder_sandbox.py`. Check's verify resets to the
   base the driver gives it (`f4df6fb`), where a patch stacked on an unfolded #976 diff would
   not apply.
3. **Build only the two helpers that don't need #976** (the exact-path helper next to
   `brief.test_files`, `brief.py:181`; the three-state claim helper next to `drive_claim.held`,
   `drive_claim.py:260`). That is adjacent work, not the Success criterion. Any `patch.diff`
   makes the bundle read BUILT (`state.py:360`, `:377`) and sends a patch that cannot meet
   (a)–(d) through the whole Check beat.
4. **Write a placeholder `patch.diff` to reach the #341 dependency halt, or any other file meant
   to make the driver hold this bundle.** A file written to steer the driver is the kind of
   write this issue exists to stop.
5. **Stop or signal the flow process myself.** It is the human's, and it drives other bundles.

## Self-refutation (a) / (b) / (c)

No fix and no test were written, so none of the three can be answered yes:

- (a) Genuine red? Not applicable: no fix to revert, no test to run.
- (b) Production path? Not applicable.
- (c) Fixture includes the fault? Not applicable.

The Success criterion does not hold, and nothing here claims it does.

## Commit-ready

No target-source edits: `git status --short` in `$PDCA_WORKTREE` is empty at `f4df6fb`, so there
is nothing for the target's formatter or commit hooks to check. This file is the only thing this
launch writes.

## Appendix — the previous `build-notes.md` (36574 bytes, written 07:09:08), carried unchanged

The bundle is not tracked in git (`git status` in the instance shows `?? results/issue_920/`),
so overwriting the previous notes would lose them. They follow as they were, each line prefixed
with `> `. The running copy matches the marker only after trimming spaces, `-` and `*` from the
start of a line (`assemble.py:961-963`), so no `> `-prefixed line is read as this launch's
marker. They carry the earlier launches' notes in their own appendix.


> # Build notes — issue 920, iteration 2: not built (tenth iteration-2 launch, same stop)
>
> **Result: stopped before building.** No `patch.diff`, no test file, no edits in
> `$PDCA_WORKTREE`. The bundle stays PLANNED (base `state.state`: no `patch.diff` and no close
> marker, `state.py:360`; an authored brief then reads PLANNED, `state.py:375`).
>
> ## Why this Do stopped
>
> Same reason as the nine launches before it. The brief's *Citations expected* lists four #976
> interfaces and says "Do re-checks each on the base before building, and stops with a
> build-notes finding if one does not hold … if one is missing, it is a Plan gap, not something
> Do invents." The *Ordering note* says "Wait for #977 (human, 2026-11-25)". The Success
> criterion ("on #977's folded result") and the C4 verify base ("the folded #976 + #977 result")
> both need a base that does not exist yet.
>
> Re-checked at this launch (2026-11-25, from 07:06:38):
>
> - **Base.** `$PDCA_WORKTREE` is detached at `f4df6fb` ("pdca-integrate: issue_935"),
>   `git status --short` is empty. The bundle's `stack-base` is
>   `pdca-integration/main-r940f92e39f76`, `stack-base-tip` `f4df6fbd0cad…`. Same commit as
>   every earlier stop. `git merge-base f4df6fb origin/main` is `43b112c`; the base is that plus
>   the folds of #864, #934 and #935, and it lacks the 4 secret-guard commits up to `df948a5`
>   (the commit the brief's line numbers are on).
> - **#976's four interfaces are all still missing.**
>   `git grep -l -E 'EVIDENCE_OWNERS|DoRefused|PDCA_DO_OUTPUT|ran unconfined' HEAD -- template docs`
>   matches 0 files. None of the 33 local and remote refs in this clone has `EVIDENCE_OWNERS`
>   or `PDCA_DO_OUTPUT` under `template`. `_do_build_command` (def `leaves.py:2487`) still goes
>   `_record_loop_attempt` (`:2495`) → `worktree.ensure` (`:2499`) → first `_build_prompt`
>   (`:2545`) → `prompt_for` (`:2548`) → `_invoke_leaf_resilient` (`:2557`) inside one `try`
>   whose only handler is `except OSError` (`:2565`): no pre-launch listing, no `finally`, no
>   `BaseException` path, no refusal line, no output directory.
> - **#977 is still missing**, and both peer tests that criterion (f) says must "pass
>   unmodified" are absent: `template/tests/test_evidence_provenance.py` (#976) and
>   `template/tests/test_builder_sandbox.py` (#977).
> - **The prerequisites are not done.** Read with the base's own `brief.depends_on` and
>   `state.state` (imported from `$PDCA_WORKTREE/template/src` under `python3 -B`, read-only):
>
>   | Bundle | `depends_on` | `state.state` | What is in it |
>   |---|---|---|---|
>   | #920 | `['977', '976']` | PLANNED | `brief.md` 03:25 |
>   | #976 | `[]` | **AWAITING_SIGNOFF** | `SUMMARY.md` written 07:06:38; adversary advisory 07:04, code-review advisory 07:06 |
>   | #977 | `['976', '950']` | PLANNED | `brief.md` (11-24 01:05) and plan advisories only |
>   | #950 | `[]` | PLANNED | `brief.md` only (11-12) |
>
> ## What changed since the previous stop (its notes were written 06:59)
>
> 1. **#976 moved from CHECKED to AWAITING_SIGNOFF.** Its `SUMMARY.md` appeared at 07:06:38.
>    It now waits for your sign-off. It is not accepted and is not folded into any base.
> 2. **#977 and #950 have not moved.** Even after #976 is accepted, #920 still can't be built:
>    #977 needs #950 through a full cycle, then its own Do, Check and sign-off, then a fold.
> 3. **One more launch.** `loop-telemetry.json` now has 11 entries: one `n: 1` and ten `n: 2`.
>    This builder (PID 3231938) started at 07:06:38, the same second #976's `SUMMARY.md` was
>    written, as a child of the same flow process as the earlier stops (PID 1886470,
>    `pdca-pdca flow 854 855 864 897 898 …`, running since 2026-11-09 03:55:49). That fits the
>    reading in the earlier notes: when any bundle moves in a round, the next round launches
>    #920's Do again.
>
> ## For the human
>
> Do has nothing to decide here. The options are the same as in the notes below: stop the flow
> (PID 1886470) and restart it once #976 and #977 are both accepted and folded, or let it run and
> pay for one builder session (opus, `--effort max`) per round that can only end here. Signing
> off #976 alone does not unblock this bundle (see item 2 above). The two follow-up issues in
> the earlier notes still stand: re-check `Depends on` right before Do, and drop a bundle whose
> beat made no progress from the rest of the sweep.
>
> **Brief defect for the next plan pass (updated).** The brief cites
> `results/issue_976/SUMMARY.md:133` for the #976 sign-off text that assigns sibling bundles to
> this issue. The 05:27 notes found that file missing. It exists again now, but it is #976's new
> round's summary (152 lines), and the quoted text ("the unconfined cases go to #920") is not in
> it. `grep -n` finds the quote at `results/issue_976/iteration-v1/SUMMARY.md:133`. The next
> plan pass should point the citation there.
>
> No `NEEDS-HUMAN external dependency` marker, for the reason the 06:59 notes give: Plan did
> register this prerequisite (`Depends on: 977, 976`), and without a `patch.diff` no Check
> `SUMMARY.md` is assembled, so the finding reaches you through this file either way.
>
> ## Alternatives ruled out (re-checked against the new facts)
>
> 1. **Build #920 on `f4df6fb` with stand-ins for #976's pieces.** The brief forbids it ("not
>    something Do invents"), and #976 and #920 both rewrite `_do_build_command`
>    (`leaves.py:2487`), so stand-ins would compete with #976's accepted versions.
> 2. **Build on #976's current `patch.diff`, now that it is AWAITING_SIGNOFF.** It is still not
>    accepted, so its interface can still change at sign-off. #977, which changes the same Do
>    launch code, has no build at all, and criterion (f) needs its `test_builder_sandbox.py`.
>    Check's verify resets to the base the driver gives it (`f4df6fb` here), so a patch stacked
>    on #976's unfolded diff would not even apply there.
> 3. **Build only the two helpers that don't need #976** (the exact-path helper next to
>    `brief.test_files`, `brief.py:181`; the three-state claim helper next to
>    `drive_claim.held`, `drive_claim.py:260`). That is adjacent work, not the Success
>    criterion. Any `patch.diff` makes the bundle read BUILT (`state.py:360`, `:377`) and sends
>    a patch that cannot meet (a)–(d) through the whole Check beat.
> 4. **Write a placeholder `patch.diff` to reach the #341 dependency halt.** A file written to
>    steer the driver is the kind of write this issue exists to stop.
>
> ## Self-refutation (a) / (b) / (c)
>
> No fix and no test were written, so none of the three applies:
>
> - (a) Genuine red? Not applicable: nothing to revert, no test to run.
> - (b) Production path? Not applicable.
> - (c) Fixture includes the fault? Not applicable.
>
> The Success criterion does not hold, and nothing here claims it does.
>
> ## Commit-ready
>
> No target-source edits: `git status --short` in `$PDCA_WORKTREE` is empty at `f4df6fb`, so
> there is nothing for the target's formatter or commit hooks to check. This file is the only
> thing this launch writes.
>
> ## Appendix — the previous `build-notes.md` (28461 bytes, written 06:59), carried unchanged
>
> The bundle is not tracked in git, so overwriting the previous notes would lose them. They follow
> as they were, with each line prefixed by `> ` so that none of their lines counts as this
> launch's own marker. They carry the earlier launches' notes in their own appendix.
>
>
> > # Build notes — issue 920, iteration 2: not built (ninth iteration-2 launch, same stop)
> >
> > **Result: stopped before building.** No `patch.diff`, no test file, no edits in
> > `$PDCA_WORKTREE`. The bundle stays PLANNED (`state.state`: no `patch.diff` and no close
> > marker, base `state.py:360`; an authored brief then reads PLANNED, `state.py:375`).
> >
> > ## Why this Do stopped
> >
> > The brief requires the stop. *Citations expected* lists four #976 interfaces and says "Do
> > re-checks each on the base before building, and stops with a build-notes finding if one does
> > not hold … if one is missing, it is a Plan gap, not something Do invents." The *Ordering note*
> > says "Wait for #977 (human, 2026-11-25)". The Success criterion ("on #977's folded result") and
> > the C4 verify base ("the folded #976 + #977 result") both need a base that does not exist yet.
> >
> > Re-checked at this launch (2026-11-25, 06:55–07:00):
> >
> > - **Base.** `$PDCA_WORKTREE` is detached at `f4df6fb` ("pdca-integrate: issue_935"), the same
> >   commit as the earlier stops. The bundle's `stack-base` is `pdca-integration/main-r940f92e39f76`
> >   and `stack-base-tip` is `f4df6fbd0cad…`. `git status --short` is empty.
> > - **#976's four interfaces are all still missing.** `git grep -l` at HEAD over `template` and
> >   `docs` matches 0 files for `EVIDENCE_OWNERS` (1), `DoRefused` (2) and `PDCA_DO_OUTPUT` (3).
> >   `_do_build_command` (def `leaves.py:2487`) has one `try` (`leaves.py:2555`) whose only
> >   handler is `except OSError` (`leaves.py:2565`): no `finally`, no `BaseException` path, no
> >   refusal line, and no pre-launch listing (4) — no `hashlib`, `sha256`, `iterdir`, `rglob` or
> >   `os.walk` anywhere in `leaves.py:2487-2584`. `do_build` still catches `Exception` only
> >   (`leaves.py:2424`). `template/tests/test_evidence_provenance.py` does not exist.
> > - **#977 is still missing.** `ran unconfined` matches 0 files, and
> >   `template/tests/test_builder_sandbox.py` does not exist.
> > - **No other ref has #976's code.** No local or remote branch in this clone has
> >   `EVIDENCE_OWNERS` or `PDCA_DO_OUTPUT` under `template`.
> > - **The prerequisites are not done.** Read with the base's own `brief.depends_on` and
> >   `state.state` (imported from `$PDCA_WORKTREE/template/src` under `python3 -B`, read-only):
> >
> >   | Bundle | `depends_on` | `state.state` | What is in it (mtimes today) |
> >   |---|---|---|---|
> >   | #920 | `['977', '976']` | PLANNED | `brief.md` 03:25:28 |
> >   | #976 | `[]` | **CHECKED** | `patch.diff` 06:17:28, `check-gates.json` 06:40:43, `check-review.md` 06:46:19, adversary memory still growing at 06:56:40; no `SUMMARY.md` |
> >   | #977 | `['976', '950']` | PLANNED | `brief.md` 01:05:58 and plan advisories only |
> >   | #950 | `[]` | PLANNED | `brief.md` only |
> >
> > ## What changed since the previous stop (its notes were written 06:30:25)
> >
> > 1. **#976 moved from BUILT to CHECKED.** Its rebuild finished, its gates ran, the reviewer
> >    wrote its review, and an adversary session was still running during this launch. It has no
> >    `SUMMARY.md`, so it is not signed off, and nothing has folded it into a base.
> > 2. **#977 has not moved.** It is PLANNED and waits on #976 and #950; #950 is PLANNED with only a
> >    brief. So the base this brief needs is at least three accepted cycles away (#976's sign-off,
> >    then #950 and #977 each through Do, Check and sign-off), plus a fold.
> > 3. **One more launch.** `loop-telemetry.json` now has 10 entries: one `n: 1` and nine `n: 2`.
> >    This builder (PID 3047406, started 06:55:10) is a child of the same flow process as the
> >    earlier stops: PID 1886470, `pdca-pdca flow 854 855 864 897 898 …`, running since
> >    2026-11-09 03:55:49. It started about 25 minutes after the previous notes were written; at
> >    05:22 the gap was 17 seconds.
> >
> > ## For the human
> >
> > Do has nothing to decide here. Your options are the ones in the notes below (§5 of the 06:30
> > notes; "What the human can do" in the 05:27 notes): stop the flow and restart it once #976 and
> > #977 are accepted, or let it run and pay for one builder session (opus, `--effort max`) per
> > round that can only end here. The two follow-up issues named there still stand: re-check
> > `Depends on` right before Do, and drop a bundle whose beat made no progress from the rest of the
> > sweep. I did not re-read the flow code at this launch.
> >
> > No `NEEDS-HUMAN external dependency` marker in these notes. The 06:30 notes used one and the
> > 05:27 notes did not. I left it out because the marker is for a dependency Plan did not register,
> > and Plan did register this one (`Depends on: 977, 976`). It makes no difference mechanically: in
> > the running copy the marker is read only by Check's `SUMMARY.md` assembly (`assemble.py:425`,
> > via `_declared_external_deps`, `assemble.py:947`) and by the #341 dependency halt, which runs
> > only once the bundle is BUILT (`driver.py:76-85`). Without a `patch.diff` neither runs, so the
> > finding reaches you only through this file either way.
> >
> > ## Alternatives ruled out (re-checked against the new facts)
> >
> > 1. **Build #920 on `f4df6fb` with stand-ins for #976's pieces.** The brief forbids it ("not
> >    something Do invents"), and #976 and #920 both rewrite `_do_build_command`
> >    (`leaves.py:2487`), so stand-ins would compete with #976's accepted versions.
> > 2. **Build on #976's current `patch.diff`.** #976 is CHECKED, not accepted, and its Check was
> >    still running during this launch, so its interface can still change. #977, which changes the
> >    same Do launch code, has no build at all, and the human's ordering note says to wait for it.
> > 3. **Build only the two helpers that don't need #976** (the exact-path helper next to
> >    `brief.test_files`, `brief.py:181`; the three-state claim helper next to `drive_claim.held`,
> >    `drive_claim.py:260`). That is adjacent work, not the Success criterion. Any `patch.diff`
> >    makes the bundle read BUILT (`state.py:360`, `:377`) and sends a patch that cannot meet
> >    (a)–(d) through the whole Check beat.
> > 4. **Write a placeholder `patch.diff` to reach the #341 dependency halt.** A file written to
> >    steer the driver is the kind of write this issue exists to stop.
> >
> > ## Self-refutation (a) / (b) / (c)
> >
> > No fix and no test were written, so none of the three applies:
> >
> > - (a) Genuine red? Not applicable: nothing to revert, no test to run.
> > - (b) Production path? Not applicable.
> > - (c) Fixture includes the fault? Not applicable.
> >
> > The Success criterion does not hold, and nothing here claims it does.
> >
> > ## Commit-ready
> >
> > No target-source edits: `git status --short` in `$PDCA_WORKTREE` is empty at `f4df6fb`, so
> > there is nothing for the target's formatter or commit hooks to check. This file is the only
> > thing this launch writes.
> >
> > ## Appendix — the previous `build-notes.md` (20728 bytes, written 06:30:25), carried unchanged
> >
> > The bundle is not tracked in git, so overwriting the previous notes would lose them. They follow
> > as they were, with each line prefixed by `> ` so that none of their lines counts as this
> > launch's own marker: `_declared_external_deps` strips only whitespace and leading `-` / `*`
> > before matching (`assemble.py:961`, running copy). They carry the 05:27 notes in their own
> > appendix. Their target anchors are on `f4df6fb`, the same commit as this launch.
> >
> > > # Build notes — issue 920, iteration 2 (Do on base `f4df6fb`)
> > >
> > > **Result: stopped before building. No `patch.diff`, no test file.** The bundle stays PLANNED.
> > >
> > > The brief makes this stop mandatory. Under *Citations expected* it lists four #976 interfaces
> > > and says: "Do re-checks each on the base before building, and stops with a build-notes finding
> > > if one does not hold … if one is missing, it is a Plan gap, not something Do invents." On the
> > > base this Do was given, all four are missing, and #977's builder sandbox is missing too.
> > >
> > > NEEDS-HUMAN external dependency: folded #976 + #977 base — the Success criterion (a)–(f), the named test `template/tests/test_do_input_hold.py` and the C4 verify base (`$PDCA_VERIFY_BASE` = "the folded #976 + #977 result") all sit on #976's refusal model and #977's builder sandbox; neither is on `f4df6fb`, so no patch or test could be built without inventing them.
> > >
> > > ## 1. The base this Do was given
> > >
> > > - `$PDCA_WORKTREE` = `/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`, detached HEAD at `f4df6fb`
> > >   ("pdca-integrate: issue_935"). The bundle's `stack-base` is
> > >   `pdca-integration/main-r940f92e39f76`, `stack-base-tip` `f4df6fbd0cad…`.
> > > - `git log --oneline 43b112c..f4df6fb` is the folds of #864 (`56a61c9`, `a36826c`), #934
> > >   (`1e87081`, `cfe08bb`) and #935 (`f32078d`, `f4df6fb`). No #976 or #977 commit. No local or
> > >   remote branch in this clone has #976's code either: `git grep -q -E
> > >   'EVIDENCE_OWNERS|PDCA_DO_OUTPUT'` over every `refs/heads` and `refs/remotes` ref matched
> > >   nothing.
> > > - For the record, `f4df6fb` is also not `origin/main` @ `df948a5` (the commit the brief's line
> > >   numbers are on): `df948a5` is not an ancestor, and `git log f4df6fb..df948a5` lists 4
> > >   secret-guard commits (`40d3dcb`, `98a32af`, `2024ac5`, `df948a5`) that are not in it.
> > >
> > > ## 2. The four #976 interfaces, checked on `f4df6fb`
> > >
> > > | # | Brief assumes | On `f4df6fb` |
> > > |---|---|---|
> > > | 1 | `state.EVIDENCE_OWNERS` maps each later-beat name to its owning beat | **Missing.** `git grep EVIDENCE_OWNERS HEAD -- template/src template/tests docs` → no match. `state.py`'s module-level tables are `DOWNSTREAM_OF_BRIEF` (`state.py:121`), `DOWNSTREAM_GLOBS` (`state.py:164`) and `CYCLE_EVIDENCE_ONLY` (`state.py:183`): archive lists, not a name → owning-beat table. |
> > > | 2 | Do refuses with one `json.dumps`-escaped stderr line and a `DoRefused`-style raise, on a `BaseException` path | **Missing.** `_do_build_command` (`leaves.py:2487-2582`) has no `try/finally`; its only handler is `except OSError` around the launch (`leaves.py:2565`). `do_build`'s capture is `except Exception` (`leaves.py:2424`): it writes `build.error.log` and re-raises; there is no refusal line. `git grep DoRefused` → no match. |
> > > | 3 | A scrub removes builder-written Do outputs; copy-in comes from an output directory (`PDCA_DO_OUTPUT`) | **Missing.** `git grep PDCA_DO_OUTPUT` → no match. The builder writes straight into the bundle (`_build_prompt`: "Produce, in the bundle directory {d}", `leaves.py:2615-2616`), and `_do_residue` / `_report_failed_do` (`leaves.py:2445-2484`) say "nothing deletes it". |
> > > | 4 | A pre-launch listing (name + size + hash) of survivors | **Missing.** `_do_build_command` goes `_record_loop_attempt` (`leaves.py:2495`) → `worktree.ensure` (`leaves.py:2499`) → `_build_prompt` (`leaves.py:2545`) → `_invoke_leaf_resilient` (`leaves.py:2557`) with no listing. The `hashlib.sha256` uses in `leaves.py` are the #541 attempt-residue digests (`leaves.py:1102`, `leaves.py:1149`) and brief digests (`leaves.py:2054`, `leaves.py:4513`). |
> > > | — | #977 builder sandbox ("on #977's folded result, for EVERY Do (sandboxed or not)") | **Missing.** `[leaves.sandbox]` on this base configures the Check leaves only (`config.py:221-247`, `config.py:660-674`); there is no `[leaves.builder] sandbox` key. |
> > >
> > > ## 3. The prerequisites are not done
> > >
> > > Read with the base's own code (`brief.depends_on`, `state.state`, imported from
> > > `$PDCA_WORKTREE/template/src`, read-only against the bundles):
> > >
> > > - `brief.depends_on(results/issue_920/brief.md)` → `['977', '976']`.
> > > - `state.state(results/issue_976)` → **BUILT** (it holds `patch.diff`, `iteration-v1/`,
> > >   `iteration-v2/`; no `check-gates.json`).
> > > - `state.state(results/issue_977)` → **PLANNED** (only `brief.md` and plan advisories).
> > >
> > > So no "folded #976 + #977 result" exists anywhere yet, and the brief's own *Ordering note*
> > > ("Wait for #977 (human, 2026-11-25)") still applies.
> > >
> > > ## 4. What I ruled out, and why
> > >
> > > - **Build #920 on `f4df6fb` with my own versions of #976's pieces.** The brief rules this out
> > >   in so many words ("not something Do invents"). It would also clash in code: #976 and #920
> > >   both change `_do_build_command` (`leaves.py:2487`), so a stand-in owner table, refusal line,
> > >   scrub and listing would conflict with #976's accepted ones, and #920 would be checked
> > >   against my guesses instead of #976's real interface.
> > > - **Build only the parts that don't need #976** — the exact-path helper in `brief.py`
> > >   (criterion (e)) and the three-state claim helper in `drive_claim.py` (part of (c); its
> > >   peers are all present: `held` at `drive_claim.py:260`, `_claim_file` at `drive_claim.py:88`,
> > >   `_contended` at `drive_claim.py:98`, `_PEEK_RETRIES` at `drive_claim.py:112`). Any
> > >   `patch.diff` makes the bundle read BUILT (`state.py:360`), so the full Check beat would run
> > >   on a patch that cannot meet (a)–(d) by construction.
> > > - **Apply #976's unaccepted `patch.diff` from its bundle and build on top.** #976 is not
> > >   accepted (it reads BUILT, on its third attempt, and has not been through Check on it), so
> > >   its interface may still change, and #977 has no patch at all. The brief ties this slice to the *accepted* folded form.
> > > - **Ship an empty or placeholder `patch.diff` to reach the #341 dependency-halt path**
> > >   (`driver.py:85-102`). That path runs only from BUILT, so it needs a patch; a fake patch
> > >   written to trigger a halt is a fabricated artifact.
> > >
> > > ## 5. For the human
> > >
> > > 1. **Don't re-run Do on #920 until #976 and #977 are both accepted and folded into the base its
> > >    worktree is cut from.** Every Do before then hits this same stop. The driver's own record
> > >    says Do has already been launched many times this iteration: `loop-telemetry.json` holds 8
> > >    entries with `n: 2` (claude, opus, effort max) after the single `n: 1` entry. Each
> > >    `_do_build_command` call appends one (`leaves.py:2495`, before `worktree.ensure`), so that
> > >    is 8 Do launches for iteration 2, this one included (some may have died before a builder
> > >    started).
> > > 2. **Worth a look, outside this slice:** this Do came from a `pdca flow` run — the builder's
> > >    environment has `PDCA_FLOW_INHIBITED=1`, which only the flow's re-exec sets
> > >    (`cli.py:443-444`, `cli.py:148`). The flow's dependency hold should have skipped #920: a
> > >    `Depends on` prerequisite that is not COMPLETE goes into `unmet` (`flow.py:813-818`), which
> > >    prints "skipped — prerequisite(s) not ready" (`flow.py:953-955`) and keeps the bundle out
> > >    of `runnable` (`flow.py:986-988`). From inside Do I can't tell whether this run was forced
> > >    past that hold or the hold has a gap; the flow's own stderr for this run would show it.
> > > 3. **No `[[doctor.checks]]` row proposed.** Plan did register this dependency — as
> > >    `Depends on: 977, 976` — and the harness already has the gate for it (the flow hold above;
> > >    `pdca status` shows it through `cli._blocked_by`, `cli.py:1130-1143`). A doctor row that
> > >    greps the target tree for `EVIDENCE_OWNERS` would only duplicate that gate for this one
> > >    slice.
> > > 4. When the base is right, a re-run needs nothing from these notes: the brief already tells
> > >    Do to re-anchor every `path:line` by symbol on the folded base.
> > >
> > > ## 6. Refute-your-own-test check
> > >
> > > No test was shipped, so the three questions have no test to apply to:
> > >
> > > - (a) Genuine red? — n/a: no fix to revert, no test to run.
> > > - (b) Production path? — n/a.
> > > - (c) Fixture includes the fault? — n/a.
> > >
> > > The honest state is "not built, not verified": the Success criterion does not hold, and
> > > nothing here claims it does.
> > >
> > > ## 7. Commit-ready / worktree
> > >
> > > No patch, so there is nothing to format or commit. I made no edits in `$PDCA_WORKTREE`
> > > (`git status` there: clean, HEAD `f4df6fb`).
> > >
> > > ## Appendix — the `build-notes.md` this Do replaced
> > >
> > > The bundle already held a `build-notes.md` (11579 bytes, modified 2026-11-25 05:27) from an earlier
> > > Do launch of this iteration. The builder contract says to read `brief.md` only, so I did not
> > > read it. The bundle is not tracked in git (`git status` in the instance shows
> > > `?? results/issue_920/`), so overwriting it would lose it for good. It is carried below
> > > unchanged, except that each line is prefixed with `> `, so none of its lines can be read as
> > > this Do's own `NEEDS-HUMAN` markers.
> > >
> > > > # Build notes — issue 920: not built (seventh stop on this brief, same reason)
> > > > 
> > > > ## Outcome
> > > > 
> > > > **Not built.** No `patch.diff`, no test file, no edits in the worktree. The bundle stays
> > > > PLANNED: with an authored brief, no `patch.diff` and no close marker, `state.state` returns
> > > > PLANNED (base `state.py:360`, return at `:375`).
> > > > 
> > > > The brief's **Citations expected** lists four #976 interfaces and says Do "re-checks each on
> > > > the base before building, and stops with a build-notes finding if one does not hold … if one
> > > > is missing, it is a Plan gap, not something Do invents." All four are still missing on the
> > > > base, and so is #977's builder sandbox. The success criterion ("on #977's folded result") and
> > > > the C4 base (`$PDCA_VERIFY_BASE` = "the folded #976 + #977 result") both need a base that does
> > > > not exist yet. The brief's ordering note says the same: "Wait for #977 (human, 2026-11-25)".
> > > > 
> > > > **Finding (ordering):** the driver launched Do again before the declared `Depends on: 977, 976`
> > > > were met. `pdca-pdca status` at this launch: `PLANNED issue_920 [blocked-by: 977, 976]`,
> > > > `PLANNED issue_976`, `PLANNED issue_977 [blocked-by: 976, 950]`, `PLANNED issue_950`.
> > > > 
> > > > No `NEEDS-HUMAN external dependency` marker: that marker is for a dependency Plan did not name,
> > > > and Plan did name this one (`Depends on`). The bundle also never reaches Check without a
> > > > `patch.diff`, so no SUMMARY §6 is built from these notes. The human has to read this file to
> > > > see the finding.
> > > > 
> > > > ## The base
> > > > 
> > > > `$PDCA_WORKTREE` = `/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0`, detached at `f4df6fb`
> > > > ("pdca-integrate: issue_935"). The bundle's `stack-base` is `pdca-integration/main-r940f92e39f76`
> > > > and `stack-base-tip` is `f4df6fb`. `git status --short` is empty. Same commit as the last two
> > > > stops. `origin/main` (`df948a5`) is not an ancestor of it (4 commits behind), so the brief's own
> > > > line numbers don't apply directly. Anchors below were found by symbol.
> > > > 
> > > > ## The four #976 interfaces, re-checked on f4df6fb at this launch
> > > > 
> > > > | # | What the brief assumes | On f4df6fb | How checked |
> > > > |---|---|---|---|
> > > > | 1 | `state.EVIDENCE_OWNERS` | missing | `git grep -l EVIDENCE_OWNERS HEAD`: 0 files |
> > > > | 2 | One `json.dumps`-escaped refusal line and a `DoRefused`-style raise on a `BaseException` path | missing | `git grep -l DoRefused HEAD`: 0 files. No `finally` or `BaseException` in `_do_build_command` (`leaves.py:2487-2584`). `do_build` catches `Exception` only (`leaves.py:2424`) |
> > > > | 3 | Scrub of builder-written Do outputs; copy-in from `PDCA_DO_OUTPUT` | missing | `git grep -l PDCA_DO_OUTPUT HEAD`: 0 files |
> > > > | 4 | Pre-launch listing (name + size + hash) of survivors | missing | No `sha256`, `hashlib`, `iterdir`, `rglob` or `os.walk` in `_do_build_command` (`leaves.py:2487-2584`) |
> > > > 
> > > > **#977:** `git grep -l "ran unconfined" HEAD`: 0 files. Both peer tests named in success
> > > > criterion (f) are absent: `template/tests/test_builder_sandbox.py` (#977) and
> > > > `template/tests/test_evidence_provenance.py` (#976).
> > > > 
> > > > ## What changed since the sixth stop (its notes were written 05:22:28)
> > > > 
> > > > 1. **This launch started 17 seconds later**, at 05:22:45 (my process, PID 1920170, child of
> > > >    the flow PID 1886470). `loop-telemetry.json` now has eight entries: `n=1` once
> > > >    (iteration 1), then `n=2` seven times.
> > > > 2. **#936 moved from ITERATE_DO to PLANNED at 05:22:45**, the same second: a new
> > > >    `iteration-v2/` and a rewritten `brief.md` in `results/issue_936/`. That fits the sixth
> > > >    stop's reading: when any bundle progresses in a round, the next round re-launches Do on
> > > >    #920.
> > > > 3. **#920 now holds one of the instance's two lanes while it waits on #976.** The instance has
> > > >    `lanes = 2` (`pdca-pdca-0.59/pdca.toml:44`). During this launch, lane `l0` was owned by
> > > >    `issue_920` (owner file written 05:22:46) and lane `l1` by `issue_931` (05:23:23, #931's Do).
> > > >    #976 was PLANNED with no Do running: its `loop-telemetry.json` was last written at 04:00:47,
> > > >    before it was sent back at 05:17:51. I did not work out why #976 hasn't been launched. I only
> > > >    note the cost: each #920 relaunch spends a lane-turn on a session that can only stop.
> > > > 4. **Why the dependency isn't seen, likely cause (not tested).** The pooled sweep treats every
> > > >    bundle in a wave as eligible because "the wave holds only mutually-independent work
> > > >    (`waves.compute_waves`), so there is no in-wave dependency to gate on" (running
> > > >    `flow.py:532-535`). The same flow process drives #920 and #976 (it sent #976 back at 05:17:51
> > > >    and launched #920's sixth Do in that same second). #920's `Depends on: 977, 976` came with the
> > > >    re-plan (`brief.md` written 2026-11-25 03:25), long after the flow started
> > > >    (2026-11-09 03:55:49). If waves are computed once at flow start, a dependency added by a
> > > >    mid-flow re-plan is never seen by the sweep.
> > > > 5. **Unchanged:** #977's bundle still holds only `brief.md`, its plan-advisory files and
> > > >    `split-lineage.json` (newest 2026-11-24 02:17). #950 holds only `brief.md`. #976 has no
> > > >    `SUMMARY.md`, `patch.diff` or `check-gates.json` at its top level.
> > > > 
> > > > Cost so far: seven builder sessions (opus, `--effort max`) on this brief that could only stop.
> > > > The sixth took about 4.5 minutes (05:17:51 to 05:22:28); this one about 5.
> > > > 
> > > > ## Why it keeps relaunching (re-checked in the running copy, `pdca-pdca-0.59/src/pdca_harness/`)
> > > > 
> > > > - `_running` (`flow.py:520-523`) is true for any state not in `state.HALTED`. PLANNED is not
> > > >   halted.
> > > > - `_beat_sweep_pooled` (`flow.py:559-577`) re-selects every running bundle each round
> > > >   (`flow.py:573`) and keeps looping while ANY bundle progressed (`flow.py:576`, `:609-610`,
> > > >   `:620`). A bundle whose own beat made no progress is not dropped.
> > > > - `_advance_one`'s docstring (`flow.py:511-514`) says a non-progressing bundle "drops out of the
> > > >   sweep". Neither sweep does that: the pooled one re-selects at `:573`, and the serial one
> > > >   re-advances every `_running` bundle each round (`flow.py:552-553`).
> > > > - With `auto_iterate = true` and `max_auto_iters = 3` (`pdca-pdca-0.59/pdca.toml:76-77`), the
> > > >   driver keeps sending halted bundles back into Do+Check. While any of them has budget left,
> > > >   rounds keep coming, and each one re-launches #920's Do.
> > > > 
> > > > ## What the human can do (your call, not Do's)
> > > > 
> > > > 1. **Stop the flow (PID 1886470)** and restart it once #976 and #977 are accepted. This also
> > > >    stops the other lanes' work (#931 is mid-Do on `l1` right now). A fresh run recomputes waves
> > > >    from the current briefs, which carry `Depends on: 977, 976`, so wave admission should hold
> > > >    #920 back. Not tested.
> > > > 2. **Let it run.** Each further launch ends here the same way and changes nothing in the bundle
> > > >    except `loop-telemetry.json` (driver-written), `build.memory.jsonl` (driver-written) and this
> > > >    file. The cost is one builder session and one lane-turn per round.
> > > > 
> > > > Follow-up issues worth filing:
> > > > 
> > > > - Re-check a bundle's `Depends on` before Do, not only when a wave is computed (for example next
> > > >   to `plan_policy.evaluate`, base `driver.py:56`), so a dependency added by a mid-flow re-plan
> > > >   is respected.
> > > > - In both sweeps, a bundle whose beat made no progress should sit out the rest of the sweep, as
> > > >   `_advance_one`'s docstring already claims (running `flow.py:511-514`). Today it is re-advanced
> > > >   every round (`flow.py:573`, `:552-553`).
> > > > 
> > > > ## Alternatives ruled out
> > > > 
> > > > 1. **Build #976's pieces inside this patch** (owner table, refusal, copy-in, scrub, listing).
> > > >    The brief forbids it ("not something Do invents"). It would also be a second, competing
> > > >    version of #976 inside the function #976 rewrites (`_do_build_command`, `leaves.py:2487`).
> > > > 2. **Build on #976's earlier `patch.diff`.** It is not the base, and #976 was sent back to
> > > >    PLANNED at 05:17:51 for a rebuild, so that patch is being replaced. #977, which changes the
> > > >    same Do launch code, has no build at all.
> > > > 3. **Build only the two helpers that don't need #976:** the exact-path helper next to
> > > >    `brief.test_files` (`brief.py:181`) and the three-state claim helper next to
> > > >    `drive_claim.held` (`drive_claim.py:260`). That is adjacent work, not the success criterion,
> > > >    and the brief says stop. The helpers would also be dead code with no caller.
> > > > 4. **Use the #341 external-dependency halt to park the bundle.** This instance has
> > > >    `dependency_halt = true` (`pdca-pdca-0.59/pdca.toml:260`), but the halt runs only at BUILT,
> > > >    which needs a `patch.diff` (base `state.py:360`, `:377`). An empty `patch.diff` would make
> > > >    the state say "Do is done" when nothing was built. The missing piece is also an in-repo
> > > >    prerequisite Plan did name, not a tool, service or topology missing from
> > > >    `External dependencies`. Writing a file mainly so the driver routes the bundle somewhere is
> > > >    the kind of steering this issue exists to stop.
> > > > 5. **Stop or signal the flow process myself.** It is the human's, and it is running other
> > > >    bundles' work.
> > > > 
> > > > ## Brief defect for the next plan pass
> > > > 
> > > > The brief cites `results/issue_976/SUMMARY.md:133` for the #976 sign-off text that assigns
> > > > sibling bundles to this issue. That file does not exist now (re-checked at this launch): #976
> > > > was archived to `iteration-v2/` at 05:17:51 and has no top-level `SUMMARY.md`. The quote most
> > > > likely sits in one of #976's `iteration-v*/SUMMARY.md` archives. I did not open them (Do reads
> > > > the brief only), so the line is unconfirmed. The next plan pass should point the citation at the
> > > > archive that holds the quote. The brief's line numbers are on `df948a5`; whoever builds this
> > > > should re-anchor by symbol on the folded #976 + #977 base, as the brief already says.
> > > > 
> > > > ## Anchors on f4df6fb, found by symbol (re-checked at this launch)
> > > > 
> > > > For whoever builds this once the base is right. They will move when #976 and #977 land.
> > > > 
> > > > | Symbol | Brief (df948a5) | f4df6fb |
> > > > |---|---|---|
> > > > | `leaves._do_build_command` | `leaves.py:2480` | def `leaves.py:2487` |
> > > > | `_record_loop_attempt` call / `worktree.ensure` call | — | `:2495` / `:2499` (def `:2355`) |
> > > > | first `_build_prompt` call | — | `:2545` |
> > > > | `prompt_for` | `:2541-2546` | `:2548` |
> > > > | launch (`_invoke_leaf_resilient`) | `:2550` | `:2557` |
> > > > | `_build_prompt` | `:2578` | def `:2585` |
> > > > | `do_build` / its `except Exception` | `:2401` (stub return) | def `:2394` / `:2424` |
> > > > | `_do_residue` | `:2442` | def `:2445` |
> > > > | `_stub_build` | `:2668` | def `:2674` |
> > > > | `ensure_notes` | `:1356` | def `:1353` |
> > > > | `_resolved_builder_family` | `:3618` | def `:4248` |
> > > > | `sources.seed` | `sources.py:46` | `sources.py:46` |
> > > > | `drive_claim._claim_file` / `_contended` / `_PEEK_RETRIES` / `class Run` / `held` | `:260-292` (`held`) | `:88` / `:98` / `:112` / `:164` / `:260` |
> > > > | `brief.test_files` | `brief.py:181-193` | `brief.py:181` |
> > > > | `state.state` / no-patch check / PLANNED / BUILT | `state.py:348` | def `:348` / `:360` / `:375` / `:377` |
> > > > 
> > > > Every reader the brief says this slice protects is present on `f4df6fb`, and nothing on
> > > > `f4df6fb` puts their files back after Do. The defect is real on this base. It just can't be
> > > > fixed here the way the brief specifies.
> > > > 
> > > > ## Self-refutation (a) / (b) / (c)
> > > > 
> > > > No fix and no test were written, so none of the three can be answered yes:
> > > > 
> > > > - (a) Genuine red? Not applicable: nothing to revert, no test to run.
> > > > - (b) Production path? Not applicable.
> > > > - (c) Fixture includes the fault? Not applicable.
> > > > 
> > > > Nothing here claims the success criterion holds. It does not hold.
> > > > 
> > > > ## Commit-readiness
> > > > 
> > > > No target-source edits: `git status --short` in the worktree is empty at `f4df6fb`, so there is
> > > > nothing for the target's formatter or commit hooks to check. This file is the only thing this
> > > > launch leaves in the bundle. It is Do-owned, so the next real build overwrites it.
