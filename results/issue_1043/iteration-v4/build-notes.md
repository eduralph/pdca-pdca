# Build notes: #1043 check-leaves-concurrent, iteration 4 (Do)

Target: eduralph/pdca-harness @ `main` `a67a0a1`, built in the `$PDCA_WORKTREE` worktree. Every
`path:line` below is on the patched tree (base + this `patch.diff`) unless it is marked *base*,
which means `a67a0a1`.

| file | + | − |
|---|---:|---:|
| `docs/09-configuration-reference.md` | 1 | 0 |
| `template/pdca.toml.jinja` | 24 | 0 |
| `template/src/pdca_harness/config.py` | 33 | 0 |
| `template/src/pdca_harness/doctor.py` | 124 | 0 |
| `template/src/pdca_harness/driver.py` | 16 | 12 |
| `template/src/pdca_harness/leaves.py` | 331 | 23 |
| `template/src/pdca_harness/progress.py` | 255 | 34 |
| `template/tests/test_check_leaf_concurrency.py` (new) | 1392 | 0 |

## 1. Starting point, and what changed since iteration 3

- `iteration-v3/patch.diff` applied cleanly to `a67a0a1`. I took it unchanged as this round's
  starting point and reworked it for the iteration-3 carry-forward.
- Everything iteration 3's notes say still holds for the parts this round did not touch:
  - the runner: `leaves.run_check_leaves` (`leaves.py:9987`) and `_run_pooled` (`:10061`);
  - the cancel scope: `progress.py:35-107`;
  - lane pinning: `leaves.py:10108`;
  - the knob: `config.py:64`, `:477`, `:790`;
  - the two driver call sites: `driver.py:118`, `:191`;
  - the docs.
- **What this round changed:** `progress.py`, `leaves.py` and `doctor.py`, plus the test module.
  The docs, `pdca.toml.jinja`, `config.py` and `driver.py` are byte-identical to v3's.
- **Test module:** 38 → 44 tests. The new ones are 2 in `Cancellation`, 2 in a new
  `PromptDelivery` class, 1 in `OutputPrefix` and 1 in `MemoryBudget`; one `MemoryBudget` test
  was reworked (§2.3).

## 2. Carry-forward (iteration 3), item by item

### 2.1 C5: a setup failure after the spawn settled the attempt with the child still running (v3 `progress.py:442`)

**Cause.** In `run_with_heartbeat`, everything between `Popen` and the `try:` ran *outside* the
`except BaseException` handler that stops the child (*base* `progress.py:320`, `:330` for the
thread starts, `:333-339` for the inline prompt write, `:341-350` for the telemetry baseline, with
the `try:` at `:354`). v3 kept that shape for its pooled prompt-writer thread. So a
`RuntimeError("can't start new thread")` from a pipe thread's `start()` left the child running.
The retry loop's `except Exception` (`leaves.py:1160`) then treated it as a substantive failure
and settled the record (`leaves.py:1196`) while the sessionized child kept running unwatched.

**Fix** (`progress.py`):
- The pipe threads are now constructed before the `try` into one list of `(thread, pipe)` pairs
  (`:389`), and started inside it (`:448-450`). The inline write (`:451-457`) and the telemetry
  baseline (`:458-466`) moved in with them.
- Any failure after the spawn therefore reaches the existing handler (`:519`), which stops the
  child before the exception reaches the retry loop:
  - a sessionized child has its group killed by the existing `_terminate_group` arm;
  - for a pooled leaf, the handler also sweeps stragglers and releases the pipes (`:534-546`).
- `_release` (`:630-650`) now:
  - joins only threads that started (`thread.ident is not None`, `:640`). Joining an unstarted
    thread raises `RuntimeError`, which would replace the original error. The mutation
    `P2-release-joins-unstarted` in §3.4 shows exactly that;
  - closes an unstarted thread's pipe at once;
  - starts `_close_after` under `contextlib.suppress(RuntimeError)` (`:645`), because the unwind
    may itself come from thread exhaustion.
