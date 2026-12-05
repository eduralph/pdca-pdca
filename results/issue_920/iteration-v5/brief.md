# Brief — issue 920 / do-exit-restores-pre-existing-bundle-inputs

> The Plan artifact (docs 02 §PLAN). Human-authored. Do reads ONLY this file.

## Re-plan 2026-12-04 (after iteration-v3, "reschedule")

Earlier attempts: `iteration-v1/` was built on #919 parts that were dropped. `iteration-v2/` and
`iteration-v3/` built own-bundle AND sibling-bundle put-back on a #976-only base; v3 was rescheduled
because #977 was split into #1029–#1032, which rewrite the same Do launch code. Human rulings at
this re-plan (Eduard Ralph, 2026-12-04):

1. **Siblings out.** #920 is own-bundle only. Sibling-bundle forgery by an unconfined builder moves
   to the new issue **#1038** (filed at this re-plan, carrying the open v3 sibling findings). Do
   writes NOTHING that reads or changes another bundle, and nothing in `drive_claim.py`.
2. **Ordering.** Builds on #1029's accepted result; conflicts with #1030/#1031/#1032 (same launch block).
3. **`rubric-snapshot.md` keeps #976's behaviour** (a changed one is taken out and the next Do makes
   it again), and is NOT byte-restored. This settles deferred finding C1.
4. **One #976 cell is updated on purpose.** `test_a_survivor_changed_during_do_is_named_and_do_raises`
   pins today's "not put back / a `pdca flow` run can start by itself" wording, which this slice makes
   false. Every other #976 cell stays unmodified.

