# Build notes — issue 894 (stack-refresh-strict-line-level-work-guard), Do

Target `eduralph/pdca-harness @ main`. The worktree is `$PDCA_WORKTREE` at `2338783`
("pdca-integrate: issue_893", the wave-0 fold of #893 onto `pdca-integration/main-r081297d086a9`).
That is the commit this bundle's `stack-base` and `stack-base-tip` name. `$PDCA_VERIFY_BASE`
was not exported to the Do shell, so the worktree's base is the base. Every `path:line` below
is on the patched tree. Base (`2338783`) lines are given as "base :N".

Outputs:
- `patch.diff`: 3 files, +1254/−69. It applies cleanly to a pristine `git archive 2338783`,
  and applying it reproduces the worktree files byte for byte (`cmp`).
- `template/tests/test_flow_continued_line_refresh_guard.py`: 32 tests, also copied into
  the bundle.
- This file.

## Precondition (brief, Falsifiability: "Stale line")

Checked before any edit and re-checked at the end. No STOP is needed.
- `git grep -E "def (_refresh_line|_lost_work)\b" 2338783 -- template/src` finds nothing.
- `git log --grep=issue_894 2338783` finds nothing.
- #893's re-planned refresh is on the base: `_refresh` at base :2177. It is judged by
  `_undone_paths` at base :2219, as the fold's LAST merge: the call at base :801-803 sits
  between the all-skipped `continue` (base :797-798) and the push (base :809-818). Its
  warning is printed after the push (base :819-820).
- The brief's "re-check against the real #893" therefore holds. The only wording that
  differs is #893's (iii) false warning, which reads
  `x.txt (last changed by <sha12> on <line>)` with `folded work`, as the brief predicted.

## What changed, and why

### `template/src/pdca_harness/integrate.py`

**`_refresh`** (`:2181-2251`): it now judges its merge with the new `_lost_work`
(`:2223`) instead of `_undone_paths` (base :2219).
- On a loss it prints #893's single line. The cause wording "taking it in would remove
  {work} from {line}: …" is kept, and #893's removal step is kept verbatim (`:2237-2241`).
- Added at `:2241-2244`: the brief's way out of the accepted false alarm, "If {base} only
  removed or changed its own copy of the same text, no bundle's line is gone: delete {line}
  on origin once this run ends, then re-run, and the re-run starts the line from {base}."
  It contains none of "loses no", "no bundle's work" or "came onto the line from".
- Conflict names are shown through `_shown` (`:2246`).
- Unchanged:
  - the conflict and failed-step cause wording;
  - the reset on a failed read (`:2224-2226`);
  - `IntegrationTreeError` and `_LineBroken` still stop the fold;
  - where the refresh runs (`fold` `:803-807`), the push, the print (`:824`), the dry-run
    plan and the carry.
- The docstring's "known limits" about the #673 per-path miss and the never-moving cut
  point are gone, because this fixes both.

**`_lost_work`** (`:2452-2541`): the brief's rule.
- Read order follows "kept with no further reads":
  - the files the merge changed, from one `diff-tree before HEAD` (`:2481`). If there are
    none, the merge is kept.
  - `_cut_point` (unchanged) and the base's first-parent chain since the cut (`:2484-2487`).
- **Folded work, part 1 (topology)**, `:2488-2489`: `_own_commits(wt, before, since, <the
  base's first-parent chain>)` minus the line's chain.
  - Walking from the line tip through its chain and every non-first parent, and stopping at
    the base's first-parent commits and at the cut's history, gives exactly the chain plus
    the brief's walk.
  - `_own_commits` is reused unchanged (base :2320, now `:2325`). `since` and the stop set
    are built as in `_undone_paths` (base :2393-2402).
- **Folded work, part 2 (option A)**, through `_owners_work` (`:2544-2575`). Owner tips are
  read exactly as `_undone_paths` reads them (base :2408-2415):
  - the published branch's tip in the checkout, else `merged.merged_head`, then
    `cat-file -e`;
  - for a tip that is an ancestor of the line as found (`_in_line(..., of=before)`), its
    `rev-list --first-parent tip --not cut`, minus the chain.
  - `own` is `_undone_paths`'s own-commit walk minus held tips (base :2416-2423), used for
    naming.
- The edits of the folded commits are read with ONE `git diff-tree --stdin -r -z -c
  --no-renames --ignore-submodules=none --root` (`_edits`, `:2626-2642`).
  - Only files the merge changed are kept. If none remain, the merge is kept.
  - `-c` lists a merge commit's path only where it differs from every parent, which is the
    brief's "against EVERY parent".
- Then ONE `diff-tree cut HEAD` for the "back to cut content" test (`:2497`), and ONE
  `cat-file --batch` for every blob involved (`_blobs`, `:2645-2666`).
- Per judged file (`:2507-2540`):
  - `_lines` (`:2669-2678`) counts line texts as bytes. Whitespace-only lines are skipped,
    an absent file has no lines, a gitlink is one line (its commit id), and a binary file is
    counted by byte lines.
  - A text a commit raised against every parent is "added", one it lowered is "removed".
    A mode it gave is a non-absent mode that differs from every parent's (`:2514-2523`).
  - The rule (`:2524-2533`):
    - **gone**: an added text has fewer copies after the merge than before it.
    - **back**: a removed text has more copies.
    - **mode**: the line has a mode folded work gave, and the merge result does not.
    - **cut**: the file is back to its cut-point content, i.e. not in `diff(cut, HEAD)`.
- Naming:
  - gone / back / mode name the owners of the commits whose text or mode is lost: their
    `own` walk, or their part-2 first-parent commits (xvii). Otherwise they say
    `folded work`.
  - cut is named exactly as `_undone_paths` / `_removed` name a path: own commits ∩
    `rev-list before --not cut -- :(literal)<path>`. Otherwise it says
    `last changed by <sha12> on <line>` (`:2533-2540`).
- Reads: a constant number, plus a few per owner, plus one `rev-list` per "cut" file. There
  is never one per folded commit (iteration-9 P3).

**Helpers** (`:2578-2706`):
- `_raw`: the bytes twin of `_out`. Same failure wording, so a failed read keeps child-1's
  failed-step cause.
- `_raw_entries`: parses raw `-z` output. A malformed entry raises `IntegrationError`
  (fail closed).
- `_tree_diff`, `_edits`, `_blobs`, `_lines`.
- `_refresh_lost` (`:2681-2697`): one clause per kind, from `_LOST` (`:2445-2449`), in the
  order gone, back, mode, cut. `work` is `"<names>'s work"` only when every reported file
  names a bundle, else `"folded work"`.
- `_shown` (`:2700-2706`): "replace" decoding, then every non-printable character escaped
  with `unicode_escape` (`\n`, `\t`, `\x1b`, ` `, …).

**Byte-safety** (brief Scope **Decoding**):
- `_git` (`:218-222`, base :216-219) no longer passes `text=True`. Its signature and return
  value are unchanged.
- `_merge` (`:2733-2754`, base :2459-2477) reads its conflict list with `-z` as bytes. Each
  name is worded by `_conflict_name` (`:2757-2774`):
  - a pure-ASCII name is rendered exactly as git printed it without `-z` (quote.c's C-style
    quoting of control characters, `"` and `\`; `core.quotePath` never affects ASCII), so
    the ASCII wording of every caller (`_merge_published`, `_take_in_base`, the trial
    merges, the refresh) stays byte-identical;
  - any other name is decoded with a replacement character: the change the iteration-9
    review accepted.
  - I checked this against real git: for 11 names (plain, space, tab, quote, backslash,
    DEL, `\x01`, newline, CR, BEL, ESC), `_conflict_name` over `diff --name-only -z` equals
    git's own `diff --name-only` output exactly.
- `_out`, `_changed`, `_undone_paths`, `_own_removals`, `_take_in_base` and `_keep_merge`
  are byte-identical to the base.

**Docstrings**: the module docstring (`:38-40`), `fold`'s `refresh` paragraph
(`:557-570`) and `_refresh` now describe the new judgement.

### `docs/07-crosscutting.md` (`:1183-1251`, replacing base :1183-1201 and :1210-1222)

- The rule is stated in place of the path check. The removal paragraph now says:
  - one clause per kind of loss;
  - the new way out;
  - names are read as bytes and printed escaped, on one line.
- Dropped, because this change fixes them for the refresh:
  - the #673 per-path miss;
  - the never-moving cut point;
  - the non-UTF-8 raise in the refresh.
- Added the brief's six limits:
  - the false alarm from the base's own copy;
  - whitespace-only lines;
  - a moved line counts as kept;
  - a moved file reads as removal plus addition;
  - an unreadable fast-forwarded owner;
  - a bundle cut from a newer base.
- Kept: the other folds still judge by path, from a cut point that never moves past a kept
  merge, and still read names strictly. So a non-UTF-8 name on a refreshed line can still
  stop a later bundle merge in `_keep_merge`.
- Docs gates are clean:
  - `engine/scripts/run-docs-check.sh`: lint OK; render plus link audit OK, 76 pages;
  - `.github/docs-check/docs_links.py`: 668 links, 0 broken;
  - `adr_index.py`: 16 ADRs, 0 problems.

## The test, and the red→green record

`template/tests/test_flow_continued_line_refresh_guard.py`, one test per leg.
- It loads child-1's module by path (`cr`) and drives its run helpers:
  `ContinuedLineRefresh._run` → `flow._drive_and_act` against real git (`StackFoldGit`
  through `cr.sb`). `gh`, the build leaf and publish are stubbed exactly as in #893's
  module.
- It imports only modules (`integrate`, `state`) and never a symbol this patch adds.
- "Dropped" (`_dropped`) is #893's `_dropped` plus:
  - every ways-out part, including the new sentence;
  - `flow: carried issue_W, issue_X (finished in an earlier run)`;
  - none of "a git step failed", "loses no", "no bundle's work", "came onto the line from".
  - #893's `_dropped` already checks ONE `refresh dropped` line naming the line, base and
    parts, and that main's tip is not below the line.
- Each drop leg also asserts that the tip D (or E) was built on IS the line as found, with
  W's and X's lines.
- "Kept" (`_kept`): no warning, and main's tip is below the tip the bundle was built on.

### Runs

- **C4** (`engine/scripts/run-verify.sh`, `PDCA_BUNDLE` and `PDCA_WORKTREE` set):
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  - Green leg: 32/32 OK.
  - Red leg (production hunks reverted, tests kept): 32 ran, 19 failures + 6 errors.
  - The verifier restored the tree, checked by `cmp`.
- **The first pre-fix run** (bare base, test file only) had three fixture bugs, fixed in
  the test before the table below:
  - `update-index --chmod` re-reads the work-tree file and so undid the `--cacheinfo`
    content in (xvi-a) and (xvi-b);
  - `update-index --force-remove` left an untracked file in the scratch clone in (ix-a).
  - The final table is the C4 red leg on the final test file.

| leg | test | today (patch reverted) | cause | brief listed |
|---|---|---|---|---|
| (i) W | `test_i_a_revert_of_w_…` | RED | refresh kept (no `refresh dropped` line) | red, kept ✓ |
| (i) X | `test_i_a_revert_of_x_…` | RED | refresh kept | red, kept ✓ |
| (ii) | `test_ii_a_reverted_line_of_repeated_text…` | RED | refresh kept | red, kept ✓ |
| (ii-b) | `test_ii_b_…cherry_pick…` | RED | re-run 2 kept | red, kept ✓ |
| (iii) | `test_iii_…bases_own_change…` | RED | re-run 2 prints the false removal warning `x.txt (last changed by … on …)`, `folded work` | red, other ✓ |
| (iv) | `test_iv_…refused_on_every_re_run` | RED | refresh kept | red, kept ✓ |
| (v) | `test_v_…beside_ws_lines…` | green | — | green ✓ |
| (vi) | `test_vi_…squash…` | RED | re-run 2 kept | red, kept ✓ |
| (vii-a) | `test_vii_a_…` | RED (error) | `UnicodeDecodeError` from `_refresh`→`_undone_paths`→`_changed`→`_out` | red, other ✓ |
| (vii-b) | `test_vii_b_…` | RED (error) | `UnicodeDecodeError`, same path. The brief listed "kept"; the raise comes first | red ✓ (cause differs) |
| (vii-c) | `test_vii_c_…quotepath_off` | RED (error) | `UnicodeDecodeError` from `_git` (merge output) | red, other ✓ |
| (vii-d) | `test_vii_d_…conflict…` | RED (error) | `UnicodeDecodeError` from `_git` | red, other ✓ |
| (vii-e) | `test_vii_e_…` | RED (error) | `UnicodeDecodeError` from `_git` | red, other ✓ |
| (vii-f) | `test_vii_f_…newline…` | RED | refresh kept | red, other ✓ |
| (viii) gone branch | `test_viii_a_gone_branch_…` | green | — (full message pinned) | green ✓ |
| (viii) bundle merge | `test_viii_a_branch_bringing_a_revert_…` | green | — (full message pinned) | green ✓ |
| (viii-b) conflict | `test_viii_b_…conflict_in_a_non_utf8_name…` | RED (error) | `UnicodeDecodeError` from `_git` | red ✓ |
| (viii-b) ASCII | `test_viii_b_…unchanged_for_an_ascii_name` | green | — | green ✓ |
| (viii-b) ASCII, git-quoted (added, see below) | `…_ascii_name_git_quotes` | green | — | (not listed) |
| (viii-b) auto-merge | `test_viii_b_…auto_merge…` | RED | the decode error raised in `_git` (asserted absent) | red ✓ |
| (ix) | `test_ix_a_reverted_removal…` | **RED** | dropped today, but without the new way-out sentence the brief requires of every "Dropped" | **listed green: differs** |
| (ix-b) | `test_ix_b_…` | RED | refresh kept | red, kept ✓ |
| (x) | `test_x_…rewritten_branch…` | RED | refresh kept | red, kept ✓ |
| (xi) | `test_xi_…no_record…` | RED | refresh kept | red, kept ✓ |
| (xii) | `test_xii_…whitespace…` | green | — | green ✓ |
| (xiii) | `test_xiii_…own_copy…` | RED | refresh kept | red, kept ✓ |
| (xiv) | `test_xiv_…` | RED | its first refusal never comes (kept) | red, other ✓ |
| (xv) | `test_xv_…submodule…` | RED | refresh kept | red, kept ✓ |
| (xvi-a) | `test_xvi_a_…` | RED | refresh kept | red, kept ✓ |
| (xvi-b) | `test_xvi_b_…` | RED | refresh kept | red, kept ✓ |
| (xvi-c) | `test_xvi_c_…` | green | — | green ✓ |
| (xvii) | `test_xvii_…fast_forwarded…` | RED | refresh kept | red, kept ✓ |

Every red is an assertion failure or the decode error. None is an import failure. No
assertion was loosened to make the table hold.

#893's module (`template/tests/test_flow_continued_line_refresh.py`) passes on the
patched tree with **no case changed**: 15/15. Its (iii) and (iii-b) still hold:
- (iii) still reads "would remove issue_W's work … w.txt (issue_W)".
- (iii-b) still reads "would remove folded work … w.txt (last changed by …", now beside a
  gone clause that names W through its first-parent commits. None of the forbidden phrases
  appears.

## Deviations and brief conflicts (for the human at sign-off)

1. **(viii-b) auto-merge cannot be fully green without changing `_changed`, which the brief
   forbids.**
   - The brief asks "P merges onto the line, and its content has both changes". With the
     byte-safe `_git`, P's merge itself now succeeds. Then the fold's own check of that
     bundle merge runs:
     `_merge_published` → `_keep_merge` (`:1802`) → `_undone_paths` → `_changed` → `_out`
     with `text=True`.
   - `_changed(cut, HEAD)` lists `n\xff.txt`, because both sides changed it, so that check
     raises `UnicodeDecodeError`. Measured on the patched tree: the frames are
     `fold:725 → _merge_published:1788 → _keep_merge:1817 → _undone_paths:2402 →
     _changed:2320 → _out:2293`. The integration worktree's HEAD is the merge commit with
     `p1…q5`, and nothing is pushed.
   - Any auto-merge needs the file changed on both sides, so `_changed` always lists it.
     No fixture avoids this.
   - The brief also says, elsewhere: "`_out`, `_changed`, `_undone_paths` and
     `_own_removals` are NOT changed"; "Do not make `_changed` byte-safe"; and "A later
     `_keep_merge` … still reads strictly (documented limit)". Those three cannot all hold
     together with "P merges onto the line".
   - What the test pins instead, honestly: the merge's own reads never raise (`_git` and
     `_merge` are asserted absent from any traceback), the merge commit has both changes,
     and `HEAD^2` is P's tip. A decode error, if one comes, must come from `_keep_merge`'s
     strict read, which the docs list as a limit.
   - The way to make the brief's sentence fully true is a byte-safe `_out` / `_changed`.
     That is about 3 lines (decode `-z` output with surrogateescape), but it changes
     `_take_in_base` / `_keep_merge` and so is out of this scope. **Human decision:**
     accept as documented, or file a follow-up.
2. **(ix) is red today, though the brief lists it green.** The brief's "Dropped" requires
   "the ways out (Scope, Warning)" on every drop, and those now include the new sentence.
   The assertion is kept.
3. **(vii-b): the cause differs.** It raises `UnicodeDecodeError` today, before "kept" could
   show. It is red either way.
4. **(x) and (xi) carry only issue_X.** The carry refuses W itself before the refresh:
   - in (x), W's branch tip h2 is not the PR head the host reports (h1, #653);
   - in (xi), there is no publish record ("no PR with a pushed branch on record", asserted
     in (xi)).
   - So D (`Depends on: X` there) builds on X, and those two legs assert `carried issue_X`.
     W's line is still asserted kept on the built-on tip, and the warning says
     `folded work` and not `issue_W`.
5. **Legs with two re-runs** ((ii-b), (iii), (iv), (vi), (vii-a), (xiv)) use batch
   `[W, X, D, E]`.
   - D is COMPLETE after re-run 1, so re-run 2 drives E (`Depends on: W, X`).
   - D's PR is set CLOSED first, so the carry carries W and X alone, exactly as in
     re-run 1.
   - "The tip D is built on" in re-run 2 is read as E's.
6. **Added leg: (viii-b) ASCII name git quotes** (`a\tb "c".txt`).
   - It is green today and green after. With a bare `-z` decode in `_merge` it goes red
     (checked by patching `_conflict_name` to a bare decode: 1 failure).
   - It pins the brief's "ASCII wording stays byte-identical" for names with a control
     character or `"`, which a plain `-z` read would have changed.
7. **Extra assertions beyond the brief's text:**
   - each named leg also asserts that the bundle whose work was NOT lost is not named
     ((i), (ii), (ii-b), (vi), (vii-b), (xvi-a), (xvii) assert no `issue_X`);
   - (i), (ix-b), (xvi-a) and (xvi-b) pin the exact clause for each kind of loss;
   - (vi) asserts no `gh` call while `_refresh` runs, through a spy around the real
     `_refresh`.
8. **(vii): the `_keep_merge` spy never fired.** No STOP is needed:
   `mock.patch.object(integrate, "_keep_merge")` is held around each (vii) re-run, then
   `call_args_list == []` is asserted.
   - (vii-b), (vii-d) and (vii-e) build the earlier run's line by hand (main, then each
     branch merged signed off, as the fold does). The real earlier fold would run
     `_keep_merge` → `_changed` on W's non-UTF-8 branch and raise. That is the same
     out-of-scope limit as item 1.

## Design choices, and rejected alternatives with their cost

- **Naming per lost text, not per file.** (i) X-case says "naming X". Naming every bundle
  that touched the file would name W and X in both (i) cases and misdirect "re-issue
  without the bundle whose work it is". The cost is one set of commits per text (`added` /
  `removed` dicts), with no extra git reads.
