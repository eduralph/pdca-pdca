## Summary
**User impact:** A sign-off session could mark work as approved on its own, and the harness would then publish it, even while items a human had to check were still open. Separately, an instance could have its work reviewed by the same AI vendor that built it, and nothing said so.

This PR makes the harness ignore any approval the session writes into the result itself, and makes a same-vendor review visible: `pdca doctor` fails on it unless a reason is recorded, and each affected result gets an item to check by hand.

Reported in [#710](https://github.com/eduralph/pdca-harness/issues/710).

**How this differs from the issue text:**
1. The issue asks for edits of `SUMMARY.md` and `signoff-decision` to be blocked. They are not. That would stop sign-off itself, and would not bind the session's shell. Instead, an outcome the session writes is never believed (ADR-0025).
2. The "Done when" is met the same way, by effect rather than by a refused edit: a forged outcome leaves the result awaiting sign-off, and `pdca doctor` fails on a same-vendor reviewer until a reason is recorded.
3. Item 3 of the issue, confining the claude builder, was already delivered by #977.

**Upgrade notes:**
- An instance with a same-family reviewer fails `pdca doctor` until it sets `[leaves.reviewer] same_family_reason` or changes the reviewer.
- A review filed by an older harness has no record of who ran. Such a result gets one blocking item the next time its summary is assembled. Changing the configuration does not clear it; confirm by hand and tick it.
- An outcome recorded with `pdca signoff` from another shell while a session is open is not believed either. Sign off again.

## What to look at
- **Sign-off.** After a session, the sign-off section of the summary is restored to what it was. Ticks, row notes and follow-up notes are kept. To try it: with an item still open, have a sign-off session type `accepted` as the outcome and leave no decision. The result should still be awaiting sign-off.
- **Vendor check.** Set the builder and reviewer to the same family and run `pdca doctor`. It should fail; adding `same_family_reason` turns the failure into a warning.
- **The fiddly part.** Much of the change is telling the real sign-off section and the real open items apart from examples quoted in the same file.

**Known limits:**
- A summary that quotes examples of its own sections in certain combinations is moved aside and reassembled, so its ticks must be made again.
- A session can still delete an open item outright, and acceptance then passes. This PR only reopens items the session hid.
- The vendor item can be lost if writing the reviewer record fails, Check is interrupted and the reviewer is then switched to a stub.
- A harness killed outright mid-session, or one that can neither rewrite nor move the summary, can still leave a forged outcome on disk for a later run.

## Root cause
A bundle's state is read straight from the §9 text of `SUMMARY.md`, which the sign-off session can write, and nothing looked at §9 after the session ended. "The reviewer must differ from the builder" existed only as help text.

## Fix
- `flow.py`: snapshot `SUMMARY.md` around both the single and batch sessions, and restore §9 in a `finally`, before any decision is applied. If it cannot be shown to read as before, move the file aside; if that fails too, hold the bundle and fail the run.
- `signoff.py`: identify the harness's own §9 and §6 rows as distinct from quoted ones, and reopen rows the session hid. `publish.py`, `gates.py` and `act.py` read the same sections.
- `families.py`, `doctor.py`, `assemble.py`, `leaves.py`: one vendor rule for the doctor row and the §6 row. Check records which families actually ran in `check-reviewer.json`, so an escalated or routed builder counts.
- `config.py`, `pdca.toml.jinja`: the `same_family_reason` key.
- Docs 04, 05, 08, 09 and 10, the architecture pages, and ADR-0025 (status Proposed; it adds to ADR-0004 and does not supersede it).

## Verification
Paths are relative to the repository root.

- **Claim:** a forged outcome grants nothing, for single and batch sessions, including one that raises.
- **Checked:** `template/src/pdca_harness/flow.py:180-233`, `:852-859` and `:4430-4446`; `template/src/pdca_harness/signoff.py:519-543`.
- **Test:** `template/tests/test_signoff_session_outcome.py:265-283` and `:652`. The reported defect reproduces without the fix.

- **Claim:** a decision left by the session is still applied, and §6 ticks and §10 notes survive.
- **Checked:** `template/src/pdca_harness/signoff.py:536-543` replaces only §9's lines.
- **Test:** `test_signoff_session_outcome.py:328-412` and `:644`. These include guards on behaviour that must not change.

- **Claim:** a summary that can be neither restored nor moved is not published or folded, and the run does not report success.
- **Checked:** `template/src/pdca_harness/flow.py:236-248` and `:1045-1046`.
- **Test:** `test_signoff_session_outcome.py:672-733`.

- **Claim:** `pdca doctor` fails on a same-family pair, warns when a reason is recorded or the vendor cannot be told, and passes otherwise.
- **Checked:** `template/src/pdca_harness/doctor.py:302-351`; `template/src/pdca_harness/families.py:207-221`.
- **Test:** `template/tests/test_doctor.py:1555` onward. The same-family failure is absent without the fix.

- **Claim:** a same-family or unidentifiable review adds one §6 item, which blocks accept but not an automatic rebuild.
- **Checked:** `template/src/pdca_harness/assemble.py:400-453`.
- **Test:** `template/tests/test_reviewer_vendor_note.py`, red without the fix.

- **Whole tree:** the root suite, including render and update compatibility, and the offline driver suite pass. Docs lint, site render and link audit are clean.

Fixes #710
