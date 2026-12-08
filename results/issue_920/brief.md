# Brief — issue 920 / do-exit-restores-pre-existing-bundle-inputs

> The Plan artifact (docs 02 §PLAN). Human-authored. Do reads ONLY this file.

## Re-plan 2026-12-04 (after iteration-v5, iterate-to-Plan)

Why this revision exists: v5 was built and judged against "the wave fold holding #1029's accepted
result". #1029 is now **merged to main** (`0304352`, PR #1039), so that fold is gone. v5 was never
reviewed: Check halted on the missing base, gates N/A. Nothing was found wrong with its approach.
This revision rebases the brief on `origin/main` @ `0304352`. The design is the same, and every anchor
below was re-checked on that commit. Earlier attempts:
- `iteration-v1/` was built on #919 parts that were dropped.
- `iteration-v2/` and `iteration-v3/` built own-bundle and sibling-bundle put-back. The sibling half
  moved to #1038.
- `iteration-v4/` was reviewed. Its findings are closed by v5 and are now Cases below.
- `iteration-v5/` was ported to #1029. The port applies cleanly to main; see Citations.

Human rulings that still stand (Eduard Ralph, 2026-12-04, tracker comment linked under Supersedes):
1. **Own bundle only.** Sibling-bundle forgery by a builder that runs without a sandbox is #1038. Do
   writes nothing that reads or changes another bundle, and nothing in `drive_claim.py`.
2. **`rubric-snapshot.md` keeps #976's behaviour.** A changed snapshot is taken out and the next Do
   makes it again. It is never restored byte for byte.
3. **One #976 cell is updated on purpose:** `test_a_survivor_changed_during_do_is_named_and_do_raises`.
   It pins today's "a `pdca flow` run can start by itself" wording, which this slice makes false.
   Every other #976 cell stays unmodified.

Rulings at this revision (Eduard Ralph, 2026-12-04):
4. `Depends on: 1029` is dropped, because it is satisfied on main. #920 is meant to go **before**
   #1030–#1032, which still conflict with it. That order is not yet enforced; see the Ordering note.
5. No split. The sizer's "watch" seam (retry hook (b) apart from (a)) is declined: v5's port already
   works on main as one unit.
