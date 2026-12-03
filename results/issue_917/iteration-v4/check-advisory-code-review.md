# Advisory code review — issue #917 (reviewer-sandbox-posture-visible)

Lenses: correctness bugs the patch introduces; reuse, simplification and efficiency.
Grounded on `$PDCA_TARGET` (the patched head).

**Result: neither lens turned up a defect that needs a human decision or a rebuild.** I filed no NEEDS-HUMAN items.

## What I checked and found sound

- **Partial state on failure / persistence order.** `_confine_and_seed` (`template/src/pdca_harness/leaves.py:5198`) writes the spawn marker first. If that write fails, the leaf is not spawned and goes the existing `_FAIL_STARTUP` route. The posture record carries the marker's token, so a stale record that could be neither replaced nor removed cannot stand in for this run (`template/src/pdca_harness/assemble.py:537`). A failed record write fails closed: the leaf has a marker and no record, which reads as `unknown`. This closes the gaps from iterations 1–3: advisory fail-open, reading live config, and a stale record being accepted.
- **Fail closed where the design says so.** `posture_reason` parses strictly. A non-string, empty or whitespace value counts as absent and prints a `config:` line (`template/src/pdca_harness/config.py:686-697`). A posture marked `unknown` gets a §6 item even when a reason is set (`assemble.py:584`). Doctor shows a leaf that will not be spawned as MISSING whatever the reason (`template/src/pdca_harness/doctor.py:295`).
- **Template and docs stay in step.** The new key is in `template/pdca.toml.jinja` (commented example plus the "ONE table, ALL its keys" note) and in docs 09. Both record files and both spawn markers are in `DOWNSTREAM_OF_BRIEF` / `DOWNSTREAM_GLOBS` and `EVIDENCE_OWNERS` (`template/src/pdca_harness/state.py`).
- **Markdown injection.** The §5 line collapses whitespace in the operator's reason, so it cannot open a new `- [ ]` line, and it defuses `<!--` (`assemble.py:595`). Doctor quotes the reason with `!r`.
- **Doctor and Check stay in step.** `_leaf_postures` (`doctor.py:264`) builds each advisory through the same `leaves._advisory_leaf` and `spec.get("id") or kind` the spawn uses (`leaves.py:5689`, `:5933`). It goes through `leaves.sandbox_posture` → `_check_leaf_confinement`, so a leaf the spawn would refuse cannot read OK in doctor. `_sandbox_expected` (`doctor.py:224`) keeps the unconditional plan-advisory branch and still excludes codex.
- **The tests can fail.** C4 is red without the production hunks (24 failures) and green with them (`gate-logs/C4-verify.log`). Each part has its own tests: record, `posture_reason`, doctor rows, §6/§5.

## Minor notes (advisory, no action required)

- `template/src/pdca_harness/assemble.py:733-738` — `_weaker_posture` runs twice for each leaf on the assemble path: once through `collect_needs_human` → `_posture_items` (`assemble.py:426`) and again in `_posture_line`. Each run re-reads the marker, the record and the artifact. That is a few small file reads per bundle, so the cost does not matter, and computing the postures once and passing them to both callers would make the code more coupled. I mention it only as an optional simplification.
- `template/src/pdca_harness/doctor.py:264` — `_leaf_postures` keeps a command-mode leaf with an empty `argv`, which `_command_leaves` (`doctor.py:345`) drops. So that misconfigured leaf gets a posture row but no CLI row. This does no harm, since the spawn fails on it anyway, and the row is still accurate.
- **The T3 failure has nothing to do with this diff** (`gate-logs/T3-suite.log:83`, `:1483`, `:3529`). It has two causes:
  - `test_render_then_slice`: a live vendor `overloaded_error 529`.
  - `test_publisher_git_check_asks_with_the_environment_the_leaf_gets`: a `PATH` mismatch in the publisher leaf's environment.

  This diff touches neither the publisher leaf nor render-and-run. Iteration 3's carry-forward already reproduced both failures on the base.

<!-- pdca:leaf-complete -->
