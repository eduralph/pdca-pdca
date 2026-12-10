# Advisory code review — issue #1032 (gemini builder: argv + env confinement)

Lenses: correctness bugs the patch introduces; reuse, simplification and efficiency.
Every line cited is on the patched tree at `$PDCA_TARGET`.

**Verdict: I found no correctness bugs.** The findings below are P3 cleanups and
test-coverage notes. None blocks the patch, and none is tagged NEEDS-HUMAN.

## What I checked and found sound

- **`drop_env` reaches the spawn.** It goes from `_Launch` (`template/src/pdca_harness/leaves.py:4912`)
  through `_invoke_leaf_resilient`'s `**kw` to `_invoke`, which applies
  `_leaf_env(env, drop_env)` (`leaves.py:830`). The `GeminiSpawnedEnv` cell runs a real
  stand-in builder and checks the env that builder actually starts with, not only the overlay.
- **The env pin.** `leaves.py:5960-5962` sets `GEMINI_SANDBOX=true` only under an "on" argv,
  and keeps an inherited value that already turns the sandbox on. When the argv also carries
  an "off" word, the pin still sets `true`. That only tightens the sandbox, and the
  unconfined line is printed anyway.
- **The retry re-scan.** `leaves.py:6420-6427` adds `unconfined` to `nonlocal`. Both the
  normal path and the `_RetryHalt` path reach `_after_builder` from the `finally` with the
  updated value. A `.env` found at launch is not reported again on a retry, because its
  reason text is already in the line.
- **The bounded `.env` read** (`_dotenv_sandbox_key`, `leaves.py:6014-6046`):
  - the read loop has no off-by-one (it stops at `MAX + 1` bytes or at EOF);
  - a FIFO does not block the driver (`O_NONBLOCK`, then `fstat` finds it is not a regular file);
  - the descriptor is closed on every path;
  - an error that is not `ENOENT`/`ENOTDIR` counts as unconfined, which is fail-closed.
- **The argv reader** (`families.py:437-467`). Every spelling it cannot classify as "on" is
  read as "off", for example `-s=false`, `-s5`, `--no-sandbox=…`, and yargs' last-wins
  `--no-sandbox -s`. That is the fail-closed direction the rubric asks a guard to take.
- **The T3 reds are not caused by this patch.** `gate-logs/T3-suite.log:2106` and `:5914`
  are the claude publisher `['PATH'] != []` failure. The `test_render_then_slice` red at `:83`
  is the rendered suite failing, with an `overloaded_error 529` in the same output.
  `test_builder_sandbox_gemini` appears in none of them.

## Findings

- **P3 reuse:** `template/src/pdca_harness/leaves.py:5980-5981`. `_gemini_unconfined` writes
  out by hand the instance root / bundle root / Do output base triple. `_fenced(d, cfg)`
  (`leaves.py:4030`) already returns that list, plus `("bundle", d)`, which the gemini path
  skips anyway: `_inside(p, d)` causes a `continue` first. Using
  `[e for e in _fenced(d, cfg) if e[1] != d]` (or just `_fenced`) would leave one definition
  of "what a builder may not reach". The codex screen at `leaves.py:5894` has the same copy.
  This fits a follow-up issue rather than this PR.
- **P3 test coverage:** `template/src/pdca_harness/families.py:485-503` and
  `leaves.py:5982-5984`. The docs advertise several `--include-directories` cases
  (`docs/04-do.md:1138-1142`): a relative path (read against the cwd), `~` expansion, a
  comma-separated list, and the `--includeDirectories` spelling. No test cell exercises any
  of them. The only widening cells use absolute single paths
  (`template/tests/test_builder_sandbox_gemini.py:877-887`). Likewise, the short-flag
  branches `-s=false` and `-s5` (`families.py:459-461`) have no cell. The code reads them
  correctly, but nothing would catch a regression. One cell each in `GeminiWidening` and
  `GeminiArgv` would cover them cheaply. The brief does not require these cells.
- **P3 simplification:** `leaves.py:6423-6427`. Duplicate retry-time `.env` reasons are
  caught with a substring test against the joined `unconfined` string. It works, because each
  reason holds the full JSON-quoted path. A small `set` of reasons already reported would say
  the intent more directly and would not depend on how the line is formatted. This is a
  cosmetic change.

<!-- pdca:leaf-complete -->
