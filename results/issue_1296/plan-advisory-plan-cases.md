# Plan cases — advisory (unfinished-signoff-holds-the-bundle)

Inputs: `brief.md` and `dependency-state.json` only. There is no `notes.json` and no `sources/`
in this run, so the thread could not be compared with the brief. Target read:
`$PDCA_TARGET` @ `02a45db`, which is `main` *without* #1129. The brief reads lines at `4ce2f8c`.

Dimensions enumerated:
- how the session ends: normal, raise, ^C, SIGKILL of the driver, or a session that outlives the driver;
- §9 before the session: read, absent, or unreadable;
- §9 after: unchanged, changed, confirmed absent, unreadable, or bundle mode 000;
- what `_put_back_signoff` returns: `PUT_BACK`, `REASSEMBLE` or `UNRESTORED`;
- record writes: ok, failed for one in a batch, or interrupted part-way through a batch;
- a leftover record: gate run, Do, or an earlier sign-off;
- batch shape: one bundle, a chunk, several chunks, or a bundle plus a link to it;
- other shells: `pdca status`, `pdca run`, `pdca flow`, `pdca signoff`, used during the session and after the driver died.

Most cells are covered, either by a named leg (a)–(g) or by an entry under **Cases**. The brief
states one fail-closed rule for everything else: "the bundle is held, and the line names the
record". That rule settles every unlisted shape of the record itself: unreadable, older format,
or a leftover record that *does* hold. Three cells are still unsaid, and the default rule does
not settle them. Two are about *leaving* the hold, which the default rule does not touch. One is
about who counts as "a process that is not the driver".

- NEEDS-HUMAN — **How a hold left by a dead driver is cleared, including a `pdca signoff` typed after the driver died, is unsaid.** Legs (a), (b) and (d) only say the bundle reads `HELD` and a line names `SUMMARY.md`. The default rule says only that the line "names the record". The brief never says what the human does next, or what each way out leads to:
  - **Restore §9 by hand.** The record is compared with "exactly what `flow._put_back_signoff` goes by". Can a hand-restored §9 ever compare clean? If it does, does a read-only command like `pdca status` remove the record, or only read "not held"?
  - **Move `SUMMARY.md` aside.** By the brief's own "confirmed absent → not held" cell this releases the hold. But a `signoff-decision` the dead session left is then applied to the reassembled summary. Today's REASSEMBLE line warns about exactly that (`template/src/pdca_harness/flow.py:225-229`); the brief's line does not.
  - **Delete the record.** The forged `- Outcome: accepted` then reads `COMPLETE` again, which is the very defect.
  - **`pdca signoff <id> --accept/--iterate-*/--discontinue` from another shell after the driver died.** `cli._signoff` checks neither state nor hold (`template/src/pdca_harness/cli.py:1604-1631`; it goes straight to `signoff.record`). The brief covers this command only "while the session is open → undone, as today". After the kill, it could write a real outcome over a forged one, refuse, or clear the record. "Commands other than `flow`'s sign-off" is listed as out of scope, which leaves open whether this cell is meant to be today's behaviour.

  The remedy text in the hold line and its effect on the record should be named, or the cell explicitly given to 1294 or #1289.
- NEEDS-HUMAN — **A sign-off session that outlives the SIGKILLed driver is unsaid.** The interactive sign-off leaf is spawned *without* a new session (`template/src/pdca_harness/progress.py:334-350`: "The interactive leaves … are NOT sessionized"; `leaves.run_signoff` → `_invoke`, `template/src/pdca_harness/leaves.py:7873`). So a SIGKILL sent to the driver's pid only leaves the session process running and still able to write §9. Leg (f) covers "a session open in a live run". Leg (c) says a killed session whose §9 is untouched "is not held". Nothing covers a later process that judges the record *while the orphaned session still runs*. That process finds §9 clean, reads "not held" (or removes the record), and the orphan then writes `accepted`. The invariant says §9 is not evidence "in this run or any later one, until that comparison is made and clean". This contradicts it unless the brief says one of three things:
  - the hold lasts as long as the session's process could still write;
  - this is #1289's "write after the last comparison" (that wording reads as the *driver's* last comparison);
  - the test's kill takes the whole process group.

  The test's "driver a child process that is really killed" has the same open choice. Whether the `sh` session dies with the driver decides whether legs (a)–(c) are deterministic.
- NEEDS-HUMAN — **The record's own states can only be checked against a module that does not exist on the target yet, so their coverage rests on the default rule alone.** `dependency-state.json` gives 1294 as `PLANNED`. The target has no `unfinished.py` in `template/src/pdca_harness/`, no `template/tests/test_unfinished_gate_run.py` (the fixture the brief says to import), and no ADR-0026. The brief also reads its lines at `4ce2f8c` (with #1129), while the target is `02a45db`. Only one leftover-record cell is listed: a record "that holds nothing" (gate run or Do). These cells fall to the default rule: a leftover record that still holds, an earlier sign-off record from another killed run, a record that cannot be read, a lock held by a dead pid. That is fine as long as Do does not need a policy per cell. The human should confirm that "held, line names the record" is really what is wanted when a *gate-run* record that holds meets a sign-off. The alternative is "no session is opened". The brief's single-flow path reaches the session only through `driver.run_issue(...) == AWAITING_SIGNOFF` (`template/src/pdca_harness/flow.py:1033`), and the batch path only through `queue.awaiting_signoff` (`:4390`). Whether either can see such a bundle depends on how 1294 wires `state.state` (`template/src/pdca_harness/state.py:513-521`, which today consults only the in-process `hold.held`).

Otherwise every cell I enumerated is covered or falls to the stated fail-closed rule:
- before/after §9 states;
- `PUT_BACK`, `REASSEMBLE` and `UNRESTORED`;
- a batch record that fails to write, and an interrupted batch write;
- `pdca flow 7 9`;
- the stub leaf;
- ^C and SIGTERM, which run or skip the `finally` like a raise or a kill;
- a kill between put-back and record removal, which leaves §9 clean, absent, or partly written and therefore held.

<!-- pdca:leaf-complete -->
