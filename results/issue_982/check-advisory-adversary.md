# Adversarial review — issue 982 / unconfined-check-leaf-refused-or-flagged

**Result:** I could not refute the main fix or its red→green proof. I found one broken edge case
(low severity) and one shipped document the patch leaves out of date.

## Findings

- NEEDS-HUMAN [impl] — **A leaf whose earlier record cannot be removed is still spawned when Check
  continues as a resume** (`template/src/pdca_harness/leaves.py:7254`). The list of stuck records is
  built only in a fresh round (`{} if resume else gates.drop_unconfined_records(d)`) and is not kept
  anywhere. The gate run finds the stuck record first, but it only prints a warning
  (`template/src/pdca_harness/gates.py:1026`).
  - **Failing case:** a bundle back at BUILT holds an earlier `check-unconfined-advisory-lens.json`
    whose `unlink` fails, and `lens` is now a confined claude leaf. I ran it three ways:
    - `pdca run`: `lens` is refused, as intended.
    - `pdca gates`, then `pdca run`: `lens` is spawned.
    - Driver killed after the gate rows, then `pdca run`: `lens` is spawned.
  - **Effect:** in the last two, §6 says `lens` "ran unconfined" in this Check, which is false. An
    unconfined leaf is not exposed: its preflight has to rewrite the same record.
  - **Contradicts:** the brief ("If one cannot be removed, that leaf is not spawned"),
    `docs/05-check.md:1500`, and the docstring at `gates.py:1026`.
  - **Test gap:** `test_a_leaf_whose_earlier_record_stays_is_not_spawned`
    (`template/tests/test_unconfined_check_leaf.py:742`) covers only `pdca run`. Its neighbour at
    `:727` covers both entry points.
  - **Severity:** low. It needs a file that cannot be removed, and the error is a row too many, not
    a missing one.

- NEEDS-HUMAN [impl] — **A shipped process document still describes the old behaviour**
  (`template/PCDA/quality-cycle/03-cycle-automation.md:155`). It says a Gemini Check leaf "rests on
  its vendor's own sandbox" and that only `pdca doctor` objects until a reason is recorded. After
  this patch Check does not run that leaf without a `posture_reason`, and §6 names it when it does
  run. The paragraph also says nothing of `generic` or custom families, which now follow the same
  rule. The patch corrects the matching row in
  `docs/design/architecture/08-crosscutting-concepts.md:232` but touches nothing under
  `template/PCDA`. This file is rendered into every instance. The brief's docs list does not name
  it either.

## Attempted and not refuted

- **Red→green evidence** (`template/tests/test_unconfined_check_leaf.py`). I re-ran the new file on
  scratch copies: 42 tests pass with the patch. With `template/src` reverted there are 151 failures
  and no load or runtime errors, so the red leg fails on assertions. It drives the real
  `driver.run_issue`. Most cells fake only the vendor CLI, and `Started` spawns real commands.
- **Tests that cannot fail.** I made 12 one-line breaks in `gates.py`, `leaves.py`, `state.py` and
  `assemble.py` (such as no record before the spawn, no archive on iterate, no owner, or the record
  dropped on resume). The new file caught all 12.
- **The three findings carried forward from iteration 1.** A missing executable now gives only "leaf
  did not run". A fresh Check gets past an earlier removable record. Advisories that share an id
  each get a row, including three identical ones and families that differ only by case.
- **The row's text** (`template/src/pdca_harness/assemble.py:463`). Reasons and family names holding
  `NEEDS-HUMAN [impl]`, a ticked box, a code fence, a newline, an escape code or `<!--` still give
  one HUMAN row with no verdict.
- **Retry** (`template/src/pdca_harness/leaves.py:1424`). A transient failure before the start,
  followed by a successful run, gives exactly one "ran unconfined" row.
- **Existing suites.** `test_doctor`, `test_driver_slice`, `test_leaf_memory_cap`,
  `test_leaf_confine_boundary` and `test_codex_check_leaf_confine` pass on the patched copy (279
  tests, 5 skipped). I did not re-run the full T3 suite; its log shows 62 and 4773 tests, both OK.

<!-- pdca:leaf-complete -->
