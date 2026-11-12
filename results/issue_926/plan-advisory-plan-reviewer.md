Bash was unavailable in this run (sandbox failed to start: `apply-seccomp: write /proc/self/setgroups … Permission denied`); review done with Read/Grep/Glob only.

# Plan review — no-pr-hold (advisory)

Target checked: `$PDCA_TARGET` = main without #865 (no `PATCH_DIGEST` / `patch_digest` anywhere in `template/src/pdca_harness/`). The brief allows for this ("re-take them" on main + #865 + #782). Its main/43b112c citations hold, with the exceptions noted below.

- NEEDS-HUMAN — **I could not check the problem statement against the tracker thread.** The bundle has no `notes.json` and no `sources/` directory. The cwd holds only `brief.md`, `dependency-state.json` and `.claude/`. So I could not confirm the brief's rulings R1/R3/R4, the two "Supersedes" overrides of #843's issue body, or "Rulings, 2026-11-11 in `results/issue_843/split-proposal.md`" against any thread text. Before sign-off, a human should confirm that #843 / this child's issue body actually record R1 and R4. The brief uses them to override the parent's explicit out-of-scope line ("any change to `"stack"` or `"merge"` behaviour").

- NEEDS-HUMAN — **The off-target rule will falsely hold legacy `Stacks on` bundles on every re-run.** Rule (ii) holds a record that "names a repo/base other than the brief's current target", and Cases lists only `new-pr` and `mode "stacked"` shapes. But `publish.py:282` sets `pr_base = stack_branch if (stack_branch and own_repo and not wave_stacked) else base`, and `publish.py:438-439` writes `"mode": "stacked-pr"` with `"base": pr_base`. So an own-repo bundle with a hand-declared `Stacks on:` and no recorded stack-base (`publish.py:278-280`, "keeps the parent branch as the `--base`") records the parent's branch as its base, not the brief's target. That correctly published PR then fails the shape test, and every `pdca flow <id>` would exit 3 "no-pr" for it, which is a false hold. The brief needs a `"stacked-pr"` row in Cases with its accepted base, and a guard leg for it.

- NEEDS-HUMAN — **Leg (h) says "exits 3", but on main a non-final wave can't reach exit 3, and a final-wave bundle never reaches `_merge_one`.** `merge.merge_wave` runs only when `k < len(wave_list) - 1` (`flow.py:3470-3477`). When it fails, the loop `break`s and later waves stay PLANNED, so `_results_rc` returns **1** (`cli.py:742-743`: any non-OK state → 1, which wins over 3). That makes the brief's reasoning "`_merge_one` already stops the wave on the empty `pr_url` (`merge.py:787`), only the exit code is new" wrong in both cases:
  - If the failed bundle is in a non-final wave, the run already exits non-zero (1), so leg (h) is not RED as claimed and the expected 3 is wrong.
  - If it is in the final or only wave, `_merge_one` is never called. The new end-of-run check does all the work.

  Leg (h) should name the wave position and the expected rc for each position.

- NEEDS-HUMAN — **Leg (c)'s re-run half contradicts the invariant the brief says it restores.** The invariant reads: "A run's exit status never reports success while an accepted bundle's accepted patch is on no PR". Leg (c) then requires that on a re-run "the same no-digest record is trusted, the run exits 0". That is the run-1 bundle that accepted a rebuild, never pushed it, and still has an old `pr_url`, which is exactly the "old PR still holds rejected work" case in the Defect line. So the hold from run 1 silently clears on run 2. Either narrow the invariant, e.g. to "…unless the record predates digests, said once on stderr", or let a human re-adjudicate R1. As written, a reviewer can show the invariant failing using leg (c) itself.

- NEEDS-HUMAN — **Leg (b) doesn't isolate the digest path on the first run.** An iterated bundle whose rebuild "is never published (its texts fail)" is not added to `pushed` (`flow.py:3451-3461`; `_publish_bundle` is never called). The R1 branch (i) therefore holds it whatever its digest. On the first run, (b) shows nothing that (c) doesn't already show. Only the re-run/terminal-filter path exercises "digest differs". Leg (b), and its `Onto branch` variant, should be asserted on the re-run so the digest comparison is what turns it red→green.

- NEEDS-HUMAN — **Leg (f) hides a `merged.py` behaviour change.** Leg (f) asserts "a test pins that `merged.merged_into` (`merged.py:84`) now digest-checks such a record". The Scope list names no `merged.py` edit. On main, `merged_into` has no digest logic (`merged.py:103-127`), and for a targeted dependent it already rejects every `"stacked"` record via `counts_into` (`merged.py:136`). Two readings:
  - #865 adds a digest check to `merged_into` that a `"stacked"` record now reaches. Then this is a test only, and the brief should say it depends on #865's code.
  - Do must edit `merged_into`. That changes prerequisite gating (`flow._runnable`, `_merge_prereqs`), a second logical change outside the declared scope.

  The brief should say which one it means.

- NEEDS-HUMAN — **The docstring citation names the wrong function.** Scope says the hold kinds are "documented in `flow_ids`'s docstring, `flow.py:3150-3162`". Those lines are in `_drive_and_act` (`def` at `flow.py:3092`; `holds` documented at `:3154-3168`), not `flow_ids` (`flow.py:3763`). Do could document the new kind in the wrong place. The re-run hold is also raised in `flow_ids`'s terminal filter (`:3851-3856`), which today puts the id only in `skipped` and never touches `holds`. The brief should say that this path must write into the caller's `holds` too, or (a)'s re-run exit 3 has no route to `_results_rc`.

- NEEDS-HUMAN — **The dependencies resolve.** `dependency-state.json` lists 865 and 782 as existing and COMPLETE. The target `eduralph/pdca-harness @ main` is consistent with the `template/src/pdca_harness/` tree. Most file:line citations match main: `publish.py:175-188, 424-432, 437-451, 472, 563-571`; `flow.py:659, 2086, 2399, 3458-3461, 3478-3493, 3567-3570, 3851-3855`; `cli.py:707`; `merged.py:84, 130`; `merge.py:787`. This is not a fault, just a record that the target/prereq leg was checked and holds.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
