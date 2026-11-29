# Result — issue 671 / cleanup-closes-a-duplicate-as-a-duplicate

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: `pdca cleanup --apply` closes every COMPLETE close/no-fix bundle's open issue at once as **not planned**: an empty `patch.diff` takes the row at `template/src/pdca_harness/cleanup.py:425-432` (`_close_issue(..., reason="not planned", ...)`). It does not look at which close class the bundle took (the `close-disposition` marker, `state.CLOSE_MARKER`, `template/src/pdca_harness/state.py:45`, written by the driver from the brief's Disposition hint, `driver.py:222-249`). So a bundle closed as `duplicate` is closed with the wrong reason ("not planned" instead of GitHub's `duplicate`), its comment does not name the issue it duplicates, and any condition the human attached at Plan is ignored. Two real cases: bundle issue_624 was to be closed only once #652's PR merged (`results/issue_624/brief.md`, pdca-pdca), and bundle issue_630 left the close to the human. Cleanup would have closed both at once. Neither bundle records its target or its condition in a form the driver can read, so cleanup has nothing to check.
- Success criterion: A brief can record two new optional fields, read with the existing brief field parser (`brief.field`, `template/src/pdca_harness/brief.py:122`):
  - `- **Duplicate of:** #N` (the issue this one duplicates; `N` or `#N`),
  - `- **Close when:** <condition>`, where the condition is one of: `now` (close at the next `--apply`), `PR #M merged` (the tracker repo's PR M has state MERGED), or `#M closed` (the tracker repo's issue M has state CLOSED with `stateReason` COMPLETED).
  The duplicate row applies to a COMPLETE close/no-fix bundle (empty patch) whose tracker issue is OPEN and which EITHER has a `Duplicate of` field (whatever its `close-disposition` marker says: a hint such as `likely-close — duplicate of #463` writes the marker `likely-close`, `config.py:542-553`, `:21-27`, and must still be handled as a duplicate) OR whose `close-disposition` marker reads `duplicate`. For such a bundle `pdca cleanup` behaves as follows (each case pinned by a test driving `cleanup.run` with the `CleanupBase` fake `gh` of `template/tests/test_cleanup.py:49-116`):
  (1) **`Duplicate of` set, `Close when` met** (`now`; or `PR #M merged` with PR M MERGED; or `#M closed` with issue M CLOSED/COMPLETED): under `--apply` it makes exactly one `gh issue close` call for the issue whose argv carries `--reason duplicate` (not `not planned`) and a `--comment` body that names `#N`. Without `--apply` the row is a `would:` line naming `#N`. One sub-case writes a `tracker-comment.md` in the bundle: the posted body is that hand comment followed by the generated text, and still names `#N` (build the body yourself and call `_close_issue(..., prefer_bundle_comment=False)`, as the split-parent row does, `cleanup.py:300-308`).
  (2) **`Duplicate of` set, `Close when` not yet met** (`PR #M merged` with PR M OPEN, or `#M closed` with issue M OPEN): no `gh issue comment` or `gh issue close` call is made, even under `--apply`, and the row's text names the condition that is not yet met. The same row, once the fake reports PR M MERGED (or issue M CLOSED/COMPLETED), closes as in (1).
  (3) **`Duplicate of` set, `Close when` can no longer be met** (PR M CLOSED unmerged, or issue M CLOSED with `stateReason` NOT_PLANNED, i.e. the work it waited on was descoped): report-only, no mutation under `--apply`, and the row says the condition can no longer be met and needs a human decision.
  (4) **`Duplicate of` set, no `Close when`:** report-only (the issue's "when no condition is recorded for a `duplicate`, reports it and does not close it"); the row names `#N` and says to add `Close when: now` (or a condition) to close it.
  (5) **Marker `duplicate`, no `Duplicate of`** (or a value that is not an issue number): report-only, and the row says the duplicate target is not recorded and how to record it.
  A condition whose state `gh` cannot read, or a `Close when` value that matches none of the three forms, is report-only too (never a close). A bundle with neither a `Duplicate of` field nor a `duplicate` marker (`wontfix`, `likely-close`, …) and the DISCONTINUED row still close as `not planned` exactly as today (the existing `test_complete_close_disposition_closes_not_planned`, `test_cleanup.py:356-362`, stays green).
  Pre-fix, (1) fails (the close carries `not planned` and no `#N`), and (2)–(5) fail (a close is made). That is the RED.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: Make the open-issue COMPLETE close/no-fix row of `cleanup._plan_bundle` (`cleanup.py:425-432`) honour a `duplicate` close per the criterion: read `Duplicate of` / `Close when` from the bundle's `brief.md`, check the condition against the tracker repo cleanup already resolves (`repo`) with `_pr_state` / `_issue_state`, and close through the existing `_close_issue(..., reason="duplicate", prefer_bundle_comment=False)` (so one `gh issue close --reason duplicate --comment <body>` call; do NOT use `--duplicate-of`), or report. Add the two optional fields to `template/templates/brief.md.tpl` (next to `Disposition hint`, line 89) with a one-line explanation each. Update cleanup's module docstring matrix (`cleanup.py:29-34`) and the cleanup table in `docs/07-crosscutting.md:860-871`. / out of scope: other close classes with no `Duplicate of` field (they keep `not planned`); DISCONTINUED bundles; the split-parent row; issues already closed; writing these fields into any existing bundle (issue_624 / issue_630 are pdca-pdca records, not this repo); the planner role prompt (`template/agents/planner.md` — a prompt change is a human-only item, INTEGRATION §4); a minimum `gh` version check.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — N/A — close disposition (no patch to verify)
- C3 Change: none — patch.diff
- C4 Verification (red→green): none — N/A — close disposition (no patch to verify)
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — N/A — close disposition (no patch to verify)
- T2 Shape: none — N/A — close disposition (no patch to verify)
- T3 Runtime: none — N/A — close disposition (no patch to verify)
- T4 Contribution: none — N/A — close disposition (no patch to verify)
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

# Advisory review — SKIPPED (builder-declared external dependency confirmed, #341)

The builder declared an unmet external dependency in build-notes.md and the claim was CONFIRMED deterministically (the named [[doctor.checks]] row's detect cmd exited non-zero), so the Check beat was not spent adjudicating a patch already stated to be unverifiable. Gates are recorded N/A; no reviewer or adversary ran. The bundle is resumable.

- NEEDS-HUMAN — External dependency `sandbox-gh-issues` confirmed absent (detect cmd `test -s "$HOME/.config/pdca/sandbox-gh-token" && GH_TOKEN="$(cat "$HOME/.config/pdca/sandbox-gh-token")" gh api 'repos/eduralph/pdca-stack-sandbox/issues?state=all&per_page=1' --silent` exited 1). Install hint: renew ~/.config/pdca/sandbox-gh-token (it gets 401 now) as a fine-grained token on eduralph/pdca-stack-sandbox with Issues: read and write as well as Contents + Pull requests, so a live check may open and close scratch issues there. Provide it and answer iterate-do to resume the full Do+Check band, or discontinue at sign-off.


## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] External dependency `sandbox-gh-issues` confirmed absent (detect cmd `test -s "$HOME/.config/pdca/sandbox-gh-token" && GH_TOKEN="$(cat "$HOME/.config/pdca/sandbox-gh-token")" gh api 'repos/eduralph/pdca-stack-sandbox/issues?state=all&per_page=1' --silent` exited 1). Install hint: renew ~/.config/pdca/sandbox-gh-token (it gets 401 now) as a fine-grained token on eduralph/pdca-stack-sandbox with Issues: read and write as well as Contents + Pull requests, so a live check may open and close scratch issues there. Provide it and answer iterate-do to resume the full Do+Check band, or discontinue at sign-off.
- [x] external dependency: sandbox-gh-issues — no authorized GitHub sandbox on this host where a live check may open and close issues (the instance's sandbox token gets 401 Bad credentials, and its documented scope is Contents + Pull requests, not Issues), so the remaining T3 item, a live github.com run of cleanup's close-as-duplicate call, could not be produced here; run the live check in build-notes §5, or accept the risk on the offline evidence in §2-§3.
- [x] **Case (1) goes against the issue's own "Done when".** The issue says: "when no condition is recorded for a `duplicate`, reports it and does not close it" (notes.json body, third bullet under "Done when"). Brief case (1) says the opposite: "**`Duplicate of` set, no `Close when`:** under `--apply` it makes exactly one `gh issue close` call". The brief reads the issue's "condition" as "the duplicate target". Under the issue's literal wording, a `duplicate` close with no `Close when` stays report-only, so case (1) would be a regression the issue asked to prevent. The #630 case points the same way: its brief "leaves it to the human to choose" (issue body), and an automatic close on `Duplicate of` alone removes that choice. A human must decide which reading is meant before Do starts. If the issue's reading wins, the RED/GREEN for case (1) has to change (for example, a close only with an explicit `Close when: now` or an equivalent field).
- [x] **Keying on the marker reading exactly `duplicate` can miss real duplicates.** `Config.close_class` (`config.py:542-553`) returns the *first* configured class whose token is a substring of the hint, in `DEFAULT_CLOSE_DISPOSITIONS` order (`config.py:21-27`: `likely-close` comes before `duplicate`). A hint such as `likely-close — duplicate of #463` therefore writes the marker `likely-close`, not `duplicate` (`driver.py:249`). Under the brief, that bundle still closes as `not planned` with no `#N`, even when it records `- **Duplicate of:** #463`. The same thing happens on an instance whose `[driver].close_dispositions` leaves out `duplicate` or spells it differently. The invariant the brief states ("never closes a tracker issue for a reason ... other than the one the bundle's recorded decision gives") does not hold for those bundles. The brief should either key the row on the `Duplicate of` field being present, whatever the marker says, or move these cases explicitly out of scope and pin them with a test.
- [x] **The brief does not handle the issue's "descoped" concern.** The issue says: "If #652 is later descoped, #624's gap is lost." Case (2) only defines "unmet" as PR M **OPEN** or issue M **OPEN**. It says nothing about `PR #M merged` when PR M is **CLOSED** unmerged (the descoped case), or about `#M closed` when M was closed as `NOT_PLANNED`. As written, Do could treat a closed-unmerged PR as either "unmet" or "unknown", and nothing checks which. Pin it: report-only, with row text saying the condition can no longer be met and needs a human decision, plus a test.
- [x] **"The comment it posts names `#N`" clashes with `tracker-comment.md` precedence.** `_close_issue` posts the bundle's hand-written `tracker-comment.md` in place of `fallback_body` whenever that file exists (`cleanup.py:191`). If Do calls it the way the current row does (`prefer_bundle_comment` defaulting to True), a bundle with a hand comment closes as a duplicate without naming `#N`. The repro (`brief.md:25`) creates no `tracker-comment.md`, so a test would not catch this. The brief names the split-parent row as the peer to mirror, and that row builds `hand + generated text` with `prefer_bundle_comment=False` (`cleanup.py:300-308`). The brief should say so explicitly and add one test case that has a `tracker-comment.md`.
- [x] **The success criterion depends on `gh` flag spelling, which the brief leaves open.** The brief says only that Do "should say in build-notes.md which flags it uses" (`brief.md:26`), and it mentions a "duplicate-of flag". The test asserts "reason `duplicate`" and a comment naming `#N`. If Do uses `--duplicate-of`, the fake `gh` (`test_cleanup.py:77-78`) accepts any `issue close` argv, so the test passes even if real `gh` would reject that argument combination. A failed close is reported rather than mis-closed (`cleanup.py:209-212`), so it fails safe, but it never takes effect on a host with an older `gh`. The brief should pick one form (`--reason duplicate` plus a comment, *or* `--duplicate-of`) so the reviewer can check the argv precisely.
- [x] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] T5 Judgment — Confirm prior art by all four affected file paths, including merged and closed/rejected work — the brief records checks for two paths, but the target has one synthetic commit and no remotes, so independent history confirmation is unavailable (`template/templates/brief.md.tpl:89`).
- [x] external dependency: live github.com close as duplicate (`gh issue close N --repo R --reason duplicate --comment BODY`, no `--duplicate-of`) — the tests fake gh and the build made no GitHub writes, so this exact call was never run against github.com; read-only evidence (gh v2.103.3 source and tests, the live GraphQL schema, 84 of 100 recent github.com duplicate closes with no linked target) says it works. Run the scratch-repo check below, or accept on that evidence.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
