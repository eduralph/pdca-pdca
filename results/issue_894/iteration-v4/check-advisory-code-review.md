# Advisory code review — issue 894 (refresh judged line by line)

Lens: correctness bugs the patch adds, plus reuse / simplification / efficiency. Cited
lines are on the patched target at `$PDCA_TARGET`. Gates: C4 shows red before the fix
and green after it, and T3 is green (`gate-logs/C4-verify.log`, `gate-logs/T3-suite.log`).

I checked the git output formats the new readers depend on against git 2.53 in scratch
repos inside this sandbox. `git diff-tree --stdin -r -c --root -z` prints each commit id
as its own NUL-ended item, then `:`/`::` records each followed by exactly one path. It
prints a merge's id even when the merge's combined diff is empty. So the record-driven
parser in `_changes` (`template/src/pdca_harness/integrate.py:2212-2235`) reads that
format correctly, and a file named like a commit id cannot be taken for a commit. I also
tried several equal-text cases (a base deleting its own `}` near a bundle's `}`).
`git blame` of the merge kept the bundle's line with the bundle each time, or the merge
conflicted first. I found no false refusal there.

## Findings

- NEEDS-HUMAN [human] — `template/src/pdca_harness/integrate.py:2325` and `:2334-2340`: a bundle whose PR got a follow-up commit that edits the bundle's *own* earlier line (a review fix-up, W2 rewriting W1's line), after the line already holds the older head, has its refresh dropped once the base merges that PR. On `before` the line is blamed to W1. On the merge and on the base it is blamed to W2, so W1's count drops 1→0. That counts as "lost", and the shared-commit check makes the same call. The warning then says "if origin/main changed issue_W's lines on purpose, delete the line…", which is wrong: no one outside the bundle changed anything. This follows from the brief's rule as written ("count per protected commit lower → drop"), so it is a policy question. Should a drop in one of a bundle's commits be offset by a gain in another commit of the *same* bundle? I worked this out from how blame assigns lines and did not run it end to end. It probably clears on its own once a carry pass merges W's newer head onto the line. Until then, one run loses the refresh and shows a misleading step. No test covers it.
- NEEDS-HUMAN [human] — `docs/07-crosscutting.md:1034-1049` documents a *second* accepted loss that the brief does not accept. The brief accepts exactly one (a reverted removal beside another base edit). The docs add a squash-merged bundle whose copy on the base is reverted, when the line also changed that file and the reverted line's text is elsewhere in the file. Squash is out of scope for stack mode (`integrate.SQUASH_STEP`), so this may be fine, but the brief's "never keeps a refresh on a guess" rule is being relaxed here, and that is a sign-off call.
- NEEDS-HUMAN [human] — `docs/07-crosscutting.md:1057-1060` and leg (vii-a): the refresh now *keeps* a base merge that brings in a non-UTF-8 file name. Before, that run raised inside the refresh. Now the bad name sits on the line, and the next `_keep_merge` / `_take_in_base` that lists it goes through the strict `_changed` (`integrate.py`, not touched per the brief). That raises `UnicodeDecodeError`, which is not an `IntegrationError`, so it is a traceback and not a warning. The patch moves the crash to a later fold instead of removing it. That matches the brief's scope (do not touch `_changed`), so this is a scope decision: accept it, or open a follow-up issue.
- `template/src/pdca_harness/integrate.py:2291-2292`: the cut-point + skip-set block (`_cut_point`, then `rev-list --first-parent base_ref --not cut`) is now the fourth copy. The others are at `:1921-1924`, `:2087-2089` and `:2758-2761`. A small `_line_scope(wt, tip, base_ref) -> (cut, since, skip)` helper would share it. Only this copy has the trailing `--`, so a file named like `base_ref` can still stop the other three. That is pre-existing and outside this diff, but a shared helper would fix it for free. Advisory only.
- `template/src/pdca_harness/integrate.py:2104-2115` vs `:2238-2253`: `_owner_tips` repeats `_owned`'s tip-reading loop, with one difference: it takes both the published tip and the merged head, not one or the other. `_owned` now wraps its single tip in a list (`:2113`) only to fit `_own_by_bundle`. That is fine, since `_owned` must keep today's behaviour for (viii). A comment at `:2113` saying the "one or the other" choice is kept on purpose would stop a later cleanup from merging the two loops and widening the change to `_take_in_base`/`_keep_merge`. Advisory only.
- `template/src/pdca_harness/integrate.py:2304-2305` (efficiency, minor): `rest` holds every non-first-parent base commit that earlier refreshes brought onto the line since the cut, and `_changes` diff-trees all of them. It is one git process, but on a long-lived line that has absorbed many base PRs the list grows with each refresh. It only runs when the merge changed something, and the bundle-ownership walk is already skipped when `rest` touches nothing (`:2310`). Fine for now; worth knowing if refreshes get slow.

No other correctness bugs found in `_raw`, `_raw_changed`, `_written` (including the gitlink branch, which `rev-list -n 1` handles through history simplification on the merge), `_changes`, `_lines_lost` or `_lost_note`. The child-1 tests this patch flips (`template/tests/test_flow_continued_line_refresh.py:351`, `:373`, `:400`, `:625`) match the new rule. They are not weakened copies of the old tests.

<!-- pdca:leaf-complete -->
