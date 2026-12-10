# Advisory code review: issue #1032 (gemini builder argv, env and `.env` confinement)

Two lenses: correctness bugs the patch introduces, and reuse, simplification or efficiency. Every line number below is in the patched target at `$PDCA_TARGET`.

## Correctness

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:5922`: an adversarial `.env` can get past the `.env` guard by changing the whitespace around the key. `_DOTENV_SANDBOX_KEY` allows only `[ \t]` before the key, after `export` and before `=`/`:`. dotenv's `LINE` regex uses JS `\s` in all three places, and JS `\s` also matches `\v`, `\f`, NBSP and a BOM (`﻿`). I checked this against node: `"﻿SANDBOX=1"`, `"\vSANDBOX=1"`, `"\fSANDBOX=1"` and `" SANDBOX=1"` all parse as key `SANDBOX` under dotenv's regex. The patch's regex matches none of them.
  - Why it matters: `SANDBOX` is the key the env pin cannot defend. It is dropped (`drop_env`, `:5953`), so the environment lacks it, so the `.env` value takes effect. A builder attempt that writes `\vSANDBOX=1` into its lane `.env` switches off gemini-cli's sandbox for the retry and for every later Do in that lane. No "ran unconfined" line appears, and the brief makes that line the guarantee.
  - Fix: match the JS whitespace set, e.g. `[\s﻿]*` in place of `[ \t]*` (Python's `\s` in str mode already covers `\v`, `\f` and NBSP), and `[\s﻿]+` after `export`.
  - Add a cell for this: a lane `.env` whose key is preceded by `\v` or a BOM.
- `template/src/pdca_harness/families.py` (`gemini_dirs`, added at patch line 157; locate it by name): it takes exactly one word after a bare `--include-directories`. If gemini-cli declares this option `type: 'array'` and yargs parses arrays greedily, then `--include-directories /ok /instance/root` grants both directories and the widening check sees only `/ok`. The build cites `config.ts:469-476` for "one directory or a comma-separated list per use". Please confirm that the option is not greedy at 47337ee. If it is, read every following non-option word. This argv is set by the operator, so it is low severity.
- `docs/04-do.md:1148-1149`: the text says "An argv without `-s` is launched with its environment as it was". But `_gemini_launch` drops `SANDBOX` unconditionally (`leaves.py:5953`), and the sentence just before says so. The code is safe; only the doc wording is inconsistent. Say "with its `GEMINI_SANDBOX` as it was" or similar. This is a P3 docs nit.
- `template/tests/test_builder_sandbox_gemini.py` (`_Lane.setUp`, patch lines 544-551): the host-`.env` skip ignores an ancestor `.env` it cannot read (`except OSError: pass`). Production flags that same file ("could not be read", `leaves.py:_dotenv_sandbox_key`). On such a host every no-line cell would fail spuriously instead of skipping. Skip on `PermissionError` too. This is a P3 test robustness issue.

## Reuse and simplification

- `families.py` `gemini_sandbox_signals` and `gemini_dirs` (patch lines 111-177): each has its own copy of the same argv walk (stop at `--`, split on `=`, take the next word as the value). `codex_options` (`families.py:238`) already does this for codex. One shared tokenizer for gemini (or a generalized `codex_options`) would remove the duplicate loop and keep the two readers consistent on `--` and `=` handling. This is a P3 and not blocking.

## Gate evidence

- T3 (`gate-logs/T3-suite.log`, not gating) fails in `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`. The failing subtest is `family='claude'`, and the `PATH` value differs between the git probe and the leaf env. The root suite's `test_render_then_slice` also fails, apparently on that same driver-suite run, with 529 retries in its output. The patch does not touch the publisher path or `_with_sandbox_bin`, and this host has `/usr/local/lib/pdca-harness/sandbox-bin`. That points to a host or environment cause, not this diff. I did not file it as a finding, but the human should confirm it also fails on the base before treating T3 as unrelated.

Apart from the above, the diff is clean on both lenses. Specifically:

- The retry re-scan correctly joins `unconfined` before `_after_builder`'s `finally` (`leaves.py:6400-6405`).
- The FIFO, directory and size-cap handling in `_dotenv_sandbox_key` is sound.
- The driver's own grants are correctly excluded from the widening check.
- `drop_env` is threaded through to `_invoke` (`leaves.py:6432`).
<!-- pdca:leaf-complete -->
