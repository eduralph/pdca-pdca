# Advisory code review: issue 918 / sizer-writes-before-do-hold

Two lenses: correctness bugs the patch introduces, and reuse or simplification. Every line cited is from the patched target at `$PDCA_TARGET`.

## Correctness

- NEEDS-HUMAN [impl] — **A sizer can still change a Plan-owned entry by making `sizing.json` a link to it (P2).** `_sizer_audited` leaves every entry named `sizing.json` out of the listing and the audit, whatever kind of entry it is (`template/src/pdca_harness/leaves.py:105-106`). `_after_sizer` never checks that file either (`leaves.py:177-182`). Then `run_sizer` reads the verdict through it (`_read_sizing`, `leaves.py:2307-2320`) and `_stamp` writes back through it with a plain `write_text` (`leaves.py:2495`), which follows a link of either kind.
  - **Reproduced** with the patch's own `_Case` fixture (probe script in this sandbox, `probe/probe_hardlink.py`). The bundle holds `notes.json` = `{"keep": "me"}`. The sizer script is `ln notes.json sizing.json`, or `ln -s notes.json sizing.json`.
    - In both cases there was no refusal and the builder was launched (1 call); the bundle reads BUILT.
    - `notes.json` was rewritten by the driver as `{"keep": "me", "brief_sha": "…"}`.
  - This is Success-criterion case (b), "rewrites `notes.json`", reached by another route. It also breaks the Invariant ("may leave the bundle changed only in … `sizing.json`"). The same route works against `plan-advisory-cleared.json` or any other JSON-object entry in the bundle.
  - **Suggested fix:** in `_after_sizer`, count a `sizing.json` that is not a regular, single-link file (`os.lstat`: `S_ISREG` and `st_nlink == 1`) as a finding.
  - Defence in depth: have `_stamp` write to a temp file and `os.replace` it in, so the driver never writes through a name the leaf made.
  - Add a cell for the hard-link case and one for the symlink case.
- **Minor, no action needed: one more step now sits outside the advisory `try`.** `_sizer_prompt(d, cfg)` now runs before the `try` (`leaves.py:70`); before the patch it ran inside the `try`, as an argument to `_invoke`. An exception there would now abort the beat instead of falling back to the structural estimate. In practice `_pointer_clause` / `_artifact_path` already catch `OSError` (`leaves.py:2479`), and `_sizer_key` reads `brief.md` earlier. So I found no way to reach this today.

## Reuse and simplification

- **P3, optional: `_sizer_audit` is a third copy of the audit logic.** It (`leaves.py:134-163`) restates most of `_audit_bundle` / `_audit_known` (`leaves.py:3306-3341`): planted vs changed, the snapshot moved into planted, Do paths, and the close-marker fallback when the bundle can't be listed. The differences are real: Do-owned top-level entries are audited too, and nothing is left in place for Check. Still, a later fix to one copy (for example the close-marker or snapshot rules) can easily miss the others. A shared core with an `include_do` / `held=()` switch would keep the three in step. This is not a blocker.
- **P3, optional: the "put back" wording names a different leaf than the other messages.** `_put_back_said(hold, who="sizer")` (`leaves.py:195`) hard-codes `"sizer"`, while `_take_hold(..., who=label)` (`leaves.py:126`) and the refusal text use `label`. So on the escalated pass, one line says both "sizer (escalated)" and "the sizer". Passing `label` would make them match.

## Checked and found sound

- Every path out of `_sizer_pass` runs the audit:
  - a clean exit;
  - an `Exception` with no finding, which stays advisory;
  - an `Exception` after planting, where the refusal wins;
  - an interrupt, which is cleaned up and named, and then re-raised.
- A verdict from a pass that left a finding is removed and never stamped, because `DoRefused` propagates before `_stamp`. So (e) holds.
- A rubric snapshot the sizer removed counts as `hold.lost`, so the builder is refused. That settles the iteration-1 carry-forward.
- `_refuse_unreadable` now names the leaf it was about to start (`leaves.py:231-243`).
- The tests cover the plant-then-fail cell (`template/tests/test_sizer_provenance.py:223-229`), which the carry-forward asked for.
- T3: the two failures in the log are `test_render_then_slice` and the publisher-environment test (`gate-logs/T3-suite.log:83`, `:2107`, `:5914`). Neither touches the sizer path. The earlier round already recorded both as reproducing on base.
<!-- pdca:leaf-complete -->
