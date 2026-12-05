# Build notes — #920 do-exit-restores-pre-existing-bundle-inputs (iteration 9)

Target `eduralph/pdca-harness @ main`; base `origin/main` @ `0304352` (`03043522f2e1`, which
is also the worktree's `HEAD`). Every edit was made in `$PDCA_WORKTREE`
(`pdca-harness.pdca-wt`, detached at 0304352). `patch.diff` = `git diff --cached` there (4
files staged). Line refs: **`base:N`** = `template/src/pdca_harness/leaves.py` on 0304352,
**`new:N`** = the same file with the patch applied, unless another file is named.

Files (from `git apply --numstat patch.diff`):
- `template/src/pdca_harness/leaves.py` (+525/−75);
- `docs/04-do.md` (+69/−25);
- the new `template/tests/test_do_input_hold.py` (+1189, 35 cells);
- `template/tests/test_evidence_provenance.py` (+5/−2), the one named cell (`:703`).

A copy of both test files is in the bundle at the brief's path, `template/tests/`. Nothing
changes in `state`, `drive_claim`, `brief`, `assemble`, `driver` or `gates`, in the wrapper
`_invoke_leaf_resilient` (base:837), or in #1029's `_put_back` / `_git_redirects`
(base:3855 / :3912).

## Path taken: v8's patch adopted, with one test-only change

The Iteration 8 ruling says "Keep v8's design and evidence … rebuild so the full Check band
(reviewer + adversary + gates) runs". So I started from `iteration-v8/patch.diff`:
- `git apply --check` passed on 0304352, and after `git apply --index` the staged diff was
  byte-identical to v8's (`cmp` clean; sha256 `9d283ae0…acef`).
- To keep v8's design I read `iteration-v8/` (`build-notes.md`, `patch.diff`,
  `session-carry-forward`, `check-gates.md`, `check-review.md`,
  `dependency-adjudication.json`), which the carry-forward names. I did not open
  `iteration-v1`–`v7`, and I did not open or apply `.scratch/patch-on-1029-fold.diff`.
- Nothing from earlier iterations counts as evidence here. **Every leg below was re-run in
  this Do, on `origin/main` @ 0304352**, through the instance's own gate scripts.

**The one change over v8 (test-only).** The two unreadable-at-launch cells now check the
builder's call count first, in a `finally` that runs however Do ended
(`test_do_input_hold.py:1045-1048`, `:1062-1066`):
- On the base, that leg's red is now `AssertionError: 1 != 0 : the builder was started`,
  the brief's "(call count 1)" word for word.
- v8's red for the same leg was `DoRefused not raised`, and v8's notes had to infer the
  call count from it.
- The green leg is unchanged: refused, call count 0, PLANNED, path named, no attempt
  counted.

No production line differs from v8: the `leaves.py` and `docs/04-do.md` hunks of
`patch.diff` are v8's, byte for byte.

## Carry-forward (Iteration 8), point by point

- **Windows: not declared as an external dependency**, per the ruling.
  - Native Windows Python 3.11–3.12 is **unverified by design** in this slice. The ruling
    accepts the Linux simulation of the Windows shape as the Windows evidence.
  - That simulation is `test_files_and_trees_are_put_back_where_there_is_no_os_fchmod`
    (`test_do_input_hold.py:586`). It deletes `os.fchmod` for its run. `notes.json` at
    `0o600`, a `0o750` subdirectory, and `\r\n` + `\x1a` (Ctrl-Z) bytes all come back, bytes
    and modes asserted. It is green on this host.
  - Code side: `_give_mode` (new:2942) falls back to `os.chmod` (new:2949). The held reads
    (new:3039-3040) and #976's `_content` hash (new:2733) add `O_BINARY`. Writes use
    `open(…, "xb")`.
  - The module is written to run on Windows:
    - permission cells skip off POSIX and as root (`_no_permission_cells`, `:64`);
    - link cells skip where no link can be made (`_can_link`, `:77`);
    - directory links pass `target_is_directory=True` (`_swap_for_link`, `:97`);
    - FIFO cases are guarded by `hasattr(os, "mkfifo")`.
  - What stays unproven on native Windows: `os.chmod` in place of `os.fchmod`, `O_BINARY`
    reads, `os.rename` / `os.replace` of directories (MoveFileEx), `shutil.rmtree` of an
    aside, and the link cells that need the privilege.
