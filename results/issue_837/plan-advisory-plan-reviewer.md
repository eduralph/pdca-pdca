Bash was unavailable in this run (every command failed with `apply-seccomp: … Permission denied`); this review used Read, Grep and Glob only.

# Plan advisory — plan-reviewer — issue 837 / split-children-carry-parent-prerequisites

The root cause matches the thread and the target source. `split.py:358-368` refuses non-sibling refs. `materialise` (`split.py:743-751`) only maps labels and never reads the parent. The "Both" option and the printed-gap fallback both come from the issue body. Most cited line ranges resolve on the target. The faults below are where the brief's design or tests would let a defect through.

- NEEDS-HUMAN — **On the filing path, the body-shape refusals in (3)/(4) run after the tracker issues are already filed, and no test catches it.**
  - **What the brief says:** Criterion (4) says the accept "is refused before anything is filed or moved into place", and Cases line 33 says "refused before anything is filed". Citations places the work "in `materialise` (`split.py:731-761`) so `_staged_estimates` … sees it".
  - **Why that fails:** On the no-`--ids` path, `preflight` reaches `materialise` only through `_emit_convergence_report`. That function wraps the whole report in `except Exception` and turns any raise into an advisory line: "the convergence report could not be produced … continuing" (`split.py:531-536`). `cli._split` then runs `file_children` (`cli.py:902`), and only after that does `accept` (`cli.py:921`) raise the same `SplitError`. By then the issues are filed and "CANNOT be rolled back" (`cli.py:928`).
  - **Which shapes this hits:** An alias line, a fenced example above the real line, duplicate lines, or a read-back mismatch would all repeat the #358 failure. A child's own strict-field line too, unless (3)'s check is placed in `_validate_ordering`. This breaks the documented guarantee "everything is validated *before* a single issue is filed" (`docs/07-crosscutting.md:230-233`).
  - **Why the tests miss it:** The Test file spec calls only `split.accept` / `split.validate`, so every test passes while the CLI files issues.
  - **Fix:** Require these refusals to raise from `preflight` outside the swallowing report, e.g. a non-advisory label-staged `materialise` call or a pre-write check called from `_validate_ordering`. Add a Cases cell that drives `cli._split` without `--ids` (or `preflight`) on an alias-line child and asserts that `file_children` is never reached.

- NEEDS-HUMAN — **(1) asks `preflight` to refuse checks it cannot fully run.** The parent token check in (1) includes "not … one being assigned", and the child check in (2) includes "not … an assigned id". On the filing path `preflight` has no ids yet (`cli.py:878` runs before `file_children` at `:902`). Those two checks can only fire in `accept`, after filing. The chance of a collision is low, but the brief should say the "assigned id" part is accept-only. Otherwise Do will either invent ids at preflight or write a test that claims a preflight refusal cannot happen.

- NEEDS-HUMAN — **The splitter-prompt change (8) is a drive-by the brief itself says is unnecessary.** The brief describes it as "a cue only — the leaf already reads the parent brief" (`leaves._split_prompt`, `leaves.py:2189-2208`, which already says "Read {brief.md}" at `:2189`). The issue never asks for it. It adds a fourth file with its own test cell to a bundle the sizer already rated `oversized`. That rating was overruled on the grounds that "what remains is one rule applied in one module". Either drop it, or justify it with an observed splitter failure.

- NEEDS-HUMAN — **(2) refuses a child's `#932` or `issue_932` but accepts the same text on the parent.**
  - **The rule:** A child outside id must pass `validate`'s `[A-Za-z0-9._-]+` check (`split.py:557`). `#932` fails it.
  - **The inconsistency:** The scheduler's `_id_list` deliberately accepts `#36` / `issue_36` (`brief.py:361-363, 376-377`). The parent's `Depends on: #932` is read through that reader and passes (1).
  - **Why it matters:** Splitters copying the parent's spelling into a child override get a refusal the parent never got. Refusing is fail-closed, so this is not unsafe. But no Cases cell pins it either way. Decide the rule (normalise a leading `#` / `issue_` like `cli._split` does for `--ids` at `cli.py:857-859`, or refuse and say so in the docs), then add the cell.

- NEEDS-HUMAN — **Several test-fixture citations don't match the target checkout.**
  - **Mismatches:** The brief says `_ONE` / `_TWO_DEP` are at `test_split.py:31-37`. On the target, `:31` is `def _proposal`, and `_ONE` / `_TWO_DEP` are at `:39-40`. `Accepting.setUp` starts at `:90-91`, not `:88`.
  - **Why it matters:** Criterion (7) ("byte-identical … `_ONE`, `_TWO_DEP`, `test_split.py:31-37`") and the Repro instruction both point there. Either the target is not `565b373`, or the cites are stale.
  - **Fix:** Re-pin the commit and the cites. Citations requires Do to cite `path:line` on the target branch, so drifted anchors in the brief lead straight to drifted citations.

- NEEDS-HUMAN — **(6) attributes the refusal to the wrong function.** It says `waves.compute_waves … raises DependencyGraphError (waves.py:99-118)`. The raise is in `check_dep_graph` (`waves.py:112-118`), which `compute_waves` calls at `:248`. That's fine for the assertion, but `Stacks on` resolves against `cfg.bundle` (an ACTIVE bundle only, `:111`). So an inherited `Stacks on` to an archived COMPLETE prerequisite is refused, while `Depends on` to the same bundle is accepted.
  - **The gap:** "parent's `Stacks on` always inherited" therefore turns a parent whose stack prerequisite has already been archived into children that `flow` can never schedule.
  - **What to decide:** Whether that is intended (it is today's behaviour for the parent too), and add a Cases cell either way.

Attempted to fault the root cause, the "Both" option and the scope boundary (#499, #778, #902 exclusions; no change to `brief.py`/`waves.py`/`cli.py`). I could not find a fault in them. They match the thread ("Both: inherit by default, and let a child override with an explicit list"; "at least print each child's missing parent prerequisites") and the cited source. The existence check from the issue's second option is dropped deliberately and with a stated reason, and `check_dep_graph` backs that reason. `Repo + branch target` = `eduralph/pdca-harness @ main` matches the issue URL; `Depends on: none`, and no dependency-state.json was provided.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
