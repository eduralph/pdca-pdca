# Build notes — issue 920 / do-exit-restores-pre-existing-bundle-inputs

Withheld from the reviewer; for the human at sign-off.

## 0. Read first — the base is not the one the brief requires

The brief requires the wave fold that holds **#1029's accepted result** (`Depends on: 1029`;
Ordering note: "Do never builds on an unaccepted #1029"). This Do was started anyway, in the lane
worktree `pdca-harness.pdca-wt-l1` at **71eeff3** (`pdca-integrate: issue_917`). That is the bundle's
recorded `stack-base` (`pdca-integration/main-rb17cae9d7f76`), a #950/#932/#917 fold **without
#1029**. At build time `pdca-pdca status` read `issue_1029 PLANNED [oversized]`, and
`issue_920 [blocked-by: 1029]`.

I built on the tree I was given and used only the two things the brief says survive a change in
#1029's shape:
- the hold is taken where #976's pre-launch listing is taken;
- the put-back primitive is my own, with #1029's stated contract (§3).

Nothing else depends on #1029. Everything below was proven on 71eeff3. It has **not** been
proven on the fold the success criterion names. `test_builder_sandbox.py`, which criterion (d)
takes "as the fold base has it", does not exist on 71eeff3, so (d) could not be checked in full.
#1029 rewrites the same `_do_build_command` launch block, so expect textual conflicts there
(71eeff3 `leaves.py:3265-3341`).

NEEDS-HUMAN external dependency: #1029 accepted fold (PDCA_VERIFY_BASE) — #920 depends on #1029, which is still PLANNED, so its fold does not exist. This patch was built and proven red→green only on 71eeff3 (the bundle's stack-base, no #1029), not on the base the success criterion names. Criterion (d)'s test_builder_sandbox.py is absent here and was not run. Decide at sign-off: hold this bundle and re-run Do on the #1029 fold with PDCA_VERIFY_BASE set (the brief's ordering), or accept it ahead of #1029 knowingly. If #1029 is discontinued or split, the brief says #920 goes back to Plan.

```toml
[[doctor.checks]]
id    = "issue_1029-accepted"   # the token Plan should have put in #920's `External dependencies`
cmd   = "./scripts/pdca status 2>/dev/null | awk '$2 == \"issue_1029\" { s = $1 } END { exit !(s == \"COMPLETE\" || s == \"RESOLVED\") }'"
hint  = "#920 builds only on a fold holding #1029's ACCEPTED result (brief: Depends on 1029). Finish #1029 (sign-off --accept, then fold it), point PDCA_VERIFY_BASE at that fold and re-run #920's Do; if #1029 ends DISCONTINUED or is split, send #920 back to Plan."
level = "MISSING"
```

(The row parses with `tomllib`. Its `cmd` exits 1 today. The same awk against `issue_920` (BUILT)
exits 0, so the parsing works.)

## 1. What changed — citations are `path:line` on 71eeff3 (base) → patched tree

The only production module is `template/src/pdca_harness/leaves.py`. No change to `state`,
`drive_claim`, `brief`, `assemble`, `gates`, or the retry wrapper `_invoke_leaf_resilient`
(`leaves.py:837`). Numstat: leaves.py +378/−57, docs/04-do.md +45/−24, test_evidence_provenance.py
+5/−2, plus the new test.

- **Constants**, base `:2595-2597` → `:2596-2605`:
  - `_PUT_BACK_PREFIX = ".pdca-put-back-"`. It is unowned and unaudited, like #976's two prefixes:
    `state.evidence_owners(".pdca-put-back-…")` is `[]` and `_audited` is False (checked).
  - `_HOLD_FILE_MAX = 1 MiB`, `_HOLD_TOTAL_MAX = 64 MiB`.
- **`_RetryHalt(BaseException)`**, inserted after `DoRefused` (base `:2604-2611`) → `:2622`. This is
  how the retry refusal gets past the wrapper's `:919`; see §2.