- **Keep v8's design and evidence.** Kept unchanged:
  - the root-independent wrapped `os.replace` / `os.rename` / `os.open` cells;
  - the root skips;
  - the whole-or-nothing directory cell (`:940`);
  - the `.scratch` diff unused.
- **Ordering is settled.** I made no edit to #1030–#1032 or to any other bundle.

## The design (v8's, unchanged), cited

- **Hold.**
  - `_take_hold` (new:3155) reads the launch bytes of every audited entry into driver memory
    only.
  - It is called at new:4581, right after #976's pre-launch listing `before` (new:4577,
    base:4164). That is after `_record_loop_attempt` (new:4574, base:4161) and after the
    rubric snapshot (new:4566, base:4156), inside the same pre-launch `try` (base:4151).
- **Unreadable at launch, before the attempt is counted.** `_refuse_unreadable(d,
  _unreadable(_bundle_listing(d, owned), owned))` runs at new:4571, before
  `_record_loop_attempt`. So a refused Do counts no attempt (#1029's rule, base:4159-4160).
  `_take_hold` keeps its own check (new:3175, :3199-3201) for a file that becomes
  unreadable between the two listings.
- **Limits, in the brief's fixed order** (new:3174-3200):
  1. `brief.md` first (`key=(n != "brief.md", n)`, new:3177);
  2. then the other top-level regular files by name;
  3. then each real directory by name, its files in sorted relative-path order (new:3184-3185).
  - Files over `_HOLD_FILE_MAX` (1 MiB, new:2612) never count (new:3186-3188).
  - The first file that would cross `_HOLD_TOTAL_MAX` (64 MiB, new:2613), and every entry
    after it, is fingerprint-only (new:3183, :3189-3191).
  - A directory with any fingerprint-only file, or any link, FIFO or unlistable part
    (`_entry_nodes`, new:3008), is never read into the hold (new:3194-3195). So it is never
    partly rebuilt.
- **Put-back.**
  - Writers: `_put_back_file` (new:2952) and `_put_back_tree` (new:2976).
  - Both build a temp beside the entry, named `.pdca-put-back-` + 12 random hex characters
    (`_PUT_BACK_PREFIX`, new:2608). The name is never derived from the target's.
  - Both rename it in through `_swap_in` (new:2914).
  - `_swap_in` moves what is there aside only when either side is a directory. On any
    `BaseException` it moves the builder's version back. When that fails too, the aside's
    name goes into `stranded`, so the line says where the builder's version is
    (iteration-6's T5 finding).
- **Judging and naming.**
  - `_Hold.settle` (new:3076) counts an entry put back only once `_fingerprint` reads it
    as `before` says.
  - A Ctrl-C inside a put-back is kept in `stopped`, and every later entry is named as not
    put back.
  - `_put_back_said` (new:3205) and `_planted_line` (new:3231, base:2845) name each entry
    "was put back as it was then" or "could NOT be put back".
  - The base wording "is not put back (#920)" (base:2862) is gone.
- **Where it runs: on every path where #976 compares** against the listing.
  - **Builder exited 0:** `_bring_in` (new:3455, base:3059). It settles at new:3478 and
    refuses at new:3492-3495. That includes when an *earlier* attempt's change or plant is
    carried in `hold`, as in iteration-6's C5 close-marker finding. The read-back's undo
    path also puts back (new:3515-3522).
  - **Builder failed, raised, or was stopped:** `_clean_after_builder` (new:3537,
    base:3138), through `_after_builder_line` (new:3551). It is called from:
    - `except OSError` (new:4639, base:4197);
    - `except BaseException` (new:4651, base:4208);
    - copy-in's non-refusal raise (new:4669-4680, base:4224-4232);
    - the failed-builder tail (new:4688-4697, base:4239-4247).
  - Each path re-raises a Ctrl-C that landed inside a put-back (`hold.raise_stopped()`,
    new:4637, :4647, :4659, :4679, :4690), once the line is out.
- **Unlistable bundle.**
  - `_audit_or_known` (new:2838) falls back to `_audit_known` (new:2823). That reads every
    entry of `before` again by name, so what was there at launch is still put back.
  - The line says the bundle could not be listed, and its next step says to look in the
    bundle by hand.
- **Before each retry.**
  - `prompt_for` (new:4588-4596, base:4171) calls `_Hold.before_retry` (new:3107) for
    attempt N ≥ 2.
  - That puts back what changed and takes out what was planted (`_scrub_planted`, bar the
    rubric snapshot).
  - It returns False (new:3126) when anything is lost or stuck, a Check/sign-off file is
    there, the bundle cannot be listed, or a Ctrl-C landed in a put-back. Then
    `_RetryHalt(attempt)` is raised.
- **`_scrub_planted`** (new:2848, base:2800) deletes its aside through `_delete_aside`
  (new:2901). That is the same code as base's inline block, moved out so `_swap_in` shares
  it.

## (b) How the driver's refusal gets past the wrapper's `except Exception` (base:919)

- `_RetryHalt` subclasses **`BaseException`** (new:2630).
- `prompt(attempt)` is evaluated inside the wrapper's `try` (base:900-901), so the halt
  passes the `except Exception` at base:919 untouched:
  - no record is appended;
  - the loop is left;
  - the settle write after the loop (base:945-948) never runs;
  - `build.error.log` keeps only attempt 1's **unsettled** flushed record (base:934), so
    `state.leaf_ran_and_failed` reads False.
- The inner `finally` still runs #1029's `_after_builder` (new:4611-4615).
- `_do_build_command`'s `except _RetryHalt` (new:4616-4638) then:
  - runs the one clean-up and builds its line (`_after_builder_line`);
  - drops the output directory with `_drop_output_dir(cfg, out, only_if_empty=True)`
    (new:4632);
  - raises `DoRefused` through `_refuse`, which prints the **one** line. After a Ctrl-C
    inside a put-back, it re-raises that interrupt instead (new:4637), once the line is out.
- `_clean_after_builder` does not run on this path, so there is no second line.
- `do_build`'s capture sees the existing log and only prints the "per-attempt record is
  in build.error.log" pointer. It does not overwrite or settle the log.
- The wrapper is unchanged for every other caller: the diff has no hunk in
  `_invoke_leaf_resilient`.

Asserted, with the real wrapper and only `leaves._invoke` faked, by `:771` (a put-back
fails before the retry), `:865` (a Check file planted by attempt 1), `:1157` (the bundle
cannot be listed before the retry) and `:793` (Ctrl-C). Each checks:
- spawn count 1;
- `leaf_ran_and_failed` is False;
- exactly one line names the entry.

`:771` also checks that the empty output directory is gone.

## Why #1029's `_put_back` (base:3855) does not fit this contract

- **It catches only `Exception`** (base:3876). A `KeyboardInterrupt` mid-swap gets no
  rollback.
- **It can leave the path missing.** It renames `p` aside and **deletes the aside**
  (base:3866-3872) before `os.replace(tmp, p)` (base:3874). An interrupt or a failure
  between those steps leaves the path missing, with the builder's version already gone.
  That is the v4 `_swap_in` hazard the brief forbids.
- **It restores no mode.** The temp is made with the umask mode (base:3862), so a `0o600`
  `notes.json` would come back `0o664` or `0o644`.
- **It writes no tree.** `want: bytes | None` is one file or nothing, so it cannot rebuild
  `sources/` or `iteration-v*/`.

So the writers are `_put_back_file` / `_put_back_tree`. Nothing named `_put_back` is added,
and #1029's code is byte-identical.

## Red → green evidence (C4 gate, this Do, final patch)

The instance's own C4 script, run from the instance root on the final staged patch
(`patch.diff` sha256 `3a2a4d5e…d9a8`):

```
PDCA_BUNDLE=…/results/issue_920 PDCA_WORKTREE=…/pdca-harness.pdca-wt \
PDCA_BRIEF_BASE=origin/main timeout 1500 ./engine/scripts/run-verify.sh
```

- **Green leg:**
  - `test_do_input_hold`: `Ran 35 tests`, `OK`;
  - `test_evidence_provenance`: `Ran 48 tests`, `OK`.
- **Red leg** (the script reverts the production hunks and keeps the tests):
  - `test_do_input_hold`: `FAILED (failures=38)`, in 29 of its 35 cells;
  - `test_evidence_provenance`: `FAILED (failures=1)`, the updated `:703` cell
    (`'rewritten by the builder\n' != "the human's comment\n"`).
- **No `ERROR:` line and no `_FailedTest`** in either leg: every red is an assertion,
  never an import failure. All 39 `FAIL:` blocks end in `AssertionError`.
- **skipped=0** in both legs. No summary line carries `(skipped=N)`, and the log has no
  "skipped" at all. This host runs as uid 1000, so no root or permission guard fired.
- **Verdict:** `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`, rc 0.
- After the run, `git status` showed the same 4 staged files and an empty unstaged diff,
  so the script's restore trap put the tree back.

**The brief's five red legs**, quoted from the red-leg log. None of them depends on file
permissions, so none skips as root:

| Red leg (brief, Falsifiability) | Cell | Failure on base |
|---|---|---|
| A finding appended to `plan-advisory-cleared.json` stays after the refusal | `:428` | `b'{"items": ["the retry case in the brief cannot be re[23 chars]]}\n' != b'{"items": []}\n'` |
| Real wrapper: attempt 2's spawn sees attempt 1's `brief.md` rewrite | `:740` | `… whatever the builder did\n- **Disposition hint:** duplicate\n' != … what the planner wrote\n' : attempt 2 was spawned on attempt 1's rewrite` |
| The same with the put-back failing: attempt 2 is spawned | `:771` | `2 != 1 : attempt 2 was spawned on a brief that was not put back` |
| An unreadable audited file does not stop the launch | `:1027`, both sub-cases | `1 != 0 : the builder was started` (chained after `DoRefused not raised`) |
| `sources/` swapped for a symlink stays a link | `:527` | `True is not false : sources is still a link` |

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
- **What cannot be put back:** `:891`, `:905` (2), `:1007`, `:1027` (2), `:1054` (2).
- **Unlistable bundle:**
  - `:1150`, `:1153`, `:1176`;
  - `:1157`: `2 != 1 : attempt 2 was spawned on a bundle it could not list`.

`:1054` and the four unlistable cells use permissions. They would skip as root; here they
ran and went red. The binding red does not rest on them.

**Six cells are green on both legs, by design.** The base puts nothing back, and its line
names every changed entry as "not put back" (base:2862). So a cell that only checks that
nothing is over-claimed cannot go red there. Each one guards against a fix that claims too
much:
- clean builder (`:371`);
- a directory that cannot be held whole (`:940`);
- a link whose target changed (`:993`), mirroring the unchanged #976 cell
  `test_evidence_provenance.py` base:727;
- a put-back that fails is named as not put back (`:1072`);
- a put-back counts only once it reads as the listing says (`:1082`);
- a read-only bundle (`:1105`).

## Refutation of my own test — all three answered yes

- **(a) Genuine red? Yes.** With the production hunks reverted (the C4 red leg above):
  - 38 sub-cases fail in the new module, in 29 cells;
  - the updated #976 cell fails;
  - every failure is an assertion, with no error and no load failure.
- **(b) Production path? Yes.**
  - Every cell drives `driver.advance(d, cfg)` from PLANNED with a command-mode builder
    (`_run`, `test_do_input_hold.py:294`). That goes through the real code, all at new:
    - `do_build` and `_do_build_command` (:4475);
    - the pre-check (:4571) and `_take_hold` (:3155);
    - `_bring_in` (:3455), `_clean_after_builder` (:3537) and `prompt_for` (:4588).
  - What `_run` replaces besides `time.sleep`, so a retry does not wait:
    - **single-attempt cells:** only the builder spawn, `leaves._invoke_leaf_resilient`;
    - **every retry cell** (`:740`, `:750`, `:771`, `:793`, `:822`, `:844`, `:865`,
      `:1157`): only `leaves._invoke`. The real `_invoke_leaf_resilient` runs, calls the
      real `prompt_for`, and retries on a real transient `LeafError(1, …, produced=False)`.
  - The fault wrappers act on one bundle path and call the real function for every other
    call:
    - `os.open` (`:1027`);
    - `os.replace` / `os.rename` (`_failing`, `:205`; the interrupt cells);
    - `_bundle_listing` (`:1082`). It returns the real listing, then changes `brief.md`, as
      a writer racing the hold would.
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
    filesystem allows), so by size the 64 MiB total really is crossed.
  - The I/O error comes from `os.replace` / `os.rename` at the put-back's own call. The
    wrapper raises `OSError(5)` instead of renaming, only when a `.pdca-…` entry would be
    moved onto that one path.
  - The Ctrl-C is a real `KeyboardInterrupt`, raised from the `os.replace` that renames the
    held copy in. It comes in place of that rename (`:641`), or right after the rename
    really ran (`:666`, `:793`).
  - The unlistable and read-only bundles are a real `chmod` of the bundle: `0o333` at
    `:1140`, `0o555` at `:1110`. Those cells skip only as root or off POSIX, and neither
    applies on this host.

  None of the faults is curated out.

## (d) No regression

- **Unmodified suites.** `test_check_resume`, `test_gate_logs`, `test_cycle_evidence`,
  `test_builder_sandbox`, `test_builder_retry` and `test_build_error_log` are byte-identical
  to `origin/main`: `git show origin/main:<path> | cmp - <path>` is clean for each.
  `test_evidence_provenance.py` has one hunk, `@@ -707,8 +707,11 @@`, inside the `:703`
  cell. Its rubric-snapshot cells are unchanged.
- **T3** (`engine/scripts/run-suite.sh`, the instance's runner, on the final tree; 4.5 min):
  - **Driver suite:** `Ran 3402 tests`, `FAILED (failures=1, skipped=2)`.
  - **Root suite:** `Ran 52 tests`, `FAILED (failures=1)`. That one failure is
    `test_render_then_slice`. Its rendered project's slice is the same 3402 tests:
    `failures=1, skipped=10`.
  - **Every red is one test:**
    `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
    (`family='claude', interactive=True`), `Lists differ: ['PATH'] != []`, at
    `template/tests/test_leaf_workspace_admission.py:1462`. That is the same red v8 saw,
    and the "publisher PATH comparison" iteration 6's T3 note names.
  - **It predates this patch, and this patch does not cause it.** I re-ran it on this host
    against the base's production code:
    1. I reverted the patch's non-test hunks with `git apply -R --exclude='tests/*'
       --exclude='template/tests/*' patch.diff`, the same exclusion the C4 script uses.
    2. I ran that one module with the instance venv's Python and a 600 s timeout:
       `cd template && PYTHONPATH=src timeout 600 python3 -m unittest
       tests.test_leaf_workspace_admission`.
    3. It failed the same way: `Ran 62 tests`, `FAILED (failures=1)`, `Lists differ:
       ['PATH'] != []`.
    4. I re-applied the hunks, and `git diff --quiet` (working tree vs index) passed.
  - The failing check compares, key by key, the environment the publisher's `git
    --version` probe was run with against the publisher leaf's. On this host the `PATH`
    values differ. That is publisher code, which this slice does not touch. A tracker
    search (`gh issue list --state all`, by the test's name and by "publisher PATH leaf
    environment") found no issue for it, so the human may want to file one.
  - The two driver-suite skips are not in the changed modules: the C4 log of both modules
    has no "skipped" at all.
- **No hunk** in `_stub_build` (stub mode, base:4360), `_git_redirects` (base:3912),
  `_put_back` (base:3855) or `_invoke_leaf_resilient` (base:837). `_do_close` is in
  `driver.py`, which the patch does not touch.

## Other gates I ran on the final tree

- **T2** `engine/scripts/run-docs-check.sh`: `docs lint clean, site render + link audit
  clean` (72 pages).
- **C5** `PDCA_PROD_PACKAGE=pdca_harness engine/scripts/run-prod-path.py`: `1 added
  driver-suite test(s) import the production package 'pdca_harness'`.
- **Commit-ready.** I ran the target's own `pre-commit run --files` over the 4 staged
  files, rc 0:
  - `Detect hardcoded secrets` Passed;
  - `Detect hardcoded secrets (staged blobs, git attributes ignored)` Passed;
  - `forbid machine-local files` Skipped (no matching file).

  The target configures no Python formatter or linter (`.pre-commit-config.yaml`; none in
  `CONTRIBUTING.md`, `AGENTS.md` or `template/pyproject.toml.jinja`). No added line is over
  100 columns: the four long lines `leaves.py` has are on the base too (base:4293, :4320,
  :5734, :6424). All three Python files `py_compile`. `docs/04-do.md` has no `template/`
  copy (`template/docs/` holds only three `.jinja` files), and no config key changes, so
  there is nothing to keep in step under `template/`.
- **Python 3.12 (in the supported range, `requires-python = ">=3.11"`).** Both changed
  modules also pass under CPython 3.12.15 (`~/.local/bin/python3.12`; the instance venv is
  3.14.4), run as `cd template && PYTHONPATH=src timeout 600 python3.12 -m unittest
  tests.test_do_input_hold tests.test_evidence_provenance`: `Ran 83 tests`, `OK`, no
  skips. That includes the no-`os.fchmod` cell. No 3.11 interpreter is on this host.

## Alternatives considered and rejected, with cost

1. **Move the one listing before `_record_loop_attempt`, and re-fingerprint the two entries
   the driver writes after it**, instead of a second listing. About +6 lines, and it saves
   one listing (v8 measured 9.6 ms on this 4.2 MB bundle). Rejected: the brief places the
   hold "at the same point" as #976's listing, after the driver's own writes (base:4156,
   :4161, :4164). It would also invert #976's "taken LAST" listing for every reader.
2. **A pre-check that only opens and closes each audited file.** About +15 lines (a second
   tree walk). Rejected: its idea of "unreadable" differs from `_fingerprint`'s `"?"` (a
   read error after open). Reusing `_bundle_listing` gives exactly the set `_take_hold`
   would refuse on.
3. **Raise `DoRefused` from `prompt_for`.** 0 extra lines, but the wrapper's `except
   Exception` (base:919) would settle it as the builder's failure, and `_do_build_command`
   would print a second line. That breaks all of (b)'s required outcomes.
4. **A halt hook in `_invoke_leaf_resilient`.** About +10 wrapper lines, plus a settlement
   rule every other caller would have to reason about. The brief forbids changing it.
5. **Reuse #1029's `_put_back`.** 0 new writer lines, but it fails the contract on four
   counts (above). Fixing it in place would change #1029's `_git_redirects` behaviour,
   which the brief keeps out of scope.

## Residuals and notes for the human

- **Native Windows is unverified by design** (see the carry-forward section). The ruling
  accepts the Linux simulation. A native run would be
  `cd template && set PYTHONPATH=src && py -3.11 -m unittest -v tests.test_do_input_hold`
  (and `-3.12`). Expected skips there: the permission cells (`:1054`, `:1105`, the four in
  `:1120`); FIFO cases; and, without Developer Mode, the link cells.
- **An `iteration-v*` archive renamed to another `iteration-v*` name, when the archive is
  fingerprint-only.** Say the builder renames an over-the-limits `iteration-v1` to
  `iteration-v1.real` and leaves a link in its place. The link stays, named not put back.
  `iteration-v1.real` is a new `iteration-v*`, so #976's take-out removes it with its
  contents. That is the base's behaviour, and the brief keeps "a NEW `iteration-v*` keeps
  #976's take-out". It is in docs 04's residuals (`docs/04-do.md:640-642`). When the
  archive *is* held, it is rebuilt from memory and nothing is lost.
- **A file that becomes unreadable between the pre-check and the hold** still refuses
  before launch, but counts the attempt (a narrow race; commented at new:4578-4580).
- **Memory.** `_take_hold` reads up to 64 MiB, plus up to 1 MiB per file read, into driver
  memory per Do, by design ("Memory only").
- **A mode-only change is not seen.** #976's `_fingerprint` (base:2730) compares content,
  not permission bits. So a builder that only `chmod`s an audited file and leaves it
  readable is not named, and what a reader gets from the file is unchanged. A `chmod` that
  makes it unreadable reads as `"?"`, so it is named and put back. A put-back restores the
  launch mode of every entry it writes.
- **The new test imports `autoiterate` and `signoff`** as well as `driver`, `state`,
  `leaves` and `assemble`. Both are on the base, and they are needed to assert the
  protected readers (`autoiterate.count` / `deferred`, `signoff.open_needs_human`). The red
  leg loaded with 0 `_FailedTest`. No new symbol is reached: the module uses only names the
  base has (`DoRefused` through `getattr`).
- **Housekeeping I could not undo.** Early in this Do I wrote one file outside the harness
  roots, `/tmp/claude-920-v9-check.diff`, a copy of the staged diff made while checking
  that v8's patch had applied unchanged. Nothing reads it. I did not delete it, because
  cleanup is the harness's; it can be removed. My gate logs are in the worktree's
  gitignored `.cache/pdca-920-v9/` (`/.cache/` is in the target's `.gitignore`), and the T2
  render left its mermaid download in `.cache/` too. Neither is in the patch.
