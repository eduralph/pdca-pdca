# Advisory code review — issue 957 / guard-loads-pinned-bashwalker

Two lenses: correctness bugs the patch introduces, and reuse, simplification or efficiency.
I grounded every line on the patched target. I found no blocking defect. The hook
(`template/.claude/hooks/builder_guard.py`) handles each failure the brief lists: it reads
the command before it searches, starts at most one candidate, accepts a verdict only after
the `_LOADED` handshake, has a 30 s bound, flushes its streams in `_exit` and returns only 0
or 2. The new suite covers each of these paths and the matching red leg.
`_spawn_env` (`template/src/pdca_harness/leaves.py:854-862`) reuses `_leaf_env` and
`_with_sandbox_bin` and does not duplicate them. The publisher's git pre-check now builds its
env through the same composition (`leaves.py:8015`), so the two cannot drift apart.

## Findings

- NEEDS-HUMAN [human] — The driver's probe and the hook's re-run can disagree about whether
  the driver's Python has bashwalker, and the hook then blocks with no fallback.
  - The probe at `template/src/pdca_harness/leaves.py:831` runs `find_spec` in the driver
    without isolation, so it also finds a bashwalker that only `PYTHONPATH` or the user's
    site-packages provide.
  - The hook re-runs that Python with `-I` (`template/.claude/hooks/builder_guard.py:185`),
    which skips `PYTHONPATH` and the user's site-packages, so the re-run cannot import it.
  - A set `PDCA_GUARD_PYTHON` is never passed over (`builder_guard.py:177`).
  - Result: take a driver started as `PYTHONPATH=src python3 -m …` on a system or user-site
    Python that holds bashwalker. It gives every leaf `PDCA_GUARD_PYTHON=/usr/bin/python3`,
    and every `gh` call is blocked with the criterion (3) message. The leaf never falls back
    to an instance `.venv` that would have worked.
  - This fails closed, so it is safe. It is a usability trap, though, and the block message
    blames the missing parser, which does not match what the operator sees.
  - The brief asks for exactly `find_spec`, so changing it is a scope decision. One option is
    to probe the way the child runs: `sys.executable -I -c "import importlib.util,sys;
    sys.exit(importlib.util.find_spec('bashwalker') is None)"`, still once and still cached,
    and still never importing bashwalker in the driver. The test helper `_bashwalker_problem`
    (`template/tests/test_guard_parser.py:139-146`) already checks under `-I` for this
    reason. The other option is to accept the trap and document it in ADR-0024.
- Note, not NEEDS-HUMAN — Every candidate, fake `gh` and stub leaf in the new suite is a
  `#!/bin/sh` script (`template/tests/test_guard_parser.py:227`, `:446`, `:581`, `:683`).
  On Windows, criterion (4)'s Windows-layout cell (`:381-390`) therefore tests only the
  path *search*, and only on POSIX. A native Windows start of `.venv\Scripts\python.exe` is
  never exercised. CI is Linux-only, so this is a coverage limit and not a defect. A P3
  follow-up issue is enough if Windows hosts matter.

Reuse and simplification: nothing to raise. Checking `_guard_parser_lock` and the
one-element list cache under the lock (`leaves.py:820-834`) costs nothing, because it runs
once per spawn. It is also simpler than `functools.lru_cache`, which offers no guarantee of
a single call when two threads call at once (that race is the iteration-6 finding).
<!-- pdca:leaf-complete -->