- The docstring now states the contract (`:299-302`).

**Width 1, and why it needed one more arm.**
- `run_with_heartbeat` already promised, for any child, that what `on_spawn` raises "goes on
  once the child has been stopped and waited for" (`:294-299`; *base* `progress.py:250-261`
  kills even a child with no session of its own).
- Moving the setup inside the handler gives that promise to sessionized children only. A child
  with no session of its own has no group for `_terminate_group` to kill. An example is a
  width-1 stream-less `generic` or `gemini` leaf.
- So, at width 1, a `generic` leaf whose prompt write fails would leave its child waiting on a
  stdin that nothing writes to or closes, while the same leaf at width 0 is stopped. That is
  base behaviour at width 1, but it is the very window the carry-forward names, and the
  Invariant asks for one outcome however the leaves are scheduled.
- The new arm (`:527-533`) kills and waits for such a child, but only before the wait begins
  (`waiting`, set at `:447` and `:470`). Ctrl-C during the wait is unchanged for such a child:
  the terminal's SIGINT reaches it, as at base. That is #372's rule for the interactive,
  unsessionized leaves.
- Cost: 8 production lines.
- The normal path keeps its order and output: threads, write, baseline, `start`, loop.

**Kept as it was: the attempt still settles.** The carry-forward asks for the child to be torn
down *before settling*. Under the existing retry policy a setup failure is a substantive failure
(`except Exception` → settled, with a §6 placeholder), at width 1 exactly as at width > 1.

**Rejected: make the setup failure an unsettled interruption** (raise `Cancelled` from the setup
window).
- (i) `Cancelled` is a `BaseException`. At width 1 there is no pool to catch it, so it would
  escape `advance` and crash the cycle instead of settling. The outcome would then depend on
  scheduling, which the Invariant forbids. Avoiding that needs a matching `except Cancelled` arm
  in `_invoke_leaf_resilient` that checks the width. That is a retry-policy change, outside this
  slice.
- (ii) At width > 1, the pool's first-exception path (`_run_pooled`) would cancel every healthy
  sibling over one leaf's local thread-start failure.
- **Diff sketch:** `except RuntimeError as exc: raise Cancelled(...) from exc` around the starts
  (+3 lines in `progress.py`), plus the retry-loop arm (+~6 in `leaves.py`). That is 9 lines that
  change two policies. The shipped fix changes no policy.

