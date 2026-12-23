# Advisory code review: correctness and reuse (issue #1253)

**Verdict:** I found no correctness defects that need a human or another build round. Both lenses come back clean apart from the two minor notes at the end, and neither is tagged NEEDS-HUMAN.

## What I checked (grounded on `$PDCA_TARGET`)

- **One rule for hiding.** `assemble.hidden_deferrals` (`template/src/pdca_harness/assemble.py:715-752`) is the only place that decides which entries are hidden. Assembly uses it at `assemble.py:698` and `:702`, and the iterate uses it at `template/src/pdca_harness/autoiterate.py:428-429`. Both compare entries exactly (`text in hidden`), and both callers build `hidden` from the same `ledger` list, so the two readings cannot drift apart. This is what the brief's invariant asks for.
- **Retire logic.** Hidden entries are added to `protected` before the open-row and tick loops run (`autoiterate.py:429`). They also stay in `rendered`. The result:
  - an exact tick on a hidden entry hits only that entry, which is protected, so nothing is retired;
  - an edited tick that matches a hidden entry and a visible one gets two hits, so nothing is retired;
  - an exact tick on a visible entry is still matched exact-first (`autoiterate.py:439-440`), so it retires that entry.

  This follows the existing handling of `fresh` rows, which is the peer the brief names.
- **Fail closed and no partial state.** `hidden_deferrals` returns an empty set only on `FileNotFoundError` (`assemble.py:740-741`). A record that is not JSON, not UTF-8, not an object, or has no `rows` raises at `:739` or `:743`. That happens before `_write_ledger` (`autoiterate.py:446`), and `driver._retire_cleared_deferrals` still catches it, so the iterate finishes and the ledger is not touched. No error is caught early, as the brief requires.
- **Gate identity.** Clean means every row with exactly that `check` is `pass` and not `flaky` (`assemble.py:742-745`). That uses the same `r.get("flaky")` truthiness as `_flaky_items` (`:844`). A check that is not on record gives `clean.get(...) is None`, so the entry is shown. When an entry could name more than one check, every candidate must be clean (`:749-750`). The fixes for both carry-forward findings (case-sensitive identity, and a removed longer-named gate) are in place.
- **`_gate_lines` KeyError** (`assemble.py:784`). A row with no `result` now renders in §5 instead of aborting assembly. `assemble.py` has no other unguarded `r["result"]` left (grep found none).
- **The tests can fail.** The C4 red leg (`gate-logs/C4-verify.log:16-201`) fails in the success-criterion cases: (a) the visibility cases, (c) the word-for-word tick case, and the RealRounds ledger case. The green leg runs 9 tests and passes (`:10-15`). T3 ran the full driver suite, so `test_autoiterate.py` and `test_signoff_verbatim.py` still pass.

## Minor notes (advisory, not NEEDS-HUMAN)

- **Possible simplification:** `template/src/pdca_harness/assemble.py:698`. `_deferred_needs_human` calls `hidden_deferrals` even when the ledger is empty. That re-reads and re-parses `check-gates.json`, which `assemble_summary` has already parsed at `assemble.py:578`. Two possible tidy-ups:
  - return early when the ledger is empty;
  - let `hidden_deferrals` accept an already-parsed record, while `retire_cleared` keeps reading from disk, since the brief requires the record as it is at the iterate.

  The cost is one small JSON read per assembly, and behaviour does not change: an unreadable record would already have raised at `:578`. This is a P3 at most.
- **Test strictness:** `template/tests/test_deferred_gate_rows.py:285`. `assertRaises((ValueError, KeyError, TypeError))` accepts any of three exception types. It still proves the fail-closed property: something raises, and the ledger bytes stay the same. Not a defect.

No NEEDS-HUMAN findings.

<!-- pdca:leaf-complete -->