- **`_Audit.changed` comment and `_audit_bundle` docstring**, base `:2767` / `:2776-2778` →
  `:2787` / `:2796-2799`. Changed entries are now put back. Wording only.
- **`_scrub_planted`**, base `:2811-2819` → `:2832`. The delete-aside block moved into
  `_delete_aside` (`:2866`) so the put-back can share it. Two substitutions, same behaviour:
  - `stat.S_ISDIR(_lmode(aside))` for `is_dir() and not is_symlink()`. `_lmode` (unchanged,
    patched `:2836`) returns 0 and never raises.
  - `aside.parent.name` for `d.name` in the "could not delete … by hand" line; for an aside in the
    bundle they are the same name.
- **New block after `_odd_past_plan`** (base `:2836`) → `:2850-3113`:
  - `_is_snapshot` `:2861`.
  - `_swap_in` `:2879`. `os.replace` over a file or link. A directory goes aside to
    `.pdca-removing-<hex>` first, is moved back if the rename fails, and is deleted once the new one
    is in.
  - `_put_back` `:2899` and `_put_back_tree` `:2924`; see §3.
  - `_entry_nodes` `:2956`. A stack walk, not recursion, as `_fingerprint` (base `:2722`) does.
  - `_read_held` `:2981`. One fd, `O_NOFOLLOW | O_NONBLOCK`, `fstat` must be S_ISREG, capped at
    1 MiB. Same discipline as `_content` (base `:2700`).
  - `_Hold` `:3001`, with `settle` `:3013` and `before_retry` `:3027`.
  - `_put_back_entry` `:3041`, `_take_hold` `:3047`, `_put_back_said` `:3095`.
- **`_planted_line`**, base `:2837-2873` → `:3115-3151`:
  - It takes `restored, lost` instead of `changed`.
  - The base clause "is not put back (#920) … builds on them as they are" (base `:2852-2856`) is
    now `_put_back_said`:
    - put back: "… was put back as it was then";
    - not put back: "… could NOT be put back: put those right by hand now — the next Do, which a
      `pdca flow` run can start by itself …" (the old warning, now true only for these);
    - a rubric snapshot that went: "… the next Do makes it again".
  - Next step (base `:2872` → `:3148-3151`):
    - not put back → "a re-run is not refused for them." (unchanged);
    - only put back → "a plain re-run builds on the bundle as it was before this Do."
  - Every name still goes through `json.dumps`.
- **`_bring_in`**, base `:3051` → `:3329`. It takes `hold`.
  - The audit-failed path (base `:3070` → `:3352`) appends the put-back clauses already earned.
  - After `_scrub_planted` it calls `hold.settle(d, before, audit.changed)` (base `:3075` → `:3358`).
  - The refusal condition uses `hold.restored or hold.lost` instead of `audit.changed` (base
    `:3085` → `:3368`), so an earlier attempt's change refuses the Do even when the last attempt
    was clean.
  - On the read-back-unsafe path, `again.changed` is settled too and named (base `:3103-3109` →
    `:3386-3394`).
- **`_clean_after_builder`**, base `:3124-3143` → `:3409-3438`. It now prints the line from the new
  `_after_builder_line` (`:3423`). That function does the same audit/fallback/scrub as the base,
  plus `hold.settle`, and returns the line or `None`. The split lets the retry-halt path get the
  line without printing it.
- **`_do_build_command`**, base `:3193`:
  - `hold = _take_hold(d, before, owned)` right after `before = _bundle_listing(d, owned)` (base
    `:3273` → `:3570-3573`). It is inside the existing `try/except BaseException`, which drops the
    output dir, so an unreadable-at-launch refusal starts nothing.
  - `prompt_for` (base `:3279` → `:3579-3582`): `if attempt > 1 and not hold.before_retry(...):
    raise _RetryHalt(attempt)`. This runs before `spent = attempt`, so a halted attempt is not
    counted as spawned.
  - New `except _RetryHalt` before `except OSError` (base `:3298` → `:3600-3616`).
  - Every `_clean_after_builder` and `_bring_in` call passes `hold` (base `:3304`, `:3313-3314`,
    `:3319`, `:3324-3325`, `:3333` → `:3623`, `:3632-3633`, `:3638`, `:3643-3645`, `:3654`).
  - The retry comment gains two sentences (base `:3265` → `:3560-3562`).
