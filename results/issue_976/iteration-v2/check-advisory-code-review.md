# Advisory code review — issue_976 (do-copy-in-and-refuse-planted-later-beat-evidence)

Lenses: correctness bugs the patch introduces; reuse / simplification / efficiency.
Every `path:line` below is on the patched target (`$PDCA_TARGET`).

**Verdict: no correctness bug found that needs a human or another Do round.** I traced the
hold (`template/src/pdca_harness/leaves.py:2490`, called at `:2404`, before any log clearing or
attempt counting), the pre-launch listing (`leaves.py:3091-3094`, taken after
the rubric snapshot and `_record_loop_attempt` writes), the audit/scrub (`leaves.py:2618-2660`),
copy-in with rollback (`leaves.py:2811-2859`, `_undo_copy_in` at `:2764`, which undoes files
first with `patch.diff` first, then directories), the read-back (`leaves.py:2862-2890`) and the
`BaseException` paths (`leaves.py:3129-3161`). I found no ordering, rollback or escaping hole.
The `DoRefused` text written to `build.error.log` by the outer capture (`leaves.py:2441`) carries
the refusal line, because `_format_leaf_attempt` reads `exc.output` (`leaves.py:1207`), so that
log is not left with only "see the line above". The gate evidence agrees: C4 is red then
green, and T3 ran 3028 tests OK.

Minor notes (advisory, no action required):

- `template/src/pdca_harness/leaves.py:2576` — Efficiency. `_fingerprint` hashes directories
  recursively. `_audited` covers `iteration-v*` (driver) and `sources/` (plan), so every
  archived attempt's tree is hashed in full, including `gate-logs/` and the old `patch.diff`s.
  On the success path this runs three times per Do: the listing at `:2602`, the audit at
  `:2902`, and the read-back at `:2927`. A fourth pass runs on the undo path. The cost grows
  with the number of iterations. It is correct as written. A cheaper option would be to
  fingerprint archive directories by (name, size, mtime) and hash only regular files, or
  to fingerprint each tree once and reuse the result within one `_bring_in` call. Not
  worth a round on its own.
- `template/src/pdca_harness/leaves.py:3133`, `:3143`, `:3154`, `:3161` — After every failed or
  refused Do, the output directory under `<instance>.pdca-do/` is kept whenever it is not
  empty. A Python builder almost always leaves `__pycache__/` or `.pytest_cache/`, so in
  practice every failed Do leaves one directory behind, and nothing ever removes them. This
  is intended ("nothing deletes it", `leaves.py:2990-2993`), but the leftovers pile up
  across rounds. A later cleanup could prune directories that hold none of the `owned`
  names. Out of scope here.
- `template/src/pdca_harness/state.py:281` — `survives_iterate` rebuilds a case-folded set on
  every call, and `later_beat_evidence` / `_audit_bundle` call it once per bundle entry. The
  cost is trivial. A module-level frozenset of the folded names would be simpler.
- `template/tests/test_evidence_provenance.py:669` — `_owners` re-implements
  `state.evidence_owners` (fnmatch with case-folding). This is deliberate: the test must
  reach new symbols only through `getattr` so the red leg fails on assertions, not on an
  import error. The test also checks the production helper, but only on one name (`:697-699`), so
  the two could drift on other names without a failure. Worth one more sample
  assertion if this file is touched again (#909 appends to it).

<!-- pdca:leaf-complete -->
