# Build notes — issue 917 (reviewer-sandbox-posture-visible), iteration 4

I built this in `$PDCA_WORKTREE` (`pdca-harness.pdca-wt-l0`) on the folded base
`0eb56756d522105695103d92358d179c962acea1` ("pdca-integrate: issue_950"). That base holds #934,
#935, #936 and #950. Every `path:line` below refers to the patched tree.

- `patch.diff` is `git diff` of the 13 tracked files. After the last gate run, `cmp` showed the
  tree matches it byte for byte.
- This iteration starts from iteration 3's patch (`iteration-v3/patch.diff`, which applied
  cleanly) and changes only what the carry-forward asks for.

## What the whole patch does (unchanged in shape since iteration 3)

- **(a) Record.** Each spawned Check reviewer or advisory writes a spawn marker first:
  `check-review.spawn` or `check-advisory-<id>.spawn` (`leaves.py:5128`).
  - It then writes its posture record, `*.posture.json`. The record is read off the policy file
    the seed left (`_seeded_posture`, `leaves.py:5079`).
  - A refused spawn writes `spawned: false` (`leaves.py:5235`) and files #936's `_FAIL_STARTUP`
    placeholder.
  - A stub removes both files: `leaves.py:3689` for the reviewer, `:5698` for an advisory.
  - Both files are archived and owned by Check:
    - `state.py:210-211`: `DOWNSTREAM_OF_BRIEF`;
    - `state.py:250`: `DOWNSTREAM_GLOBS`;
    - `state.py:328` onward: `EVIDENCE_OWNERS`.
- **(b) `posture_reason`.** `config.py:258` and `:690-697`. The parse is strict and fails
  closed, as `network_access` does. The key is documented at `template/pdca.toml.jinja:923` and
  `docs/09-configuration-reference.md:173`.
- **(c) doctor.**
  - One "reviewer sandbox posture" row per command-mode reviewer, advisory and plan advisory
    (`doctor.py:295`).
  - `_sandbox_expected` is widened to every claude Check leaf. The plan-advisory branch and the
    codex exclusion are kept (`doctor.py:224`).
  - #950's namespaces row is untouched. It now also shows wherever `_sandbox_expected` is
    widened.
- **(d) SUMMARY.**
  - `collect_needs_human` gets the posture items (`assemble.py:426`), read only from the bundle's
    files (`_posture_leaves`, `assemble.py:483`).
  - With a recorded reason there is a §5 line instead (`assemble.py:595`, `:733`).
- **(f) docs.** The docs 05 pointer is at `docs/05-check.md:1238`. Docs 08 is at `:411`, and the
  docs 04 "what holds Do back" list is at `:366`.

## This iteration: the carry-forward

### C5: "Make the record prove it belongs to the current run"

**Finding.** When the new record could not be written and the old one could not be removed, a
codex reviewer and a codex advisory ran, and §6 reported neither. The reader accepted their
previous clean claude records.

**Root cause.** Nothing in a record tied it to the spawn its marker announced.

- Iteration 3 kept stale records out by *removing* them (`_write_posture` → `_drop_posture_file`).
  That is a best-effort guard on a symptom.
- When removal also failed, the reader had no way to tell an earlier spawn's record from this
  spawn's.
- The same gap opens without any I/O fault. A run killed between `_mark_spawn` and `_write_posture`
  leaves the previous record beside the new marker.

**Fix: bind each record to its spawn.**

- **Writer.**
  - `_mark_spawn` draws a fresh `secrets.token_hex(16)` and writes it into the marker, which is
    now a JSON object `{"spawn": <token>, "about": …}`. It returns the token (`leaves.py:5128-5147`,
    token at `:5141`).
  - `_confine_and_seed` passes the token into the record it writes: the seeded posture
    (`leaves.py:5226`) or the `spawned: false` record (`:5235`).
  - `_posture_record` stores it under `state.SPAWN_KEY` (`leaves.py:5059-5070`).
- **One spelling.** `state.SPAWN_KEY` (`state.py:117`) and `state.spawn_token(marker)`
  (`state.py:125-135`) are shared by the writer and the reader. A marker that is unreadable or
  holds no token gives `""`, and no record matches `""`, so the leaf is reported (fail closed).
- **Reader.**
  - `_posture_leaves` now returns `(marker, record)` per leaf (`assemble.py:483-510`).
  - `_weaker_posture` rejects a record whose `spawn` is not the marker's token
    (`assemble.py:559-562`). It returns an *unknown* posture: "the posture record is not this
    run's …". No `posture_reason` can accept that, the same as a missing or unreadable record.
