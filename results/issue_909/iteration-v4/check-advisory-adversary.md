# Adversarial review: issue_909 (the gate run writes only evidence the driver captured)

## Re-running the red→green proof

- **Green leg, re-run here.** `PYTHONPATH=src python3 -m unittest tests.test_evidence_provenance`, run from `$PDCA_TARGET/template`: 81 tests, OK.
- **Red leg, from the frozen log.** `gate-logs/C4-verify.log:983-1407` shows 35 failures with the production change reverted. All of them are assertion failures; there is no Import, Attribute or Name error, so the red comes from behaviour and not from missing API.
- **Golden cell.** The clean-run cell (`test_a_clean_run_writes_what_the_base_wrote`) passes on both legs, as the brief intends.
- **The C5 `pass` is empty.** The gate says "patch adds no new test file — nothing to assert" (`gate-logs/C5-prod-path.log`), because the cells were appended to #919's existing file. I checked the production path by hand instead:
  - the cells call `gates.run_gates` (`template/tests/test_evidence_provenance.py:1318`), `cli.main` (`:1676`) and `assemble.collect_needs_human` directly, so they exercise the real code, not a copy;
  - do not cite C5 as evidence for this patch.

## Attacks that failed (the fix held)

Each of these was run against the patched tree and the result was correct:

- **Symlinked `gate-logs`.** A `gate-logs` symlink planted to an outside directory was taken out. The outside directory was untouched and the record was the driver's.
- **Inode reuse.** Two cases:
  - `rm patch.diff; printf forged > SUMMARY.md`;
  - `rm brief.md` plus a forged `check-gates.json`.

  In both, everything was put back, with one `gates:` line and one §6 item.
- **FIFO or device entries.** A FIFO or a link to a device in place of a held file is guarded by `O_NONBLOCK` and `S_ISREG` in `do_safety._content`.
- **Other suites whose gates write into `$PDCA_BUNDLE`.** `template/tests/test_flow_wave_mode_none.py:112,119` and `test_sources.py` reach the bundle only through `run_gates_dry`, publish's T4 slot or `notes_cmd`. None of those hold anything, so they are unaffected.
- **Kept bundles in root scans.** A bundle moved aside as `.pdca-gate-kept-issue_*` matches no `issue_*` root glob, so no scan picks it up.

## Findings

- NEEDS-HUMAN [human] — **A run that cannot put the bundle back leaves no lasting mark, so the next Check records CHECKED over what the gate wrote.**
  - **Where:** `template/src/pdca_harness/gates.py:1150-1151` and `:1332-1333` raise `BundleChanged` and leave the bundle at BUILT, with nothing persisted. `docs/05-check.md:666` admits that "the next Check runs on whatever is left".
  - **Case, run on the patched tree:**
    - the bundle's `patch.diff` is just over 1 MiB, so it is held by its hash only;
    - one gating row: `grep -q FORGED "$PDCA_BUNDLE/patch.diff" || { <rewrite patch.diff, append FORGED>; }; grep -q FORGED "$PDCA_BUNDLE/patch.diff"`.
  - **Result:**
    - Run 1 raises `BundleChanged`. The bundle reads BUILT and the forged patch stays in place.
    - Run 2 is the next `pdca run` or `pdca flow`, which can run unattended. It records `overall: pass` and CHECKED over the patch the gate wrote, with no #909 §6 item.
    - A one-time write under `sources/` behaves the same way.
  - **What the brief asked for:** this is the brief's own case, "Gate edits a file under `iteration-v1/` or `sources/` → `EVIDENCE_HOLD` written … bundle reads at most BUILT", and it breaks the brief's fail-closed rule.
  - **Why the brief could not be followed as written:** its premise does not hold on this base. `template/src/` has no `EVIDENCE_HOLD` marker and no #919 quarantine routine or record. For that case the brief said Do should stop and report. Instead the patch:
    - builds its own move-aside scheme (`gates.py:1380-1450`: `_fail_closed`, `_bundle_aside`, `_UNBUILT` at `:881`);
    - deletes plants on the success path (`gates.py:1265`, `_scrub_planted`) instead of quarantining them, so they cannot be inspected afterwards;
    - adds new §6 code (`assemble.py:435`).
  - **Decision needed:** whether a lasting marker (a `state.py` change, out of scope here) is required before this invariant can be claimed, and whether to accept those substitutions.

- NEEDS-HUMAN [human] — **The settled round (#1040) runs gating rows with no hold.**
  - **Where:** this diff changes `run_settled` (`template/src/pdca_harness/gates.py:297-387`) only to move the log write (`:369`, `clear=False`).
  - **Case, run on the patched tree:**
    - a `rounds = "settled"` C4 row whose command writes `$PDCA_BUNDLE/gate-logs/T2-docs.log` ("forged"), `check-review.md` and `build-notes.md`;
    - `gates.run_gates(d, cfg, defer_settled=True)`, then `gates.run_settled(d, cfg)`.
  - **Result:**
    - the bundle reads CHECKED;
    - the record's T2 row `log` key points at the forged log;
    - the planted `check-review.md` and the rewritten `build-notes.md` survive;
    - no §6 item names any of it.
  - **Why it matters:** this breaks the brief's case "Gate writes another configured rule's `gate-logs/<rule>.log` → that log is the driver's capture" on the very path whose verdict the wave hands to the human for accept. It is not among the brief's three accepted residuals; `docs/05-check.md:672` adds it on its own authority.
  - **Decision needed:** extend the hold to `run_settled`, or track it as a follow-up issue.

- NEEDS-HUMAN [impl] — **(P3) The driver discards which row wrote into the bundle.**
  - **What the driver knows:** a change is found by `before_row` (`gates.py:1145`) right after one particular row, or by the sweep after the last row.
  - **What it records:**
    - `_InputHold` keeps no rule id, so the `gates:` line and the §6 item name paths only. Yet the §6 text asks the human to "find which gate's command … wrote there" (`gates.py:970`).
    - When a run raises `BundleChanged`, `_held_rows` (`gates.py:781-789`) skips `_write_gate_logs`. The in-memory captures of the rows that did run, the culprit's included, are dropped.
  - **Case, run on the patched tree:** rows T2, then T3 (appends to `sources/thread.md` and prints "suite output the human needs"), then C4. Afterwards no bundle file holds T3's output, and the line names only `["sources"]`.
  - **Fix:** pass the row's rule id into `before_row` and the sweep, and name it in `_said` and `record()`. On a failed run, write the captures under a `.pdca-gate-kept-…` name.

<!-- pdca:leaf-complete -->
