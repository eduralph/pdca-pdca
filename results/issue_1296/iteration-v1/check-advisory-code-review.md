# Advisory code review — issue #1296 (unfinished sign-off holds the bundle)

Lenses: correctness bugs introduced by the patch; reuse / simplification / efficiency.
Grounded on `$PDCA_TARGET` (patched tree, base `538ed83`). Gate evidence read: C4 (red on 25+
legs without the fix, green with it), T3 (4635 tests OK, 5 skipped).

## Findings

- NEEDS-HUMAN [human] — The patch changes an assertion that already existed, which goes against success criterion (g) ("No existing assertion changes"). The change is at `template/tests/test_unfinished_gate_run.py:1217-1220` (`NothingPlanted.test_nor_does_what_the_sign_off_session_that_follows_writes`, killed leg). The old check was `(AWAITING_SIGNOFF, [])`: no record left after the killed session. The new check says a `"sign-off"` record is left. C4-verify.log:24/36 shows this leg fails without the fix, so the edit is real and needed. It follows from the brief's own Case "a leftover record of a gate run … [is] replaced by the session's in one step". A session that is killed now always leaves its own record, so the old `[]` can no longer hold. Two parts of the brief conflict here, and the builder cannot settle that by iterating. A human should accept the narrowed assertion or re-scope (g).

- (low, no action required) The run's hold line is inaccurate on one path. `flow._record_stays` (`template/src/pdca_harness/flow.py:221-229`) calls `_unrestored(..., what=…)` when the window's own comparison finds §9 differs although `_put_back_signoff` had put it back. That happens with a session that outlives its driver and writes again. The flow line uses the specific `what` text. But `hold.unrestored` still records the bundle under `hold.UNRESTORED`, and the hold line built from that at `template/src/pdca_harness/hold.py:439-441` says "nor was SUMMARY.md moved aside". On that path the put-back succeeded, so this is only partly true. The hold and the exit code are right, so this is not a correctness bug. If it is raised at all, it is a P3 wording follow-up.

## Checked and clean

- **Fails closed:** `_section_9` (`unfinished.py`) treats only `FileNotFoundError` as absent. EACCES, a directory, a FIFO (opened `O_NONBLOCK`, then rejected by the `S_ISREG` check) and non-UTF-8 text all raise. `_against` catches the raise, so the bundle is held. A before-text that could not be read goes into `paths`, not `entries`, so `entries.get(_SUMMARY)` is `None` and the bundle is held "could not be read before". This matches the brief's Cases.
- **Digest equivalence:** `signoff.signoff_digest` (`signoff.py:543-550`) hashes `_around(lines)` plus the raw §9 span. That is what `put_back_signoff` (`:569-573`) goes by. Where `_around` is `None` on both sides it is slightly stricter, which fails closed. Both sides read with `encoding="utf-8"` and universal newlines, the same as `flow._signoff_before`.
- **Partial state / interrupt:** `_open_signoff` (`flow.py:173-197`) undoes every window it opened on any `BaseException`. `open_window` undoes its own partial records first, and `Window.undo` touches only records that are in `_OPEN`, so a leftover record is put back exactly. A per-bundle `Unrecorded` leaves the bundle out with one line. The test `test_those_of_a_batch_that_is_interrupted_before_its_session_are_undone` can fail on this.
- **Link and bundle in one batch:** `beside` skips records already owned by an earlier window. `Window.close` on a window with no records falls back to `found(self.d)`, so the second name answers by what the first one left. Both queue orders are tested (`link=5`/`9`).
- **`_put_back_all` never raises:** `close` is cached (`_said`). The `except` path calls `_unrestored`, where `found` never raises and the print is wrapped in `suppress`.
- **Batch bookkeeping:** names left out of a session, and `UNSETTLED` from a post-session apply, go into `unsettled`. `_build_all` and auto-iterate now skip them, so the line is printed once per run (that test asserts it). The run still ends through the existing "no progress" branch.
- **Reuse:** the `_at_once` opener replaces the inline lambda in `_live` (a good dedupe). `_ways_out_of_signoff` and `signoff_entries` reuse the existing `_Words` and `put_back_signoff` machinery rather than copying it. The new test module imports the `_Case` fixture from `test_unfinished_gate_run.py`, as the brief requires. No hot-path cost: one extra small file read per bundle per session.
- **Template/rendered parity:** the docs touched (`docs/05-check.md`, ADR-0025) exist only at the repo root, so they have no `template/` twin to update, and the patch adds no new config key.

<!-- pdca:leaf-complete -->
