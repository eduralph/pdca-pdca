# Advisory code review — issue 710 (signoff-session-cannot-grant-an-outcome)

Lenses: correctness bugs the patch introduces, and reuse / simplification / efficiency. I grounded every citation on `$PDCA_TARGET` (patched tree). All gates passed: C4 red→green (`gate-logs/C4-verify.log`) and the root and driver suites OK (`gate-logs/T3-suite.log`).

I probed `signoff.put_back_signoff` and `signoff.reopen_hidden_rows` offline with forged SUMMARY.md files:
- Each of these was put back, quarantined (`None`) or left with §9 blank, and the §6 row stayed open: a plain forged outcome; a forged copy of the whole §7–§10 end, whether appended, inserted before the real end, or with the real end wrapped in an HTML comment; §9 demoted to `###`; an unclosed fence in §5 or §10; and a row wrapped in a comment.
- A legitimate tick with a stray fence was kept, as criterion (c) requires.

I found no correctness defect in the restore/hold path itself. In particular:
- `_put_back_all` runs in `finally` and catches everything.
- `UNRESTORED` → `hold.unrestored` → `cli._FAILED_REASONS` is wired through.
- `run_review` unlinks the stale record before it files a review.
- `_LeafHarvest.run` returns the bool that `run_review` now depends on.

Findings:

- NEEDS-HUMAN [human] — `template/src/pdca_harness/signoff.py:546-564` (`reopen_hidden_rows`, called from `template/src/pdca_harness/flow.py:202`): the new mechanism reopens an open §6 row that the session *hid*, by putting it in a fence or comment, or moving it out of §6. It does nothing for a row the session *deleted*. Reproduced offline: with `- [ ] row one` removed from §6 and nothing else changed, `put_back_signoff` returns `False`, `reopen_hidden_rows` returns `[]`, `open_needs_human` returns `[]`, and C6 would then pass a left `signoff-decision: accept`. The docstring's goal is "clearing what nobody ticked", and deletion clears a row more simply than hiding it does. Fixing it would mean reopening every row that was open in `before` and is absent (open or ticked) after. The fix is small, but it decides whether the session may *remove* rows, and the brief puts "whether the human really approved a tick" out of scope (#854). So this is a scope call: close it here for symmetry with the hide case, or file it under #854.
- `template/src/pdca_harness/families.py:219` (`same_vendor`): only the *same* `NO_VENDOR` name on both sides counts as unknown. A reviewer `other` with a builder `generic`, or `other` with `claude`, returns `False` ("different vendors"). doctor then reports OK and §6 gets no row, although `other`/`generic` name no vendor, so independence is not actually known. This follows the brief's literal rule ("different names → different"), so it is not a defect against the spec. It is noted for whoever revisits the rule: treating *either* side in `NO_VENDOR` as unknown would be the conservative reading (a WARN, never required).
- `template/src/pdca_harness/signoff.py:336`: `ensure_needs_human_item` still hard-codes `("- [ ]", "- [x]", "- [X]")`, although this diff adds `_BOXES` (`signoff.py:53`) for exactly that tuple and uses it elsewhere. A trivial reuse nit: replace the literal with `_BOXES`.

No other findings on either lens.

<!-- pdca:leaf-complete -->
