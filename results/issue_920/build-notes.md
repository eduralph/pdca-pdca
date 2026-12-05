# Build notes — #920 do-exit-restores-pre-existing-bundle-inputs (iteration 10)

Target `eduralph/pdca-harness @ main`; base `origin/main` @ `0304352` (`03043522f2e1`, also the
worktree's `HEAD`). Every edit was made in `$PDCA_WORKTREE` (`pdca-harness.pdca-wt`, detached
at 0304352). `patch.diff` = `git diff --cached` there, sha256 `83f90485…3117db`.

Line references:
- **`base:N`** — `template/src/pdca_harness/leaves.py` on 0304352;
- **`new:N`** — the same file with the patch applied;
- any other file is named.

Files (`git apply --numstat patch.diff`):

| File | Lines |
|---|---|
| `template/src/pdca_harness/leaves.py` | +560/−85 |
| `docs/04-do.md` | +74/−27 |
| new `template/tests/test_do_input_hold.py` | +1316, 38 cells |
| `template/tests/test_evidence_provenance.py` | +5/−2, only the named cell `:703` |

Both test files are copied into the bundle at the brief's path, `template/tests/`. Nothing
changes in `state`, `drive_claim`, `brief`, `assemble`, `driver` or `gates`. Compared function
by function with `ast` (base vs new), these are byte-identical:
- the retry wrapper `_invoke_leaf_resilient` (new:837);
- #1029's `_put_back` and `_git_redirects` (new:4288, new:4345);
- `_stub_build`;
- `_copy_in`, `_dest_refusal`, `_mine`, `_bundle_listing` and `_build_prompt`.

## Path taken: v9's patch adopted, with the three iteration-9 fixes on top

The iteration-9 ruling says "keep v9's design" and "do NOT split".
- **v9 applies cleanly.** `iteration-v9/patch.diff` (sha256 `3a2a4d5e…d9a8`) passed `git apply
  --check` on 0304352. After `git apply --index`, the staged diff was byte-identical to it
  (`cmp`).
- **What I read.** To keep v9's design I read the files the carry-forward names: `iteration-v9/`
  `SUMMARY.md`, `build-notes.md` and `patch.diff`. I did not open `iteration-v1`–`v8`.
- **`.scratch/patch-on-1029-fold.diff`: not opened, not applied.** Its use is settled, and it is
  not used.
- **Evidence.** Nothing from earlier iterations counts as evidence here. **Every leg below was
  re-run in this Do, on `origin/main` @ 0304352**, through the instance's own gate scripts.

The v9→v10 delta:
- `leaves.py`: +48/−23;
- `test_do_input_hold.py`: +132/−5 (3 new cells, and a `times=` option on `_failing`);
- docs 04: +13/−10.

## Carry-forward (Iteration 9), point by point

### C5 (1): a Test-file path exempts a bundle entry only when Do owns it

**The defect, on v9 and on the base.**
- `_do_owned_names` (new:2674, base:2653) puts the brief's test paths into `owned` after `Path`
  normalisation (new:2682; `brief.test_files` returns `Path(t)`, `brief.py:193`). So `./brief.md`
  becomes `brief.md`, and `.//notes.json` becomes `notes.json`.
- Four filters then left every name in `owned` out of the audit and the hold, whoever owns
  that name:
  - the "went" check of `_audit_bundle` (base:2794, also on the base);
  - `_audit_known`;
  - `_unreadable`;
  - `_take_hold`.
- So a deleted `brief.md` went unseen, and Do reached BUILT. A rewrite was seen, but by the
  first `changed` list only; nothing was held, so it was never put back.

**The fix: `_left_to_do(name, owned)` (new:2687).** It returns `name in owned and _mine(name)`.
`_mine` (new:2666, unchanged) reads ownership case-insensitively (`state.evidence_owners`,
`state.py:297`). The four filters now exempt only such a path:
- new:2830 — `_audit_bundle`'s "went" check;
- new:2842-2843 — `_audit_known`;
- new:3167 — `_unreadable`;
- new:3199 — `_take_hold`.

