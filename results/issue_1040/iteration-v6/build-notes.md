# Build notes: issue #1040, settled-round gate rows (iteration 6)

Target: `eduralph/pdca-harness` @ `main` (`ff0cedb`). The starting point is `iteration-v5/patch.diff`,
which applies cleanly. The design (pin, not detect) and every leg that already passed are kept
unchanged. Only the six sign-off items are addressed, and the budget-gated deferral is not added
(ruled out at sign-off).

Line references: **base** means `ff0cedb`. A bare `gates.py:N` (and the like) is the patched
tree, `template/src/pdca_harness/…`, where the code is new. Test lines are in
`template/tests/test_settled_rounds.py`.

## Item by item

### 1. C5: a write to patch.diff during Pass B, even one put back, does not let accept through

**The gap in v5.** Pass B compared the bytes of `patch.diff` with the recorded digest before and
after its rows. A row (or anything else) that edited `$PDCA_BUNDLE/patch.diff` and restored it
before the last row ended left both ends identical. The rows' results, possibly computed on other
bytes, were then spliced in and accept went through.

**Fix.** Each pass is bound to the files' *identity*, not only to their bytes at either end.

- `_identity(d)` (gates.py:775) records `(st_ino, st_size, st_mtime_ns, st_ctime_ns)` of
  `patch.diff` and `check-settle.patch`.
  - Any write moves the ctime, and no unprivileged call sets the ctime back (`utime` sets only
    atime and mtime).
  - Replacing the file by rename changes the inode.
- `_attests(d, seen, digest)` (gates.py:790) holds only when the identity is unchanged since
  `seen` **and** `patch.diff` hashes to `digest`.
- **Pass B** (`run_settled`, gates.py:269):
  - `seen` is taken at :292, before any byte is read.
  - After the rows, :338-342 checks both files. If either one's identity moved, or `patch.diff`
    is no longer the recorded bytes, the results are discarded. Nothing is spliced, the rows stay
    `pending`, and stderr says why.
  - `driver.settle` (driver.py:243-248) then re-assembles SUMMARY from the unchanged record and
    returns False. The wave hands nothing to the human, and accept is refused by the `pending`
    rows (`flow.accept_blockers` → `gates.settle_blockers`).
  - The next `pdca run` or wave settles the rows on the recorded bytes.
- **Pass A** (`_run_checks`, gates.py:691-699) gets the same check at the end of the round.
  - `_snapshot_patch` (gates.py:754) now takes the identity of `patch.diff` *before* reading it,
    and the snapshot's identity after writing it.
  - If either file moved by the end of the rows, the round records `patch_sha256: null`. That
    reads as "attests no one patch.diff", which only iterate-do clears (`_mismatch`,
    gates.py:387).

**"Build from check-settle.patch."**

- The *tree* has been built from the snapshot since v5 (`worktree.rebuild_for_gate(patch_file=…)`).
- Pass B rebuilds a lane only while the snapshot still hashes to the record (gates.py:307-310).
- What a row reads by itself is the live `$PDCA_BUNDLE/patch.diff`, which the C4 verifier
  re-applies. That path cannot be redirected without changing `$PDCA_BUNDLE` (rejected below, A),
  so it is bound instead:
  - If a pass keeps any result, neither file was written between `seen` and the end of its last
    row.
  - So every read of `patch.diff` during that pass returned the bytes that were checked against
    the record at `seen`, which are the snapshot's bytes.
  - A kept result was therefore computed on the snapshot's bytes. In every other case the results
    are discarded (Pass B) or the round is un-attested (Pass A).

**Leg for Pass B:** `test_d_prime_an_edit_put_back_while_the_settled_rows_run_is_attested_by_none`
(:377). On its first run, the settled row:
- copies `patch.diff` aside;
- appends to it;
- records whether what it reads is the snapshot (`cmp`);
- puts the same bytes back before it ends.

The test then asserts:
- the row really read other bytes (`saw == ["other"]`), so the fault happened;
- `patch.diff` is byte-identical to the snapshot afterwards;
- the row is still `pending`;
- the sign-off session was handed nothing;
- with every §6 row ticked, the C6 blockers still name the row.

