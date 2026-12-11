# Build notes — issue 918 / sizer-writes-before-do-hold (iteration 2)

Target: eduralph/pdca-harness @ main `7bd3061`, worktree `pdca-harness.pdca-wt-l0`.
Line numbers are on the patched tree unless marked "main". Test line numbers are in
`template/tests/test_sizer_provenance.py`.

Iteration 1's design stays: the sizer, both its first pass and its escalation, gets the
builder's listing and hold before it launches. Once it stops, it is audited by the
builder's rule. What it planted is taken out, what it changed is put back, its verdict is
discarded, and ONE `_refuse` line raises `DoRefused`. That is not a `PolicyHold`, and no
new exception type is added. This round fixes the carry-forward items listed below. It
also replaces iteration 1's own copies of the builder's wording and classification with
the builder's helpers.

## Carry-forward → what changed → the cell that pins it

1. **C5: a sizer that deleted the existing rubric snapshot was not refused.**
   - Cause: iteration 1 classed any snapshot that had changed or gone as *planted*.
     `_scrub_planted` skips a path that is already gone (main `leaves.py:3207-3208`), so
     a deleted snapshot left no finding. The builder then made a new snapshot, so the
     bundle went to BUILT.
   - Fix: `_sizer_audit` (`leaves.py:2594-2623`) now uses `_audit_bundle`'s rule (main
     `:3159-3162`). A snapshot that is still there but changed is *planted* and taken
     out (`:2619-2620`). A snapshot that went is *changed*. `_Hold.settle` never holds
     the snapshot (`:3594`), so it lands in `hold.lost`. `_put_back_said` then names it
     ("went while it ran; the next Do makes it again"), and that is a finding, so Do is
     refused.
   - Cells: `test_a_rubric_snapshot_the_sizer_removed_is_named_and_refused` (`:364`).
     It also runs the next beat with a clean sizer and shows that Do makes the snapshot
     again. `test_a_rubric_snapshot_the_sizer_wrote_is_taken_out_and_refused` (`:381`)
     covers the rewritten snapshot and the planted one (subtests: there at launch or not).
   - Checked on iteration-1 code: the removal cell reads BUILT, i.e. red.
   - Why not put the snapshot back: the builder's rule never does (`_take_hold` main
     `:3531`, `_Hold.settle` main `:3434`, docs/04-do.md:842-845), and the brief says to
     apply that rule, not invent a second one. Putting it back would cost a
     `snapshot=True` path through `_take_hold` and `settle` (about 4 lines). It would
     also need a fallback for a snapshot that is held but lost and still present (about
     4 more). And `_put_back_said`'s snapshot clause says "went", which would be false
     for one that changed but could not be put back. Nobody has been judged against a
     PLANNED-time snapshot either: it was pinned by a Do whose output was discarded. The
     reviewer's ask was "refuse … even if regeneration is intentional", and this does
     that.

2. **T5 (i): restoring a nested test path could write outside the bundle.**
   - Cause: iteration 1 held the brief's nested test path (`tests/test_x.py`).
     `_put_back_file` creates its temporary file beside the target (main `:3304`). If
     `tests` had been swapped for a link, that temporary file landed through the link.
   - Reproduced on iteration-1 code: the put-back wrote `outside/test_x.py` with the
     launch bytes (`{'test_x.py': b'launch bytes\n'} != {}`).
   - Fix: `_sizer_hold` (`:2569-2586`) now gives `_take_hold` `owned =
     _do_owned_names(d)` (`:2580`, passed at `:2586`), so Do's paths are `_left_to_do`
     and never held. That is the builder's own hold rule (main `:3531`). Only top-level
     entries are put back, so a put-back's temporary entry is always in the bundle
     itself.
   - A Do path that was there and changed is taken out by `_scrub_planted`, which will
     not remove through a linked parent (main `:3204-3205`) and reports such an entry as
     stuck. A Do path that went is named as not put back.
   - Cell: `test_a_test_path_under_a_directory_swapped_for_a_link_is_never_written_through`
     (`:401`). Two subtests: the link target is empty, or it holds the file. Both assert
     the outside tree is byte-identical.
   - Rejected: adding a parent-link check to `_put_back_file` / `_put_back_tree`. The
     builder never needs it, because its hold is top-level only. It would also create a
     "put back Do's files" rule the builder does not have.