Every other use of `owned` already filters on `_mine`:
- `_bundle_listing` (new:2798);
- `direct` (new:2831);
- `_audit_known`'s `direct`;
- `stale` in `_bring_in`.

**Why `_do_owned_names` itself is not filtered.** That is the literal reading of "keep only
Test-file paths that Do owns". Sketch:
`names += [… if not (t.is_absolute() or ".." in t.parts) and _mine(t.as_posix())]`, one line.
I rejected it on correctness, not cost:
- `owned` is also copy-in's list. `_copy_in` loops over it (new:3412, base:2991) and refuses a
  staged copy at a path another beat owns through `_dest_refusal` (new:3420, base:2999).
- #976's `test_a_destination_whose_first_part_another_beat_owns_is_refused`
  (`test_evidence_provenance.py:346`) depends on exactly that. The brief names `gate-logs/x.md`,
  the fake stages it, and the cell expects `DoRefused`, PLANNED and no `gate-logs/`.
- With the filter, `gate-logs/x.md` would leave `owned`, copy-in would never see it, and the Do
  would reach BUILT. Brief (d) says that cell must pass unmodified.
- So `owned` keeps the non-Do path for copy-in, and only the exemption narrows. The docstrings
  of `_do_owned_names` and `_left_to_do` say so.

**Regression cell:** `test_a_test_path_naming_another_beats_file_never_exempts_it`
(`test_do_input_hold.py:544`), five sub-cases:

| Test file | Owner | Builder |
|---|---|---|
| `./brief.md` | Plan | deletes it |
| `.//notes.json` | Plan | rewrites it |
| `.//notes.json` | Plan | deletes it |
| `./deferred-findings.json` | driver | deletes it |
| `./tracker-comment.md` | sign-off | deletes it |

Each sub-case first asserts that `leaves._do_owned_names(d)` really holds the bare name, so the
fault is present. It then expects `DoRefused`, PLANNED, nothing copied in, the file's launch
bytes, and the file named "put back".

### C5 (2): a change to permissions alone is seen and put back

**The defect.** #976's fingerprint compared content, not permission bits: `_content` base:2723,
and a directory's mark at base:2744.

**The fix: the permission bits are part of the fingerprint.**
- `_content` (new:2739) returns `("file", size, sha256, S_IMODE)` (new:2757). A non-regular
  file returns `("other", S_IFMT, S_IMODE)` (new:2753). The bits come from the same `fstat` as
  the bytes.
- `_fingerprint` (new:2764) records `(rel, "dir", S_IMODE)` for a directory (new:2779).

Since `_bundle_listing`, `_audit_bundle` and the settle re-check all compare `_fingerprint`:
- `0o600 → 0o644` with identical bytes is now *changed*;
- it is put back with its launch mode (the put-back writers already restored modes, through
  `_give_mode` new:2956 and the `os.chmod` of each directory in `_put_back_tree` new:2990);
- it counts as put back only once the mode reads as at launch too (`settle`, new:3107-3108).

`_unreadable` still matches `node[1:] == ("?",)`, which is unchanged. No other code reads the
tuple's shape: `_content` and `_fingerprint` have no callers outside the #976/#920 audit path,
and #1029's git check uses neither.

**Regression cell:** `test_a_change_to_permissions_alone_is_put_back`
(`test_do_input_hold.py:514`), three sub-cases with identical bytes:
- `notes.json` `0o600 → 0o644`;
- `sources/issue.json` `0o640 → 0o644`;
- `sources/attachments/` `0o750 → 0o755`.

Each expects:
- `DoRefused`, PLANNED, nothing copied in;
- the launch tree and the launch modes back;
- the entry named "put back";
- a plain re-run that reaches BUILT with the launch modes.

