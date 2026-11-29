# Advisory code review — issue 861 (squash-recovery-names-every-line)

Lens: correctness bugs the patch adds, plus reuse / simplification / speed. Advisory only.
Line numbers are on the patched target at `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/flow.py:1208-1209`: `_on_a_line_next` returns `False` when `d/brief.md` does not exist. Its own docstring (`flow.py:1203-1204`) says a brief that "cannot be read (gone, or not text) cannot rule an edge out: yes", and the brief's fail-closed rule says the same: when the run cannot tell, give the delete step. Only the `OSError`/`ValueError` branch (`flow.py:1222-1223`) returns `True`. The one caller cannot reach this today, because `squashed` is only filled from deps read off that same brief (`flow.py:806`, `bp.exists()` gate). It is still a trap for any later caller. Fix: return `True` there, or change the docstring to say a missing brief means no edge.

- Minor simplification, no action needed: the "capitalise the first letter of a sentence fragment" idiom shows up twice in new code (`flow.py:920` `change[0].upper()…`, `flow.py:947` `also[0].upper()…`). A small helper, or having `Reissue.change()` / `Reissue.delete_step()` return text that is already capitalised, would remove the duplicate. Cosmetic.

## Checked and found clean

- **All fold paths get the shared record.** Every call that reaches `_gone_branch` gets the run's one `Reissue`: the carry (`flow.py:2003`), the in-run fold (`flow.py:3599-3605`) and own-base builds (`flow.py:1284` → `integrate.py:896`). The only call without it is the dry-run fold (`flow.py:1951`), which merges nothing.
- **No silent record changes.** `_gone_branch` records `leave_out` before it raises (`integrate.py:1476`). Every caller prints that message: the fold's `skipped` path is surfaced through the carry's `why`, the in-run fold stops and prints `exc`, and `_bundle_bases` holds and announces. So the record never names a re-run the operator was not told about.
- **Splitting `_carry_finished` into judge-all-then-fold-all keeps the per-target state.** `partners` and `base_ref` are rebuilt per target in the second loop, and `tip` is carried in the `judged` tuple. Folding one target does not move another target's line.
- **Repeated calls stay idempotent.** `Reissue.leave_out` / `ask_to_name` / `drop_on` skip duplicates, and `told` stops the same line from being asked twice.
- **Tests follow the printed output.** The added tests import no new symbol (they do not use `Reissue` or `_on_a_line_next`). `_every_step` (`template/tests/test_stack_squash_merge.py:1850-1876`) works out the drops, deletes and re-run batch from the run's printed text rather than hard-coding them, so the outcome legs really test "following every printed step". C4 log: 12 failures without the fix, green with it.

<!-- pdca:leaf-complete -->
