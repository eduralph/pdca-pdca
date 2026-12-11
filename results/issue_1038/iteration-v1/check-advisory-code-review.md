# Advisory code review — issue 1038 (unconfined builder, sibling bundles)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. All
citations are to the patched tree at `$PDCA_TARGET`.

Overall, I found no correctness bug in the production hunks. Points I checked and found sound:

- **Return value and callsites.** `_after_builder` now returns three values, and both callsites unpack all three (`template/src/pdca_harness/leaves.py:7207`, `:7267`, `:7331`). The one test that unpacks it directly was updated (`template/tests/test_builder_sandbox.py:1336-1344`).
- **Retry path.** The check before a retry keys on the launch's own `watch` record, not on the `unconfined=""` argument (`leaves.py:7207-7212`). When it has already named a sibling, the final check is skipped (`watch=None if outside else watch`, `:7267-7268`), so a sibling is never named twice. The `"; ".join(...) or (...)` fallback in the `_RetryHalt` reason picks the correct branch (`:7269` onward).
- **Copy-in refusal.** `_bring_in` checks `refuse_with` before its no-patch early return (`leaves.py:4308-4311`). So a builder that strays and stages no `patch.diff` is still refused, not let through as a no-patch Do.
- **Chain check.** `_dir_id` compares device, inode and type only (`leaves.py:4642-4656`). A new `issue_N/` under the root therefore does not trip the chain check; it is named as its own bundle, as case (c) requires.
- **No driver false positives under `lanes = 1`.** Nothing the driver writes between the launch record and the check lies under the bundle root:
  - the output dir is `<instance>.pdca-do` (`leaves.py:3384-3387`);
  - lanes come from `_wt_dir(primary)` (`worktree.py:1153`);
  - drive claims live under `process_dir/.drive-claims` (`drive_claim.py:36`, `:66`);
  - the attempt ledger and rubric snapshot are written into the own bundle, which the walk skips.
- **Unreadable entries.** An entry that could not be read at launch and still cannot (`None == None`) does not count as changed, which meets (e). One that becomes readable reads as changed through its `"unlisted"` marker (`leaves.py:6711`).
- **Tests fail without the fix.** `gate-logs/C4-verify.log`: 14 of 16 cells fail with the fix reverted. Only the two `control` cells pass, as intended.

Findings:

- NEEDS-HUMAN [impl] — Two fail-closed branches the brief lists under Cases have no test, so nothing pins them and they can break without any test failing:
  - `_siblings_changed`'s "the bundle root … was not checked" branch (`template/src/pdca_harness/leaves.py:6766-6782`), reached when a step of the chain to `cfg.bundle_root` no longer stands as at launch, or when the walk raises. Brief case: "The walk itself cannot finish … → refused, naming the bundle root as not checked."
  - `_sibling_record`'s pre-launch refusal when the root cannot be listed (`leaves.py:6737-6742`).

  The new module (`template/tests/test_unconfined_sibling_bundles.py`) never covers either one. Suggested cells, both using the existing `_Case`:
  - a builder `act` that swaps `results/` for a symlink to a copy: expect `DoRefused` and a line naming the root as "not checked";
  - `results/` at mode 000 before `advance`, skipped when run as root: expect `DoRefused`, with `fake.calls == 0`.
- [impl, P3] — When `_bring_in` refuses over the Do's own bundle first (`leaves.py:4304-4307`, planted or changed files there), its `Do refused:` line uses `_planted_line` and drops `refuse_with`. In that case the summary line does not mention the sibling bundles. They are still named on their own stderr lines, printed earlier by `_siblings_changed` (`leaves.py:6812-6816`), and the Do is still refused. So nothing goes unreported; only the one-line summary is incomplete. The git-redirect findings already behave the same way, so this is optional polish.
- NEEDS-HUMAN [human] — The brief asks for this decision at sign-off (Cases, `lanes > 1`). With `[driver].lanes > 1` and two or more unconfined bundles in one wave, each Do sees the others' legitimate writes, and the wave is refused on every pass until `max_passes`. The patch documents this, as the ruling decided. It does not enforce `lanes = 1` and does not exclude lane bundles. The docs are at `docs/04-do.md:1004-1008`, and every sibling line carries the advice through `_SIBLINGS_SERIAL` (`leaves.py:6676-6678`). Confirm that documenting it is enough for generic-family instances running at `lanes > 1`.

Reuse and efficiency: nothing to file.
- The new `_ARCHIVE_DIR = "completed"` (`leaves.py:6672`) repeats a string literal already used in `config.py:561`, `cleanup.py:604` and `sweep.py:72`. No shared constant exists for it, so this is not an existing helper being bypassed.
- The cost of the walk (one `lstat` per entry under the bundle root, `completed/` included, at launch and at each check) is the cost the brief accepts. It runs only for unconfined Do.
<!-- pdca:leaf-complete -->
