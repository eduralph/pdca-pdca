# Advisory code review — issue 843 (wave_mode = "none")

Lens: correctness bugs the patch adds, plus reuse and simplification. I read the source diff (cli, config, flow, gates, merged, publish, waves) and the new test file against `$PDCA_TARGET`. All gates passed (T3: 3055 tests OK; C4: red before the fix, green after).

I found no correctness bug that blocks the change. The round-1 to round-3 carry-forward items are addressed in code and covered by tests:
- The (f) look-up now matches `baseRefName` (`template/src/pdca_harness/publish.py:627`, `:449`) and prints gh's stderr first.
- The Onto-branch record writes a digest.
- The `same_wave` stub records its argument and the test asserts `[None, None]` (`template/tests/test_flow_wave_mode_none.py:214`, `:331`).
- There is a no-digest note case.
- "In the run, but pushed no branch" is checked before the record is read (`template/src/pdca_harness/flow.py:2732`).
- The re-run compares the target (`_off_target`).

The edge cases I traced also behave as the brief asks:
- Close/no-fix and no-target bundles return `""` before the `pushed` check.
- An unreadable patch fails closed.
- The `--no-publish` and stub-publisher runs skip the check.
- A split parent (seed) keeps its old hint.

Findings:

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/flow.py:2740-2741`: the hold reason for a record with an empty `pr_url` always says "`gh pr create` opened no PR for it". `pdca publish <id> --no-pr` (`template/src/pdca_harness/cli.py:399`, `:497`) writes exactly that record on purpose, with rc 0 and no `gh pr create` run. A later `pdca flow <id>` under `"none"` then holds it (exit 3, which matches the brief's definition) but blames a create that never ran. Fix: word the reason neutrally, e.g. "its branch … is pushed, but its record names no PR". Low impact, wording only.
- `template/src/pdca_harness/gates.py:570` repeats the mode test (`if cfg.wave_mode != "none" else ""`) instead of calling `publish._wave_marker(cfg, bundle)[0]`. The `_wave_marker` docstring (`template/src/pdca_harness/publish.py:832`) calls itself "the one gate on the marker for every reader that takes a `cfg`", and this reader does take one. Using the helper keeps that claim true and leaves one place to change when 844 redefines the mode. This is a cleanup; behaviour is the same either way.
- `template/src/pdca_harness/waves.py:197-200` (`_DEP_FIELDS`) lists the same three brief readers as `waves.declared_deps` (`waves.py:49-58`). It needs the field labels, so a straight reuse does not fit. If a fourth prerequisite field is ever added, both lists must change together. Optional: build `declared_deps` from `_DEP_FIELDS` so there is one list.
- `template/src/pdca_harness/publish.py:258` (not changed by this diff, but now reached under `"none"`): `wave_stacked = cfg.wave_mode != "merge" and bool(wave_base)` still means "stack" by "not merge". It is harmless today, because `_wave_marker` returns `""` under `"none"`, so `wave_base` is empty. The brief made every other wave-boundary check say `== "stack"` explicitly (`flow.py` carry, `own_bases`, `same_wave`, the fold branch). Changing this one to `== "stack"` would match that and would not depend on `_wave_marker`'s blanking. Optional.

No other correctness, resource, or test-strength problems found in this diff.

<!-- pdca:leaf-complete -->
