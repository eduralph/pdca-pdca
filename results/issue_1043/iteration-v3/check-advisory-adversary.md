# Check advisory — adversary (issue #1043, check-leaves-concurrent, iteration 3)

I tried to refute the red→green evidence, the fix and the verdict. The C4 evidence holds up. I found three gaps: two are test gaps on the width > 1 path, and one is a conflict inside the brief.

## Findings

- NEEDS-HUMAN [impl] — **No test fails if a pooled leaf loses its prompt or never gets EOF** (`template/src/pdca_harness/progress.py:436`, `progress.py:582`). At width > 1, every real leaf's prompt goes through the new `_feed_stdin` writer thread. I tried three mutations against the 38-test module:
  - drop `stdin.write(text)`, so the leaf gets an empty prompt: **38/38 pass**;
  - drop `stdin.close()`, so the leaf never gets EOF: **38/38 pass**.

  With the second mutation, a pooled child that reads stdin to EOF (as `claude -p`, `codex exec` and gemini do) hangs until it is cancelled. Probe: `sh -c 'wc -c >&2'` inside `progress.cancel_scope`. Production finishes in 0.0 s and returns `(0, '17000\n')`. The mutant is still running after 6 s, so every real Check leaf at width > 1 would hang. Every leg that feeds a prompt feeds it to a child that never reads stdin (`SLEEPER_ARGV`, `template/tests/test_check_leaf_concurrency.py:68`; `BIG_PROMPT`, `:72`).

  Fix: add one pooled real-path leg (`_real_leaf` at width 0) whose child echoes its stdin, e.g. `sh -c 'wc -c >&2'` or `cat >&2`. Assert that the leaf completes and that the tee'd or returned output matches the prompt. Rubric: "a test must be able to fail". P3.

- NEEDS-HUMAN [impl] — **No test pins the width > 1 heartbeat cadence** (`template/src/pdca_harness/progress.py:489-490`). I deleted the `continue` that holds the heartbeat at `interval` while the wait polls every `_CANCEL_POLL` (1 s). All 38 tests still pass. Effect: each pooled leaf prints `… still working` and runs its `status()` probe and memory `telemetry()` sampler every 1 s instead of every 15 s. That is 15× the heartbeat lines per leaf and 15× the `*.memory.jsonl` samples. Brief Design §5 says "the heartbeat cadence stays `interval`". Leg (f) cannot see this: it uses `interval=1` (`test_check_leaf_concurrency.py:932`), which equals `_CANCEL_POLL`.

  Fix: run leg (f)'s width > 1 half with `interval=3` and a child of about 3.5 s, and assert exactly one heartbeat line. P3.

- NEEDS-HUMAN [human] — **A sibling that always raises keeps the reviewer from ever finishing at width > 1, so the round's outcome depends on scheduling.** Probe setup:
  - The reviewer goes through the real `leaves._invoke_leaf_resilient`, running a `generic` `sh -c "sleep 1"` child.
  - One advisory leaf has `family = "gemini"` and the override `[families.gemini] temp_roots_off_argv = "x"`, which is not a list. `families.resolve` raises `ValueError` (`template/src/pdca_harness/families.py:190`), reached through `cfg.profile(leaf)` in `_check_leaf_confinement` (`leaves.py:9029`).

  Over three `advance` calls (BUILT, then two CHECKED resumes):
  - width 1: `check-review.md` is filed on the first call;
  - width 0: it is **never filed**. Each resume re-runs the reviewer, and the sibling's immediate raise cancels it (`leaves.py:10110-10111`).

  The patch does what brief Cases → Leaf outcomes asks (brief.md:70: "one raises … the siblings are cancelled"). That Case conflicts with the brief's Invariant (brief.md:27: "which leaves run, what each writes … must not depend on how the leaves are scheduled").

  When the raise comes early, little is lost: the reviewer is usually cancelled before it spawns. When it comes late, after the sibling's model run (for example an `OSError` while filing its artifact), the reviewer is killed partway through its run on every resume, and that spend is lost each time.

  Decision for the human: keep cancel-on-any-raise, or let siblings finish when a leaf raises an ordinary `Exception` and cancel only on an interruption (Ctrl-C, `BaseException`). P3.

## What I tried that held up

- **The evidence (C4).** Green on the target: 38/38. Red on a scratch copy with only the production hunks reverted and the test kept: `FAILED (failures=43)`. That matches `gate-logs/C4-verify.log`. The module imports only modules that already exist, and it exercises the real `driver.advance` → `leaves.run_check_leaves` → `_invoke_leaf_resilient` → `progress.run_with_heartbeat` path. It is not a mirror of production. The C5 claim holds.
- **Width 1 unchanged.** I diffed stdout, stderr and the artifact set of a two-`advance` stub round, pre-fix against post-fix: identical.
- **Ctrl-C scope in the docs** (`docs/09-configuration-reference.md:67`, `template/pdca.toml.jinja:349` block). The only other place `advance` runs on a thread is `flow.py:1073`, and those lane threads are non-daemon, so pool workers outlive a Ctrl-C on the main thread. The package installs no custom SIGINT handler.
- **SIGINT reaching worker-side pre-spawn git calls that are not sessionized** (`_reviewer_target` fetch at `leaves.py:7954`, `_reviewer_repo`'s `git archive`/`add`/`commit`). Each one degrades only the grounding, best-effort. The leaf then unwinds unsettled at `leaves.py:1138`. No false "ran and FAILED".
- **Shared state under concurrency.** `rubric.load` always records its snapshot before fan-out. `_MEMORY_CAP_DECISION` is decided before fan-out. `_reviewer_repo` writes only to its own sandbox copy. The leaf path has no `os.chdir`, no `os.environ` writes and no `signal.signal`. `hold._RUN` is only read there.
- **Doctor budget.** Duplicate ids, stub leaves, vendor-complement, the interactive reviewer and `"off"`/`"infinity"` bounds all agree with the runner's own `_check_width`.
- **Verdict.** I found no unwarranted claim in `check-gates.json`. C4, T2, host-ci-docs and T3 reproduce or agree with their logs. T4 is deferred to publish, as its row says.

<!-- pdca:leaf-complete -->