- **Unchanged.**
  - `_write_posture` still drops a stale record after a failed write (`leaves.py:5150`). That is
    now hygiene only, so a human reading the bundle does not see a misleading file.
  - doctor's prediction (`sandbox_posture`) has no token, because it describes no spawn.
- **Docs 05** (`docs/05-check.md:1255-1261`) says each spawn draws a token that the marker and
  record share.

### T5: "Make doctor judge the configuration Check will use"

**Finding.** A claude advisory with `model = "-x"` showed OK in doctor and produced
`startup-empty` in Check.

**Root cause.** Doctor built each advisory and plan advisory through `_command_leaves`
(`doctor.py:345`). That function creates `LeafConfig(mode, family, argv)` only (`:385`), so it
drops `model`, `effort` and `agent`.

Check builds the leaf with `leaves._advisory_leaf` (`leaves.py:5554`), which keeps those keys.
`_check_leaf_confinement` then refuses a confined leaf whose key opens with `-`
(`leaves.py:4691`).

**Fix.** `doctor._leaf_postures` (`doctor.py:264-292`) now enumerates the leaves the way the two
Check spawn sites do:

- `cfg.reviewer` when its mode is `command`. That is the object `_run_review_sandboxed` passes at
  `leaves.py:5278`.
- Each `[[leaves.advisory]]` / `[[leaves.plan_advisory]]` spec through
  `leaves._advisory_leaf(spec, table, leaf_id)` (`doctor.py:287`), under the id its spawn uses
  (`spec.get("id") or "advisory"` / `"plan-advisory"`). That is the constructor
  `run_advisory_leaves` (`leaves.py:5693`) and `_run_plan_advisory_leaves` (`:5934`) use.

Results:

- The row for such a leaf is now the required MISSING "the harness will NOT spawn this leaf: its
  `model` key opens with `-` …".
- The row labels now match the bundle's record and §6 names (`advisory:<id>`).
- `_command_leaves` still feeds the CLI and auth rows, which need only argv and family. It is
  not changed.

I checked for other places where doctor and Check build the leaf differently. Check spawns only at
`leaves.py:5278` (the reviewer) and `:5722` (an advisory). Both now get the same leaf in doctor.
doctor's `widened_by` uses `cfg.leaf_unsandboxed_commands`. The confined seed writes that same list
as `excludedCommands` (`leaves.py:4900-4903`), so the prediction and the record agree.

### T3: "Confirm broad runtime on a host with trusted `bwrap` and release history"

This failure is not caused by the patch, and I did not fix it here because it is out of scope.