- **`docs/04-do.md`** §"Where the builder writes, and what holds Do back (issue #976)" (base
  `:333`):
  - The hold intro (`:377` → `:377-379`).
  - The changed-or-went bullet now says "put back … (#920)", replacing base `:384-387` →
    `:385-391`.
  - A new retry paragraph and a new "**What is named but not put back.**" paragraph with the
    limits (`:397-411`).
  - The clean-up sentence (`:401` → `:421`).
  - "What this does not cover yet": the sibling residual is now "#1038's" (base `:412-413` →
    `:430-433`), plus the residuals the brief lists (driver killed, a late process writing, past
    the limits, unwritable) at `:434-446`, replacing base `:423-425`.
- **`template/tests/test_evidence_provenance.py`**: exactly one cell,
  `test_a_survivor_changed_during_do_is_named_and_do_raises` (base `:703-711`). Its "a `pdca flow`
  run can start by itself" assertion (base `:710-711`) now checks that `tracker-comment.md` reads
  its launch text, that the one line says "was put back", and that it does not say "not put back".
  No other cell changed; the rubric-snapshot cells (base `:713`, `:727`, `:749`) are untouched.

## 2. How the retry refusal gets past `:919` (required by the brief)

- In the real wrapper, `prompt(attempt)` runs inside the `try` at `leaves.py:901`. `except
  Exception` is at `:919`. Settlement (`state.settled_record`) happens only after the loop, at
  `:946`; attempt 1's record was already flushed **unsettled** at `:934`.
- `prompt_for` raises `_RetryHalt`, a **`BaseException`**. It passes `:919`, leaves the loop, and
  skips the settlement. No wrapper line changed, so other callers' retry and settlement rules are
  untouched.
- `_do_build_command` catches `_RetryHalt` first (`:3600`). There it:
  1. runs the one clean-up via `_after_builder_line` (audit, scrub, `settle` again — so a
     put-back that fails twice is named "could NOT be put back");
  2. calls `_drop_output_dir(cfg, out, only_if_empty=True)`;
  3. raises **one** `DoRefused` via `_refuse`, `from None`.
- `_clean_after_builder` is not called on this path, so there is no second line. The result:
  `DoRefused` and not `LeafError`; `state.leaf_ran_and_failed(d/"build.error.log")` is False;
  spawn count N−1.
- If the bundle can't be read at all, the line falls back to "…could not be read before attempt
  N…; that attempt was not started and nothing was copied in."
- Mutation M5 (§6) shows the cell binds this: making `_RetryHalt` an `Exception` turns it red.

## 3. `_put_back`: I wrote my own; #1029's is not on this base

71eeff3 has no `leaves._put_back`. As the brief allows, I wrote one with #1029's stated contract.
`_put_back(p, want, mode=None)` (`:2899`):
- a short temp name, random per call and never derived from `p` (`.pdca-put-back-` + 12 hex);
- `open(…, "xb")`, which follows no link and reuses no entry;
- then `os.replace`, via `_swap_in`;
- True once in place; it never raises an `Exception` — a failure returns False and the entry is
  named "not put back".

Two differences from the stated contract:
- **`mode=`** (optional) re-applies the file's own launch permission bits to the temp with
  `os.fchmod`, before the rename. Without it, a 0o600 `notes.json` comes back 0o664 under umask
  002, so a put-back would widen a private file. This is not the "chmod" #919 ruled out (making the
  bundle or its inputs read-only as a guard). Nothing here changes the bundle's permissions or
  guards with them.
