Bash was unavailable in this run (every command failed with `apply-seccomp: … Permission denied`); this review was done with Read, Grep and Glob only.

# Plan advisory — plan-reviewer — issue 1060 / gates-overall-unverifiable-rollup

Checked against the target source: the root cause (`gates.py:932-933` counts only a gating `fail`), the four readers of `overall` (`cli.py:1207`, `flow.py:2255`, `gates.py:1009`, `assemble.py:642`, plus `revalidate.py:68-73`), the cited line numbers, and the Supersedes records. They all match the brief and the issue #1060 thread. The brief re-anchors the issue's stale line numbers (`gates.py:926-931`, `flow.py:2035`, `cli.py:1181`) correctly to the current lines. The root cause is real and not a symptom. The faults I found are in the test-pin inventory, the falsifiability list and one design gap.

- NEEDS-HUMAN — **The list of existing tests to update is incomplete, so "both suites stay green" will fail as the brief is written.** The brief names only `test_gates_unverifiable.py:90`, `:97` and `test_host_ci.py:318`. At least two more tests assert `overall == "pass"` next to a *gating* `unverifiable` row and will turn red under the new rollup:
  - `template/tests/test_gates_unverifiable.py:158`: `test_…RELAYDECL`, where `row["result"] == "unverifiable"` (`:156`) and `_GATE` is `"gating": True` (`:25`).
  - `template/tests/test_progress.py:413`: `test_timeout_secs_row_records_unverifiable_with_the_bound_named`, where `_GATE` is `"gating": True` (`:365`) and the comment reads `# kept out of the gating verdict`. This is exactly the timeout case the issue reports. Its class docstring (`:384-387`, "it never fails `overall`") also states the superseded rule and is missing from Supersedes.

  The planner should grep `template/tests` for `overall` assertions next to gating `unverifiable` rows and list every pin and docstring. Otherwise Do will edit tests the brief did not authorise, or C4 will go red.

- NEEDS-HUMAN — **The falsifiability list leaves out the revalidate leg.** Success criterion: "With the production hunks reverted, (a), (e), (f) and (g) fail". Leg (h) is not in that list. On main, `revalidate.revalidate` (`revalidate.py:72-73`) has no loss-of-verification flag and `render_md` (`:92-94`) has no matching verdict line, so (h) *must* be red on main. Leaving it out means one of the three named consumers can ship with no red→green proof. (h) also never names its result key or the exact verdict text ("reports that row as a loss of verification … distinctly"), so a reviewer cannot check it mechanically. Add (h) to the must-fail-when-reverted set, and name the key and the line text.

- NEEDS-HUMAN — **Leg (g) needs a return-shape change to `_fold_lines` that the brief does not acknowledge, and the carry message breaks the same way.** `_fold_lines` returns `red` as a bare target name (`flow.py:2237-2239`, `2252-2256`). Both consumers then print the *fail* wording:
  - the wave loop: `"integration re-gate FAILED — a combination is red"` (`:4934-4937`);
  - the carry: `"the re-gate of {line} carrying it is red"` (`:2927`).

  To give the unverifiable case "a message distinct from the FAILED one" (g), the verdict has to reach both call sites (`:2893`, `:4908`). That means a new tuple element or a `(tgt, verdict)` shape. Leg (g) only checks for "a non-None `red` target", which a patch could satisfy while leaving the carry at `:2927` calling an unverifiable re-gate "red". The brief should:
  - state the return-shape change and both call sites;
  - put the carry's wording in Cases;
  - say whether the existing mocks that unpack a 3-tuple (e.g. `test_stack_squash_merge.py:1536-1545`, `test_flow_continued_line_refresh.py:191`) need updating.

- NEEDS-HUMAN — **The "consumers of `overall`" framing is not accurate for revalidate.** The Defect says the three consumers "read `overall`", and Cases sets a "Fail-closed rule: any consumer that branches on `overall`". But `revalidate` never branches on `overall`. It only copies it (`revalidate.py:68-69`) and derives `regression` from per-row `old`/`new` (`:72-73`). So the revalidate fix is a row-level change that the stated invariant ("every reader that acts on `overall` treats `unverifiable` as not-green") does not cover. This is not a scope problem, but the invariant should be restated so it covers row-level PASS→UNVERIFIABLE, or reviewers will judge (h) against a rule it does not fall under.

- NEEDS-HUMAN — **The CI exit-77 change breaks downstream instances, and that is planned for a patch-release backport.** After this change every instance's `check-gates.yml` step (`template/.github/workflows/check-gates.yml.jinja:32`, `ubuntu-latest`, only `pip install -e .`) goes red whenever a repo-scoped gating row declares `unverifiable` on the runner, for example a tool that is not installed there. The brief accepts this ("That is intended … Document it.") and also plans a `release/0.59` → `v0.59.1` backport. A human should confirm two things:
  - that changing CI pass/fail meaning belongs in a patch release;
  - that "Document it" names a concrete target. Today only `docs/08-command-reference.md:277-278` is listed, with no CHANGELOG/upgrade note, and `template/PCDA/quality-cycle/04-validation-tooling.md`, which documents the 77 channel to gate authors, is not listed.

- NEEDS-HUMAN — **The Supersedes list is incomplete beyond the tests.** `docs/05-check.md:536-538` is listed. These records of the old rule are not:
  - `cli._gates`'s docstring, "exit nonzero iff a gating row failed" (`cli.py:1188`);
  - the `UNVERIFIABLE_RC` comment, "Neither is a failure (see _finalize)" (`gates.py:84`);
  - the `GateTimeoutRow` docstring (`test_progress.py:384-387`).

  The brief commits to "Do updates each of these records … so no reader finds the patch contradicting them", so these need to be listed as well.

Not faulted:
- the root cause;
- the repo/branch target (main; no `Depends on`, and no `dependency-state.json` in the bundle);
- the issue's proposal, which the brief follows faithfully, including `deferred` staying out of the rollup and frozen records not being rewritten.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
