# Advisory code review — issue 1127 (iteration 10)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. This review is advisory and gates nothing. Line numbers refer to the patched target at `$PDCA_TARGET`.

**Overall:** I found no P1 or P2 correctness bug.

I traced these paths and they hold:
- **Choke points.** All the run's access to a bundle goes through `_isolate`, `state.state` (which answers `HELD`, and `HELD` is in `HALTED`), the two `_publish_record`s, `declared_deps` / `conflict_map` and `_child`.
- **In-place pruning.** `_build_all` gets a copy of `wave` (`flow.py:4231`), and `run_slot` iterates its own per-slot lists. The only call that prunes in the middle of a pass is `_advance_one`, so no `for d in wave` loop has its list changed under it.
- **`before` keyed by name.** `before` is now a dict keyed by bundle name (`flow.py:4223`, `:4283`). A pruned wave no longer counts as progress, so A's builder is not launched again.
- **Lane threads.** Each lane runs under `contextvars.copy_context()` (`flow.py:1073`). No other thread on the Do path drops the run's context: the only other threads are `progress.py:319`/`:329`, which are output drains.
- **Root case with two Dos.** `_everyone - {key}` (`hold.py:177`) excuses only a Do's own bundle.
- **Gate evidence.**
  - C4: 54/55 tests red on the reverted tree. The one green test is the control (g), `ControlBuiltByTheRun`, as the brief expects.
  - T3: the whole suite is green.

Findings, all P3:

- NEEDS-HUMAN [impl] — **Some hold queries are not guarded, and one fails open on an error.** The module says "a question this record cannot answer answers held, and nothing here raises". Two places break that:
  - `hold.scheduled_deps` (`template/src/pdca_harness/hold.py:559`) returns `None` on an exception. `None` sends `waves.declared_deps` back to reading the held brief, so an unanswerable question becomes a read of B. `scheduled_conflicts` does the opposite: it returns `ANY` on an exception, which fails closed.
  - `Run.holding()` (`hold.py:242-249`) does not catch exceptions, unlike `cause()`. Its callers are `_maybe_run_act` (`flow.py:844`), `publish.held_base_refusal` (`publish.py:1182`) and `sweep._held_lane`. An exception there would leave the run instead of answering "held".

  Neither path can realistically raise today, since both do only dict and path work. Making `scheduled_deps` return `[]` on an exception, and wrapping `holding()`, would match the module's own contract.
- **When the root is named as not checked, the lists that name every hold get very long** (`hold.py:242-249`, `:351-360`). `_reach` lists `completed/issue_*` too. So `holding()` returns every archived bundle and then also adds the summary entry "every other bundle under … (not checked)". The Act-skipped line (`flow.py:848`) and every base-guard refusal (`publish.py:1186`) join that whole list into one stderr line, which in a long-lived instance can name hundreds of ids.

  When `_everyone` is set, the summary entry alone would do for those two messages. The brief's "each with its own line" requirement is about the hold lines, not these.

  A smaller point at `hold.py:435-438`: `holds[_id(key)]` folds `issue_7` and `completed/issue_7` into the same key `"7"`. The cause is the same `not checked` value in practice, so nothing is lost today.
- **The edges are the first ones read, never updated** (`hold.py:310`, `self._edges.setdefault`). If Plan rewrites a bundle's brief inside the run (an `iterate-plan` re-plan, `flow.py:586`) and adds `Depends on` / `Stacks on` naming a held bundle, the hold still uses the old edges and does not hold the dependent. Only the held bundle's own brief has to stay frozen ("never B's brief as re-read"). An unheld bundle's re-plan is legitimate new scheduling input. I have not reproduced this, so it is low confidence and needs a cell before anyone acts on it.
- NEEDS-HUMAN [human] — **Review bar: a guard added for the hold inside a beat sweep** (`template/src/pdca_harness/flow.py:1063`, `changed = _running(d) and _advance_one(cfg, d)`). The brief says a hold check placed in "the beat sweeps" is a finding. This guard does what `_beat_sweep_serial` (`flow.py:1008`) already does, and it asks the bundle's state, not the hold. It is needed only because cell (m1) watches `_advance_one` calls; `_isolate` (`flow.py:55`) would already skip the beat. I think it is defensible, but the human should confirm it against the "no per-call-site check" bar.

Nothing in the diff duplicates an existing helper. `waves.declared_deps(..., missing=[])` replaces the `bp.exists()` guard in `integrate._prerequisites` with the same behaviour, so it does not add a second path.

<!-- pdca:leaf-complete -->