- **`KeyboardInterrupt`/`SystemExit` are re-raised** after the temp is removed. A Ctrl-C during a
  put-back must still stop the driver. Swallowing it would hide the operator's interrupt.

If #1029's accepted `_put_back` survives the fold, the re-run Do should reuse it. The only thing
to add is `mode`, or a follow-up `fchmod`.

`_put_back_tree` (`:2924`) is the directory version:
- it builds the whole held tree under a temp name beside the entry (dirs `0o700` while building,
  files `xb` + `fchmod`, dir modes applied innermost first);
- it swaps the tree in, moving the old entry aside — a directory, a link, or a file the builder
  left;
- so nothing is ever written through what the builder left;
- on failure it deletes its own temp and returns False.

**A put-back counts only once re-checked.** `_Hold.settle` (`:3013`) counts an entry put back only
if `_put_back_entry(...)` returned True **and** `_fingerprint(d/name) == before[name]`, the
in-memory launch listing. Anything else is `lost` and named "not put back". Mutation M1 (§6) shows
the cells bind this.

## 4. Interpretation choices (each one fails closed)

1. **A whole entry is held, or none of it.** A regular file ≤ 1 MiB is held. So is a real directory
   containing only real directories and such files. Anything else is fingerprint-only, counts
   nothing, and is named "not put back" when it changed. That covers a link, a FIFO, a file > 1 MiB,
   and a directory holding any of these. A directory has to be "put back with its full tree"
   (criterion (a)), and the audit names only top-level entries (`_audit_bundle`, base `:2771`), so
   a partly held directory could not be put back whole or named truthfully.
2. **The fixed order for the 64 MiB cap** (`_take_hold` `:3047`) is `brief.md`, then the other
   top-level regular files sorted by name, then the directories sorted by name. Each directory is
   counted as one sum, so the order of files within it cannot change the result. `_entry_nodes`
   still walks them in sorted order.
   - The entry that would take the total past 64 MiB, and every entry after it, are
     fingerprint-only (`full` latches).
   - Over-1-MiB files never count.
   - The order never depends on `os.listdir`: the 64 MiB cell runs both a normal and a reversed
     `listdir` and holds the same entries.
3. **Unreadable at launch** means any node `_fingerprint` marked `?` in the launch listing — a file
   it could not open, or a directory it could not list, at any depth inside an audited entry. A
   file that could not be read into the hold counts too. Do refuses before the builder starts and
   names each path (e.g. `"sources/issue.json"`). The brief names "regular file". An unlistable
   directory has the same problem (a change could be neither seen nor put back), and
   `_fingerprint` marks both alike.
   - This includes a `rubric-snapshot.md` the driver itself made unreadable. It is an audited
     regular file, so the rule applies.
4. **`rubric-snapshot.md` is never held or byte-restored.** This is human ruling 3. A changed one
   stays #976's plant and is taken out. One that went is named "went while it ran; the next Do
   makes it again".
   - `before_retry` skips the snapshot, because each retry is sent the rubric text read before
     attempt 1 (base comment `:3263-3265`). The end of Do still handles it as #976 does.
   - All four #976 snapshot cells pass unmodified.
5. **Carry.** `_Hold.restored` and `_Hold.lost` hold every entry any attempt changed, until the end
   of Do. `settle` moves an entry between the two lists if a later check changes the outcome. "Clean"
   therefore means no attempt changed anything.
