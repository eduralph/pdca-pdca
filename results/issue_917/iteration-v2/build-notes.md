# Build notes — issue 917 (reviewer-sandbox-posture-visible), iteration 2

Target: `eduralph/pdca-harness @ main`. Built on the folded wave base
`0eb56756d522105695103d92358d179c962acea1` (`stack-base-tip`), which holds #934, #935, #936,
#950 and #932. All `path:line` references below are to the patched tree in `$PDCA_WORKTREE`.

## What this iteration changes, and why

Iteration 1's Check passed every dimension except C5 (`iteration-v1/SUMMARY.md:37-46`; T4 is
N/A until publish). The carry-forward reported two concrete holes, both of the form "a leaf
ran and the bundle reported no posture":

1. **A Check advisory with no record did not fail closed, but the reviewer did.** Iteration
   1's `_reviewer_spawned_unrecorded` covered only the reviewer. Its `_posture_records` looped
   only over records that existed, so an advisory whose write failed reported nothing.
2. **A directory at the reviewer's record path.** The spawn's write failed and its unlink
   failed. `_reviewer_spawned_unrecorded` then saw `.exists()` as True ("recorded"), while
   `_posture_records` filtered on `.is_file()` ("no record"). The two readers disagreed, and
   no item was raised.

I did not add a second, parallel advisory twin as the finding suggested. That would have kept
the `exists()` / `is_file()` split that caused hole 2. Instead the reader works from one leaf
map:

- **`assemble._posture_leaves` (`assemble.py:483`)** lists every Check leaf the bundle must
  account for: the reviewer, then each advisory by id. Either of two things lists a leaf:
  - **Anything at its record path.** It uses `exists() or is_symlink()`, so a directory or a
    dangling link is listed and read, never skipped.
  - **A leaf configured in command mode that left this round's account.** The account is its
    artifact or a settled error log. This holds for the reviewer (`cfg.reviewer.mode`) and for
    each `[[leaves.advisory]]` spec (`spec.get("mode") == "command"`). That is the same test
    `leaves.run_advisory_leaves` applies: it takes the id at `leaves.py:5619`, resolves the mode
    with `_advisory_leaf`'s `spec.get("mode", "stub")` at `:5495`, and checks it at `:5624`.
    A spec with no `mode` is a stub in both places.

  Live config is read only to decide that a record was expected, since a stub writes none.
  The posture itself always comes from the record (brief (d)).
- **`assemble._weaker_posture` (`assemble.py:559`)** reads one leaf's record. It returns
  `None` when nothing ran under the leaf: its artifact is a `startup-empty` or `sandbox-empty`
  placeholder (`_ran_nothing`, `:541`), which is the #936 (e) / #934 report. Otherwise it
  returns `_Posture(gap, reason, unknown)` (`:552`). The posture is **unknown** when:
  - the record is missing: "no posture record was written for this run";
  - the record cannot be read (a directory, a torn write, bytes that are not UTF-8): "the
    posture record is unreadable";
  - the JSON is not a record at all;
  - the record says `spawned: false` beside an artifact that is not a refusal placeholder.
    Such a record describes a run the bundle does not hold.

  An unknown posture carries no reason, so a `posture_reason` can never accept it.
- **`_posture_items` (`:599`)** and **`_posture_line` (`:610`)** both read
  `_weaker_posture`, so §6 and §5 cannot disagree. For an unknown posture, `_posture_item`
  (`:586`) says to re-run the Check. It does not offer `posture_reason`, because setting the
  key cannot clear an item that comes from a missing record.

### A false positive iteration 1 had, which this would have widened (fixed)

While generalising the "ran but unrecorded" rule I checked every writer of `check-review.md`.
Two of them spawn no leaf:

