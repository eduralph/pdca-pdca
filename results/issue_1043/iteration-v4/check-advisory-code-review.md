# Advisory code review — issue #1043 (check-leaves-concurrent), iteration 4

Lenses: correctness bugs the patch introduces; reuse, simplification and efficiency. Every
cited line is on the patched tree at `$PDCA_TARGET`. Gates: C4 red→green PASS, and the T3
suites are green (4077 tests OK).

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/progress.py:474-475` vs `:557-569`: when a pooled leaf's prompt write fails (anything but a broken pipe), the failure is raised only from the top of the wait loop. If the child exits before the next loop iteration, `proc.wait` breaks out of the loop. The code after the loop never looks at `unfed` again, so the write error is dropped. The attempt is then judged on the child's exit code alone, possibly as a success, for a child that never got its prompt. At width 1 the inline write at `:452-457` raises the same error before the wait and fails the attempt. So the outcome depends on scheduling, which the brief's Invariant rules out. It only happens for a child that exits without waiting for stdin EOF, and on a write error that is not a broken pipe (the lone-surrogate case in `test_check_leaf_concurrency.py:1131`). On this path `proc.stdin` is also never closed: `_feed_stdin` leaves it open on purpose (`:591-607`), and the close loop after the wait closes only stdout and stderr, so the write end of the pipe leaks. Fix: after the loop, `if unfed: raise unfed[0]` (and close `proc.stdin`). Add a variant of the test whose child exits 0 without reading stdin. Severity P3.

- `template/src/pdca_harness/progress.py:527-532`: **this changes behaviour at width 1**, though only on the error path. A setup failure after the spawn (a pipe thread that cannot start, or a prompt write that is not a broken pipe) now kills and reaps a child that has no session of its own. Before, the exception went up with the child left running. This is the iteration-3 fix and it is an improvement. It does not touch the byte-identical output promise, because nothing extra is printed. It is noted here because the sequential path's behaviour does change, and `run_with_heartbeat`'s docstring (`:299-302`) records that. No action needed.

- `template/src/pdca_harness/leaves.py:10042-10053` (`_run_picked_advisory`): under vendor-complement, a concurrent round removes the previous attempt's decorrelation note when its advisory leaf starts. If a sibling then cancels the round, no note is left at all. A sequential round in which the reviewer raises never reaches `_select_advisory`, so the previous note stays. The docstring states this, it matters only for a note that is about to be rewritten, and resume rewrites it. Recorded so it is not mistaken for an accident. No action needed.

- Reuse: `template/src/pdca_harness/doctor.py:486-512` (`_BYTE_SUFFIX`, `_host_ram`, `_cap_bytes`) duplicates no existing helper. The template has no other `MemTotal` reader and no other systemd-suffix parser. `_cap_bytes` accepts the whole grammar of `config._MEMORY_MAX_RE` (`config.py:42`): `off` and `infinity` are removed earlier, at `leaves.py:358` and `doctor.py:574`. `_check_width` (`leaves.py:9936`) is one rule shared by the runner and the doctor, rather than two copies, and the doctor's early exit for width 1 (`doctor.py:545-546`) keeps `--strict` output unchanged for instances that have not opted in.

- Concurrency review of `_run_pooled` (`template/src/pdca_harness/leaves.py:10061-10148`) found no defect. Under the one lock, a job is counted when it is taken and is never taken once the cancel event is set. A worker that raises records its exception, sets the event and lowers the count in a single hold of the lock. The waiting thread watches the count, not `Thread.join`. Each job gets its own `contextvars` copy, made on the caller's thread. Every worker is pinned to the caller's lane slot. A worker can end only when the queue is empty or the event is set, so the loop condition `running or (queue and not cancel.is_set())` cannot hang with no workers left.

Apart from the one P3 above, the diff is clean on both lenses.

<!-- pdca:leaf-complete -->