- **The failure.** It is the same single failure as in iteration 3:
  `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  with `(family='claude', interactive=True)`. The assertion is `['PATH'] != []`.
  - It fails in the driver suite (3331 tests, failures=1).
  - It fails in the root suite through `test_render_then_slice`, which runs the rendered
    project's suite.
- **It fails on the base too.** I ran `tests.test_leaf_workspace_admission` and
  `tests.test_leaf_sandbox_install` on a `git archive` copy of the base and on the patched tree.
  Both gave 121 tests and the same 1 failure.
- **The other cited test passes on both trees here.** `test_leaf_sandbox_install` is the
  installed-copy check the reviewer saw fail in its own sandbox.
- **Cause.** The host has `/usr/local/lib/pdca-harness/sandbox-bin/bwrap`, a root-owned trusted
  `make sandbox-install` copy (#950) installed 2026-12-03 01:30. `leaves._with_sandbox_bin`
  (`leaves.py:683`) puts that directory first on a claude leaf's `PATH` through `sandbox_path`
  (`:664`). The publisher's `git --version` probe (#932) is asked without it.
  - This is an interaction between #950 and #932 in the base.
  - The publisher leaf is out of scope per the brief.
- **Suggested follow-up issue:** "publisher git check and claude leaf disagree on PATH when a
  trusted sandbox-bin exists". Either the probe applies `_with_sandbox_bin`, or the test pins
  `sandbox_bin_dir()` to `None`. The T3 gate is advisory (non-gating).

### Not changed: deferred items for the human

- **C3: should a spawn marker that cannot be written refuse the leaf?** It still does. With the
  token it is still needed. Without a marker, a spawned leaf's review would read as a stub's, so
  §6 would stay silent (fail open). An old marker left in place would only show up as a token
  mismatch, and only if one exists.
- **Validation — fitness-to-purpose.** Is the named-minimum deny, with an instance-wide
  `posture_reason`, enough for this host?
- **The four plan-level findings** in `deferred-findings.json`.

## Rejected alternatives, with their cost

1. **Refuse to launch when the stale record cannot be removed**, so a failed write plus a failed
   removal stops the leaf.
   - About 10 lines: `_write_posture` reports failure, and `_confine_and_seed` refuses.
   - It guards the symptom and adds a startup refusal beside the one deferred as C3.
   - It cannot cover a run killed between `_mark_spawn` and `_write_posture`, where no code runs.
     The token covers that case, because the old record names another spawn.
2. **Compare mtimes** (record newer than marker).
   - It is about as small as the token, about 6 lines in `_weaker_posture`.
   - Mtime resolution and same-second writes make it ambiguous.
   - `shutil.copy2`, used by the archive and the harvest, preserves mtimes, so a moved or copied
     record can look newer than it is.
3. **One file per leaf, written twice** (marker = record).
   - It breaks brief case 21. A record deleted after the spawn removes the only evidence that the
     leaf spawned, so the review reads as a stub's (fail open). Iteration 3 rejected this shape
     for the same reason.
4. **T5: give `_command_leaves` the three keys** (3 lines: `agent=…`, `model=…`, `effort=…`).
   - That adds a second constructor for array-form leaves. `_advisory_leaf`'s docstring
     (`leaves.py:5554-5563`) exists to forbid one: a key added in one place is silently dropped
     in the other.
   - Doctor would also keep reading a different leaf than Check.

## Tests (the brief's three files)

- **`template/tests/test_external_dependency_section6.py`**
  - New helpers:
    - `_token` (`:400`) reads a marker's token by file name. A missing or tokenless marker is an
      assertion failure.
    - `_unlink_fails` (`:413`).
  - Updated: `:429` (the record names the marker's token) and `:732` (a `spawned: false` record
    with this spawn's token, beside a review, is still unknown).
  - New `:536`: a clean record that names another spawn, or no spawn, or sits beside a tokenless
    marker gives one item, "not this run's", which no reason accepts.
  - New `:561`: the reviewer's exact scenario, through the real driver.
    - `driver.advance` at BUILT with claude leaves writes clean records.
    - The reviews are then removed, as if the round were cut short.
    - `pdca.toml` is rewritten for codex leaves and loaded again through `Config.load`.
    - `driver.advance` at CHECKED runs with record writes failing (ENOSPC) and removals failing
      (EPERM).
    - Asserted: both leaves ran (`invoke.call_count == 2`), the stale claude records are still
      there, §6 of the SUMMARY the driver assembled holds 2 items saying "not this run's", and
      each marker holds a new token.
- **`template/tests/test_driver_slice.py`**
  - Updated `:2814` (exact record including `spawn`).
  - New `:2828`: two spawns of the reviewer and a codex advisory. Each record carries its
    marker's token, and the second spawn draws a different token of 32 or more hex characters.
- **`template/tests/test_doctor.py`**
  - New `:548`, with three subtests (`model`, `effort`, `agent`, each `"-x"`). The doctor row is
    MISSING "will NOT spawn" naming the key, and `rc == 1`.
  - Then `leaves.run_advisory_leaves` runs on the same `Config`. It never invokes `_invoke` and
    files the NOT COMPLETED placeholder naming the key. So doctor and Check agree on the same
    `pdca.toml`.
- **The rest** is unchanged from iteration 3. That includes the rewritten pinned doctor tests
  (`:359`, `:374`, `:433`) the brief names.

## Runs (the project's own runners, each under `timeout`)

- **C4, `engine/scripts/run-verify.sh`** (`PDCA_BUNDLE`, `PDCA_WORKTREE`):
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  - Green leg: 61, 128 and 53 tests, all OK.
  - Red leg: 22, 9 and 24 failures, **0 errors**.
  - Every part goes red on its own assertions:
    - record: the `CheckLeafPostureRecord` tests and `:429`;
    - `posture_reason`: `test_doctor` `:588` (5 subtests) and the WARN and §5 tests;
    - doctor rows and `_sandbox_expected`: `:359`, `:433` and the posture-row tests;
    - §6 and §5: the `ReviewerSandboxPostureSection6` tests;
    - T5: `:548` (3 subtests);
    - C5: `:536`, `:561`, `:2828`.
- **This iteration's fix reverted, on its own.** I used a scratch tree: the base, plus iteration
  3's `template/src` hunks, plus these tests (`.pdca-scratch/red-v3/`). Result: 242 tests,
  **9 failures, 0 errors**.
  - `:561` fails with `AssertionError: 0 != 2 : []`, which is the reported finding itself.
  - doctor prints `OK reviewer sandbox posture (advisory:lens) claude leaf: …` for `model = "-x"`,
    which is the T5 finding itself.
- **T3, `engine/scripts/run-suite.sh`.** rc=1. The only failure is the base's publisher PATH
  test (see T3 above). Driver suite: 3331 tests, failures=1, skipped=2. Root suite: 52 tests, 1
  failure.
- **T2, `engine/scripts/run-docs-check.sh`.** Docs lint OK, 72 pages rendered, link audit OK.

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes.**
  - On the base (C4 red leg, production reverted, tests kept) there are 55 failures and 0
    errors.
  - With only this iteration's fix reverted (iteration 3's production code) there are 9
    failures and 0 errors. They include the C5 scenario (`0 != 2`) and all three T5 subtests.
  - Some tests pass on the base by design. Guards against a *false* item (stubs, stand-ins, a
    clean reviewer) cannot fail on a base that raises no item at all. Those guards failed on
    iteration 2's code, as iteration 3 recorded.
- **(b) Production path? Yes.**
  - C5 runs the real `driver.advance` at both beats:
    - gates;
    - `run_review` → `_run_review_sandboxed` → `_confine_and_seed` → `_mark_spawn`;
    - `_seed_sandbox_settings`, `_write_posture`, `run_advisory_leaves`;
    - `_resume_interrupted_check`, `assemble_summary`;
    - §6 is read back through `signoff.open_needs_human`.
  - T5 runs the real `doctor.run` and the real `leaves.run_advisory_leaves`.
  - What is faked: the vendor CLI (`leaves._invoke`), the home directory and environment (for
    isolation), the gate list (one passing gate), and in doctor the sandbox dependency probes.
  - Config is always `Config.load` on a written `pdca.toml`.
- **(c) Does the fixture include the fault? Yes.**
  - In `:561`, the record write really raises ENOSPC (`Path.write_text` on `*.posture.json` and
    its `.partial` temp), and the removal really raises EPERM (`Path.unlink` on
    `*.posture.json`).
  - The test asserts afterwards that the stale claude records are still on disk.
  - The config really changes between the beats.
  - In `:548`, the `-x` value is in the written `pdca.toml` that both doctor and the Check spawn
    load.

## Residual risks (stated, not fixed)

- **Review not bound.** The token binds the record to the spawn, not to the review file. A
  review from spawn 1 beside spawn 2's marker and record would read as spawn 2's. That needs a
  spawn that runs while an older review stays in place. The Check only spawns a leaf whose
  review is missing (BUILT after an iterate archived everything, or the CHECKED resume of a
  missing review), so only manual tampering produces it.
- **Tampering in general** is as in iteration 3. Anything that can write the bundle can rewrite
  marker and record together. The token is an identity, not a secret.
- **A stale marker a stub cannot remove** is still a false item, which fails closed.
- **No fsync**, the same as the rest of `pdca_harness`.

## Commit-readiness

- `git diff | gitleaks stdin --redact --ignore-gitleaks-allow` reported "no leaks found", and so
  did a per-file pass over the 13 touched files.
- No touched path matches the machine-local-file guard in `.pre-commit-config.yaml`.
- The target configures no Python formatter. `git diff --check` is clean, and added code and
  test lines are ≤ 100 columns. The one longer line is the docs 09 table row, which is a
  single-line Markdown table cell like its neighbours. Docs lint passes.
- No commit, push or PR was made.

## Housekeeping (the harness owns cleanup; I removed nothing)

- **`.pdca-scratch/`** in the worktree is untracked and not in `patch.diff`. It holds:
  - `red-v3/`: the base plus iteration 3's src plus these tests, and its `red-v3.log`;
  - `base/`: a `git archive` copy of the base `template/`, used for the T3 comparison;
  - the logs `c4-iter4.log`, `c4-iter4b.log` (the final C4), `t3-iter4.log` and `t2-iter4.log`.
- **Left over from earlier iterations:**
  - `results/issue_917/.prod-only.diff.tmp` (Dec 2 23:10);
  - `/tmp/.never-used` (iteration 2's stray copy of a working diff, no secrets).
  Delete them at will.