- **The cut clause keeps `_undone_paths`' naming; part-2 naming is used only for
  gone/back/mode.** Using part-2 naming in the cut clause would make #893's (iii-b) say
  `w.txt (issue_W)` and "issue_W's work", breaking 2 of its assertions ("w.txt (last
  changed by", "would remove folded work"). The brief requires (iii-b) to pass unchanged.
- **No mode clause for a file the merge deletes when another clause already names it.** By
  the brief's rule every file a bundle created has a "mode it gave". Without this
  suppression, #893's (iii) would read three clauses for one deleted file ("lines put in
  w.txt …; the file mode set on w.txt …; w.txt … would go back …"). A mode-only loss of a
  deleted file is still reported, because no other clause names it. The drop decision is
  unaffected: a lost mode always drops. **Human: say if you want the literal reading,
  which is a one-line change at `:2532`.**
- **One `diff-tree --stdin` with no pathspec,** rather than per-commit reads (iteration-9
  P3: N folded commits meant N subprocesses) or a pathspec-limited diff-tree.
  - A pathspec list puts one argv entry per judged file. Each name also needs
    `:(literal)` magic and bytes→surrogateescape handling.
  - Filtering in Python costs only the raw-output volume of the folded commits (about
    100 bytes per changed path).
- **The owner-tip read is duplicated** (`_owners_work` `:2554-2569` ≈ `_undone_paths`
  base :2408-2423, 16 lines) rather than shared. Sharing needs an edit to `_undone_paths`,
  which the brief forbids.
- **`_conflict_name`'s emulation of git's quoting (17 lines)** rather than a bare "replace"
  decode (1 line). The bare decode changes the wording of the in-run folds' and trial
  merges' messages for ASCII names with `"`, `\` or a control character. A newline name
  would then split a wave fold's conflict message across lines. The brief says these
  callers get "a crash removed and nothing else".
- **Not used:** `git blame`, position-based hunks, and message classification (brief).

## Observations (not legs of the brief; for the human)

- **The base fast-forwarded onto the line tip itself.**
  - Then `_cut_point` returns `(tip, [])`, nothing is folded work, and a base revert of
    bundle work would be kept.
  - #893's `_undone_paths` had the same hole (cut = tip, so nothing is undone).
  - This needs someone to push the integration line itself to main, which is unusual. The
    brief's legs do not cover it.
- **Owner tips are now read whenever the merge changed a file.** `_undone_paths` read them
  only once it had found a removal.
  - An owner whose branch does not resolve in this checkout costs one `gh pr view` per
    refresh (`merged.merged_head`). That covers a merged and deleted branch, or a bundle
    of another target in a multi-target batch.
  - Tests with existing branches make no `gh` call ((vi) asserts this).
- **`_git_stderr` (`:225`) still uses `text=True`.** It is out of scope (it reads
  `git apply`'s stderr for `_would_be`) and is not on any path these legs drive.

## Refuting my own test (recorded)

- **(a) Genuine red? Yes.**
  - `run-verify.sh` reverted the production hunks (`integrate.py`; docs are
    non-behavioural) and kept both tests: 25 of 32 red (19 assertion failures, 6
    `UnicodeDecodeError`s), table above.
  - The 7 that stay green are the brief's "green today, pinning no change" legs plus my
    ASCII-quoted pin: (v), (viii)×2, (viii-b) ASCII ×2, (xii), (xvi-c). Each binds
    behaviour that must NOT change.
  - With the patch, 32/32 green.
- **(b) Production path? Yes.**
  - Every refresh leg drives `flow._drive_and_act` → the real carry → real `integrate.fold`
    → real `_refresh` → real `_lost_work`, on real git (bare origin, primary checkout,
    scratch clone).
  - Only `gh`, `_drive_wave` and `_publish_bundle` are stubbed: child-1's helpers, as in
    #893's module.
  - (viii) and (viii-b) call the real `integrate.fold`.
  - The only patches of production code:
    - a `_keep_merge` spy in (vii), asserted never called, so it replaces nothing that
      runs;
    - a pass-through spy around `_refresh` in (vi) (`side_effect` calls the real one).
- **(c) Fixture includes the fault? Yes.**
  - The faults are all real git, not curated:
    - each drop leg's base really reverts or edits on origin/main (`git revert`, real
      commits);
    - non-UTF-8 names are committed as raw bytes with `hash-object` / `update-index`
      ((vii-a) asserts the bytes are in main's tree);
    - `core.quotePath=false` is set in the fold's real checkout;
    - the gitlink carries `.gitmodules` `ignore = all`, which hides it from a plain diff;
    - mode-only and created-executable commits;
    - main is really fast-forwarded to W's commit ((xvii) asserts `main == fix/W` before
      the revert);
    - the rewritten branch is really force-pushed ((x) asserts W's branch resolves to h2
      in the fold's checkout).
  - The fixture never leaves out the losing commit: the line as found holds W's work in
    every drop leg, and each leg asserts it is still there on the built-on tip.

## Suites and hooks

- `engine/scripts/run-suite.sh` (T3, `PDCA_WORKTREE` set) on the final code:
  - driver suite: 3711 tests, 1 failure;
  - root suite: its render slice (3711 inner tests) has 1 failure, which fails the outer
    `test_render_then_slice`.
  - The single failure, in both, is
    `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
    (`['PATH'] != []`). It **fails identically on the unpatched base** (run from a
    `git archive 2338783` copy). It is environmental (this shell's PATH) and has nothing to
    do with `integrate`.
- An earlier full run, made while a name collision was in the tree, showed 177
  `TypeError: _lost() takes 2 positional arguments`.
  - My new wording helper was first called `_lost`, which redefined the existing
    `_lost(repo, name, ref, tip, line, …)` at `:1542`, called from `:1289` and `:1587`.
  - I renamed it `_refresh_lost` and checked every new module-level name against the base
    (`_ABSENT`, `_GITLINK`, `_LOST`, `_RAW_DIFF`, `_C_ESCAPES`, `_lost_work`,
    `_owners_work`, `_raw`, `_raw_entries`, `_tree_diff`, `_edits`, `_blobs`, `_lines`,
    `_shown`, `_conflict_name`, `_refresh_lost`): none exists on `2338783`.
  - The final run has 0 errors.
- Also run directly: the new module plus #893's, 47/47 OK. #893's module alone: 15/15.
- Commit hooks (`.pre-commit-config.yaml`; there is no formatter):
  - forbid-machine-local-files: no changed path matches;
  - gitleaks: the local `gitleaks` 8.21.2, the hook's own `gitleaks stdin --no-banner
    --redact --ignore-gitleaks-allow`, finds nothing in all 3 files. The hook pins
    v8.30.1; I could not run that version offline, and its staged-blob variant needs the
    files staged, which is not Do's step.
  - The target's CI runs no Python linter. An AST pass found no unused import or new name.
- Nothing was pushed and no PR was opened. Scratch work is under the worktree's
  gitignored `.cache/` (probes, a base copy, run logs) and the harness reclaims it.
