# Plan review: issue 1043 / check-leaves-concurrent

I checked the brief's `path:line` citations against target `a67a0a1`. They hold: `driver.py:113-118`, `driver.py:185-187`, `leaves.py:9782-9847`, `leaves.py:7931-7932`, `progress.py:323-328`, `progress.py:391`, `config.py:753-759`, `state.py:111-127`, `state.py:354`, `worktree.py:786-791`, `worktree.py:863-876`, `flow.py:1052-1053` and `pdca.toml.jinja:278-284`. `lane` is a `threading.local` (`lane.py:18-28`), so the leg (d) premise is right. The problem statement matches the issue thread. Below are the faults I found.

- NEEDS-HUMAN — **The cancellation design rests on a false premise for stream-less leaf families, and the result breaks the brief's own invariant.**
  - **What the brief claims.** Cases → Leaf outcomes says: "Ctrl-C in the main thread … The siblings run in their own sessions and get no SIGINT … each kills its own process group." That is only true for sessionized children.
  - **When a child is sessionized.** Only when `capture or stream_json or timeout is not None` (`progress.py` `sessionize = …`, just above the `Popen`). The review and advisory spawn passes no `timeout` and sets `stream_json=use_stream` (`leaves.py:829`, `leaves.py:900-904`). The comment at `leaves.py:888-891` names stream-less families: "a stream-LESS family (generic, gemini)". The interrupt path only kills the group `if sessionize:` (`progress.py:398-399`).
  - **What happens to such a leaf.** It stays in the terminal's foreground process group, so Ctrl-C reaches it directly. On a worker thread no `KeyboardInterrupt` is raised. The child just exits with rc≠0. The stream-less branch then reports `produced=True` ("not transient, not retried", `leaves.py:~905-912`). The retry loop catches it as an ordinary `Exception` (`leaves.py:1152`) and writes a SETTLED "ran and FAILED" log.
  - **Consequence.** #369 will never re-run that leaf. Today's sequential path does not have this problem: the main thread takes the `KeyboardInterrupt` inside `proc.wait` and unwinds without settling. This breaks the brief's own "Invariant to restore" and its "never marks a leaf done that did not finish" rule.
  - **What the brief should decide.** Either force sessionization at width > 1, which changes terminal behaviour for those families. Or make width > 1 fall back to sequential for non-sessionized leaves. Or add a non-group kill path. Then add a case and a test for it.

- NEEDS-HUMAN — **Leg (e) does not exercise the cancellation mechanism the brief designs.**
  - The test patches `leaves._run_review_sandboxed` and `leaves._run_advisory_sandboxed`, which replace the whole runner. That bypasses `_invoke_leaf_resilient`, its `except Exception` retry loop (`leaves.py:1152`) and `run_with_heartbeat`'s wait loop.
  - So the Design §5 pieces are never reached under leg (e): the cancel-event check, the process-group kill, and the `BaseException` unwinding without a settled record. An implementation that just waits for in-flight siblings to finish naturally passes (e) as long as the fake seams return promptly.
  - Leg (e) should run at least one sibling through a real `run_with_heartbeat` child, as leg (f) already does (e.g. `sh -c 'sleep 30'`). It should then assert that the child is killed within a bound and that the real error-log writer leaves no settled marker.
  - Note also that the wait loop blocks in `proc.wait(timeout=interval)` with `interval=15`. The brief should state the cancel latency it accepts, or wait on the event itself.

- NEEDS-HUMAN — **The falsifiability mechanism cites a gate script that does not exist in the target.**
  - The brief says RED happens "through `./engine/scripts/run-verify.sh`, which runs `cd template && PYTHONPATH=src python3 -m unittest …`" and cites "the LOAD_FAILED branch".
  - In the target, `template/engine/scripts/run-verify.sh` is a SKELETON that ends `echo "Implement the red->green check …"; exit 1`. It has no `LOAD_FAILED` branch, and `grep -rn LOAD_FAILED` finds nothing.
  - The binding gate-shape constraint therefore rests on the instance's (pdca-pdca) script, which the brief does not cite. The brief should name that script's repo and line, or drop the claim.
  - Separately, the brief says the red is "genuine assertion failures". Before the fix, the barrier timeout raises `BrokenBarrierError` out of the patched seam, through `run_review` (no try block, `leaves.py:8017-8024`) and out of `advance`. That is a unittest ERROR, not a FAILURE, unless the test catches it and asserts. Worth stating, so Check does not treat an errored red as unverifiable.

- NEEDS-HUMAN — **The brief exceeds the thread's "done when" on scope, though the extra surface is declared rather than hidden.**
  - Leg (f) and Design §4 change `progress.run_with_heartbeat`, which is shared by every leaf and the gates, not just Check.
  - Design §5 adds a cancel event to that same hot wait loop.
  - Both are justified by the issue's proposal bullets, but they are the largest review surface.
  - The "width 1 byte-identical" claim for those shared paths has no criterion of its own. Leg (f) only says "Width 1 output is unchanged" without saying how that is checked. The brief should add a concrete width-1 assertion: the exact captured stderr matches the unprefixed output.

<!-- pdca:leaf-complete -->
