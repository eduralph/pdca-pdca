# Plan advisory — plan cases (issue 982 / unconfined-check-leaf-refused-or-flagged)

I listed these inputs: `posture_reason` (absent / blank / not a string / set), leaf family × argv shape (claude, codex, gemini, generic/other inside or outside an allowed shape, custom with `settings_scope_argv`), leaf role (reviewer / advisory / plan advisory / builder / stub), how the run went (refused / spawned and filed / spawned and failed / interrupted and resumed / codex preflight refusal), batch shape (one leaf / several / run at once), the bundle's lifecycle (iterate, auto-iterate, close, dependency halt, older harness), and doctor's reading.

The brief is unusually complete. The `Cases:` block covers nearly every cell I found in the code, and it states ONE fail-closed rule ("the leaf is not spawned and its error log says why. If it was spawned and that could not be recorded, §6 says the leaf's confinement is not known"). One gap is left: the **record** behind the §6 row. The brief never says when that record is written, where it is stored, or how §6 tells its states apart. The peer it tells Do to mirror handles each of those cells differently from what the Cases ask for.

- NEEDS-HUMAN — **Record timing: the named peer contradicts three listed Cases.** The brief says "the §6 row told from a record of the run … `leaves._record_review_leaves` (`leaves.py:6274`)". That peer is written only *after* a review was filed: `run_review` returns early when `_run_review_sandboxed` is False (`leaves.py:6268-6271`), before `_record_review_leaves` runs at `:6272`. Its record is also keyed to the review's digest (`"review_sha256": _review_digest(d)`, `:6290`; `review_leaves` returns None on a mismatch, `:6306-6316`). If Do mirrors it, three cells break:
  - "*Spawned, then failed or filed nothing* → the row is there". There is no review, so no record and no row.
  - "*Check interrupted and resumed (#369)* → a leaf that ran before the interruption keeps its row". A leaf killed mid-run left no settled log, so `review_never_ran` is true (`leaves.py:6319-6331`) and it runs again on resume. If `posture_reason` was removed in the meantime, the re-run is refused. Nothing then shows that the first, unconfined spawn happened.
  - The fail-closed leg "spawned and that could not be recorded → not known". This leg can only fire if something is written *before* the spawn.

  The brief should state the rule: the confinement record is written **before `_invoke`** (in or right after `_confine_and_seed`, `leaves.py:6346-6363`). It is never overwritten by a later refusal in the same attempt. It is independent of whether an artifact was filed.
- NEEDS-HUMAN — **"Older harness" and "record not written" are the same state on disk, and the brief gives them opposite outcomes.** Cases: "*A review an older harness filed* → nothing recorded, so no row". Fail-closed rule: "spawned and that could not be recorded → §6 says … not known". With no record present, §6 cannot tell these apart. The peer resolves this exact cell the *other* way: `reviewer_vendor_item` turns "no record" into a "not known" row covering both "an older harness filed the review, or its record was not written" (`assemble.py:431-441`). The brief should name the rule that tells them apart: a marker written before spawn, an attempt-format version, or "no record ⇒ no row" with the not-known leg dropped. Otherwise Do picks one and Check flags the other.
- NEEDS-HUMAN — **Where the row is stored when several leaves record at once is unsaid.** "*Several unconfined leaves in one Check* → one row each, also when they run at once" says what must happen, not how. Advisories run on a thread pool (`leaves.py:6941`, `_run_advisory_sandboxed` → `_confine_and_seed` at `:7128`). One shared JSON record like `check-reviewer.json` (`state.py:155`, rewritten whole by `_replace_record`) would lose writes under concurrency. The "Facts for Do" line points to the alternative, a driver-written file among `check-advisory-*.md` (`assemble.py:462-472`). That glob is keyed on leaf ids the operator chooses, and `decorrelation` is already reserved there. An advisory whose id matches the new note's name would collide, and the brief does not list that cell. State the storage rule: one record per leaf, keyed by role and leaf id, under a name no leaf id can take. Or name the lock.

Everything else I enumerated is covered or explicitly out of scope:
- reason states (`config.py:742-745` already reads blank or non-string as `""`)
- claude/codex refusals with a reason set
- gemini whose argv names Claude Code (`leaf_confine.py:1313-1317`)
- generic/other outside an allowed shape, which keeps today's `deny_always` seed (`:1318`)
- custom families with a scope flag
- codex preflight refusal at invoke (`leaves.py:1426`, which still refuses)
- stub, close and halt
- the vendor-complement pick
- iterate and auto-iterate
- plan advisories and the builder (out of scope)
- doctor's refused branch, which needs its own wording (already noted in Facts; `doctor.py:363-369`)

<!-- pdca:leaf-complete -->
