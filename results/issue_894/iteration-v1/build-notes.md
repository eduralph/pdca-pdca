# Build notes — issue 894 (stack-refresh-strict-line-level-work-guard)

Target: eduralph/pdca-harness @ main, built on the wave's folded base
`pdca-integration/main-r779a4b382b38` at `8268424` (child-1 #893 folded on `43b112c`), in
`$PDCA_WORKTREE=/home/eddie/pdca/pdca-harness.pdca-wt-l0`. Line numbers below are on that
tree with the patch applied unless marked "base".

## What changed

`template/src/pdca_harness/integrate.py`

- `_refresh_line` (:1841) no longer judges the refresh with `_undone_paths`. It calls the new
  `_lines_lost` (:1870) and, when that finds anything, resets the line (`_reset_line`, as
  before) and returns `_lost_note`'s text as the warning. Failure handling is child-1's:
  `IntegrationTreeError` / `_LineBroken` re-raise, a plain `IntegrationError` resets and
  drops with `_step_failed` (base :1868-1875). Child-1's special "came onto the line from the
  base, deleting the line loses nothing" branch (base :1879-1885) is gone: under the new rule
  a path only the base changed never counts, so that branch can't be reached.
- `_lines_lost` (:2201) — the judgement:
  1. `changed = _raw_changed(before, HEAD)`; none → keep.
  2. cut/chain/skip exactly as `_undone_paths` computes them (`_cut_point`, the base's
     first-parent chain since the cut; base :2094-2103).
  3. **Line work** = every commit reachable from a non-first parent of a merge on the line's
     first-parent chain, walking down without passing a skip commit or the cut (one
     `rev-list --parents before --not cut`, walked in memory). The refresh merges' second
     parents are on the base's first-parent chain (skip), so nothing the base brought in is
     line work; every bundle merge's second parent is the bundle head at fold time, so all
     its commits are. No line work → keep.
  4. `diff-tree --stdin -r -c --root --no-renames --name-only -z` over the line work gives
     which commit changed which path (`-c`: a merge counts only for paths it changed against
     every parent, which are exactly the lines blame can give a merge). Only paths in
     `changed` are kept. None → keep, with no blame run (brief Case 6).
  5. Per path: `_dropped_lines` = old-side ranges of `git diff -U0 -a --no-textconv
     --no-renames before HEAD -- :(literal)path`; `_blamed` = `git blame --porcelain -L …
     before -- path` (no `-M`/`-C`) on just those ranges, counted per line. Lines given to a
     line-work commit are lost → refuse. Else, if the path was changed cut→before and is
     back to cut content in HEAD (the `_undone_paths` test, computed with the raw reader) →
     refuse as a removal (ix).
  6. Only when something is found: names. Each owner with a publish record is read from its
     published tip **and** `merged.merged_head` (both when readable; base `_owned` takes one
     or the other, base :2125), walked with `_own_commits` and the same "held tip"
     subtraction `_owned` does. A lost commit no owner has → "folded work".
- `_own_by_bundle` (:2127) — the walk + held-tip subtraction lifted out of `_owned`
  (base :2130-2137) so both use one copy. `_owned` (:2097) now builds single-element tip lists
  and calls it; for one tip per name it does the same calls in the same order (`[t] != [tip]`
  ≡ `t != tip`; `any(...)` over one pair ≡ the single `_in_line`), so `_take_in_base`,
  `_keep_merge` and `_last_changed` behave as before (the two (viii) pins check the exact
  messages).
- `_raw` (:2146), `_raw_changed` (:2160), `_shown` (:2168): a byte-preserving reader
  (`surrogateescape`, `-z` where git has it). Names handed back to git as `str` args are
  `os.fsencode`d by `subprocess`, which gives the original bytes. Messages show bad bytes as
  U+FFFD. `_out` (:1985 base), `_changed` (base :2012) and `_undone_paths` are untouched.
- `_lost_note` (:2288) — the warning. Keeps child-1's shape (`<path> (<bundle>)`, "would
  remove X's work from <line>", "the line keeps that work") and gives the brief's step
  verbatim: "if {base_ref} changed {bundle}'s lines on purpose, delete {line} on origin once
  this run ends, then re-run: the re-run starts the line from {base_ref}, with that work as
  {base_ref} has it; if the change on {base_ref} was a mistake, put the lines back there,
  then re-run". Each path says "would lose N line(s)" or "would go back to how {base_ref} had
  it before the line changed it" (removal).
- `import re` added.

`docs/07-crosscutting.md` — the "both checks" sentence (:759-764) now says the carry's
refresh judges by line; the refresh's removed-work paragraph (:991-1007) states the rule and
the step; "Known limits of the refresh" (:1024-1046) replaces child-1's path-level limit with
the accepted false alarm (base edits/moves a bundle line on purpose; no rename detection), the
accepted loss (reverted removal beside another base edit of the same file), keeps that the
in-run fold check can still over-refuse, and rewrites the non-UTF-8 limit (see NEEDS-HUMAN
below). `lint_docs.py`: OK.

## Where I departed from the brief's letter, and why

1. **Protected set (b).** The brief defines unknown-owner work as "commits in cut..tip that
   are neither in the skip set nor reachable from `base_ref`". Taken literally, leg (xi)
   fails: `main` merged W with a merge commit, so W's commits ARE reachable from `base_ref`,
   and with W unreadable nothing protects them — the refresh would be kept and W's line lost.
   I used "commits a fold merged onto the line from a non-base side" instead (step 3 above).
   It contains the brief's set (any line commit not reachable from the base must have come in
   through a non-base merge on the chain — the refresh merges' other parents are base
   commits), and it adds exactly the bundle commits the base later merged, which (xi) and the
   brief's Case 4/Default rule require. What it leaves out matches the brief's Case 2: the
   cut point's history (below `since`), the base's first-parent chain (skip), a base merge's
   side and "another contributor's PR the refresh brought in" (only reachable through the
   refresh merge's base-side parent, which is skip). It also makes protection independent of
   reading any owner: owners are read only to name the bundle.
2. **"blame both tips and compare counts".** I blame only `before`, on just the lines the
   `before→HEAD` diff drops. Blame of HEAD gives a line unchanged from its first parent
   (`before`) the same commit, so the two differ only if a dropped line were re-credited to
   the same commit through the base side. Not crediting that can only refuse more, which is the
   policy direction. It also avoids a full-history blame of HEAD per path (blame cost grows
   with history; the diff + ranged blame is one diff and one ranged blame per judged path).
   Equal texts are counted per line, so (ii) is a count test, not a presence test.
3. **(vii) legs — see NEEDS-HUMAN below.** Driven differently from the brief's wording.
4. **(x)**: main's edit is 3 lines from W's, not adjacent. With an adjacent edit, the old code
   ALSO dropped the refresh, but for a different reason (W's rebased branch `h2` then
   conflicts with the refreshed line in the passes, `_left_off`), so the red leg would not
   have shown "refresh kept, line lost". 3 lines apart, the old code keeps the refresh with no
   warning (verified red for that reason), and the new code drops it naming W.
5. **(vii-b) "W added `w\xff.txt` with one line"**: I read it as W adding one line to that
   file (file on main first as `a/c`, W makes it `a/w/c`, main merges, reverts, edits `c`).
   A single-line new file that main merges and reverts goes back to "absent" = cut content,
   which the path check already catches; adding a line to an existing file is the case only
   line counting catches.

## Child-1 tests changed (brief: "change it in this patch and say which")

`template/tests/test_flow_continued_line_refresh.py`:
- `test_a_file_the_base_added_then_deleted_is_said_to_come_from_the_base` → renamed
  `…_does_not_cost_the_refresh`: it pinned the over-refusal (b) this child removes. Now: no
  warning, E built on a line with main's tip, tmp.txt gone, w.txt kept.
- `test_a_base_that_would_remove_work_drops_the_refresh_and_keeps_the_work`: the step text
  changed to the brief's (iv) step; the outcome assertions are unchanged.
- `test_a_path_whose_bundle_the_host_cannot_name_keeps_the_revert_steps`: "g.txt (last
  changed by" → "g.txt (folded work)", plus the new step. Outcome unchanged (dropped, g.txt
  kept).
