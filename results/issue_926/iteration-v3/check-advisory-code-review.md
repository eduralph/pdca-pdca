# Advisory code review — issue_926 (no-pr-hold), iteration 3

Scope: `patch.diff` against the target at `$PDCA_TARGET`. Both lenses checked: bugs the patch adds, and reuse / simplification. I found no correctness bug that breaks a success-criterion leg. The three iteration-2 carry-forward items are addressed. A single `_NoPrCheck` (one object per run that both readers share) now holds both the answers and the `noted` set, and `_drive_and_act` uses that same `noted` set for `_note_no_digest`. `_publish_cmd` words the step for an archived `Stacks on` parent. Things I checked that hold up:

- `pushed` holds a bundle whose push succeeded but whose `gh pr create` failed. That works because publish writes `publish.json` with `pr_url: ""` before it returns 1 (`template/src/pdca_harness/publish.py:438-457`, `flow.py:_publish_bundle`). So leg (a) is held by the "names no PR" branch, not by R1. That is correct.
- `_check_no_pr` caches its answer per bundle and ignores `pushed`. The cache can't serve a stale answer: every id the terminal filter or `_adoptable` checks is terminal and never driven, so it can't also be in `accepted` with a `pushed` set.
- A merge-mode retarget rewrites the record's `base` (`template/src/pdca_harness/merge.py:863`), so a retargeted PR is not falsely held as off-target.
- A `patch_digest: None` (the patch could not be read at publish time) makes `merged.for_this_patch` return False (`template/src/pdca_harness/merged.py:290-300`), so the bundle is held, not trusted. That matches the fail-closed rule.

Findings (all low severity):

- `template/src/pdca_harness/flow.py:4375-4378` and `:4398-4399`: the end-of-run loop skips `held_unpushed` but not `held_conflict`. Take a bundle the fold held for a conflict whose `gh pr create` also failed (its branch is pushed, so a fold can see it). It gets two hold lines: the `_report_conflict_holds` line and a `"no-pr"` line. Its hold kind ends up `"conflict"`, because the conflict `holds.update` runs after `_no_pr_holds`. Both lines are true and the exit code (3) is right either way. Leg (g) rules "one hold, one message" only for `"unpushed"`, so whether the same rule applies to `"conflict"` is a design choice, not a defect. Noted here, not routed.
- `template/src/pdca_harness/flow.py:2828-2830` repeats most of the legacy-record note text that `_note_no_digest` (`flow.py:1482-1488`) already prints: "re-publish … if publish refuses it … rebuild on its base (`pdca signoff <id> --iterate-do`)". Two copies of the same advice can drift apart. One option is a small helper that returns the "rebuilt after that PR was published …" sentence for both callers. The context sentences differ (one is about a merged prerequisite, the other about the bundle's own PR), so keep those separate. Optional cleanup.
- `template/src/pdca_harness/flow.py:2779`: `_no_pr` calls `_publish_cmd` for every checked bundle, before it knows whether a hold line is needed. For a `"stacked-pr"` target that is one more read of the parent's `publish.json` per clean bundle. The cost is tiny (a file read, no `gh` call), but building `cmd` lazily, only on the hold paths, would be simpler to follow. Optional.
- `template/src/pdca_harness/merged.py:288-289`: the `for_this_patch` docstring still says an `Onto branch` record carries no digest. After this patch, `_publish_stacked` writes one (`publish.py:552`, `:573`), so the docstring is now wrong for new records. The patch updated the same claim in `flow._note_no_digest`, but left this one. The brief says `merged.py` is not edited, so this is a docstring nit for a follow-up, not something for this round.

No NEEDS-HUMAN items. Nothing found needs another build round or a human decision.

<!-- pdca:leaf-complete -->