6. **Pre-launch refusal placement.** `_take_hold` refuses right after `_bundle_listing`. That comes
   after `_record_loop_attempt` (base `:3207` → `:3502`) and the rubric snapshot, because the
   brief puts the hold at the listing, after the driver's own writes.
   - #976's own pre-launch check, `_hold_before_do` (base `:2621`, refusals `:2628`/`:2631`), runs
     earlier, in `do_build` (`:2535`), before the ledger. So an unreadable-at-launch refusal
     leaves one attempt recorded in `loop-telemetry.json`.
   - The other pre-launch failures inside `_do_build_command` do the same today: `worktree.ensure`
     raising (#235), the rubric load, and an unlistable bundle in `_bundle_listing`.
   - Avoiding it would need a second, earlier walk in `_hold_before_do` (about 10 lines). This one
     would still be needed, because the snapshot is written in between. Flagged here, not done.

## 5. Alternatives rejected, with costs

- **`DoRefused` raised from `prompt_for`.** This needs zero extra lines but is wrong.
  `except Exception` at `:919` records it and settles the log (`leaf_ran_and_failed` → True). The
  wrapper then returns it as `err`, `_do_build_command` prints a second line from
  `_clean_after_builder` (base `:3333`), and `raise err` (base `:3341`) sends it on as the leaf's
  failure. That breaks every observable outcome (b) requires.
- **A hook or new parameter in `_invoke_leaf_resilient`** (a `pre_attempt` callback, or letting a
  marker exception skip settlement). It costs about 8–12 lines in the wrapper and a new keyword
  threaded through both of its call sites (`:1055`, the shared path the reviewer and both
  advisories take, and Do's `:3290`). It also changes the wrapper the brief forbids touching for
  other callers. `_RetryHalt` costs 12 lines plus a 17-line handler, and the wrapper is unchanged.
- **Putting a directory back file by file, in place** (rewrite each launch file, delete added ones,
  `mkdir` missing dirs). With `sources → sources.real` left by the builder, the writes go **through
  the link** into `sources.real` — the v2 regression. Doing it safely needs an `openat`/`O_NOFOLLOW`
  dir-fd walk that checks each level, about 60 lines. Building a fresh tree beside it and swapping
  costs about 30 lines (`_put_back_tree`) plus 17 (`_swap_in`), and cannot write through anything.
- **Per-file holding inside directories under the 64 MiB cap** (hold part of a directory). The
  audit, the line and the re-check all work on top-level entries. A partial hold would need
  per-sub-path comparison and naming (a second `_audit_bundle`-like walker and a per-path clause
  builder, about 40+ lines), and still could not put the directory back whole. Whole-entry is the
  smallest change that keeps "put back, or say plainly that it is not".
- **Checking the held bytes against the listing hash at hold time** (hash each held file again,
  about 6 lines, plus a second SHA-256 pass over up to 64 MiB). This is redundant. A put-back is
  claimed only after `_fingerprint` equals the in-memory listing (§3). A mismatch between listing
  and hold can only make the claim fail, and fail closed.
- **Ruled out by the brief:**
  - keeping the hold anywhere but driver memory (no hash list or copy on disk);
  - byte-restoring the snapshot;
  - quarantine dirs, markers, record files, chmod guards;
  - anything touching another bundle (#1038) or `drive_claim.py`.

## 6. Evidence

**C4 (gating), run with the project's own script:**
`cd pdca-pdca && PDCA_BUNDLE=…/results/issue_920 PDCA_WORKTREE=…/pdca-harness.pdca-wt-l1 timeout 1500
./engine/scripts/run-verify.sh` on the final patch →
`PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- Green: `test_do_input_hold` ran 19, OK; `test_evidence_provenance` ran 48, OK.
- Red, with the production hunks reverted and the tests kept:
  - `test_do_input_hold`: FAILED (failures=21, **errors=0**). Every red is an AssertionError, never
    an ImportError.
  - `test_evidence_provenance`: FAILED (failures=1). That is only the updated #976 cell, which the
    brief expects.
- Red on the base, by the brief's falsifiability legs:
  - forged clearing still forged, and the finding not in §6 after a re-run;
  - attempt 2 spawned on attempt 1's rewrite;
  - failing put-back → attempt 2 spawned (count 2);
  - unreadable file → builder started ("DoRefused not raised");
  - `sources` still a link.
  - Also red: the brief/notes/sources/archive/ledger/family/long-name/limit cells, and all three
    fail/raise/^C subTests.

**Cells that pass on the base, by design.** These guard against over-claiming, which the base
cannot do (it never puts back):
- clean builder;
- link target changed, never written through;
- failed put-back, single attempt;
- read-only bundle.

Mutations M1, M2, M9 and M10 below show they bind. M1 turns the failed-put-back and read-only
cells red, M2 the link cell, and M9/M10 the clean-builder cell.

**Mutation checks.** Each mutation was a temporary edit to `leaves.py`, run with
`PYTHONPATH=src python -m unittest tests.test_do_input_hold` under `timeout`. The file was restored
and verified byte-identical afterwards.

| # | Mutation | Red |
|---|---|---|
| M1 | `settle` claims "put back" without putting back or re-checking | 21 failures, 16 of 19 cells |
| M2 | hold and put back through links (`os.stat`, no `O_NOFOLLOW`, in-place `write_bytes`) | link-never-written-through, read-only bundle, both failed-put-back cells |
| M3 | no 64 MiB cap | 64 MiB cell, both listing orders |
| M4 | listing order instead of the fixed order | 64 MiB cell, one listing order |
| M5 | `_RetryHalt` an `Exception` (caught at `:919`) | failed-put-back-before-retry cell |
| M6 | no carry: refuse only on this attempt's `audit.changed` | attempt-two cell (a clean attempt 2 would build) |
| M7 | no unreadable-at-launch refusal | unreadable cell, both paths |
| M8 | no pre-retry put-back | both retry cells |
| M9 | refuse whenever anything is held (no change needed) | clean-builder cell, plus the 5 cells that re-run to BUILT (6 errors: an unexpected `DoRefused`) |
| M10 | put back every held entry after the builder, changed or not | clean-builder, link and limit cells among 9 (5 failures, 5 errors) |

**Criterion (d) and the rest of the suites:**
- `test_check_resume`, `test_gate_logs`, `test_cycle_evidence` are unmodified (`git diff --quiet`)
  and pass. Run together with both bundle modules: 104 tests OK.
- `test_builder_sandbox.py` is absent on 71eeff3 (§0).
- **T3** (`run-suite.sh`, under `timeout`): driver suite ran 3330 with 1 failure. Root suite ran
  52 with 1 failure, `test_render_and_run.test_render_then_slice`, which runs that same rendered
  driver suite.
  - The failing cell is
    `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
    (family=claude, interactive=True): `AssertionError: Lists differ: ['PATH'] != []`.
  - It fails **identically with base 71eeff3's `leaves.py`**, so it is a host-environment failure
    already on the base and not part of this patch.
  - The 3330 tests include the new module, so the target's `render-check` CI runs it.
- **T2** (`run-docs-check.sh`): docs lint clean, site render and link audit clean. That covers the
  docs 04 edit. `host_ci` runs the same two checkers.
- **C5** (`run-prod-path.py`): "1 added driver-suite test(s) import the production package
  'pdca_harness'".
- **Commit hooks.** The target's `.pre-commit-config.yaml` has two hooks:
  - forbid-machine-local-files: no touched path matches;
  - gitleaks: I ran the hook's own staged-blob logic
    (`gitleaks stdin --no-banner --redact --ignore-gitleaks-allow`) on each changed file and on
    `patch.diff`, all rc=0. The local binary is gitleaks 8.21.2; the hook pins v8.30.1.
  - No formatter or linter is configured in the target. `git diff --check` is clean. Added lines are
    at most 98 columns in `leaves.py` and 99 in the test; the base files have lines of 101–110.

## 7. Refute-own-test (forced)

- **(a) Genuine red? Yes.**
  - With the fix reverted (C4's red leg, production hunks only, tests kept) the new module fails
    21 assertions with 0 errors, and the updated #976 cell fails.
  - Each of the 10 production mutations in §6 turns at least one cell red. Between them they
    cover all four guard cells that pass on the base.
  - The fail/raise/^C cell now resets `brief.md` per subTest. Before that, on the base, subTest 1's
    unrestored forged `Disposition hint: duplicate` made subTests 2 and 3 take the close path and
    fail as "RuntimeError not raised". Now each subTest fails on its own put-back assertion.
- **(b) Production path? Yes.**
  - Every cell drives `driver.advance(d, cfg)` from PLANNED, with a command-mode builder in a real
    lane worktree (`worktree.ensure` on a local git origin). The real code runs:
    `_do_build_command`, `_take_hold`, `prompt_for`, `_bring_in`, `_clean_after_builder`, Check
    and `signoff.open_needs_human`.
  - Single-attempt cells fake only `leaves._invoke_leaf_resilient`. Both retry cells run the
    **real** wrapper and fake only `leaves._invoke`, mirroring
    `test_a_snapshot_deleted_by_attempt_one_is_not_recreated_by_attempt_two` (71eeff3 `:749-764`,
    the same lines as on cb3131b). `time.sleep` is mocked for speed only.
  - The test uses no new production symbol. It reaches `DoRefused` and `LEAF_COMPLETE_TRAILER`
    through `getattr`.
  - It imports `assemble, autoiterate, driver, leaves, signoff, state, config`, all present on
    71eeff3 (the red leg had no ImportError). `autoiterate` and `signoff` go beyond the brief's
    example list, to read the ledgers and §6 through production readers.
- **(c) Does the fixture include the fault? Yes.** The fake builder really tampers with the real
  bundle:
  - rewrites `brief.md` with a forged close hint;
  - appends the finding to `plan-advisory-cleared.json`;
  - deletes the advisory and resets the ledgers;
  - forges `loop-telemetry.json`'s family;
  - rewrites, deletes and adds under `sources/` and `iteration-v1/`, and removes the whole archive;
  - renames `sources` and `iteration-v1` and leaves symlinks in their place;
  - chmods the bundle 0o555 and a file 0o000;
  - makes a real FIFO inside `sources/`, and 65 sparse 1 MiB files past the cap.

  The failing put-back is a real `OSError` from `os.replace`, scoped by `realpath` to the bundle's
  `brief.md` (patched on `leaves.os`, which exists on the base, so the base fails on an assertion,
  not a patch error). Retry attempt 1 raises the real transient
  `LeafError(1, ["builder"], output="", produced=False)`. Two cells skip only when run as root
  (mode 0 / 0o555 mean nothing to root); they ran here as a normal user. The FIFO cell skips only
  without `os.mkfifo`.

## 8. Residuals and notes for sign-off

- **The base (§0).** This is the open NEEDS-HUMAN item.
- **Residuals named in docs 04:**
  - a driver killed mid-Do (nothing put back);
  - a process the builder left running that writes after the last check;
  - an entry past the limits, named once at the Do that changed it, which a later re-run does not
    see;
  - other bundles (#1038).
- **The directory swap has a brief gap.** Between moving the old entry aside and renaming the
  rebuilt tree in, the entry is absent for one rename. It runs only after the builder stopped or
  before a retry is spawned, when no beat is reading the bundle. A process the builder left
  running is the residual above.
- **Platforms without `os.fchmod`** (Windows before 3.13): the put-back fails closed ("not put
  back"); it never crashes.
- **Process slip.** An earlier C4 run of mine wrote its output to `/tmp/claude-1000/c4-run-920.log`
  (21 667 bytes), outside the roots I may write. I did not delete it, per the no-cleanup rule.
  Please remove it. Every later run piped its output and wrote no file.
- **Bundle housekeeping.** Both named test files are copied into the bundle at
  `template/tests/test_do_input_hold.py` and `template/tests/test_evidence_provenance.py`, identical
  to the worktree (`cmp`). The empty `.scratch/` in the bundle is from an earlier iteration (Dec 3),
  not this run. No branch was pushed and no PR opened.