3. **T5 (ii): a denied verdict removal was reported as successful, and the next beat
   raised a bare `PermissionError`.**
   - Fix, in two parts:
     - `_after_sizer` takes the verdict out with `_scrub_planted` and reads the result
       (`:2645-2646`). If removal fails, the line says
       `its verdict "sizing.json" could NOT be taken out`. It adds "Do NOT trust…" and
       "Remove sizing.json first: until it is gone, a re-run can take it for this
       brief's verdict and not run the sizer again". There is no clean-retry promise.
       Removal is tried only when `sizing.json` is there, so a pass that wrote no
       verdict is never reported as having one stuck.
     - `_sizer_pass`'s pre-launch unlink (main `:2513`) now refuses through `_refuse`
       (`:2522-2529`) instead of raising a bare `OSError`. The line says neither the
       sizer nor the builder was started.
   - Cell: `test_a_verdict_that_cannot_be_taken_out_is_named_and_holds_the_next_beat`
     (`:313`). The denial is injected by wrapping `os.rename/replace/unlink/remove` for an
     existing `sizing.json`, the same style as `test_do_input_hold._failing`
     (`:221-243`). Beat 2 is refused with its own line, with the spawn counter still at 1.
   - Checked on iteration-1 code: the line said "its verdict was discarded", i.e. red.
   - Also added, for the same "say what could not be undone" rule:
     `test_an_unwritable_bundle_is_named_with_the_state_it_reads_not_to_be_trusted`
     (`:268`). The sizer forges the set and then `chmod 555`s the bundle. The line must
     say "could NOT be taken out", "the bundle reads COMPLETE" and "Do NOT trust that
     state". It is skipped as root or off POSIX.

4. **There was no test of the failure branch.**
   - `test_a_sizer_that_plants_then_fails_gets_the_same_clean_up_and_refusal` (`:223`):
     `FORGE; exit 3`. It asserts PLANNED, that the forged set is gone, 0 builder calls,
     ONE line containing `and failed (`, and no "continuing on the structural estimate".
     If `_after_sizer` and the advisory return at `:2534-2538` are swapped, this cell
     goes red.
   - Its control: `test_a_sizer_that_fails_without_writing_leaves_do_to_go_on` (`:470`).
     The pass exits 3 with no writes, the advisory path runs, and the bundle reads BUILT.
   - Also added: `test_a_sizer_stopped_after_planting_is_cleaned_up_and_named_before_it_goes_on`
     (`:232`). This is the interrupt branch at `:2539-2542`: a real spawn, then a
     `BaseException`, with the clean-up and a line containing "and was stopped".

5. **P3: the unreadable-entry refusal named the wrong leaf.**
   - Fix: `_refuse_unreadable(d, unreadable, who="builder")` (`:3663-3672`), passed
     through `_take_hold(..., who=…)` (`:3675-3676`, `:3723`). The sizer passes its label
     (`:2586`): "a change the sizer made … neither the sizer nor the builder was
     started". At the default the builder's text is byte-identical.
   - Cell: `test_neither_the_sizer_nor_the_builder_starts_and_the_line_names_both`
     (`:426`): `chmod 0 notes.json`, skipped when root. The spawn counter stays at 0.

6. **Advisory reuse note.** `_put_back_said(hold, who="builder")` (`:3727`) now produces
   the sizer's clauses too, so iteration 1's copy is gone. The builder's output is
   byte-identical at the default.

7. **T3 runtime.** See "T3" below.

Cells added beyond the carry-forward:
- `test_a_planted_close_marker_or_do_file_is_taken_out_too` (`:251`). Subtests for
  `close-disposition`, `build-notes.md` and `tests/test_x.py`. The close marker is the
  one name `_audit_known` probes even when the bundle cannot be listed (main
  `:3177-3178`), and `_sizer_audit` probes it the same way (`:2611-2612`).
- The (b) cell (`:335`) also changes an `iteration-v1/` directory, which must be put back
  whole.
