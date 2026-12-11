# Advisory code review: issue 1038 (unconfined builder, sibling bundles)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Citations point to the patched tree at `$PDCA_TARGET`.

**Verdict: no P1 or P2 correctness defect found.** I traced the comparison logic case by case:
- **Grouping by bundle and status wording** (`template/src/pdca_harness/leaves.py:6862-6897`): handled correctly for a removed `notes.json`, a sibling swapped for a link, a sibling moved into `completed/`, a newly created `completed/`, a directory closed to this user and one opened again.
- **Root chain check**: it uses `_dir_id` (`leaves.py:4645-4659`), which compares only device, inode and type. A new entry under the root is therefore named, not reported as "root not checked".
- **Retry path**: the de-duplication via `outside` / `watch=None if outside else watch` (`leaves.py:7287-7292`, `:7347-7348`) is correct.
- **Builder that failed or raised**: still named, because the line is printed inside `_siblings_changed`, which `_after_builder`'s `finally` reaches.
- **Gates**: C4 is red before the fix (20 of 23 cells fail; only the 3 control cells pass) and green after it, and the cells assert on bundle files, state and stderr text.
- **Driver writes**: no driver write between `_sibling_record` (`leaves.py:7227`) and the compare lands under the bundle root outside this bundle. The output directory sits beside the instance (`leaves.py:3384-3387`), claims live under `process_dir`, and the lane launch record sits beside the lane.

Findings (all low severity):

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:6760-6773` (P3). A harmless race at launch refuses the Do with misleading advice.
  - **What happens:** the walk lists a directory, then probes it (`_closed`, `scandir`). If the directory is removed or renamed between those two steps, `FileNotFoundError` becomes `_Unwalked`. `_sibling_record` (`:6808-6816`) then refuses the Do before launch with "could not be searched ([Errno 2] …)" and the advice "`chmod u+r`".
  - **Why it is wrong:** the docstring at `:6748` says "Only an entry gone between its listing and its `lstat` is taken as not there". The code honours that for the `lstat` (`:6780`) but not for the directory's own probe or listing.
  - **Fix:** on `FileNotFoundError` / `NotADirectoryError` for `here`, drop `ids[rel]` and `continue`. This is still fail-closed: the comparison afterwards reports the entry as gone, made or changed against launch.
  - **Impact:** only reachable when something else writes the bundle root during the launch walk (another lane archiving a bundle, a `pdca signoff`). The Do still refuses, but for the wrong reason and with wrong advice.

- NEEDS-HUMAN [impl] — `template/pdca.toml.jinja:550-551` and `:30-44` (P3, documentation in step). The `sandbox = false` opt-out comment and the `lanes` comment are what an operator reads when choosing these settings. Neither mentions the new behaviour:
  - An unconfined Do is refused when anything else writes the bundle root while it runs.
  - With `lanes > 1` (or `PDCA_LANES` / `--lanes`), a wave can be refused on every pass until `max_passes`.

  Only `docs/04-do.md` and the stderr line carry this. A single comment line at `sandbox = false` pointing to "run serially, `lanes = 1`" would close the gap. No config key changes, so the rubric's template-in-step rule is not strictly triggered, which is why this is advisory only.

- `template/tests/test_unconfined_sibling_bundles.py:460-500` (P3, test gap, optional). No cell pins the brief's first case: a confined Do does no walk and prints no new line. It rests on (g), the existing confined suites staying green. Those would stay green even if a regression started walking for confined builders, as long as nothing under the root changed. A cheap fix: in a confined-family cell, patch `leaves._sibling_record` (or assert no `UNTRUSTED` line when a sibling is touched concurrently). Not tagged NEEDS-HUMAN: it hardens coverage and the brief's acceptance does not depend on it.

Reuse and efficiency: nothing to raise.
- The `_lstat_id` extension (`leaves.py:4622-4636`) is backward compatible: the default `ctime=False, strict=False` leaves existing callers unchanged.
- No existing helper or constant covers `_ARCHIVE_DIR` (`"completed"` is a bare literal elsewhere), so the new constant is not duplication.
- The walk costs one `lstat` per entry plus one per directory (`..` in `_closed`), which matches the brief's cost budget. It runs only for unconfined Dos.

I did not re-raise the brief's own sign-off question: whether documenting the `lanes > 1` false positive is enough. It is already a NEEDS-HUMAN item from Plan.

<!-- pdca:leaf-complete -->