It skips only off POSIX, where `0o600` and `0o644` read the same. It does not skip as root,
because root's `chmod` and `stat` behave the same.

### T5: on the retry path, the line still names the `.pdca-removing-*` aside

**The defect** is in `_Hold.settle`.
1. Before the retry, the put-back of `sources/` moved the builder's tree aside. The rename in
   and the move back then both failed, so the aside's name was kept in `hold.stranded`.
2. The halt's end-of-Do clean-up (`_after_builder_line`, new:4654) settled `sources` again.
3. That second put-back found `sources/` missing and moved nothing aside.
4. v9 then ran `self.stranded.pop(name, None)` unconditionally, so the name was lost from the
   line.

**The fix (new:3116-3122).**
- **Not put back:** an earlier aside's name is kept. A new aside, if there is one, replaces it.
- **Put back** (the second try worked): the record is popped, and the earlier aside, now only
  the builder's version, is deleted with `_delete_aside` (new:2915). That is what `_swap_in`
  does after a put-back that went in (new:2928). Without the delete the aside would stay in the
  bundle unnamed.
- The docstrings of `_Hold` and `settle` say so.

**Regression cell:** `test_before_a_retry_the_line_still_names_the_aside`
(`test_do_input_hold.py:795`), beside the single-attempt cell `:757`. It runs the REAL retry
wrapper and fakes only `leaves._invoke`. Attempt 1 rewrites `sources/issue.json` and raises a
transient `LeafError(1, …, produced=False)`. Two sub-cases:
- **Fails every time** (`_failing(…, rename=True)`):
  - spawn count 1;
  - `DoRefused`, PLANNED;
  - `leaf_ran_and_failed` is False;
  - exactly one `.pdca-` entry, a `.pdca-removing-*`, holding the builder's tree;
  - the one `sources` line says "not put back" and names that aside.
- **Fails only before the retry** (`times=1`, new option on `_failing`, `:207`):
  - spawn count 1, `DoRefused`;
  - `sources/` back as at launch, named "put back";
  - no `.pdca-` entry left in the bundle.

### Settled, not reopened

These stand as v9 left them:
- the #1030–#1032 ordering (no other bundle touched);
- the root skips;
- the whole-or-nothing directories;
- the `.scratch` diff (unused);
- T3's publisher `PATH` test (pre-existing, in §10);
- the size-limit fitness boundary.

I did not split the slice.

## The design (v9's), with the current lines

- **Hold.**
  - `_take_hold` (new:3180) reads the launch bytes of every audited entry into driver memory
    only.
  - It runs at new:4606, right after #976's listing `before` (new:4602, base:4164). That is
    after `_record_loop_attempt` (new:4599, base:4161) and the rubric snapshot, inside the
    pre-launch `try` (base:4151).
  - The unreadable-at-launch pre-check runs before the attempt is counted (new:4596).
- **Limits, in the brief's fixed order.**
  1. `brief.md` first;
  2. then the other top-level regular files by name;
  3. then each real directory by name, its files in sorted path order.
  - `_HOLD_FILE_MAX` is 1 MiB (new:2612) and `_HOLD_TOTAL_MAX` is 64 MiB (new:2613).
  - A directory with any fingerprint-only file, link, FIFO or unlistable part is never held
    (`_entry_nodes`, new:3022), so it is never partly rebuilt.
- **Put-back.**
  - Writers: `_put_back_file` (new:2966) and `_put_back_tree` (new:2990).
  - Each builds a temp named `.pdca-put-back-` + 12 random hex characters (new:2608), never
    derived from the target's name.
  - It goes in through `_swap_in` (new:2928). On any `BaseException`, `_swap_in` moves the
    builder's version back, or records the aside name.
- **Judging and naming.**
  - `_Hold.settle` (new:3091) counts an entry put back only once `_fingerprint` matches
    `before`, modes now included.
  - `_put_back_said` (new:3230) and `_planted_line` (new:3256, base:2845) say "was put back as
    it was then" or "could NOT be put back", and give the aside name.
  - The base wording "is not put back (#920)" (base:2862) is gone.