- `driver._close_review_note` (`driver.py:275`), the close fast path (#60);
- `dependency_halt.blocked_review_note` (`dependency_halt.py:245`), a confirmed dependency
  halt (#341).

With a command-mode reviewer, which is this instance's codex reviewer, iteration 1 raised
"reviewer sandbox posture (reviewer): no posture record was written for this run" on every
close bundle and every dependency-halted bundle. I confirmed this by swapping iteration 1's
production code back in: `test_a_round_the_driver_stood_in_for_expects_no_record` failed on
both subtests with `Lists differ: ["- [ ] reviewer sandbox posture (reviewer…"] != []`.

`assemble._check_stood_in` (`assemble.py:522`) reads the same two bundle records that
`driver._resume_interrupted_check` uses (`driver.py:165-177`): the close marker
(`state.CLOSE_MARKER`) and a `halted: true` `dependency-adjudication.json`. In such a round
no leaf is expected to have a record. Anything actually present at a record path is still
read. Both records are in `state.DOWNSTREAM_OF_BRIEF`, so an iterate archives them and a
later real round is judged normally.

Alternatives I rejected:
- Have the two stand-in writers write a `spawned: false` record. That touches `driver.py` and
  `dependency_halt.py`, outside the brief's scope list. It would also collide with the
  contradiction rule above, where `spawned: false` beside a review is unknown.
- Recognise the stand-in notes by their wording. That is the kind of prose matching
  `assemble.leaf_status` (`assemble.py:250`) already warns about: "matching anywhere is holed
  by any report that quotes a marker".

### Spawn side (`leaves.py`)

- `_write_posture` (`leaves.py:5101`): unchanged in behaviour. A failed write still drops any
  stale record (a stale clean one would read as this run's). The docstring now states the
  contract the reader keeps for every leaf.
- `_drop_posture` (`:5113`): new, best-effort removal (`contextlib.suppress(OSError)`). Both
  stub paths now use it (`run_review` `:3686`, `run_advisory_leaves` `:5627`). In iteration 1
  a bare `unlink(missing_ok=True)` raised `IsADirectoryError` when a directory sat at the
  record path, which crashed a stub review. Whatever cannot be removed is still read, and
  read fail closed.
- `_widened_by` (`:5088`) builds the `widened_by` list once for the spawn (`_seeded_posture`
  `:5065`, from what it seeded) and for doctor (`sandbox_posture` `:5120`, from config). This
  answers the advisory's note that the two "work out `widened_by` from different sources".
  The two sources stay different by design: the spawn observes, doctor predicts. Only the
  list is shared now.

### Doctor (`doctor.py`), from the advisory's simplification note

- `_leaf_postures` (`doctor.py:264`) reads each command-mode reviewer, advisory and
  plan-advisory posture once per run. `_sandbox_expected` (`:224`) and `_posture_rows`
  (`:279`) take that result. This removes iteration 1's second
  `contextlib.redirect_stderr(io.StringIO())` reading and the `contextlib` / `io` imports. The
  notes `_check_leaf_confinement` prints now appear once. Rows, order and exit code are
  unchanged: the 60 `test_doctor` tests pass as before.
- The bwrap/socat hint says "every claude review leaf" instead of "every claude reviewer
  leaf", because advisories and plan-advisories refuse too (`:864`). A comment notes that
  #936's `failIfUnavailable` turns a missing dependency into a refusal (`:858-859`).

### `assemble_summary`

The advisory id is now bound once (`advisory_ids`, `assemble.py:750`) instead of being
stripped three times per advisory. This was the advisory's cosmetic note.

### Docs

docs 05 gains one sentence: a command-mode leaf that ran with no readable record gets a §6
item too, the reviewer and advisories alike, and no reason accepts it. Everything else
carries over from iteration 1. The docs check is clean.

## Unchanged from iteration 1, which Check passed

The posture record fields and their spawn-time write (`_confine_and_seed`, `leaves.py:5146`,
with the record written before `_invoke`), `posture_reason` (`config.py:686-697`), the doctor
posture rows, `state.posture_gap` / `POSTURE_CLEAN` (`state.py:319-350`), the archive and
owner lists (`state.py:104-105`, `:162`, `:201`, `:279-280`), the template comment and the
docs 08/09 entries.

## Tests

New in iteration 2:

- `template/tests/test_external_dependency_section6.py`, class `ReviewerSandboxPostureSection6`:
  - `:529` `test_a_spawned_advisory_whose_record_could_not_be_written_fails_closed` — the
    C5 probe itself. A configured codex advisory runs through production
    `leaves.run_advisory_leaves` while `Path.write_text` fails only for `*.posture.json`. The
    test asserts one item `(advisory:lens)` with "no posture record", and that the item does
    not offer `posture_reason`.
  - `:549` `test_a_spawned_advisory_whose_record_is_gone_fails_closed` — the finding's
    "remove the advisory record after a spawn". The advisory is a clean claude one, so even a
    clean posture with no record is reported.
  - `:563` `test_a_directory_at_a_record_path_fails_closed` — the other C5 probe. There are
    directories at both record paths, with a codex reviewer and a codex advisory. The test
    expects two items, each "unreadable".
  - `:582` `test_a_not_spawned_record_beside_a_review_fails_closed` — the contradiction
    rule. The `posture_reason` stored in that record does not silence it.
  - `:599` `test_a_round_the_driver_stood_in_for_expects_no_record` — guard for the false
    positive. It uses real `driver.run_issue` on a `duplicate` close bundle and real
    `driver.advance` on a dependency-halted bundle, with a command-mode codex reviewer and
    advisory configured. It expects no record and no posture item.
  - `:627` `test_a_stub_advisory_records_nothing_and_raises_nothing` — the twin must not fire
    on a stub advisory.
  - `:638` `test_an_advisory_with_a_reason_states_its_posture_in_its_own_block` — the §5
    line sits under its own `### Advisory — lens` heading. This guards the `advisory_ids`
    refactor.
- `template/tests/test_driver_slice.py`, class `CheckLeafPostureRecord`:
  - `:2828` `test_a_failed_record_write_takes_the_stale_record_with_it` — a stale clean
    record at both paths, and a failing record write on the real `_run_review_sandboxed` and
    `_run_advisory_sandboxed`. No record is left.
  - `:2856` `test_a_stub_leaf_runs_past_a_record_path_it_cannot_clear` — directories at both
    paths, and a stub reviewer and advisory that still complete.
- `template/tests/test_doctor.py:273-277`: `SandboxDeps.setUp` now removes
  `leaves._REFUSED_ENV` variables from the environment (inside `mock.patch.dict`). On a host
  with `NODE_OPTIONS` set (a common Node setup), #936 refuses a claude leaf, so the
  "OK for a clean claude reviewer" rows would have failed for a reason unrelated to the code.

All the new tests read records by file name and use API that already exists on the base:
`leaves._run_review_sandboxed` / `_run_advisory_sandboxed` / `run_advisory_leaves` /
`_REFUSED_ENV`, `driver.run_issue` / `advance`, `dependency_halt.record` / `Verdict`, and
`gates.run_close_gates`. So the red leg fails on assertions, never on imports.

## Runs (the project's own runners, each under `timeout`)

- **C4, `engine/scripts/run-verify.sh`** with `PDCA_BUNDLE` and `PDCA_WORKTREE` set:
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  - Green leg: `test_doctor` 60 OK, `test_driver_slice` 124 OK,
    `test_external_dependency_section6` 46 OK.
  - Red leg (production hunks reverted, tests kept): failures 19 / 5 / 18 and **0 errors**.
    Every new fail-closed test is in the red list.
- **T2, `engine/scripts/run-docs-check.sh`**: `docs lint clean, site render + link audit
  clean` (72 pages).
- **T3, `engine/scripts/run-suite.sh`** (both roots): rc=0. The root suite printed
  `Ran 52 tests … OK`, the driver suite `Ran 3319 tests … OK (skipped=3)`, then
  `PDCA-EVIDENCE: root suite OK, driver suite OK`.
- **Against iteration 1's production code** (the approach the carry-forward rejected), with
  this iteration's tests: the four fail-closed tests (`:529`, `:549`, `:563`, `:582`) fail on
  assertions, and the stand-in guard (`:599`) fails on both subtests. I swapped iteration 1's
  production files in, ran the tests, and swapped this patch back. `git diff` then matched
  `patch.diff` byte for byte (`cmp`).

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes.** `run-verify.sh` reverted every production hunk with
  `git apply -R --exclude=tests/* --exclude=template/tests/*`
  (`engine/scripts/run-verify.sh:217-220`) and kept the tests. The red leg had 42 failures and
  0 errors across the three modules. With the patch re-applied, all 230 tests passed. The
  finding's specific holes are also red against iteration 1's code (see Runs). Two tests pass
  on the base on purpose, because they guard behaviour the base never had to get right:
  - `test_a_round_the_driver_stood_in_for_expects_no_record`: the base has no posture items
    at all. It fails on iteration 1's code (run, see Runs).
  - `test_a_stub_leaf_runs_past_a_record_path_it_cannot_clear`: the base never touches the
    record path. Iteration 1's stub paths used a bare `unlink(missing_ok=True)`
    (`iteration-v1/patch.diff:427`, `:593`). On a directory that raises `IsADirectoryError`,
    because `missing_ok` suppresses only `FileNotFoundError`. I confirmed that behaviour
    directly (errno 21). I did not re-run this one test against iteration 1's code.
- **(b) Production path? Yes.**
  - The spawn side runs the real `_run_review_sandboxed`, `_run_advisory_sandboxed`,
    `run_advisory_leaves`, `run_review`, `_check_leaf_confinement` and
    `_seed_sandbox_settings`.
  - What is faked:
    - the vendor CLI (`leaves._invoke`), with a fake that writes a clean review;
    - for isolation only, the home directory (`pwd.getpwuid`) and a cleared environment
      (`test_external_dependency_section6.py:296-301`);
    - the gate list, as one passing gate (`:315`), so that §6 holds only what the posture
      adds.
  - The write failure is `Path.write_text` raising `ENOSPC` for `*.posture.json` only
    (`:347-357`).
  - The reader runs the real `assemble.assemble_summary`, `collect_needs_human` and
    `signoff.open_needs_human`.
  - The stand-in rounds run the real `driver.run_issue` and `driver.advance`, which call the
    production `_close_review_note` and `blocked_review_note`.
  - Config comes from `Config.load` on a written `pdca.toml`.
- **(c) Does the fixture include the fault? Yes.**
  - The failing elements are real files: a directory at the record path, a record that is
    gone, a write that really raises, a stale clean record, a `spawned: false` record beside a
    real review.
  - The weak leaves are real configurations: a codex advisory and a codex reviewer with
    `network_access = true` (this instance's shape).
  - The stand-in bundles are made by the driver itself.

## Residual risks (stated, not fixed)

- A command the patch runs outside the sandbox (an `unsandboxed_commands` entry) can reach
  the bundle directory. It can rewrite a posture record, as it can any other bundle file,
  including `check-review.md`. The doctor row is computed from config, so a patch cannot forge
  it, and that is the leg of the invariant that survives such a patch. Re-writing the record
  after the leaf returns would close only the record. It would not cover concurrent advisory
  leaves or the other files, so I left it out of this slice.
- A bundle checked by a harness older than #917 and assembled by this one has no record for
  its command-mode leaves, so it gets a §6 item. That is fail closed, as `brief.md:21` asks
  ("spawned command-mode reviewer, record missing or unreadable → treated as weaker → §6
  item").
- `_check_stood_in` trusts the close marker and a `halted: true` adjudication record. That is
  sound only because the driver never runs a real Check while either is present:
  - `driver.advance` takes the close or halt branch instead of `run_gates` + `run_review`
    (`driver.py:85-112`).
  - `_resume_interrupted_check` returns early under both (`driver.py:165-177`).
  - iterate-do archives both (`state.py:155`, `:178`).

  If a later change let a real review run beside either record, that round's missing
  records would go unreported.

## Commit-readiness

- The target's only commit hooks are `.pre-commit-config.yaml`'s machine-local-file guard
  (no touched path matches it) and gitleaks: `git diff | gitleaks stdin --redact
  --ignore-gitleaks-allow` reported "no leaks found".
- The target configures no Python formatter or linter. Lines stay within the files' existing
  ~100-column style.
- No commit, push or PR was made.

## Housekeeping (the harness owns cleanup; I removed nothing)

- **A stray file outside my roots.** `/tmp/.never-used` holds a copy of the working diff. I
  wrote it by mistake in a shell redirect while checking a restore. It holds no secrets.
  Delete it at will.
- **Untracked scratch logs in the worktree.** `.git-c4-scratch.log` and
  `.git-t3-scratch.log` are the C4 and T3 run logs. They are not in `patch.diff`, which is
  `git diff` of tracked files.
- **An older scratch file.** `results/issue_917/.prod-only.diff.tmp` (dated Dec 2 23:10) is
  still in the bundle. It predates this iteration: the iterate archived `iteration-v1/` at
  00:17.
- **Deferred items for the human.** The four findings in `deferred-findings.json` are
  plan-level. The reviewer's fitness-to-purpose NEEDS-HUMAN (whether an instance-wide
  `posture_reason` gives enough context) is left to you, unchanged.
