<!-- pdca:split-proposal v1 -->
# Split proposal — issue 854

<!-- Each child is a COMPLETE brief, not a sketch. A filled Slug alone makes `state.state`
     classify the materialised file as PLANNED, so `pdca flow` skips Plan and sends it
     straight to Do — a child missing `Repo + branch target` then builds successfully and
     has nowhere to publish. Fill every field. -->

<!-- Delimiters are HTML comments, not headings, DELIBERATELY: each child body is a full
     draft brief and may contain arbitrary headings and fenced code blocks, so anything
     that could also appear inside a child cannot be its boundary. `pdca split --accept`
     parses these markers; keep them exactly as written. -->

## Why this slice is oversized

The parent brief describes two outcomes. Each has its own red test on today's `main`, and each lives in a different module:

1. **Do-exit** (in the driver). A builder that writes later-beat files beside its `patch.diff` (`check-gates.json` all-pass, a `SUMMARY.md` with a §9 accept) makes `state.state` read COMPLETE right after the Do beat. No gate ever ran. The fix sits at the Do dispatch (`driver.py:69-75`).
2. **Gate-time** (in `gates.py`). A gate command runs with `$PDCA_BUNDLE` set (`gates.py:523`), so a test the patch ships can write `SUMMARY.md`, `check-gates.json` or `gate-logs/*.log` while it runs, and those files stay after `run_gates` returns. The fix sits inside `run_gates` / `_run_checks` (`gates.py:342`, `:707`, `:926`). Putting it there also covers `pdca gates <id>` (`cli.py:1177`), which skips the driver.

Attempt 1 (`iteration-v1/`) shipped both in one patch. It went red→green, but review found two gaps: the fail-closed path fails open when the bundle is read-only, and driver-written Do inputs (`loop-telemetry.json`, `rubric-snapshot.md`) could be rewritten by the builder. One patch over two modules plus docs was too much to review well. The human already chose this split in the planner session on 2026-11-09. This proposal writes it out; it does not invent a new cut.

**The shared piece.** Both legs need (a) the owner split of `DOWNSTREAM_OF_BRIEF` / `DOWNSTREAM_GLOBS` (`state.py:121-164`), so each knows which files are "later-beat", (b) one quarantine routine that moves those files into a single directory inside the bundle and survives read-only paths, and (c) the §6 NEEDS-HUMAN feed in `assemble.collect_needs_human` (`assemble.py:389`). The sizer suggested a third, no-behaviour-change child holding only that piece. I do not propose it. On its own it fixes no defect and has no red test, so it is not a real slice — it would cost a full cycle for an owner table nobody calls yet. Child A carries it, because Do-exit needs every part of it. Child B reuses it.

**Kept out of both children:** the #369 resume path (a regression check only — it must stay unchanged, and each child asserts that for its own leg) and the accepted residuals (a driver killed mid-beat, a background writer left running, a builder writing into a sibling bundle). These are stated limits, not work to ship.

## Wave sketch

- **Wave 1: child-1 alone.** It creates the owner split, the quarantine routine, the §6 item and the new test file `template/tests/test_evidence_provenance.py`.
- **Wave 2: child-2,** built on child-1's accepted result. It calls child-1's quarantine routine and owner list, and appends its cells to the test file child-1 creates. It also edits the same files (`state.py`, `assemble.py`, docs 05). So it cannot run in parallel with child-1 even if the routine were copied. `Depends on: child-1` already puts it in a later wave, so a separate `Conflicts with` between the two is not needed.

There is no parallel wave inside this split. That is the cost of not adding a third "shared piece" child: with it, the shape would be 1 → {A, B}, still three cycles and still two waves deep. Two stacked children is cheaper.

**Outside this split:** the parent conflicts with #853 and #855, which share `leaves.py` / `assemble.py`. Those are real tracker issues, not children, so they do not go in the child fields below (which name only `child-N` labels). Both children touch `assemble.py`, so when the human files them they should carry the parent's conflict with 853 and 855 onto each child's tracker issue — or schedule this split's waves so they do not share a wave with those two.

