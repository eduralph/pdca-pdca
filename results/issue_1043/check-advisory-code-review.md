# Advisory code review — issue 1043 / check-leaves-concurrent (round 5)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency.
Every location below was checked on the patched tree at `$PDCA_TARGET`.

**Verdict: clean on both lenses. No NEEDS-HUMAN items.**

What I checked, with nothing to report:

- `template/src/pdca_harness/progress.py:570-577` (round-4 item 1). A prompt write that
  fails while the child is still running is raised in the wait at `progress.py:474-475`,
  and the existing handler kills the group and releases the pipes. When the write fails
  after the child has exited, the error is raised after `_await_pipes`, with stdin
  closed. `TextIOWrapper.write` encodes the whole string before writing anything, so a
  lone surrogate leaves no partial prompt behind.
  `template/tests/test_check_leaf_concurrency.py:1223` holds the writer back until the
  child has been reaped (exit 0, stdin never read), so this path really runs. It asserts
  the same SETTLED `UnicodeEncodeError` outcome at width 1 and width 0. From reading the code,
  removing the post-loop raise should turn the width-0 subtest red. I did not run that
  mutation.
- `template/src/pdca_harness/leaves.py:10135` (round-4 item 2). From reading the code,
  the mutant `while running:` should fail
  `test_advance_returns_only_once_every_leaf_has_run` (`test_check_leaf_concurrency.py:310`).
  I did not run it. For 0.5 s, `running == 0` while the
  queue is still full, so `advance` would return with no leaf started. The test also
  joins the stray threads under its patches, so a red run does not leak into later
  tests.
- `leaves.py:10106-10153` `_run_pooled`:
  - A worker takes a job and counts it in the same hold of the lock, and a failing leaf
    sets cancel in the same hold. So once a sibling has raised, no job is taken.
  - The Ctrl-C branch waits on `running`, not on `Thread.join`.
  - `lane.set_current` (`lane.py:21-23`) is a plain thread-local assignment, so a worker
    cannot die before its loop and leave the wait spinning.
- `leaves.py` `_check_width`, `run_check_leaves` and `_advisory_picks`:
  - At width 1, or when a round collapses to 1, the code makes the same two calls as
    before (`run_review`, then `run_advisory_leaves`).
  - Choosing the leaves writes nothing (`_advisory_choice`), and `_file_selection` runs
    only after the chosen leaf has run.
- `leaves.py` `_selected_with` and `doctor.py` `_check_leaf_budget`:
  - The case-folded field comparison agrees with `brief.field`, which lowercases the
    labels it looks up (`brief.py:122-130`).
  - `want in have` with the same field means that any brief selecting `spec` also
    selects `other`.
  - The stub-mode specs still take part in the id-collision test, as they do at runtime.
- `doctor.py` `_cap_bytes`: covers every form `_MEMORY_MAX_RE` accepts (`config.py:42`).
  `off` and `infinity` never reach it.
- `config.py` `check_leaf_concurrency_value`: checks for `bool` before `int`, and
  `Config.load` gives the only note (the runtime re-read uses `note=False`).
- Template and docs stay in step: the new key is documented, commented out, in
  `template/pdca.toml.jinja:326-349` and in `docs/09-configuration-reference.md:67`.
- Reuse: the runner reuses `run_review`, `run_advisory_leaves`, `_memory_cap_prefix`,
  `_leaf_memory_bound` and `state.leaf_ran_and_failed`, and does not duplicate them.
  `_when_needle` puts the needle logic in one place for `_when_matches` and
  `_selected_with`. I found nothing to simplify that would not reopen a point a previous
  round settled.

Gate evidence: T3 ran 4079 tests, OK (5 skipped). C4 was green post-fix (46 tests) and
red pre-fix (54 failures).
<!-- pdca:leaf-complete -->
