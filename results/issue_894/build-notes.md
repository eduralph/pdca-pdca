# Build notes — issue 894 (Do, after Re-plan 4)

Target: eduralph/pdca-harness, built on #893's folded result `2338783`
(`origin/pdca-integration/main-r081297d086a9`, this bundle's `stack-base` / `stack-base-tip`).
Every `path:line` below is on `2338783` unless it says "new" (a line in the patched file).
The patch touches `template/src/pdca_harness/integrate.py`, `docs/07-crosscutting.md`,
`template/tests/test_flow_continued_line_refresh.py` (#893's module), and adds
`template/tests/test_flow_continued_line_refresh_guard.py`.

## Precondition (checked before any edit; re-run at the end, same result)

`$PDCA_VERIFY_BASE` was unset in this session, so the worktree's base `2338783` was checked:

- `git grep -n "def _refresh(" 2338783` → `integrate.py:2177`. Present.
- `git log --grep "pdca-integrate: issue_893" 2338783` → `2338783 pdca-integrate: issue_893`. Present.
- `git log --grep "pdca-integrate: issue_894" 2338783` → nothing. Absent.
- `git grep "def _owners_work\|def _lost_work" 2338783` → nothing. Absent.

All hold, so the build went ahead.

## What changed, and why

### The refresh judgement (`_refresh`, `integrate.py:2177-2246`)

- **Judgement** (`:2214-2225`): `_undone_paths(...)` at `:2219` is replaced by the new
  `_lost_work(...)`. The `except IntegrationError: _reset_line(...)` at `:2220-2222` becomes
  `except BaseException as exc: _put_back_after(exc, lambda: _reset_line(...)); raise`. Any
  error after the merge now puts the line back at the passes' tip first (Scope **Error
  reset**, Case 11, leg (xxii)). `_put_back_after` (`:1115-1137`) already gives the contract
  needed: a reset that fails becomes `_LineBroken`, chained to the first error, so the fold
  still stops (`:2226-2227` re-raises it). A `^C` is never replaced. A plain
  `IntegrationError` still reaches `:2228-2230` and becomes #893's failed-step cause.
- **Warning** (`:2231-2239`): the removal cause is now `_lost_said(lost, base_ref)`. It gives
  one clause per kind of loss and per file. Each file is printed with `_shown` and the
  bundles whose work it held, else `folded work`. #893's step follows verbatim ("The line
  keeps that work. If … (revert the revert), then re-run. If the removal was meant, …
  without that work."). Then comes the way-out sentence, word for word as the brief gives
  it, with `{line}` = the branch. The conflict cause (`:2240-2244`) and the failed-step
  causes (`:2228-2230`, `:2245-2246`) are unchanged.
- **Docstring** (`:2186-2200`): the rule and its guarantee ("counts per file, never where a
  line sits") replace the path-level description. The two fixed limits (`:2196-2200`) are
  dropped, and the rule's own limits are listed.

### `_lost_work` and its readers (new, after `_undone_paths`, `integrate.py:2432`)

- **Folded work, part 1 (topology).** `_own_commits(wt, before, since, stops)` minus `chain`.
  `_own_commits` is `:2320-2338`, unchanged. `chain` and `cut` come from
  `_cut_point(wt, before, base)` (`:2297-2310`). `since` and `stops` are built as
  `_undone_paths` builds them (`:2393-2402`): `stops` is `base`'s first-parent chain since
  the cut. No publish record and no host read are needed.
- **Folded work, part 2 (`_owners_first`, new).** For each owner whose tip
  (`_owner_tips`) is an ancestor of `before`, the cut point comes from `_recorded_cut`. The
  owner adds `rev-list --first-parent <tip> --not <cut>`, minus `chain`. A refusal returns
  `(None, reason)`, so the owner adds nothing. A git failure (`_carries` → `_in_line` exit
  128, any `_out` failure) raises, so the refresh is dropped with the failed-step cause.
- **Judged files.** `_tree_diff(before, HEAD)` gives the files the merge changed, as bytes,
  with modes and ids. If nothing changed, the merge is kept. `_edits(folded, changed)` runs
  one `git diff-tree -r -z --no-renames --ignore-submodules=none -c --root --stdin -- <the
  changed paths>` for the commits. A file no folded commit changed is never judged. If no
  judged file is left, the merge is kept with no further reads (Case 12).
- **Per file.** For each folded commit that changed the file, every counted text is
  compared between the commit's version and each parent's. It was added when its count rose
  against EVERY parent, and removed when it fell against every parent. `-c` lists a merge
  only where it differs from every parent. Then:
  - `gone`: a text folded work added has a lower count after the merge than before.
  - `back`: a text folded work removed has a higher count after the merge.
  - `mode`: the commit's mode is not `000000`, the line as found has it, the merge result
    does not (deleted included), and it differs from every parent's mode (creation
    included).
  - `cut`: the file is not in `_tree_diff(cut, HEAD, paths=judged)`, i.e. it is back to its
    cut-point content. That is today's `undone` test, restricted to judged files.
- **Counted lines (`_counted`).** A line counts when it has a letter or a digit
  (`[^\W_]`), decoded as UTF-8 with replacement. A file that is not there has no lines. A
  gitlink is one line, its id. Any other file, binary included, is split at `\n`. Blobs
  come from one `git cat-file --batch` (`_blobs`).
- **Naming.** An owner is named when its own commits (`_owners_own`, exactly
  `_undone_paths`' rule) or its part-2 commits include a commit behind that kind of loss.
  For `cut`, any folded commit that changed the file counts.
- **Bounded reads.** Every read lists commits, or reads only the files the merge changed.
  Names go back to git as the bytes git printed (`_raw` with bytes argv,
  `:(literal)<bytes>`). `_pathspecs` chunks the pathspecs at 64 KiB per command line.
  Leg (xxi) pins both.

### One reader of owner tips, one refusal reader (Scope **Folded work**)

- `_undone_paths`' tip read and walks (`:2408-2423`) moved verbatim, in the same call
  order, into `_owner_tips` and `_owners_own` (new). `_undone_paths` now calls them. Its
  judgement is unchanged.
- `_member_cut_point` (`:1332-1412`): its five refusal decisions (`:1370-1412`) moved into
  `_recorded_cut` (new). It returns `(cut, None)` or `(None, (why, how))` and never raises
  for a refusal. A git failure inside `_carries` still raises. `_member_cut_point` builds
  the same message from `(why, how)`. Its text was the inner `refuse()` at `:1364-1368`, so
  it is byte-identical: I compared each f-string's concatenation by hand, and
  `test_integrate_stack_bases` / `test_flow_merged_prereq_on_line` stay green in the full
  suite.
- I did not catch `_member_cut_point`'s `IntegrationError`, as the brief says (`cause` is
  set on every instance, `:103-105`).

### Decoding, module-wide (Scope **Decoding**)

- `_git` (`:216-219`): `capture_output=True`, no `text`. The output is thrown away
  undecoded. Same signature and return.
- `_git_stderr` (`:222-227`), `_rev` (`:230-235`), `foreign_commit` (`:310-315`), `_out`
  (`:2286-2294`), `_own_change` (`:2651-2660`): read bytes, decode with `os.fsdecode`. That
  is surrogateescape, so it round-trips, which was #952's precedent.
- `_out` now wraps a new `_raw`. `_raw` returns bytes and takes `str | bytes` argv, so the
  refresh hands names back as git's own bytes. `_out`'s error message is unchanged.
- `_paths_added` (`:1051-1055`): bytes split, then `os.fsdecode`. The name then names the
  same file to `os.path.lexists` and to git.
- `_merge`'s conflict list (`:2473-2475`) is read with `-z`, as bytes, and each name is
  rendered by `_conflict_name` (new):
  - An ASCII name is rendered exactly as `git diff --name-only` printed it before: itself,
    or C-quoted where git's `quote.c` quotes it (control characters, `"`, `\`).
  - I checked this byte for byte against git 2.53 with a name holding a tab, `"`, `\`, a
    0x01 and a 0x7f (scratch probe): `identical: True`.
  - A non-ASCII name goes through `_shown`, which decodes with replacement and escapes
    non-printables. That fixes iteration 10's unescaped control characters.
- `_merge_over` (`:2498-2510`): `ls-files -u -z` parsed as bytes, and `update-index -z
  --index-info` fed bytes. A path goes back exactly as it came.
- `_removed` (`:2257`), `_branch_removed` (`:2282`), and the `what=` texts at `:2363` and
  `:2427` name a path through `_named` (new): an ASCII name verbatim, so today's wording is
  byte-identical, else `_shown`. So no surrogate from `os.fsdecode` reaches those texts.
  The conflict lists (`_conflict_name`, also what `_wave_holds` gets from `_merge`) never
  hold one either. The one text that can is `_git_stderr`'s, and only on stderr (see
  Alternatives). `_branch_removed`'s line was split in two to stay within 100 columns.
- After the patch, `integrate.py` has no `text=True` read of git output left (grep). Every
  `subprocess.run` of git reads bytes.

### Docs

- `docs/07-crosscutting.md:1183-1201`: now states the rule, folded work (both parts) and
  the guarantee, worded as in **Goal**. The removal cause now names each file per kind of
  loss. It adds the way out of the accepted false alarm, and that a non-UTF-8 or
  control-character name never stops a fold.
- `docs/07-crosscutting.md:1210-1222`: drops the three fixed limits (for the refresh). It
  keeps the per-path miss and over-refusal for `_keep_merge` / `_take_in_base`, and adds the
  five new limits from Scope **Docs**.
- Also updated to match: the module docstring `integrate.py:38-39` and `fold`'s `refresh`
  paragraph `:559-566`.
- After the final docs edit, I ran the checks CI runs (`.github/workflows/docs-check.yml`),
  with the link and ADR checkers taken from `2338783` as CI takes them from the base:
  - `docs/publishing/tools/lint_docs.py`: `OK`;
  - `.github/docs-check/docs_links.py`: 0 broken;
  - `.github/docs-check/adr_index.py`: 0 problems;
  - `render_site.py --check`: link audit OK.
- Every added docs line is ≤ 79 columns.

### Cited, unchanged

- **Where the refresh runs.** `fold` still calls `_refresh` at `integrate.py:799-803`, with
  `owners` built at `:677-680` (the fold's bundles and the batch's). It still prints the
  warning once, at `:819-820`, after the push.
- **Owner records.** `_published_ref` (`:247`) and `merged.merged_head` are read only
  through `_owner_tips`, as before. The `cut_from` that `_recorded_cut` reads is the one
  publish records (`publish.py:443-447`, `:513-514`).
- **Shared readers.** `_changed` (`:2313-2317`) is unchanged and is byte-safe through `_out`.
- **Path-level judgements left alone.** `_take_in_base` (`:2130-2174`), `_keep_merge`
  (`:1798-1827`), `_merge_published`'s `_in_line` return (`:1776-1777`) and
  `_undone_paths`' rule keep their judgement (Scope **Out of scope**). Only their reads
  changed: byte-safe, and names in their refusals through `_named`.

### #893's test module (`template/tests/test_flow_continued_line_refresh.py`)

- **Inverted case.** (iii-b) `test_a_removal_no_bundle_is_named_for_gets_the_same_step`
  (`:338-348`) is now `test_a_removal_of_a_fast_forwarded_bundles_work_names_it_and_gets_the_same_step`.
  - Its history: `_w_reverted_on_main(fast_forward=True)`, W's `publish.json` with
    `cut_from`.
  - Part 2 now makes W's own commit folded work, so the drop names W.
  - It now expects `would remove issue_W's work` and `w.txt (issue_W)` instead of
    `would remove folded work` and `w.txt (last changed by`.
  - The removal step and the three forbidden phrases are still asserted.
  - This is the brief's (xvii) behaviour applied to #893's own leg, and the only case of
    that module this change inverts.
- The module docstring line that cited `integrate._undone_paths` (`:10`) now says "loses
  none of the work folded onto the line (#894)".
- All 15 cases pass on the patched tree.

## Evidence

All runs use the C4 gate's own invocation:
`cd template && PYTHONPATH=src <instance venv python3.14> -m unittest tests.<module>`.
The full suite ran through the T3 runner `engine/scripts/run-suite.sh`, with
`PDCA_WORKTREE` set, under `timeout`.

### Red: production hunks reverted, tests kept (C4's method)

- **Method.** `git diff 2338783 -- template/src` was saved to the scratch dir and applied
  with `git apply -R`. Both modules were run, then the diff was re-applied.
- **New module:** `Ran 44 tests … FAILED (failures=23, errors=8)`. Every error is a
  `UnicodeDecodeError` raised in production reads, never an import failure:
  - (vii-a), (vii-b): `_refresh → _undone_paths → _changed → _out`.
  - (vii-c), (vii-d), (vii-e): `_refresh → _merge → _git`.
  - (viii-b) auto-merge and (viii-b) conflict: `fold → _merge_published → _merge → _git`.
  - (viii-c): `_keep_merge → _undone_paths → _changed → _out`.
- **#893's module:** `Ran 15 … FAILED (failures=1)`. The one failure is the inverted
  (iii-b): it still says `would remove folded work`.

| Leg | Brief expects today | Measured today (fix reverted) | Patched |
|---|---|---|---|
| (i) W, (i) X | red | FAIL: kept, no drop line | ok |
| (ii), (ii-b) | red | FAIL: kept | ok |
| (iii) | red | FAIL: re-run 2 dropped naming `x.txt (last changed by …` | ok |
| (iv) | red | FAIL: kept | ok |
| (v) | green | ok | ok |
| (vi) | red | FAIL: kept | ok |
| (vii-a)…(vii-e) | decode error | ERROR `UnicodeDecodeError` (sites above) | ok |
| (vii-f) | red | FAIL: kept | ok |
| (viii) ×2 (ASCII texts) | green | ok | ok |
| (viii-b) auto-merge | red (assertion) | **ERROR `UnicodeDecodeError`** in `_merge → _git` (see below) | ok |
| (viii-b) conflict | decode error | ERROR `UnicodeDecodeError` | ok |
| (viii-b) ASCII conflict texts ×2 | (unchanged wording) | ok | ok |
| (viii-c) | red | ERROR `UnicodeDecodeError` in `_keep_merge → … → _out` | ok |
| (ix) | red | FAIL: **dropped, but without the new way-out sentence** (see below) | ok |
| (ix-b) | red | FAIL: kept | ok |
| (x), (xi) | red | FAIL: kept | ok |
| (xii) | green | ok | ok |
| (xiii), (xiv), (xv) | red | FAIL: kept | ok |
| (xvi-a), (xvi-b) | red | FAIL: kept | ok |
| (xvi-c) | green | ok | ok |
| (xvi-d) | red | FAIL: kept | ok |
| (xvii) | red | FAIL: kept | ok |
| (xvii-b) | red | FAIL: kept, no warning (the path check never reads W's cut point) | ok |
| (xvii-c) | green | ok | ok |
| (xviii), (xviii-b) | green | ok | ok |
| (xix-a), (xix-b) | green | ok | ok |
| (xix-c) | green | **FAIL: dropped, but without the new way-out sentence** (see below) | ok |
| (xx) | green | ok | ok |
| (xxi) | green | **FAIL: `3960 not less than 1024`** (see below) | ok |
| (xxii) | red | FAIL: HEAD left on the merge commit, not the passes' tip | ok |

Each leg the table lists red is a real red: an assertion failure, or the decode error the
brief names. The legs the brief lists green are green, except the three below.

### Where the brief's table and the measurement differ (assertions kept as written)

- **(xix-c), expected green today, is red.** Today's path check does drop it. W's merge and
  revert leave `blk2.py` back at its cut-point content. But today's warning lacks the
  way-out sentence the brief requires in every removal drop, and `_dropped` asserts that
  sentence (`_ways_out`). So it is red on wording alone. The same is true of (ix), which the
  brief lists red: the drop happens today, and only the sentence is missing. I did not
  loosen either assertion.
- **(xxi), expected green today, is red: `3960 not less than 1024`.**
  - Today's `_undone_paths` runs `_changed(old, "HEAD")` and `_changed(old, before)`
    (`:2395-2396`).
  - That is `git diff --name-only -z` over the whole cut diff, twice.
  - Run B lists the 180 extra `w/fNNN.txt` names (11 bytes each with the NUL) twice:
    180 × 11 × 2 = 3960 bytes, exactly the measured growth.
  - So today's code already breaks the bound the brief says iteration 10 broke. No argv
    named a `w/` path today, so only the size assertion fails.
  - On the patched tree, run B's captured output is within 1 KB of run A's. The assertion
    passes, and so does the argv check.
- **(viii-b) auto-merge is red by the decode error, not an assertion.**
  - Iteration 10's version wrapped the fold in `try/except UnicodeDecodeError`, which is why
    it "passed either way", and why the brief measured it as an assertion failure.
  - The brief asked that this leg be closed, so the try/except is gone. The fold must
    return, and `_keep_merge` (spied, calling through) must have run for P.
  - With the fix reverted, `_merge → _git` raises `UnicodeDecodeError` on the "Auto-merging"
    output. The brief's falsifiability allows that cause ("an assertion failure or the decode
    error").

### Process note (an honest deviation)

The brief asked that the new legs be run on the unpatched base **before** the production
code was written. I wrote the production change first, then measured the new legs.
- **How I measured.** With the production hunks reverted (C4's red-leg method, above) and
  the test file unchanged. The test imports only modules, so this is the same measurement:
  base production code plus these tests.
- **What it found.** It showed the three differences above.
- **What I did not do.** No assertion was changed after the red measurement.

### The C4 gate itself

I ran pdca-pdca's `engine/scripts/run-verify.sh` with `PDCA_BUNDLE` and `PDCA_WORKTREE` set,
on the final `patch.diff`. I ran it twice, before and after a docs-only reflow, with the
same results:
- green leg: `Ran 15 tests … OK` (#893's module), `Ran 44 tests … OK` (the new module);
- red leg (production hunks reverted in place, tests kept): `Ran 15 … FAILED (failures=1)`,
  `Ran 44 … FAILED (failures=23, errors=8)`;
- verdict: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.

Afterwards the worktree's `git diff 2338783` was byte-identical to `patch.diff`, so the
gate's revert and re-apply left nothing behind.

### Green: patched tree

- `tests.test_flow_continued_line_refresh_guard`: `Ran 44 tests … OK`, with no skips
  reported.
- `tests.test_flow_continued_line_refresh` (#893): `Ran 15 tests … OK`.
- **Both again under `LC_ALL=C LANG=C PYTHONUTF8=0 PYTHONCOERCECLOCALE=0`** (filesystem
  encoding `ascii`, iteration 10's failing condition): `Ran 59 tests … OK`. Names go back to
  git as bytes, or as `os.fsdecode` strings that `os.fsencode` turns back into the same
  bytes, so no `UnicodeEncodeError` is left.
- **Reader probe** (scratch repo, not shipped). I called `_edits` / `_tree_diff` / `_blobs`
  directly on an evil merge (3-sided combined entry), a root commit (absent parent via
  `--root`), a file→symlink type change, a gitlink, and a name holding a tab and a newline.
  All parsed. `_tree_diff(paths=[])` read nothing.
- **Full T3 suite, final code** (`engine/scripts/run-suite.sh`, `PDCA_WORKTREE` set, under
  `timeout 1800`). This ran before a whitespace-only reflow of one paragraph of
  `docs/07-crosscutting.md`. The docs checks and C4 were re-run after that reflow; no test
  reads that file.
  - Driver suite: `Ran 3723 tests … FAILED (failures=1, skipped=4)`.
  - Root suite: `Ran 52 tests … FAILED (failures=1)`.
  - In both, the one failure is
    `test_leaf_workspace_admission … test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
    (`Lists differ: ['PATH'] != []`).
  - The root suite's failure is `test_render_then_slice`. It runs the rendered project's
    suite (`Ran 3723 … failures=1, skipped=28`), and that test is that suite's only failure
    too.
- **That failure was there before this patch.** I ran the same driver suite on the
  unpatched `2338783` before editing: `Ran 3679 tests … FAILED (failures=1, skipped=4)`,
  the same test, the same `['PATH']` diff.
  - 3723 − 3679 = 44, exactly the new module, so #893's module and loading it by path did
    not add or lose any test.
  - It checks the environment a publisher leaf's `git --version` is asked with, so it
    depends on this machine's `PATH`. This patch touches neither that test nor the code it
    checks.
  - I ran only the driver suite on the base, not the root suite. That the base's
    `test_render_then_slice` fails the same way is an inference: it runs this same
    template suite.

## Refuting my own test (forced)

- **(a) Genuine red? Yes.**
  - With the production hunks actually reverted (`git apply -R` of the production diff),
    the module goes red: 31 of 44 cases fail (23 assertion failures, 8 `UnicodeDecodeError`
    in production reads). #893's module goes red on its inverted case.
  - The 13 cases that stay green are the ones the brief lists green today (v, viii ×2,
    xii, xvi-c, xvii-c, xviii, xviii-b, xix-a, xix-b, xx), plus the two ASCII
    conflict-text pins, which are green by design (byte-identical wording).
  - Re-applying the hunks turns all 44 green.
- **(b) Production path? Yes.**
  - In every leg but (viii)–(viii-c) and (xxii), the judged run goes through
    `flow._drive_and_act` via #893's `_run` (`_drive` / `_again`). That means the real
    `integrate.fold`, the real `_refresh`, and real git on the `StackFoldGit` fixture (a
    bare origin, a primary checkout and its integration worktree). Only the build and
    sign-off leaves, `_publish_bundle` and `gh` are stubbed, as in #893's module. Some
    histories are set up with a real `integrate.fold` too: `_earlier_fold`, and (xviii)'s
    continuing fold.
  - (viii)–(viii-c) and (xxii) call the real `integrate.fold`.
  - (x) and (xi) change only what the `gh` stub answers for W: merged at `h1`, or HTTP 502.
  - The spies wrap only existing symbols and call through. (viii-b)'s spy on `_keep_merge`
    uses `wraps=`; (xvii-b), (xxi) and (xxii) spy on `subprocess.run` (`integrate.subprocess`
    is that module). The only exceptions are the injected faults.
  - `_no_bundle_merge` replaces `_keep_merge` with a mock, but only to assert it is never
    called in (vii); a call would fail the test.
- **(c) Fixture includes the fault? Yes.**
  - Each history commits the real fault on the fixture's `main`: the revert, edit, squash,
    cherry-pick, fast-forward, chmod, gitlink move or deletion, and names committed as raw
    bytes through `hash-object` / `update-index`.
  - (xvii-b) asserts its injected exit 128 was hit (`hit` non-empty) on W's recorded
    `cut_from`.
  - (xxii) asserts the merge ran and the injected error was raised exactly once
    (`(len(merged), len(hurt)) == (1, 1)`).
  - (xxi) asserts the refresh ran once and was kept. The 20 or 200 files are committed on
    W's branch through `update-index` before the earlier fold, so they are on the line. The
    red run's growth, 180 names × 11 bytes × 2 listings, shows that.
  - (x) asserts that W's branch really resolves to the rewritten `h2`
    (`refs/remotes/origin/fix/W` in the primary checkout, whose refs the fold's worktree
    shares), and that `h1` is not an ancestor of `h2`.
  - (xvii-c) really deletes `cut_from` from W's `publish.json`. It asserts there is no
    `host_ci_base`, that W was not published stacked (`mode` is `new-pr`), and that there is
    no stack-base record (`publish.read_stack_base` is empty).
  - The #893 (iii) warning quoted under Interpretations was captured from the patched tree
    with a scratch probe (in the worktree's ignored scratch dir, not shipped). The probe
    wraps #893's `_dropped` to print what it returns.

## Interpretations (where the brief left a choice)

- **(ii-b) "the tip D is built on".** Re-run 2 drives E with D's PR closed (iteration 10's
  `TWICE` batch, `_again`), so the asserted tip `b b b c c b a z` is the one E is built on.
  The same applies to (iii), (iv), (vi), (vii-a) and (xiv) re-run 2.
- **(x), (xi) "carried issue_W, issue_X".** W cannot be carried there: its tip is not the
  judged head, or it has no record. D depends on X alone, so the test asserts
  `carried issue_X`, as iteration 10 did.
- **(xvi-d) "a clause for run.sh's mode as well as its lines".** W both adds a line to
  `run.sh` and sets its executable bit. A mode-only W would have no lines to lose on a
  delete (and the file is not back to its cut content), so only a W that also adds a line
  can show both clauses.
- **(xvii).** "Set up as #893's (iii-b)" is the same move: `main` fast-forwarded to W's own
  commit, then reverted. It is done on (i)'s 12-line `shared.txt`, because (iii-b)'s
  one-line `w.txt` has no "other line of the same file" to edit. Batch `[W, X, D]`.
- **(xviii).** Different batches get different lines (#591), so both folds use batch
  `[X, W, D]`. The earlier run's fold of `[X]` starts the line at c0. A continuing
  `integrate.fold(cfg, [x, w], folded_this_run={TARGET: tip}, batch=XWD)` is "the run of
  `[X, W, D]` that folds W". The test asserts the line was continued (old tip below) and
  that c1 came in under W's branch.
- **(xviii-b)** reads "the same history, but main then reverts c1" as *instead of* the `m1`
  edit. A revert of c1 after `m1 = 2` would not apply.
- **(xxii)** is driven through `integrate.fold` directly, with `refresh=set()` and
  `folded_this_run={TARGET: old}`, as the carry calls it through `_fold_lines`
  (`flow.py:2893-2897`, which calls `integrate.fold` at `:2242-2247`). `flow`
  would catch the error (`flow.py:66`) and `_run` asserts there is no `Traceback`.
- **Mode on delete of a bundle-created file.** The rule's "creation sets a mode" plus "a
  merge that deletes the file loses it" means that a revert deleting a file a bundle
  created gets a `mode` clause besides `gone` and `cut`. #893's (iii) warning now says, for
  `w.txt`: "the lines put in w.txt (issue_W) would be gone or changed; the file mode set on
  w.txt (issue_W) would be lost or changed; w.txt (issue_W) would go back to how
  origin/main had it …". All of #893's asserted parts are still there. It is what the
  brief's rule says, if wordy.
- **ASCII names with a control character, in `_take_in_base` / `_keep_merge` refusals.**
  They stay byte-identical to today, as the brief requires for ASCII. A newline in such a
  name is printed raw there, as before.
  - The refresh's own warning escapes every control character (`_shown`).
  - The conflict texts C-quote ASCII names as git did.

## Alternatives weighed

- **`_git_stderr` decoding.** I used `os.fsdecode`, which round-trips, as the brief asks
  ("a decoding that round-trips"). `errors="replace"` would never carry a surrogate into a
  message. Today its only caller, `_would_be` at `:1023`, puts the text into a plain
  `IntegrationError` (`:1024-1026`). That error reaches `flow._refuse_unchecked`
  (`flow.py:409-440`), which writes a refusal record without the error's text and prints
  the text to stderr only. Stderr's `backslashreplace` cannot raise on a surrogate, so no
  change was needed.
- **Explicit `cause=` on `_raw`'s error.** I kept `_out`'s message and `cause` exactly as
  before. Adding one would change the text `rewritten_carried` / `flow._failure` report for
  every `_out` failure, outside this scope. The three new parse errors (`_entries`,
  `_edits`, `_blobs`) do set `cause` (#695's convention), so the refresh's failed-step line
  does not repeat "check that checkout".
- **Host reads.** `_owner_tips` asks `merged.merged_head` for an owner whose branch does not
  resolve, as `_undone_paths` always did. The brief requires part 2's tip "read as
  `_undone_paths` reads it" (`:2408-2415`). In `_lost_work` it runs whenever the merge
  changed any file, before anything is judged, because part 2 can add commits that change a
  file.
  - **Cost:** at most one `gh pr view` per batch owner whose branch is gone, only on a
    continued line whose refresh merge changed something.
  - (vi) pins that no host read happens when the owners' branches exist.
  - Deferring the read until after part 1 would not stay correct: a fast-forwarded owner's
    commits are only found through it.
- **Not done, but noticed.** `_take_in_base` (`:2159-2161`) and `_keep_merge` (`:1814`)
  still reset only on `IntegrationError`. The brief scopes the any-error reset to the
  refresh. Their reads are now byte-safe, which removes the decode errors that could reach
  them.

## Commit-readiness (target repo)

- **Formatter / linter.** The target configures none. `.pre-commit-config.yaml` has
  `forbid-machine-local-files` and gitleaks only. Every line of the three Python files is
  ≤ 100 columns, like the rest of `integrate.py`. All three compile (`compile()` on each
  file's source).
- **`forbid-machine-local-files`.** Its `files` regex matches none of the four paths. I
  checked each path against the regex copied from the config.
- **gitleaks.** I ran both hooks' commands against a temporary index (under the worktree's
  ignored scratch dir) holding `2338783` plus `patch.diff`, so the scanned blobs are
  exactly the ones a commit of this patch stages:
  - hook 1: `gitleaks git --pre-commit --staged --redact --ignore-gitleaks-allow` →
    `no leaks found`;
  - hook 2: `git cat-file blob ":0:$f" | gitleaks stdin --no-banner --redact
    --ignore-gitleaks-allow`, for each of the four files → `no leaks found` ×4.
  - **Caveats.** The local gitleaks is 8.21.2; the hook pins v8.30.1. There is no
    `.gitleaks.toml` in the tree, so both use the default rules. I did not run the
    installed hook wrapper itself (`.git/hooks/pre-commit` → `secret-guard-run` →
    pre-commit): pre-commit keeps its environments under the home directory, outside the
    roots this beat may write to.
- **Patch.** `patch.diff` applies cleanly to `2338783` (`git apply --cached --check` on that
  temporary index). Each file it produces hashes the same as the worktree's (`git
  hash-object`).

## State left behind (for the harness)

- **Worktree.** It holds the patch uncommitted, on the detached `2338783`. The new test
  file is staged as intent-to-add (`git add -N`), so `git diff 2338783` includes it.
- **Scratch.** Logs, probes and the temporary index are in `render-test-out/pdca-894-scratch/`,
  which `.gitignore` covers, so they are not in the patch. Nothing was written outside the
  worktree and this bundle, and nothing was deleted.
- **Bundle copy.** `test_flow_continued_line_refresh_guard.py` in the bundle is a
  byte-identical copy of the worktree's test file. It replaces iteration 10's copy.
- **No push, no PR.** None was opened, and none was marked ready.
