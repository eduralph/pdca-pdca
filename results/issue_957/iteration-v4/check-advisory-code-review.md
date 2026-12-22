# Advisory code review: issue 957 (guard reads shell with bashwalker)

Two lenses: correctness bugs the patch introduces, and reuse, simplification and efficiency. Every finding is grounded on the patched tree at `$PDCA_TARGET`. I also rendered the new `_SHIM` with `guard._SHIM.format(...)` and ran it under `sh`, `dash` and `bash`. The arguments were: one with `'`, `$(…)`, a backtick, a backslash and a newline; an empty argument; `''`; and a lone `'`. In all three shells the shim gave the hook the same correctly single-quoted line. Here bashwalker could not be imported by the system `python3`, so the hook verdicts come from the frozen C4 and T3 logs, not from new runs.

## Findings

- NEEDS-HUMAN [human] — **The shim refuses ordinary Markdown PR bodies from non-claude leaves.** `template/tests/test_guard_parser.py:508-516` pins this as intended. A body containing a Markdown link (`[#957](https://…)`) is reported untrusted by bashwalker ("subscript"). It names `gh`, so the shim exits 2, and the leaf must retry with `--body-file`. The shim quotes every argument itself (`template/src/pdca_harness/guard.py:44-58`), so this is not caused by how the model quoted the text. Every non-claude builder or publisher that passes a PR body with a link or `[x]` checkbox inline will be blocked once, then succeed after the rewrite. This follows criterion (3) as written, and the message gives advice that works. Still, it is a cost to builder throughput that a human should accept knowingly (or hand to #898). Skip this if it is already among the deferred findings.
- **`with_guard_python` overwrites a `PDCA_GUARD_PYTHON` the operator set.** At `template/src/pdca_harness/guard.py:117-119`, `{**base, GUARD_PYTHON_ENV: …}` replaces any value already in the leaf env whenever `<root>/.venv/bin/python3` exists. The hook's message (`template/.claude/hooks/builder_guard.py:105-108`) tells the user to "set PDCA_GUARD_PYTHON", but under a driver-spawned leaf that advice has no effect. This fails closed (the instance venv is the right default), so it is P3: either keep an existing absolute value, or have the message say the driver sets the variable. Not tagged NEEDS-HUMAN.
- **A fragile identity lookup in `_command`.** `template/.claude/hooks/builder_guard.py:130` finds the head with `next(i for … if w is head)`. This relies on `bashwalker.command_head` returning the same `Word` object that sits in `invocation.words`. That holds for the pinned 0.2.1 (C4 green), but if a later bashwalker returns a copy, `StopIteration` reaches `_run` and every `gh` line is blocked with "the guard failed while reading it (StopIteration)". It fails closed, so this is a note for whoever moves the pin (ADR-0024 says a pin move is a change of its own). No action needed now.

## Lenses with no finding

- **Exit codes:** `_run` combined with `os._exit` (`builder_guard.py:304-327`) holds every path to 0 or 2.
- **Re-run:** it is bounded by `PDCA_GUARD_RERUN` and a 30 s timeout, and a child exit other than 0 or 2 falls through to the missing-parser verdict (`:229-265`).
- **JSON input:** non-object JSON and a non-string `command` both exit 0 (`:278-286`).
- **Python 3.8 syntax:** `from __future__ import annotations` covers the module-level `str | None` annotation.
- **Shim quoting:** the `${{…}}` and `\\\\` escapes in the format string render correctly, as described above.
- **Pin in step:** `tests/test_workflows.py:105-116` now keeps the CI pin equal to the template pin.
- **Leaf env:** `leaves.py:899` adds the key after `drop_env`, on a copy, without mutating its input.
- **Reuse:** the `PDCA_GUARD_PYTHON` name is defined twice (`guard.py:98`, `builder_guard.py:75`). This is unavoidable because the hook must stay standalone, and `test_a_leaf_the_driver_spawns_finds_the_instance_interpreter` (`test_guard_parser.py:339-362`) checks the two end to end.
- **Efficiency:** no needless work in hot paths.
- **Rubric classes:** none of the rubric's recurring defect classes (partial state, persistence order, locks, Markdown parsing, workflow path handling) is touched by this diff in a way that introduces one.

<!-- pdca:leaf-complete -->
