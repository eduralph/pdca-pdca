# Build notes — #920 do-exit-restores-pre-existing-bundle-inputs (iteration 8)

Target `eduralph/pdca-harness @ main`; base `origin/main` @ `0304352` (`03043522f2e1`). Every
edit was made in `$PDCA_WORKTREE` (`pdca-harness.pdca-wt-l0`, detached at 0304352).
`patch.diff` = `git diff --cached` there (4 files staged). Line refs: **`base:N`** = `leaves.py`
on 0304352, **`new:N`** = `leaves.py` with the patch applied, unless another file is named.

Files: `template/src/pdca_harness/leaves.py` (+525/−75), `docs/04-do.md` (+69/−25), the new
`template/tests/test_do_input_hold.py` (35 cells), and the one named cell of
`template/tests/test_evidence_provenance.py` (`:703`, +5/−2). A copy of both test files is in
the bundle at the brief's path, `template/tests/`. Nothing changes in `state`, `drive_claim`,
`brief`, `assemble`, `driver` or `gates`, in the wrapper `_invoke_leaf_resilient` (base:837),
or in #1029's `_put_back` / `_git_redirects` (base:3855 / :3912).

## Path taken: v7's patch adopted, with changes

The Iteration 7 ruling says "Keep v7's design", so I started from `iteration-v7/patch.diff`. It
applied cleanly to 0304352. v7 was itself the optional `.scratch/patch-on-1029-fold.diff` (v5's
port) adopted with changes. **I did not open or re-apply `.scratch/patch-on-1029-fold.diff` in
this Do.** Nothing from v5, v6 or v7's notes or results counts as evidence here: **every leg
below was re-run in this Do, on `origin/main` @ 0304352**, through the instance's own gate
scripts.

To keep v7's design I read `iteration-v7/` (`patch.diff`, `build-notes.md`, `SUMMARY.md`,
`session-carry-forward`, `dependency-adjudication.json`, `check-gates.md`, `check-review.md`,
and its test file). The carry-forward names v7's §6 items by number, and those are in its
`SUMMARY.md`. I did not open anything in `iteration-v1`–`v6`.

v7's design, unchanged:
- the launch bytes are held in driver memory, right after #976's listing (`_take_hold`,
  new:3155, called at new:4581);
- a put-back builds a temp beside the entry, then renames it in (`_swap_in`, new:2914);
- a directory is held whole or not at all;
- the retry hook is in `prompt_for` (new:4588);
- `_RetryHalt(BaseException)` (new:2630) gets the driver's refusal past the wrapper.

What I changed over v7 is listed under "What else changed" below.

## Carry-forward (Iteration 7), point by point

### Windows (§6 items 1–2): native evidence could NOT be produced in this Do

The ruling asks for native Windows Python 3.11/3.12 evidence, "e.g. a windows-latest CI run
on a draft branch". I could not produce it:
1. **The driver's Do prompt forbids the route.** It ends "Do NOT push, open, or mark any PR
   ready" (`leaves.py` base:4321-4322, sent to every Do). The builder role and the brief's
   STOP section allow a draft-branch push. The prompt is this run's direct instruction, so I
   followed it and pushed nothing. If the human wants Do to push for CI, the brief needs to
   say so explicitly over that line.
2. **A push alone would not give a Windows run anyway.** Every job in the target's
   `.github/workflows/*.yml` is `runs-on: ubuntu-latest` (10 workflows, 12 jobs; none on
   Windows). A Windows job is a workflow change, outside this slice.
3. **No Windows host here.** `py.exe` is absent (the v7 detect command exits 127). Wine 10.0
   is installed but is not native Windows. Using it would also put a Wine prefix, which holds a
   `dosdevices/z:` → `/` link, inside the worktree, and the T3 render suite copies the working
   tree. I did not use it.

So this stays a **NEEDS-HUMAN external dependency** (the marker is at the end). As the ruling
says, that halts Check again. I can't remove that halt honestly: the proposed detect row
can never pass on this Linux gate host. Ways to clear it are at the end of this file.