- `test_a_failed_check_for_removed_work_puts_the_line_back`: it failed `_undone_paths`, which
  the refresh no longer calls. Now it fails `_cut_point` for the line as found (the first git
  read of both the old and the new check), so the same assertion holds on both trees.
- Module docstring line about the base-added file updated.

## Test — `template/tests/test_flow_continued_line_refresh_guard.py` (new, 14 cases)

Imports only modules (`integrate`; child-1's test module and the fixture are loaded by path).
Helper object: `cr.ContinuedLineRefresh()` (child-1's real-git + gh-stub harness), as that
module uses `sb.StackFoldGit()`.

Run (the same `unittest` invocation `engine/scripts/run-verify.sh` uses for `template/tests/*`):
`cd template && PYTHONPATH=src python3 -m unittest tests.test_flow_continued_line_refresh_guard`

- With the fix: `Ran 14 tests … OK`; together with child-1's module: `Ran 48 tests … OK`.
- Production hunks reversed (`git apply -R` of the `template/src` diff only), tests kept:
  `Ran 14 tests … FAILED (failures=8, errors=2)`. Red: (i)×2, (ii), (iii), (iv), (vi),
  (vii-a) and (vii-b) [both `UnicodeDecodeError` from `_changed` via child-1's
  `_undone_paths` in `_refresh_line` — errors, not import failures], (x), (xi). Green on both
  (as the brief says): (v), (viii)×2, (ix). Child-1's module on the old code fails exactly
  the three cases whose wording/behaviour this child changes.
- Full offline suite with the fix (`cd template && PYTHONPATH=src python3 -m unittest
  discover -s tests`, CONTRIBUTING.md:26): `Ran 2995 tests in 160.601s — OK (skipped=2)`.

### Refute-your-own-test

- **(a) Genuine red?** Yes. Reverted the production hunks and re-ran: 10 of 14 red, each
  for the brief's reason — (i)/(ii)/(iv)/(vi)/(x)/(xi): "0 != 1" warnings (refresh kept, line
  lost) or the wrong warning; (iii): the false "would remove … x.txt" warning printed;
  (vii-a)/(vii-b): `UnicodeDecodeError` raised. (x) was first red for a side reason; I moved
  the base edit so it is red because the refresh is kept (departure 4).
- **(b) Production path?** Yes. Every flow leg runs `flow._drive_and_act` → carry →
  `integrate.fold` → `_refresh_line` → `_lines_lost` against real git repos; only `gh`,
  the build/sign-off leaves and the PR-branch publish are stubbed (child-1's harness). (vii-a)'s
  second refresh calls `integrate.fold` with the carry's own arguments (`skipped={}`,
  `refreshed=set()`, the line's pushed tip), the same fold the flow's carry makes. The (viii)
  pins call `integrate.fold` directly, as `test_integrate_stack_bases` /
  `test_integrate_revert_via_branch` do.
- **(c) Fixture includes the fault?** Yes: each leg has the real revert / edit / squash /
  rewritten branch / missing publish.json + failing host on `main`, and the real non-UTF-8
  bytes (written with `hash-object`/`update-index` for (vii-a); via an `os.fsencode`d file
  name for (vii-b), checked back by `git show` with those bytes). One curation, stated
  openly: (vii-b) builds the earlier run's line by hand (the same `--no-ff --signoff` merges
  of W's and X's branches on main that the fold makes), because the fold itself cannot fold a
  branch with a non-UTF-8 file today (next section). The element under test — W's line in a
  non-UTF-8 file on the line, then reverted on main — is in the fixture.

## NEEDS-HUMAN

NEEDS-HUMAN brief defect: (vii-a) re-run 2 and (vii-b) cannot be met end to end under the brief's own scope — `_keep_merge` → `_undone_paths` → `_changed` (which the brief says must NOT change) raises `UnicodeDecodeError` first.

Evidence, from my first attempt that followed the brief's wording:
- (vii-b): the EARLIER run's fold of W (`_earlier` → `fold` → `_merge_published` → `_keep_merge`
  → `_undone_paths` → `_changed`) raises, because W's non-UTF-8 file is in cut..HEAD. So on
  this tree no bundle that touches a non-UTF-8 file name can be folded at all. That is not
  new (child-1 already documents a non-UTF-8 limit), but it means the brief's (vii-b) history
  cannot be produced by the harness.
