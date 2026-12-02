# Advisory code review — issue_932 (publisher grounded on a no-remote copy)

Lenses: correctness bugs the patch introduces; reuse, simplification and efficiency. Every line cited is on the patched target at `$PDCA_TARGET`.

**Correctness: no defects found.** I checked these paths and found them sound:
- **Order of steps in `run_publish`.** The old-git refusal runs before anything is built (`template/src/pdca_harness/leaves.py:6904`, the copy is built at `:6923`). The build git is taken from the same `_publisher_gits` lookup that the check asked.
- **Interrupt handling.** `_publisher_copy`'s `finally` with `built=False` removes a half-built copy. `KeyboardInterrupt` passes through, because `except Exception` does not catch it.
- **Removal order.** `_remove_publisher_copy` deletes the marker last (`leaves.py:6551-6576`). `_writable` skips symlinks and files with `st_nlink > 1`, so a file the leaf hardlinks in never gets its mode changed on the checkout's side.
- **Submodule parsing.** The `diff-index -z` output is read in `(meta, path)` pairs. Plumbing does not detect renames, so each record has exactly one path.
- **Sweep.** In `sweep._publisher_copies` (`template/src/pdca_harness/sweep.py:98-139`), the regex accepts only a name with a pid and a suffix. Symlinks and unmarked non-empty directories are left alone. A live pid is counted and kept.
- **Tests.** Every new cell first proves its fixture can reach the forbidden state: the hardlink mode leak, a plain `rmtree` on a read-only tree, the submodule dropping out of `git diff`. C4 is red without the fix (39 failures) and green with it (62 tests, none skipped).

**Reuse / efficiency:**
- NEEDS-HUMAN [human] — `template/src/pdca_harness/leaves.py:6705`: `git clone --no-hardlinks` copies the checkout's whole object store, every pack, into a new directory beside the checkout on every publish. That costs disk and time that grow with the repo's size, for a leaf that only reads one commit and the patch. The hardlink leak it closes (iteration 2's finding) would also be closed by `--shared`, which reads the checkout's objects through `objects/info/alternates` and copies nothing. The copy would share no inodes, so neither a leaf's `chmod` nor `_rmtree_writable`'s `_writable` could reach the checkout's files. The cost of `--shared` is threat-model wording. The copy's config would name the checkout's object directory, which the leaf can already reach by path (as the docs say). A `gc` on the checkout during the session could prune objects the copy depends on. The `rev-list --missing=print` completeness check would still work. The size cost is P3 at most, but switching changes the docs' sentence "copied, not hardlinked" (`docs/03-plan.md:537`) and the claim in `test_a_copy_the_leaf_made_read_only_is_still_removed`, so a human should decide.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/sweep.py:42`: `sweep` now imports all of `leaves` at module load just to read two string constants (`PUBLISH_COPY_INFIX`, `PUBLISH_COPY_MARKER`). `doctor.py` imports `sweep` lazily so that it "stays import-light" (`doctor.py:75`, `:98`, `:702`). It now pulls in the whole `leaves` module and its imports. This is not a cycle, because `leaves` does not import `sweep`. Fix: put the two constants (and maybe `_remove_publisher_copy`) in `sweep` or a small shared module, and have `leaves` import them. Or import `leaves` inside `_publisher_copies` and the cleanup loop. Severity P3.

No other findings.
<!-- pdca:leaf-complete -->
