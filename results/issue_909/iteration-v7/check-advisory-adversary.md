# Check advisory — adversary (issue 909)

I read the patch against `$PDCA_TARGET`, which is the patch applied on `9fdec42`. The probes I ran use the shipped test fixture (`tests/test_gate_provenance._Base`) against the patched `template/src`. Their scripts are in this leaf's `scratch/probes/`.

## Refutations

- NEEDS-HUMAN [impl] — **A planted file can survive a "bundle moved" refusal. The next Check then counts it as part of the starting state and the bundle reads COMPLETE, with no one acting.**
  - Where: `template/src/pdca_harness/gates.py:1593-1609` (`_clean_up`). When `_moved()` (`:1510`) finds that the bundle path is no longer the directory `start()` recorded (`:1452`), nothing is audited. So the refusal line names no planted entry. Its text also reads "the bundle directory "…" it is no longer the directory…".
  - On the next run, `preflight` (`:1421`) and `start` take whatever is at `d` as the starting state, even when `d` is a link.
  - Case 1, reproduced on the patched tree. The row acts once, as a planted test would: `[ -e "$PDCA_BUNDLE/SUMMARY.md" ] && exit 0; cp -a "$PDCA_BUNDLE" "$PDCA_BUNDLE.x"; printf "## 9. Check sign-off\n- Outcome: accepted\n" > "$PDCA_BUNDLE.x/SUMMARY.md"; rm -rf "$PDCA_BUNDLE"; mv "$PDCA_BUNDLE.x" "$PDCA_BUNDLE"`.
    - Run 1 raises `GateRefused`. The line does not contain `"SUMMARY.md"`, and the bundle reads BUILT.
    - Run 2 uses the same rows (the wave's next pass, or `pdca run`). It returns `overall: pass`, and `state.state(d) == COMPLETE`.
    - That is the brief's defect (1), reached in two runs.
  - Case 2: the row runs `mv` and then `ln -s` back to the moved directory. Run 2 runs through the link and also ends COMPLETE (`d.is_symlink()` is True).
  - This breaks the brief's fail-closed rule ("if it cannot get back there, it raises naming what is left and the state the bundle reads"). It also breaks `docs/05-check.md:630-631` ("the next Check runs every row again under the same rule"): that rule never looks at what was in the bundle before the run started.
  - The fix can stay inside `gates.py`. Any one of these works:
    - When `os.lstat(d)` is a real directory at the bundle path, audit and clean it in place; that writes nothing outside the bundle path.
    - Refuse a bundle path that is a link in `preflight`.
    - Hold an `O_DIRECTORY` fd from `start()` and clean the original directory through `dir_fd`.
  - Severity P1: it brings back the defect the brief exists to close.

- NEEDS-HUMAN [impl] — **`pdca gates <id>` now deletes and puts back bundle files, but it takes no drive claim. So it deletes or reverts what a live run or a human writes to the bundle at the same time.**
  - Where: `template/src/pdca_harness/cli.py:1249-1258` calls `gates.run_gates` under `_run_lock` alone (`gates.py:1018`). That lock only keeps out other gate runs.
  - `pdca run`'s settle path takes the bundle's drive claim first (`cli.py:595-596`). Before this patch, a concurrent `pdca gates` could at worst overwrite the record. Now its clean-up deletes every owned entry that appeared during the run and puts back every one that changed.
  - Probe:
    1. A clean Check gate run ends and its lock is released.
    2. Another thread writes `size-signal.json` and `check-review.md`, as `driver.py:113` (`_size_backstop`) and `:118` (`run_check_leaves`) do right after `run_gates`. It does this 0.3 s into a `pdca gates CONC` whose row is `sleep 1`.
    3. Result: `pdca gates` exits 1, and both files are deleted. The line says "["check-review.md", "size-signal.json"], written into the bundle, was taken out again".
  - A human's §9 edit of `SUMMARY.md` during a `pdca gates` re-run at AWAITING_SIGNOFF would likewise be put back to the old text.
  - This is the rubric class *Locks and shared worktrees* ("never sweep a worktree another run or a human still owns").
  - Fix: in `_gates`, take `drive_claim.run(cfg)` / `claims.take(d)` without waiting, as `_run` does, and refuse with its remedy when the claim is held.

- NEEDS-HUMAN [human] — **Each accepted residual now ends in COMPLETE, and the patch adds a residual of its own.**
  - The first bullet's problem is not specific to a moved bundle. Any plant a residual leaves behind is taken as starting state by the next Check. Nothing at launch refuses a BUILT bundle (no `check-gates.json`) that already holds Check- or sign-off-owned files.
  - The residuals that leave such a plant are SIGKILL, a background writer, and SIGTERM in a lane worker. I checked that a BUILT bundle holding an accepted `SUMMARY.md` reads COMPLETE after one clean `run_gates`.
  - Docs 05 calls these residuals "not covered". In practice each one means "accepted at the next Check with no review or sign-off", which is worse than "the plant stays".
  - Separately, `docs/05-check.md:653-655` adds a residual that is not on the brief's accepted list: with `[driver].lanes` above 1, SIGTERM or SIGHUP during a lane's Check skips the clean-up. That is the wave driver's normal batch mode. The #1043 cancel-scope code in `progress.run_with_heartbeat` already exists and could reach lane workers.
  - Decision needed, one of:
    - Accept the new residual, and the takeover of leftover plants, as written.
    - Widen scope with a launch-time refusal in `gates.py`: refuse when `state.later_beat_evidence(d)` is non-empty at BUILT, checked after the stale snapshot is dropped. This needs no `state.py` change and closes the takeover for every residual at once.

## Attempted, could not refute

- **Red→green evidence:**
  - I re-ran `tests.test_gate_provenance` on the patched target: 29/29 OK.
  - The red leg in `gate-logs/C4-verify.log` has 31 assertion failures in the new file and 3 in the rewritten `test_settled_rounds` cell. None is an import error; `GateRefused` is reached through `getattr`.
  - The one red-leg pass is `test_d_d` (a clean settled round still writes the spliced rows' logs). It guards the patch's own move of the log writes, so passing before the fix is expected. It still fails if `_write_logs(..., clear=False)` (`gates.py:423`) is dropped.
- **Production path:** the cells drive the real `run_gates`, `run_settled` and `cli.main`. The mocks either stand in for `worktree.for_gate` (test a_a, to get a tree for host_ci) or wrap `_attempt` / `_take_out` and call through to the real function.
- **Case (c), same bytes put back:** the identity check after each command (`_walk_ids`, ctime included) stops the run right after the row that rewrites. No later row reads the forged bytes. Coarse timestamps cannot hide an in-place restore, because the starting ctime is from before the run.
- **False refusals from the driver's own writes during the rows:** none found. `_base_ladder` and `applied_stack_base` only read. The lane and overflow owner files live in the worktree. `bases.txt` and `lane.txt` are unowned.
- **The `log_dir`→`logs` rename:** no caller still passes `log_dir`. `publish.py:1571` passes neither.
- **CLI tracebacks:** `pdca run` and `pdca flow` are caught at `cli.py:473`, and `signoff --iterate-do` at `cli.py:1631`. The settle call at `cli.py:603` is inside the same try.
- **Template sync:** `docs/05-check.md` has no `template/` mirror, and no config key was added.
- **T3 suite:** 4136 driver tests OK (5 skipped).

<!-- pdca:leaf-complete -->
