# Advisory code review — issue 909 (gate run writes only driver-captured evidence)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. All citations are to the patched target at `$PDCA_TARGET`.

I found no blocking correctness defect. I traced these paths and they hold up:

- **Hold placement.** `_launch` is entered after the driver's own writes before the rows: the stale-snapshot unlink, the marker, `_snapshot_patch` and `verify_pin` (`template/src/pdca_harness/gates.py:690-707`).
- **Order on exit.** The rows are compared (`_after_rows`) before the lane or overflow tree is released, because ExitStack exits in reverse order. Logs are written only after `with rows_on` exits normally (`gates.py:746-747`).
- **Key order.** Each row still ends with `duration_secs` then `log`.
- **Interrupts.** An interrupt or a row that raises is cleaned up and then re-raised (`gates.py:1188-1202`).
- **`pdca gates <id>`.** It returns 1 with no traceback (`cli.py:1252-1255`).
- **Gate evidence.** C4 is red→green, and T3 passes 4127 tests (`gate-logs/T3-suite.log`).

Findings:

- NEEDS-HUMAN [impl] — The settled round's clean path is untested. `run_settled` no longer writes each row's log inside the row loop. It now stores them in `logs` and writes them once, at `template/src/pdca_harness/gates.py:382` (`_write_logs(..., clear=False)`). No test asserts that a clean settled round still leaves `gate-logs/<rule>.log` for each spliced row, or that the spliced row has its `log` key:
  - `template/tests/test_settled_rounds.py` makes no assertion on `gate-logs` or `log`.
  - `template/tests/test_gate_provenance.py` covers only the refused settled run (`test_d_a_settled_row_that_plants_or_changes_an_entry_splices_nothing`).
  
  If that line were deleted or moved, or the row dicts were copied before it ran, a settled row would lose its evidence log (#370) and every suite would still pass. Add one cell: a clean `run_settled` whose spliced row has `"log": "gate-logs/<id>.log"`, with that file present.
- `template/src/pdca_harness/gates.py:377-379`: the stderr message in `run_settled` still says patch.diff or the snapshot "was written while the settled round's rows ran". After this patch, a write by a row is refused before control gets here (`except GateRefused` at `:375`). So this branch now fires only for a write from outside the rows, such as a concurrent process or a stale snapshot. The patch rewords the matching message in `_run_checks` (`:741-743`, "written after the round's snapshot was taken") but leaves this one as it was. It is a wording-only fix (P3), so I have not marked it NEEDS-HUMAN.
- Reuse (P3, not NEEDS-HUMAN): `_after_rows` (`template/src/pdca_harness/gates.py:1205` onward, about 110 lines) builds its refusal line almost clause for clause like `leaves._after_sizer` (`template/src/pdca_harness/leaves.py:2880`). This covers the opened-to-owner, unlisted, unseen, taken-out, put-back, lost and stranded clauses, and the distrust and re-run tails. `_read_whole` (`gates.py:926`) is likewise `do_safety._read_held` (`do_safety.py:522`) without the cap.

  The brief asks for these departures to live in `gates.py` and leaves Do and the sizer unchanged. Within that scope, keeping two copies is a fair choice. Still, if one copy's wording or clean-up order changes and the other does not, the two will drift apart. A follow-up issue could factor out a shared line-assembly helper.

Nothing else to report. I found no partial state on failure (a refused run writes no record, and logs come only after the audit), no persistence-order problem, and no gap between the template and the rendered output (`docs/05-check.md` has no copy under `template/`).

<!-- pdca:leaf-complete -->
