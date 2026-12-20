# Adversarial review: issue 909 (gate run writes only driver-captured evidence)

Lens: try to refute the red→green proof, find an input that breaks the fix, and find claims the reviewer may have accepted without checking. All `path:line` refer to `$PDCA_TARGET` with the patch applied. Probes ran against a copy under this sandbox's `scratch/`.

## Findings

- NEEDS-HUMAN [impl] — **A Python-level interrupt during the post-row clean-up leaves the plant in place, and the bundle reads COMPLETE.**
  - **Where:** `gates.py:1202` calls `_after_rows` on the normal exit path with no guard. `gates.py:1199-1200` wraps the clean-up after a row interrupt in `contextlib.suppress(Exception)`, which does not catch a second `KeyboardInterrupt`. `_put_back` defers a `BaseException`, but `_audit` (`gates.py:1232`) and `do_safety._scrub_planted` (`gates.py:1238`) do not.
  - **Case 1 (reproduced on the scratch copy):** a row plants `ACCEPTED` into `SUMMARY.md` and `{"overall":"pass","rows":[]}` into `check-gates.json`, then `KeyboardInterrupt` lands inside `_audit`. Result: `run_gates` raises `KeyboardInterrupt`, no refusal line is printed, and `state.state(d) == COMPLETE`.
  - **Case 2 (double ^C):** the first ^C lands while the row runs and the second during the clean-up. Same result: COMPLETE, no line.
  - **Why it matters:** the brief's Accepted residuals allow this gap only for `SIGKILL`: "a Python-level interrupt does NOT count: the clean-up runs and the interrupt is re-raised". The new docs bullet in `docs/05-check.md` ("a Python-level interrupt runs the clean-up, then goes on") makes the same claim. The window is small (about 40 ms of hashing over 80 MiB of `iteration-v*` archives in my measurement), but the outcome is the brief's defect (1).
  - **Fix:** defer the interrupt across audit, scrub and put-back, then re-raise it. Add a test cell that patches `gates._audit` or `do_safety._scrub_planted` to raise `KeyboardInterrupt` and asserts BUILT plus one line.

- NEEDS-HUMAN [human] — **Locks: a refused run now deletes entries, but on some configurations no lock covers that.**
  - **Mechanism:** `_after_rows` takes out and puts back bundle entries (`gates.py:1238-1239`). The only thing that keeps two gate runs on one bundle apart is the lane lock. `worktree.for_gate` returns before taking that lock when `[driver].worktree` is off or the target is not a git checkout (`worktree.py:1559-1563`). `pdca gates <id>` takes no drive claim (`cli.py:1249-1255`).
  - **Case:** with the worktree off, `pdca flow` runs Check on bundle X (run A) while a human runs `pdca gates X` (run B). A's rows finish first and its audit is clean. A writes `gate-logs/` and `check-gates.json` (`gates.py:747`, then `_finalize`), and `driver.advance` moves on to the reviewer. B's audit then counts A's `check-gates.json`, `check-gates.md` and `gate-logs` as planted, and `_scrub_planted` deletes them while A's reviewer is running.
  - **Before vs after:** before this patch, B overwrote A's record; now B deletes it. The race itself was already there; the deletion is new in this diff. This touches the rubric's "Locks and shared worktrees" class (don't sweep what another run still owns).
  - **Decision needed (scope):** should `pdca gates <id>` take the bundle's drive claim, or should this be filed as a follow-up?

- P3, not a blocker (follow-up issue suggested): **a row that shuts the parent directory of the brief's nested test path leaves the bundle stuck until a human fixes it.**
  - **Case (reproduced):** a row runs `chmod 000 "$PDCA_BUNDLE/template/tests"`. The test path is classed `unseen` (`gates.py:1090-1091`) and is never opened, because `gates.py:1236` opens only planted entries and changed held ones. The run is correctly refused with "Do NOT trust". The next Check then refuses at `_launch` ("cannot read …"), and it keeps refusing until someone runs `chmod` by hand.
  - **Not an evidence hole:** it fails closed. But the driver owns that directory, and `_open_dirs` could open the parents of an unseen nested Do path just as it does for a changed one.

- P3, wording nit: in a narrow race (an entry turns unreadable after `_launch`'s own check), `_take_hold` raises `DoRefused`. Its line is printed as `leaves: … — Do refused: … neither the gate run nor the builder was started` (`do_safety.py:110`, `:651-655`). `gates.py:1017` then re-wraps it as `GateRefused`. So the one line names Do, not the gate run, and does not start with `gates: <id> — gate run refused:`.

## Refutation attempts that failed (the fix held)

- **Red→green evidence:**
  - In `gate-logs/C4-verify.log`, the red leg fails 3 cells in `test_settled_rounds.py` and 48 subtest cells in `test_gate_provenance.py`. They fail on real assertions (`None is not an instance of GateRefusedMissing`, `Lists differ: [...T3-pass.log] != ['stale.log']`, `0 == 0` exit code), not on an import error.
  - `GateRefused` is reached through `getattr` (`test_gate_provenance.py:46`).
  - The tests drive the production paths `gates.run_gates`, `gates.run_settled` and `cli._gates` with real shell rows. They are not a copy of the code.
  - I re-ran both suites on the patched tree: 47 tests, OK.
- **The `test_settled_rounds.py` rewrite** (`:917-962`) replaces the old "attests no one patch" expectations. The brief's Supersedes ruling authorises that, and the new cell still asserts a single refusal line and that `patch.diff` was put back.
- **Probes that were all refused and restored, or correctly left clean:**
  - A dangling symlink, or a symlink to an accepted file outside the bundle, placed at `SUMMARY.md`.
  - `patch.diff` swapped for a FIFO, or for a non-empty read-only directory.
  - `touch brief.md`: refused, as designed. This means a gate that only touches an input's mtime is refused.
  - `check-settle.inprogress` planted by one row and removed by the next: named "gone again".
  - The marker deleted over a round awaiting sign-off: put back.
  - The test path's parent swapped for a symlink to a forged tree: named as lost, and the run refused.
  - Read-only `cat` and `ls -R`, and unowned writes under `template/tests/`: clean runs.
- **False refusals on a clean run (the brief's criterion (a)):** I ran the target's whole driver suite (4127 tests) with `PDCA_BUNDLE` pointing at a decoy bundle. No owned entry was touched, so this repo's own T3 row will not be refused under the patch.
- **Settle path:** `driver.settle` returns False when `run_settled` returns None (`driver.py:253`). `flow` then marks the bundle `settle_failed`, so a refused settled round is not offered for sign-off and is not retried in that run.
- **Housekeeping:** my first test run was inside `$PDCA_TARGET`, so it may have written gitignored `__pycache__/` bytecode there. `git status` shows only ignored `!!` entries; no tracked file changed.

<!-- pdca:leaf-complete -->
