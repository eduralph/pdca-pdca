# Adversarial review — issue 1127 (flow-hold-publish-of-do-named-sibling)

Re-ran the evidence on the patched tree at `$PDCA_TARGET`: the new module passes 40/40, and `gate-logs/C4-verify.log` shows 36 FAIL + 3 ERROR on the reverted tree, with only the (g) control green. Every repro below reuses the patch's own `_Run` fixture, imported from a scratch script. Nothing in the target was edited.

- NEEDS-HUMAN [impl] — **Fail-open in the root case under `lanes > 1`: a forged COMPLETE bundle is drafted and published.** `template/src/pdca_harness/hold.py:131` (`if self._everyone and key not in self._everyone`) exempts **every** Do that named the root. The rule should exempt only the one Do. Once two Dos name the root, each frees the other, though each is named by the other's root naming (brief: "every bundle under the root except A is treated as named"; Cases: "Another lane's own legitimate write is named by #1038 too ... that bundle is held as well").
  - Concrete case, reproduced deterministically 3/3: `lanes = 2`, with `issue_1` and `issue_2` unconfined in one wave. `issue_1`'s builder waits for `issue_2`'s builder to start, then swaps the root for a link (the `_swap` shape from cell d). `issue_2`'s Do names the root first, and the run prints `flow: issue_1 held — not checked`. `issue_1` then plants `_forge(issue_2)` and its Do also names the root.
  - Result: `holds == {}`, `results == {'2': 'COMPLETE', '1': 'PLANNED'}`, and `publish_calls == ['issue_2']`, `draft_calls == ['issue_2', 'issue_2']`. That is the ADR-0017 sev:critical outcome the brief exists to stop. The hold line printed for `issue_1` is also contradicted by `holds`.
  - A variant where `issue_1` plants before `issue_2`'s Do cleanup started a **new Do beat of `issue_2`** after the naming, which breaks "No beat of B starts after the naming".
  - The docs amendment (`docs/04-do.md`, "holds every bundle under it but the Do's own") is false in this case.
  - Fix: hold `key` whenever some *other* Do named the root (`self._everyone - {key}`). A root naming that arrives after `_said_root` (`hold.py:241-244`) must also print lines for, and prune, the bundles it newly holds. Add a `lanes = 2` root cell; no current cell runs the root case with two lanes.
- NEEDS-HUMAN [impl] — **(Z) passes in 25 of 40 cells only because of an exemption the brief does not grant, plus byte-identical re-plants. The run relaunches A's forging builder after the naming, and it writes into B again.**
  - The brief's (Z) exempts only #1038's walk frames. The test also exempts the faked builder's frames (`template/tests/test_flow_forged_sibling_publish.py:122`, `:228`, `:548`). Its own comment admits the relaunch: `:616` "A's refused Do runs again".
  - Concrete case: cell (a) with A planting `patch=f"--- forged {n}"` (different bytes per launch). The builder runs for `issue_1` twice, and B's `patch.diff` reads `--- forged 2` at return. That breaks the brief's tree-unchanged assertion, which exists to "catch a write by a child process".
  - With the exemption narrowed to the walk frames, 25/40 cells fail (Z). Every recorded event is `open <- write_text <- _forge <- … <- __call__ <- _do_build_launch`: the relaunched builder. The run's own code reads nothing of B; that part holds.
  - Cause: `_drive_wave` takes `before` at `flow.py:4220`. The hold then prunes B out of `wave` in place, so the no-progress check at `flow.py:4280` compares lists of different lengths. That reads as progress, and pass 2 rebuilds A at `flow.py:4228`. Before the fix, B's forged state change triggered the same rerun.
  - Fix: stop re-driving a bundle in this run once its Do named a sibling or the root. Make the fixture plant different bytes on each launch, and drop the builder-frame exemption.
  - If the human decides relaunching A is acceptable, the brief's (Z) tree assertion has to be amended to say so. As written, the evidence is green for the wrong reason.
- NEEDS-HUMAN [human] — **The "by construction" review bar holds only in part.**
  - These are covered without a per-site check: the schedule (in-place pruning), `state.state` returning `HELD`, and `flow._isolate`.
  - Root scans and lineage walks are covered only per site: 6 `hold.unheld(...)` call sites in `leaves.py` and `publish.py`, and 3 `_child` sites in `flow.py`.
  - So a reader added later that globs `issue_*` and opens files before calling `state.state` is not held without its own check. One exists today: `handoff._brief_fingerprints` (`template/src/pdca_harness/handoff.py:305`) reads every `issue_*/brief.md` with neither `unheld` nor `state.state`. It is safe only because it runs just for a planner session with no registered bundles (`handoff.py:489`). That safety comes from reachability, not from construction.
  - `flow.py:1063` (`_running(d) and _advance_one(...)`, commented "#1127") is a hold-motivated check at a beat-sweep call site, which the brief's review bar names as a finding. It mirrors the serial sweep at `:1008`, and `_isolate` already makes it safe; it exists so cell (m1)'s `_advance_one` spy stays empty.
  - Sign-off should decide whether this partial form meets the structural demand.
- Tried and could not refute, at `lanes = 1`:
  - Lane context: lanes run under `contextvars.copy_context()` (`flow.py:1073`), and no other thread pool reaches `_after_builder`.
  - The names reach the run on every way a Do ends: `_after_builder` is the only caller of `_siblings_changed` (`leaves.py:7129`).
  - The exit code stays 1.
  - `results[B]` is the state read before the naming.
  - These read nothing of B: `queue.awaiting_signoff` (it checks `state.state` first), the end-of-run sweep (the drive set is pruned), and `integrate.rewritten_carried` (it iterates only the pruned `accepted`).
  - Size and suites: the `flow.py` delta is +51/−11, under v7's bar, and the T3 suite is green.
- Housekeeping, not a code finding: my first ad-hoc run left an ignored `template/src/pdca_harness/__pycache__/` in `$PDCA_TARGET`; later runs used `PYTHONDONTWRITEBYTECODE=1`.

<!-- pdca:leaf-complete -->