- (vii-a): re-run 1 passes (refresh kept, no raise). Re-run 2 raises: the carry merges D's
  branch (published in re-run 1, not yet on the line) → `_keep_merge` → `_changed(cut, HEAD)`
  now lists `caf\xe9.txt`, which refresh 1 put among the line's changes since the cut.

So: with this patch the **refresh** never raises on a non-UTF-8 name, but **after a kept
refresh brings one in, every later merge of a bundle branch onto that line stops** in
`_keep_merge` (a crash with a traceback, not an `IntegrationError`). Before this patch the
refresh itself stopped on it, one step earlier, so this is not new exposure, but it moves.
I documented it under "Known limits of the refresh" in docs/07-crosscutting.md.

The follow-up that removes it is small (`_changed` reading through `_raw`), sketched here,
but it changes `_changed`, which the brief keeps out of scope, and the strings then reach
`_removed`/`_branch_removed` messages (which flow into hold texts and files written as
UTF-8), so it needs its own look:

```diff
 def _changed(wt: Path, old: str, new: str) -> list[str]:
-    out = _out(wt, "diff", "--no-renames", "--name-only", "-z", old, new,
-               what=f"the paths changed between {old} and {new}")
+    out = _raw(wt, "diff", "--no-renames", "--name-only", "-z", old, new,
+               what=f"the paths changed between {old} and {new}")
     return [p for p in out.split("\0") if p]
```
(+ `_shown()` around paths in `_removed` / `_branch_removed` messages, ~4 lines.)

Decision for the human: accept (vii) as covered here (refresh judged byte-safely, both legs
red→green through the production fold, the fold's own check left as the documented limit),
or ask for the `_changed` follow-up in this patch or a new issue.

## Other notes

- `_undone_paths`' `unread` parameter (added by child-1 for the refresh) now has no caller
  that passes it. Left as is: the brief says `_undone_paths` is not changed.
- `_lines_lost` asks the host (`merged.merged_head`) for every owner with a publish record,
  but only when it has found lost work to name. A kept refresh makes no extra `gh` calls.
- No formatter or commit hook is configured in the target (no ruff/black/pre-commit; CI runs
  docs lint, DCO, render checks). Lines kept ≤ 100 chars like the surrounding code;
  `docs/publishing/tools/lint_docs.py` → `lint_docs: OK`. The publish commit needs a DCO
  `Signed-off-by`.
- A scratch file `prod-only.diff.tmp` (the production-only diff I reversed for the red leg)
  was left in this bundle directory; it is not part of the deliverable. A suite log
  `.suite.log` was written at the worktree root; it is not in `patch.diff`.