What I did instead, so that a native run is the only step left:
- **The new test module now runs on Windows as written.**
  - Permission-based cells skip where permissions cannot give their condition
    (`_no_permission_cells`, `test_do_input_hold.py:64`): on non-POSIX hosts, and as root. v7
    called `os.geteuid()` directly, which raises `AttributeError` on Windows.
  - Link-based cells and sub-cases skip where this process may not make a link
    (`_can_link`, `:77`; the Windows probe runs once in its own temp dir).
  - Directory links are made with `target_is_directory=True` (`_swap_for_link`, `:97`), which
    Windows needs and POSIX ignores.
  - FIFO cases were already guarded by `hasattr(os, "mkfifo")`.
- **The unreadable-at-launch line is the same on every host.** It names paths with `/`
  (`_unreadable`, new:3137, `.replace(os.sep, "/")`). v7 would have named `sources\issue.json`
  on Windows, and the cell asserts `"sources/issue.json"`.
- **The Windows shape is simulated on Linux and asserted.**
  `test_files_and_trees_are_put_back_where_there_is_no_os_fchmod` (`:586`):
  - it deletes `os.fchmod` for the run;
  - `notes.json` at `0o600`, a `0o750` subdirectory, and `\r\n` + `\x1a` (Ctrl-Z) bytes all
    come back, bytes and modes asserted.
  - Code side: `_give_mode` (new:2942) falls back to `os.chmod`. The held reads (new:3039-3040)
    and #976's `_content` hash (new:2733) add `O_BINARY`. Writes use `open(…, "xb")`.
  - On native Windows the same cell binds `O_BINARY`: a text-mode read would turn `\r\n` into
    `\n` and stop at `\x1a`, so the put-back would write different bytes and the cell would
    fail.
- **The base is written to load on Windows** (not run here): `worktree.py:44-53` (base) uses
  `msvcrt` locking there, and `leaves.py` base:5020-5023 falls back when `pwd` is missing.

### Root (§6 item 4): which legs skip, and why

Root-independent, by wrapping `os` for one bundle path (this works under root too):
- unreadable at launch: a path-scoped `PermissionError` from a wrapped `os.open`
  (`:1027`);
- put-back fails: `os.replace` / `os.rename` raise `OSError(5)` only when moving a `.pdca-…`
  entry onto that path (`_failing`, used at `:771`, `:685`, `:1070`, `:1174`);
- the Ctrl-C cases: a real `KeyboardInterrupt` raised inside a wrapped `os.replace`
  (`:641`, `:666`, `:793`).

The cells below skip **as root** (`os.geteuid() == 0`, the base's guard as at
`test_evidence_provenance.py:436`, `:636`) and on **non-POSIX** hosts, because their
condition comes from file permissions alone:
- `test_an_audited_file_unreadable_at_launch_refuses_before_the_builder_starts` (`:1052`).
  This is the mode-000 variant: root reads a mode-000 file.
- `test_a_bundle_the_builder_made_read_only_claims_no_put_back` (`:1103`): root writes into
  a `0o555` directory.
- `AnUnlistableBundleIsStillPutBack` (`:1118`, 4 cells): root lists a `0o333` directory. The
  skip now runs **before** `super().setUp()`, because a skip in `setUp` runs no `tearDown`,
  and v7 leaked the temp dir there.

None of these carries the binding red. On this gate host (uid 1000) **`skipped=0`** in both
legs (see the C4 numbers below).

### Partial directory (§6 item 5): whole or nothing, with a cell

This is implemented in `_take_hold` (new:3155-3202). Files are counted in the brief's fixed
order:
- `brief.md` first (`key=(n != "brief.md", n)`);
- then the other top-level files by name;
- then each directory by name, its files in sorted relative-path order.

Over-1-MiB files never count. The first file that would cross 64 MiB, and everything after
it, is fingerprint-only. Only **then** is any directory with a fingerprint-only file, or with
a link, FIFO or other non-regular entry (`_entry_nodes`, new:3008), held as a whole by
fingerprint only. Such a directory is never read into the hold, so it can never be partly
rebuilt.

