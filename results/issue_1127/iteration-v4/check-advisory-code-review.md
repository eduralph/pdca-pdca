# Advisory code review — issue 1127 (flow-hold-publish-of-do-named-sibling), iteration 4

Lenses: correctness bugs the patch introduces, and reuse / simplification / efficiency.
Grounded on the patched tree at `$PDCA_TARGET`. All gating rows are green (C4 red→green,
host-ci-docs, T3 suite). T4 is deferred to publish.

**Verdict:** I found no correctness bug the patch introduces on the surfaces it owns. The
carry-forward findings from rounds 1–3 read as closed on this head:
- same-wave build, auto-iterate, settle, sign-off and decision (`flow.py:4283-4284`, `:4291-4292`);
- `_same_wave_siblings` (`flow.py:341-347`);
- split adoption and the stranded-children report (`flow.py:5191`, `:4481-4484`, `:4506-4509`);
- the publish that was only tried, now keyed on `pushed` (`flow.py:4685`).

The Do-side plumbing reaches the run on every way a Do ends. It is called before
`_RetryHalt` (`leaves.py:7494`) and in the builder's `finally` (`leaves.py:7557`).
`_after_builder` and `_siblings_changed` are documented "Never raises", so the hand-off
in `finally` cannot be skipped.

Findings:

- NEEDS-HUMAN [human] — **The end-of-run Act beat still treats a held, forged bundle as a
  frozen cycle.** `results` is read straight from disk (`template/src/pdca_harness/flow.py:5349`).
  So a held B that reads COMPLETE sets `any_complete` (`flow.py:5350-5351`), even when it
  is the run's only COMPLETE bundle. `act.frozen_bundles` (`template/src/pdca_harness/act.py:87-94`)
  then hands B's SUMMARY to the Act leaf as "the only material Act reads". This is not
  publish, draft, fold or merge, so it is outside the brief's listed surfaces. It sits next
  to #854 (evidence provenance). The brief's invariant, though, is "publication is a
  consequence of evidence that run can vouch for". Decide at sign-off whether to leave it
  to #854 or a follow-up, or to have this run drop `held_named` from the `any_complete`
  test. Only the human can settle that scope question. It is not a build defect.
- **(info, no action) No `lanes > 1` cell.** `_DoNamed` takes a lock because lane threads
  write it (from `leaves._hand_named`) and read it (from `_advance_one`, `flow.py:959`)
  at the same time. `template/tests/test_flow_forged_sibling_publish.py` drives only the
  serial sweep (`lanes` defaults to 1), so the pooled path (`_beat_sweep_pooled`,
  `flow.py:1005-1023`) is never exercised. The brief lists lanes only as an accepted case,
  not a required cell, so this is a coverage note, not a defect.
- **(info, no action) Efficiency.** `_DoNamed.covering` (`flow.py:4609-4630`) calls
  `Path.resolve()` on every named path, and on the bundle, each time it is called. It is
  called once per beat in `_advance_one` and once per bundle per pass in `_drive_wave`.
  With the small numbers of named paths and bundles a run has, the cost is negligible.
  Caching the resolved forms at `__call__` would save the calls, but it would also freeze
  a resolution that the fail-closed design deliberately re-reads. Leave it as it is.

Nothing else found. No duplicated helper is missed: the hold reuses `_runnable`'s
dependent and partner machinery and the existing `holds` and `_results_rc` path, where
any hold reason gives exit 3 (`cli.py:754` and following).
<!-- pdca:leaf-complete -->