- **Where it runs.** On every path where #976 compares:
  - `_bring_in` (new:3480, settle new:3503);
  - `_clean_after_builder` / `_after_builder_line` (new:3562 / new:3576), from `except OSError`
    (new:4664), `except BaseException` (new:4676), copy-in's non-refusal raise
    (new:4696-4703) and the failed-builder tail (new:4713).
- **Before each retry.** `prompt_for` (new:4613) calls `_Hold.before_retry` (new:3131) for
  attempt N ≥ 2. If that returns False, `_RetryHalt(attempt)` is raised (new:4616).

## (b) How the driver's refusal gets past the wrapper's `except Exception` (base:919)

Unchanged from v9.
- `_RetryHalt` subclasses **`BaseException`** (new:2630). `prompt(attempt)` runs inside the
  wrapper's `try` (base:900-901), so the halt passes the `except Exception` (base:919)
  untouched:
  - no record is appended, and the post-loop settle write never runs;
  - `build.error.log` keeps attempt 1's *unsettled* record, so `state.leaf_ran_and_failed`
    reads False.
- `_do_build_command`'s `except _RetryHalt` (new:4641):
  - runs the one clean-up (`_after_builder_line`);
  - drops the output directory with `_drop_output_dir(cfg, out, only_if_empty=True)`;
  - raises `DoRefused` through `_refuse`, which prints the one line.
- `_clean_after_builder` does not run on this path, so there is no second line.
- The wrapper has no hunk, so its retry and settlement rules are unchanged for every caller.

Asserted, each with the real wrapper and spawn count 1:
- `:898` — a put-back that fails before the retry;
- `:992` — a Check file planted by attempt 1;
- `:1284` — an unlistable bundle;
- `:920` — Ctrl-C;
- `:795` — new: both renames fail.

## Why #1029's `_put_back` (new:4288, base:3855) does not fit this contract

- **It catches only `Exception`.** A `KeyboardInterrupt` mid-swap gets no rollback.
- **It can leave the path missing.** It renames `p` aside and deletes the aside *before*
  `os.replace(tmp, p)`. An interrupt or failure between those steps leaves the path missing,
  with the builder's version already gone. That is the v4 `_swap_in` hazard.
- **It restores no mode.** Its temp gets the umask mode.
- **It writes no tree.** `want: bytes | None` is one file or nothing.

So the writers are `_put_back_file` / `_put_back_tree`. Nothing named `_put_back` is added, and
#1029's code is byte-identical.

## Red → green evidence (gates run in this Do, on the final patch)

### C4, base vs this patch

The instance's own gate, run from the instance root (log
`.cache/pdca-920-v10/c4-final.log`):

```
PDCA_BUNDLE=…/results/issue_920 PDCA_WORKTREE=…/pdca-harness.pdca-wt \
PDCA_BRIEF_BASE=origin/main timeout 1500 ./engine/scripts/run-verify.sh
```

| Leg | `test_do_input_hold` | `test_evidence_provenance` |
|---|---|---|
| Green | `Ran 38 tests`, `OK` | `Ran 48 tests`, `OK` |
| Red (production hunks reverted to 0304352) | `FAILED (failures=48)`, in 32 of its 38 cells | `FAILED (failures=1)`, the updated `:703` cell |

- The red message for the updated `:703` cell is `'rewritten by the builder\n' != "the human's
  comment\n"`.
- There are 49 `FAIL:` blocks, 0 `ERROR:` and 0 `_FailedTest`, so every red is an assertion.
- **skipped=0 in both legs.** No summary carries `(skipped=N)`, and the log has no "skip". The
  host runs as uid 1000.
