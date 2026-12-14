# Plan cases — issue 1043 / check-leaves-concurrent

I enumerated these dimensions: the knob value, the leaf set (count, mode, interactive, id), lanes and the calling thread, leaf outcome and interruption point, CHECKED resume, shared writes, and the doctor inputs (caps, host enforcement, selection, `--strict`). All target references are to `a67a0a1`.

The brief is unusually thorough. It has a `Cases:` table and states ONE fail-closed default ("any state not listed here runs the leaves sequentially in today's order … never marks a leaf done that did not finish"), so the default-rule question is answered. The cells below are ones the target already distinguishes but the brief does not mention. For several of them, applying the default rule would require Do to *detect* the state first, and the brief does not say how. Others sit outside "sequential vs concurrent" altogether: the doctor row, and an interrupt on a lane thread.

- NEEDS-HUMAN — **Leaf set: duplicate or missing advisory `id`.**
  - Nothing in config validates uniqueness. A spec with no `id` becomes `"advisory"` (`leaves.py:9837`), and the artifact and error-log paths depend only on the id (`leaves.py:9691-9700`).
  - Today, two specs that share an id (or both lack one) run one after the other, and the last one wins.
  - Run concurrently, both write the same `check-advisory-<id>.md`, the same `*.error.log` and the same memory log. Each also starts by unlinking that log (`error_log.unlink`, `leaves.py:~1118`), so one leaf can erase a sibling's unfinished #540 record mid-retry. That record is the settlement evidence the Invariant depends on. Leg (c) would still pass, because it compares path *sets*.
  - The brief's Leaf-set cases cover none of this. Do needs one of: refuse the config at load, force sequential when ids collide, or (stated) keep today's last-wins behaviour.

- NEEDS-HUMAN — **Leaf mode: interactive reviewer.**
  - Config accepts `[leaves.reviewer] interactive = true` (`config.py:662`). `_invoke` sends interactive leaves down a separate branch that never reaches `run_with_heartbeat` (`leaves.py:852-880`). That branch inherits the terminal and runs without `start_new_session`.
  - So in that branch Design §5's cancel check and §4's prefix both do nothing, and running concurrently would put a REPL and headless leaves on one TTY.
  - Advisory leaves cannot hit this, because `_advisory_leaf` hard-codes headless (`leaves.py:9714-9720`).
  - The brief's knob cases treat "unset / 1 / k / all" as covering every leaf shape. It should say an interactive reviewer forces width 1, or runs on the calling thread outside the pool.

- NEEDS-HUMAN — **Cancellation: where a leaf is when it gets cancelled.**
  - Design §5 checks the cancel event only inside `run_with_heartbeat`'s wait loop. A leaf can also be in other places when a sibling raises:
    - in the transient-retry backoff `time.sleep(delay)` (4 s, then 8 s; `leaves.py:~1166-1171`). The brief does not say the leaf must check the event before it starts its next attempt;
    - in pre-spawn work that does not go through `run_with_heartbeat`: `_reviewer_target`'s fetch and `_reviewer_repo` materialisation (`leaves.py:7900-7990`);
    - between `_invoke` returning and `_LeafHarvest` copying the artifact back.
  - In that last state the leaf has finished, but the runner has already decided to re-raise. The brief does not say whether that leaf counts as done (its artifact lands) or as "unfinished" for leg (e)'s "re-runs exactly the unfinished leaves".
  - Leg (e) asserts the outcome only for leaves cancelled inside the wait loop.

- NEEDS-HUMAN — **Lanes × interrupt: Ctrl-C when `advance` is not on the main thread.**
  - The brief's case reads "Ctrl-C in the main thread: the same as a raise". With `lanes > 1`, though, `advance` runs on a `pdca-lane<N>` thread (`flow.py:1052-1075`).
  - The `KeyboardInterrupt` lands in the main thread's join, not in the check runner. That runner is the one place that would set the cancel event, so the siblings in the pool are never cancelled through that path.
  - Unsaid: what cancels a lane's check pool on Ctrl-C (a run-wide event, or today's behaviour, named). The default rule ("run sequentially") does not apply to an interrupt.
  - A related smaller point: the peer callsite the brief cites also runs each lane under `contextvars.copy_context()` (`flow.py:1071-1074`, for the `hold.py:88` run context). The brief carries over only `lane.set_current`, and does not say whether pool workers get the caller's context too. No leaf reads `hold` today, so either answer is acceptable, but the brief should state which.

- NEEDS-HUMAN — **Doctor inputs the row cannot see or cannot trust.**
  - **(i) Selection.** The row runs without a bundle, but which advisories actually run depends on the bundle: `when` filtering and `vendor-complement`, where exactly one leaf runs (`leaves.py:9782-9819`). The Doctor-budget cases do not say whether the row sums every configured advisory (a WARN that overstates a vendor-complement pool), the configured pool minus `when`, or one advisory under `vendor-complement`.
  - **(ii) Unenforceable caps.** A configured cap that the host cannot enforce is silently dropped: no usable `systemd-run --user --scope` makes `_resolve_memory_cap` return `[]`, so the leaf runs unbounded (`leaves.py:391-403`). The brief counts such a cap as bounding, which gives an OK row for leaves that are in fact uncapped.
  - **(iii) Width 1 and `--strict`.** The brief says width 1 "reports sequential and the largest single cap × lanes", but does not say whether that can ever be WARN, for example when uncapped or above RAM. `--strict` escalates every non-OK row (`doctor.py:38`). So a WARN at the default `1` would newly fail CI on instances that never opted in, contradicting "default `1` is byte-identical / instances opt in".

- NEEDS-HUMAN — **Knob values the peer parser treats differently.**
  - The peer the brief cites, `lanes`, is parsed with a bare `int(...)` and has a `PDCA_LANES` env override (`config.py:753-758`).
  - Unsaid cells:
    - TOML `true` / `false`: Python's `bool` is an `int`, so `false` becomes `0`, which means "all at once", unless the parser rejects bools explicitly;
    - the string `"2"` versus the int `2`;
    - whether a `PDCA_…` env override exists. If one does, which value wins, and is an invalid env value refused (→ 1) or a crash, as `int()` is for `PDCA_LANES`?
  - The brief's "non-integer → note, treat as 1" reads as covering bools, but a reasonable reading of `isinstance(v, int)` accepts them.

<!-- pdca:leaf-complete -->