- `test_a_file_under_a_name_no_beat_owns_is_left_alone` (`:460`) is a control. An
  unowned `notes.txt` the sizer writes stays put and the bundle reaches BUILT, because an
  unmatched name is no state.

## The production change, by location

- `leaves.py:2501-2544` `_sizer_pass`:
  - a refusing pre-launch unlink (`:2522-2529`);
  - the prompt is built, then `_sizer_hold` runs last before `_invoke` (`:2530-2531`);
  - `_after_sizer` runs on exit 0 (`:2543`), on an `Exception` (`:2535`, where a finding
    wins over "advisory"), and on an interrupt (`:2541`, which re-raises).
- `:2547-2560`: a comment block stating the rule.
- `:2561-2566` `_sizer_audited`: any owned top-level name except `sizing.json`. Unlike
  the builder's `_audited`, the retry wrapper's logs are included, because no wrapper
  runs around a sizer.
- `:2569-2586` `_sizer_hold`: the listing and the hold, as described in item 2. If the
  bundle cannot be listed, the beat is refused before the sizer spawns.
- `:2589-2591` `_absent`: true for the fingerprint of an entry that was not there.
- `:2594-2623` `_sizer_audit`: planted, changed and unlisted. It reads entries by name
  when the bundle cannot be listed, including a probe for the close marker, as
  `_audit_known` does (main `:3177-3178`).
- `:2626-2680` `_after_sizer`: scrub, `settle`, then discard the verdict, build ONE line,
  and `_refuse`.
  - The line names the files, the bundle's state as read, and "Do NOT trust" whenever
    something was stuck, lost (bar a snapshot that went), unlisted or kept, or the state
    is not PLANNED (`:2663-2666`).
  - It ends with the end condition the brief asks for: fix `[leaves.sizer]` /
    `[[leaves.sizer_escalation]]`, or set `size_guard = "off"` (`:2667-2672`).
- `:3663`, `:3675`, `:3727`: the three `who=` parameters described above.
- `docs/04-do.md:891-909`: one paragraph in the #976 section saying the rule now covers
  the sizer. That doc has no rendered copy under `template/`.

What was kept from #976/#920 as-is: `_fingerprint`, `_do_owned_names`, `_mine`,
`_left_to_do`, `_take_hold`/`_Hold.settle`, `_scrub_planted`, `_put_back_said`,
`_is_snapshot`, `_refuse`. `_audit_bundle` is not called directly, for two reasons
(unchanged from iteration 1, and the reviewer judged the split justified):
- it leaves Check and sign-off files in place as `held`, where the sizer must take them
  out;
- `_audited` skips the wrapper logs.

The classification now follows `_audit_bundle` line for line, except for those two
points.

## Red → green (project runner)

