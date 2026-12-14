# Adversarial review — issue 1127 / flow-hold-publish-of-do-named-sibling (iteration 7)

Lens: refute the red→green evidence, find the input that breaks the hold, find where the
verdict rationalized. All `path:line` refs are on the patched tree at `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [impl] — **One production hunk still has no cell that can fail.**
  `template/src/pdca_harness/flow.py:4684` (`if all(state.state(d) in _TERMINAL or
  _settled(d) for d in live()):` in `_drive_wave`). I reverted 37 hunks one at a time
  (`live()`, `_held_now`, `covers`, `rests_on`, `only=names`, the Act guard, and every
  `holding.live(...)` in `_drive_and_act`). 36 turned the module red. Reverting this one
  back to `wave` left it 46/46 green. Why: every cell names A `issue_10`
  (`template/tests/test_flow_forged_sibling_publish.py:76`), so A sorts first in its wave.
  After naming, A is never terminal (its Do was refused), so `all()` stops on A before it
  reads B. **Concrete cell that kills it:** `flow_ids(["05", "20", "30"])`, lanes 1, D=`05`
  clean, B=`20`, A=`30` plants `sib._forge(B)`, and assert `_driven_no_further(issue_20)`.
  - Patched tree: green.
  - With the 4684 mutant: red ("issue_20 was handed to `state` after the Do named it").
  - Production fully reverted: red (B is built, drafted, target-read and published).

  The mutant cannot change a decision today, since A keeps `all()` False. It still reads a
  held bundle, which the criterion forbids, and the rubric says "a test must be able to
  fail". Low severity (P3). A cell where the namer sorts after the bundle it names also
  covers a blind spot the whole module shares: every cell has A first.

- NEEDS-HUMAN [human] — **For a bundle pushed earlier and then named, `holds` and the exit
  code depart from the letter of the criterion.** Cell (d) says "Each held bundle appears in
  `holds` and on stderr with the reason 'not checked'". Cell (k) asks only that "B's earlier
  push stands … and the hold line says so". On the patched tree that B gets
  `holds[B] = "unchecked"`, and `cli._results_rc` exits 1, not 3:
  - `flow.py:5518-5521`: `_report_late_rewrites(..., held=...)` marks the carried branch
    unchecked.
  - `flow.py:5538-5539`: `late` is written after `holding.reasons()`, so it outranks the
    hold.
  - `docs/04-do.md:1063-1065` documents it: "names the branch as not checked, and the run
    exits 1".

  The tests encode the departure (`test_flow_forged_sibling_publish.py:637`, `:809`,
  `:832` assert `_late_unchecked(B)`). The rule came from a round-4 reviewer finding (the
  #695 guard failing open), not from the brief. It is defensible fail-closed: judging the
  branch would mean reading B's forgeable `publish.json`. But every run where a Do names an
  earlier-pushed bundle now reports failure (rc 1) instead of a hold (rc 3). The human
  should accept that and amend (d)/(k), or ask for the brief's reason with rc 3.

## Refutation attempts that did not land

- **The evidence.** I re-ran C4 in scratch copies.
  - Patched tree: 46/46 green.
  - Production files (`config.py`, `flow.py`, `leaves.py`, `queue.py`, `waves.py`)
    reverted to the base commit, new module kept: 43 fail. Only (g) and the two
    `wave_mode="none"` (i) cells pass, as the brief allows.

  The cells drive `flow.flow_ids` through the real `leaves._do_build_launch` /
  `_siblings_changed` / `_tell_run`. Only the builder spawn is faked. This is not a
  parallel re-implementation, and C5 agrees.
- **Unspied reads.** The cells spy only `state.state` and the brief readers. I wrapped
  `builtins.open`, `io.open` and `os.open` over every cell and logged any open under a
  watched bundle after the naming beat, inside `flow_ids`.
  - Patched tree: no production open of a held bundle. The only hits are the planting
    builder's own writes and the fixture's snapshot.
  - Reverted tree: the same probe catches `SUMMARY.md`, `same-wave-refusal.json`,
    `close-disposition`, `brief.md`, `commit-msg.txt` and `pr-description.md`, so the
    probe itself works.
- **Symlink alias.** `issue_20 -> issue_21` with an in-place rewrite would name only
  `issue_21` and dodge the name-only `_naming` match (`flow.py:4266-4280`). It is blocked
  upstream: #1038 refuses an unconfined Do before launch when the root holds a link to a
  directory ("is a symbolic link to a directory, and no link is followed").
- **A copied Config loses `do_named`.** No `dataclasses.replace` or copy of `cfg` exists
  anywhere in the package (`grep`), so `leaves._tell_run` (`leaves.py:7099-7117`) always
  reaches the run's `_Holding`.
- **Exit code hides a hold.** Any non-empty `holds` gives rc ≥ 3 (`cli.py:800-805`), and
  `flow_batch` passes `holds` too (`flow.py:5746-5748`).
- **End-of-run crash.** `integrate._takers` keys every carried name
  (`integrate.py:1544-1556`), so the new `takers[name]` cannot `KeyError`.
  `rewritten_carried` reads only the bundles it is handed (`integrate.py:1711`), and the
  held one is excluded.
- **Stale live sets.** `bundles`, `accepted` and `pushed` are only mutated in place
  (`bundles[:] =`, `accepted +=`, `pushed.add`), so `_Holding.attach` never reads a stale
  copy.
- **Merge and `none` modes.** `merge.merge_wave` and the no-PR check take the filtered
  `complete` / `holding.live(accepted)`, and no Do runs between the filter and the merge.
  No cell covers these modes, but the brief does not require one.

Housekeeping: my first green run, from `$PDCA_TARGET/template`, wrote gitignored
`__pycache__/` there. No tracked file changed. Every later run used scratch copies under
cwd with `PYTHONDONTWRITEBYTECODE=1`.

<!-- pdca:leaf-complete -->