The cell is `test_a_directory_that_cannot_be_held_whole_is_left_as_the_builder_left_it`
(`:940`). It covers `sources/` and `iteration-v1/`, each with one of four launch causes:
- a file over 1 MiB;
- **new in this iteration:** a file past the 64 MiB total (`past_total`, `:950`): 64 sparse
  1-MiB parts after two small held-able children, so `part-63` crosses and the files before
  it could each have been held;
- a link;
- a FIFO.

Each cause runs with two builder actions: rewrite a child that could have been held
(`issue.json`), or swap the whole directory for a symlink. That is 16 sub-cases on Linux. Each
asserts:
- the entry is exactly as the builder left it (`_tree(...) == builder[name]`; the symlink
  stays a symlink, nothing partly rebuilt, no child missing);
- it is named "could NOT be put back";
- the Do is refused, PLANNED, nothing copied in;
- no `.pdca-` temp is left.

### Starting patch (§6 item 6)
Stated above. The `.scratch` diff is optional. I did not use it in this Do, and every leg was
re-proved on 0304352.

### Ordering / C1 (§6 items 3, 7)
These are not Do's to fix. I made no edit to #1030–#1032 or any other bundle.

## What else changed over v7, and why

1. **A Ctrl-C inside the put-back before a retry no longer lets the retry start** (new:3126).
   - *v7's defect:* `before_retry` returned `not (lost or stuck or held)`. When the Ctrl-C
     landed just after the held copy went in, the entry read as at launch, nothing was
     `lost`, and attempt 2 was spawned. The interrupt was only raised after attempt 2
     finished.
   - *The fix:* it now also requires `self.stopped is None`. The `_RetryHalt` handler names
     the stop (new:4624-4627: "failed on attempt N−1 and was stopped before attempt N
     started").
   - *The cell:* `test_a_ctrl_c_inside_the_put_back_before_a_retry_stops_it_unspawned`
     (`:793`), real wrapper. It asserts:
     - spawn count 1;
     - `KeyboardInterrupt` raised;
     - `brief.md` reads its launch bytes and is named as put back;
     - PLANNED;
     - `leaf_ran_and_failed` is False.
   - *Proof it binds:* with only that one line reverted to v7's, the gate's green leg fails
     `2 != 1 : attempt 2 was spawned after the Ctrl-C`.
2. **A Do refused for an unreadable audited file no longer counts an attempt.**
   - *The problem in v7:* `_take_hold` refused after `_record_loop_attempt` had written
     `loop-telemetry.json`. That breaks #1029's rule at base:4159-4160: "a refused Do — an
     isolation failure included — counts none". It is also the rubric's "validate before the
     first write" class.
   - *The fix:* the same check (`_unreadable` + `_refuse_unreadable`, new:3137 / :3146) now
     runs on a listing taken just before the count (new:4569-4571). `_take_hold` keeps its
     own check for a file that becomes unreadable between the two; that case counts the
     attempt, and the comment at new:4578-4580 says so.
   - *The cell:* both unreadable-at-launch cells (`:1027`, `:1052`) now also assert that
     `loop-telemetry.json` was never written.
   - *Proof it binds:* with the check line removed, those cells fail with "a Do refused
     before launch counted an attempt" (4 sub-cases).
   - *The cost:* one more listing per Do. It took **9.6 ms** on this bundle (4.2 MB, 19
     audited entries, 7 archives), measured with `_bundle_listing` on
     `results/issue_920`.
   - *The listing-race cell* (`:1080`) now changes `brief.md` after **each** listing, so the
     last listing before the hold is still the one it disagrees with.
3. **Windows portability** of the test and the unreadable line (above).
4. **Docs 04**:
   - the retry paragraph gains the Ctrl-C sentence (`docs/04-do.md:565-567`);
   - the limits paragraph says an unreadable file refuses "before the attempt is counted"
     (`:583-585`);
   - the last residual (`:637-642`) adds the `iteration-v*` rename case (see Residuals).

## (b) How the driver's refusal gets past the wrapper's `except Exception` (base:919)

- `prompt_for` (new:4588-4591) calls `hold.before_retry(…)` for attempt N ≥ 2. When that
  returns False, it raises `_RetryHalt(attempt)`.
- `_RetryHalt` subclasses **`BaseException`** (new:2630).
- `prompt(attempt)` is evaluated inside the wrapper's `try` (base:900-901), so the halt passes
  the `except Exception` at base:919 untouched:
  - no record is appended;
  - the loop is left;
  - the settle write after the loop never runs;
  - `build.error.log` keeps only attempt 1's **unsettled** flushed record (#540), so
    `state.leaf_ran_and_failed` reads False.
- The inner `finally` still runs #1029's `_after_builder` check.
- `_do_build_command`'s `except _RetryHalt` (new:4616-4638) then:
  - runs the one clean-up (`_after_builder_line`);
  - drops the output directory with `only_if_empty=True`;
  - raises `DoRefused` through `_refuse`, which prints the **one** line;
  - or, after a Ctrl-C inside a put-back, re-raises that interrupt once the line is out.
- `_clean_after_builder` does not run on this path, so there is no second line.
- The wrapper is unchanged for every other caller: the diff has no hunk in
  `_invoke_leaf_resilient`.

Asserted by `:771` (a put-back fails before the retry), `:865` (a Check file planted by
attempt 1), `:1155` (the bundle cannot be listed before the retry) and `:793` (Ctrl-C). Each
checks:
- spawn count 1;
- `leaf_ran_and_failed` is False;
- exactly one line names the entry.

`:771` also checks that the empty output directory is gone.

## Why #1029's `_put_back` (base:3855) does not fit this contract

- **It catches only `Exception` (base:3876).** A `KeyboardInterrupt` mid-swap gets no
  rollback.
- **It can leave the path missing.** It renames `p` aside and **deletes the aside**
  (base:3866-3872) before `os.replace(tmp, p)` (base:3874). An interrupt or failure between
  those steps leaves the path missing, with the builder's version already gone. That is the
  v4 `_swap_in` hazard the brief forbids.
- **It restores no mode.** The temp gets the umask mode, so a `0o600` `notes.json` would come
  back `0o664`/`0o644`.
- **It writes no tree.** `want: bytes | None` is one file or nothing, so it cannot rebuild
  `sources/` or `iteration-v*/`.

So the writers are `_put_back_file` (new:2952) and `_put_back_tree` (new:2976), both through
`_swap_in` (new:2914). They use the temp prefix `.pdca-put-back-` (new:2608). Nothing shadows
`_put_back`, and #1029's code is byte-identical.

## Red → green evidence (C4 gate, this Do)

I ran the instance's own C4 script on the final patch. `patch.diff` has sha256
`9d283ae0…acef`, the same as `git diff --cached` in the worktree. The command:
```
PDCA_BUNDLE=… PDCA_WORKTREE=… PDCA_BRIEF_BASE=origin/main ./engine/scripts/run-verify.sh
```
I filtered its output to the `Ran` / `OK` / `FAILED` / `FAIL:` / `AssertionError` / `ERROR:` /
`_FailedTest` / `skipped` / `PDCA-` lines, printing each distinct line once (`awk '!seen[$0]++'`).
- **Green leg:**
  - `test_do_input_hold`: Ran 35, OK;
  - `test_evidence_provenance`: Ran 48, OK;
  - **skipped=0**: neither summary carries a `(skipped=N)`, which unittest adds whenever N > 0.
    This host runs as uid 1000, so no root or permission guard fires.
- **Red leg** (the script reverts the production hunks and keeps the tests):
  - `test_do_input_hold`: `FAILED (failures=38)`, in 29 of its 35 cells;
  - `test_evidence_provenance`: `FAILED (failures=1)`, the updated `:703` cell
    (`'rewritten by the builder\n' != "the human's comment\n"`);
  - **no `ERROR:` and no `_FailedTest` line**, so every red is an assertion failure, never
    an import error.
- **Verdict:** `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.

**The brief's five red legs** (brief, Falsifiability), quoted from the red-leg log. None of
them depends on file permissions, so none skips as root:

| Red leg | Cell | Failure on base |
|---|---|---|
| A finding appended to `plan-advisory-cleared.json` stays after the refusal | `:428` | `b'{"items": ["the retry case in the brief cannot be re[23 chars]]}\n' != b'{"items": []}\n'` |
| Real wrapper: attempt 2's spawn sees attempt 1's `brief.md` rewrite | `:740` | `b'- *[118 chars] whatever the builder did\n- **Disposition hint:** duplicate\n' != b'- *[118 chars] what the planner wrote\n' : attempt 2 was spawned on attempt 1's rewrite` |
| The same with the put-back failing: attempt 2 is spawned | `:771` | `2 != 1 : attempt 2 was spawned on a brief that was not put back` |
| An unreadable audited file does not stop the launch | `:1027`, both sub-cases | `DoRefused not raised` (inferred, see below) |
| `sources/` swapped for a symlink stays a link | `:527` | `True is not false : sources is still a link` |

**`:1027`'s message is inferred, not printed.** Its two FAIL lines have no AssertionError
after them, because the filter prints each distinct line only once.
- The cell's first check is `_run(…, raises=DoRefused)` (`test_do_input_hold.py:294-311`).
- It can fail only in two ways:
  - with `DoRefused not raised`, already printed for `:844`;
  - with a new `… raised, not DoRefused: …` line, and none was printed.
- So on base the Do ran without refusing, and the builder was started. That is the brief's
  "call count 1", caught one check earlier.

All 29 red cells (38 sub-cases), by area:
- **Put back once the builder stops:**
  - `:389`, `:405`, `:428`, `:453`, `:484`, `:527`, `:542`, `:586`;
  - `:508` (3 sub-cases: one archive file deleted, one edited, the whole archive removed);
  - `:570` (3 sub-cases: `LeafError`, `RuntimeError`, `KeyboardInterrupt`).
- **Interrupted or failed put-back:** `:641` (2), `:666`, `:685` (2).
- **Retry:**
  - `:740`, `:750`, `:771`;
  - `:793`: `DoRefused raised, not KeyboardInterrupt: …`;
  - `:822`: `Lists differ: ['plan-advisory-cleared.json', 'plan-advisory-forged.md'] != []`;
  - `:844`: `DoRefused not raised`;
  - `:865`: `2 != 1 : attempt 2 was spawned beside a Check file`.
- **What cannot be put back:** `:891`, `:905` (2), `:1007`, `:1027` (2), `:1052` (2).
- **Unlistable bundle:**
  - `:1148`, `:1151`, `:1174`;
  - `:1155`: `2 != 1 : attempt 2 was spawned on a bundle it could not list`.

`:1052` and the four unlistable cells use permissions. They would skip as root, but here they
ran and went red. The binding red does not rest on them.

**Six cells are green on both legs, by design.** Base puts nothing back: its line names
every changed entry as "not put back" (base:2862). So a cell that only checks that nothing is
over-claimed cannot go red there. Each one guards against a fix that claims too much:
- clean builder (`:371`);
- a directory that cannot be held whole (`:940`);
- a link whose target changed (`:993`). It mirrors the unchanged #976 cell
  `test_evidence_provenance.py` base:727 (new:730);
- a put-back that fails is named as not put back (`:1070`);
- a put-back counts only once it reads as the listing says (`:1080`);
- a read-only bundle (`:1103`).

**Against v7's `leaves.py`**, each of this iteration's two behaviour changes is bound by its
own red. For each, I changed that one line with `sed` and ran the whole C4 script. Its green
leg went red (`PDCA-EVIDENCE: C4 FAIL — bundle test red WITH the fix applied`):
- `before_retry` reverted to v7's `return not (self.lost or stuck or audit.held)`:
  - `:793` fails with `2 != 1 : attempt 2 was spawned after the Ctrl-C`;
  - `FAILED (failures=1)`.
- The pre-check line (new:4571) replaced by `pass`:
  - `:1027` and `:1052` fail with `True is not false : a Do refused before launch counted an
    attempt`;
  - 4 sub-cases, `FAILED (failures=4)`.

Each line was put back by the same `sed`, and `grep` showed it at new:3126 and new:4571.
Both runs came before the final C4 run above. The staged diff then hashed to the
`patch.diff` above.

## Refutation of my own test — all three answered yes

- **(a) Genuine red? Yes.** With the production hunks reverted (the C4 red leg above):
  - 38 sub-cases fail in the new module, in 29 cells;
  - the updated #976 cell fails;
  - every failure is an assertion, with no error and no load failure.

  Each of this iteration's two new behaviours also goes red against v7's code, with only its
  own line reverted.
- **(b) Production path? Yes.**
  - Every cell drives `driver.advance(d, cfg)` from PLANNED with a command-mode builder (`_run`,
    `test_do_input_hold.py:294`). That goes through the real code, all at new:
    - `do_build` (:2526) and `_do_build_command` (:4475);
    - the pre-check (:4571) and `_take_hold` (:3155);
    - `_bring_in` (:3455), `_clean_after_builder` (:3537) and `prompt_for` (:4588).
  - What `_run` replaces besides `time.sleep`, so a retry does not wait:
    - **single-attempt cells:** only the builder spawn, `leaves._invoke_leaf_resilient`;
    - **every retry cell** (`:740`, `:750`, `:771`, `:793`, `:822`, `:844`, `:865`, `:1155`):
      only `leaves._invoke`. The real `_invoke_leaf_resilient` runs, calls the real
      `prompt_for`, and retries on a real transient `LeafError(1, …, produced=False)`.
  - The fault wrappers act on one bundle path and call the real function for every other
    call:
    - `os.open` (`:1027`);
    - `os.replace` / `os.rename` (`_failing`, `:205`; the interrupt cells);
    - `_bundle_listing` (`:1080`). It returns the real listing, then changes `brief.md`, as a
      writer racing the hold would.
  - `:586` deletes `os.fchmod` for its run, so the put-back takes its no-`fchmod` branch.
  - No put-back code is mocked, and nothing re-implements it.
- **(c) Fixture includes the fault? Yes.**
  - The fake builder really changes the bundle on disk. Across the cells it:
    - writes the finding's text into `plan-advisory-cleared.json` (`:428`);
    - rewrites `brief.md` (`:389`) and `loop-telemetry.json` (`:405`);
    - deletes an advisory (`:453`) and archive files (`:508`, `:750`);
    - moves `sources` aside and leaves a link in its place (`:527`, `:750`);
    - writes the close marker (`:844`) and `check-review.md` (`:865`).
  - The `past_total` cause writes 64 files of 1 MiB each (`truncate`, sparse where the
    filesystem allows). By size, the 64 MiB total really is crossed.
  - The I/O error comes from `os.replace` / `os.rename` at the put-back's own call. The
    wrapper raises `OSError(5)` instead of renaming, only when a `.pdca-…` entry would be
    moved onto that one path.
  - The Ctrl-C is a real `KeyboardInterrupt`, raised from the `os.replace` that renames the
    held copy in. It comes in place of that rename (`:641`), or right after the rename really
    ran (`:666`, `:793`).
  - The unlistable and read-only bundles are a real `chmod` of the bundle: `0o333` at
    `:1138`, `0o555` at `:1108`. Those cells skip only as root or off POSIX, and neither
    applies on this host.

  None of the faults is curated out.

## (d) No regression

- **Unmodified:** `test_check_resume`, `test_gate_logs`, `test_cycle_evidence`,
  `test_builder_sandbox`, `test_builder_retry` and `test_build_error_log` are byte-identical
  to `origin/main`. Both `git diff --quiet origin/main` (tree) and the same with `--cached`
  (index) exit 0 for each. `test_evidence_provenance.py` has one hunk,
  `@@ -707,8 +707,11 @@`, inside the `:703` cell.
- **T3** (`engine/scripts/run-suite.sh`, the instance's runner, on the final tree):
  - **Driver suite:** Ran 3402, `FAILED (failures=1, skipped=2)`.
  - **Root suite:** Ran 52, `FAILED (failures=1)`. That failure is `test_render_then_slice`,
    whose rendered project's suite is the same 3402 tests: failures=1, skipped=10.
  - **Every red is one test:**
    `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`,
    `Lists differ: ['PATH'] != []`.
- **That test is pre-existing and unrelated.** I re-checked it on this host against the
  base's production code:
  1. I reverted the patch's non-test hunks with `git apply -R --exclude='template/tests/*'`.
  2. I ran that one module directly, with the instance venv's Python and a 600 s timeout:
     `cd template && PYTHONPATH=src timeout 600 python3 -m unittest
     tests.test_leaf_workspace_admission`.
  3. It failed the same way: Ran 62, `FAILED (failures=1)`, `Lists differ: ['PATH'] != []`.
  4. I re-applied the patch, and `git diff` was empty again.

  The failing check (`test_leaf_workspace_admission.py:1460`) finds `PATH` among the keys
  that the publisher's `git --version` probe was run with but the publisher leaf's
  environment lacks. That is publisher code, which this slice does not touch.
- **No hunk** in any of these. I checked each base function's line range against the
  hunks' base lines:
  - `_stub_build` (stub mode, base:4360-4410);
  - `_git_redirects` (base:3912);
  - `_put_back` (base:3855);
  - `_invoke_leaf_resilient` (base:837).

  `_do_close` is at `driver.py:252`, a file the patch does not touch.

## Other gates I ran on the final tree

- **T2** `engine/scripts/run-docs-check.sh`: `docs lint clean, site render + link audit clean`
  (72 pages).
- **C5** `engine/scripts/run-prod-path.py`: `1 added driver-suite test(s) import the production
  package 'pdca_harness'`.
- **Commit-ready.** I ran the target's own `pre-commit run --files` over the 4 staged files:
  - `Detect hardcoded secrets` Passed;
  - `Detect hardcoded secrets (staged blobs…)` Passed;
  - `forbid-machine-local-files` Skipped (no matching file).

  The target configures no Python formatter or linter. No added Python line is over 100
  columns, all three modules `py_compile`, and the only new import (`functools`) is used.
  `docs/04-do.md` has no `template/` copy (`template/docs/` holds only three `.jinja` files),
  so there is no template-sync change to make.

## Alternatives considered and rejected, with cost

1. **Move the one listing before `_record_loop_attempt`, and re-fingerprint the two entries
   the driver writes after it,** instead of a second listing. This is about +6 lines and saves
   the ~10 ms. Rejected: the brief places the hold "at the same point" as #976's listing,
   after the driver's own writes (base:4156, :4161, :4164). It would also invert #976's
   "taken LAST" listing for every reader.
2. **A pre-check that only opens and closes each audited file.** This is about +15 lines (a
   second tree walk). Rejected: its idea of "unreadable" differs from `_fingerprint`'s `"?"`
   (a read error after open). Reusing `_bundle_listing` gives exactly the set `_take_hold`
   would refuse on, for 9.6 ms.
3. **Raise `DoRefused` from `prompt_for`.** 0 extra lines, but the wrapper's `except
   Exception` (base:919) would settle it as the builder's failure and `_do_build_command`
   would print a second line. That breaks all of (b)'s required outcomes.
4. **A halt hook in `_invoke_leaf_resilient`.** About +10 wrapper lines plus a settlement rule
   every other caller would have to reason about. The brief forbids it.
5. **Run the Windows check under Wine.** Rejected above: not native, and it would put a
   ~200 MB prefix with a `z:` → `/` link into the worktree that T3 copies.
6. **Push a draft branch with a temporary Windows job.** Forbidden by the Do prompt
   (base:4321-4322), and the job itself would be a workflow change outside scope.

## Residuals and notes for the human

- **`iteration-v*` renamed to another `iteration-v*` name, when the archive is
  fingerprint-only.** Say the builder renames `iteration-v1` to `iteration-v1.real` and
  leaves a link in its place, and the archive could not be held (over the limits). Then the
  link stays (named not put back), and `iteration-v1.real` is a new `iteration-v*`, so #976's
  take-out removes it with its contents (`_audited("iteration-v1.real")` is True). That is
  the base's behaviour, and the brief keeps "a NEW `iteration-v*` keeps #976's take-out". It
  is now in docs 04's residuals (`:640-642`). When the archive *is* held, it is rebuilt from
  memory and nothing is lost. A follow-up issue could exempt the target of a swapped-in link
  from the take-out.
- **A file that becomes unreadable between the pre-check and the hold** still refuses before
  launch, but counts the attempt (a narrow race; commented at new:4578-4580).
- **Memory.** `_take_hold` reads up to 64 MiB, plus up to 1 MiB per file read, into driver
  memory per Do, by design ("Memory only").
- **The new test imports `autoiterate` and `signoff`** as well as the brief's four modules.
  Both are on the base, and they are needed to assert the protected readers
  (`autoiterate.count` / `deferred`, `signoff.open_needs_human`). The red leg loaded with 0
  `_FailedTest`.
- **Housekeeping I could not undo.** Early on I wrote one scratch log outside the harness
  roots, `/tmp/claude-c4-v7.log`: the C4 output for v7's patch as-is, which passed. Nothing
  reads it. I did not delete it, because cleanup is the harness's; it can be removed. The
  worktree also holds a gitignored `.cache/` (`mermaid-11.4.1.min.js`, `pdca-920/`) from
  before this Do. It is not mine and not in the patch.

## NEEDS-HUMAN

NEEDS-HUMAN external dependency: windows-python-3.11 — native Windows Python 3.11–3.12 put-back is still unverified: `os.chmod` in place of the missing `os.fchmod`, `O_BINARY` reads, `os.rename`/`os.replace` of directories (MoveFileEx), `shutil.rmtree` of the aside, and the symlink cells that need the privilege. This Do could not produce a windows-latest CI run: the Do prompt says "Do NOT push" (leaves.py:4321-4322 on 0304352), and the target's CI has no Windows job (every runs-on is ubuntu-latest). This Linux host has no Windows Python. On Linux the Windows shape is simulated (os.fchmod deleted; CRLF and Ctrl-Z bytes), and the test module is now Windows-runnable.

```toml
[[doctor.checks]]
id    = "windows-python-3.11"
cmd   = "py.exe -3.11 -c \"import os, sys; sys.exit(0 if sys.platform == 'win32' and not hasattr(os, 'fchmod') else 1)\""
hint  = "run template/tests/test_do_input_hold.py on native Windows with Python 3.11 or 3.12 (a Windows host or VM with the py launcher, or a windows-latest CI job): cd template && set PYTHONPATH=src && py -3.11 -m unittest -v tests.test_do_input_hold"
level = "WARN"
```

How to validate it by hand, on native Windows with git on `PATH`:
1. Apply `patch.diff` to 0304352. Then, from `template/` in `cmd.exe`, run:
   `set PYTHONPATH=src` and `py -3.11 -m unittest -v tests.test_do_input_hold`, and the same
   with `-3.12`. In PowerShell, use `$env:PYTHONPATH="src"` instead of `set`.
2. Expect `OK`. Skips that are expected on Windows, and not defects:
   - the 6 permission cells (`:1052`, `:1103`, and the 4 in `:1118`);
   - the FIFO cell `:1007` and the FIFO sub-cases of `:940`;
   - without Developer Mode or admin, the link cells (`:527`, `:750`, `:993`) and the
     link/swap sub-cases of `:940`.
3. The cells that carry the Windows claims:
   - `:586` (no `fchmod`; CRLF/Ctrl-Z bytes and modes);
   - `:484` (modes);
   - `:641`/`:666`/`:685` (directory renames under interrupt and failure);
   - `:508` and `:542` (trees and long names).
4. Don't run `tests.test_evidence_provenance` there to judge this patch: its base cells call
   `os.geteuid()` (`:436`, `:636`), which does not exist on Windows.

Optional, if the human would rather use CI. On a scratch branch only, never in this patch,
add a job that runs the same command on a `windows-latest` runner, with `python-version`
3.11 and 3.12. Pin the `actions/checkout` / `actions/setup-python` SHAs as the repo's workflow
rules require.

To clear this item without another halt: put the native result (or a ruling that the Linux
simulation is enough) into the carry-forward. The next Do then cites it instead of declaring
the dependency again. The detect row above can never pass on this Linux gate host, so a Do
that declares it always halts.

NEEDS-HUMAN ordering (from the brief's Ordering note; not build work). #1030 carries
`Depends on: 1029`, not `920`, so nothing yet orders
#1030–#1032 after #920. Adding `Depends on: 920` to #1030's brief is the human's call. Until
then, drive #920 on its own before any of them.