- Verdict: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`, rc 0.
- Afterwards the worktree held the same 4 staged files and an empty unstaged diff.

The new cells on the base (red leg):
- `:514`, all 3 sub-cases: `DoRefused not raised`.
- `:544`:
  - `.//notes.json` rewrite: the bytes assertion fails;
  - the other 4 sub-cases: `DoRefused not raised`.
- `:795`, both sub-cases: `2 != 1 : attempt 2 was spawned though sources/ was not put back`.

### The new cells against v9's production (binding the iteration-9 findings)

The base has no put-back at all, so the base leg cannot show that the new cells catch v9's
specific defects. I ran the same gate script on a scratch bundle,
`.cache/pdca-920-v10/v9-to-v10/` (gitignored). Its `patch.diff` is the v9→v10 delta,
`leaves.py` + `test_do_input_hold.py`, made from a temporary index holding v9. Its red leg
therefore runs the new tests on **v9's** production code (log `c4-v9-delta.log`):
- **Green:** `Ran 38 tests`, `OK`.
- **Red:** `Ran 38 tests`, `FAILED (failures=10)`. These are exactly the 10 new sub-cases; all
  35 of v9's own cells pass.
- No skips.
- Verdict: `C4 PASS`.

The reds reproduce the review's findings:

| Finding | Cell | Failure on v9 |
|---|---|---|
| `./brief.md` deleted → BUILT | `:544` | `DoRefused not raised` |
| `.//notes.json` rewritten | `:544` | `b'{"forged": true}\n' != b'{"comments": [...]}\n' : notes.json is not as it was at launch` |
| `.//notes.json` deleted, `./deferred-findings.json` deleted, `./tracker-comment.md` deleted | `:544` | `DoRefused not raised` |
| `notes.json` 0600→0644, same bytes (and the two `sources/` modes) | `:514` | `DoRefused not raised` |
| Retry, both renames fail | `:795` | `'".pdca-removing-cdf5b95773e39bd6"' not found in 'leaves: issue_HOLD2 — Do refused: … ["sources"], … could NOT be put back …'` |
| Retry, second put-back works | `:795` | `Lists differ: ['.pdca-removing-d119176d85e70318'] != []` (the orphaned aside) |

### The brief's five red legs (Falsifiability), on the base

None of these depends on file permissions, so none skips as root.

