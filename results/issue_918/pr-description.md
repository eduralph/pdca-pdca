## Summary
**User impact:** If you have the AI task-sizing step turned on, a work item can show up as finished and approved when nothing was built, tested or reviewed. The sizing model runs inside the item's result folder before the build, and whatever it writes there is believed, including a passing test record, an approval and a patch. It can also edit your task description without anyone noticing.

This PR lets the sizing step write only its own sizing answer. Anything else it adds is removed, changes to existing files are undone (apart from build output, which the next build writes again), and the build is refused with a message naming the files.

Reported in [#918](https://github.com/eduralph/pdca-harness/issues/918).

## What to look at
- **Who is affected:** setups where the sizer runs a real command and the size guard is not `off`. With the guard off, or with the stub sizer, nothing changes.
- **Try it:** configure a sizer whose command writes a fake approval file into the folder it runs in, then advance a planned item. Before this change the item reads `COMPLETE`. After it, the item stays `PLANNED`, the fake files are gone and the build is refused.
- **Behaviour change:** a sizer that writes any of the files the harness tracks, besides `sizing.json`, now blocks the build on every run until its configuration is fixed or the size guard is turned off. Unrelated scratch files are left alone.
- **Known limit:** if the host does not let the driver undo a change (for example, the sizer locks a folder the driver cannot unlock), forged files can remain and the item can still read `COMPLETE`. The build is refused and the message says not to trust that state; repair is manual. If access comes back later, check for a leftover `sizing.json` before re-running, as it could be reused.
- **Not covered:** writes the sizer makes outside its own result folder, and sandboxing the sizer.
- Most of the diff is tests and the handling of hostile cases (locked folders, links, unreadable files). The documentation addition in `docs/04-do.md` describes the full rule.

## Root cause
`driver.advance` consults the sizer (`plan_policy.evaluate(..., before_do=True)` → `leaves.run_sizer`) before it dispatches the builder, and the sizer is a model process whose working directory is the bundle. The provenance checks added for the builder take their "before" listing after the sizer has already run, so its writes counted as pre-existing; the existing pre-build hold could refuse the builder but left the forged files, and the state read from them, in place.

## Fix
All in `template/src/pdca_harness/leaves.py`, reusing the builder's listing, scrub and put-back machinery:

- Each sizer pass, first and escalated, takes a listing and a hold of the bundle just before launch. If the bundle cannot be listed, written or read, neither the sizer nor the builder starts.
- After the pass (success, failure or interrupt), planted entries are removed and changed or deleted ones are restored. The builder's own output files are compared but not restored.
- On any finding the verdict is discarded and `DoRefused` is raised with one line naming everything. A sizer that merely fails, without writing anything, still falls back to the structural estimate as before.
- If the sizer made the bundle unwritable or unlistable, the driver temporarily opens it for the clean-up and then restores the mode the sizer left.
- A `sizing.json` that is a link or has a second name is rejected, and the verdict stamp is now written to a temporary file and renamed into place, never written through a link.

## Verification
- **Claim:** both sizer passes are audited before the builder can start.
  **Checked:** `template/src/pdca_harness/driver.py:56` (sizer consulted) runs ahead of `:75` (builder); `template/src/pdca_harness/leaves.py:2520-2564` holds before launch and audits on every exit path.
- **Claim:** a forged gate record, sign-off and patch are removed, the item stays `PLANNED` and the builder does not run, including from the escalated pass.
  **Checked:** `template/tests/test_sizer_provenance.py:323` and `:395`.
- **Claim:** changed or deleted pre-existing files come back byte-identical and are named.
  **Checked:** `template/tests/test_sizer_provenance.py:768`.
- **Claim:** a verdict from a refused pass is not kept; the next run asks the sizer again.
  **Checked:** `template/tests/test_sizer_provenance.py:545`; reuse check at `template/src/pdca_harness/leaves.py:2375`.
- **Claim:** locking the folder does not keep the forged files in.
  **Checked:** `template/src/pdca_harness/leaves.py:2831` onward; `template/tests/test_sizer_provenance.py:375` and `:447`, with the cannot-unlock case at `:470`.
- **Claim:** a well-behaved sizer is not affected.
  **Checked:** `template/tests/test_sizer_provenance.py:955-985`.
- **Test:** `template/tests/test_sizer_provenance.py` (32 tests). All pass with the change; with the production change reverted the run reports 41 assertion failures, counting subtests.
- **Docs:** docs lint, site render and link audit are clean.
- **Full suites:** not fully green. The driver suite (3810 tests) has one failure, `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (a `PATH` mismatch), and the root suite's render test fails because the rendered copy hits the same one. It was also seen without this change, and this PR does not touch the publisher.

Fixes #918