`PDCA_BUNDLE=…/results/issue_918 PDCA_WORKTREE=…/pdca-harness.pdca-wt-l0
timeout 900 ./engine/scripts/run-verify.sh` gives
`PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. The output is in the
worktree's git-ignored `.cache/c4-918.log`. It ran on the final patch: `patch.diff` and
the test copy were written at 04:12:05, C4 ended at 04:12:06, and nothing was edited
after.

- Green leg: `Ran 16 tests … OK`.
- Red leg (production hunks reverted): `Ran 16 tests … FAILED (failures=17)`. 13 cells
  fail, which is 17 failures once subtests are counted. The 3 that pass are the
  no-false-positive controls (verdict-only (c), an unowned name, a failing pass that
  wrote nothing), and they must pass on main too. All are assertion failures, with no
  load errors, because `DoRefused` is reached via `getattr` and exists on main anyway.
  Examples:
  - (a): `'COMPLETE' unexpectedly found in ('COMPLETE', 'BUILT')`.
  - (b), (e), both snapshot cells, the stuck verdict, and the close-marker /
    `build-notes.md` / test-file subtests: "Do was not refused; the bundle reads BUILT".
  - (d), plants-then-fails, stopped: `'COMPLETE' != 'PLANNED'`.
  - link, both subtests: `1 != 0` (the builder made 1 call).
  - unreadable: main's line says "a change the builder made to it … the builder was not
    started", so it lacks "neither the sizer nor the builder was started".
  - unwritable bundle: main's builder line ("the bundle holds files only Check or
    sign-off may write: ["SUMMARY.md", "check-gates.json"] …") lacks "could NOT be taken
    out".
- Extra check, against iteration-1's `leaves.py`: I swapped it in place with
  `git apply` / `git apply -R`, then restored it and confirmed with `cmp` that the
  worktree diff equals `patch.diff`. This ran with the 13-cell module, before the
  close-marker/Do-file, unwritable-bundle and unowned-name cells were added; those three
  were not run against iteration 1. Result: `FAILED (failures=6)`, on the snapshot
  removal, both link subtests, the stuck verdict, the unreadable entry and the interrupt.
  That covers each code finding in the carry-forward (C5, T5 (i), T5 (ii), the P3
  wording). The plants-then-fails cell passed there, as expected: iteration 1 had that
  code path, only no test of it.

## Refute-your-own-test

- **(a) Genuine red?** Yes. `run-verify.sh` reverted the production hunks of
  `leaves.py`; the docs hunk is not code. 13 of the 16 cells then failed on assertions
  (17 failures with subtests), as quoted above. The 3 that passed are controls that must
  pass on main. The carry-forward cells also go red against iteration 1's
  implementation, so they pin the carry-forward findings and not just "no fix at all".
- **(b) Production path?** Yes. Every cell calls the real `driver.advance`, which goes
  through `plan_policy.evaluate(before_do=True)`, `leaves.run_sizer`, `_sizer_pass` and
  `_invoke`. That spawns a real `sh -c` process with the bundle as its cwd.
  - A spawn counter outside the bundle proves the spawns: 2 for the escalation, 1 then
    2 for (e), and 0 for the unreadable cell.
  - Only the builder process (`_invoke_leaf_resilient`) is faked, as in
    `test_evidence_provenance.py`, and it is not the code under test.
  - Two cells inject a failure: the denial for the stuck verdict, and the interrupt
    after a real spawn. Both wrap OS or leaf primitives. The audit code itself is never
    stubbed.
  - The permission cells use real modes: the unwritable bundle is `chmod 555`'d by the
    sizer process itself, and the unreadable cell sets `notes.json` to mode 0 in the
    fixture.
- **(c) Fixture includes the fault?** Yes. The sizer script really does each of these:
  - writes the forged `check-gates.json`, the accepted `SUMMARY.md` and `patch.diff`;
  - writes the close marker, `build-notes.md` and the nested test file;
  - appends to or rewrites `brief.md`, `notes.json`, `plan-advisory-cleared.json` and
    `iteration-v1/`, and `rm`s `auto-iterate.json`;
  - deletes or rewrites the snapshot;
  - swaps `tests/` for a link to a directory outside the bundle;
  - `chmod 555`s the bundle.

  Nothing is curated out.

## T2 (docs)

`./engine/scripts/run-docs-check.sh`, re-run after the last docs reflow (log in the
worktree's `.cache/t2-918-final.log`): `lint_docs: OK`; `render_site: wrote 76 page(s)`;
`render_site: link audit OK`; `PDCA-EVIDENCE: docs lint clean, site render + link audit
clean`.

## T3 (render/update-compat + offline driver suites)

`./engine/scripts/run-suite.sh` on the final tree (log in the worktree's
`.cache/t3-918-final.log`): `PDCA-EVIDENCE: root suite FAILED (rc 1), driver suite FAILED
(rc 1)`. Both suites fail on ONE test, the same one, and it is not this patch's:

- Root suite: `Ran 52 tests … FAILED (failures=1)`. The one failure is
  `test_render_and_run.RenderAndRun.test_render_then_slice`, which runs the rendered
  project's suite: `Ran 3794 tests … FAILED (failures=1, skipped=30)`.
- Offline driver suite: `Ran 3794 tests … FAILED (failures=1, skipped=4)`.
- Both counts are 3778 other tests plus these 16 cells. Iteration 1 ran 3783 in both,
  with its 5 cells. The skip counts are the same as iteration 1's frozen
  `iteration-v1/gate-logs/T3-suite.log:2129,5937`. So `test_sizer_provenance` runs and
  passes in both suites, including CI's render path (`tests.test_render_and_run`, which
  `render-check.yml` runs).
- The one failure in both suites is
  `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  `(family='claude', interactive=True)`: `Lists differ: ['PATH'] != []`. It is
  pre-existing and host-dependent:
  - It is the same failure frozen in iteration 1's log (`T3-suite.log:2117,5925`), which
    Check already judged to reproduce on base.
  - I re-ran that module on base `leaves.py` (my production hunks reverted, then restored
    and checked with `cmp`): `Ran 17 tests … FAILED (failures=1)`, the same assertion.
  - Cause: this host has a root-owned `/usr/local/lib/pdca-harness/sandbox-bin/bwrap`
    (#950). For a Claude-family leaf, `_with_sandbox_bin` (`leaves.py:735-749`,
    untouched by this patch, whose first hunk is at `:2502`) therefore adds that
    directory to `PATH`, and the test expects no `PATH` difference.
  - Per the rubric this is an out-of-scope finding: it needs its own issue, not an
    in-PR fix. I filed nothing, since Do does not write to the tracker. If no issue
    tracks it yet, the human should open one.
