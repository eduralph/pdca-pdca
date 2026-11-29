# Build notes — issue 919, iteration 7

Same design as iterations 4–6, as the sign-off asked: the builder writes into an output
directory of its own, the driver copies only Do-owned names into the bundle, Do refuses
while a Check or sign-off file is in the bundle, and the Claude builder runs under a seeded
fail-closed sandbox. No quarantine directory, hold marker, chmod or directory-mode state
signal. I started from the iteration-6 patch (`iteration-v6/patch.diff`, which applies
cleanly to this lane's base) and fixed the five round-6 items plus the small one.

Target: eduralph/pdca-harness @ main. The lane worktree is on the integration base
`pdca-integration/main-r940f92e39f76` (`a36826c` = `origin/main` + #864, which touches no
file this patch touches). Line numbers below are in the patched tree.

## The round-6 items

### 1. An interrupt skipped every clean-up

`_do_build_command` now runs the builder call AND the copy-in inside one handler
(`template/src/pdca_harness/leaves.py:3480-3525`). Any `BaseException` other than Do's own
refusal — `KeyboardInterrupt`, `SystemExit`, an error out of the retry wrapper, a copy-in
that failed part-way — runs `_clean_after_builder` (`:3376-3396`) before it is re-raised:
what the builder planted is taken out (item 2's scrub), and it plus any Check/sign-off file
is named on one line ("after the builder was stopped, …"). `DoRefused` passes straight
through (`:3506`): `_bring_in` has already put the bundle back and printed its one line.
The failed-builder path (`err` returned) uses the same helper (`:3534`).

The builder is dead by then: on Ctrl-C, `progress.run_with_heartbeat` kills the builder's
whole process group before it re-raises (`progress.py:371-378`, unchanged).

A second gap of the same kind: an interrupt after copy-in but before the read-back
(`_copy_in_left_unsafe`) gave its verdict left a copied-in `patch.diff` that nothing had
checked. `_bring_in` now undoes the copy-in on any `BaseException` there (`:3339-3344`).

Tests: `test_an_interrupted_builder_cannot_leave_the_bundle_past_planned`
(`template/tests/test_evidence_provenance.py:916`) plants `patch.diff` + `check-gates.json`
+ an accepted `SUMMARY.md`, then raises `KeyboardInterrupt` (and, as a second subtest,
`SystemExit`). The bundle must read PLANNED, one line names the files, and the next
advance is refused before launch. `test_an_interrupt_during_copy_in_leaves_it_undone`
(`:941`). Against iteration 6 both read BUILT/COMPLETE.

Rejected: wrapping only the leaf call, as the sign-off's wording put it. That leaves the
copy-in window above open; covering it costs one more `try` in `_bring_in` (6 lines).

### 2. Files that change later beats, planted where none was

- `publish.json` now has an owner: the driver (`template/src/pdca_harness/state.py:253`,
  comment `:236-240`). Not sign-off: an iterate keeps `publish.json` on purpose
  (`integrate.py:259-261`, `flow.py:3213`, `flow.py:3531`), so a `signoff` owner would make
  every rebuild of a published bundle refused by the hold.
- The scrub now covers every new top-level entry that no beat running during Do writes
  (`_planted`, `leaves.py:2665-2680`; `_scrub_planted`, `:3071-3113`, the former
  `_scrub_past_plan`). That is a `patch.diff`, and any name the driver or Plan owns that
  was not in the bundle when Do started — the close marker, `stack-base`,
  `stack-base-tip`, a new `iteration-v*`, `publish.json`, `auto-iterate.json`,
  `deferred-findings.json`, `sizing.json`, the plan reviewer's records — except the
  driver's own Do-time files (`_DRIVER_DO_WRITES`, `:2482-2483`: `loop-telemetry.json`,
  `rubric-snapshot.md`, `build.error.log`, `build.memory.jsonl`, the files criterion (b)
  lists).
- "When Do started" is the listing the hold already makes: `_hold_before_do` now returns
  it (`:2646-2662`), so the hold and the record are one reading
  (`state.later_beat_evidence(d, names)`, `state.py:293-306`).
- The read-back after copy-in checks for new planted entries too (`:3274-3304`), so one
  that appears during copy-in undoes it, like a Check file does.
- After a clean exit the build goes on to BUILT with one line naming what was taken out
  (`:3357-3373`), as for a planted `patch.diff` before. A planted `patch.diff` or close
  marker with no staged patch still refuses Do.

Why these files matter (checked in the code, not assumed): `stack-base` sets the worktree
base (`worktree.py:96-98`), the base the gates verify on (`publish.read_stack_base`, #273)
and the commit publish cuts from (`publish.py:755-764`); the count of `iteration-v*` is the
attempt number (`leaves.py:1819-1823`, escalation, the size backstop), and their SUMMARYs
are read for carried findings (`autoiterate.py:92`); `publish.json` is the PR on record that
`merged.py`, `integrate.py` and a dependent's `Stacks on:` read (`publish.py:767-773`).

Why Plan-owned files are in the same rule, beyond what the sign-off named:
`plan-advisory-cleared.json` lists the plan-review findings the human ticked
(`assemble.py:477-483`, read at `:502-513`). A builder that planted one could mark them
cleared in §6. No beat writes a Plan file during Do, so the same rule covers them; it costs
nothing extra (one owner set, `_NOT_DURING_DO`, `:2486`).

Rejected: holding (refusing Do) on these instead of taking them out. The hold works for
Check/sign-off files because none of them is legitimately in a PLANNED bundle. These are:
a wave bundle has `stack-base` at PLANNED, an iterated one has `iteration-v*` and possibly
`publish.json`. A hold on presence would refuse every such Do; a hold on "new since Do
started" only exists during that Do, so the next advance would accept the planted file as
the driver's own. Taking it out is the only rule that still holds on the next advance.

The aside name is now `.pdca-removing-<16 hex>`, without the planted name (`:3097`): a
planted name near `NAME_MAX` would otherwise make the rename fail and leave it stuck.

Tests: `PlantedDriverFilesAreTakenOut` (`test_evidence_provenance.py:980-1040`):
`publish.json` has one owner, `driver`; each of `stack-base`, `stack-base-tip`,
`iteration-v9/` and `publish.json` is taken out after a clean exit (one subtest each, BUILT
with the staged patch, one line naming it) and after a failed builder (PLANNED); and the
same names present when Do started (a real `stack-base` branch on the fixture's origin, an
`iteration-v1/`, a `publish.json`, a `plan-advisory-cleared.json`) are kept byte for byte.
`test_the_owners_that_matter` and the one-owner cell now include `publish.json`,
`stack-base`, `stack-base-tip`, `iteration-v3`.

### 3. A codex argv that grants its sandbox the instance or the bundle

New profile field `sandbox_widen_flags` (`template/src/pdca_harness/families.py:113-119`):
codex `--add-dir`, `-C`, `--cd` (`:172-174`), gemini `--include-directories` (`:184`).
`argv_dirs` (`:265-289`) reads their values in every spelling (`--add-dir X`,
`--add-dir=X`, `-CX`, `-C=X`; a comma list returned whole and split). `argv_widening`
(`:303-319`) returns the first one that covers or lies inside a protected path, reading a
relative value against the builder's cwd and against every absolute directory the same
argv grants, with `~` expanded, in both spellings (`_covers`, `:292-300`). It fails toward
"covers". `own_sandbox_on` takes `protected=` and `cwd=` (`:322-347`) and returns False
when one widens. `_builder_launch` passes `(cfg.root, d)` and the worktree
(`leaves.py:3053-3060`); the "ran unconfined" line then says which directory, e.g. `its argv
grants the 'codex' family's own sandbox "/…/instance", which covers or lies inside the
instance root or the bundle`.

Tests (`ConfinementIsReadFromTheArgv`, `:616-660`; the "ran unconfined" line must name the
grant): unconfined — `--add-dir <root>`,
`--add-dir=<root>/results`, `--full-auto -C <bundle>`, `--cd=<parent of the instance>`,
`-C<root>`, a relative `--add-dir ../instance` read against the worktree, gemini
`--include-directories <elsewhere>,<root>`; confined — `--add-dir <elsewhere>` and gemini
`--include-directories <elsewhere>`.

Not covered (named in docs 04 as before): writable roots set in codex's own config file.

### 4. One tool cache for every lane

`_tool_cache` (`leaves.py:2770-2780`): `<instance>.pdca-do/.cache-<tree name>-<12 hex of
its real path>`, one per tree the builder edits, so one per lane worktree. A lane runs one
Do at a time under its lane lock (`worktree.lane_lock`), so no builder can reach a cache
another lane runs hooks from. With no worktree, the Dos that edit the target checkout in
place share its cache, as they share the checkout itself. Used at `:3001`; the symlink and
inside-the-instance refusals are unchanged.

Rejected: (a) keying by the lane slot (`lane.current()`) alone: two targets in the same
slot, or two serial `pdca run` processes on different targets, would share a cache while
holding different lane locks. (b) One cache per bundle: every new bundle starts cold, and
in a sandbox with no network its first commit hook cannot install (the round-5 problem).

Test: `test_each_lane_has_a_tool_cache_of_its_own` (`:419-444`): lane 0, lane 1, lane 0
again; lane 0 keeps its cache, the lanes' caches differ, neither contains the other, and
neither lane's sandbox may write the other's. `test_the_claude_builder_runs_in_a_seeded…`
now asserts the cache is beside the output directory (`:361`) instead of the old fixed
`.cache` name.

### 5. `kill -9` of the driver

Named in docs 04 next to the other residuals (`docs/04-do.md:445-454`), with a plain `kill`
(SIGTERM) too: the driver sets no SIGTERM handler, so it dies without running any clean-up,
and the builder, in its own process group, keeps running. The bundle can then read
`COMPLETE` with no gate run, and no marker says so; the docs tell the operator to read the
bundle before re-running.

Not done: a SIGTERM handler that turns it into `SystemExit` (so item 1's clean-up runs).
About 6 lines in the CLI entry point plus a test that spawns the CLI and signals it, but it
changes how every `pdca` command, gate and lane dies on SIGTERM, which no brief item asks
for. A follow-up candidate.

### Small: bare strings in profile lists

`_SPELLING_LISTS` now also holds `config_flags`, `temp_roots_off_argv` and the new
`sandbox_widen_flags` (`families.py:222-225`). Test:
`test_a_spelling_written_as_one_string_is_one_spelling` (`:662-670`), one subtest per field.

## Still open from round 6: the agent file's comment

`template/.claude/agents/builder.md.jinja:16-18` still says the builder's Bash cwd is the
bundle. Claude Code refused my edit again ("a sensitive file": files under `.claude/agents`
need an approval this headless session cannot give), and I did not work around it. It is a
YAML comment; the hook command on line 19 is right. Replacement for lines 16-18:

    # Rooted at the project dir, NOT relative: the builder's Bash runs from
    # whatever directory it cd'd into (its output directory, the worktree),
    # where a relative path did not resolve, and the failing hook blocked ALL
    # Bash (exit 2). The driver seeds this hook into the builder's cwd, which
    # is $CLAUDE_PROJECT_DIR (#919).

## Docs

- `docs/04-do.md:331` (the codex/gemini row) and `:339-348`: a grant flag in the builder's
  own argv over the instance or the bundle makes it unconfined. `:380-386`: the per-lane
  cache. `:405-421`: what is taken out again and why those files matter; only new
  top-level entries are looked at, and a rewritten pre-existing file (the brief,
  `rubric-snapshot.md`) is #920's. `:434-439`: the unconfined bullet names the argv grant.
  `:445-454`: the driver-death residual. `:481-488`: the cache residual, per lane.
- `docs/09-configuration-reference.md:199`: the `sandbox_widen_flags` row.

## Existing tests changed this round

Only `test_evidence_provenance.py` (this bundle's own test): the cache assertion in
`test_the_claude_builder_runs_in_a_seeded_sandboxed_staging_dir` (`:361`, was
`cache == wd.parent / ".cache"`), and `fake` (`:253-259`) can now plant nested paths and
raise an interrupt. The other test files changed in earlier rounds are unchanged.
`test_check_resume.py`, `test_gate_logs.py`, `test_cycle_evidence.py` are untouched
(criterion d). Stub Do is unchanged.

## Verification

All through the instance's own gate scripts, from the instance root, each under `timeout`.

- **C4** (`engine/scripts/run-verify.sh`, `PDCA_BUNDLE` + `PDCA_WORKTREE`), on the final
  patch: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Green: all nine
  changed test modules pass (`test_evidence_provenance`: 52 tests, 1 skipped, the live
  cell). Red: `test_evidence_provenance` fails 74 assertions, 0 errors, no load failure.
  The older modules rewritten in earlier rounds show a few errors on the red leg (they
  call `_build_prompt(output_dir=…)` or read `PDCA_DO_OUTPUT`, which the old code lacks);
  none is a load failure.
- **Against iteration 6's production code** (the same script, pointed at a scratch bundle
  in the worktree's ignored `.cache/` holding that tree's diff; its green leg is the
  measurement): 26 failures, 0 errors, listed under (a) below.
- **T3** (`engine/scripts/run-suite.sh`): root suite 52 OK; driver suite 3,008 OK, 3
  skipped (round 6: 2,999). Run twice: before the last docs edits and on the final
  patch, the same both times.
- **T2** (`engine/scripts/run-docs-check.sh`), on the final patch: docs lint clean, 70
  pages rendered, link audit clean.
- **C5** (`engine/scripts/run-prod-path.py`): the added test imports `pdca_harness`.
- `git diff` in the worktree equals the bundle's `patch.diff` (`git apply --check -R`
  passes), and the bundle's `template/tests/test_evidence_provenance.py` equals the
  patch's.
- **Commit-ready**: the target has no formatter or linter config (no pre-commit, ruff,
  black or flake8 file; CI runs docs, render, DCO and the docs-immutability check, which
  does not cover docs 04/09: they have no frontmatter). `git diff --check` is clean, no
  changed Python line is over 100 characters, every changed Python file compiles.
  CONTRIBUTING requires `git commit -s` (DCO) at publish.

## Refuting my own test

- **(a) Genuine red? Yes.** C4's red leg reverts every production hunk and keeps the
  tests: `test_evidence_provenance` fails 74 assertions, 0 errors, no load failure.
  Separately, the new cells fail against iteration 6's production code (my tests kept;
  `families.py`, `leaves.py`, `state.py` swapped back to iteration 6, then restored, `git
  diff` byte-identical afterwards): 26 failures, one group per item — interrupt 3, planted
  driver files and the `publish.json` owner 12, argv grants 7, per-lane cache 1, bare
  strings 3. Cells that stay green without the fix are guards (files present at Do start
  are kept, an argv granting another directory is not reported, plan-advisory logs do not
  hold Do, the iterate cell, the prompt cells).
- **(b) Production path? Yes.** The cells drive the real `driver.advance` →
  `leaves.do_build` → `_do_build_command` → `_hold_before_do` → `worktree.ensure` (a real
  lane worktree off a local bare origin, lanes 0 and 1 included) → `_builder_launch` /
  `_tool_cache` / `families.own_sandbox_on` → `_bring_in` / `_scrub_planted` / `_copy_in` /
  `_clean_after_builder` → `state.state`. Only the builder process is faked
  (`leaves._invoke_leaf_resilient`), as the brief specifies. The interrupt is raised from
  that fake, which is where a real one surfaces: `run_with_heartbeat` re-raises it after
  killing the builder's group (`progress.py:371-378`), and the wrapper's leaf call only
  catches `Exception` (`leaves.py:788`), so it passes through unchanged.
- **(c) Fixture includes the fault? Yes.** The fake really plants `patch.diff`,
  `check-gates.json` and an accepted `SUMMARY.md` and then raises `KeyboardInterrupt` /
  `SystemExit`; really plants `stack-base`, `stack-base-tip`, an `iteration-v9/` directory
  and `publish.json`; two real lane worktrees run one after the other; the argv cases name
  the fixture's real instance root and bundle paths, including a relative one.

## For the human at sign-off

- **The real sandbox was not run this round.** The round-6 sign-off says you will run the
  live `RealClaudeSandbox` cell yourself on a host with user namespaces. Nothing in this
  round changes what that cell checks except the cache directory's name (still granted).
  On this host the cell skips (`unshare -Ur true` fails). Round 6 ran it here through
  another project's bwrap copy; see `iteration-v6/build-notes.md`.
- **Without #950 this host most likely cannot start a sandboxed Claude builder** (round
  6's finding; not re-checked this round): set `[leaves.builder] sandbox = false` or
  install #950's helper before this instance takes the release.
- **`template/.claude/agents/builder.md.jinja:16-18`** still needs the comment change above.
- **Scope reversal vs. the tracker**: the issue title and body still describe the
  quarantine design (a human step, brief "Supersedes").
- **Size**: `patch.diff` is 248 KB: core code 116 KB (round 6: 104 KB; your limit is
  150 KB of core), tests 109 KB, docs 23 KB.
- **Housekeeping**: my scratch files are in the worktree's ignored `.cache/pdca-919/`
  (gate logs, the v6 comparison index and bundle, saved diffs). One file landed outside
  the roots by mistake: `/tmp/pdca919-v6check.diff` (a copy of the round-6 patch I compared
  against at the start). I did not delete it; it holds nothing secret. The new test file is
  intent-added (`git add -N`) in the worktree's index so `git diff` includes it.