`pdca run` then settles it, and that kept run read the snapshot's bytes (`saw == ["other",
"same"]`). So the leg asserts both outcomes the sign-off allowed: accept blocked while the row
read other bytes, and the verifier seeing the snapshot bytes on the run that is kept.

**Leg for Pass A:** a new case, `(pass A, put_back=True)`, in the loop of
`test_d_prime_bytes_that_change_while_the_rows_run_are_attested_by_none` (:425).

### 2. T5: `pdca gates` keeps the pin, and rows re-run on other bytes leave accept refused until iterate-do

**The gap in v5.**
- `pdca gates` (`cli._gates`, base cli.py:1187, its `run_gates` call at base cli.py:1210) wrote
  `check-gates.json` through `_finalize(…, settle=None)`, which drops the `settle` key.
- With no pin, `snapshot_mismatch` returned None, so the refusal vanished.
- The wave then accepted on the SUMMARY assembled from the earlier rows, and the bundle reached
  COMPLETE.

**Fix.** This is the sign-off's first option: "keep or carry the pin across a non-deferring
rerun".
- `run_gates` (gates.py:229-239) reads the prior record and the files' identity before the rows
  run.
- When this run pins nothing and the prior record holds a pin, the pin is carried.
- Its digest is kept only if `_attests` holds across this rerun: `patch.diff` was not written
  meanwhile and is still the recorded bytes. Otherwise the digest becomes `null`.
- With a null digest, `_mismatch` (gates.py:387) refuses accept with: "… they were re-run (`pdca
  gates`) on other bytes … — `pdca signoff <id> --iterate-do` so the patch is Checked again".

A null digest never matches, because `merged._is_this_patch` compares the digest with a fresh
hash. So copying the snapshot back does not clear it. That is deliberate:
- `check-gates.json` now holds rows that ran on other bytes.
- Nothing in the bundle attests the snapshot's bytes as a whole any more: SUMMARY's rows can no
  longer be rebuilt from the bundle's files (the #370 state-is-files rule).
- Only a new Check can attest them again. A carry that kept the digest is mutant M4 below, and it
  turns the leg red.

**Leg:** `test_d_prime_a_gates_rerun_on_other_bytes_keeps_accept_refused` (:354). Its gating row
is red on a patch containing "no row ran".
1. The wave hands the round over green.
2. `patch.diff` is changed and `cli._gates` runs: rc 1, and the row is recorded `fail` in
   `check-gates.json`.
3. A wave whose sign-off ticks §6 and records accept leaves the bundle at AWAITING_SIGNOFF. On
   v5 it reaches COMPLETE on the stale SUMMARY, which is exactly the failure the sign-off
   described.
4. After the snapshot is copied back and §6 is ticked, the C6 blockers still demand iterate-do.

**Why the leg sets `auto_iterate = False`.**
- With budget left, the wave's auto-iterate reads the live ledger (flow.py:776
  `assemble.collect_needs_human`; base flow.py:763) and rebuilds a red one before any accept.
- That rebuild is a new Do and Check on new bytes, after which an accept on the fresh SUMMARY is
  legitimate.
- I saw exactly that while building the leg: COMPLETE through a rebuilt round.
- With auto-iterate off, the accept meets C6 directly, which is the path the sign-off named.

### 3. Leg (h): the every-round verifier gets the pinned commit

In `test_h_the_settled_row_runs_on_the_pinned_base_after_the_base_moved` (:646):
- The gating every-round row now declares `"verifies_base": True` (:665).
- It records the one base export it receives (`BASE_VAR`, :53, the ladder's variable).
- :692 asserts that value equals `before`: the commit the base ref named when the round was
  built, even though the test then moves the ref.

Mutant M5 (Pass A runs the row without the pin) and mutant M7 (Pass B without it) both turn this
leg red. On v5's code the leg passes, because v5 already pinned; this closes the test gap.

### 4. The exception reason is read defensively, in one place

`_reason(exc)` (gates.py:739) returns the first non-blank line of `str(exc)`, or the exception
type's name when there is none.
- It is used by `_mismatch_row` (:735) and by Pass B's per-row `unverifiable` reason (:329).
- It replaces base gates.py:389 `str(exc).splitlines()[0]`, which raises IndexError on an empty
  message and so left the marker stuck.
- The sign-off's sketch, `(str(e).splitlines() or [type(e).__name__])[0]`, still returns `''`
  for a message such as `"\n"` (`"\n".splitlines() == ['']`, checked). `_reason` skips blank
  lines instead.

**Leg:** `test_h_b_a_lane_rebuild_failing_with_no_message_still_resolves_the_row` (:733).
`worktree.for_gate` raises a bare `OSError()` for the pinned rebuild. `pdca run` then resolves the
row `unverifiable` with "OSError" in its evidence, and the marker is removed. On v5 this leg errors
with IndexError.

### 5. One row runner for both passes

`_rows_on` (gates.py:704-726) is a context manager that:
- builds the tree with `worktree.for_gate`, passing the pin's snapshot and commit when given;
- holds the lane lock until the rows are done;
- removes an overflow tree afterwards;
- yields `(tree, run)`, where `run(chk, cwd, base_pin=None)` is the single `_run_one` call with
  the kwargs both passes used to repeat.

Both passes go through it:
- Pass A, `_run_checks`: :624-636, rows at :665, host-CI rows at :690.
- Pass B, `run_settled`: :300-325, rows at :337.

It replaces base gates.py:376-392 (`hold`, `for_gate`, `except`), :409-413, :438-441 and the
`finally` at :442-445, as well as v5's copy of all that in Pass B. A later change to the kwargs or
the lifecycle is now made once.

Each caller enters it through an `ExitStack`, so a `WorktreeError` from building the tree is
handled before the rows' `with`:
- Pass A: the fail-closed mismatch row and removal of the snapshot, as on base.
- Pass B: each `pending` row becomes `unverifiable`, plus the mismatch row.

### 6. `settle_blockers` reads the record once

- `settle_blockers` (gates.py:410) parses `check-gates.json` once and passes the record down to:
  - `_pending_in(rec)` (:358), which replaces the public `pending_rows(d)`; no caller was left;
  - `_mismatch(d, rec)` (:387).
- `snapshot_mismatch(d)` (:381) is now a thin wrapper kept for its other callers (driver.py:237,
  cli.py:589).
- Per call, `patch.diff` is hashed once (`merged._is_this_patch`). The snapshot is hashed at most
  once, only when the patch mismatches a recorded digest (for the copy-back hint).
- `run_settled` likewise reads the record once and reuses it for the mismatch checks before and
  after the rows.

## Rejected alternatives, with their costs

**A. Point `$PDCA_BUNDLE` at a pinned copy of the bundle during Pass B**, so the verifier would
literally read `check-settle.patch`.
- `$PDCA_BUNDLE` is documented and tested as the bundle directory:
  - `template/tests/test_t4_publish_gate.py:124` (base) asserts `test "$PDCA_BUNDLE" = "<bundle>"`.
  - `cli.py:229` (base) has `contribcheck` resolve the bundle from it.
  - This instance's host-CI row reaches its script as `"$PDCA_BUNDLE/../../engine/…"`
    (instance `pdca.toml:797`), so a copy at any other depth breaks it.
- Rows that write into `$PDCA_BUNDLE` would write into the copy, and those writes would be lost.
- It adds a new partial-state surface (a rubric class): a copied directory to create, keep
  consistent and remove on every exit path. That is roughly 30-40 lines in gates.py, plus docs
  and a leg.
- It binds Pass B only. Pass A's rows read the live file too, so the identity check would still
  be needed.

**B. Export a new `$PDCA_PATCH`** (the snapshot's path) and have the shipped skeleton
`template/engine/scripts/run-verify.sh` read `${PDCA_PATCH:-$PDCA_BUNDLE/patch.diff}`.
- Size: about 6 lines in gates.py (`_run_one` env), 1 line in the skeleton, about 6 lines of
  docs/09 and a leg of about 15 lines. That is about 1.5 KB, against 2.7 KB of headroom under the
  125 KB size backstop.
- It closes nothing on its own. Every row that reads `$PDCA_BUNDLE/patch.diff` still reads the
  live file, including this instance's own filled-in verifier (`PATCH="$BUNDLE/patch.diff"` in
  `engine/scripts/run-verify.sh`, which the instance owns and this patch does not touch). So the
  identity check is required for the guarantee anyway.
- It would be a second contract for the same guarantee. It is a sensible follow-up if rows should
  read the snapshot by path, but not this round's targeted fix.

**C. For T5, refuse accept whenever the ledger is newer than SUMMARY** (the sign-off's other
option).
- It would refuse on every bundle where `pdca gates` was run after Check, not only rounds that
  deferred a row. That is a new accept rule for all bundles: `flow.accept_blockers`, docs and legs.
- Ordering by mtime is fragile (copies, clocks).
- The pin carry is 5 lines (gates.py:230 and :235-238) and touches only bundles a deferring
  round pinned.

**D. Carry the pin unchanged, digest included.** Copying the snapshot back would then clear the
refusal while `check-gates.json` holds rows run on other bytes. This is mutant M4, and it turns
the T5 leg red.

**E. Check Pass B's content at more points, for example before each row.** It is still blind to
an edit restored within a single row, which is the leg's exact case. Identity is the only check
that sees it, and it costs one `stat` per file at each end.

## Caveats

**Identity relies on POSIX ctime.** I checked it on both filesystems in play here (kernel
7.0.0-48):
- tmpfs, where the tests run;
- ext4, the instance's `results/`.

An edit put back with the same bytes, with its mtime then restored by `utime`, still changes the
ctime, even with no sleep between the steps (probe kept in `.pdca-scratch`).
- Multigrain timestamps (Linux 6.13 and later) give a write that follows a `stat` a newer ctime.
- On older kernels, a write in the same coarse tick (about 1-4 ms) as the last change before
  `seen` could keep the ctime equal. That is a sub-tick race at the start of a pass, and the bytes
  are still compared at both ends.
- The tests' put-back edits sleep 0.1 s first, for that reason.
- Anything that changes the ctime without a content write (chmod, a new hard link) reads as a
  write. That is fail-closed: rows stay `pending` or the round is un-attested, never falsely
  attested.

**Non-POSIX platforms are out of scope.** The driver is already POSIX-only: the lane lock is
`fcntl.flock` (worktree.py:69-75).

**Surviving mutant M8 is equivalent.** M8 takes Pass A's identity of `patch.diff` after the
snapshot read instead of before. A write that falls entirely inside that read has two outcomes:
- it leaves the snapshot different from the final bytes, and the content check un-attests the
  round;
- or it leaves them equal, and the rows, which all start after the read, read exactly the
  snapshot's bytes, so attesting is correct.

Taking the identity before the read is only conservative.

## Verification

All checks ran through the project's runners, against base `ff0cedb` plus this `patch.diff`
(125,258 bytes, sha256 `07aa62f2…`).

- **Module.** `cd template && PYTHONPATH=src <instance venv>/python3 -m unittest
  tests.test_settled_rounds`: Ran 24, OK.
- **C4** (`engine/scripts/run-verify.sh` from the instance root; `PDCA_BUNDLE` is a scratch bundle
  holding this `patch.diff`; `PDCA_WORKTREE` is a clean clone at `ff0cedb` plus the patch):
  - green leg: Ran 24, OK;
  - red leg, production hunks reverted: Ran 24, FAILED (failures=24, errors=1), with no
    `_FailedTest`;
  - verdict: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- **This round's legs against v5's production code** (v5 patch plus this test): FAILED
  (failures=3, errors=1).
  - The T5 leg: `'COMPLETE' != 'AWAITING_SIGNOFF'`.
  - The Pass B put-back leg: `[] != ['T2-slow']`.
  - The Pass A put-back case: `['0'] != []`.
  - h_b: IndexError.
  - The other 20 tests pass on v5, so the legs that already passed still pass.
- **Mutation** (scratch harness: one textual mutant per run, whole module):

  | Mutant | Change | Result |
  |---|---|---|
  | M1 | Pass B identity check dropped | put-back leg red |
  | M2 | `_attests` compares content only | bytes loop `(A, put_back)` red |
  | M3 | no pin carry | T5 leg red |
  | M4 | carry keeps the digest | T5 leg red |
  | M5 | Pass A verifier unpinned | leg (h) red |
  | M6 | `_reason` not defensive | h_b error |
  | M7 | Pass B verifier unpinned | leg (h) red |
  | M8 | Pass A identity taken after the read | survives (equivalent, see Caveats) |
  | M9 | Pass B `seen` taken after the rows | put-back leg red |

- **C5** (`run-prod-path.py`): "1 added driver-suite test(s) import the production package
  'pdca_harness'".
- **T2** (`run-docs-check.sh`): docs lint clean; site render and link audit clean.
  - The sandbox proxy denies `cdn.jsdelivr.net`, so the mermaid fetch failed on the first try.
  - `render_site.py`'s own cache hook was used instead: `MERMAID_JS` pointed at the worktree's
    git-ignored `.cache/mermaid-11.4.1.min.js`, the pinned version's file, already present from
    an earlier run.
  - host-ci-docs runs the same two checkers.
- **T3** (`run-suite.sh` on a clean clone plus the patch):
  - **Driver suite:** Ran 3934, FAILED (failures=1, errors=1, skipped=18). The two failures:
    - `test_leaf_sandbox_install…test_real_installed_copy_nests` (the bwrap copy is not trusted);
    - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`
      (creating an AF_UNIX socket raises PermissionError).

    Both fail the same way on an **unpatched** `ff0cedb` clone in this sandbox, so they are
    environmental.
  - **Root suite:** Ran 52, one failure: `test_render_then_slice`. Its inner run of the rendered
    suite failed on the same two tests plus
    `test_flow_slice…test_no_pdca_toml_is_clean_error_not_traceback`. That third one is a
    sandbox artefact:
    - the inner run gets no `TMPDIR` (`tests/test_render_and_run.py:79`);
    - `/tmp` is read-only here, so `tempfile` falls back to the current directory, which is the
      rendered project and has a `pdca.toml` (shown with a probe);
    - run directly on the patched tree, the test passes.

    The same render test on the **unpatched** base fails identically: its inner run, Ran 3910
    (3934 minus this patch's 24 tests), FAILED (failures=2, errors=1, skipped=30) on the same
    three tests.
  - In the harness environment, iteration-v5's Check ran these suites green: root OK, driver
    3931 OK.
- **Commit hooks** (`.pre-commit-config.yaml`):
  - forbid-machine-local-files: no touched path matches its pattern.
  - gitleaks (`stdin --redact --ignore-gitleaks-allow`, with the local v8.21.2 and both
    pre-commit-cached builds) on every touched file: no leaks.
  - No formatter is configured.
  - `git diff --check` is clean, and no added Python line exceeds 100 characters. Long Markdown
    table and bullet lines follow the existing files' style.
- **Size:** 125,258 bytes, which is 122.3 KB, under the instance's 125 KB backstop (`pdca.toml:247`;
  `size_signal.py:490-491`). To stay under it, this round's additions were paid for by tightening
  docstrings I had added in v5. No behaviour or fact was dropped.