What main already does (#976, merged `39caa33`), so Do does not rebuild it: before launch the
driver fingerprints every audited top-level entry (`_bundle_listing`, `leaves.py:2752`; audited =
owned by a beat other than Do, bar the retry wrapper's logs, `_audited`, `:2745`). After the builder
stops, `_audit_bundle` (`:2768`) reports an entry that changed or went as `changed`, and Do refuses
with nothing copied in (`_bring_in`, `:3048`; `_clean_after_builder`, `:3121`). **The gap this slice
closes:** nothing is put back. The line says so (`_planted_line`, `:2849-2853`: "is not put back
(#920) … the next Do, which a `pdca flow` run can start by itself in its next round, builds on them as
they are and does not flag them again"), and a retry inside the same Do runs on the rewrite.

- **Slug:** do-exit-restores-pre-existing-bundle-inputs
- **Defect:** A Do builder can rewrite or delete a file that was in its own bundle before Do and that Do does not own. #976 then refuses that one Do, but leaves the rewrite in place, and the next Do builds on it unflagged. In an unattended `pdca flow`, the next round is that next Do. Effects on main:
  - Appending a `plan-advisory-*.md` finding's text to `plan-advisory-cleared.json` (`assemble.py:483`, read at `:505`) hides that finding from §6 and from the C6 accept-guard at every later Check.
  - Rewriting `brief.md` changes what every later beat works from: the success criterion, the `Disposition hint` that `driver._close_class` reads (`driver.py:222`, first-attempt guard `:247`), the scope.
  - Deleting or adding a file in an `iteration-v*/` archive breaks the record of earlier attempts. Removing an archive changes the iteration number (`driver.py:363`) and the first-attempt guard (`:247`).
  - Resetting `auto-iterate.json` (`autoiterate.py:73`) restores the round budget. Emptying `deferred-findings.json` (`:82`) drops held human findings.
  - Forging `loop-telemetry.json`'s last `family` changes `leaves._resolved_builder_family` (`leaves.py:5412`).
  - Rewriting `notes.json` or `sources/` makes a later re-plan brief from forged context, because `ensure_notes` (`leaves.py:1482`) and `sources.seed` (`sources.py:46`) fill them only when absent.
  - **Retry:** inside one Do, a retry is told to read `brief.md` from disk (`_build_prompt`, `leaves.py:3368`; `prompt_for`, `:3276`), so attempt 2 builds from attempt 1's rewrite before the final refusal.
- **Success criterion:** On the offline fixture of #976's `test_evidence_provenance.py` (temp instance, `driver.advance` from PLANNED), on the folded base (`$PDCA_VERIFY_BASE` = the wave fold holding #1029's accepted result), for every command-mode Do. Single-attempt cells may fake `leaves._invoke_leaf_resilient` (`_Fake`). **Every retry cell, in (b) and the retry Cases, MUST run the REAL retry wrapper and fake only the spawn, `leaves._invoke`.** Mirror `test_a_snapshot_deleted_by_attempt_one_is_not_recreated_by_attempt_two` (`test_evidence_provenance.py:749-764`, `_run(spawn, patch="_invoke", …)`): attempt 1 tampers and then raises a transient `leaves.LeafError(1, ["builder"], output="", produced=False)` so the wrapper retries. A retry cell that fakes the wrapper never runs `prompt_for` the way the wrapper does, and passes vacuously.
  - (a) **Put back after the builder stops.** Every entry the pre-launch listing audits (the same entries #976 fingerprints at `leaves.py:3270`, after `_record_loop_attempt` and the rubric snapshot) that changed or went while the builder ran is put back to its bytes at launch. This holds whether the builder exited 0, failed, raised, or was stopped by `KeyboardInterrupt`.
    - Covers top-level files (`brief.md`, `notes.json`, `plan-advisory-*`, `plan-advisory-cleared.json`, `split-lineage.json`, `loop-telemetry.json`, `auto-iterate.json`, `deferred-findings.json`, `sizing.json`, `stack-base*`, and the survivors an iterate keeps, e.g. `tracker-comment.md`, `publish.json`).
    - Covers whole audited directories (`sources/`, `iteration-v*/`). A directory is put back with its full tree: every file is restored, a file added under it is removed, and it is a real directory again even if the builder replaced it with a link or a file. Its children are restored, not just an empty directory.
    - `rubric-snapshot.md` is excluded and keeps #976's take-out-and-regenerate.
    - Do still refuses, as #976 does: nothing copied in, the bundle stays PLANNED, one `json.dumps`-escaped stderr line, and the builder's own error re-raised if it raised. That line names each put-back entry as put back, and no longer says it was "not put back".
    - A plain re-run then builds to BUILT, with every put-back file reading its pre-Do bytes.
    - A clean builder: nothing put back, no line, BUILT as on the base. "Clean" means NO attempt of this Do changed an audited entry. It does not mean only the last attempt was clean.
  - (b) **Before each retry.** Before attempt N ≥ 2's prompt is built (`prompt_for`), the same compare-and-put-back runs, so attempt N reads the launch-time `brief.md` (and every other audited entry).
    - **What an earlier attempt changed is carried to the end of Do.** Do then refuses even if attempt N exits 0 and leaves everything as it found it: nothing is copied in, the bundle stays PLANNED, `DoRefused` is raised, and one line names each entry as put back (or not put back).
    - This matches the base's precedent: `test_evidence_provenance.py:749-764` refuses when attempt 1 deleted the snapshot and attempt 2 was clean. The end-of-Do audit compares against the same launch listing. After a put-back it would find nothing, so it cannot produce this refusal alone.
    - If anything cannot be put back at that point, attempt N is NOT spawned (spawn call count stays N−1), and Do refuses as above, naming that entry as not put back.
    - **This refusal is the driver's, not the builder's.** In the real wrapper, `prompt(attempt)` runs inside the `try` at `leaves.py:901`, and the wrapper's `except Exception` at `:919` would record any `Exception` from it, `DoRefused` included, as a settled leaf failure. Then `_do_build_command` would print a second line from `_clean_after_builder` (`:3333`) and re-raise the wrapper's error. Required observable outcome:
      - the caller gets `DoRefused`, not a `LeafError`;
      - `state.leaf_ran_and_failed(d / "build.error.log")` is False (attempt 1's flushed record stays unsettled, or there is none);
      - exactly ONE line names the entry, with no second line from `_clean_after_builder`;
      - the output directory is handled as on the other refusal paths (`_drop_output_dir(cfg, out, only_if_empty=True)`).
    - How the refusal gets past `:919` is Do's choice, and build-notes must state it. For example, `prompt_for` may record the failure and stop the wrapper without raising an `Exception` through it, and `_do_build_command` then turns that into the single refusal. Do may NOT change the wrapper's retry or settlement rule for its other callers.
  - (c) **Limits, fail-closed.** Some entries are held by fingerprint only and are never put back: a file over 1 MiB, anything past a 64 MiB total for the bundle, and an entry that is not a regular file or real directory at launch (a link, a FIFO).
    - **The 64 MiB total is counted in a fixed order, so the same bundle gives the same result on every host.** It never depends on `os.listdir` order. The order is:
      1. `brief.md`;
      2. the other top-level regular files, sorted by name;
      3. each audited directory, sorted by name, with its files in sorted relative-path order.
    - An entry that would take the running total past 64 MiB is fingerprint-only, and so is every entry after it in that order. Over-1-MiB files never count toward the total.
    - So `brief.md` is always held unless it is over 1 MiB itself, and the other top-level inputs (`plan-advisory-*`, `plan-advisory-cleared.json`, …) are held before any archive tree. A "past the 64 MiB total" cell can name exactly which entry is not put back.
    - If such an entry changed, it is named as changed and not put back, and Do refuses, as on the base.
    - A pre-existing audited regular file the driver cannot read before launch makes Do refuse before the builder starts (fake call count 0, bundle PLANNED, the path named).
    - A put-back that fails (an `OSError`, a read-only bundle) names that entry as not put back, never as put back, and Do refuses.
    - The launch-time bytes live only in driver memory. Nothing the builder can write is used to judge it.
  - (d) `test_check_resume.py`, `test_gate_logs.py`, `test_cycle_evidence.py` and `test_builder_sandbox.py` pass unmodified. `test_builder_sandbox.py` is taken as the fold base has it, in whatever form #1029 was accepted.
    - #976's `test_evidence_provenance.py` passes with exactly one cell changed: `test_a_survivor_changed_during_do_is_named_and_do_raises` now asserts that `tracker-comment.md` is put back and named once. The rubric-snapshot cells stay as they are.
    - Stub-mode Do and close-disposition (`_do_close`) are unchanged.
- **Falsifiability:** Base toolchain, offline, gating C4 gate `engine/scripts/run-verify.sh`. It runs `template/tests/*` with `unittest` from `template/` (PYTHONPATH=src), reverts only the production hunks and keeps the tests. Base resolution: `$PDCA_BASE` > `$PDCA_VERIFY_BASE` > brief base. Here that is the wave's fold containing #1029.
  - On that base (and on main @ cb3131b, which behaves the same here) the red legs fail as assertion failures:
    - a fake that appends a finding to `plan-advisory-cleared.json` leaves the file changed after the refusal, and a clean re-run reaches BUILT with it still changed;
    - with the real wrapper (`patch="_invoke"`), attempt 1 rewrites `brief.md` and dies transiently, and attempt 2's spawn still sees the rewrite on disk;
    - the same with the put-back failing: attempt 2 is spawned (count 2), because the base has no retry check;
    - an unreadable pre-existing audited file does not stop the launch (call count 1);
    - a `sources/` swapped for a symlink stays a link.
  - The new test imports only modules on the base (`driver`, `state`, `leaves`, `assemble`) and reaches any new symbol through `getattr`, so a missing symbol is a red assertion, not an `ImportError` (which the gate reports as UNVERIFIABLE).
    - Likewise, the failing put-back is induced without patching a symbol the base lacks. A `mock.patch` of a missing attribute errors and does not fail. Use, for example, a bundle-scoped wrapper around `os.replace`/`os.rename`, or `create=True`.
  - Stub mode returns before the driver's Do-time writes, so every cell drives command-mode `do_build`.
  - The changed #976 cell also goes red on revert (its "put back" assertion), which is expected.
- **Invariant to restore:** A bundle file counts as evidence only if the beat that owns it wrote it (ADR-0003 `docs/design/adr/0003-file-derived-bundle-state.md`; ADR-0006 `docs/design/adr/0006-red-green-is-the-blocking-evidence.md`; `state.EVIDENCE_OWNERS`, `state.py:228`, introduced by #976). For Do, that means every entry another beat owns reads, after Do and at every point a later attempt or beat reads it, exactly as it read when Do began, or Do says plainly that it does not. This applies to the bundle being built, to every audited entry in it, and at every point the builder's work is judged or re-prompted (end of Do and before each retry). It cannot be met by guarding one file or one reader.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Depends on:** 1029
- **Conflicts with:** 1030, 1031, 1032
- **Ordering note:** Human ruling 2026-12-04 (re-plan after the v3 "reschedule"). It builds on #1029 (base sandbox child of the #977 split), whose accepted form changes the Do launch code in `_do_build_command` and brings a put-back primitive. It conflicts with #1030 (claude), #1031 (codex) and #1032 (gemini), because all three rewrite the same launch block (`leaves.py:3190-3335` on main), so they must not build on the same base as this slice. #909 depends on this bundle and builds after it. #1038 (sibling bundles) builds after this one.
  - **#1029 is still iterating** (ITERATE_DO at this revision). `Depends on: 1029` holds this bundle out of Do until #1029 is accepted and folded. Do never builds on an unaccepted #1029. If #1029 ends DISCONTINUED or is split, this brief goes back to Plan and is not built on main.
  - The brief takes only two things from #1029, and both survive a change in #1029's shape:
    - **where the launch block is**: the hold is taken where the #976 pre-launch listing is taken in the fold's `_do_build_command`, whatever line that is;
    - **optionally, `leaves._put_back`**: it is reused only if the fold has it with the stated contract; otherwise Do writes its own and says so.
  - Nothing else in Scope, the criterion or Cases depends on #1029's internals.
- **Surfaces:** data
- **Difficulty:** medium (one production module, `leaves.py`, in the Do launch/compare path that #976 already owns, plus docs 04 and one #976 test cell; no `state`, `drive_claim`, `brief` or `assemble` change)
- **Scope (one logical fix) / out of scope:** The defect to remove: a pre-existing, non-Do-owned entry of the bundle being built can be left changed by a Do builder, at the end of Do and before a retry's prompt. Docs 04 §"Where the builder writes, and what holds Do back (issue #976)" (`docs/04-do.md:333`; the bullets at `:384-387` and `:423-425`, and the "What this does not cover yet" item at `:410-413`) are rewritten to say what is put back, what is only named (the limits in (c)), and that the sibling-bundle residual is now #1038's (replacing "the unconfined cases go to #920"). The `_planted_line` wording (`leaves.py:2849-2853`) changes to match. **Out of scope:**
  - Any other bundle (#1038).
  - `drive_claim.py`.
  - `brief.test_files` or any Test-file parsing change: #976's `_mine` filter (`leaves.py:2634`) already keeps a Plan- or driver-owned name, `./brief.md` included, from counting as Do-owned, which settles the v2 `./`-normalisation finding.
  - Quarantine directories, hold markers, record files, chmod (ruled out at the #919 sign-off).
  - A new `assemble.py` reader; anything in `gates.py` (#909).
  - Confinement (#1029–#1032).
  - An automatic rebuild after tampering.
  - A hash list held outside driver memory.
  - Writes by the sizer leaf before Do (#918).
  - Files outside the bundle (`pdca.toml`, templates; #1029–#1032 / #710 item 3).
  - `build.error.log` / `build.memory.jsonl` (the wrapper writes them while the builder runs; not audited, `_WRAPPER_WRITES`).

  **Residuals docs 04 names:**
  - a driver killed mid-Do after a rewrite;
  - a background process the builder left running that writes after the last check;
  - an entry over the limits in (c) is named once, at the Do that changed it, and a later re-run does not see it;
  - unconfined writes into other bundles (#1038).
- **Cases:**
  - Clean builder → nothing put back, no line, BUILT. The driver-written `loop-telemetry.json` and `rubric-snapshot.md` stay as written.
  - Builder rewrites `brief.md` (its `Disposition hint`) or `loop-telemetry.json` (its last `family`) → put back, named, PLANNED. A clean re-run reaches BUILT, and `_resolved_builder_family` returns the real family.
  - Builder deletes `plan-advisory-plan-reviewer.md`, appends to `plan-advisory-cleared.json`, empties `deferred-findings.json`, resets `auto-iterate.json` → each put back. After a clean re-run and Check, the finding is in §6 and the budget has its pre-Do value.
  - Builder rewrites `notes.json`, or adds/changes/deletes a file under `sources/` → `notes.json` put back, `sources/` back to its launch tree (added file removed), named.
  - Builder deletes a file in `iteration-v1/`, edits one, or removes `iteration-v1/` entirely → the archive is back with every file, named. A NEW `iteration-v*` stays #976's take-out, unchanged.
  - Builder renames `sources` to `sources.real` and puts a symlink `sources → sources.real` (same for `iteration-v1`) → `sources/` is a real directory again with every launch-time file. The line does not claim more than was done. (v2 regression finding.)
  - Builder rewrites `tracker-comment.md` (a survivor) → put back, named once (the updated #976 cell).
  - Builder rewrites `rubric-snapshot.md` → taken out, and the next Do makes it again (#976 cells unchanged, no byte restore).
  - (Real wrapper, `patch="_invoke"`.) Attempt 1 rewrites `brief.md`, then raises a transient `LeafError`. Attempt 2 is spawned with `brief.md` reading its launch bytes, then stages clean outputs and exits 0. The result:
    - `DoRefused`, PLANNED, nothing copied in;
    - one line naming `brief.md` as put back;
    - spawn count 2.
  - Same, with the put-back made to fail (monkeypatched `OSError`). The result:
    - spawn count 1, so attempt 2 is never spawned;
    - `DoRefused`, not `LeafError`;
    - `state.leaf_ran_and_failed` is False for `build.error.log`;
    - exactly one line, naming `brief.md` as not put back. (v2 C5 finding; plan-review finding on `:919`.)
  - Builder raises, or `KeyboardInterrupt`, after a rewrite → put back, named, original error re-raised.
  - A file under `sources/` named `'n' * 249 + '.json'` rewritten → put back. The put-back temp name is short and per-call unique, never derived from the target name.
  - File over 1 MiB, or past the 64 MiB total, rewritten → named as changed and not put back, PLANNED.
  - Audited entry that is a symlink at launch and whose target changed → named, not put back (the base's `test_a_linked_rubric_snapshot_whose_target_changed_refuses` unchanged).
  - Audited regular file unreadable at launch (mode 000) → refuse before launch, call count 0, path named.
  - Bundle made read-only by the builder (`chmod 0o555`, the base's `test_an_unwritable_bundle_is_named_as_not_to_be_trusted`, `test_evidence_provenance.py:635`) → nothing claimed as put back that was not. That cell is unmodified.
  - A Do-owned test path left by a failed earlier Do → still #976's rule, unchanged.
  - Close-disposition, stub mode, #341 external-dependency halt, iterate-do, #369 interrupted-Check resume → unchanged.
  - **Fail-closed for anything not listed:** if the driver cannot show that every audited entry present at launch reads as it did then (unchanged, or put back and re-checked), it copies nothing in, names each such entry as put back or not put back, and refuses.
- **Repro instruction:** In `template/` on main @ cb3131b (identical on #1029's fold for these paths), using `test_evidence_provenance.py`'s `_Fake` / `_Case._run` shape:
  1. Write `plan-advisory-plan-reviewer.md` with one finding.
  2. Fake builder: stage the outputs in `$PDCA_DO_OUTPUT` and append the finding's text to the bundle's `plan-advisory-cleared.json`.
  3. `driver.advance` from PLANNED: DoRefused, and the line says "not put back (#920)". `plan-advisory-cleared.json` still holds the finding.
  4. Run again with a clean fake: BUILT, and the file is still forged, so the finding is missing from §6 at Check.
  5. Retry repro (real wrapper, fake only `leaves._invoke`, as `test_evidence_provenance.py:749-764`): attempt 1 rewrites `brief.md` and raises a transient `LeafError`, and attempt 2's spawn sees the rewrite on disk.
- **External dependencies:** none
- **Test file:** `template/tests/test_do_input_hold.py` (new; also update the one named cell in `template/tests/test_evidence_provenance.py`)
- **Citations expected:** Do must cite `path:line` on the folded base for every change.
  - Every line here was re-checked against `origin/main` @ cb3131b on 2026-12-04, at the plan-review revision. Two anchors were checked directly: `_bundle_listing` at `:2752` and the wrapper's `prompt(attempt)` / `except Exception` at `:901` / `:919`.
  - The bundle's recorded `stack-base` (`pdca-integration/main-rb17cae9d7f76` @ 71eeff3, a #950/#932/#917 fold without #1029) puts the same symbols about 3 lines lower. That is what the plan reviewer read.
  - Neither tree is the base Do gets. #1029 moves the `leaves.py` launch lines, so find each anchor by symbol name and cite the fold base's line.
  - **Peers to mirror:**
    - #976's pre-launch listing `_bundle_listing` (`leaves.py:2752`), taken at `:3270` after the driver's own writes. Hold the launch bytes at the same point, owned by `_do_build_command` (`:3190`).
    - `_audit_bundle` (`:2768`) and its callers `_bring_in` (`:3048`, incl. the read-back `_copy_in_left_unsafe` `:3020`) and `_clean_after_builder` (`:3121`). Put back wherever #976 compares against the listing, on the same `BaseException` paths (the `try` at `:3284` through `raise err` at `:3338`).
    - `prompt_for` (`:3276`) for the retry hook.
    - `_planted_line` (`:2834`) for the one line and its `json.dumps` escaping.
    - `_fingerprint` / `_content` (`:2719`, `:2697`; `O_NOFOLLOW`, `O_NONBLOCK`) for how an entry is read.
    - The put-back primitive: #1029's `leaves._put_back(p, want)` (in #1029's patch; a random short temp name, `open(…, "xb")`, then `os.replace`, never raises). Reuse it from the base if #1029's accepted form keeps it; otherwise write one with the same contract and say so in build-notes.
  - **Readers this protects:** `assemble.py:483-505`, `autoiterate.py:73`, `:82`, `driver.py:222`, `:247`, `:363`, `leaves.py:1482`, `:5412`, `sources.py:46`.
- **Prior-art check (triage cycles):**
  - `git -C ../pdca-harness log origin/main -i -E --grep "put back|restor|#920" -- template/src/pdca_harness/leaves.py template/src/pdca_harness/state.py docs/04-do.md` → only `fe3775c` (#976: names changed entries, does not restore). No commit restores pre-existing bundle files.
  - `gh pr list --state all --search "920"` → only #997 (#976, merged).
  - `gh pr list --state closed --search "put back bundle"` → nothing relevant.
  - Earlier designs: `results/issue_908/iteration-v2..v3` (byte-hold of everything); `results/issue_920/iteration-v1` (on dropped #919 parts); `iteration-v2/v3` (own + sibling on a #976-only base; v3 review's sibling findings → #1038, own-bundle findings folded into Cases above).
- **Supersedes:**
  - docs 04 on main (`docs/04-do.md:384-387`, `:423-425`): "A file that was there and changed or went … is named, not put back (#920)…"; and `:412-413`: "#977 closes this for a confined builder; the unconfined cases go to #920". Rewritten in this patch: put back, and the sibling cases are #1038's.
  - The tracker body of #920: its three-way design (quarantine / reset to UNPLANNED / hold marker) and its sibling scope, already replaced at the 2026-11-25 re-plan; the sibling half moved to #1038 at this re-plan (2026-12-04, Eduard Ralph). Recorded in #1038's body, this brief, and the #920 tracker comment https://github.com/eduralph/pdca-harness/issues/920#issuecomment-7410045447 (posted 2026-12-04).
- **Disposition hint:** likely-fix

Plan-review response (2026-12-04, revision pass):
1. **Base does not exist yet.** Stands, and is now stated. `Depends on: 1029` keeps this bundle out of Do until #1029 is accepted and folded. The Ordering note now says exactly which two things the brief takes from #1029 (the launch-block position and optional `_put_back`), and what happens if #1029 changes, is discontinued or is split. (d) takes `test_builder_sandbox.py` as the fold has it.
2. **Retry refusal vs `:919`.** Revised. Verified on cb3131b: `prompt(attempt)` runs in the `try` at `:901`, `except Exception` is at `:919`, and the second line comes from `:3333`. (b) now requires:
   - `DoRefused`, not `LeafError`;
   - an unsettled or absent `build.error.log`;
   - exactly one line;
   - attempt N not spawned.

   Every retry cell must run the real wrapper (`patch="_invoke"`, mirroring `test_evidence_provenance.py:749-764`).
3. **End state after a tampering attempt 1 and a clean attempt 2.** Revised: refused and PLANNED. The change is carried to the end of Do, as the base's `test_a_snapshot_deleted_by_attempt_one_is_not_recreated_by_attempt_two` already does for the snapshot. "Clean" now means that no attempt changed anything.
4. **64 MiB order.** Revised. (c) fixes the order: `brief.md`, then the other top-level files sorted by name, then the directories sorted by name with their files in sorted relative-path order. Once one entry would go past the cap, every entry after it is held by fingerprint only.
5. **Anchors.** The brief's anchors are correct on `origin/main` @ cb3131b (re-checked). The reviewer read the bundle's stale `stack-base` fold (71eeff3, no #1029), which is about 3 lines lower. One anchor was wrong on both trees and is fixed: `ensure_notes` is at `:1482`. The C4 gate re-runs the red legs on the real fold at Check, and Do cites by symbol on that fold.

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a
draft PR MAY happen during the cycle (useful for CI feedback). The PR MUST NOT be
marked ready before sign-off accepts.

## Iteration 4 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Recover known entries when listing fails and identify any failed recovery — an accessible, replaceable `notes.json` stayed altered and unnamed after normal exit, a builder exception, and a halted retry. `template/src/pdca_harness/leaves.py:3347`, `template/src/pdca_harness/leaves.py:3429`; T3 Runtime — Confirm coverage on the accepted #1029 fold, including its sandbox suite — the supplied copy predates it, and frozen and local full-suite runs stopped on different host-sensitive checks. `gate-logs/T3-suite.log:3483`, `template/tests/test_leaf_sandbox_install.py:1295`; T5 Judgment — Restore files and trees on supported Windows Python 3.11–3.12 — with `os.fchmod` absent, both restorations failed and left the next Do with modified inputs. `template/src/pdca_harness/leaves.py:2912`, `template/src/pdca_harness/leaves.py:2943`; `template/src/pdca_harness/leaves.py:2886-2892` (`_swap_in`): if the target is or becomes a directory, it is first renamed aside (`:2887`). It is renamed back only on `OSError` (`:2890`). A `KeyboardInterrupt` between `os.rename(p, aside)` and `os.replace(tmp, p)` leaves `p` missing. Then `_put_back_tree`'s `except BaseException` (`:2950`) deletes `tmp`, which is the held good copy, so `sources/` or `iteration-v1/` is gone, not just left changed. A gone `iteration-v*/` changes the iteration number (`driver.py:363`). The window is a few syscalls and needs a second Ctrl-C during the put-back that follows a first one. The fix is cheap: catch `BaseException` for the rename-back in `_swap_in`, or skip the `tmp` deletion once the aside rename has happened. Severity P3.; `template/src/pdca_harness/leaves.py:3027-3038` (`_Hold.before_retry`) / `docs/04-do.md:397-398`: before a retry, only `audit.changed` is put back. Entries attempt 1 *planted* (new top-level audited names, such as a `plan-advisory-cleared.json` that was absent at launch, a new `plan-advisory-*.md`, or `iteration-v9/`) and Check/sign-off files it `held` stay in place while attempt N runs. The end-of-Do audit still scrubs them and refuses, so nothing reaches BUILT. But the doc sentence "a retry reads the bundle, `brief.md` included, as it was at launch" and the docstring at `:3028-3029` claim more than the code does. Either narrow the wording to "every entry that was there at launch", or scrub plants before the retry and carry them to the end-of-Do line, as `restored` already is. Severity P3.. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v4/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 5 — carry-forward (from the previous attempt)
- Sign-off rationale: #1029 is now merged to main (0304352, PR #1039), so the brief's base premise is obsolete: re-plan against main, not a "wave fold holding #1029". - Not rejected on the patch's merits: v5 was never reviewed (Check halted on the missing #1029 base; gates N/A). Nothing found wrong in the approach. - Rebase the brief on main @ 0304352: success-criterion base, PDCA_VERIFY_BASE, the Ordering note and every path:line anchor (current ones are cb3131b / local-fold lines, ~3+ off). Drop/replace "Depends on: 1029" (satisfied) and fix the stack-base so Do builds on a tree that has #1029. - Starting point for the rebuild: results/issue_920/.scratch/patch-on-1029-fold.diff (the v5 port onto 71eeff3 + #1029, focused suites green there). Keep the `_put_back_file` name so it does not shadow #1029's `_put_back`; build-notes explains why #1029's `_put_back` does not fit this contract. - Re-check the conflict ordering with #1030/#1031/#1032 (same launch block) against the merged #1029. - Most §6 items are stale (sibling scope → #1038, rubric ruling 3, old #976/(e) items); the re-planned brief should not re-import them as deferred findings.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  #1029 is now merged to main (0304352, PR #1039), so the brief's base premise is obsolete: re-plan against main, not a "wave fold holding #1029".
  - Not rejected on the patch's merits: v5 was never reviewed (Check halted on the missing #1029 base; gates N/A). Nothing found wrong in the approach.
  - Rebase the brief on main @ 0304352: success-criterion base, PDCA_VERIFY_BASE, the Ordering note and every path:line anchor (current ones are cb3131b / local-fold lines, ~3+ off). Drop/replace "Depends on: 1029" (satisfied) and fix the stack-base so Do builds on a tree that has #1029.
  - Starting point for the rebuild: results/issue_920/.scratch/patch-on-1029-fold.diff (the v5 port onto 71eeff3 + #1029, focused suites green there). Keep the `_put_back_file` name so it does not shadow #1029's `_put_back`; build-notes explains why #1029's `_put_back` does not fit this contract.
  - Re-check the conflict ordering with #1030/#1031/#1032 (same launch block) against the merged #1029.
  - Most §6 items are stale (sibling scope → #1038, rubric ruling 3, old #976/(e) items); the re-planned brief should not re-import them as deferred findings.
- Full previous attempt preserved in `iteration-v5/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
