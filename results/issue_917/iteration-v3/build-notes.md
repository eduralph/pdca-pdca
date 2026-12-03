# Build notes — issue 917 (reviewer-sandbox-posture-visible), iteration 3

Built in `$PDCA_WORKTREE` (`pdca-harness.pdca-wt-l0`) on the folded base
`0eb56756d522105695103d92358d179c962acea1`, which holds #934, #935, #936 and #950. Every
`path:line` below is in the patched tree. `patch.diff` is `git diff` of the tracked files, 13
in all. Untracked scratch is left out.

## What this iteration changes, and why

**The carry-forward (iteration 2, C5):** "Preserve the posture decision for the run that
produced the review." The reviewer showed three failures:

- After a record-write failure, the operator changed `pdca.toml` and the Check resumed at
  CHECKED. That erased two §6 items for real command-mode reviews.
- The reverse change raised two false items for real stub reviews.
- Stubs raised two items when stale directories occupied the record paths.

**Root cause.** Iteration 2's `assemble._posture_leaves(d, cfg)` decided which leaves owed a
posture record from *live* config (`cfg.reviewer.mode`, the configured advisories), plus any
record that existed. Live config is not the config of the run that wrote the reviews. A Check
resumed at CHECKED (`driver.py:116-130` → `_resume_interrupted_check`, `driver.py:147-184`)
keeps every review that exists and re-runs only missing ones (`driver.py:178-184`). So the
question "stub, or a command run whose record is lost?" was decided again at assembly, from a
value that may have changed since. Brief (d) says "It reads the record, never live config".
Iteration 2 kept that rule for the record's *content*, but not for whether a record is owed.

**The fix: persist the decision in the bundle when it is made.** Each spawn writes a marker.

- **Written first.** `leaves._mark_spawn` (`leaves.py:5121-5131`) writes `check-review.spawn`
  or `check-advisory-<id>.spawn`. It is the first step of `_confine_and_seed`
  (`leaves.py:5196-5197`), before the leaf is judged (`_check_leaf_confinement`), seeded,
  recorded or launched. The write is one step: `_put_posture_file`, `leaves.py:5112-5118`,
  then `_replace_record`, `leaves.py:1304-1324`.
- **No marker, no spawn.** A marker that cannot be written refuses the spawn
  (`leaves.py:5198-5202`, then `:5218-5229`). The refusal takes #936's route: a
  `spawned: false` record, a settled error log naming the marker, and a `_FAIL_STARTUP`
  placeholder through the site's own `unavailable`. So no leaf runs without its marker.
- **Stubs remove both files.** A stub reviewer removes the marker and the record
  (`leaves.py:3684-3688`), and so does a stub advisory (`:5680-5681`). Removal is best-effort
  (`_drop_posture_file`, `:5147-5155`): a file or link is unlinked, an empty directory removed.
- **The reader takes no config.** `assemble._posture_leaves(d)` (`assemble.py:483-508`) lists
  the reviewer only if `check-review.spawn` is a regular file. It lists an advisory only if
  its `check-advisory-<id>.spawn` is one. Each listed leaf owes a record. If the record is
  missing, the item says "no posture record was written for this run". If it is unreadable,
  the item says "the posture record is unreadable" (`_weaker_posture`, `assemble.py:535-559`,
  unchanged).
  - `collect_needs_human` now calls `_posture_items(d)` (`assemble.py:426`), and
    `assemble_summary` calls `_posture_leaves(d)` (`:724`).
  - Iteration 2's `_check_stood_in` is gone. The stand-ins (close, dependency halt) never call
    `run_review` (`driver.py:88-102`), so they never write a marker.
- **Archived and owned like the record.** `REVIEW_SPAWN` is in `DOWNSTREAM_OF_BRIEF`
  (`state.py:192`) and `ADVISORY_SPAWN_GLOB` is in `DOWNSTREAM_GLOBS` (`state.py:231-232`), so
  an iterate archives the marker. Both are Check-owned (`state.py:311-312`), and docs 04's
  "what holds Do back" list names them (`docs/04-do.md:364-366`).

**How the reported shapes behave now** (tests in `test_external_dependency_section6.py`):