## Forced refutation

**(a) Genuine red? Yes.**
- C4's red leg reverts every production hunk: 24 tests ran, failures=24, errors=1. These are
  assertion failures inside the tests, not an import failure; the module imports only names that
  exist on base.
- For this round's items specifically: on v5's code the four new or extended legs go red (listed
  above), and each fix has a mutant that turns a named leg red (M1-M7, M9).

**(b) Production path? Yes.** The legs drive:
- `flow._drive_wave`, the real wave: Pass A through `driver.advance` → `gates.run_gates(defer_settled=True)`,
  and Pass B through `driver.settle` → `gates.run_settled`;
- `cli._gates`, the real `pdca gates`;
- `cli._run` / `_settle_backstop`, the real `pdca run`;
- `flow.accept_blockers`, the C6 read.

Gate rows are real shell commands, run as subprocesses by `_run_one`. Only the model leaves (the
Do, review and sign-off sessions) are stubs. `PinnedBaseLane` uses a real git origin and checkout
with `[driver].worktree` on, so lanes really are rebuilt. h_b patches `worktree.for_gate` only to
inject the message-less error at that seam.

**(c) Fixture includes the fault? Yes.**
- The put-back leg's row really edits and restores `$PDCA_BUNDLE/patch.diff` in the middle of
  Pass B, and the test asserts it read other bytes (`saw == ["other"]`). The fault is observed,
  not assumed.
- The T5 leg really changes `patch.diff` and really runs `pdca gates` to a red result.
- Leg (h) really moves the base ref with a new commit between the passes.
- h_b really raises a message-less `OSError` from the lane rebuild.

## Not done, and housekeeping

- **Not done:** deferring only while auto-iterate budget remains (ruled out at sign-off). No push,
  no PR, nothing marked ready.
- **No NEEDS-HUMAN external dependency.** The two suite failures above and the mermaid CDN denial
  come from this sandbox, not from the patch. The Check gates run in the harness environment,
  where iteration-v5's T2 and T3 passed.
- **Scratch in the worktree:** everything is under `.pdca-scratch/`, which is untracked and not in
  the patch: `final.patch`, the mutation harness and its copies, the v5 tree, three clones (`clean2`,
  `clean3`, `clean-base`), the scratch bundle, logs and probes.
- **Scratch outside the roots:** before I recalled the rule against scratch outside the roots, two
  probes went to `$TMPDIR`: `ctime-probe` and `dbg/dbg_t5.py`. Per the role rule I have not
  removed them; they are left for the harness to reclaim.