6. Cleanup in the bundle: the stale `stack-base` / `stack-base-tip` (71eeff3, a fold without #1029)
   were removed, so Do builds on main. The 22 deferred findings were all settled by these rulings, by
   #1038 or by #1029's merge. They were moved to `iteration-v5/deferred-findings.json` and are not
   carried into this cycle.

What main already does (#976 `fe3775c`, with #1029's launch layout `9078dfe`), so Do does not rebuild
it. Inside `_do_build_command` (`leaves.py:4067`), the last pre-launch step is the listing
`before = _bundle_listing(d, owned)` (`:4164`). It runs after the rubric snapshot (`:4156`) and
`_record_loop_attempt` (`:4161`). It fingerprints every audited top-level entry: `_bundle_listing`
`:2763`, `_audited` `:2756`, meaning owned by a beat other than Do, except the retry wrapper's logs.
After the builder stops, `_audit_bundle` (`:2779`) reports any such entry that changed or went as
`changed`. Do then refuses and copies nothing in: `_bring_in` `:3059`, `_clean_after_builder`
`:3138`. **The gap:** nothing is put back. The line says so at `_planted_line` `:2845`, wording at
`:2862`: "is not put back (#920)". The next Do builds on the rewrite unflagged. Inside one Do, a
retry also runs on the rewrite.

- **Slug:** do-exit-restores-pre-existing-bundle-inputs
- **Defect:** A Do builder can rewrite or delete a file that was in its own bundle before Do and that Do does not own. #976 refuses that one Do but leaves the rewrite in place, and the next Do builds on it unflagged. In an unattended `pdca flow`, the next round is that next Do. Effects on main @ 0304352:
  - Appending a `plan-advisory-*.md` finding's text to `plan-advisory-cleared.json` hides that finding from §6 and from the C6 accept-guard at every later Check. The file is named at `assemble.py:483` and read at `:505`.
  - Rewriting `brief.md` changes what every later beat works from: the success criterion, the scope, and the `Disposition hint` that `driver._close_class` reads (`driver.py:222`; first-attempt guard `:247`).
  - Deleting or adding a file in an `iteration-v*/` archive breaks the record of earlier attempts. Removing a whole archive changes the iteration number (`driver.py:363`) and the first-attempt guard (`:247`).
  - Resetting `auto-iterate.json` (`autoiterate.py:73`) restores the round budget. Emptying `deferred-findings.json` (`:82`) drops held human findings.
  - Forging `loop-telemetry.json`'s last `family` changes `leaves._resolved_builder_family` (`leaves.py:6329`).
  - Rewriting `notes.json` or `sources/` makes a later re-plan brief from forged context. `ensure_notes` (`leaves.py:1485`) and `sources.seed` (`sources.py:46`) fill them only when they are absent.
  - **Retry:** inside one Do, a retry is told to read `brief.md` from disk (`_build_prompt`, `leaves.py:4250`, via `prompt_for`, `:4171`). So attempt 2 builds from attempt 1's rewrite before the final refusal.
- **Success criterion:** Checked on the offline fixture of #976's `test_evidence_provenance.py`: a temp instance, `driver.advance` from PLANNED, every Do in command mode. The base is `origin/main` @ `0304352`, which contains #1029, or the run's fold of main if the flow makes one. Single-attempt cells may fake `leaves._invoke_leaf_resilient` (`_Fake`). **Every retry cell, in (b) and in the retry Cases, MUST run the REAL retry wrapper and fake only the spawn, `leaves._invoke`.** Mirror `test_a_snapshot_deleted_by_attempt_one_is_not_recreated_by_attempt_two` (`test_evidence_provenance.py:749-764`, `_run(spawn, patch="_invoke", …)`). There, attempt 1 tampers and then raises a transient `leaves.LeafError(1, ["builder"], output="", produced=False)`, so the wrapper retries. A retry cell that fakes the wrapper never runs `prompt_for` the way the wrapper does, so it passes vacuously.
  - (a) **Put back after the builder stops.** The pre-launch listing audits a set of entries: the same ones #976 fingerprints at `leaves.py:4164`, after `_record_loop_attempt` and the rubric snapshot. Every one of them that changed or went while the builder ran is put back to its bytes at launch. This holds whether the builder exited 0, failed, raised, or was stopped by `KeyboardInterrupt`.
    - **Top-level files.** These include `brief.md`, `notes.json`, `plan-advisory-*`, `plan-advisory-cleared.json`, `split-lineage.json`, `loop-telemetry.json`, `auto-iterate.json`, `deferred-findings.json`, `sizing.json` and `stack-base*`. They also include the survivors an iterate keeps, for example `tracker-comment.md` and `publish.json`.
    - **Whole audited directories** (`sources/`, `iteration-v*/`). A directory is put back with its full tree: every file is restored, and a file added under it is removed. It is a real directory again even if the builder replaced it with a link or a file. Its children are restored, not just an empty directory.
    - **A directory is held whole or not at all.** If anything under it cannot be held at launch, the whole directory is held by fingerprint only and is never put back, not even in part. That covers a file over 1 MiB, a file past the 64 MiB total, and a link, FIFO or other non-regular entry. See (c).
    - **Modes are kept.** A put-back file or directory keeps its launch mode, for example `notes.json` at `0o600`.
    - **`rubric-snapshot.md` is excluded.** It keeps #976's take-out-and-regenerate.
    - **Do still refuses, as #976 does.** Nothing is copied in, the bundle stays PLANNED, one `json.dumps`-escaped stderr line is printed, and the builder's own error is re-raised if it raised. That line names each entry as put back, and no longer says "not put back" for an entry that was.
    - **A plain re-run then builds to BUILT,** with every put-back file reading its pre-Do bytes.
    - **A clean builder:** nothing put back, no line, BUILT as on the base. "Clean" means NO attempt of this Do changed an audited entry. It does not mean only that the last attempt was clean.
  - (b) **Before each retry.** Before attempt N ≥ 2's prompt is built (`prompt_for`, `leaves.py:4171`), the same compare-and-put-back runs, so attempt N reads the launch-time `brief.md` and every other audited entry. An audited entry an earlier attempt *planted* (absent at launch, e.g. a `plan-advisory-cleared.json` or a new `plan-advisory-*.md`) is also taken out before attempt N, except the rubric snapshot, which keeps #976's rule. The retry therefore reads the bundle as it was at launch.
    - **What an earlier attempt changed or planted is carried to the end of Do.** Do refuses even if attempt N exits 0 and leaves everything as it found it: nothing is copied in, the bundle stays PLANNED, `DoRefused` is raised, and one line names each entry as put back, taken out, or not put back.
    - This matches the base's precedent, `test_evidence_provenance.py:749-764`: it refuses when attempt 1 deleted the snapshot and attempt 2 was clean. The end-of-Do audit compares against the same launch listing, so after a put-back it finds nothing; it cannot produce this refusal on its own.
    - **If anything cannot be put back at that point, attempt N is NOT spawned.** The spawn call count stays N−1, and Do refuses as above, naming that entry as not put back.
    - **This refusal is the driver's, not the builder's.** In the real wrapper (`_invoke_leaf_resilient`, `leaves.py:837`), `prompt(attempt)` runs inside the `try` at `:900-901`. The wrapper's `except Exception` at `:919` would record any `Exception` from it, `DoRefused` included, as a settled leaf failure. `_do_build_command` would then print a second line from `_clean_after_builder` (`:4239`, or `:4212` on the raise path) and re-raise the wrapper's error. Required observable outcome:
      - the caller gets `DoRefused`, not a `LeafError`;
      - `state.leaf_ran_and_failed(d / "build.error.log")` is False: attempt 1's flushed record stays unsettled, or there is none;
      - exactly ONE line names the entry, with no second line from `_clean_after_builder`;
      - the output directory is handled as on the other refusal paths (`_drop_output_dir(cfg, out, only_if_empty=True)`).
    - How the refusal gets past `:919` is Do's choice, and build-notes must state it. For example, `prompt_for` may record the failure and stop the wrapper without raising an `Exception` through it, and `_do_build_command` then turns that into the single refusal. Do may NOT change the wrapper's retry or settlement rule for its other callers.
  - (c) **Limits, fail-closed.** Some entries are held by fingerprint only and are never put back: a file over 1 MiB, anything past a 64 MiB total for the bundle, and an entry that is not a regular file or real directory at launch (a link, a FIFO).
    - **The 64 MiB total is counted in a fixed order, so the same bundle gives the same result on every host.** It never depends on `os.listdir` order. The order is:
      1. `brief.md`;
      2. the other top-level regular files, sorted by name;
      3. each audited directory, sorted by name, with its files in sorted relative-path order.
    - The first entry that would take the running total past 64 MiB is fingerprint-only, and so is every entry after it in that order. Over-1-MiB files never count toward the total.
    - So `brief.md` is always held unless it is over 1 MiB itself, and the other top-level inputs are held before any archive tree. A "past the 64 MiB total" cell can name exactly which entry is not put back.
    - **Directories.** After the order above has decided which files are fingerprint-only, any audited directory with even one fingerprint-only descendant becomes fingerprint-only as a whole. So does a directory holding a link, a FIFO or another non-regular entry at launch. It is never partly rebuilt: a partial tree would leave missing children the builder's version had, which the failed put-back rule below forbids.
    - If a fingerprint-only entry changed, it is named as changed and not put back, and Do refuses, as on the base. For a directory, the builder's version stays in place exactly as the builder left it, a symlink swap included.
    - **Unreadable at launch.** A pre-existing audited regular file that the driver cannot read before launch makes Do refuse before the builder starts: fake call count 0, bundle PLANNED, the path named.
    - **Failed put-back.** A put-back that fails (an `OSError`, a read-only bundle) names that entry as not put back, never as put back, and Do refuses. A put-back never leaves an entry *missing* that the builder left present: an interrupt between moving the current entry aside and moving the held copy in leaves the builder's version in place, named.
    - **Unlistable bundle.** If the bundle cannot be listed after the builder stops (or before a retry), the driver still puts back, by name, every entry it held. It refuses, and names any entry it could not recover. It never reports a bundle it could not list as clean.
    - **Memory only.** The launch-time bytes live only in driver memory. Nothing the builder can write is used to judge it.
    - **Windows.** Put-back works on supported Windows Python 3.11–3.12, where `os.fchmod` is absent: modes are kept by another route. Held bytes are read and hashed in binary mode, so a CRLF or Ctrl-Z byte reads back exactly.
  - (d) **What must not regress.** These pass unmodified: `test_check_resume.py`, `test_gate_logs.py`, `test_cycle_evidence.py`, `test_builder_sandbox.py`, `test_builder_retry.py` and `test_build_error_log.py`, all as they are on `origin/main` @ 0304352.
    - #976's `test_evidence_provenance.py` passes with exactly one cell changed: `test_a_survivor_changed_during_do_is_named_and_do_raises` (`:703`) now asserts that `tracker-comment.md` is put back and named once. The rubric-snapshot cells stay as they are.
    - Stub-mode Do and close-disposition (`_do_close`) are unchanged. So are #1029's git-metadata put-back (`_git_redirects`) and its line.
- **Falsifiability:** Base toolchain, offline. The gate is the gating C4 `engine/scripts/run-verify.sh`: it runs each changed `template/tests/*.py` with `unittest` from `template/` (`PYTHONPATH=src`), reverts only the production hunks and keeps the tests. Base resolution is `$PDCA_BASE` > `$PDCA_VERIFY_BASE` > brief base. There is no `Onto branch` and no dependency, so the base is `origin/main`, or the run's fold of it.
  - On `origin/main` @ 0304352, these red legs fail as assertion failures:
    - A fake that appends a finding to `plan-advisory-cleared.json` leaves the file changed after the refusal, and a clean re-run reaches BUILT with it still changed.
    - With the real wrapper (`patch="_invoke"`), attempt 1 rewrites `brief.md` and dies transiently, and attempt 2's spawn still sees the rewrite on disk.
    - The same with the put-back failing: attempt 2 is spawned (count 2), because the base has no retry check.
    - An unreadable pre-existing audited file does not stop the launch (call count 1).
    - A `sources/` swapped for a symlink stays a link.
  - **Root hosts and permission-based cells.** Root reads a mode-000 file and writes into a `0o555` directory, so any cell whose condition comes only from file permissions proves nothing under root.
    - **Prefer a condition root cannot bypass.** Make "unreadable at launch" and "put-back fails" happen through a wrapper around `os.open` / `os.replace` / `os.rename` that raises `PermissionError` / `OSError` for that one bundle path. Those names exist on the base, so this works in both legs.
    - **Cells that must use permissions skip under root.** That covers the read-only-bundle cell (`:635`, unmodified) and an unlistable bundle. They use the base's `if os.geteuid() == 0: self.skipTest(...)` guard (`test_evidence_provenance.py:436`, `:636`).
    - **A skipped cell is not evidence.** The C4 gate counts skipped cells in "Ran N" but reads the red leg at module level, from any failing cell. The binding red is carried by the root-independent legs above: the `plan-advisory-cleared.json` put-back, the real-wrapper retry on `brief.md`, and the `sources/` symlink.
    - **Report skips.** Build-notes and the Check reader must report the gate log's `skipped=N`. A permission leg that skipped on the gate host counts as unproven there, not green. The gate host here runs as uid 1000, so nothing should skip.
  - **Imports.** The new test imports only modules on the base (`driver`, `state`, `leaves`, `assemble`) and reaches any new symbol through `getattr`. A missing symbol is then a red assertion, not an `ImportError`; the gate reports an `ImportError` on the red leg as `unittest.loader._FailedTest` → exit 77 UNVERIFIABLE.
    - Likewise, the failing put-back is induced without patching a symbol the base lacks, because a `mock.patch` of a missing attribute errors instead of failing. Use, for example, a bundle-scoped wrapper around `os.replace`/`os.rename`, or `create=True`.
  - **Command mode only.** Stub mode returns before the driver's Do-time writes, so every cell drives command-mode `do_build`.
  - The changed #976 cell also goes red on revert, through its "put back" assertion. That is expected: both changed test files run in both legs.
- **Invariant to restore:** A bundle file counts as evidence only if the beat that owns it wrote it (ADR-0003 `docs/design/adr/0003-file-derived-bundle-state.md`; ADR-0006 `docs/design/adr/0006-red-green-is-the-blocking-evidence.md`; `state.EVIDENCE_OWNERS`, `state.py:228`, introduced by #976). For Do, that means: every entry another beat owns reads exactly as it did when Do began, after Do and at every point a later attempt or beat reads it. If it does not, Do says so plainly. This applies to every audited entry of the bundle being built, and at every point the builder's work is judged or re-prompted (end of Do and before each retry). It cannot be met by guarding one file or one reader.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Conflicts with:** 1030, 1031, 1032
- **Ordering note:** Human ruling 2026-12-04, this revision.
  - `Depends on: 1029` is dropped: #1029 merged to main (`0304352`, PR #1039), so main is the base. Nothing is taken from an unmerged bundle any more.
  - **Conflicts.** #1030 (claude), #1031 (codex) and #1032 (gemini) are PLANNED and unbuilt. All three rewrite `_do_build_command`'s launch block (`leaves.py:4067-4247` on 0304352) and the docs 04 "What this does not cover yet" block (`docs/04-do.md:565-598`) that this slice also rewrites. Re-checked against the merged #1029.
  - **Order.** #920 goes first, because its port is ready on main and #909 depends on it. **This brief does not enforce that order.** `Conflicts with` only keeps them in different waves, and either side could go first. Re-checked 2026-12-04: #1030's brief carries `Depends on: 1029`, **not** `920`. #1031 carries `Depends on: 1029, 1030` and #1032 `Depends on: 1029, 1031`. One `Depends on: 920` added to #1030's brief would order all three after #920 through that chain. It is not recorded, and adding it is the human's call, made in #1030's own bundle (this revision pass touches #920 only). Until then, drive #920 on its own before any of #1030–#1032. If one of them lands on main first, this brief's `leaves.py:4067-4247` / `docs/04-do.md:565-598` anchors are stale and #920 goes back to Plan; Do does not port across it.
  - **After this.** #909 (Depends on 919, 920) builds after this bundle, and so does #1038 (sibling bundles).
  - Open PRs #967, #975 and #983 touch `leaves.py` only in `_build_prompt`'s remark-round text (on a pre-#976 base), not the launch or audit path. No conflict.
- **Surfaces:** data
- **Difficulty:** medium (one production module, `leaves.py`, in the Do launch/compare path #976 already owns, plus the retry hook's interplay with the generic wrapper's settlement at `:919`; docs 04 and one #976 test cell; no `state`, `drive_claim`, `brief`, `assemble` or `driver` change)
- **Scope (one logical fix) / out of scope:** The defect to remove: a Do builder can leave a pre-existing, non-Do-owned entry of the bundle being built changed, at the end of Do and before a retry's prompt.
  - **Docs 04.** Rewrite §"Where the builder writes, and what holds Do back (issue #976)" (`docs/04-do.md:494`) to say what is put back, and what is only named (the limits in (c)). Specifically:
    - the bullet at `:544-547` ("named, not put back (#920)… put it right by hand");
    - the "What this does not cover yet" block (`:565`): the bullet at `:583-586` ("the unconfined cases go to #920") is repointed to #1038, and the bullet at `:596-598` is rewritten.
  - **Line wording.** The `_planted_line` wording (`leaves.py:2845`, the "not put back (#920)" text at `:2862`) changes to match.
  - **Out of scope:**
    - Any other bundle (#1038).
    - `drive_claim.py`.
    - `brief.test_files` or any Test-file parsing change. #976's `_mine` filter (`leaves.py:2645`) already stops a Plan- or driver-owned name, `./brief.md` included, from counting as Do-owned.
    - Quarantine directories, hold markers, record files, chmod-to-lock (ruled out at the #919 sign-off).
    - A new `assemble.py` reader; anything in `gates.py` (#909).
    - Confinement (#1030–#1032).
    - An automatic rebuild after tampering.
    - A hash list held outside driver memory.
    - Writes by the sizer leaf before Do (#918).
    - Files outside the bundle (`pdca.toml`, templates; #1030–#1032 / #710 item 3).
    - `build.error.log` / `build.memory.jsonl`: the wrapper writes them while the builder runs, and they are not audited (`_WRAPPER_WRITES`, `leaves.py:2607`).
    - #976's copy-in `_new_copy` opening without `O_BINARY` (a separate issue, not this put-back).
    - #1029's `_put_back` and `_git_redirects` (unchanged).

  **Residuals docs 04 names:**
  - a driver killed mid-Do after a rewrite;
  - a background process the builder left running that writes after the last check;
  - an entry over the limits in (c) is named once, at the Do that changed it, and a later re-run does not see it;
  - writes into other bundles by a builder that runs without a sandbox (#1038).
- **Cases:**
  - Clean builder → nothing put back, no line, BUILT. The driver-written `loop-telemetry.json` and `rubric-snapshot.md` stay as written.
  - Builder rewrites `brief.md` (its `Disposition hint`) or `loop-telemetry.json` (its last `family`) → put back, named, PLANNED. A clean re-run reaches BUILT, and `_resolved_builder_family` returns the real family.
  - Builder deletes `plan-advisory-plan-reviewer.md`, appends to `plan-advisory-cleared.json`, empties `deferred-findings.json`, or resets `auto-iterate.json` → each is put back. After a clean re-run and Check, the finding is in §6 and the budget has its pre-Do value.
  - Builder rewrites `notes.json`, or adds, changes or deletes a file under `sources/` → `notes.json` is put back with its launch mode, `sources/` is back to its launch tree (the added file removed), and both are named.
  - Builder deletes a file in `iteration-v1/`, edits one, or removes `iteration-v1/` entirely → the archive is back with every file, and it is named. A NEW `iteration-v*` keeps #976's take-out, unchanged.
  - Builder renames `sources` to `sources.real` and puts a symlink `sources → sources.real` (the same for `iteration-v1`) → `sources/` is a real directory again with every launch-time file. The line does not claim more than was done.
  - At launch, `sources/` cannot be fully held: it contains a file over 1 MiB, a file past the 64 MiB total, or a link/FIFO. The builder then rewrites a held child of it, or swaps the whole `sources/` for a symlink. Result:
    - `sources/` is named as changed and not put back;
    - the builder's version stays in place (the symlink stays a symlink), with no partial tree and no missing child;
    - Do refuses, PLANNED, nothing copied in.
    - The same holds for an `iteration-v*/` archive.
  - Builder rewrites `tracker-comment.md` (a survivor) → put back, named once (the updated #976 cell).
  - Builder rewrites `rubric-snapshot.md` → taken out, and the next Do makes it again. The #976 cells are unchanged; there is no byte restore.
  - Real wrapper (`patch="_invoke"`): attempt 1 rewrites `brief.md`, then raises a transient `LeafError`. Attempt 2 is spawned with `brief.md` reading its launch bytes, stages clean outputs and exits 0. Result:
    - `DoRefused`, PLANNED, nothing copied in;
    - one line naming `brief.md` as put back;
    - spawn count 2.
  - Real wrapper: attempt 1 plants `plan-advisory-cleared.json` (absent at launch) and a `plan-advisory-forged.md`, then dies transiently. Attempt 2 is spawned without them, and the end line names both as taken out.
  - Same as the `brief.md` retry, with the put-back made to fail (a monkeypatched `OSError`). Result:
    - spawn count 1, so attempt 2 is never spawned;
    - `DoRefused`, not `LeafError`;
    - `state.leaf_ran_and_failed` is False for `build.error.log`;
    - exactly one line, naming `brief.md` as not put back.
  - Builder raises, or `KeyboardInterrupt`, after a rewrite → put back, named, the original error re-raised.
  - `KeyboardInterrupt` lands inside a directory put-back, between moving `sources/` aside and moving the held tree in → `sources/` is never missing. It holds the builder's version and is named as not put back, and the interrupt is re-raised.
  - The bundle cannot be listed after the builder stops → every held entry is still put back by name (an accessible, replaceable `notes.json` included), Do refuses, and any entry not recovered is named. The same happens on the builder-raised path and on a halted retry.
  - `os.fchmod` removed (Windows Python 3.11–3.12 shape) → `notes.json` and the `sources/` tree are put back byte for byte with their launch modes.
  - A file under `sources/` named `'n' * 249 + '.json'` is rewritten → put back. The put-back temp name is short and unique per call, never derived from the target name.
  - A file over 1 MiB, or past the 64 MiB total, is rewritten → named as changed and not put back, PLANNED.
  - An audited entry that is a symlink at launch, and whose target changed → named, not put back (`test_a_linked_rubric_snapshot_whose_target_changed_refuses`, `:727`, unchanged).
  - An audited regular file unreadable at launch → Do refuses before launch, call count 0, path named. Induce it with a path-scoped `PermissionError` from a wrapped `os.open`, which also works under root. A mode-000 variant, if kept, skips under root.
  - Builder makes the bundle read-only (`chmod 0o555`; `test_an_unwritable_bundle_is_named_as_not_to_be_trusted`, `:635`, unmodified) → nothing is claimed as put back that was not.
  - A Do-owned test path left by a failed earlier Do → still #976's rule, unchanged.
  - Close-disposition, stub mode, #341 external-dependency halt, iterate-do, #369 interrupted-Check resume, #1029 git-metadata put-back → unchanged.
  - **Fail-closed for anything not listed:** if the driver cannot show that every audited entry present at launch reads as it did then (unchanged, or put back and re-checked), it copies nothing in, names each such entry as put back or not put back, and refuses.
- **Repro instruction:** In `template/` on `origin/main` @ 0304352, using `test_evidence_provenance.py`'s `_Fake` / `_Case._run` shape (`:96`, `:191`):
  1. Write `plan-advisory-plan-reviewer.md` with one finding.
  2. Fake builder: stage the outputs in `$PDCA_DO_OUTPUT` and append the finding's text to the bundle's `plan-advisory-cleared.json`.
  3. Run `driver.advance` from PLANNED. Expect `DoRefused`, with a line saying "not put back (#920)"; `plan-advisory-cleared.json` still holds the finding.
  4. Run again with a clean fake. Expect BUILT, with the file still forged, so the finding is missing from §6 at Check.
  5. Retry repro, with the real wrapper and only `leaves._invoke` faked, as in `test_evidence_provenance.py:749-764`: attempt 1 rewrites `brief.md` and raises a transient `LeafError`, and attempt 2's spawn sees the rewrite on disk.
- **External dependencies:** none
- **Test file:** `template/tests/test_do_input_hold.py` (new; also update the one named cell in `template/tests/test_evidence_provenance.py`)
- **Citations expected:** Do must cite `path:line` on `origin/main` @ 0304352 (or the run's fold of it) for every change. Every anchor in this brief was re-checked on 0304352 on 2026-12-04.
  - **Starting point (sign-off ruling, iteration-v5):** `results/issue_920/.scratch/patch-on-1029-fold.diff`, v5's port onto 71eeff3 + #1029. It touches `docs/04-do.md`, `leaves.py`, the new `test_do_input_hold.py` and the one `test_evidence_provenance.py` cell.
    - At this revision it **applies cleanly to `origin/main` @ 0304352**. Re-checked by Plan on 2026-12-04 with `git apply --cached --check` against a scratch index read from `origin/main`.
    - **It is optional, and it is the one exception to "Do reads ONLY this file".** Do MAY open it and adopt it. It is not a bundle input this slice protects: `.scratch` has no `state.EVIDENCE_OWNERS` entry, so it is not audited. Nothing in it counts as evidence. Only the legs Do re-proves on main count, never the v5 notes or v5's results.
    - **If it is missing at Do time, or does not apply to Do's base** (for example, a fold that differs from 0304352), that is **not** a blocker and not a reason to stop. Do builds from this brief alone. Build-notes say which path was taken: adopted, adopted with changes, or built fresh.
    - **Where it and this brief disagree, the brief wins.** That includes the whole-or-nothing directory rule in (c) and the root-independent failure conditions under Falsifiability.
    - Keep its put-back writer named `_put_back_file`, so it does not shadow #1029's `_put_back` (`leaves.py:3855`). Two `def _put_back` in one module merge with no textual conflict, and the later one silently wins for #1029's `_git_redirects` call.
    - Build-notes must say why #1029's `_put_back` does not fit this contract. It catches only `Exception`. It deletes the aside entry before `os.replace`, so an interrupt there leaves the path missing (the v4 `_swap_in` hazard). It restores neither modes nor a directory tree.
  - **Peers to mirror:**
    - #976's pre-launch listing `_bundle_listing` (`leaves.py:2763`), taken at `:4164` after the driver's own writes (`:4156`, `:4161`) in the pre-launch `try` (`:4151`). Hold the launch bytes at the same point, owned by `_do_build_command` (`:4067`).
    - `_audit_bundle` (`:2779`) and its callers `_bring_in` (`:3059`, including the read-back `_copy_in_left_unsafe` `:3031`) and `_clean_after_builder` (`:3138`). Put back wherever #976 compares against the listing, on the same `BaseException` paths: the `try` at `:4180` through `raise err` at `:4247`, i.e. the `except OSError` `:4197`, the `except BaseException` `:4208`, copy-in `:4224-4232`, and the failed-builder tail `:4239`.
    - `_scrub_planted` (`:2800`) for taking plants out before a retry.
    - `prompt_for` (`:4171`) for the retry hook; the wrapper's `try` / `except Exception` at `:900` / `:919`.
    - `_planted_line` (`:2845`) for the one line and its `json.dumps` escaping. #1029's `_git_redirects.fix` (`:3958-3962`) is the peer wording for "put back" / "could NOT be put back".
    - `_fingerprint` / `_content` (`:2730`, `:2708`; `O_NOFOLLOW`, `O_NONBLOCK`) for how an entry is read.
    - `_COPY_IN_PREFIX` / `_REMOVING_PREFIX` (`:2604-2605`) for the temp and aside name prefixes.
  - **Readers this protects:** `assemble.py:483-505`, `autoiterate.py:73`, `:82`, `driver.py:222`, `:247`, `:363`, `leaves.py:1485`, `:6329`, `sources.py:46`.
- **Prior-art check (triage cycles):** Searched by affected path, on `origin/main` @ 0304352:
  - `git -C ../pdca-harness log --oneline origin/main -i -E --grep "put back|restor|#920" -- template/src/pdca_harness/leaves.py docs/04-do.md template/tests/test_evidence_provenance.py` finds two relevant commits, and neither puts pre-existing bundle files back:
    - `fe3775c` (#976) names changed entries but does not restore them;
    - `9078dfe` (#1029) puts back only git metadata (`_git_redirects`).
    - The other hits predate #976 and are unrelated (worktree, check-leaf, sandbox).
  - Merged history on those paths since 2026-11-20: #976, #936, #950, #1029 and publish/sandbox fixes. None restores bundle inputs.
  - `gh pr list --state all --search "920 in:title,body"` → only #997 (#976, merged). `gh pr list --state closed --search "put back bundle"` → nothing relevant (#648 closed, a stack-run change, unrelated).
  - Open PRs touching `leaves.py` / `docs/04-do.md`: #967, #975, #983. They touch only `_build_prompt`'s remark-round hunk, so there is no overlap.
  - Earlier designs: `results/issue_908/iteration-v2..v3` (a byte-hold of everything); `results/issue_920/iteration-v1..v5` (see the re-plan header).
- **Supersedes:**
  - docs 04 on main: `docs/04-do.md:544-547` ("A file that was there and changed or went … is named, not put back (#920)… put it right by hand before then"); `:583-586` ("#977 closes this for a confined builder; the unconfined cases go to #920"); and `:596-598` ("A file the builder changed in place is named, not put back (#920) …"). These are rewritten in this patch: entries are put back, and the sibling cases are #1038's.
  - The tracker body of #920: its three-way design (quarantine / reset to UNPLANNED / hold marker) and its sibling scope. The design was already replaced at the 2026-11-25 re-plan, and the sibling half moved to #1038 at the 2026-12-04 re-plan (Eduard Ralph). Recorded in #1038's body, this brief, and the #920 tracker comment https://github.com/eduralph/pdca-harness/issues/920#issuecomment-7410045447. That comment's "builds on #1029" now reads as "builds on main, which has #1029".
- **Disposition hint:** likely-fix

Plan-review response (2026-12-04, revision pass on `plan-advisory-plan-reviewer.md`):
1. **Ordering.** The finding holds. The brief said #1030 carries `Depends on: 920`; it does not (it carries `1029`). The Ordering note now says the order is not enforced, explains that one `Depends on: 920` on #1030 would order #1030–#1032 through their existing chain, and leaves adding it to the human as **NEEDS-HUMAN**. Until then, drive #920 on its own first.
2. **Root hosts.** "Unreadable at launch" and "put-back fails" are now induced through path-scoped `os.open` / `os.replace` wrappers, which root cannot bypass. Cells that can only use permissions skip under root, using the base's `geteuid` guard. A skipped cell is not evidence: the binding red is carried by root-independent legs, and `skipped=N` must be reported.
3. **Partly holdable directory.** Fixed in (a), (c) and a new Case: a directory is held whole or not at all. If changed, it is named as changed and not put back, and the builder's version, a symlink included, stays in place. This matches v5's `_take_hold` ("held whole or not at all"), so the starting diff already behaves this way.
4. **Starting diff.** Its apply to main was re-checked by Plan. It is now marked optional and not evidence. A missing diff or a failed apply is explicitly not a blocker, and the brief wins over the diff.

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a
draft PR MAY happen during the cycle (useful for CI feedback). The PR MUST NOT be
marked ready before sign-off accepts.

## Iteration 6 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 3): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the final refusal survive a retry that removes an earlier attempt’s driver-owned `close-disposition` marker. The real retry wrapper removed the marker before the second spawn, then copied in the clean retry’s outputs and advanced to BUILT (`template/src/pdca_harness/state.py:247`, `template/src/pdca_harness/leaves.py:3110`, `template/src/pdca_harness/leaves.py:3463`).; T3 Runtime — Confirm native Windows 3.11–3.12 restoration before treating the platform criterion as verified. Linux exercised exact bytes and the missing-`fchmod` fallback. Full-suite reds were in publisher PATH comparison on the frozen host and the installed bubblewrap trust check locally (`template/tests/test_do_input_hold.py:529`, `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`).; T5 Judgment — Preserve the path to the builder’s directory on a failed restore. When both installation and rollback raised an I/O error, `sources/` disappeared and the refusal omitted the temporary name holding the intact tree, leaving the operator without a path to recover it (`template/src/pdca_harness/leaves.py:2924`, `template/src/pdca_harness/leaves.py:2930`).. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v6/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 7 — carry-forward (from the previous attempt)
- Sign-off rationale: Human ruling (sign-off, 2026-12-04): rebuild, resolving the open §6 issues. Not rejected on the patch's merits: v7 was never reviewed (Check halted on the confirmed windows-python-3.11 dependency; all gates N/A). Keep v7's design. - Windows (§6 items 1–2): produce native Windows Python 3.11/3.12 evidence for template/tests/test_do_input_hold.py, e.g. a windows-latest CI run on a draft branch (`cd template && set PYTHONPATH=src && py -3.11 -m unittest tests.test_do_input_hold`). Without it the same external-dependency halt repeats and Check never runs. - Root (§6 item 4): the permission-based cells (mode-000 unreadable-at-launch, read-only-bundle failed put-back) must skip under root like #976's (`test_evidence_provenance.py:436`, `:636`, `os.geteuid() == 0`). Better still, induce failed put-backs by wrapping `os.replace`/`os.rename` so they stay root-independent. build-notes must say which legs skip and why. - Partial directory (§6 item 5): implement and test brief §1(c) whole-or-nothing. A directory with any fingerprint-only descendant or a link/FIFO at launch is never partly rebuilt. If the builder swaps it for a symlink, the builder's version stays in place and is named "not put back". Add a cell for this. - Starting patch (§6 item 6): treat `.scratch/patch-on-1029-fold.diff` as optional only. Every leg must be re-proved on origin/main @ 0304352, and build-notes must say so explicitly. - Ordering / C1 (§6 items 3, 7): not Do's to fix. Do must not edit #1030–#1032. The human records `Depends on: 920` on #1030 (which orders #1031/#1032 through their existing chain) and does the prior-art check by affected path.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Human ruling (sign-off, 2026-12-04): rebuild, resolving the open §6 issues. Not rejected on the patch's merits: v7 was never reviewed (Check halted on the confirmed windows-python-3.11 dependency; all gates N/A). Keep v7's design.
  - Windows (§6 items 1–2): produce native Windows Python 3.11/3.12 evidence for template/tests/test_do_input_hold.py, e.g. a windows-latest CI run on a draft branch (`cd template && set PYTHONPATH=src && py -3.11 -m unittest tests.test_do_input_hold`). Without it the same external-dependency halt repeats and Check never runs.
  - Root (§6 item 4): the permission-based cells (mode-000 unreadable-at-launch, read-only-bundle failed put-back) must skip under root like #976's (`test_evidence_provenance.py:436`, `:636`, `os.geteuid() == 0`). Better still, induce failed put-backs by wrapping `os.replace`/`os.rename` so they stay root-independent. build-notes must say which legs skip and why.
  - Partial directory (§6 item 5): implement and test brief §1(c) whole-or-nothing. A directory with any fingerprint-only descendant or a link/FIFO at launch is never partly rebuilt. If the builder swaps it for a symlink, the builder's version stays in place and is named "not put back". Add a cell for this.
  - Starting patch (§6 item 6): treat `.scratch/patch-on-1029-fold.diff` as optional only. Every leg must be re-proved on origin/main @ 0304352, and build-notes must say so explicitly.
  - Ordering / C1 (§6 items 3, 7): not Do's to fix. Do must not edit #1030–#1032. The human records `Depends on: 920` on #1030 (which orders #1031/#1032 through their existing chain) and does the prior-art check by affected path.
- Full previous attempt preserved in `iteration-v7/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 8 — carry-forward (from the previous attempt)
- Sign-off rationale: Human ruling (sign-off, 2026-12-05): the Linux simulation of the Windows shape is ACCEPTED as the Windows evidence for this slice (os.fchmod removed, CRLF/Ctrl-Z bytes, Windows-runnable test module). Not rejected on the patch's merits: v8 was never reviewed (Check halted on the confirmed windows-python-3.11 dependency; all gates N/A). - Do NOT declare the `windows-python-3.11` external dependency (no NEEDS-HUMAN external-dependency marker, no [[doctor.checks]] row for it) — it cannot be satisfied on this host and only blocks the review. Note native Windows as unverified-by-design in build-notes instead. - Keep v8's design and evidence (root-independent wrapped os.replace/os.rename cells, root skips, whole-or-nothing directory cell, .scratch diff unused); rebuild so the full Check band (reviewer + adversary + gates) runs. - Ordering is settled: #1030 carries `Depends on: 1029, 920` (orders #1031/#1032 through their chain). Not Do's to touch.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Human ruling (sign-off, 2026-12-05): the Linux simulation of the Windows shape is ACCEPTED as the Windows evidence for this slice (os.fchmod removed, CRLF/Ctrl-Z bytes, Windows-runnable test module). Not rejected on the patch's merits: v8 was never reviewed (Check halted on the confirmed windows-python-3.11 dependency; all gates N/A).
  - Do NOT declare the `windows-python-3.11` external dependency (no NEEDS-HUMAN external-dependency marker, no [[doctor.checks]] row for it) — it cannot be satisfied on this host and only blocks the review. Note native Windows as unverified-by-design in build-notes instead.
  - Keep v8's design and evidence (root-independent wrapped os.replace/os.rename cells, root skips, whole-or-nothing directory cell, .scratch diff unused); rebuild so the full Check band (reviewer + adversary + gates) runs.
  - Ordering is settled: #1030 carries `Depends on: 1029, 920` (orders #1031/#1032 through their chain). Not Do's to touch.
- Full previous attempt preserved in `iteration-v8/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 9 — carry-forward (from the previous attempt)
- Sign-off rationale: Human ruling (sign-off, 2026-12-05): rebuild for the two open implementation findings. Not rejected on the patch's merits — keep v9's design. Size backstop does not apply (production code ~48 KB, under the 150K bar): do NOT split. - C5: keep only Test-file paths that Do owns, after normalising them (`./brief.md`, `.//notes.json` must never exempt a Plan/driver/Check-owned file from the hold). Detect and restore a change to file permissions alone (e.g. `notes.json` 0600 → 0644 with identical bytes). Add a regression cell for each. - T5: on the retry path (real retry wrapper, I/O errors in both the restore and its rollback), the refusal must name the `.pdca-removing-*` path that still holds the intact `sources/` tree. Add that cell alongside the existing single-attempt one. - Settled, do not reopen: #1030–#1032 ordering, root skips, whole-or-nothing directories, the .scratch diff (unused), T3 (the publisher PATH test is a pre-existing failure, filed separately in §10), the size-limit fingerprint-only fitness boundary.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Human ruling (sign-off, 2026-12-05): rebuild for the two open implementation findings. Not rejected on the patch's merits — keep v9's design. Size backstop does not apply (production code ~48 KB, under the 150K bar): do NOT split.
  - C5: keep only Test-file paths that Do owns, after normalising them (`./brief.md`, `.//notes.json` must never exempt a Plan/driver/Check-owned file from the hold). Detect and restore a change to file permissions alone (e.g. `notes.json` 0600 → 0644 with identical bytes). Add a regression cell for each.
  - T5: on the retry path (real retry wrapper, I/O errors in both the restore and its rollback), the refusal must name the `.pdca-removing-*` path that still holds the intact `sources/` tree. Add that cell alongside the existing single-attempt one.
  - Settled, do not reopen: #1030–#1032 ordering, root skips, whole-or-nothing directories, the .scratch diff (unused), T3 (the publisher PATH test is a pre-existing failure, filed separately in §10), the size-limit fingerprint-only fitness boundary.
- Failing gate: T3 runtime: render/update-compat + offline driver suites (advisory) — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- Full previous attempt preserved in `iteration-v9/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
