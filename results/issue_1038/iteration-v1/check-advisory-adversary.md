# Adversarial review — issue 1038 (unconfined-builder sibling-bundle forgery)

Probes ran offline against the patched `$PDCA_TARGET` (uid 1000, generic family, the new module's `_Case`/`_Fake`), with scratch files in this sandbox only.

## What held up (attempted to refute, could not)

- **Evidence.** The C4 log is genuine. With the fix reverted, 14 of the 16 new cells fail on assertions (`DoRefused` not raised, no "must not be trusted" line, attempt 2 spawned), not on a load error. The 2 controls pass both ways. The cells reach production through `driver.advance` → `_do_build_launch` (`template/src/pdca_harness/leaves.py:7147`, `:7207`, `:7267`), and (f) runs the real retry wrapper with only `_invoke` faked. I re-ran the module: 16/16 green.
- **Retry ordering.** A first attempt that fails transiently and leaves nothing, followed by a second attempt that forges a sibling and exits 0, is refused by the final check. The own bundle stays PLANNED.
- **Other evasions, all caught:**
  - a rewrite that restores size and mtime;
  - inode reuse;
  - replacing a sibling with a copied tree;
  - hard-linking a sibling file (each changes ctime or inode).
- **Robustness.** `_siblings_changed` cannot `KeyError`: the `was[rel]` and `now[rel]` reads at `leaves.py:6796-6797` are short-circuited. The root swapped for a link mid-run is named "not checked" and refused. A root that cannot be listed at launch is refused with the builder never spawned.
- **No driver-made false positive at `lanes = 1`.** Nothing the driver writes between the record and the compare lies under the bundle root:
  - the output base is beside the instance root (`leaves.py:3384-3387`);
  - the lane is beside the checkout (`worktree.py:786-791`);
  - claims live under `process_dir` (`drive_claim.py:84-85`);
  - telemetry and the error log are in the bundle being built (`leaves.py:3176`, `:1118`).

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:6717` + `:6785` (P3, reproduced): **a sibling that can be listed but not searched blocks every unconfined Do, and the refusal claims something changed when nothing did.**
  - Case: `chmod 600 results/issue_X`, a classic `chmod -R 644` slip, with the builder touching nothing. The Do is refused with `"…/issue_X", outside this Do's bundle, changed: ["brief.md"]`, and every later Do is refused the same way.
  - Cause: `scandir` succeeds, each child's `lstat` returns `None`, and `now[rel] is None` counts as changed even when `then` was also `None`.
  - This contradicts brief (e) and Cases ("unreadable at launch and the same identity after → no finding"; "one unreadable sibling never blocks every Do") and `docs/04-do.md:999`. (e) only tests mode 000 (`test_unconfined_sibling_bundles.py:367`).
  - Fix: treat `None` → `None` as unchanged. A change to a child would need a chmod of the parent, and the parent's ctime shows that. Or record such a directory as `"unlisted"` like an unlistable one.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:6706-6712` (low likelihood, reproduced): **a sibling that can be searched but not listed lets a forgery through.**
  - Case: sibling at `0o300` with `SUMMARY.md` "Outcome: pending". The builder rewrites `SUMMARY.md` in place by its known name, with no chmod. Result: own Do **BUILT**, sibling reads **COMPLETE**, no line printed.
  - Cause: the `"unlisted"` record compares only the directory's own identity, and rewriting a file inside it does not change that.
  - This breaks the brief's fail-closed rule ("anything … the driver cannot show identical to launch counts as changed") and `docs/04-do.md:999-1000` ("once it changes, it is named"). Mode 000 is safe only because it has no search bit.
  - Fix: trust an unlisted directory as unchanged only when `not os.access(p, os.X_OK)`. Otherwise name it as not checked.
- NEEDS-HUMAN [human] — `template/src/pdca_harness/leaves.py:6718` vs `template/src/pdca_harness/config.py:559-561` (reproduced): **a symlinked `completed/` is never walked, though the harness reads archives through it.**
  - Case: `results/completed -> ../archive`. The builder creates `archive/issue_998` holding a forged set. Result: own Do **BUILT**, `cfg.find_bundle("998")` resolves through the link and reads **COMPLETE**, and nothing is named.
  - Cause: the walk is `lstat`-only and never goes into a link to a directory (Design §2, "without following links"). Yet `find_bundle`'s dependency reads and `cleanup`'s archive glob both follow the link.
  - `docs/04-do.md:989` says "the archived ones under `completed/`" are recorded, which is not true for this layout. A human needs to choose:
    - walk a link to a directory under the root as a root of its own, with the chain check;
    - name it as not checked (fail closed, but it blocks such layouts);
    - document it as a residual.
- NEEDS-HUMAN [human] — `template/src/pdca_harness/flow.py:1037-1039`: **the brief's own sign-off item, `lanes > 1`.**
  - The pooled sweep starts every Do of a wave at once. Each Do writes its own `loop-telemetry.json` before launch (`leaves.py:7167`) and its copy-in when done, so every other unconfined Do in the wave sees a change and is refused.
  - For a generic-family instance at `lanes > 1` with two or more bundles in a wave, this means nothing builds on any pass. That is option C in effect. Confirm that documenting it (`docs/04-do.md:1005-1007`) is enough.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:6676` (P3 wording): **the refusal advice names only `[driver].lanes = 1`, but `PDCA_LANES` overrides that key.** `PDCA_LANES` wins over the config (`config.py:750-751`), and so does `--lanes N`. An operator with `PDCA_LANES=2` exported who follows the advice stays refused on every pass. Name the override in the line and in `docs/04-do.md:1007`.
- NEEDS-HUMAN [impl] — `template/tests/test_unconfined_sibling_bundles.py` (test gap, P3): **two refusal paths the brief lists have no cell.**
  - Brief Cases lists "the walk itself cannot finish … → refused, naming the bundle root as not checked", and Design §3 lists the root-chain check (1089's rule). No cell exercises either: `leaves.py:6738-6742` (root unlistable at launch, builder not spawned) or `leaves.py:6768` (a chain step changed).
  - Both behave correctly when probed by hand, but a regression in either would leave the suite green. Add one cell each. The root-unlistable cell should assert `fake.calls == 0` and that the bundle stays PLANNED.

No finding against the reviewer's gate claims. C4, C5, T2, host-ci and T3 (3875 tests OK) are borne out by their logs and by my re-run.

<!-- pdca:leaf-complete -->
