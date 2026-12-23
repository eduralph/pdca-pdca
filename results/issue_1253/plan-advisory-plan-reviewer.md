# Plan advisory — plan-reviewer (deferred-gate-row-settled-by-a-clean-pass)

I tried to fault the root cause, the success criterion and the scope against the target at `3047b92` and could not fault any of them. Every `path:line` the brief cites resolves and says what the brief says:
- `assemble.py:671-700`: `_deferred_needs_human` filters only on `fresh` text and `plan_advisory_cleared`.
- `autoiterate.py:351-431`: `retire_cleared`.
- `driver.py:375-376`: `_retire_cleared_deferrals`.
- `assemble.py:431-435`: the flaky comment.
- `test_autoiterate.py:1129`: `RetiresOnlyWhatTheHumanTicked`.

Criteria (a)–(d) can each be tested deterministically through `assemble_summary` and `driver.advance`. The accept guard (`flow.accept_blockers`, `flow.py:262-298`) reads only §6 and the ledger's readability, so a hidden row cannot block accept through another path. The findings below are the gaps that are left.

- NEEDS-HUMAN — **The tracker record is missing, so I could not check the problem statement or the Plan ruling against the thread.** The sandbox holds only `brief.md`. There is no `notes.json`, no `sources/` and no `dependency-state.json`. Three things in the brief therefore rest on the brief alone:
  - "Fault 1 of #642".
  - "The human ruled at Plan (#642 split, 2026-12-22) that a bundle may then be accepted without anyone having acknowledged the earlier red run".
  - `Conflicts with: 1252, 710`.

  The ruling carries the most weight, because it reverses a documented guarantee. The human at sign-off should confirm that the ruling exists in the #642 thread and covers `FAILED (gating)` rows as well as `FLAKY` ones.
- NEEDS-HUMAN — **The brief tells Do to rewrite one stale statement, but there is a second one.** `Supersedes` names only the comment at `assemble.py:431-435`. The `_flaky_items` docstring at `assemble.py:783-784` makes the same promise: "lifting it here makes C6 hold accept until the human has read the red sample". After the fix, a FLAKY row deferred in round N and followed by a clean pass in round N+1 can be accepted without anyone reading that sample, so the docstring becomes false. Add `assemble.py:777-784` to `Supersedes`, or Check will flag a contradiction the brief did not authorise Do to fix.
- NEEDS-HUMAN — **The brief does not say what "hidden" is computed from at the iterate, so there could be two readings — the #335 failure the brief itself invokes.** The Invariant asks for "one shared decision about which entries are hidden". Scope only names `retire_cleared` and `driver.py:375-376`, and `retire_cleared(d, summary_path, *, fresh=…)` has no gate input today (`autoiterate.py:351`, `:396-401`). The brief should state that the hidden set comes from a single helper, called by both `_deferred_needs_human` and `retire_cleared` (or by the driver, which passes the result in). Otherwise Do may write the gate-matching rule twice. Criterion (c) would not catch that, because it tests outcomes, not the single source.
- NEEDS-HUMAN — **One case can pass the tests while the ledger is touched, which (b) forbids.** Case "`check-gates.json` missing or unreadable at the iterate → nothing is hidden". If "nothing hidden" is read as "everything visible", a tick on an entry that was hidden at assembly — so §6 never showed it — would match exactly and retire it. That breaks the rule "the tick is not consent for it". The fail-closed direction at the iterate is the opposite: when the gate file cannot be read, retire nothing that *could* have been hidden. Spell out which direction applies, and add the case as a leg of (c).
- NEEDS-HUMAN — **Some of the declared scope has no criterion.** Scope includes edits to `docs/07-crosscutting.md:479-516` and one sentence in `08-crosscutting-concepts.md` §8.4. Neither (a)–(d) nor any gate verifies those edits. They are small and on-topic, so this is not a scope violation. But the docs paragraph at `07-crosscutting.md:509-512` ("The ledger is only emptied by you…") now needs a qualifier: entries can be hidden without being emptied. The brief should say that the doc edit must keep "only emptied by you" true and add "hidden while the gate passes cleanly", so a reviewer has something concrete to check.

<!-- pdca:leaf-complete -->
