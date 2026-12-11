Bash was unavailable in this run (every command failed with `apply-seccomp: write /proc/self/setgroups … Permission denied`); this review was done with Read, Grep and Glob only.

# Plan review — issue 918 / sizer-writes-before-do-hold

I tried to fault the root cause, the success criterion, the scope and the target, and the brief mostly holds up. The defect matches the thread. #918's body says the sizer "runs inside the Do beat *before* the Do hold starts … anything it writes … counts as 'pre-existing'". The code agrees:
- `driver.py:56` calls `plan_policy.evaluate(..., before_do=(s == state.PLANNED))`. It is the only caller of `plan_policy.evaluate` in `src/`.
- `plan_policy.py:164` calls `leaves.run_sizer`. `run_sizer` has no other caller.
- `_sizer_pass` calls `_invoke(leaf, d, …)` with the bundle as its working directory (`leaves.py:2513-2515`).
- `do_build` (and `_hold_before_do` at `leaves.py:2768`) is only reached from `driver.py:75`.

The brief narrows the thread's either/or ("start the hold before … or give the sizer its own sweep") to the sweep. It explains why: `_hold_before_do` (`leaves.py:2892-2905`) only refuses and leaves the files in place. That reasoning is sound.

The criterion uses red→green test cells against the real `_invoke`. That works because `_Case._run` fakes `_invoke_leaf_resilient`, not `_invoke` (`test_evidence_provenance.py:217-222`). So the sizer's `sh -c` really runs while the builder is faked, as the brief says. The owner rows for (b) also exist:
- `plan-advisory-cleared.json` → plan (`state.py:239`)
- `auto-iterate.json` → driver (`state.py:252`)
- `sizing.json` → driver (`state.py:255`)

The findings below are gaps the planner can close, not a wrong framing.

- NEEDS-HUMAN — **The second beat after a hold is not specified or tested.** The brief needs to say whether the sizer's own `sizing.json` from a pass that planted files is kept. Today `_stamp` writes it with the brief's digest (`leaves.py:2484-2498`). On the next `driver.advance`, `run_sizer` finds a matching digest and returns the cached verdict without starting the sizer (`leaves.py:2366-2369`). The builder then starts, and the verdict from the leaf that just planted forged files becomes the stored band. If the brief instead means "discard the verdict", then a sizer that plants every time keeps the bundle PLANNED every beat with no end condition. Cases (a), (b) and (d) each check only one beat ("in that beat"). The brief should state which outcome is intended and add a cell for the second `advance`: does Do proceed, and with which `sizing.json`?
- NEEDS-HUMAN — **The brief doesn't say how the beat stops, and its own rules conflict.** For (a) the bundle must stay PLANNED and "the builder is not launched in that beat". But `_sizer_pass` is documented as "Never raises … ADVISORY means advisory" (`leaves.py:2502-2506`). Its only route back to the driver is the `reasons` list, where only `plan_policy.blocking` reasons stop the beat (`driver.py:64-68`, which raises `PolicyHold`). The brief doesn't choose between a blocking `PolicyHold` reason, a `DoRefused`, or something new. That choice changes what `flow` / `pdca run` do next, which none of the cells check.

  The Cases section also conflicts with itself. It says "The sizer raises or exits non-zero after planting → … the advisory … behaviour is otherwise unchanged". The fail-closed rule says anything left behind "stops the builder in that beat". The brief should name the stop mechanism and say which rule wins.
- NEEDS-HUMAN — **"one stderr line names each removed file" in (a) can be read two ways.** It could mean one line per file, or one line that names all of them. The builder's equivalent, `_after_builder_line` (`leaves.py:3914`), produces a single line. The brief says to reuse that machinery ("don't invent a second one"), so the criterion should say "one line naming all three". Otherwise Check can't decide whether a single combined line passes.
- NEEDS-HUMAN — **Some citations are off. They don't change the plan, but Do is told to cite `path:line`.**
  - Defect bullet 3 gives `_hold_before_do` as `leaves.py:2768`. That is the call site in `do_build`; the function is defined at `leaves.py:2892`.
  - The Defect calls "#976 / #920" "the children of #908". The thread and the brief's own Ordering note name the children as #919 and #920; #976 is the implementing change.
  - The thread's `leaves.py:1971` for `run_sizer` is stale on main (it is now `:2342`). The brief already uses the correct line.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