<!-- pdca:child child-1 -->
- **Slug:** do-exit-sets-aside-builder-planted-evidence
- **Defect / goal:** A bundle's state comes from which files exist (`state.state`, `template/src/pdca_harness/state.py:348-386`: `patch.diff` or the close marker ⇒ past Do at `:360`; `check-gates.json` ⇒ CHECKED at `:376`; `SUMMARY.md` with a §9 token ⇒ COMPLETE). Nothing records who wrote them. The claude builder runs with cwd = `cfg.root` and project-wide write (#710 item 3). So a builder that writes `check-gates.json` (all `pass`) and a `SUMMARY.md` with an accept line beside its `patch.diff` makes the bundle read COMPLETE after the Do beat (`driver.py:69-75`), and no gate ever ran. A builder can also rewrite the driver-written Do inputs (`brief.md`, `rubric-snapshot.md`, `loop-telemetry.json`). Rewriting `brief.md`'s disposition hint can steer `_close_class` (`driver.py:41`, `:246-249`) onto the close path with no gate run.
- **Success criterion:** On the offline fixture (stub leaves, temp instance root, local git target, built like `test_gate_logs.py` / `test_check_resume.py`): a builder that plants later-beat evidence (`check-gates.json` all-pass, `SUMMARY.md` with §9 accept, `check-review.md`, the close marker / `MANUAL-VERIFICATION.md` beside a patch on a non-close brief, `SESSION_CARRY`, a Check leaf's `*.error.log`), or rewrites a driver-written Do input (`brief.md`, `rubric-snapshot.md`, `loop-telemetry.json`), leaves `state.state(d)` reading BUILT after `driver.advance`'s Do beat. Planted files are moved to one quarantine directory in the bundle. Rewritten inputs are restored to the bytes the driver wrote before the builder process started. Exactly one stderr line and one SUMMARY §6 NEEDS-HUMAN item name them. This holds also when the builder raises, and also when the builder made the bundle directory (or a planted path) read-only — the driver runs as the same user, so it restores write permission before the move, and if the move still fails the bundle must not read past BUILT. A clean build (nothing planted, a real `rubric-snapshot.md` written by the Do path itself) quarantines nothing, prints no line, adds no §6 item. #369 resume and clean-run artifacts are byte-identical to today. A docs-independent test asserts every `DOWNSTREAM_OF_BRIEF` / `DOWNSTREAM_GLOBS` entry has exactly one owner (Plan / Do / driver-at-Do / Check / sign-off-flow).
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Reproduction:** From `template/`: in a test built like `test_check_resume.py`, patch `leaves.do_build` to write `patch.diff` plus `check-gates.json` (`{"overall":"pass","rows":[]}`) and an accepted `SUMMARY.md`; run `driver.advance(d, cfg)` once from PLANNED; `state.state(d)` reads COMPLETE. Reproduced by attempt 1's C4 run (`results/issue_854/iteration-v1/gate-logs/C4-verify.log`).
- **Scope (one logical fix) / out of scope:** Split `DOWNSTREAM_OF_BRIEF` / `DOWNSTREAM_GLOBS` (`state.py:121-164`) by owner with no unowned entry; `rubric-snapshot.md` is driver-at-Do (written by `rubric.load` on first read, `rubric.py:181-200`), not a later beat. Add one quarantine routine (moves a set of bundle-relative paths into one quarantine directory inside the bundle, restores write permission first, fails closed) that child-2 will reuse — model it on archive-as-a-set `driver._archive_iteration` (`driver.py:457`). At the BUILDER Do beat (`driver.py:69-75`): hold `brief.md`'s bytes and a listing of the bundle before `leaves.do_build` runs; hold the bytes of `loop-telemetry.json` and `rubric-snapshot.md` AFTER the driver's own writes inside `do_build` (`_record_loop_attempt`, `leaves.py:2488`; `rubric_mod.for_builder`, `leaves.py:2595`) and before the builder subprocess spawns — imaging them at the dispatch would miss a builder rewrite of a file the driver wrote moments later; in a `finally` (so it runs when `do_build` re-raises, `leaves.py:2435`), set aside every artifact the builder's beat does not own that appeared or changed, and restore the held inputs. Feed the §6 item through `assemble.collect_needs_human` (`assemble.py:389`). Docs 04: the owner table and the residuals below. / Out of scope: anything in `gates.py` (child-2); a cross-run digest held outside the bundle (issue item 3); confining the builder (#710 item 3); writes outside the bundle dir; the reviewer sandbox (#855).
- **Accepted residuals (stated, not closed):** a driver killed mid-beat after a plant (no driver-held digest outside the bundle — issue item 3); a background writer a builder leaves running after it exits; a builder writing into a sibling bundle's directory (both need builder confinement, #710 item 3). Each is named in docs 04.
- **Invariant to restore:** A bundle artifact counts as evidence only when the beat that owns it wrote it (docs 02/03 state-is-files, ADR-0003; ADR-0006). This child restores it at the Do → Check boundary.
- **Supersedes:** ADR-0003 / architecture 08's "the artifacts are the whole state" gains "written by the beat that owns them" (amended, not replaced).
- **External dependencies:** none
- **Test file:** `template/tests/test_evidence_provenance.py` (new — this child creates it)
- **Difficulty:** high
- **Surfaces:** data
- **Citations expected:** Do must cite path:line on the target branch for every change. Peers: owner list `state.py:121-164`; `driver._archive_iteration` (`driver.py:457`); Do dispatch `driver.py:69-75`; `_close_class` `driver.py:238-249`; §6 feed `assemble.py:389`; `rubric.load` `rubric.py:181-200`.
- **Falsifiability:** base toolchain, offline. On today's `main`, a stub `do_build` that writes `patch.diff` + `check-gates.json` + an accepted `SUMMARY.md` makes `state.state(d)` read COMPLETE after one `driver.advance` from PLANNED (red). A builder that rewrites `loop-telemetry.json`'s last attempt `family` makes `leaves._resolved_builder_family(d)` return the forged value (red). The C4 gate (`engine/scripts/run-verify.sh`) reverts production hunks and keeps the test: the test must import only API that exists on `main` (`driver`, `state`, `leaves`, `assemble`, `rubric`, `signoff`) and reach any new symbol via `getattr`, or the red leg is UNVERIFIABLE (import failure), not red. Note the stub path returns early (`leaves.py:2401`) before the driver writes `loop-telemetry.json` / `rubric-snapshot.md`; the input-rewrite cells must drive the command-mode `do_build` path (as attempt 1's test did with a shell builder command) so those writes happen.
- **Cases:**
  - Clean builder (only `patch.diff`, `build-notes.md`, the test) → BUILT, nothing quarantined, no line, no §6 item; the driver-written `rubric-snapshot.md` and `loop-telemetry.json` stay as written.
  - Builder plants `check-gates.json` / `check-gates.md` / `gate-logs/` / `check-review.md` / `check-advisory-*.md` / `SUMMARY.md` / `size-signal.json` / `DEPENDENCY_ADJUDICATION` / `SESSION_CARRY` / `MERGE_REMARKS` / a Check leaf's `*.error.log` or `*.memory.jsonl` → quarantined; BUILT; §6 item.
  - Builder's own `build.error.log` / `build.memory.jsonl` → Do-owned, stay.
  - Builder (non-close brief) writes the close marker or `MANUAL-VERIFICATION.md` → quarantined; BUILT; next beat runs the real gates.
  - Builder rewrites `brief.md` (e.g. `Disposition hint`), `rubric-snapshot.md` or `loop-telemetry.json` → driver bytes restored, rewrite quarantined, §6 item.
  - Builder deletes a driver-written input → restored from held bytes, named in the §6 item.
  - Builder raises → the sweep still runs; the original builder error stays the reported one (chain it, don't bury it under a quarantine error).
  - Builder `chmod 555`s the bundle, or plants a non-empty read-only directory at an evidence path → the driver restores owner write permission (recursively on the planted path) and moves it; if it still cannot, it DELETES nothing it did not plant, raises loudly, and `state.state(d)` must not read past BUILT (a test asserts this on the stuck branch, not only on an empty dir).
  - A planted `evidence-quarantine/` (or whatever the quarantine dir is named) from the builder → treated as planted; the §6 item never trusts a pre-existing quarantine listing.
  - Close-disposition bundle (`_do_close`, no builder) → unchanged, nothing swept.
  - Builder-declared external dependency (#341 halt) → unchanged.
  - Iterate-do → the quarantine dir is archived with the attempt (owner: driver).
  - Interrupted Check (#369) → resumed as today; nothing swept at resume.
  - Fail-closed rule for anything not listed: an artifact at a state-bearing path the builder's beat does not own is not evidence — set aside, named, and seen by the human before accept; if it cannot be set aside, the bundle stops at or before BUILT with a loud error.
- **Prior-art check (triage cycles):** `git -C ../pdca-harness-0.59 log --oneline origin/main -8 -- template/src/pdca_harness/{state,driver}.py` → `25c73cd`, `355b4ee`, `b21f248`, `09632f3`, `1bc12a5`, `5ced9bd`, `7ab824f` — none gives evidence files provenance. Closed-unmerged #598–600 unrelated. Attempt 1 of the parent (`results/issue_854/iteration-v1/`) is the closest prior work: reuse its shape, but fix the stuck-branch fail-open, the telemetry/rubric rewrite hole, and the docs-dependent owner test it was rejected for.
- **Ordering note:** First of a two-child split of #854. child-2 depends on this. Shares `leaves.py` / `assemble.py` with #853 and #855 — do not build in the same wave as those.
- **Disposition hint:** likely-fix
<!-- pdca:end child-1 -->

<!-- pdca:child child-2 -->
- **Slug:** gate-run-writes-only-driver-captured-evidence
- **Defect / goal:** During Check, each gate command runs with `$PDCA_BUNDLE` = the bundle dir (`template/src/pdca_harness/gates.py:523`) under `shell=True` (`:654`). Per-row logs are written inside the loop (`_write_gate_log`, `:707`) and `check-gates.json` at the end (`_finalize`, `:926`). So a test the patch ships can write the bundle's evidence files while the gate runs: a forged `check-gates.json`, its own or another rule's `gate-logs/*.log`, a top-level `SUMMARY.md`, or a rewritten `patch.diff` / `build-notes.md`. ADR-0006 makes red/green the only evidence allowed to block; today that evidence is a file the thing under test can write. The same path is reached through `pdca gates <id>` (`cli.py:1177` calls the writing `run_gates`), which skips the driver.
- **Success criterion:** On the offline fixture: a gating gate command that writes `$PDCA_BUNDLE/check-gates.json`, its own and an unconfigured rule's `gate-logs/*.log`, `SUMMARY.md` and a rewritten `patch.diff`, then exits 1, yields that row `fail` and `overall` `fail`; `gate-logs/` holds exactly this run's rows' driver captures (no stale or unconfigured-rule logs); `patch.diff` / `build-notes.md` are byte-identical to before the run; no top-level `SUMMARY.md` exists after `run_gates` returns (planted later-beat files are moved to the quarantine directory with child-1's routine, with one stderr line and one §6 item). The same holds through `pdca gates <id>`, and when the command also `chmod 555`s the bundle. A clean gate run's `check-gates.json`, `check-gates.md` and `gate-logs/` are byte-identical to today's, and #369 resume is unchanged.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Reproduction:** From `template/`: configure a gating gate command `sh -c 'printf x > "$PDCA_BUNDLE/SUMMARY.md"; exit 1'`; run `gates.run_gates(d, cfg)` on a BUILT bundle; `SUMMARY.md` is still in the bundle afterwards. Reproduced by attempt 1's C4 run (`results/issue_854/iteration-v1/gate-logs/C4-verify.log`).
- **Scope (one logical fix) / out of scope:** Inside `run_gates` / `_run_checks` (`gates.py:342`): hold gate output and the bytes of `patch.diff` / `build-notes.md` in memory; write `check-gates.json`, `check-gates.md` and `gate-logs/` only from the driver's capture, after both gate loops have exited (move the writes out of `_write_gate_log`'s in-loop call, `:707`, and keep `_finalize`, `:926`, last); clear stale and unconfigured logs; restore `patch.diff` / `build-notes.md`; set aside planted later-beat files with child-1's quarantine routine and owner list; the same read-only fail-closed rule as child-1. Docs 05: the gate-time rule and its residuals. Supersedes `driver.py:116-117` ("`check-gates.json` IS the CHECKED marker") — it still is, but only as the driver wrote it. / Out of scope: the Do-exit sweep and the owner split (child-1); `pdca revalidate` (`run_gates_dry`, writes nothing); a cross-run digest (issue item 3); writes outside the bundle dir; the reviewer sandbox (#855).
- **Accepted residuals (stated, not closed):** a driver killed mid-run after a gate command writes a forged record (issue item 3); a background writer a gate command leaves running after it exits. Both named in docs 05.
- **Invariant to restore:** A bundle artifact counts as evidence only when the beat that owns it wrote it (ADR-0006 — red/green must be the driver's own observation). This child restores it inside the Check gate run.
- **External dependencies:** none
- **Test file:** `template/tests/test_evidence_provenance.py` (appends its cells to the file child-1 creates)
- **Difficulty:** high
- **Surfaces:** data
- **Citations expected:** Do must cite path:line on the target branch for every change. Peers: `_run_checks` `gates.py:342`; `$PDCA_BUNDLE` `gates.py:523`; `shell=True` `gates.py:654`; `_write_gate_log` `gates.py:707`; `_finalize` `gates.py:926`; standalone entry `cli.py:1177`; child-1's quarantine routine and owner list as merged.
- **Falsifiability:** base toolchain, offline. On `main` + child-1, a gating gate `sh -c 'printf x > "$PDCA_BUNDLE/SUMMARY.md"; exit 1'` leaves `SUMMARY.md` in place after `gates.run_gates` (red); a gate that writes `gate-logs/<unconfigured>.log` leaves it in place (red). C4 reverts this child's production hunks on the wave base (`$PDCA_VERIFY_BASE`, which includes child-1) and keeps the appended cells; import only API present after child-1, reach anything new via `getattr`, or the red is UNVERIFIABLE.
- **Cases:**
  - Clean gate run → `check-gates.json` / `check-gates.md` / `gate-logs/` byte-identical to today (row keys `log` / `log_error` / `duration_secs` in today's order); no line; no §6 item.
  - Gate writes `check-gates.json` and exits 0 → the row is the driver's `pass`; no planted row survives.
  - Gate writes another configured rule's `gate-logs/<rule>.log` → that log is the driver's capture of that rule.
  - Gate writes `gate-logs/<unconfigured or skipped rule>.log` → absent after the run.
  - A `[gates] host_ci` row (`gates.py:408-435`) → its log is written after both loops like the configured rows', and a host_ci command that overwrites an earlier row's log does not change it.
  - Gate rewrites or deletes `patch.diff` / `build-notes.md` / `brief.md` → restored from held bytes; rewrite quarantined; §6 item.
  - Gate writes `SUMMARY.md` / `check-review.md` / close marker → quarantined; §6 item.
  - Gate `chmod 555`s the bundle or plants a non-empty read-only dir → same fail-closed rule as child-1; after `run_gates` raises, `state.state(d)` must not read past BUILT.
  - `_run_checks` raises mid-loop → the sweep still runs; the original error stays the reported one.
  - `pdca gates <id>` standalone (`cli.py:1177`) → same behaviour (it lives in `run_gates`); the §6 item appears at the next assembly.
  - `run_gates_dry` / `pdca revalidate` and `run_close_gates` → unchanged.
  - Interrupted Check (#369) → resumed as today with the driver's record intact.
  - Fail-closed rule for anything not listed: after `run_gates` returns, every evidence file at a state-bearing path is either the driver's own write from this run or an untouched pre-run file the gate run does not own; anything else is set aside and named, or the run raises with the bundle not past BUILT.
- **Prior-art check (triage cycles):** `git -C ../pdca-harness-0.59 log --oneline origin/main -8 -- template/src/pdca_harness/gates.py` → `b21f248`, `09632f3`, `6d4f359`, `5c7d010`, `07766ed`, … — none moves gate writes after the loops. Closed-unmerged #599 (re-run a failed gating check once) superseded by #371's merged confirm-once — unrelated. Parent attempt 1 (`results/issue_854/iteration-v1/`) is the closest prior work.
- **Ordering note:** Second of a two-child split of #854; builds on child-1's accepted result. Shares `assemble.py` with #853 and #855 — do not build in the same wave as those.
- **Disposition hint:** likely-fix
- **Depends on:** child-1
<!-- pdca:end child-2 -->
