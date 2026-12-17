# Adversarial review — issue 1043 / check-leaves-concurrent

**Verdict: I could not refute the fix.** The red→green evidence holds up. The four findings below are all P3: gaps in test pinning and in the docs. None of them breaks the Invariant.

## What I tried to refute, and could not

- **The evidence.** I re-ran `cd template && PYTHONPATH=src python3 -m unittest tests.test_check_leaf_concurrency` at `$PDCA_TARGET`: 29 tests OK, as in the green leg. The red leg in `gate-logs/C4-verify.log` is a real behavioural red: the module loaded, 29 tests ran, and there were 33 FAIL (subtests) and no load error. Each red fails for the right reason: the leaves ran one at a time, there was no doctor row, `progress.cancel_scope` was missing, or the knob was `None`.
- **The production path.** The tests drive the real `driver.advance` → `leaves.run_check_leaves` → `_run_pooled`. Leg (e) spawns real children through `leaves._invoke_leaf_resilient` (`template/src/pdca_harness/leaves.py:1074`) and `progress.run_with_heartbeat`. Only the two sandboxed runners are stand-ins, and in one test `_invoke` is too, as the brief allows. I found no parallel re-implementation.
- **Mutation testing.** I ran it in a scratch copy, one hunk reverted at a time. Each of these turns the suite red:
  - the pre-attempt `raise_if_cancelled` (`leaves.py:1138`);
  - the backoff `cancel.wait` (`leaves.py:1190`);
  - the pre-spawn cancel check (`progress.py:310-311`);
  - the straggler sweep on cancel (`progress.py:519-520`);
  - the duplicate-id collapse (`leaves.py` `_check_width`).

  So the previous round's "untestable cancel point" findings are fixed.
- **The fix.** I looked for something that could break it and found nothing:
  - Every catch on the leaf path is `except Exception`, so `Cancelled` cannot be settled by mistake. The confinement check (`leaves.py:9014-9050`) is static, with no probe a Ctrl-C could kill into a settled "not spawned" log.
  - `lane` is a `threading.local` that each worker re-pins.
  - `assemble` sorts the advisory artifacts by name (`assemble.py:408`, `:590`), so the order of the summary does not depend on scheduling.
  - The width-1 path is the old two calls, byte for byte. I checked the reworded retry `print` string and it is identical.
- **The `bpo-45274` reason for polling `done` instead of joining threads** (`leaves.py:10061-10066`, `:10110`). This cannot be told apart on Python 3.14: replacing the poll with `Thread.join()` still passes. That is not a refutation; the risk is specific to Python 3.12 and T3 runs only 3.14.

## Findings

- NEEDS-HUMAN [impl] — **Three doctor-budget cases from the brief have no test that can fail** (P3). They are listed under Brief → Cases → Doctor budget:
  - `"N%"` caps (`template/src/pdca_harness/doctor.py:504-505`);
  - `"infinity"` read as no bound (`doctor.py:554`);
  - no `/proc/meminfo` → WARN (`doctor.py:547-549`).

  A concrete case: replace the `%` branch of `_cap_bytes` with `return 0` and all 29 tests still pass. Yet `leaf_memory_max = "60%"` with a reviewer and two advisory leaves at width 0 goes from `WARN … 110.5 GiB of 61.4 GiB RAM` to OK. Deleting the `infinity` test, or turning the `ram is None` WARN into `None`, also passes. Each case can be tested without depending on the host:
  - `"60%"` × 3 leaves is always more than RAM, so it must WARN; `"1%"` × 3 must be OK;
  - a leaf with `memory_max = "infinity"` must WARN "nothing bounds";
  - `_check_leaf_budget(cfg, None)` must WARN "host RAM unknown".

  The rubric says "a test must be able to fail".
- NEEDS-HUMAN [impl] — **The pool's two shared-state guards are not pinned by any test** (P3). They are the rubric snapshot taken before fan-out (`template/src/pdca_harness/leaves.py:10068`) and the run-wide memory-cap decision made before fan-out (`leaves.py:10070-10071`). Deleting either one leaves all 29 tests green. The rubric guard matters because `rubric.load` checks and then writes without atomicity: `snapshot.exists()` at `rubric.py:188`, then a truncating `write_text` at `rubric.py:249`. When no snapshot exists yet, a leaf that reads while a sibling is mid-write gets `""`. That leaf is then judged without the rubric while its sibling gets it, which is exactly what Brief → Cases → Shared writes rules out. The same holds for `progress._release` (`progress.py:525`): removing it also passes, because the escapee test (`test_a_process_outside_the_group_cannot_hold_the_round`) never blocks on it.
- NEEDS-HUMAN [impl] — **At width > 1, the output of a stream-less leaf is not fully prefixed, although the shipped docs say it is** (P3). For `generic` and `gemini` leaves, `run_with_heartbeat` leaves stdout on the terminal (`template/src/pdca_harness/progress.py:319-320`, "stdout stays live"). The child's stdout therefore reaches the terminal raw, without the prefix and mixed with its siblings' output. I probed this inside `progress.cancel_scope(ev, prefix="[gem] ")` with `sh -c "echo model-answer-on-stdout; echo note-on-stderr >&2"`. stdout read `model-answer-on-stdout` with no prefix; stderr read `[gem] note-on-stderr`. Brief leg (f) only requires stderr and heartbeat lines, so the test is right. But `template/pdca.toml.jinja:334-335` ("at width > 1 each leaf's terminal lines start with `[<id>] `") and the `cancel_scope` docstring (`progress.py:73-75`) promise more than that. The cheap fix is to narrow the wording to "tee'd stderr and heartbeat lines". Whether to also pipe stdout and prefix it (which turns the child's stdout from a tty into a pipe) is a separate decision for the human.
- NEEDS-HUMAN [impl] — **The Ctrl-C scope in the docs is still slightly wrong** (P3). `docs/09-configuration-reference.md:67` and `template/pdca.toml.jinja:337-339` say Ctrl-C cancels the round "where the round runs on the driver's own thread (`lanes = 1`, or a single bundle)". The rule is actually per wave: serial only when `cfg.lanes <= 1 or len(bundles) <= 1` (`flow.py:995`). A concrete counterexample: `lanes = 2`, a wave of two bundles, and one of them has already reached sign-off. The remaining single bundle still takes its Check on a `pdca-lane<N>` thread (`flow.py:1027-1031`, `:1073`), so Ctrl-C does not cancel its pool. Writing "a wave of one bundle" would fix it.

Note: running the suite in place at `$PDCA_TARGET` left `__pycache__/` directories under `template/src/pdca_harness/` and `template/tests/`. Both are gitignored and the source is unchanged. Every later experiment ran on a scratch copy with bytecode writing turned off.

<!-- pdca:leaf-complete -->
