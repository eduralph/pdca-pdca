## Summary

**User impact:** In an unattended `pdca flow` run, one work item's build could tamper with another item's files, be refused for it, and the run would still go on to sign off and open a draft PR for the tampered item. That PR could carry work that was never built, never checked and never knowingly accepted.

With this change, the run stops trusting any item that a refused build reported as changed. It sets that item aside, together with the items scheduled to build on it or beside it, and says why. Two narrow gaps remain; see [Known gaps](#known-gaps).

Reported in [#1127](https://github.com/eduralph/pdca-harness/issues/1127).

## What to look at

- **The new file `hold.py`.** It is the run's record of what is held, and the rest of the change routes the run's existing access points through it.
- **To reproduce.** Run a flow over two items with an unconfined builder, and have the first item's builder write passing check results and an accepted sign-off into the second. Before this change the second item is published. After it, the second item is reported as held.
- **Effects beyond publishing.** Please weigh these, as they go further than "do not publish it". While anything is held:
  - the end-of-run process review (Act) does not run;
  - in merge and none wave modes, the publish base-branch safety checks refuse every publish they judge;
  - the automatic cleanup leaves the affected working copies in place for `pdca sweep`.
- **The hold lasts for that run only.** Nothing is saved to disk, and nothing in the tampered item is undone. A later `pdca flow`, `pdca publish` or `pdca act` reads it as it then stands, so check it by hand first. The message printed for each held item says so.

## Root cause

The check from 90cac1883389227405cec9342eb7c59126dc8fa2 (#1038) detects that an unconfined build changed another bundle, but the names only reached a printed line and the refusal of the building bundle. Nothing in the wave driver acted on them, so every later step read the changed files as that bundle's real state.

## Fix

- `leaves._after_builder` hands the names to the run on every way a build ends. That covers refused, refused before a retry, raised and returned failure.
- `hold.py` keeps a record for one run in a context variable, which lane threads copy. A named bundle reads as the new state `HELD` without any of its files being opened.
- Held bundles are removed from the run's drive set, waves and accepted lists. The single-bundle step wrapper, publish-record readers, edge readers, root scans, sweep and Act check consult the same record.
- Dependents and `Conflicts with` partners are worked out each time they are asked, from the edges the run scheduled with. This covers split children adopted later and bundles already pushed in an earlier wave. An already-pushed branch stands and is not re-checked.
- The bundle whose build named the others is not launched again, so the run exits 1.
- A root that could not be checked holds every other bundle under it, whether or not it is in the run.
- `pdca flow <id>` lists no open sign-off items for a held bundle.
- `docs/04-do.md` and the two architecture pages describe the hold and its limits.

## Verification

- **Claim:** the builder's findings reach the run however the build ends.
  - **Checked:** `template/src/pdca_harness/leaves.py:7133-7135` and `template/src/pdca_harness/flow.py:969-972`.
- **Claim:** a held bundle's state is answered without opening its files.
  - **Checked:** `template/src/pdca_harness/state.py:506-514`.
- **Claim:** dependents and partners are held whenever they joined the schedule.
  - **Checked:** `template/src/pdca_harness/hold.py:170-207`, with edges captured at `template/src/pdca_harness/waves.py:392` and `:508`.
- **Claim:** publish records of held bundles are not used, and the base-branch checks fail closed.
  - **Checked:** `template/src/pdca_harness/publish.py:774` and `:1175`, and `template/src/pdca_harness/merged.py:309`.
- **Test:** `template/tests/test_flow_forged_sibling_publish.py` (55 cases). With the production change reverted it reports 50 failures and 4 errors, and the one passing case is the control. With the change, all 55 pass.
  - The cases that run with one lane also audit file and subprocess access to the named bundle after it is named, and check that its files are unchanged. The existing sibling check's own walk is exempt.
- **Suites:** the root suite (61 tests) and driver suite (4024 tests, 5 skipped) pass, as do the docs lint and site link audit.

## Known gaps

- **`wave_mode = "none"` with a split.** When a split child that depends on a named bundle is adopted after the naming, `waves._never_lands` (`template/src/pdca_harness/waves.py:267-275`) still reads that bundle's `patch.diff` and `brief.md`. It can print advice based on the tampered target. No test covers none mode for this.
- **`lanes > 1`.** Another lane checking whether to start a beat can read the held bundle's summary in the brief window around the naming. In the observed case no beat of the held bundle started. Separately, and by design, a beat already running in another lane may finish and write into it.
- **Test coverage.** Holding a dependent of a dependent works through `hold.py:196-200`, but no test fails if that recursion is removed. The same is true of the fallback for a brief that could not be read when scheduled.
- **Later re-plans.** Dependency edges are the ones first scheduled, so an edge to a held bundle added by a re-plan during the same run is not picked up.

Fixes #1127
