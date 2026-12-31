# Advisory code review — issue 982 (unconfined Check leaf refused or flagged)

Lenses: correctness bugs the patch introduces; reuse, simplification and efficiency. I grounded this on the patched tree at `$PDCA_TARGET`. All gates in `check-gates.json` pass; T4 is deferred to publish.

**I found no correctness defect in this diff, and nothing that needs a human decision.** What I checked:

- **Exception order in doctor:** `template/src/pdca_harness/doctor.py:272-275` catches `_LeafUnaccepted` before its parent `_LeafNotSpawned`. A leaf refused for want of a reason keeps its confinement, so `_check_leaf_posture` reaches the "not confined … and Check will not run it" gap (`doctor.py:388-390`). It never reaches the `confinement is None` "refused" branch, whose text is wrong for this case.
- **No partial state:** `_LeafUnaccepted` is raised inside `_check_leaf_confinement` (`template/src/pdca_harness/leaf_confine.py:1342-1350`), before `_seed_sandbox_settings` runs (`leaves.py:6590`). A refused leaf seeds nothing.
- **Record order:** the record is written in the `preflight` hook (`leaves.py:6558-6568`). `_invoke` calls that hook right before the spawn, on every attempt and in interactive mode too (`leaves.py:978-979`). It writes atomically through `_replace_record`. If the write fails, it raises `_LeafNotSpawned`, which is filed as `_FAIL_STARTUP` (`leaves.py:1431-1433`). So the leaf is not spawned.
- **Concurrent leaves:** `_ROUND_REFUSED` is set in `run_check_leaves` before `_run_round` runs. `_run_pooled` copies the context inside that scope (`leaves.py:7301`), so pooled leaves see the round's refusal. Each leaf has its own record file, named after its error log (`state.py:364-368`), so the reviewer and an advisory with id `review` or `reviewer` cannot collide.
- **Every spawn path is covered:** both spawn sites go through `_confine_and_seed` (`leaves.py:6643`, `:7377`). The only callers of `run_check_leaves` are `driver.py:137` (fresh run) and `driver.py:213` (resume), so no path skips clearing old records.
- **Archive and ownership:** `UNCONFINED_GLOB` is in `DOWNSTREAM_GLOBS` and `EVIDENCE_OWNERS` (`state.py:226`, `:304`). It does not overlap `check-advisory-*.md` or `check-reviewer.json`.
- **Quoting in §6:** the reason is quoted with `_quoted`, a `json.dumps` that escapes newlines and defuses `<!--` (`leaf_confine.py:1160-1163`). An unreadable or malformed record still gets a row (`assemble.py:463-495`).
- **Docs table:** the new per-family table in docs 05 matches `families.BUILTIN` (`claude`, `codex`, `gemini`, `generic`, `other`) and the branches of `_check_leaf_confinement`.

Minor, non-blocking notes. None of these is a NEEDS-HUMAN item.

- `template/src/pdca_harness/leaves.py:6586`: when an earlier Check's record cannot be removed, every leaf in the round is refused, including claude and codex leaves the harness would confine. The brief's Cases line ("If one cannot be removed, that leaf is not spawned") can be read more narrowly. This is the stricter, fail-closed choice, and it avoids §6 showing a stale row as this Check's. I note it only so the builder lists it in build-notes; I am not asking for a change.
- `template/src/pdca_harness/leaves.py:1432`: when the record cannot be written, the error log ends with the default `_OUTSIDE_THE_POLICY` text ("it would have re-run the bundle's code outside the sandbox policy…"). For a leaf the operator already accepted to run unconfined, a more accurate consequence would be "it would have run with no record for §6". The words before it (`leaves.py:6566-6568`) already explain this, so this is a wording nit.
- `template/src/pdca_harness/assemble.py:494`: `_one_line(row)` adds little, because `_quoted` already escapes newlines in the operator's reason. It is harmless defence in depth and costs nothing, so I suggest no change.

<!-- pdca:leaf-complete -->
