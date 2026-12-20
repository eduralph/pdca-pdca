# Advisory code review — issue 909 (gate run held to the provenance rule)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Each finding is grounded on the patched target at `$PDCA_TARGET`. The frozen gate evidence is all green (`gate-logs/C4-verify.log`, `gate-logs/T3-suite.log`). I found no blocking correctness bug. The core flow is sound:
- `_launch` runs after the driver's own pre-row writes.
- `_rows_held` sits inside `rows_on` / `tree`, so the audit runs before the lane is released.
- Logs are written only after `_after_rows` returns clean. The row key order `duration_secs` → `log` is kept.
- `run_settled` returns `None` on refusal, and `driver.settle` maps that to "not settled". The marker stays.

The tests in `template/tests/test_gate_provenance.py` can fail. They cover (a)–(d), including the same-bytes put-back cells for `patch.diff`, `brief.md` and `stack-base`.

## Findings

- NEEDS-HUMAN [human] — `template/src/pdca_harness/cli.py:1252-1255`: `pdca gates <id>` takes no drive claim before it runs. The lane lock in `worktree.for_gate` protects the bundle only when this bundle owns the lane. With isolation off, or on the overflow path, nothing stops `pdca gates` from running beside a live `pdca flow` on the same bundle. Before this patch, that race could only overwrite `check-gates.json`. Now `_after_rows` (`template/src/pdca_harness/gates.py`, the `_scrub_planted` / `_put_back` step) treats anything the live run writes meanwhile as a plant:
  - it deletes `SUMMARY.md`, `check-review.md` or `gate-logs/`;
  - it puts a fresh `patch.diff` back to its launch bytes.

  So the race now deletes or rolls back a live run's output. The rubric says "never sweep a worktree another run or a human still owns". Whether `pdca gates` should take the bundle's drive claim first, as `cli.py:591` does for settling, is a scope decision. The brief does not cover it.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/gates.py:1042`: `_launch` turns a `do_safety.DoRefused` from `_take_hold(..., who="gate run")` into `GateRefused(exc.output)`. That line comes from `do_safety._refuse` / `_refuse_unreadable` (`template/src/pdca_harness/do_safety.py:108-111`, `:650-655`), so it says `leaves: <id> — Do refused: … neither the gate run nor the builder was started`. That is wrong in two ways:
  - The prefix differs from the run's own `gates: <id> — gate run refused:` line, which the CLI and tests key on.
  - It says the builder was not started, but the builder has already run by Check.

  Fix: catch the error and re-issue it through `gates._refuse` with gate-run wording. Do not reuse `exc.output`. This only happens when an entry turns unreadable between `_launch`'s own read and the hold, so it is a narrow race. No test reaches it.
- `template/src/pdca_harness/gates.py:1051` (`_named_owned`): this duplicates `leaves._named_owned` (`template/src/pdca_harness/leaves.py:2706`). The only difference is that the gate version does not exclude `sizing.json`, which is correct for the gate run. A one-line comment on why it is not reused would stop the next reader from merging the two. Nit; not a NEEDS-HUMAN.
- `template/src/pdca_harness/gates.py:1145` (`_open_dirs`): for a changed nested input such as the brief's test path, this chmods each parent directory (`template/`, `template/tests/`) to `u+rwx` and never sets it back. `_opened_to_owner` does set the bundle's own mode back. The effect is limited to a refused run's clean-up of unowned parent directories, so I am reporting it, not escalating it.

No other correctness, reuse or efficiency issues found in this diff. `_launch` and `_audit` each walk the owned entries twice (`_fingerprint` and `_ids`), but that is once per run, not per row, and only `_look` runs per row. It is not on a hot path.

<!-- pdca:leaf-complete -->