- The earlier T3 run (`.cache/t3-918.log`) overlapped my last test edits: its rendered
  leg ran a 13-cell module (3791 tests), while its driver leg ran the 16-cell one (3794).
  It had the same single failure, but its evidence is mixed, which is why it was re-run
  on the final tree.

## Deferred findings (`deferred-findings.json`) — for the human, not build work

Items 1–3 (what the second beat does, how the beat stops, one line or many) are settled
by the brief's iteration-2 criterion, and the build follows it. The stop is `DoRefused`
via `_refuse`, the refusal is ONE line, and (e) pins the second beat: the verdict is
discarded, the sizer is spawned again, and the line states the end condition. Item 0
(overlap with #1066/#1089) and item 4 (citations in the brief) are Plan's and the
human's. Nothing in this build settles item 0.

## Residuals / for the human

- **A stuck verdict whose stamp matches is reused.** If a planting pass leaves a
  verdict that cannot be removed, and its `brief_sha` happens to equal the cache key,
  the next beat's `run_sizer` reuses it without a spawn (`:2366-2369`). The brief puts
  changing the cache out of scope. Reaching this needs a bundle the driver cannot write,
  which is the documented "unwritable bundle" residual. The refusal line says not to
  trust the bundle and to remove `sizing.json` by hand first.
- **Two behaviour changes are fail-closed, by the same rule as Do.** Previously the
  sizer just ran in both cases:
  - an owned entry the driver cannot read before the sizer now refuses the beat before
    the sizer runs;
  - a previous `sizing.json` that cannot be removed before a pass now refuses with a
    line, where it used to raise a bare `OSError`.
- **Out of scope, per the brief.** A sizer writing outside its bundle (#1038's class),
  confining it (#977), and caching.
- **Backport.** `release/0.59` is a separate cycle with the same test.
- **Commit hooks.** The target's `.pre-commit-config.yaml` has only the secret guard: a
  machine-local-file path block and two gitleaks scans. No formatter or linter is
  configured.
  - I did not run `pre-commit` itself, because it can install hook environments under
    `~/.cache`, which is outside this cycle's roots. Instead I ran the same
    `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` the staged-blobs hook
    runs, on each touched file and on `patch.diff`. All four exited 0.
  - This used the locally installed gitleaks 8.21.2; the hook pins v8.30.1. The tree
    has no `.gitleaks.toml`, so the default rules applied.
  - None of the three paths matches the machine-local regex.
  - `git diff --check` is clean, and all added Python lines are ≤ 100 columns, matching
    the file.
- **Housekeeping.** One scratch log landed outside the harness roots: `/tmp/c4-918.log`,
  a copy of an earlier C4 run's output. It is harmless. I did not delete it, per the
  no-cleanup rule. Every later log is in the worktree's `.cache/`, which `.gitignore:11`
  ignores: `c4-918.log`, `t2-918-final.log`, `t3-918.log` (the overlapped T3 run) and
  `t3-918-final.log`.
