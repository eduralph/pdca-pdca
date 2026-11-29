Bash was unavailable in this run (sandbox failed to start: `apply-seccomp: write /proc/self/setgroups … Permission denied`); review done with Read/Grep/Glob only.

# Plan review — squash-recovery-names-the-rerun-line (#912)

Checked against the target source at `$PDCA_TARGET`. Every `path:line` the brief cites resolves on this checkout and says what the brief claims: `flow.py:778`, `:916`, `:923`, `:1868`, `:1946-1947`, `:1957`; `integrate.py:141`, `:173`, `:1462`, `:1497-1510`; test helpers `:68`, `:537`, `:639`, `:1257`, `:1429`, `:1459`. The root-cause framing holds up. `reissue_line` is fed three different `without` sets: the per-target `gone` at `flow.py:1946`, `[d.name]` at `integrate.py:1462`, and nothing at all, since `flow.py:916/923` hash `asked | carryable` and P is never removed. I could not fault the defect statement itself. The findings below are about the dependency, the criterion and the scope.

- NEEDS-HUMAN — **The prerequisite has not landed, but the brief treats it as landed.** `dependency-state.json` gives `"911": {"exists": true, "state": "PLANNED"}`. The brief disagrees with that in several places:
  - Out of scope says "WHETHER the not-checked step is printed … (#911, already landed)".
  - Falsifiability says C4 runs "against … the folded line holding #911, via `$PDCA_VERIFY_BASE`".
  - Citations are expected "on the base this builds on (the folded line holding #911)".
  - (d) asks to update "whatever #911 pinned at `flow.py:916`'s name".
  - (a-kept) requires "#911's legs (a) and (a2) stay green".

  None of these exist yet. Both bundles rewrite the same `flow.py:901-925` block and the same docs paragraph (see the Ordering note). So if Do starts before #911 is COMPLETE and folded, the base, the red→green baseline and the "assertions to update" list are all undefined. Either gate the run on #911 reaching COMPLETE, or reword the brief so it does not claim #911 has landed.

- NEEDS-HUMAN — **"Computed once per run" contradicts the brief's own invariant and leg (b2).**
  - Scope says: "One shared re-run computation … computed once per run and used by `flow._carry_finished`, the `_runnable` hold … and `integrate._gone_branch`".
  - The invariant and (b2) say the opposite. A fold stop learns its own id only during a wave, after the carry has already printed. The stop then "names that full set", while "an earlier carry line may name a smaller set".

  So the record is a mutable accumulator that grows across the carry, then each wave's fold, then `_runnable`. The iteration-4 fix ("record only when its skip message survives … snapshot and restore the record around `_fold_lines`") depends on exactly that mutability. Do needs one model. As written, a builder can take "computed once" literally, compute the set before wave 0, and fail (b2). Or they can build an accumulator that the Scope text says not to build.

- NEEDS-HUMAN — **The success criterion depends on a test-side parser the builder writes, so it can be satisfied by construction.**
  - Legs (b), (b2), (c) and (f) are all judged by "following every printed step". That reading is implemented by `_every_step`, which "is NOT on `origin/main` … write them here".
  - The same builder who changes the messages also writes the helper that parses those messages into drop / delete / re-run actions. If the helper leans toward the new wording, the legs go green whether or not a human following the text would be safe.
  - The criterion only becomes falsifiable if the brief pins the parsing contract independently of the patch, for example the exact sentence forms `_every_step` must recognise ("drop X from Y's brief", "delete <branch> on origin", "re-issue without X", "name X"). It should also require `_every_step` to fail closed (assert) on any step text it cannot parse. Otherwise C4's red→green on (b)/(b2)/(c) shows the helper agrees with the patch, not that the advice is complete.

- NEEDS-HUMAN — **One "Cases" line has no test leg and cannot be verified as written.** The brief says: "Fail-closed: when the run cannot tell whether a prescribed re-run would continue a line … that dependent's message names every such line it can name." Nothing in (b)–(f) exercises it, and "every such line it can name" has no deterministic oracle. Either add a leg, for example the `unjudged` path at `flow.py:873` / `:915` with an out-of-batch carryable id, or drop the line from Cases.

- NEEDS-HUMAN — **The scope still holds several logical changes, which is the reason the parent was sent back four times** (the brief notes the prior attempts went back "as oversized"). This child bundles:
  1. The shared re-run record used by three sites (the stated fix).
  2. A behaviour change to *who* gets the delete step: "grows from #911's 'D is on a line now' to '… OR D has a `Depends on` / `Conflicts with` edge to an id the re-run adds'", computed via `_closure_members` (`flow.py:1101`).
  3. Restructuring `_carry_finished` so every target's `why` is resolved before the first line prints. Leg (b) requires this, but today printing happens inside the per-target loop (`flow.py:1868` … `:1958`), after that target's own `_fold_lines` at `:1913`.
  4. The iteration-4 regression fix around `_fold_lines` / skip messages.
  5. Two docs paragraphs.

  Items (2) and (4) are separable review surface. (4) is green on the base by design (Falsifiability: "Leg (f) is green both sides"), so C4 cannot show it is needed for this defect. Consider splitting (2) and (4) out, or at least name (3) as a planned restructure rather than leaving it implicit in (b).

- NEEDS-HUMAN — **The tracker thread is missing, so the brief's framing could not be checked against it.** This sandbox has no `notes.json` and no `sources/` directory (Glob of the cwd shows only `brief.md`, `dependency-state.json` and `.claude/`). The Plan-decision numbering ("decision 2/3/4") and the #626 / #861 iteration-v4 evidence are cited only by paths under `/home/eddie/pdca/pdca-pdca/results/…`. Those paths are outside this review's inputs and I did not read them. Whether a maintainer constraint in the #912 / #861 thread contradicts the all-or-none rule or the union-only reading is unverified. The human should confirm those decisions against the thread at sign-off.

Attempted to fault the root cause and the cited code paths; could not. The cited sites do compute three inconsistent re-run sets.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
