# Adversarial review — issue 1127 (a flow run holds the bundles its Dos name)

What I re-ran: the green leg of the new module on `$PDCA_TARGET` (patched): **39/39 OK** (Python 3.14.4, offline).
The red leg comes from `gate-logs/C4-verify.log`: **36/39 FAIL**, every one an `AssertionError` on the cell's own claim (no import errors).
The 3 green cells are (g) and the two `none`-mode (i) cells, as the brief intends.
I also reverted each production hunk on its own, on a scratch copy: 36 of 37 turn the module red.
Probes are in `probe/` (cwd), and none of them write to the target.

## Findings

- NEEDS-HUMAN [impl] — **With `lanes = 1`, the run relaunches A's forging builder, which writes into B again after B is held.**
  - Where: `template/src/pdca_harness/flow.py:4533` builds from `live()` on every pass. `live()` (`flow.py:4512`) leaves out only named bundles and their dependents, never A itself. A stays PLANNED after its refused Do, so `_beat_sweep_serial` (`flow.py:996`) relaunches A's unconfined builder on every later pass for as long as a clean sibling keeps the wave going (the all-terminal check at `flow.py:4638` stays false while A is PLANNED).
  - Concrete case: A=`issue_10` forges B=`issue_20`, and `issue_40` is a clean bundle in the same wave. The run spawns `['issue_10','issue_40','issue_10','issue_10','issue_10','issue_10']`, so A's builder plants into B 5 times. B's tree at the end of the run is not the tree A's first builder left.
  - What breaks: the criterion "With `[driver].lanes = 1`, B's files (every byte under B) are the same at the end of the run as when A's builder finished". It also makes the hold line's "nothing more is … written into it" (`flow.py:4353`) and `docs/04-do.md:1050` untrue. Each relaunch is a fresh unconfined builder that has already broken out once.
  - Why the suite misses it: the cell's own (h6) run spawns A 5 times (`['issue_10','issue_30','issue_40','issue_10','issue_10','issue_10','issue_10','issue_50']`). The fake `_builder` (`template/tests/test_flow_forged_sibling_publish.py:202-210`) replays the same `plant` on every spawn, and `sib._forge` writes identical bytes, so `_unchanged` (`:414`, through `_b_kept_out` `:824`) cannot fail. With a planter that writes a per-spawn counter into B, `test_h6_a_named_bundle_is_no_accepted_sibling` fails: `planted-by-A.txt: b'spawn 5\n' != b'spawn 1\n'`. That breaks the rubric's "a test must be able to fail".
  - Fix: once a bundle's own Do has named something, run no further Do of that bundle in this run. A stays PLANNED and unpublished, as the brief already requires. Also make the fake planter vary its bytes per spawn, or assert A is spawned once.
  - If relaunching A is intended, the byte-identical clause has to be amended instead, and that is the human's call.

- NEEDS-HUMAN [impl] — **A bundle's hold line is never upgraded, so a bundle first held as a dependent and then forged directly gets no named-bundle line.**
  - Where: `_Holding._now` prints a bundle's line only the first time it sees it (`if n not in self._said`, `flow.py:4320-4321`).
  - Concrete case: A=`10` forges B=`20`. C=`30` declares `Depends on: 20` (wave 1). D=`40`, later in wave 0, forges C to COMPLETE (#1038 names `issue_30`).
  - Result: `holds == {'20': 'do-named', '30': 'do-named'}` and `results['30'] == 'COMPLETE'`. C's only stderr line is the dependent's line (`flow.py:4367-4376`): "issue_30 held because of issue_20 … check issue_20 by hand, then re-run `pdca flow 30`".
  - What that line lacks: any statement that C's own state must not be trusted, the `pdca publish 30` warning, and the note on what a later run does. All three are hold-line elements the criterion requires for a named bundle.
  - Its advice is also wrong: `pdca flow 30` skips C as already complete, and `pdca publish 30` would publish D's forgery.
  - Fix: print again when a bundle's reason goes from dependent to named (track the reason in `_said`, not only the name), and add a cell for this case.

- P3, not gating — **One production clause still has no test that can fail.** Of my single-hunk reverts, only one leaves the module green: dropping `and n not in done` at `flow.py:4317`.
  - That clause keeps a dependent the run already accepted out of the hold. Without it, later folds would drop that dependent, and its carried branch would be reported "unchecked", which fails the run.
  - No cell has an accepted dependent of a bundle named later. The other 36 reverts each turn the module red, so the carry-forward finding "Several production hunks have no test that can fail" is otherwise closed.
  - Answer with a cell or a follow-up issue.

## Attempted refutations that did not land

- **(i) green both ways:** the brief says the pre-fix run "does not crash here". That is wrong under `stack`: pre-fix, `_fold_lines` → `publish._resolve_target` raises `IsADirectoryError` / `UnicodeDecodeError` on B's spoiled brief (C4 log). The two stack-mode (i) cells going red is this patch fixing an existing crash, and the module docstring says so. It is not a defect.
- **Names lost on some Do exit:** every `_after_builder` call that can name siblings is followed by `_tell_run` (`leaves.py:7504`, `:7567`). That covers copy-in refusal, `_RetryHalt` and the builder's own failure, and `_after_builder` never raises. Mutating out either call turns (b) or 35 cells red.
- **Real fold reads a held B through `carried`:** `integrate._carried_tips` only walks bundles in `accepted` (`integrate.py:1593`). `_takers` keys every carried name (`integrate.py:1549`), so the new `takers[name]` in `_report_late_rewrites` cannot raise `KeyError`.
- **Hold swapped out by a nested run or a per-lane config copy:** `_drive_and_act` has only two callers (`flow.py:5700`, `:5883`), neither nested. Config is shared across lanes, not copied (no `dataclasses.replace(cfg…)` anywhere).
- **Lane locking:** the pool checks `_held_now` under `cond`, which takes only `_Holding`'s RLock. A lane thread reporting a naming takes only the RLock. I found no lock-order inversion.
- **Partners:** only a `Conflicts with` partner scheduled after B is held (`waves.py` orients lower name before higher). A partner scheduled before B does not build on B, and the docs amendment states this.
- **Rubric, template in step:** there is no `template/` copy of `docs/04-do.md`. `Config.do_named` is runtime-only (`init=False`), not a `pdca.toml` key.

## Where the reviewer could have been fooled

`check-gates.json` reports `overall: pass` on C4's red→green, and that red→green is real. But the claim behind the (h) cells, "B's tree is unchanged from the end of A's builder", holds only because the fake builder rewrites the same bytes on every spawn. A real builder relaunched by the run would break it (first finding).

<!-- pdca:leaf-complete -->
