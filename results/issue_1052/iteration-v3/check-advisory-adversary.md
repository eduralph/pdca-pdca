# Adversarial review: #1052 builder-gate-input-integrity (advisory)

**Verdict: partly refuted.** I could not break the core claim: every gated tree is base + `patch.diff` or the read refuses. Four concrete failing cases sit at the edges: the put-back after a refused launch, the refusal wording, and the reftable lane state. All line citations are against `$PDCA_TARGET` with the patch applied. Every probe ran in this sandbox (`scripts/`, `probe/`) on git 2.53.

**The evidence holds.** I re-ran the green leg here: `test_gate_input_integrity` ran 33 tests, OK. The red leg in `gate-logs/C4-verify.log` has 76 failures, all assertion failures; the test reaches new symbols through `getattr`, so none is an import error. Only the guards pass on red. The cells drive the real `driver.advance`, `worktree.for_gate`, `stage`, `for_publish` and `sweep.sweep`, so they test production, not a copy. Green guards keep a fix that always refuses from passing. (My first local run may have written ignored `__pycache__/` folders under `$PDCA_TARGET/template/`; `git status --ignored` lists them, but they may have been there before. Every later run had bytecode writing off.)

## Findings

- NEEDS-HUMAN [impl] — **A memory cap hides a builder command that cannot start, so the held lane is not put back.**
  - `leaves.py:799` and `progress.py:247` call `on_spawn` as soon as `Popen` starts `argv[0]`. With `[driver] leaf_memory_max` set, `_memory_cap_prefix` (`leaves.py:321`, argv at `:261`) makes `argv[0]` `systemd-run`.
  - Checked on this host: `systemd-run --user --scope --quiet --collect -- /nonexistent-builder-cmd` starts, prints "Failed to find executable …" and exits 1.
  - So a builder command that is not installed still counts as spawned (`leaves.py:4743`), and `_do_build_command` skips `_put_back_branch` (`:4609-4611`). A reused lane that held a branch is left detached at the base.
  - That contradicts `docs/04-do.md:343-344` ("a builder command that could not be started (not installed, not executable)") and the round-2 P2 ruling.
  - Fix: check the wrapped command (`shutil.which(leaf.argv[0], path=run_env PATH)`) before spawning and raise `FileNotFoundError`. Add a cell with the cap prefix patched to a wrapper, such as `["env", "--"]`. P3.

- NEEDS-HUMAN [impl] — **After a killed driver, the next refused launch puts the lane back on a branch the builder planted.**
  - `_lane_head_kept` runs only in the `finally` at `leaves.py:4763`. The harness installs no SIGTERM or SIGHUP handler, so a driver killed while the builder runs (terminal closed, `kill`, CI cancel) never runs it.
  - The next Do then reads the planted branch as the lane's held branch (`leaves.py:4604`), and a refusal before launch puts the lane back on it (`:4611`).
  - Reproduced through `driver.advance` with the test file's own `_Lane` harness:
    1. Do #1 reaches BUILT.
    2. `git symbolic-ref HEAD refs/heads/main` in the lane, which is what a killed driver leaves.
    3. Do #2 runs with `_new_output_dir` raising `OSError`.
    4. Result: 0 builder calls, lane HEAD `refs/heads/main`, and no stderr line names it.
  - `main` did not move. But the lane is now on the branch the main checkout has checked out, and a person's `git commit` there moves `main`. Round-2 ruling item 1 asked for exactly this to be ruled out: "no later sweep or put-back re-attaches the builder's planted branch".
  - Fix (persistence order): record the launch (lane and launch commit) before the spawn, for example in the `.owner` sidecar. Clear it only after `_lane_head_kept` has run. A lane with an unsettled launch record never yields a held branch: detach it and name it. P3.