| Red leg | Cell | Failure on base |
|---|---|---|
| A finding appended to `plan-advisory-cleared.json` stays | `:434` | `b'{"items": ["the retry case in the brief cannot be re[23 chars]]}\n' != b'{"items": []}\n'` |
| Real wrapper: attempt 2 sees attempt 1's `brief.md` rewrite | `:867` | `… whatever the builder did\n- **Disposition hint:** duplicate\n' != … what the planner wrote\n' : attempt 2 was spawned on attempt 1's rewrite` |
| The same with the put-back failing: attempt 2 spawned | `:898` | `2 != 1 : attempt 2 was spawned on a brief that was not put back` |
| An unreadable audited file does not stop the launch | `:1154` (both sub-cases) | `DoRefused not raised`, then `1 != 0 : the builder was started` |
| `sources/` swapped for a symlink stays a link | `:599` | `True is not false : sources is still a link` |

## Refutation of my own test — all three answered yes

**(a) Genuine red? Yes.**
- With the production hunks reverted to 0304352, 48 sub-cases fail in 32 cells, plus the
  updated #976 cell.
- With them reverted to v9, exactly the 10 new sub-cases fail.
- Every failure is an assertion, with no `ERROR` and no load failure.

**(b) Production path? Yes.**
- Every new cell drives `driver.advance(d, cfg)` from PLANNED with a command-mode builder
  (`_run`, `test_do_input_hold.py:300`). That goes through the real `do_build` →
  `_do_build_command` (new:4500) → `_take_hold` → `_bring_in` / `_after_builder_line`.
- What each cell fakes:
  - `:514` and `:544` fake only the spawn wrapper `_invoke_leaf_resilient` (single-attempt
    cells, as the brief allows);
  - `:795` fakes only `leaves._invoke`. The real wrapper runs the real `prompt_for` →
    `_Hold.before_retry` → `settle`.
- `_failing` wraps `os.replace` / `os.rename` only for a `.pdca-…` entry moved onto
  `d/sources`. Every other call goes to the real function.
- Nothing in the put-back, audit or fingerprint is mocked or re-implemented.

**(c) Fixture includes the fault? Yes.**
- `:544` asserts that the precondition, the normalised test path equal to that beat's file name,
  is in `leaves._do_owned_names(d)`. Then the fake really deletes or rewrites that file.
- `:514` really `chmod`s with identical bytes (`_tree` is compared, so the bytes are unchanged).
- `:795` really fails both renames:
  - the aside really exists and holds the builder's tree (asserted);
  - attempt 1 really dies with a transient `LeafError`, which the real wrapper retries.

## (d) No regression

- **Suites the brief names.** These are byte-identical to `origin/main` (`git show
  origin/main:<path> | cmp`):
  - `test_check_resume`, `test_gate_logs`, `test_cycle_evidence`;
  - `test_builder_sandbox`, `test_builder_retry`, `test_build_error_log`.
- **`test_evidence_provenance.py`** has one hunk, `@@ -707,8 +707,11 @@`, inside the `:703` cell.
  It is unchanged since v9, and its rubric-snapshot cells and `:346` are untouched.
- **T3** (`engine/scripts/run-suite.sh`, final tree; log `t3-suite.log`):
  - Driver suite: `Ran 3405 tests` (v9: 3402, plus the 3 new cells), `FAILED (failures=1,
    skipped=2)`.
  - Root suite: `Ran 52 tests`, `FAILED (failures=1)`. That failure is `test_render_then_slice`,
    whose rendered slice is `Ran 3405`, `failures=1, skipped=10`.
- **Every red is the one pre-existing test.**
  - It is
    `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
    (`family='claude', interactive=True`), `Lists differ: ['PATH'] != []` at
    `template/tests/test_leaf_workspace_admission.py:1462`.
  - It is the same red as T3 in iterations 6–9. The ruling settles it as pre-existing, with a
    follow-up filed in §10.
  - It compares the publisher's `git --version` probe environment with the leaf's. This patch
    changes no publisher or environment code.
- **Skips.** The 2 driver-suite skips and the 10 in the rendered slice are not in the changed
  modules: both C4 runs and the 3.12 run of those modules have 0 skips.
- **Stub mode and close-disposition** are unchanged: there is no hunk in `_stub_build`, and
  `_do_close` lives in `driver.py`, which the patch does not touch. #1029's `_put_back` /
  `_git_redirects` are byte-identical.

## Other gates I ran on the final tree

- **T2** (`engine/scripts/run-docs-check.sh`): `docs lint clean, site render + link audit
  clean`, 72 pages.
- **C5** (`PDCA_PROD_PACKAGE=pdca_harness engine/scripts/run-prod-path.py`): `1 added
  driver-suite test(s) import the production package 'pdca_harness'`.
- **Commit-ready.** I ran the target's own `pre-commit run --files` over the 4 staged files,
  rc 0, and the tree was unchanged afterwards:
  - forbid machine-local files: Skipped (no matching file);
  - `Detect hardcoded secrets`: Passed;
  - `Detect hardcoded secrets (staged blobs, …)`: Passed.
- **No formatter or linter applies.** The target configures no Python formatter or linter. No
  added line is over 100 columns (checked over every `+` line of `patch.diff`). The changed
  Python files `py_compile`.
- **Template in step.** `docs/04-do.md` has no `template/` twin: `template/docs/` holds only
  `INTEGRATION.md.jinja`, `fork-discipline.md.jinja` and `principles.md.jinja`. No config key
  changes.