**Pinned by:**
- `Cancellation.test_a_pipe_thread_that_cannot_start_stops_the_child_before_its_attempt_settles`
  (`test_check_leaf_concurrency.py:867`).
  - **Setup:**
    - subTests for the stderr reader (the worker's 1st pipe-thread `start()`) and the prompt
      writer (the 2nd);
    - a real `generic` sleeper, spawned by the real `_invoke_leaf_resilient` on a pool worker;
    - the injected `RuntimeError`, which fires only on that worker and only after the spawn;
    - `state.settled_record`, wrapped to capture `(proc.poll(), progress._group_alive(pid))` at
      the moment of settling.
  - **Asserts:**
    - the child was spawned off the main thread;
    - the injection fired;
    - exactly one settle happened, and at that moment the child was already reaped and its group
      gone;
    - the log is settled and names the injected error;
    - stdin and stderr are closed;
    - the bundle reaches CHECKED with `check-review.md`.
- The width-1 arm is pinned by
  `PromptDelivery.test_a_prompt_the_pipe_cannot_carry_fails_the_attempt_at_either_width`
  (`:1131`, §2.4). At both widths it asserts that the reader's child had exited when its attempt
  settled.

### 2.2 C5: the decorrelation record claimed a review that a cancelled round never ran (v3 `leaves.py:10038`)

**Cause.** `_run_picked_advisory` filed the vendor-complement record before `_run_advisory`. The
record is `_file_selection(d, cfg, lapse)`, which writes the note "advisory reviewer '<id>' could
not be decorrelated … it ran same-vendor". A round cancelled while that leaf was still resolving
its target therefore left a note claiming a same-vendor review that never ran. A sequential round
files the note after its reviewer, just before the advisory runs, so a sequential round whose
reviewer raised claims nothing.

**Fix** (`leaves.py:10042-10053`):
- As the leaf starts, a prior attempt's note is dropped (`_file_selection(d, cfg, "")`).
- The leaf runs.
- This round's record (`_file_selection(d, cfg, lapse)`) is filed only once the review has run,
  to its artifact or to its §6 placeholder.
- `_select_advisory`'s docstring (`:9821-9833`) says so.
- No two threads can write the note: under the default selection `_file_selection` is a no-op
  (`:9843-9844`), and vendor-complement picks exactly one leaf.

**Pinned by** `Cancellation.test_a_round_cancelled_before_its_advisory_ran_files_no_selection_record`
(`:812`).
- **Setup:**
  - vendor-complement, whose only leaves (`claude-lens`, `codex-lens`) force the same-vendor
    fallback;
  - width 0, with a stale note seeded in the bundle;
  - the reviewer raises once the picked advisory is in flight;
  - the advisory then takes the real path (`_invoke_leaf_resilient` with the real sleeper).
- **Asserts:**
  - the picked leaf ran beside the reviewer, on a worker;
  - `advance` re-raised;
  - nothing spawned, no artifact, nothing settled, and no note;
  - the resume re-runs exactly `reviewer` and `claude-lens`, and the note then names
    `claude-lens`.

### 2.3 T5: budget only caps that can take part in a fan-out (v3 `doctor.py:582`, `:1236`)

**Cause.** v3 left an id out of the budget only when two or more of its leaves had no `when`.
Take a conditional `memory_max = "off"` leaf that shares its id with an unconditional capped
leaf:
- v3 still counted it, and because "the largest bound stands for the id", it read the id as
  unbounded;
- the result was a false WARN ("nothing bounds the concurrent total") that fails
  `doctor --strict`;
- but every brief that selects the conditional leaf also selects the unconditional one. Two picks
  with one id run one leaf at a time (`_check_width`), so the uncapped leaf never runs beside
  anything.

**Fix.** `leaves._selected_with(spec, other)` (`leaves.py:9754-9766`) is pure and needs no
bundle.
- **Rule:** every bundle that selects `spec` also selects `other` if `other` has no `when`, or if
  both look in the same field and `other`'s substring is part of `spec`'s.
- **Case:** the field comparison ignores case, because `brief.field` lower-cases labels (*base*
  `brief.py:127`). The substrings are already case-folded (`_when_needle`, `leaves.py:2250`).
- **When unsure:** it answers `False` whenever the two conditions alone do not settle the
  question. So a leaf is left out only when it provably never runs beside another leaf.
- **Use:** `doctor._check_leaf_budget` (`doctor.py:548-559`) skips a command-mode leaf when
  another leaf of the same id satisfies the rule. This applies under the default selection only;
  vendor-complement keeps its one leaf per round, largest bound. The docstring (`:515-543`)
  states the rule and keeps the `dup, dup, x, y` resume case.

**Rejected:**
- **Leave out every uncapped leaf that shares an id.** That is unsound. With `bug` and `feature`
  conditions, either leaf can be selected alone beside the reviewer, so an uncapped one does run
  concurrently. `test_conditional_leaves_with_one_id_count_once` (`:1289`) pins that it still
  counts.
- **Evaluate `when` against a brief.** Doctor has no bundle.

**Pinned by** `MemoryBudget.test_a_leaf_never_selected_without_another_of_its_id_is_not_budgeted`
(`:1301`), which has three cases:

| leaves sharing one id | doctor row |
|---|---|
| unconditional capped + conditional uncapped | OK, "2 at once" |
| `Kind`/`bug` capped + `kind`/`bugfix` uncapped | OK, "2 at once" |
| two leaves with the same `when` | no row |

`test_conditional_leaves_with_one_id_count_once` (`:1289`) was reworked. With different
conditions, or with one leaf unconditional, the id still counts once, giving a WARN at `1000T`
with "2 at once". Its old identical-`when` case moved into the new test as the no-row case. Under
the new rule that pair is correctly no row at all, because the round is always one at a time.

### 2.4 No test failed if a pooled leaf lost its prompt or never got EOF (v3 `progress.py:436`, `:582`)

A new class, `PromptDelivery` (`:1063`). Both legs go through `advance` and the real
`_invoke_leaf_resilient` → `run_with_heartbeat`. A watchdog kills a hung child and records that it
did. `_round` (`:1069`) also records the child's return code each time an attempt settles.

- **`test_the_child_reads_the_whole_prompt_and_then_its_end` (`:1116`).** At width 0 the child is
  `sh -c 'exec cat > "$0"' <file>`, and the prompt (`BIG_PROMPT`, 1,114,112 characters) is
  larger than any pipe buffer.
  - It asserts:
    - the leaf ran on a worker;
    - it ended without the watchdog (`cat` ends only on EOF);
    - it wrote its artifact;
    - the file equals the prompt.
- **`test_a_prompt_the_pipe_cannot_carry_fails_the_attempt_at_either_width` (`:1131`).** The
  prompt has a lone surrogate. Run at width 1 and at width 0, it asserts the same outcome:
  - the leaf ran on the driver's thread if and only if the width is 1;
  - the watchdog did not fire;
  - exactly one attempt settled, and the child had already exited when it did;
  - the log is settled and names `UnicodeEncodeError`;
  - there is no artifact, and the child received nothing.

**The second leg exposed a v3 parity bug.**
- v3's `_feed_stdin` caught every failure other than `BrokenPipe` and just closed stdin. At
  width > 1 an unencodable prompt therefore became an empty prompt plus EOF: the child ran on
  nothing, and the attempt could even pass.
- At width 1 the inline write raises and the attempt settles as failed.

**Fix:**
- `_feed_stdin` (`progress.py:594-608`) now hands such a failure to the waiting thread
  (`unfed`, `:437`).
- The wait loop raises it (`:474-475`) inside the handler, which stops the child.
- stdin stays open on that path, so the child never takes part of a prompt, or none, for the
  whole of it.
- `BrokenPipe` (the child went away) stays a non-failure, as it is for the inline write.

An encoding failure happens before any byte is written, so the wait loop always sees it first.
I removed a post-join re-raise I had drafted, because it was unreachable and no test could pin it.

### 2.5 The width > 1 heartbeat cadence was unpinned (v3 `progress.py:489-490`)

`OutputPrefix.test_width_above_one_keeps_the_heartbeat_at_its_interval` (`:1204`) runs a 3 s
child at `interval=2`, width 0, and expects exactly one `still working` line. Without the hold
(`progress.py:495-497`), it prints one line per 1 s poll (§3.4).

## 3. Evidence

### 3.1 Gates, on the final patch

These are this instance's own gate scripts, run the way the driver runs them: `PDCA_WORKTREE`
set, the instance venv (Python 3.14.4), a timeout, and `PDCA_BUNDLE` pointing at a scratch
directory that holds exactly this `patch.diff`.

- **C4** (`engine/scripts/run-verify.sh`): **PASS**, "red without the fix, green with it".
  - Green: `Ran 44 tests in 18.870s OK`.
  - Red (production hunks reverted, `template/tests/*` kept):
    `Ran 44 tests in 102.147s FAILED (failures=51)`. All are assertion failures, with no
    ERROR and no load failure.
  - 36 of the 44 tests fail; the 51 count includes subTests. Every test that pins a
    carry-forward item is among the 36, except the heartbeat test below.
  - The 8 that pass on base assert what base already does:
    - the width-1 order and the width-1 output (2 tests);
    - the three `SameArtifacts` legs, since base runs both rounds sequentially;
    - "no row at width 1";
    - "no selection record filed ahead of the leaves";
    - the width > 1 heartbeat cadence (new). Base never polls faster than `interval`, so it
      beats correctly by construction. The mutant `heartbeat-every-poll` binds this test
      instead (§3.4).

    The brief allows such legs to pass pre-fix; the module as a whole goes red.
  - After the gate, all 8 files were byte-identical to base + patch (blob hashes compared
    against a scratch index built from `a67a0a1` + `patch.diff`).
- **T3** (`run-suite.sh`): rc 1. Every failure has an environmental cause.
  - **Root suite:** 56 tests, 3 errors. All three are `PermissionError` copying the sandbox's
    `.mcp.json`/`.claude/*` placeholders in the worktree root (`tests/test_render_and_run.py:43`,
    `tests/test_render_cli_name.py:63`, `tests/test_update_compat.py:103`). §3.3 reruns them on
    a clean export.
  - **Driver suite:** `Ran 4077 tests in 192.361s FAILED (failures=1, errors=1, skipped=19)`.
    4077 is base's 4033 plus the 44 new tests, which all pass in the full run. The two
    failures are the ones iteration 3 traced to this sandbox and reproduced on base:
    - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`:
      `socket(AF_UNIX)` → EPERM;
    - `test_leaf_sandbox_install…test_real_installed_copy_nests`: the installed `bwrap` is not
      trusted by the leaf rule.
- **C5** (`run-prod-path.py`): PASS, "1 added driver-suite test(s) import the production
  package 'pdca_harness'".
- **T2** (`run-docs-check.sh`): rc 0, "docs lint clean, site render + link audit clean"
  (76 pages).
- **Not run:** T4-contribution and host-ci-docs. They read the PR body and the pushed tree,
  which the driver produces after Do.

### 3.2 A stale bytecode cache from my own mutation sweep (why T3 ran three times)

- **What happened.** The first T3 run failed one of my new tests in the full driver suite:
  `MemoryBudget.test_a_leaf_never_selected_without_another_of_its_id_is_not_budgeted`, subTest
  "a leaf with its id looking for part of what it looks for", with a WARN "x (no memory_max)".
  The module alone passed 44/44.
- **Cause.** The sweep (`.cache/pdca-do/mutate.py`) mutates sources in place and restores them
  byte-for-byte.
  - Its `T5-substring-reversed` mutant (`want in have` → `have in want`) is exactly the
    original's size.
  - Its test run and the restore fell within one wall-clock second.
  - CPython checks a `.pyc` only against the source's mtime (in whole seconds) and size. So
    `__pycache__/leaves.cpython-314.pyc`, compiled from the mutant, matched the restored
    source, and every later import loaded the mutant.
  - I confirmed it from the cache itself. Its header held mtime 1797279416 and size 696788,
    equal to the restored `leaves.py`. In `_selected_with`, `CONTAINS_OP` was preceded by
    `LOAD_FAST_BORROW_LOAD_FAST_BORROW have, want`, which is the mutant. The reversed rule
    leaves out the *capped* leaf and keeps the uncapped one, which is exactly the WARN observed.
- **Fix** (scratch tooling only, nothing in the patch):
  - I `touch`ed the sources, so the cache now reads `want, have`.
  - The sweep now runs its test processes with `PYTHONDONTWRITEBYTECODE=1`, so a mutant never
    leaves a cache entry.
  - Every run cited in this section came after that. The second T3 run was clean except for
    the environmental failures; the third is the one on the final patch (§3.1).
- **Earlier evidence is unaffected.** Each mutant differed in size from the cache entry it
  found, so it was compiled fresh. The module runs before the sweep predate the stale entry.
- **For the instance (not this slice).** Any in-place mutation run in this harness can produce
  the same false signal: a same-size mutant restored within a second. It may deserve a line in
  the Do role notes, for example "mutate with `PYTHONDONTWRITEBYTECODE=1`".

### 3.3 Root suite on a clean export (what T3's root leg could not show here)

**Setup.**
- `GIT_INDEX_FILE=<scratch> git read-tree a67a0a1 && git apply --cached patch.diff`, then
  `git checkout-index -a` into `$TMPDIR/pdca-1043/export2/`. The export holds base plus the
  shipped `patch.diff`, and its files are byte-identical to the worktree's.
- It has its own `.git`: `objects/info/alternates` pointing at the repo's object store, the 59
  `v*` tags that are ancestors of `a67a0a1`, and HEAD = `a67a0a1`. With these,
  `test_update_compat` can `git archive` the prior release.

**Run.** The gate's own root-leg command, `python3 -m unittest discover -s tests -v`, run from
the export with a timeout. Result: `Ran 61 tests in 191.301s FAILED (failures=1)`; the other 60
are ok.

- **`test_update_compat`, all 5 tests: ok.** The prior release renders, the instance edits are
  applied, `copier update` runs to this tree, there are no conflict markers, the merged config
  loads, and no model work is newly enabled.
- **`test_render_cli_name`: ok.**
- **`test_render_then_slice`: FAIL, but only at its last step** (`tests/test_render_and_run.py:87`,
  which requires the rendered project's own suite to exit 0).
  - Every earlier assertion passed: the `.jinja` suffixes are stripped, the rendered
    `pdca.toml`, with the new comment block, is valid TOML, and the answers file records the
    version.
  - The rendered suite ran `4077 tests … FAILED (failures=2, errors=1, skipped=31)`. The 44 new
    tests pass there too, under `PYTHONPATH=src`, `PATH=/usr/bin:/bin` and no `TMPDIR`.
  - The three failures are the ones iteration 3 reproduced on base `a67a0a1` in the same render:
    - the keyring socket;
    - the bwrap trust;
    - `test_flow_slice…test_no_pdca_toml_is_clean_error_not_traceback`. The render test's
      environment has no `TMPDIR`, so `tempfile` falls back to the rendered project, where
      `pdca status` finds a `pdca.toml`.
  - 4077 is the 4033 of iteration 3's base run plus the 44 new tests.

### 3.4 Mutation sweep: each fix goes red on its own

Each row reverts one fix in place, runs the tests that should bind it, and restores the file.
All files were then checked against sha256s taken before the sweep. The results are from the
final tree.

| mutant (what is put back) | binding test | result |
|---|---|---|
| `P2-start-outside-handler`: pipe threads started before the `try` (v3's shape) | pipe-thread start | RED: "the attempt settled with the sleeper's child still running" |
| `P2-release-joins-unstarted`: `_release` joins a thread that never started | pipe-thread start | RED: the join's `RuntimeError` replaces the injected one in the record |
| `P3-record-filed-at-start` (v3's code) | cancelled before its advisory ran | RED: "the round claims a same-vendor review that never ran" |
| `P3-no-unlink-at-start`: the stale note is not dropped as the leaf starts | same | RED: same message |
| `T5-no-exclusion`: no leaf left out | never-selected, and no-row | RED, 5 failures |
| `T5-unconditional-only`: only the "no `when`" half of the rule | never-selected | RED on the substring case |
| `T5-field-case-sensitive` | never-selected | RED on `Kind` vs `kind` |
| `T5-substring-reversed`: `have in want` | never-selected | RED |
| `prompt-not-written`: the writer only closes stdin | whole prompt | RED: "the child read 0 of its prompt's 1114112 characters" |
| `prompt-never-closed`: the writer never closes stdin | whole prompt | RED: "never saw the end of its prompt" (watchdog) |
| `writer-swallows-failure` (v3's code) | unencodable prompt | RED at width 0: "the prompt was never written, yet the leaf did not fail" |
| `no-unfed-check-in-wait` | unencodable prompt | RED at width 0: the leaf waited for the watchdog |
| `W1-setup-failure-leaves-child`: no arm for a child with no session | unencodable prompt | RED at width 1: "the attempt settled with the reader's child still running" |
| `W1-waiting-set-before-setup` | unencodable prompt | RED at width 1: same message |
| `heartbeat-every-poll`: no hold at `interval` | heartbeat cadence | RED: 3 beats, not 1 |
| `v3-M3`: prompt written inline when pooled | child that never reads its prompt | RED: the cancel took 29.5 s |
| `v3-I`: no `_release` in the cancel arm | raise cancels the sleeper | RED: stderr pipe left open |
| `v3-M19`: the wait loop ignores the event | raise cancels the sleeper | RED: 29.5 s |

- The last three rows re-check iteration 3's fixes against this round's restructured setup
  window. Iteration 3's other mutants cover code this round did not touch, and the C4 red leg
  covers them as a whole.
- One sweep run reported `P2-start-outside-handler` as BAD-MUTATION. Its anchor predated the
  `waiting` line, so the mutant could not be applied. I updated the anchor and re-ran that row
  alone. It is RED, as above.

### 3.5 Interpreters and stability

- **Interpreters.** The module is 44/44 on 3.11.15 (the `requires-python` floor,
  `template/pyproject.toml:10`), 3.12.15 (CI's interpreter) and 3.13.17. Each ran under
  `env -i PATH=/usr/bin:/bin`, with only `TMPDIR` and `PYTHONPATH=src` set. It is also 44/44 on
  3.14.4 in every gate.
- **Repeat runs.** Three on 3.14.4 and three on 3.12.15 are all OK, at 18.86–18.89 s each.

### 3.6 Commit-ready

The target's hooks (`.pre-commit-config.yaml`) are `forbid-machine-local-files` and two
`gitleaks` hooks, one on the diff and one on staged blobs.

- **`forbid-machine-local-files`:** none of the 8 paths matches its pattern.
- **`gitleaks`:** the hook's own command (`gitleaks stdin --no-banner --redact
  --ignore-gitleaks-allow`) returns rc 0 on each final file and on `patch.diff`. I ran local
  v8.21.2; the hook pins v8.30.1.
- **Formatter and linter:** the repo configures neither (no ruff, flake8 or black config, and
  no line-length setting).
  - Every touched `.py` parses and has no unused imports.
  - Every added Python line is ≤ 100 columns; the base files reach 111.
  - The one long added line is a docs table row of 1,033 characters; base rows in that table
    reach 1,427.
- **Template and rendered output in step:**
  - the new key is documented in `template/pdca.toml.jinja`, commented out with its default
    `1`, and in `docs/09-configuration-reference.md`;
  - both are unchanged from v3, where the base and patched renders gave identical parsed TOML;
  - §3.3 renders the final tree again.
- **The patch itself:** `git apply --check` is clean against `a67a0a1`, and base + patch is
  byte-identical to the worktree for all 8 files.
- Nothing was committed, pushed or opened.

## 4. Self-refutation

**(a) Genuine red? Yes.**
- The C4 red leg reverts every production hunk and keeps the test. 36 of 44 tests fail as
  assertions (`failures=51`), with no load failure.
- Beyond the whole-patch revert, each fix of this round was reverted *on its own* (§3.4), and
  each made its test fail.
- Where v3 had a fix, its code was put back verbatim, and each went red:
  `P3-record-filed-at-start`, `writer-swallows-failure`, and `P2-start-outside-handler` as v3's
  shape.
- This round's width-1 arm is bound by two mutants that go red at width 1 only. That shows the
  width-1 subTest is the one that binds it.

**(b) Production path? Yes.**
- Every new runtime leg goes through `driver.advance(d, cfg)` → `leaves.run_check_leaves` →
  `_run_pooled`, or the width-1 path, into the real `leaves._invoke_leaf_resilient` →
  `_invoke` → `progress.run_with_heartbeat`. The children are real `sh` children: `sleep`, and
  `cat` reading its stdin.
- The doctor legs go through `doctor.run(cfg)`.
- The only seams patched are the brief's: `_run_review_sandboxed`, `_run_advisory_sandboxed` and
  `_resolve_memory_cap` (with `_MEMORY_CAP_DECISION` cleared). Two wrappers are added, and both
  call the real function:
  - `threading.Thread.start` raises once, on the one worker, after the spawn;
  - `state.settled_record` takes a snapshot first.

**(c) Fixture includes the fault? Yes.**
- **Thread start:** the failure is injected after a real child has spawned on a real pool
  worker, and the test asserts that the injection fired.
- **Cancelled before its advisory ran:** a real sibling raises while the picked leaf is in
  flight. A stale note is seeded, so "no note" is not vacuous.
- **Prompts:** the prompts are larger than the pipe buffer, or truly unencodable. The
  unencodable one is asserted to fail at width 1 as well, so it is a real fault, not an
  artifact of the fixture.
- **Doctor:** the config holds the uncapped leaf that triggered the false WARN, and a field
  label that differs in case.

## 5. Residuals for the human (not build work)

1. **Real-terminal Ctrl-C (manual).**
   1. In a rendered instance, set `[driver] check_leaf_concurrency = 0` and `lanes = 1`, with a
      command-mode reviewer and at least one command-mode advisory leaf (`generic` family, a
      long-running argv).
   2. Run `pdca run <id>` on a BUILT bundle and wait for
      `leaves: <id> — running N Check leaves, N at a time` (`leaves.py:10094`).
   3. Press Ctrl-C once.
   4. Expect `KeyboardInterrupt` within ~5 s, and no leaf process left (`pgrep -f <argv>`).
      `check-review.error.log` and the `check-advisory-*.error.log` files should be absent or
      unsettled.
   5. Run `pdca run <id>` again. It should re-run only the leaves that have no artifact.
2. **Ctrl-C when one wave runs several bundles on several lanes** is out of scope (brief,
   Cases → Lanes). Those leaves run to their own end, and the docs say so.
3. **A width-1 child with no session of its own, Ctrl-C'd *during the wait*,** behaves as at
   base. The terminal's SIGINT reaches it, and `run_with_heartbeat` does not kill it (such
   leaves "keep the terminal's foreground process group exactly as today", `progress.py:338-340`).
   This round changed only the window *before* the wait (§2.1).
4. **A process that escaped the group** keeps its reader thread and a daemon `_close_after`
   thread alive until it exits. It holds no lock the driver needs, and the leaf has already
   unwound unsettled (as in iteration 3).
5. **A stream-less family's stdout stays unprefixed at width > 1.** Whether to pipe it is a
   human decision (iteration 3's notes, §3 item 7).
6. **Fitness to purpose on a systemd host.** That covers real caps via
   `systemd-run --user --scope`, and the doctor row against them. The tests use the
   `_resolve_memory_cap` seam, so the probe itself is not exercised here.
7. **Deferred findings that need human judgment** are in `deferred-findings.json`, carried by
   the driver. They are not build work.
8. **Scratch files.**
   - The worktree's gitignored `.cache/pdca-do/` holds the mutation driver, the hash snapshots
     and the T3 and sweep logs.
   - `$TMPDIR/pdca-1043/` holds the scratch bundle, the scratch indexes, the two exports and
     the gate logs.
   - Both are left for the harness to reclaim.

No external dependency outside the brief was needed (brief: "External dependencies: none"), so
there is no NEEDS-HUMAN marker.
