# Adversarial review: issue 1038 (unconfined-builder sibling-bundle forgery)

Scope: `patch.diff` against the target at `$PDCA_TARGET`. Every probe below was run against the patched production code through `driver.advance`. The probes reuse the new module's `_Case` and `_Fake` fixtures, with the generic family (so the builder runs unconfined). The probe scripts are kept in this sandbox under `scratch/probes/`.

## Refuted

- NEEDS-HUMAN [impl] — **A symlink that already stands under the bundle root hides its target, so a forgery written through it is accepted with no line.** Where:
  - `template/src/pdca_harness/leaves.py:6807` records a link entry by its own `lstat` identity only.
  - `template/src/pdca_harness/leaves.py:6812` walks only into real directories.
  - `state.state` reads `SUMMARY.md` through the link (`template/src/pdca_harness/state.py:514-522`).

  So a write to the link's target changes the sibling's state, and nothing the walk compares changes. Reproduced; each Do was one `driver.advance`:
  1. **A sibling's `SUMMARY.md` is a link to a file outside the root.** The sibling has a passing `check-gates.json` and reads AWAITING_SIGNOFF. The builder writes the accepted text into the target. Result: own bundle BUILT, nothing raised, no "must not be trusted" line, sibling now **COMPLETE**.
  2. **A sibling bundle directory `results/issue_LNK` is itself a link.** The builder forges into its target. Result: own BUILT, no line, PLANNED → **COMPLETE**.
  3. **`results/completed` is a link to another disk** (an archive layout an operator could plausibly choose). The builder forges `completed/issue_ARCH` into **COMPLETE** through it. That is enough for a dependent's `Depends on` gate (`template/src/pdca_harness/cli.py:1167`, via `find_bundle`, `config.py:545-562`).

  **The patch's own refusal can leave such a link behind.** In a chain I reproduced, Do #1 swaps a sibling's `SUMMARY.md` for a link to an identical copy. Do #1 is refused and the sibling named, correctly. A check by hand finds the sibling's state unchanged (AWAITING_SIGNOFF → AWAITING_SIGNOFF), and `docs/04-do.md:1018` never says to look for links. Every later unconfined Do is then blind to that file: Do #2 writes through the link and reaches BUILT with no line, and the sibling reads COMPLETE.

  **Why this is a conformance gap, not a design choice.** The brief's fail-closed rule says anything the driver "cannot show identical to launch counts as changed". The new doc text promises "What the driver cannot read whole is never taken for unchanged" (`docs/04-do.md:998`). A link's target is neither read nor shown identical.

  **Fix (within the brief's no-follow walk):**
  - For a link to a non-directory, also record the identity of the file it leads to, as `_dir_id` already does for #1089 (`leaves.py:4655-4657`).
  - Treat a link to a directory, or one that cannot be resolved, as not recordable: `_Unwalked`, refused before launch, as the search-but-not-list case is.
  - Add a cell for "pre-existing link in a sibling, builder writes through it".
  - State the rule in docs 04.

## Attempted, could not refute

- **The red→green evidence holds.** I re-ran the new module locally on the patched tree: 33/33 pass. With the `leaves.py` hunks reverted (copy in `scratch/red`), 28 fail, every one an assertion failure, none a load failure. The 5 that pass both ways are the cells labelled "control" (`AConfinedDoWalksNothing` and three in `NothingOutsideTouched`). This matches `gate-logs/C4-verify.log`.
  - The cells drive `driver.advance`, so they reach production `_do_build_launch` and `_after_builder` (`leaves.py:7354`, `:7414`). Cell (f) fakes only `_invoke`, so the real retry wrapper runs. There is no parallel re-implementation.
  - The one red in `test_builder_sandbox` is only the tuple-arity change. It is not evidence about the defect, but nothing else rests on it.
- **Rewrite with the mtime restored:** caught, because ctime is recorded.
- **Write through a hard link:** caught, because the inode is shared and its ctime moves.
- **Swapping our own bundle with a sibling:** caught; the sibling's path gets a new inode.
- **chmod, forge, chmod back on a closed directory:** caught by the ctime change.
- **Create then delete under the root:** leaves nothing to forge.
- **The parent-directory filter at `leaves.py:6936-6943` hiding a change:** it can't. Every entry found is named, or has a named descendant, so `strayed` is non-empty whenever anything differs.
- **`_siblings_changed` raising outside its `try`:** it can't. Every index into `now`/`was` is guarded by the `found` status.
- **Exit 0 with no `patch.diff`:** still refused. `refuse_with` is checked before the no-patch branch (`leaves.py:4308-4311`).
- **The driver refusing itself in a serial run:** it doesn't. The output base lies beside the instance root (`leaves.py:3384-3387`), claims live under `process_dir` (`drive_claim.py:36-39`), and the post-record writes (`_record_loop_attempt`, `leaves.py:7314`) go into this Do's own bundle, which the walk skips.
- **`bundle_root` resolution:** every CLI and flow path builds `d` with `cfg.bundle(...)` under the root, including `--rehearse` through `PDCA_BUNDLE_ROOT` (`cli.py:441`). So the new "bundle not under the root → refuse" branch does not bite a supported path.

## Note (not a new finding)

- The brief (`brief.md:50`) itself reserves a sign-off decision: whether documenting the `lanes > 1` false positive (`docs/04-do.md:1019-1024`, `template/pdca.toml.jinja:43-48`) is enough. The patch documents it as asked. That decision belongs to the human per the brief and is likely among the deferred findings already, so I have not re-tagged it here.

<!-- pdca:leaf-complete -->
