# Advisory code review: issue 1148 (template-integration-release-candidate-rule)

Lenses: correctness bugs the patch introduces, and reuse / simplification / efficiency. Both are judged against the target repo's review rubric. The patch is two prose hunks and touches no code or tests. This follows the iteration-4 sign-off: tests reverted, docs-only.

**Result: no findings on either lens. Nothing NEEDS-HUMAN from this review.**

What I checked, with locations on the patched target:

- **Wording matches the brief.** `template/docs/INTEGRATION.md.jinja:27-33` adds `Release-candidate rule:` (TODO / none) and `Live lines:` (TODO) after `Master-vs-maintenance rule:` (`:26`). They use the same `- **Label:** TODO (…)` shape. The wrapped continuation lines are indented two spaces, which keeps them inside the same list item. The template has no Jinja syntax in the new text, so nothing new can break the render. T3 passed (`gate-logs/T3-suite.log`: 3928 tests OK), and so did host-ci-docs and T2.
- **Agrees with §Maintenance.** `template/PCDA/quality-cycle/05-repository-integration.md:58` sends the live-lines update through Act as an A6 append-only act-log entry, "never a mid-cycle edit". That matches §Maintenance at `:181-187`, which this patch does not edit. "§Maintenance below" points to a real heading below it.
- **Guidance and prompt are consistent.** In the guidance, the candidate rule is conditional ("if the project tests release candidates", `05…md:57`), and the template prompt offers `TODO / none`. Live lines are unconditional in both places (plain `TODO`). The text stays neutral on when a release branch is created ("a release or candidate branch is created"), so it does not contradict ADR-0020 §4.
- **No consumers to update.** No `*.py`, `*.sh` or `*.jinja` file outside the template parses the §2 labels. I searched for `Master-vs-maintenance`, `Per-area branch map` and `Branch-target rules`, so the new labels need no parser or test change. No new `pdca.toml` key is added, so `template/pdca.toml.jinja` does not need to change under the rubric's template-in-step rule. Each file exists only once (`find`), so no other copy has to be kept in sync.
- **Reuse / simplification:** none applies. The patch is prose only and copies the existing prompt shape. The two bullets in `05…md:57-58` are long single lines, but that matches the style of the bullets around them.
- **C4 is UNVERIFIABLE (exit 77).** For a docs-only bundle, the brief and the iteration-4 sign-off record this as the accepted path, judged by reading (INTEGRATION §4). I am not raising it again.

<!-- pdca:leaf-complete -->