| Shape (iteration 2's result) | Now | Test |
|---|---|---|
| S1: record writes fail, then config → stub reviewer, advisory dropped, resume (0 items) | both markers stay, because the resume re-runs nothing → **2 items** | `:704` |
| S2: stubs, then config → codex leaves, resume (2 false items) | no markers, `_invoke` never called → **0 items** | `:730` |
| S3: stubs beside full directories at the marker and record paths (2 false items) | a directory is no marker → **0 items** | `:748`, `test_driver_slice.py:2917` |
| a record removed after a spawn (iteration 1's ask, brief case 21) | marker present → **item** | `:484`, `:593` |

## Also in this iteration (iteration 2's advisory P3s)

- **`seeded` now matches doctor's rule.** The record's `seeded` is
  `(held or deny_always) and denyRead` (`leaves.py:5093`), the same rule as doctor's
  `sandbox_posture` (`:5177`).
  - Before: a codex leaf beside a project network grant got a policy file. That file holds the
    deny (`leaves.py:4849-4856`, `:4952`), which codex never reads, yet iteration 2 recorded
    `seeded: true`.
  - Test: `test_driver_slice.py:2848`. On iteration 2's code it fails with "True is not
    False".
- **Shared helpers:**
  - `state.advisory_posture_name`, `advisory_spawn_name` and `advisory_spawn_id`
    (`state.py:119-132`) give the writer and the reader one spelling.
  - `_leaf_family` is now used in `_check_leaf_confinement` (`leaves.py:4678`).
  - `_not_spawned_record` (`leaves.py:5067-5070`) is shared by the refusal and by doctor
    (`:5174`).
- **Record writes:**
  - A record is now written in one step (`_put_posture_file`), so a reader never sees half
    of one.
  - The write never goes through a symbolic link: `os.replace` replaces the link itself.
  - An EMPTY directory in the way is cleared. A directory that holds something still makes
    the write fail, because nothing at a posture path is the harness's to delete.
- **Placeholder prose.** The `_FAIL_STARTUP` text (`leaves.py:5429-5437`) now names the
  third reason a leaf is not launched. The substring #936's test pins is unchanged (I first
  broke it, which cost 82 subtests, then fixed it).
- **Docs 05** (`docs/05-check.md:1251-1260`) says the bundle reads its own files, never
  `pdca.toml`, and explains the marker and what happens when it cannot be written.

`config.py`, `doctor.py`, `test_doctor.py`, `template/pdca.toml.jinja` and docs 08/09 are
unchanged from iteration 2 (`cmp` against iteration 2's tree: `config.py` and `doctor.py` are
identical).

## Rejected alternatives, with their cost

1. **A config-free rule: every review that is not a placeholder owes a record.** No marker.
   - I ran it: 37 failures and 1 error in the 3319-test driver suite
     (`.pdca-scratch/configfree-experiment.log`). Every test that writes a review by hand or
     uses a stub gets an item.
   - Without config it cannot tell a stub's review from a command run's. S2 would always
     raise items, and so would every bundle of a stub-mode instance (`PDCA_LEAVES_MODE=stub`
     in CI).
2. **Stamp the decision in the review itself.**
   - It changes #541's harvest contract (a byte-identical `shutil.copy2` of the leaf's file)
     and breaks the exact-content tests at `test_attempt_harvest.py:363` and `:427`.
   - The leaf writes that file. A "stub" stamp it can forge would fail open.
3. **One ledger file per bundle** (`check-leaves.json`, every leaf's mode).
   - It needs read-modify-write: load with a fallback, merge, replace. That is about 20 lines
     for the writer and about 8 more for a stub to remove its entry. The marker is
     `_mark_spawn` (11 lines with its docstring) on the existing `_put_posture_file`.
   - One torn or unreadable ledger makes every leaf's decision unknown at once. The reader
     would then have to treat every leaf as spawned, and S2's false items come back. Per-leaf
     files share no state.
4. **Refuse the spawn when its record cannot be written** (the record is the decision).
   - This closes S1 for write failures only. A record removed or corrupted *after* the spawn
     (iteration 1's ask, brief case 21) again needs config to tell "never spawned" from
     "record lost".
5. **Snapshot the configured leaf modes into the bundle at Check start.**
   - This is a marker, only coarser. It describes *configured* leaves, not *spawned* ones: an
     advisory that the `vendor-complement` selection skipped, or one that `_advisory_applies`
     rejected, would owe a record it never had.

## Tests

`template/tests/test_external_dependency_section6.py`, class `ReviewerSandboxPostureSection6`
(`:281`):

- **Helpers, `:320-399`:**
  - `_built` and `_bundle`.
  - `_clean_leaf`, the faked vendor CLI.
  - `_spawn`, which now takes `invoke=`.
  - `_advance`, the real `driver.advance`.
  - `_write_fails`: ENOSPC for names ending in the given suffixes, and for their `.partial`
    temps, because the write goes through `_replace_record`.
  - `_summary_items`, which matches the item head `reviewer sandbox posture (`. A refusal
    placeholder's reason may itself contain the words "sandbox posture".
- **`:484`, rewritten.** A review no spawn marked owes nothing. Then a real spawn, then its
  record is removed: "no posture record". Then torn, list and string records: an unknown item
  that does not offer `posture_reason`.
- **`:572`:** now also asserts that the advisory's marker is present.
- **`:607`, rewritten:** full directories at both record paths give two "unreadable" items.
  **`:628`, new:** empty directories are cleared, and the real codex record lands.
- **`:559` and `:689`:** stubs also remove a stale marker. **`:660`:** stand-ins leave no
  `*.spawn`.
- **`:704` (S1), `:730` (S2), `:748` (S3):** the real `driver.advance` at BUILT (gates, then
  every Check leaf). Then `pdca.toml` is rewritten and loaded again through `Config.load`.
  Then the real `driver.advance` at CHECKED (the resume, then assembly). The §6 read is the
  SUMMARY the driver itself assembled.
- **`:767`, new:** the marker cannot be written, by ENOSPC or by a full directory, for the
  reviewer and an advisory. The test checks that:
  - `_invoke` is never called;
  - each error log is settled and names its marker;
  - there are two placeholder items and no posture item.

`template/tests/test_driver_slice.py`, class `CheckLeafPostureRecord` (`:2757`):

- `:2802` the marker is present when the leaf is invoked.
- `:2815`, new: the marker is down before the leaf is judged. A spy on
  `_check_leaf_confinement` delegates to the real one and sees the marker but no record yet.
  No `.partial` file is left.
- `:2836` the advisory writes its own marker.
- `:2848`, new: the codex `seeded` alignment above.
- `:2873` stubs remove stale markers and records.
- `:2885` the injected write failure now matches the `.partial` temp, and the markers stay.
- `:2917` stubs run past full directories at all four paths and raise no posture item (read
  through `collect_needs_human`, not a private reader, so the base fails on assertions).
- `:2932`, new: stubs clear empty directories at all four paths.
- `:2941` the archive takes the markers too.

`template/tests/test_doctor.py`: unchanged from iteration 2.

## Runs (the project's own runners, each under `timeout`)

- **C4, `engine/scripts/run-verify.sh`** (with `PDCA_BUNDLE` and `PDCA_WORKTREE`):
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  - Green leg: `test_doctor` 60 OK, `test_driver_slice` 127 OK,
    `test_external_dependency_section6` 51 OK.
  - Red leg: 19 / 8 / 22 failures, **0 errors**.
  - Afterwards `git diff` matched `patch.diff` byte for byte (`cmp`).
- **T2, `engine/scripts/run-docs-check.sh`:** docs lint clean, site render and link audit
  clean (72 pages).
- **T3, `engine/scripts/run-suite.sh`:** rc=1, from ONE failure that is not this patch's.
  - The failing test is `test_leaf_workspace_admission.PublisherLeafEnvironment.
    test_publisher_git_check_asks_with_the_environment_the_leaf_gets
    (family='claude', interactive=True)`. It fails in both suites:
    - the driver suite: `Ran 3327 tests`, failures=1, skipped=2;
    - the root suite: 52 tests, 1 failure, which is `test_render_then_slice` running the
      rendered project's suite (3327 tests, the same 1 failure).
  - Cause: the claude publisher leaf's PATH starts with
    `/usr/local/lib/pdca-harness/sandbox-bin`, the trusted `make sandbox-install` copy of
    `bwrap` (#950). The `git --version` probe's PATH does not. I printed both PATHs from a
    scratch copy.
  - That directory appeared on this host at 2026-12-03 01:30:00 +0100, after iteration 2's T3
    run, which passed. It holds only `bwrap`.
  - The test fails the same way on the **base** production code (scratch tree
    `.pdca-scratch/red-base/`). A deduplicated PATH does not change that.
  - This patch touches neither the publisher nor that test, and both are out of the brief's
    scope. I suggest a follow-up issue: the test compares PATH exactly, but the claude leaf
    gets the sandbox-bin prefix and the probe does not.
- **Iteration 2's production code with these tests** (`.pdca-scratch/red-v2/`: the base plus
  iteration 2's `template/src` hunks): 19 failures, 0 errors.
  - S1 fails with `0 != 2`.
  - S2, S3 and `test_driver_slice.py:2917` each fail on a false posture item.
  - The codex `seeded` test fails with `True is not False`.
  - The marker tests fail.
- **Base production code with these tests** (`.pdca-scratch/red-base/`): 49 failures,
  0 errors. Every one is an assertion failure, as the brief's Falsifiability asks.

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes.**
  - C4's red leg reverts every production hunk and keeps the tests: 49 failures, 0 errors.
  - To revert *this iteration's* fix alone, I ran the tests against iteration 2's code. This
    patch is iteration 2 plus the marker work, with `config.py` and `doctor.py` identical.
    19 failures, including all three carry-forward shapes.
  - Five tests pass on the base by design. The base raises no posture item at all, so a guard
    against a false item cannot fail there:
    - S2 (`:730`), S3 (`:748`) and `test_driver_slice.py:2917` fail on iteration 2's code
      (run, above);
    - the stand-in guard (`:660`) and the clean reviewer (`:412`) pin the absence of an item.
- **(b) Production path? Yes.** The tests run the real code end to end:
  - `driver.advance`: at BUILT, `gates.run_gates`, `run_review`, `run_advisory_leaves`; at
    CHECKED, `_resume_interrupted_check` then `assemble_summary`.
  - The spawn: `_run_review_sandboxed`, `_run_advisory_sandboxed`, `_confine_and_seed`,
    `_mark_spawn`, `_seed_sandbox_settings`, and `_check_leaf_confinement` (spied, delegating
    to the real one).
  - The readers: `collect_needs_human` and `signoff.open_needs_human`.

  What is faked:
  - the vendor CLI (`leaves._invoke`);
  - for isolation, the home directory and the environment;
  - the gate list, as one passing gate.

  The write failures are `Path.write_text` raising ENOSPC for the named files only. Config is
  always `Config.load` on a written `pdca.toml`.
- **(c) Does the fixture include the fault? Yes.**
  - The config really changes between the two driver beats: `pdca.toml` is rewritten and
    loaded again.
  - The record writes and marker writes really raise.
  - The directories are real and hold a file.
  - The codex leaf sits beside a real project `.claude/settings.json` network grant.
  - The stand-in bundles are made by the driver itself.

## Residual risks (stated, not fixed)

- **Bundles checked before this patch.** A review with no marker owes no record. That covers
  stubs and stand-ins, and also a Check that a harness older than this patch ran. Iteration 2
  flagged such a review whenever config said "command". Iteration 3 cannot do that without
  reading config, which the brief forbids. This applies only to a bundle that was CHECKED
  before the upgrade and assembled after it. An iterate re-runs the Check and writes markers.
- **A command leaf that dies, then config → stub.** If a command leaf dies mid-run and config
  then changes to stub, the resume re-runs the reviewer as a stub (`review_never_ran`). The
  stub drops the marker, and the bundle holds only the stub's review. That is correct for the
  review it holds, but tests the dead attempt may have run are not reported by posture. That
  was already true before #917 for any killed attempt.
- **Tampering.** A process that can write the bundle can delete the marker and the record
  together, so a command review reads as a stub's. That could be the operator, or a command
  in `unsandboxed_commands`. The leaf itself runs in a temp sandbox with a copy of the target
  (#419) and is not handed the bundle. This is the same class of risk as iteration 2's
  "a record can be rewritten". The doctor row comes from config, so it survives.
- **A stale marker a stub cannot unlink** (a permissions problem) stays. Its leaf is listed,
  and the stub's review gets an item: a false item, but fail closed.
- **No fsync.** Nothing in `template/src/pdca_harness` fsyncs, and the marker follows that.
  After a power loss, the review could in theory survive while the marker's rename does not.

## Commit-readiness

- `git diff | gitleaks stdin --redact --ignore-gitleaks-allow` and a per-file run over every
  touched file: "no leaks found". No touched path matches `.pre-commit-config.yaml`'s
  machine-local-file guard.
- The target configures no Python formatter. Added lines are at most 100 columns, and
  `git diff --check` is clean.
- No commit, push or PR was made.

## Housekeeping (the harness owns cleanup; I removed nothing)

- **`.pdca-scratch/` in the worktree** (untracked, not in `patch.diff`) holds:
  - the run logs: `t3-iter3.log`, `c4-iter3.log`, `red-v2.log`, `red-base.log`,
    `configfree-experiment.log`;
  - `assemble.py.v2`, `prod_hunks.py`, `v2-prod.diff` and `patch.iter3.diff`, a copy of
    `patch.diff`;
  - two 16 MB scratch trees, `red-base/` and `red-v2/`. `red-base/template/tests/
    test_leaf_workspace_admission.py` has a debug print I added to show the two PATHs; the
    real test file is untouched.
- **`.cache/`** at the worktree root is the docs-render cache, which git ignores.
- **Left over from earlier iterations:**
  - `results/issue_917/.prod-only.diff.tmp` (Dec 2 23:10) predates iterations 2 and 3.
  - `/tmp/.never-used` (iteration 2's stray copy of a working diff, no secrets) still exists.
    Delete it at will.
- **Deferred items.** The four plan-level findings in `deferred-findings.json` and the
  reviewer's fitness-to-purpose question (is an instance-wide `posture_reason` enough
  context?) are left to you, unchanged.
