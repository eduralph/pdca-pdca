Bash was unavailable in this run (every command failed with `apply-seccomp: ... Permission denied`). I did the review with Read, Grep and Glob only.

# Plan review: do-exit-quarantines-planted-later-beat-evidence

- NEEDS-HUMAN — **The tracker record is missing, so the problem statement could not be checked against the thread.** The bundle holds only `brief.md`. There is no `notes.json`, no `sources/` and no `dependency-state.json`. That means I could not check the brief's claims about the thread: "#710 item 3", "issue item 3", "child-2", "#909 appends to it", "#908 … first child of #854", or that #853/#855 are "already COMPLETE". The ordering note also says child-2 and #909 build on this bundle, and I had no way to confirm those ids or their state. A human should confirm the thread actually asks for this split (new files only; restoring changed or deleted files left to child-2) before Do starts.

- NEEDS-HUMAN — **The sweep rule would quarantine driver-at-Do files on every clean command build, and the tests are set up so they would not catch it.** The brief says to "set aside every new path whose owner-table entry is not Do". It also classes `rubric-snapshot.md` and `loop-telemetry.json` as driver-at-Do, not Do. But both files are written *inside* `leaves.do_build`, which is the window the sweep surrounds:
  - `_do_build_command` calls `_record_loop_attempt` at `leaves.py:2488`, which writes `loop-telemetry.json` (`leaves.py:2361-2382`).
  - The builder prompt calls `rubric_mod.for_builder` at `leaves.py:2595`, which reaches `rubric.load`. On first use `rubric.load` writes `rubric-snapshot.md`, even when no rubric is configured (`rubric.py:199`, `:206`).

  So on a first-attempt clean command build, both files are new and not Do-owned. They would be quarantined, a stderr line would print and a §6 item would be added. That breaks the "clean build quarantines nothing" criterion in real runs. It also conflicts with ADR-0006/#314: the snapshot pins the rubric for the reviewer, so moving it away would let the reviewer judge against a different rubric than the builder saw.

  The tests would not show this. The brief says "the stub `do_build` path is enough for every cell", and `_stub_build` (`leaves.py:2667`) writes neither file. The clean-build listing check ("pre-Do + Do-owned") therefore passes on the stub and fails on the real path.

  Suggested revision: state that driver-at-Do outputs are exempt from the sweep (the sweep removes only non-Do, non-driver-at-Do owners). Add a cell that runs the command path, or calls `_record_loop_attempt` and `rubric.load` inside the stub window, and asserts nothing is quarantined.

- NEEDS-HUMAN — **The brief does not explain how Do "still refuses" when the hold marker cannot be written.** In the stuck branch, `patch.diff` and any planted close marker are removed. `state.state` then returns PLANNED (`state.py:360-375`), and the next `advance` runs Do again (`driver.py:69-75`). The stuck plant, say a `check-gates.json/` directory, now exists in the *pre-Do* listing. So the next sweep does not see it as new and leaves it alone. Once the builder writes `patch.diff`, `state.py:376` reads CHECKED or later and the gates are skipped.

  The hold marker is the only thing that stops this. The brief's case "Hold-marker write monkeypatched to fail while the record write succeeds → Do still refuses" implies that the quarantine record also acts as a hold. That is a second hold signal, and the brief never says so. The record lives in the bundle, so the builder can forge or delete it. The brief should say which file(s) Do reads in order to refuse, and that Do refuses whenever a pre-existing non-Do state-bearing path is present at PLANNED, whatever the marker says.

- NEEDS-HUMAN — **The scope is more than one logical fix.** Besides the Do-exit sweep, the brief also:
  - (a) adds a new state-bearing artifact (the hold marker) that `state.state` and `driver.advance` must honour. That changes the state function and is why ADR-0022 has to supersede ADR-0003.
  - (b) flattens every §6 row in `_needs_human_block` (`assemble.py:1078-1081`, which currently does `"- [ ] {it}"` with no sanitising). That changes output for every existing NEEDS-HUMAN collector, not only the new item.
  - (c) moves `_report_failed_do`'s state read (`leaves.py:2464`).
  - (d) re-partitions `DOWNSTREAM_OF_BRIEF` / `DOWNSTREAM_GLOBS` by owner. `has_cycle_evidence` / `is_resolved` read these lists (`state.py:306-311`), so adding the quarantine dir or record changes RESOLVED classification.
  - (e) writes an ADR plus docs 04 and architecture 08.

  It also lists about 20 cases at `Difficulty: high`, after #908 was already split once. (a) and (b) are separable and each has its own regression risk. Either move them out of this child, or state why the sweep cannot ship without them. At least add an explicit "every other §6 item is unchanged" cell for (b), and an `is_resolved` no-change cell for (d).

- NEEDS-HUMAN — **The red leg of the success criterion depends on symbols that may not exist on `main`.** The brief correctly says new symbols must be reached via `getattr`. But the docs-independent owner-table test asserts entries of an owner split that does not exist on `main`. On a reverted tree that test fails with AttributeError or a skip, not a meaningful red. Also, the "hold marker" and "quarantine dir" names are left open ("or whatever the dir is named"). So the test cannot name them without importing new API. The brief should fix the names now, as string literals in the brief, so C4's revert gives a real red instead of UNVERIFIABLE.

Citations I checked and found to resolve on the target: `state.py:121-183` (owner lists), `:348-386` (`state()`), `:360`, `:376`; `driver.py:69-75`, `:247`, `:363`, `:457` (`_archive_iteration`); `assemble.py:389` (`collect_needs_human`), `:1078`; `signoff.py:75-90` (`outcome_token`), `:120-123` (the one-line rule, in a docstring); `leaves.py:2435`, `:2464`, `:2488`. The listed regression tests (`test_check_resume.py`, `test_gate_logs.py`, `test_cycle_evidence.py`) exist, and `test_evidence_provenance.py` does not yet exist, as the brief expects. ADR-0022 is free (the latest is 0021), and ADR-0019 (supersession) exists.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
