# Advisory code review — issue_926 (no-pr-hold), iteration 4

Scope: correctness bugs the patch introduces, plus reuse / simplification. Line numbers are on the patched target at `$PDCA_TARGET`.

## Result

No blocking or NEEDS-HUMAN findings. The round-3 carry-forward items are handled:

- The empty-`pr_url` line now covers "a PR from this branch is already open" (`template/src/pdca_harness/flow.py:2841-2855`). The `gh` stub refuses a second create for the same head (`template/tests/test_flow_no_pr_hold.py:185-188`), and two tests cover that path (`test_flow_no_pr_hold.py:317`, `:342`).
- `_publish_cmd` names the merge-mode `Stacks on` refusal and the `Onto branch`-with-no-open-PR case (`flow.py:2727-2775`).

What I checked and found sound:

- The `_pr_base` extraction (`template/src/pdca_harness/publish.py:791`, used at `:280`) behaves the same as the inline expression it replaces, because `own_repo` was `cfg.base_remote == "origin"`.
- `_publish_stacked` takes the digest before stashing and applying (`publish.py:558`), the same way the new-PR path does (`publish.py:393`). The stash touches the target checkout, not the bundle's `patch.diff`.
- The run shares one `_NoPrCheck` (`flow.py:2714`), handed from `flow_ids` (`flow.py:4751`) to `_drive_and_act` (`flow.py:4094`). Its `noted` set is the one `_note_no_digest` reads (`flow.py:4157`), so a legacy record gets one note per run.
- Holds the terminal filter collects reach `holds` on all three exits: nothing to drive (`flow.py:4800`), the adoption-only early return (`flow.py:4120`) and the normal end (`flow.py:4454`).
- Fail-closed: a brief, record or patch that cannot be read is held (`flow.py:2818`, `:2838`). That includes a `publish.json` holding valid JSON that is not an object. `_publish_cmd` never raises (`flow.py:2758`).
- Dry runs and `--no-publish` build no check object, so nothing is read or held (`flow.py:4094`, `:4751`).

## Low-severity observations (no action required)

- `template/src/pdca_harness/flow.py:4433` — the end-of-run check skips only `held_unpushed`, not `held_conflict`. Take a bundle the fold held as `"conflict"` whose `gh pr create` also failed after its push. It gets the conflict line from `_report_conflict_holds` (`flow.py:4425`) and then a second `"no-pr"` hold line. The `holds` map still records one kind, `"conflict"`, because that is written after the no-PR holds (`flow.py:4455`), and the exit code is 3 either way. Both lines are true, and the second gives the publish step the first does not. Leg (g)'s "one hold, one line" rule covers only `"unpushed"`, so this is allowed. Noted only so it isn't mistaken for a bug later.
- `template/src/pdca_harness/flow.py:2841` — a record with an empty `pr_url` is reported as "names no PR" before the on-target test runs (`flow.py:2856`). If that record is also for an old target (the brief was retargeted), the operator follows the "put that PR's URL in `pr_url`" step and then gets a second, different hold, for the target. The bundle stays held the whole time and is never reported clean; the cost is one extra round for the operator. This needs a retarget plus a failed create, which is rare.
<!-- pdca:leaf-complete -->
