# Advisory code review — issue_1294 (unfinished gate run holds the bundle)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Lines are cited on the patched tree at `$PDCA_TARGET`. Every gate passed (C4 red→green, T3 suite, host CI docs). I read the new module `unfinished.py` in full, its two `_Watch` call sites (`run_gates`, `run_settled`), the new `before_write`/`may_write` call sites in `driver`, `signoff`, `autoiterate`, `flow` and `cli`, and the list of tests.

**Overall:** I found no P1 or P2 correctness defect. The things the brief calls out are handled:
- Only `FileNotFoundError` counts as absent (`unfinished.py:114-120`, `:163-168`). `lexists` is gone.
- Every name is listed; nothing caps the list (`unfinished.py:653-662`).
- The new record replaces the leftover in one step, after the leftover is judged under the lock (`unfinished.py:509-519`).
- If only some of a window's records are written, they are all undone (`unfinished.py:522-532`).
- A record that a row deleted or rewrote is written again (`unfinished.py:480-496`).
- The lock handle is not inherited by rows: Python's default is non-inheritable fds.

I checked the new `Unsettled` raise in `signoff.record`, which is shared with the out-of-scope `cleanup._discontinue` (`cleanup.py:166`). It is caught by the row isolation at `cleanup.py:668`, so it is not an uncaught traceback.

## Findings

- NEEDS-HUMAN [impl] — **A `TypeError` from anywhere in the judgment makes the bundle read as not held** (`template/src/pdca_harness/unfinished.py:418-419`). `found()` catches `TypeError` → `None` ("no path, so no bundle") around the whole loop: `_left`, `_records`, `_judge`, `_live`/`_try_lock`. The only `TypeError` that branch exists for is `_split(d)` on a non-path `d` (`:413`). A `TypeError` raised by any helper is silently read as "not held" for every reader (`hold.held` at `hold.py:542`, so `state.state` at `state.py:522`). That breaks the rubric's "a state check fails closed" and the module's own rule that what cannot be told is held (`unfinished.py:44-46`). Fix: catch `TypeError` only around the `_split(d)` call, and let everything else fall through to the `Held(where, [], …)` branch at `:420-421`. P3.

- NEEDS-HUMAN [impl] — **One refusal stops `--from-briefs` halfway through seeding** (`template/src/pdca_harness/cli.py:684-685`). `may_write` → `return 1` runs inside the seeding loop. Ids before it are already seeded (`d.mkdir` + brief copy, `:686-687`) and ids after it are not. The rest of the loop skips a bad id with `continue` (`:682-683`). This is the rubric's "partial state on failure" class: check every id first (`unfinished.stop_line` changes nothing) and only then make bundles, or skip the one id as the loop does for a missing brief. Re-running is safe because existing bundles are skipped at `:678-679`, so this is P3.

- **Efficiency: every state read now lists a directory that only grows** (`template/src/pdca_harness/unfinished.py:238-243`). `found()` now runs on every `state.state` call, through `hold.held` (`hold.py:542`). In `pdca status` and the flow pass loops that is many calls per bundle. Once any gate has run under a root, `_left` calls `os.listdir(<root>/.unfinished-beats)` on each call, but only to check that the directory exists. That directory gains a `.lock` per bundle ever gated and is never cleaned (`unfinished.py:42`, "the lock file is never deleted"), so each state read gets slower as the instance ages. On top of that, `_records` does three `realpath(strict=True)` calls and opens the record. If the "unreadable directory is held" rule needs to be kept, a cheaper `os.stat` plus an `os.access(R_OK)` check does the same job without listing. Advisory, not blocking.

- **Efficiency: the record is rewritten with an fsync even when nothing changes** (`template/src/pdca_harness/unfinished.py:399-405`). `_leave_out` always rewrites and fsyncs the record, even when `names` are already in `left_out`. `flow._drive_and_act` calls it for every runnable bundle with a leftover record on every wave (`flow.py:5038-5039`), so the same bytes get written again each wave. Return early when `set(names) <= set(rec["left_out"])`. Advisory.

- **Simplification: the gate-run intake judges the record twice** (`template/src/pdca_harness/gates.py:243` and `:247`). `stop_line(d)` runs at `:243`, and then `settle(d, only=…)` runs `stop_line(d)` again first thing (`unfinished.py:601`). The first call is there on purpose, so the refusal comes before `_refuse_leftovers`; the cost is one extra judgment per gate run. Leave it, or add a comment that the repeat is deliberate. No action needed.

Nothing else on either lens. I found no reuse miss: `unfinished.py` builds on `worktree._small_file`, `worktree._lock_file`, `drive_claim._contended` and `do_safety._fingerprint` rather than copying them.

<!-- pdca:leaf-complete -->