- NEEDS-HUMAN [human] — **An untouched, correct base under a smudge filter that reads history is refused on every read, and the stated cause is wrong.**
  - `_not_as_checked_out` (`worktree.py:560`, `:584`, `:593`) re-runs the repository's filters with `GIT_OBJECT_DIRECTORY` set to the private store (`worktree.py:129`). The filter process inherits that setting.
  - Probe: `filter.kw.smudge` expands `$Rev$` from `git log -1 --format=%H`. This is the rcs-keywords or `git describe` version-stamp pattern. The base commits `$Rev$` in clean form, and the lane is made by `worktree add` and left untouched.
  - `_not_base` then returns: "'m.c' is a file a checkout filter rewrites … Either the store holds other content under its id, or the base commits it in a form the filter does not give back unchanged … commit it on the base as `git add --renormalize` writes it".
  - Neither cause holds, and renormalizing changes nothing. So `ensure` makes no worktree and every Do refuses, the gate read raises, and `pdca try` and the host-CI tree have nothing to run.
  - This needs a human call on whether such filters are supported. Letting the filter see the shared store is not a one-line fix: git looks in packs before loose objects, so a swapped blob in a builder-written pack would be found first.
  - Whatever the call, the refusal should name this third cause; the P4 ruling says "the refusal must name the real cause" (`worktree.py:458`, `docs/04-do.md:533-541`).
  - The "an LFS pointer" claim at `docs/04-do.md:522` has no test cell either, and git-lfs is not installed on this host, so I could not check it.

- NEEDS-HUMAN [impl] — **In a reftable repository every planted in-progress ref survives, and plumbing can remove them.**
  - `_checkout` removes the names in `_LANE_STATE` only as files (`worktree.py:303`, `:391`). Under `--ref-format=reftable` they are refs in the lane's `reftable/`.
  - Probe: plant `ORIG_HEAD`, `MERGE_AUTOSTASH`, `CHERRY_PICK_HEAD`, `REBASE_HEAD` and `BISECT_HEAD` as symbolic refs to `victim`. The production `_reset` returns True and `_not_base` returns `''`, yet all five still name `victim`.
  - A person's `git reset --hard` in the lane then moved `victim` (4c55f50d4c67 → 6216f6e4a2a4). With the files backend, the same probe shows `ORIG_HEAD` removed and `victim` unmoved.
  - `docs/04-do.md:579-583` names only `ORIG_HEAD` and HEAD's log as this residual. `:501-503` says nothing is left for porcelain recovery to act on, which is false here.
  - Fix: run `git update-ref --no-deref -d <name>` for each such ref. I checked it removes the symbolic ref and leaves `victim` alone, and it works on both backends. Add a reftable cell. P3; per the rubric a follow-up issue number may settle it. The driver's own git is not exposed: it uses plumbing and detaches first.

## Refutation attempts that failed

- **Object swaps.** A file passes only if its bytes hash to its id, or if its cleaned content hashes to its id and checking that out again from a private store gives back its bytes. A swapped `.gitattributes` is caught as itself. A poisoned commit-graph or replace ref makes the index differ from the hashed stored trees, so the read fails closed. A binary hunk applied with an empty store uses its own data and is checked against its id (`worktree.py:425`).
- **Links and locks in the lane git dir.** A hard link at `HEAD` or `index` is broken by git's lockfile rename or by the unlink, so nothing is written through it. A planted `index.lock` or `HEAD.lock` fails closed. A planted `config.worktree` is #1029's documented residual, and #1029 puts it back within Do.
- **Stale files.** A builder that leaves HEAD detached at a commit lacking `gen.out` keeps the file via `_head_paths` (`worktree.py:333`). That gives it nothing beyond writing an ignored file directly, which Do's `-ffdq` keeps by design (`docs/04-do.md:590-592`).
- **T3.** The only failure is the brief's out-of-scope publisher PATH red (`gate-logs/T3-suite.log:1466`). It is on the plain `subprocess.run` spawn path, which this diff leaves unchanged when no `on_spawn` is passed.
<!-- pdca:leaf-complete -->
