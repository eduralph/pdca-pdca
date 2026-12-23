# Advisory code review: correctness + reuse (issue #1253, round 2)

Ground: the patched tree at `$PDCA_TARGET`. Gate evidence: `gate-logs/C4-verify.log` shows 11/11 tests failing before the fix (44 failures, 8 errors) and passing after it. `gate-logs/T3-suite.log` shows the driver suite OK (4209 tests, 5 skipped), including `test_autoiterate` and `test_signoff_verbatim`.

**Verdict: no correctness bug introduced on either lens. Nothing NEEDS-HUMAN.** Both iteration-1 findings are fixed:
- Exact check identity: `clean` is keyed on the raw `check` and never goes through `_norm`, so `C4 Verify` cannot hide `C4 verify` (`template/src/pdca_harness/assemble.py:739-743`). Subtests cover a case-only rename, a spacing-only rename and a "named alike" gate.
- Row without `result`: assembly no longer raises `KeyError` here (`template/src/pdca_harness/assemble.py:782-783`). `ROUNDS["a row without a result"]` now goes through `assemble_summary`, not only the helper.

Checked and found sound:
- **One shared rule.** `hidden_deferrals` (`template/src/pdca_harness/assemble.py:715`) is the only place the hiding decision is made. `_deferred_needs_human` uses it at `assemble.py:698`, and `retire_cleared` uses it at `template/src/pdca_harness/autoiterate.py:430-431`. No second reading of the rule exists.
- **Hidden entries at the iterate.** A hidden entry is protected by index but stays in `rendered`. So an edited tick that matches both it and a visible entry still gets two hits and fails closed. This mirrors how `fresh` rows are treated (`autoiterate.py:439-442`).
- **Unreadable or row-less gate record.** It raises from `assemble.py:739` before `_write_ledger` runs, and `driver._retire_cleared_deferrals` catches it (`template/src/pdca_harness/driver.py:380`). The error is not caught earlier and read as "nothing hidden", which matches the brief.
- **Case (d), §6 unchanged.** An empty ledger returns before the record is read (`assemble.py:736-737`), so §6 is byte-identical to today's.
- **Tests can fail.** The word-for-word tick leg and the "only the one left out" edit leg both fail on the unpatched tree. The "that one or a listed one" leg (`template/tests/test_deferred_gate_rows.py:218`) already passes on the unpatched tree, because two hits fail closed today. It is still a real guard: it would go red if a hidden entry were dropped from `rendered`.

Minor notes (P3, advisory, no action required in this PR):
- A gate that was renamed can still hide its old entry in one case: the old `check` contained a shorter, still-recorded `check` plus a form word. Example: the gate `C4 verify FLAKY — retry` is removed, and `C4 verify` passes cleanly. The entry then opens with `C4 verify FLAKY — ` and is hidden (`template/src/pdca_harness/assemble.py:745-749`), because only checks still on record are considered. The ledger is plain text, so this cannot be told apart from the text alone. It needs a gate label that contains ` FLAKY — ` or a similar form word, so it is contrived. The brief's "could name two gates" case also accepts this reading. Recorded only so the limit is known.
- Reuse: `hidden_deferrals` parses `check-gates.json` again, although `collect_needs_human` already parsed it just before, both at assembly (`assemble.py:395`) and at the iterate (`driver.py:376-377`). The cost is negligible. The path-based signature is what lets the iterate decide from the record "as it is now", so keeping it is reasonable.

<!-- pdca:leaf-complete -->