- **Python 3.12.** This is outside the gate: the instance runner is pinned to its 3.14 venv,
  so I ran it with `timeout`:
  `cd template && PYTHONPATH=src timeout 600 ~/.local/bin/python3.12 -m unittest
  tests.test_do_input_hold tests.test_evidence_provenance` gave `Ran 86 tests`, `OK`, 0 skips,
  on CPython 3.12.15. That includes the no-`os.fchmod` cell `:658`. No 3.11 interpreter is on
  this host.

## Alternatives considered and rejected, with cost

1. **C5 (1): filter `_do_owned_names` with `_mine`.** +1 line, but it breaks #976's
   `test_evidence_provenance.py:346` (see above); the brief requires that cell unmodified.
   Chosen instead: `_left_to_do`, +7 lines, and 4 filter lines changed.
2. **C5 (2): compare modes only in the hold.** This means re-walking each held entry after the
   builder stops and adding a mode-only path to `_audit_bundle`'s report: about +15 lines.
   Rejected:
   - a fingerprint-only entry (an over-1-MiB file, a linked target) would still go unnamed on a
     `chmod`;
   - `settle`'s re-check would still pass a put-back whose mode did not come back.

   Chosen instead: the mode in `_content` / `_fingerprint`, 3 lines changed (new:2753, :2757,
   :2779). It covers detection, the put-back re-check, and the fingerprint-only entries.
3. **T5: at the end of Do, skip re-settling an entry that has a stranded aside.** About +2
   lines, but a fault that has cleared would leave `sources/` missing (only under the aside)
   when a second put-back would have worked. The brief asks that every held entry still be
   put back by name. Chosen instead: try again, keep the name while not back, and delete the
   aside once back (+6/−2).
4. **T5: name every `.pdca-removing-*` left in the bundle.** About +5 lines in the line
   builder. Rejected: `_scrub_planted` leaves such names too, when a delete fails, and the line
   could not tell which entry an aside belongs to.

Earlier rejections, unchanged:
- a `DoRefused` raised from `prompt_for`, which the wrapper's `except Exception` (base:919)
  would settle;
- a halt hook in the wrapper, which the brief forbids;
- reusing #1029's `_put_back`.

## Residuals and notes for the human

- **Native Windows is unverified by design**, per the iteration-8 ruling (not declared as an
  external dependency).
  - The Linux simulation stands: `:658` deletes `os.fchmod`, and the cell checks CRLF and
    Ctrl-Z bytes and the modes.
  - The new permission cell `:514` skips off POSIX: Windows reports only the read-only bit, so
    `0o600` and `0o644` read the same there.
  - The mode-in-fingerprint code is portable. Windows' `st_mode` is stable between two
    listings.
- **setgid directories.** A put-back's `os.chmod` of a launch mode carrying setgid can be
  silently dropped by the kernel for an owner outside the directory's group. The re-check now
  catches that and names the entry "could NOT be put back" (fail-closed). Before this iteration
  it counted as put back with a wrong mode.
- **What the mode in the fingerprint now names.**
  - A `chmod` of a symlinked entry's target is named, and is not put back: links are
    fingerprint-only, as in the unchanged #976 cell `test_evidence_provenance.py:727` (base;
    `:730` once the patch's `:703` hunk is applied).
  - A `chmod` of a Do-owned file already in the bundle now counts as a direct write, like a
    content change: it is taken out and replaced by the staged copy, or refuses if there is
    none.
- **Memory.** The same as v9: up to 64 MiB, plus up to 1 MiB per file read, in driver memory per
  Do.
- **Housekeeping.** Everything I wrote outside the 4 patched files is in the worktree's
  gitignored `.cache/pdca-920-v10/`, and none of it is in the patch:
  - gate logs;
  - a copy of the base `leaves.py`;
  - the temporary v9 index;
  - the v9→v10 scratch bundle.

  Nothing was written outside the harness roots in this Do, and nothing was deleted.
