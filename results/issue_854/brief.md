# Brief — issue 854 / evidence-written-only-by-its-own-beat

> The Plan artifact (docs 02 §PLAN). Human-authored. Do reads ONLY this file.
> The field labels below are parsed by the driver — keep the `- **Label:** value`
> shape. The success criterion is the load-bearing field: it is the sentence
> Check tests "did this work" against.

> **Re-plan 2026-11-09 (parent of a split).** Attempt 1 (`iteration-v1/`) shipped both legs in one
> patch; it went red→green, but review found the fail-closed path fails open on a read-only
> bundle, and that driver-written Do inputs (`loop-telemetry.json`, `rubric-snapshot.md`) could
> be rewritten by the builder. The human decided (planner session 2026-11-09): split into TWO
> children — (A) Do-exit, carrying the shared owner list + quarantine routine; (B) gate-time,
> depending on A and reusing its routine. Driver-written Do inputs get the `brief.md` treatment.
> A builder's background writer and a builder writing into a SIBLING bundle are named
> residuals of #710 item 3, not closed here.

- **Slug:** evidence-written-only-by-its-own-beat
- **Defect:** A bundle's state is derived from which files exist (`state.state`, `template/src/pdca_harness/state.py:348-386`: `patch.diff` or the close marker ⇒ past Do at `:360`; `check-gates.json` ⇒ CHECKED at `:376`; `SUMMARY.md` with a §9 token ⇒ COMPLETE), and nothing records who wrote them. The driver re-reads state every beat and dispatches on it (`driver.py:69-75` Do, `:76-114` Check, `:115-130` assemble). The claude builder runs with cwd = `cfg.root` and project-wide write (#710 item 3), so a steered builder that writes `check-gates.json` (all `pass`) and a `SUMMARY.md` with an accept line beside its `patch.diff` makes the bundle read COMPLETE — no gate ever ran. During Check, each gate command runs with `$PDCA_BUNDLE` = the bundle dir (`gates.py:523`) under `shell=True` (`:654`), so a test the patch ships can write the bundle's evidence files while the gate runs; per-row logs are written inside the loop (`_write_gate_log`, `:707`) and the JSON at the end (`_finalize`, `:926`). ADR-0006 makes red/green the only evidence allowed to block; today that evidence is a file the thing under test can produce.
- **Success criterion:** On the offline fixture (stub leaves, temp instance root, local git target, as `test_gate_logs.py` / `test_check_resume.py` build): (1) **Do-exit** — a builder that plants later-beat evidence (`check-gates.json` all-pass, `SUMMARY.md` with §9 accept, `check-review.md`, the close marker / `MANUAL-VERIFICATION.md` beside a patch, `SESSION_CARRY`, a Check leaf's `*.error.log`), or rewrites a driver-written Do input (`brief.md`, `rubric-snapshot.md`, `loop-telemetry.json`), leaves the bundle reading BUILT after `driver.advance`'s Do beat — planted files moved to one quarantine directory in the bundle, rewritten inputs restored to the bytes the driver wrote, one stderr line, one SUMMARY §6 NEEDS-HUMAN item naming them — also when the builder raises, and also when the builder made the bundle directory (or a planted path) read-only; (2) **gate-time** — a gating gate command that writes `$PDCA_BUNDLE/check-gates.json`, its own and an unconfigured rule's `gate-logs/*.log`, `SUMMARY.md` and a rewritten `patch.diff`, then exits 1, yields row `fail` / `overall` `fail`, `gate-logs/` holding exactly this run's rows' driver captures, `patch.diff` / `build-notes.md` restored, no top-level `SUMMARY.md` after `run_gates` returns (also via `pdca gates <id>`), and the same holds when the command also `chmod 555`s the bundle; (3) #369 resume and clean-run artifacts unchanged; (4) a docs-independent test asserts every `DOWNSTREAM_OF_BRIEF` / `DOWNSTREAM_GLOBS` entry has an owner.
- **Accepted residuals (stated, not closed):** a driver killed mid-beat after a plant (no driver-held digest outside the bundle — issue item 3); a background writer a builder or gate command leaves running after it exits; a builder writing into a sibling bundle's directory (both need builder confinement, #710 item 3). Each is named in docs 04/05.
- **Falsifiability:** base toolchain, offline: on today's `main`, a stub `do_build` planting `check-gates.json` + accepted `SUMMARY.md` makes `state.state(d)` read COMPLETE after the Do beat; a gate command `sh -c 'printf … > "$PDCA_BUNDLE/SUMMARY.md"; exit 1'` leaves `SUMMARY.md` in place after `run_gates`. Both reds reproduced by attempt 1's C4 run (`iteration-v1/gate-logs/C4-verify.log`).
- **Invariant to restore:** A bundle artifact counts as evidence only when the beat that owns it wrote it (docs 02/03 state-is-files, ADR-0003; ADR-0006 — red/green must be the driver's own observation). Structural, so principle 1.2: the smallest change that restores the invariant, not the smallest diff. Plan-exit gate: Scope names no probe; one module cannot satisfy it (Do-exit lives in the driver, gate-time in `gates.py`).
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Depends on:** none
- **Conflicts with:** 853, 855
- **Ordering note:** Parent of a two-way split (human, 2026-11-09). Child A (Do-exit + shared owner list + quarantine routine) first; child B (gate-time) `Depends on` A. Both edit `state.py` / `assemble.py` / docs 05, so they cannot be built on the same base. 853 / 855 share `leaves.py` / `assemble.py` with this work.
- **Surfaces:** data
- **Difficulty:** high — driver beat boundary, `gates.py`, `state.py`, `assemble.py`.
- **Scope:** Child A — split `DOWNSTREAM_OF_BRIEF` / `DOWNSTREAM_GLOBS` by owner (Plan / Do / driver-at-Do / Check / sign-off-flow) with no unowned entry; at the end of a BUILDER Do beat (also when it raises), set aside every artifact the builder's beat does not own that appeared or changed, and put driver-written Do inputs (`brief.md`, `rubric-snapshot.md`, `loop-telemetry.json`) back to the bytes the driver wrote before the builder process started; the §6 item; a fail-closed path that never leaves the bundle reading past BUILT, even when the builder made paths read-only (the driver runs as the same user); docs 04 owner table + residuals. Child B — inside `run_gates`, write `check-gates.json`, `check-gates.md` and `gate-logs/` only from the driver's capture after both gate loops have exited; clear stale/unconfigured logs; restore `patch.diff` / `build-notes.md`; set aside planted later-beat files with A's routine; same read-only fail-closed; docs 05. / out of scope: a cross-run digest (issue item 3); confining the builder (#710 item 3); `pdca revalidate` (`run_gates_dry`, writes nothing); writes outside the bundle dir; the reviewer sandbox (855).
- **Cases:** see the children's briefs.
- **Repro instruction:** From `template/`: in a test built like `test_check_resume.py`, patch `leaves.do_build` to write `patch.diff` plus `check-gates.json` (`{"overall":"pass","rows":[]}`) and an accepted `SUMMARY.md`; run `driver.advance(d, cfg)` once from PLANNED; `state.state(d)` reads COMPLETE.
- **External dependencies:** none
- **Test file:** `template/tests/test_evidence_provenance.py` (new; child A creates it, child B appends its cells)
- **Citations expected:** Do must cite path:line on the target branch for every change. Peers: owner list `state.py:121-164`; archive-as-a-set `driver._archive_iteration` (`driver.py:457`); Do dispatch `driver.py:69-75`; §6 feed `assemble.collect_needs_human` (`assemble.py:389`); gate persistence `_run_checks` (`gates.py:342`), `_write_gate_log` (`:707`), `_finalize` (`:926`); standalone `cli.py:1177`.
- **Prior-art check (triage cycles):** `git -C ../pdca-harness-0.59 log --oneline origin/main -8 -- template/src/pdca_harness/{state,gates,driver}.py` → `25c73cd`, `355b4ee`, `b21f248`, `09632f3`, `1bc12a5`, `5ced9bd`, `7ab824f` — none gives evidence files provenance; unchanged since attempt 1. Closed-unmerged PRs on these paths: #598–600 (deferrals / confirm-once / sizing) — unrelated. Open PRs: none for 854. #710 OPEN (sign-off half), #850 OPEN.
- **Supersedes:** `driver.py:116-117` ("`check-gates.json` IS the CHECKED marker") and ADR-0003 / architecture 08's "the artifacts are the whole state" gain "written by the beat that owns them" (amended, not replaced). Recorded on #854 at sign-off.
- **Disposition hint:** likely-fix

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a
draft PR MAY happen during the cycle (useful for CI feedback). The PR MUST NOT be
marked ready before sign-off accepts.
