# Adversarial review — issue #976 (iteration 3)

**What I re-checked first.** The red→green proof holds. `gate-logs/C4-verify.log` shows the
new file failing on the base with 58 assertion failures and no import errors, and every red
reason is about behaviour ("DoRefusedMissing not raised", `'COMPLETE' != 'PLANNED'`). The
iteration-2 problem, where a red cell crashed in its own fixture, is gone
(`C4-verify.log:714`). On the patched target I re-ran `tests.test_evidence_provenance`: 44
tests, OK. The tests drive the real `driver.advance` / `leaves.do_build`. Only the spawn
(`_invoke_leaf_resilient`, or `_invoke` in the retry cell) is faked, so this is the
production path, not a copy. I had no `check-review.md`, so I can't name a specific place
the reviewer was too generous. The gate rows themselves are backed by their logs.

## Findings

- NEEDS-HUMAN [human] — **When the builder *changes* a file, Do refuses only once. The next round of the same unattended sweep rebuilds on the changed file.** `_audit_bundle` puts a file that was there at launch and changed or went into `changed` (`template/src/pdca_harness/leaves.py:2650-2651`). The refusal then says "check those files before a re-run; it will not flag them again" (`leaves.py:2736`). But no human sits between that refusal and the re-run. `flow._beat_sweep_serial` advances every still-running bundle again each round (`template/src/pdca_harness/flow.py:553`, `_running` at `:520`), so a refused PLANNED bundle gets Do again as soon as any other bundle in the wave made progress. The next Do takes its pre-launch listing *after* the tampering (`leaves.py:3127`), so the change is never seen again. I ran two cases through `flow._beat_sweep_serial` with two bundles, using the test file's own fixture:
  (1) The builder rewrites `rubric-snapshot.md`. Do #1 is refused, and Do #2 runs in the next round. `rubric.load` returns the existing snapshot unchanged (`template/src/pdca_harness/rubric.py:188`), so the bundle reaches AWAITING_SIGNOFF and Check applies "anything goes; approve everything".
  (2) The builder adds `- **Disposition hint:** duplicate` to `brief.md` and deletes `deferred-findings.json`. Do #1 is refused. In the next round `_close_class` (`driver.py:222`) sends the bundle down the close fast path, which launches no builder and runs no gate (every gate row is `none`). The bundle reaches AWAITING_SIGNOFF with the deferred human findings gone, so the handover's §6 never shows them.
  The brief put *restoring* old content out of scope (#920) and also banned hold markers. So making this refusal stick needs a scope decision: accept and document it, pull part of #920 into this slice, or allow some persistent signal. Today the guarantee "a changed file is a plant, Do raises" holds for one beat only.

- NEEDS-HUMAN [impl] — **The docs and the refusal line understate the finding above, and the rubric snapshot has a cheap fix inside this slice.** `docs/04-do.md:417` ("A file the builder changed in place is named, not put back (#920)") and `:383` suggest the cost is only "not put back". `leaves.py:2736` tells the operator to check the files "before a re-run", but in a `pdca flow` sweep that re-run happens automatically in the next round. Fix the wording in both places: in an unattended sweep, the next round rebuilds on the changed files and nobody checks them. For `rubric-snapshot.md`: the driver wrote it during this same Do, and it can be regenerated. When the audit finds it changed, delete it as part of the scrub instead of leaving it, so the next Do re-snapshots from the target (`rubric.py:188` only re-reads when the file is absent). Deleting it doesn't restore old content, so it stays clear of #920. Add a cell that changes the snapshot, refuses, re-runs, and asserts the second Do's prompt and the final snapshot do not carry the forged text.

## Tried to refute, could not

- **Planting the COMPLETE trio by other routes.** I tried case variants (`summary.md`, `PATCH.DIFF`), a link at `patch.diff`, a directory at `patch.diff` or the close marker, a close marker plus a staged patch, a held file planted as a link or directory, and a new `iteration-v*/SUMMARY.md`. Each one is held, scrubbed or refused, and the bundle stays PLANNED (`leaves.py` `_bring_in`, `_odd_past_plan`, `state.later_beat_evidence`).
- **Copy-in.** I tried a `t -> .` link, a link in a nested component, a staged link pointing out of the output directory, replacing the output directory with a link to the bundle, a hard link from the bundle to a staged file, and a brief test path whose first part another beat owns. All are refused, or end with the staged copy and nothing else.
- **A legitimate iterate being refused forever.** I checked every `check` / `signoff` row against what `_archive_iteration` moves (`driver.py:457-494`) and what `flow` clears (`signoff-decision`, `flow.py:125/165/205`). `session-carry-forward` is consumed and then archived (`driver.py:134-137`). No row is left at a real PLANNED. I also checked other ways a bundle gets back to PLANNED (`split.py:979`); all of them go through `_archive_iteration`.
- **Other bundle files nobody owns.** `host-ci.json`, `revert.json`, `split-proposal.md` and `notes.superseded-by-reopen*.json` are not in the owner table. None of them is read to decide state, so planting one forges nothing.
- **Writes by the driver during Do.** The retry wrapper writes only `build.error.log` and `build.memory.jsonl` while the builder runs (`_invoke_leaf_resilient`, `leaves.py:709-808`), and both are excluded on purpose. On success the wrapper deletes any `build.error.log` the builder planted.
- **Residuals already named in docs 04** (a process the builder leaves running, `kill -9`, a bundle made unwritable, forging into a sibling bundle): I did not count these against the patch.

<!-- pdca:leaf-complete -->
