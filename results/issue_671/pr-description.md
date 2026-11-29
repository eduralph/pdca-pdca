## Summary
**User impact:** when a review decides an issue is a duplicate of another one, `pdca cleanup --apply` closes it right away as "not planned". The issue then shows the wrong close reason, the closing comment never says which issue it duplicates, and if the reviewer wanted it kept open until some other work landed (say, until a related PR merges), it gets closed too early anyway.

This PR lets a brief record which issue it duplicates and when it may be closed. Cleanup then closes it as a duplicate, with a comment naming the other issue, and only once that condition holds. If anything is missing or unclear it reports and leaves the issue open.

Reported in [#671](https://github.com/eduralph/pdca-harness/issues/671).

## What to look at
The new decision is in `cleanup.py`: one function that decides whether a closed-without-a-fix bundle is a duplicate and whether it may be closed yet, and one that checks the close condition. The brief template gets two optional lines:

```
- **Duplicate of:** #N
- **Close when:** now | PR #M merged | #M closed
```

To try it: take an accepted bundle with an empty patch whose issue is still open, add those two lines to its `brief.md` (with `Close when: now`), and run `pdca cleanup`. The dry run shows `would: close as duplicate of #N`. With `Close when: PR #M merged` and that PR still open, the row instead says it is waiting on PR #M and does nothing, even with `--apply`.

The real `gh` command is `gh issue close <n> --reason duplicate --comment "…"`. It does not pass `--duplicate-of`, so GitHub records no link to the target. The comment names it instead (see the last part of Verification).

## Root cause
The "accepted, no fix, issue still open" row of `_plan_bundle` (`template/src/pdca_harness/cleanup.py:425-432` on `main` @ `43b112c`) always called `_close_issue(..., reason="not planned")`. It never looked at which close class the bundle took, and briefs had no field that could record a duplicate target or a close condition, so cleanup had nothing to check.

## Fix
- `cleanup.py:557`: inside the empty-patch branch, after the merged-PR and unreadable-PR checks, a new `_duplicate_row` runs first. It returns `None` for non-duplicates, so they fall through to the unchanged "not planned" row.
- `cleanup.py:374-437` `_duplicate_row`: a bundle is a duplicate if its brief has `Duplicate of`, or if its `close-disposition` marker is `duplicate`. The field counts whatever the marker says, because a hint such as `likely-close — duplicate of #463` writes the marker `likely-close`. It closes through `_close_issue(..., reason="duplicate", prefer_bundle_comment=False)` with a body it builds: any hand-written `tracker-comment.md`, then `Closed as a duplicate of #N.` This is the same pattern the split-parent row already uses (`cleanup.py:247-320`).
- `cleanup.py:330-371` `_close_condition`: returns met / wait / never / unknown. Only "met" closes. PR state is read with `_pr_state`, which now takes an optional `--repo` for a bare PR number (`cleanup.py:103-120`; existing callers pass a URL and their argv is unchanged). Issue state is read with `_issue_state`. A condition that names the issue itself counts as "never" and makes no `gh` call.
- Report-only, with a row that says what to do: no target, a target that is not a number or is the issue itself, no `Close when`, an unrecognized or unreadable condition, a condition not yet met, or one that can no longer be met (PR closed unmerged, issue closed as not planned).
- `template/templates/brief.md.tpl:98-103`: the two optional fields, with a short explanation each. Left as placeholders, they read as absent.
- Docs: the module docstring matrix (`cleanup.py:31-39`) and the cleanup table (`docs/07-crosscutting.md:1141-1142`).

## Verification
Line numbers are on `main` @ `43b112c` with this patch applied.

- **Claim:** a duplicate whose condition holds is closed once, as `duplicate`, with a comment naming `#N`.
  **Checked:** `cleanup.py:425-437` builds the body and calls `_close_issue(..., reason="duplicate", prefer_bundle_comment=False)`. Tests `test_close_when_now_closes_as_duplicate_naming_the_target`, `test_pr_merged_condition_closes_once_the_pr_is_merged`, `test_issue_closed_condition_closes_once_it_is_completed`, `test_tracker_comment_is_followed_by_the_generated_text`, and `test_likely_close_marker_with_a_duplicate_field_is_a_duplicate` each assert exactly one `issue close` with `--reason duplicate` and `#41` in the comment.
- **Claim:** cleanup makes no change while the condition is not yet met, and closes on a later run once it is.
  **Checked:** `cleanup.py:414-417`. Tests `test_open_pr_condition_waits_then_closes_once_merged` and `test_open_issue_condition_waits_then_closes_once_completed`.
- **Claim:** if anything is unknown, cleanup does nothing. This covers no condition, no target or a bad target, a self-reference, a condition that is unreadable or unrecognized, and one that can no longer be met.
  **Checked:** `cleanup.py:392-424` and `:338-371`. Tests `test_no_close_when_is_report_only_and_says_how_to_close`, `test_duplicate_marker_without_a_target_is_report_only`, `test_duplicate_target_that_is_not_a_number_is_report_only`, `test_unreadable_condition_state_is_report_only`, `test_unrecognized_condition_is_report_only`, `test_pr_closed_unmerged_needs_a_human`, `test_issue_closed_not_planned_needs_a_human`, `test_target_naming_the_issue_itself_is_report_only`, and `test_condition_naming_the_issue_itself_needs_a_human` all assert no mutating `gh` call under `--apply`.
- **Claim:** bundles that are not duplicates close as "not planned", exactly as before.
  **Checked:** the existing `test_complete_close_disposition_closes_not_planned` still passes. `test_wontfix_marker_without_a_target_still_closes_not_planned` checks the same thing. `test_template_placeholders_left_unfilled_still_close_not_planned` reads the real `brief.md.tpl` and checks that the unfilled placeholder lines do not turn a `wontfix` / `by-design` / `likely-close` bundle into a duplicate.
- **Test:** `template/tests/test_cleanup.py:627-855`, `class DuplicateClose` (19 tests). With the production changes reverted and the test kept, 18 of them fail on assertions, with no errors. The one that passes both ways is the `wontfix` guard, which pins existing behavior. With the patch, the full offline suite passes (2965 tests, 2 skipped) and the docs check passes.
- **Claim:** real `gh` accepts the command and sends the right request.
  **Checked:** I ran the production `cleanup.run` with the real `gh` 2.103.3, nothing mocked, against a local fake GitHub API. `gh` sent one `addComment` (`"Closed as a duplicate of #1."`) and one `closeIssue` with input `{issueId, stateReason: DUPLICATE}`. That is the same mutation the existing "not planned" close sends; only the enum value differs. A second run reported "all in sync" and sent nothing. Against the old code, the same run sent `NOT_PLANNED` and a comment without `#1`. GitHub's GraphQL schema has `duplicateIssueId` as optional, and many recent real duplicate closes on github.com have no linked target.
  **Not checked:** no live github.com write was made, so the server accepting this exact call is backed by the evidence above, not by a live run. If the server refused it, cleanup would report `close failed` and leave the issue open with the comment. On a re-run it would not post the comment again. It never closes the issue with the wrong reason.

Fixes #671
