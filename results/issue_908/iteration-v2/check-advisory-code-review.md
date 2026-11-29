# Advisory code review — issue_908 (do-exit-sets-aside-builder-planted-evidence)

Lens: bugs the patch introduces, plus reuse / simplification / efficiency. Grounded on the
patched tree at `$PDCA_TARGET`. Gates: C4 red→green, T3 suite and host-CI docs all pass
(`gate-logs/`).

I found no correctness bug in the main paths. The hold is taken before `leaves.do_build`
(`template/src/pdca_harness/driver.py:169`). The driver's own writes are re-imaged after
they happen (`template/src/pdca_harness/leaves.py:2498`, `:2556`). The bundle is put back
before each retry prompt (`leaves.py:2568`) and swept once the builder exits
(`leaves.py:2594`). The hold marker caps `state.state` at BUILT
(`template/src/pdca_harness/state.py:478-482`). Builder-chosen names go through `shown`
(`template/src/pdca_harness/provenance.py:96-110`), and §6 rows are flattened as a backstop
(`template/src/pdca_harness/assemble.py:1091`). Every iteration-1 finding has a matching
test (`template/tests/test_evidence_provenance.py:446-499`, `:852-895`). I also checked
the driver's other writes during Do. The lane lock, the worktree owner sidecar and the
`gh` shim all live outside the bundle, so the sweep does not mistake them for plants.

Findings:

- NEEDS-HUMAN [human] — An honest build can raise a "the builder wrote files it does not own" §6 item. `template/src/pdca_harness/provenance.py:447-458` keeps only the ancestor directories of the brief-named test file. Anything else the builder leaves beside that test counts as planted and is set aside. Two examples: a `__pycache__/` (or `.pytest_cache/`) from running the test inside the bundle, and a small helper or fixture file next to the test. `assemble.py:449` then files that as a HUMAN tampering item. Nothing breaks, because the files are set aside and the bundle still reads BUILT. But the signal gets noisy, and the human learns to ignore it. Should bytecode and test caches under a kept directory be ignored, or should the builder be told to leave only the named outputs? That is a policy call. The current behaviour does match the brief's "fail closed for anything not listed" rule.
- `template/src/pdca_harness/provenance.py:153-164` — `_grant_tree` recurses, while `_scan` (`:184-218`) was written as a stack walk so that a deep planted tree "is listed (and set aside) rather than breaking the walk". On a deep enough read-only plant, `_grant_tree` hits `RecursionError`. That error is caught at `:507` / `:515`, so it fails closed (removed, or stuck plus a hold). The worst case is a hold where a set-aside would have worked. Low priority: if you touch it, make it a stack walk to match `_scan`.
- Reuse: `template/src/pdca_harness/provenance.py:699-704` (`restore_before_retry`) repeats the "sweep; on an exception mark `.` stuck and hold" block from `DoHold.finish` (`:636-641`). A small `DoHold._sweep_or_hold()` used by both would keep the two failure paths from drifting apart. Cosmetic.
- Efficiency, no action needed: `DoHold.__init__` (`provenance.py:347-350`) holds the bytes of every file in the bundle, including `iteration-v*/` archives and `sources/`. Each sweep (one per retry, one at builder exit, one at `finish`) re-reads every file whose size has not changed (`:390-401`). The brief requires holding every pre-existing file, and `_HOLD_BYTES_MAX` (`:81`) limits memory per file, so this is acceptable. It does grow with the number of iterations a bundle has.

No [impl] findings: none of the above is a defect that should send the build back to Do.

<!-- pdca:leaf-complete -->
