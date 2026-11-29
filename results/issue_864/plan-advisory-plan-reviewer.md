Bash was unavailable in this run (`apply-seccomp:` failure), so the review used Read, Grep and Glob only. The brief's repro and the fixture were not executed.

# Plan review: issue 864 / merge-wave-holds-unpushed-republish

Paths are relative to `$PDCA_TARGET`. "Brief Lnn" means a line of `brief.md`.

- NEEDS-HUMAN — **The mandated way out misleads the operator when the old draft is open, which is this bug's main case.** Brief L10 requires the hold line to say "fix it and `pdca publish <id>`". The code documents why that is not enough. `template/src/pdca_harness/flow.py:1604-1606` says re-publishing "writes a record with no marker, so a human merges either way: the new PR (the old one closed first, since `gh pr create` fails while it is open and the record would then name no PR at all)". `publish.py:425-451` confirms it: a failed create writes `pr_url: ""`. `test_merge_resume_stranded_prereq.py:1514` pins the existing wording, "close it, re-publish (`pdca publish P`)". In the brief's own fixture P has an open draft, so following the line as written erases the PR from the record and the next run has to recover from that. Revise L10 and L25 so the line follows `_merge_way_out`: close the old PR, re-publish, then merge by hand. Test 1 should pin that wording, not only "pushed no branch".

- NEEDS-HUMAN — **The planned tests do not prove "the run goes on", and test 3's setup contradicts the stated driver.** L10 says "in the next wave … a bundle independent of P is built". An independent bundle is never in the next wave: `waves.py:239-245` levels it into wave 0 with P, and "U built" happens before the wave boundary runs (`flow.py:3413` against `flow.py:3470`). So `issue_U` built passes on today's code and on a wrong fix that STOPs instead of holding. Nothing in L34 asserts that a wave-1 bundle is built after a hold.
  - `_real_publish_bundle(lambda *a, **k: 1)` also fails U's publish, so U is a second unpushed member, not a clean control.
  - L34 says "each" test uses that stub, yet test 3 needs Q "pushed this run". That stub can never push, so a selective publisher like the one at `test_merge_resume_stranded_prereq.py:1434-1436` is needed.
  - Revise the criterion and test: a pushed Q in wave 0 and an F with `Depends on: Q` in wave 1, asserting F is built after the boundary while E is not.

- NEEDS-HUMAN — **The exit code and the `holds` report are unspecified, though scripts read them.** `cli._results_rc` (`cli.py:707-730`) returns 3 for a run with holds, so a script can "tell that run from a clean one without parsing stderr". Those holds come only from the collector at `flow.py:3566-3570`. L9/L19 point at the `held` path, but the criterion never mentions `holds` or the rc, and every planned test uses `_run` rather than `_cli` (`test_merge_resume_stranded_prereq.py:290` against `:297`).
  - A fix with its own merge-mode set passes every listed test, yet a run whose only hold is P exits 0 with P reading COMPLETE and unmerged. That is the silent success #693 exists to prevent.
  - The brief should state the expected rc (3 for a lone held P, per `_results_rc`, and 1 once a dependent is left PLANNED with no hold of its own) and add one `_cli` test.
  - `flow.py:3154-3159` and `cli.py:721-723` describe `"unpushed"` as a fold's hold, so they belong in the docstring list too.

- NEEDS-HUMAN — **A patched bundle with no usable target falls between "mirror stack mode" and the fail-closed rule.** L9, L12 and L35 cite stack mode's `integrate.unpublished` as the model, but it excludes this bundle: "A patched bundle with no target is neither" (`integrate.py:264`, `_targeted` at `:344-352`). The flow's publish skips it with rc 0 and writes no record (`publish.py:183-188`), so it is never in `pushed`.
  - If Do reuses `unpublished`, the bundle still reaches `_merge_one`. A stale record gets readied and merged, which breaks L31; with no record the run STOPs.
  - If Do filters on `pushed` instead, it is held, its dependents are held too (stack mode does not hold them), and the required "`pdca publish`" advice cannot work because the same check returns 1 outside the flow (`publish.py:189-190`).
  - L20-31 has no case for this. Add one, with its line and test, and say which predicate decides. L31 currently pushes Do toward filtering on `pushed` while L35 points at `unpublished`.

- NEEDS-HUMAN — **The dependent's "held" line is not the line the brief assumes, and the `Conflicts with` path prints stack-mode wording.** An in-batch dependent takes the `unmet` branch (`flow.py:878-881`) and prints "flow: {d.name} skipped — prerequisite(s) not ready (P); not built on a base missing them" (`flow.py:952-954`). That line says "skipped", has no way out, and names the prerequisite as written in the brief. The class's `_held_line` helper looks for "flow: issue_E held" and "not merged into main" (`test_merge_resume_stranded_prereq.py:309-319`), so L34's "held with a line naming P" fails if Do reuses that helper. If Do rewrites the line, that is an unlisted change to `_runnable`.
  - Passing `unpushed=` also activates `flow.py:955-962` in merge mode, which prints "no line of this run holds that work". The same helper's docstring requires merge-mode lines to be "in merge mode's terms: never a line of the run" (`:310-311`, asserted at `:318-319`).
  - L19 scopes this out, but today the merge path never reaches it with a non-empty set, so this bundle is what newly exposes it.
  - State the exact accepted strings. Then either make the `Conflicts with` wording part of the fix or record the wrong wording as a known defect.

- NEEDS-HUMAN — **The invariant is false as written, and Check is told to test against it.** L12 says "Merge mode readies and merges only PRs this run opened". The pre-wave walk readies and merges PRs that earlier runs opened (`docs/07-crosscutting.md:972-978`, `flow.py:3295`), and L19 keeps it out of scope. The cited sentence at `docs/07-crosscutting.md:969` is about marking, not an "only". `pushed` is not "opened" either: a push whose `gh pr create` failed counts as pushed (`flow.py:649-653`) with no PR opened. Narrow the invariant to the wave boundary: "the wave boundary attempts only a member this run pushed".

- NEEDS-HUMAN — **The brief settles a policy choice the thread left open, and widens it, without flagging it.** The issue says "hold or STOP". L23-25 turn three existing STOPs into a continuing run: red rollup, texts failed, and first-time publish with no record. The first-time case is not a re-publish and has no old head, so it is not the reported defect. `docs/07-crosscutting.md:967` says the mode "fails closed if a PR turns out non-mergeable". After this change an unattended run keeps merging later waves onto the base without P. That may be right, since it matches stack mode, but this is the mode that merges without a human. Name it as a decision for sign-off, not as a mirror of stack mode.

## Attempted and could not fault

- **Root cause:** confirmed. `merge.py:171-173` uses `pushed` only for `mark`, `_merge_one` readies at `merge.py:874-875`, `flow.py:3473-3474` calls it for all of `complete`, and the helper at `test_merge_resume_stranded_prereq.py:1378-1381` says the same. The thread's stale line numbers (`flow.py:3282`, `:3296`, test `:1361`) are correctly updated in the brief.
- **Thread "Done when":** covered by L10 and L34.
- **Repo + branch target and `Depends on: none`:** nothing contradicts them. `dependency-state.json` is absent, as expected with no prerequisites. I could not check `Conflicts with: 806`'s claimed overlap, or the `release/0.59` statement in L16, from these inputs.
- **Red leg:** plausible from reading the fixture (`_opened` defaults to a passing rollup, and the stub merges at `:213-217`), but not executed.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
