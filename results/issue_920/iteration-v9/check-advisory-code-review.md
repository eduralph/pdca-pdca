# Advisory code review — issue_920 (correctness + reuse/simplification)

Scope: `patch.diff` only (`leaves.py`, `docs/04-do.md`, new `test_do_input_hold.py`, one
`test_evidence_provenance.py` cell). Line numbers are from the patched tree at `$PDCA_TARGET`.

**Verdict: I found no correctness defect that needs a NEEDS-HUMAN item.** The paths I checked hold up:

- **`_RetryHalt` as a `BaseException`.** It gets past the wrapper's `except Exception`
  (`leaves.py:919`), so attempt 1's flushed record stays unsettled. Only the
  `except _RetryHalt` arm prints a line, and it drops the output directory with
  `only_if_empty=True`. The wrapper's retry and settlement rules are unchanged for its other
  callers.
- **`_swap_in` (`leaves.py:2914`).** It never leaves the path missing: an interrupt between
  the aside rename and the `os.replace` moves the builder's version back, or names the aside.
- **Put-back verification.** `settle` (`leaves.py:3076`) counts an entry as put back only
  after `_fingerprint` matches the launch listing again, so a race between taking `before` and
  taking the hold fails closed.
- **Unlistable bundle.** `_audit_known` (`leaves.py:2823`) still finds a planted
  `close-disposition` and Do-owned files written straight into the bundle by name. That
  matches what the base fallback scrubbed (`patch.diff` and the close marker).
- **Gate logs.**
  - The C4 green legs ran 35 and 48 tests with no skips.
  - Both T3 reds are the same `test_leaf_workspace_admission.PublisherLeafEnvironment`
    PATH comparison. This diff does not touch that code; the red also appeared in the
    iteration-6 carry-forward.
  - `test_render_then_slice` is red because of that same driver-suite failure in the rendered
    instance.

Minor advisory items (P3; none blocks):

- **Efficiency: every audited byte is read three times at launch.**
  `leaves.py:4571` builds a full `_bundle_listing`, which SHA-256s every audited entry,
  including every `iteration-v*` archive, with no size cap. It does this only to run
  `_unreadable`. Then `leaves.py:4577` builds the same listing again. Then `_take_hold`
  (`leaves.py:3155`/`:3182`) walks and reads the held bytes a third time.
  - **Why it happens:** the only write between the first two listings is
    `_record_loop_attempt` (`loop-telemetry.json`).
  - **Simpler option:** keep the first listing as `before` and re-fingerprint only
    `loop-telemetry.json` after the record. That drops one full hash of the bundle per Do.
  - **Cost:** only on bundles with large archives. Behaviour is the same either way.
- **The 64 MiB count includes files that are never held** (`leaves.py:3182-3193`).
  - **What happens:** a directory with a link or FIFO in it (`_entry_nodes` returns
    `whole=False`) still adds its regular files to `total`. So does a directory that has one
    over-1 MiB descendant: its other files are added. The directory itself is then not held.
  - **Effect:** this uses up budget for later entries, such as a later `sources/`. That is
    conservative and deterministic (it fails closed, and the order is fixed). The brief rules
    out counting only over-1 MiB *files*; it says nothing about the siblings of an unheld
    directory.
  - **If the stricter reading is wanted:** count a directory's sizes only once it is known
    to be held whole.
- **A held read-only directory can leave a stray `.pdca-put-back-*` tree behind**
  (`leaves.py:2997` and `leaves.py:3002`).
  - **Why:** `_put_back_tree` gives each held directory its launch mode before `_swap_in`.
    If a held tree has a `0o555` sub-directory and the swap then fails, `_delete_aside(tmp)`
    cannot `rmtree` it as a non-root user. The tree stays in the bundle, and a stderr line
    names it. Deleting the builder's aside after a successful swap hits the same limit.
  - **Impact:** the name is unowned, so it is not audited and is not state, and it is named.
    This is clutter, not a correctness issue. Giving the modes back only after a successful
    swap would avoid it, but then a mode is changed through a path the builder could have
    swapped. The current order is the safer of the two.

No reuse finding: `_delete_aside` now serves both `_scrub_planted` and the put-back
(`leaves.py:2867`). The writer is named `_put_back_file`, as the brief asks, so it does not
shadow #1029's `_put_back`.

<!-- pdca:leaf-complete -->
