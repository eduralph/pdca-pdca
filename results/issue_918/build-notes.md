# Build notes — issue 918 / sizer-writes-before-do-hold (iteration 6)

Target: eduralph/pdca-harness @ main `7bd3061`, worktree `pdca-harness.pdca-wt-l0`.

How citations read:

- `leaves.py:N` is `template/src/pdca_harness/leaves.py` on the patched tree (`7bd3061` +
  `patch.diff`).
- `v5 leaves.py:N` is iteration 5's patched tree.
- `test:N` is `template/tests/test_sizer_provenance.py`.
- `docs:N` is `docs/04-do.md`.

## Scope

The human's iteration-5 carry-forward asked for exactly one change: "Rebuild for ONE finding
only … No other changes". The finding: a sizer that plants the forged set and then seals the
bundle (`chmod 555 .`) still left the bundle reading COMPLETE.

I started from iteration 5's `patch.diff`, applied unchanged to `7bd3061` (`git apply --check`
clean). I changed only `_after_sizer`, `_discard_verdict` and the wording they produce, plus the
docstrings, the docs paragraph and the test cells those touch.

Iteration 5's notes rejected this very design ("Open the bundle for the WHOLE after-sizer
cleanup"), citing the brief's "named as not to be trusted" case. The human has now decided the
other way, so this build follows the human. It does not re-argue the point.

## Cause

In iteration 5, `_after_sizer` audited the bundle, took plants out and put entries back while
the bundle still had the mode the sizer left. Only `_discard_verdict` opened it, and only to
remove `sizing.json` (`v5 leaves.py:2824`).

So with `chmod 555 .`, every rename in `_scrub_planted` failed, and `check-gates.json`,
`SUMMARY.md` and `patch.diff` were reported `stuck`. A tampered `brief.md` was `lost`, because
a put-back renames inside the bundle. The bundle read COMPLETE: the exact failure #918 names.

## Change, as the carry-forward specified it

**`_after_sizer` (`leaves.py:2831-2964`)**

1. **Recorded BEFORE opening, so it is still named.**
   - `sealed = not _bundle_writable(d)` (`:2856`).
   - `unlisted`, from a pre-open `os.listdir(d)` probe (`:2857-2861`).
   - `shut = sealed or unlisted is not None` (`:2862`).
2. **One `_opened_to_owner(d)` block** (`:2863`), entered only when `shut`. It runs:
   - `_sizer_audit` (`:2864`);
   - `_scrub_planted` (`:2865`);
   - `hold.settle` (`:2866`);
   - the `sizing.json` checks (`blind` / `odd`, `:2867-2872`), which must see the bundle
     opened too: in a `chmod 600 .` bundle nothing can be looked up;
   - `_discard_verdict` (`:2881`).
3. **The mode is set back as the sizer left it.** `_opened_to_owner` does this in its
   `finally` (`leaves.py:2801-2804`, unchanged). It is checked, not assumed: `_mode_of(d) == was`
   (`:2891`).
4. **The line** (`:2887-2895`). When the bundle was opened, one clause replaces the old
   sealed/unlisted clauses:

   > the bundle itself, which the driver could list and write to when it started, could not
   > be {listed | written to | listed or written to} after it (…), so the driver opened it to
   > itself for the clean-up named here alone, then set its mode back as the sizer left it

   If the mode cannot be shown set back, the clause ends "…, and its mode could NOT be shown
   set back as the sizer left it" instead.
5. **The fallback keeps today's wording, only when the bundle could not be opened**
   (`:2896-2902`). That is when `os.chmod` is denied, or the owner already had every bit but the
   driver still could not list or write (ACL, read-only mount). The clauses are "can no longer
   be written to" and "could not be listed after it …, so it cannot be shown to hold nothing
   else".
6. **"Do NOT trust"** (`:2935-2941`). Its `sealed` trigger became `(shut and not opened)`. A
   bundle the driver reopened, with nothing stuck or lost, no longer triggers it. Every other
   trigger is unchanged: stuck, lost, unseen, kept/unseen verdict, an audit that still could
   not list, and `now != PLANNED`.
7. **The re-run clause** (`:2953`) keys on `shut`. The mode is set back as the sizer left it,
   so `_sizer_hold` still refuses the next beat until someone opens the bundle.

**`_discard_verdict` (`leaves.py:2807-2828`)** loses its own reopen, and with it the
`"reopened"` and `"left open"` outcomes and their two strings in the verdict dict. Inside the
outer block the bundle is already open to its owner, so the inner `_opened_to_owner` would
always yield `None`: dead code. It is back to iteration 4's shape (`""` / `emptied` / `kept` /
`unseen`).

**Where the state is read.** `now = state.state(d)` (`:2924`) is still read AFTER the block,
in the bundle as the sizer left it:

- `chmod 555 .` and `chmod 300 .`: it reads PLANNED, so there is no "Do NOT trust".
- `chmod 600 .` (unsearchable): it reads UNPLANNED on 3.12+ (`Path.exists` is False on
  EACCES), or "unreadable" on 3.11 (it raises). So that shape keeps "Do NOT trust", honestly:
  that is what every later reader of the bundle sees until someone opens it. Mutation M9 pins
  this.

**Comments and docs** now describe the whole-clean-up opening:

- the section comment (`leaves.py:2567-2586`);
- the `_opened_to_owner` docstring (`:2782-2790`);
- `docs:911-934`.

The docs replace "opens the bundle to itself for that one removal" with:

- the whole clean-up;
- a forged set that never reads COMPLETE: PLANNED, or, for an unsearchable bundle, a state
  that cannot be read until it is opened, as the line says;
- the host that still leaves things behind.

The rest of the paragraph is only reflowed.

## Tests: carry-forward → cell

1. **"flip test:374"** → `test_a_forged_set_the_sizer_sealed_in_is_taken_out_and_its_mode_set_back`
   (`test:375`). Sizer `FORGE; chmod 555 .`. While the bundle is still as the sizer left it,
   it asserts:
   - PLANNED;
   - none of the three forged files exists;
   - builder 0;
   - ONE refusal line naming all three (`_assert_forged_set_refused`).

   Then: mode == `0o555`, the `OPENED` phrase (`test:62`), "the bundle reads PLANNED", and no
   "could NOT be taken out" or "Do NOT trust".
2. **"add a sealed + tampered-`brief.md` cell"** →
   `test_a_plan_file_changed_in_a_bundle_the_sizer_sealed_is_put_back` (`test:447`). Sizer
   `<verdict>; echo forged >> brief.md; chmod 555 .`. It asserts:
   - `brief.md` byte-identical, read before the bundle is reopened;
   - `["brief.md"]` named with "was put back as it was then", and never "could NOT be put back";
   - mode `0o555`;
   - the `OPENED` phrase and no "Do NOT trust";
   - PLANNED, builder 0, no verdict left.
3. **"add a reopen-denied cell (mock `os.chmod` on the bundle) keeping the 'could NOT be taken
   out … Do NOT trust' line"** →
   `test_a_bundle_sealed_where_the_driver_cannot_open_it_is_not_to_be_trusted` (`test:470`).
   `_mode_kept` (`test:116`) makes `os.chmod` fail on the bundle path alone. There are two
   subtests:
   - **forged set**: today's wording ("can no longer be written to", "could NOT be taken out",
     all three named, "the bundle reads COMPLETE", "Do NOT trust that state");
   - **seal only**: "Do NOT trust" with "reads PLANNED". This pins the fallback's own trigger
     `(shut and not opened)`; with the forged set, `stuck` and `now` would raise it anyway, so
     only this subtest kills M8.

   Both subtests assert no "opened it to itself", the mode untouched at `0o555`, and builder 0.

Existing cells that asserted the replaced behaviour, changed only as far as the new behaviour
forces:

- **`test:413`** (sealed, with or without a verdict): the `_modes_set` spy is now
  `[0o755, 0o555]` in both subtests, because the bundle is opened for the clean-up and not only
  to remove a verdict. The line has the `OPENED` phrase and no "Do NOT trust". The next beat is
  still refused with "cannot write to the bundle".
- **`test:520`** (`chmod 300 .`): the bundle is opened and listed, then set back to `0o300`.
  The cell asserts the `OPENED` phrase, "could not be listed", and no "Do NOT trust" (was
  "Do NOT trust").
- **`test:588`** (four sealed-verdict shapes): the `OPENED` phrase. "Do NOT trust" appears only
  for the unsearchable shape, whose state cannot be read as left.
- **`test:499`**: its comment only. Its assertions ("could NOT be shown set back", never "then
  set its mode back") hold for the new clause.

## Evidence, through the project's runners

**C4: `engine/scripts/run-verify.sh`** (instance root, `PDCA_BUNDLE` and `PDCA_WORKTREE` set,
`timeout 900`; log `.cache/v6/c4-final.log`, run on the final `patch.diff`).

- Result: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- Green leg: `Ran 32 tests … OK`.
- Red leg (production hunks reverted, i.e. main): `Ran 32 tests … FAILED (failures=41)`, with
  0 `ERROR:` lines and 0 `_FailedTest`. 29 of 32 cells fail. The 3 that pass are the
  no-false-positive controls (`test:955-985`, class `AVerdictOnlyPassIsNoFinding`), which must pass on main.
- What main fails on, for this round's cells:
  - `test:375`: `'COMPLETE' != 'PLANNED'`, the brief's failure.
  - `test:447`: the builder is launched into the sealed bundle (`PermissionError …
    .pdca-copy-in-…`, through `self.fail`, so an assertion and not an error).
  - `test:470`: the forged subtest gets `_hold_before_do`'s line, not "can no longer be written
    to"; the seal-only subtest gets the copy-in `PermissionError`.
- Afterwards the worktree is byte-identical to before (the script's restore).

**Against iteration 5's implementation.** This answers the carry-forward's real question: does
the test bind what iteration 5 got wrong? I put `v5 leaves.py` in place and ran the same
runner on a scratch bundle (`.cache/v6/against-v5/`). Its green leg is the new test against
iteration 5. Then I restored the file (`cmp` OK). Log: `.cache/v6/against-v5.log`.

- Result: `Ran 32 … FAILED (failures=9)`.
  - `test:375`: `'COMPLETE' != 'PLANNED'`, the finding itself.
  - `test:447`: `brief.md was not put back byte-identical` (iteration 5 left `…forged\n`).
  - `test:413`: `[] != [493, 365]` (no-verdict subtest: iteration 5 never opened the bundle) and
    the new clause.
  - `test:520` and the four `test:588` shapes: the new clause.
- The reopen-denied cell `test:470` passes on iteration 5, as it should: it pins the fallback,
  which keeps iteration 5's wording.

**Mutations** (`.cache/v6/mutate.py`, logs `.cache/v6/mutate.log` and `mutate-2.log`). Each
mutation removes one mechanism and runs the module through `run-verify.sh` under `timeout`.
Then `leaves.py` is restored from `.cache/v6/leaves-v6.py` (`cmp` OK after every run).

| Mutation | Result | Caught by |
|---|---|---|
| M1 never open the shut bundle | killed | `test:375`, `:413`, `:447`, `:499`, `:520`, `:588` |
| M2 never set the mode back | killed | `test:375`, `:413`, `:447`, `:520`, `:588` |
| M3 "Do NOT trust" even once opened (`shut`) | killed | `test:375`, `:413`, `:447`, `:520`, `:588` |
| M4 no pre-open listing probe | killed | `test:520` |
| M5 discard the verdict outside the open block | killed | `test:413`, `:447`, `:588` |
| M6 open even a bundle not shut (no `shut` guard) | survived | by design, see below |
| M7 say "set back" without reading the mode | killed | `test:499` |
| M8 drop the fallback's trigger (`(shut and not opened)` → `False`) | killed | `test:470` (seal only) |
| M9 read the state inside the open block | killed | `test:588` (unsearchable) |
| M10 drop the not-opened fallback in `unlisted_now` | survived | by design, see below |

**The two survivors.**

- **M6.** The `shut` guard only differs from `_opened_to_owner`'s own check where the owner's
  mode bits and the driver's access disagree: the driver runs as euid 0, so `os.access` says
  writable while the owner bits lack `w`. `_modes_bind` skips root because modes do not bind
  there. Without the guard, that host gets `opened` with `sealed` and `unlisted` both false,
  so the clause would read "could not be  after it". The guard keeps the clause meaningful, and
  it never changes the mode of a bundle the driver can list and write. Dropping it means
  `opened = was is not None and shut` instead: the same size, and less direct.
- **M10.** It differs only when the pre-open listing fails and the audit's listing a moment
  later succeeds, with nothing opened in between: a race (a process the sizer left, #977's
  class). It keeps a shut, unopened bundle named on the line, so the line never reads "…than
  its verdict (sizing.json): . None of it is evidence". There is no deterministic way to stage
  that race offline.

**T2** (`run-docs-check.sh`, log `.cache/v6/t2-final.log`, final tree): `docs lint clean,
site render + link audit clean`, 76 pages.

**C5** (`run-prod-path.py`, log `.cache/v6/c5-final.log`, final tree): `1 added driver-suite
test(s) import the production package 'pdca_harness'`.

**T3** (`run-suite.sh`, `timeout 2400`, logs `.cache/v6/t3.log` and `t3-final.log`): see "T3
result" at the end of this file.

## Refute-your-own-test

**(a) Genuine red? Yes.**

- With the fix reverted (main), 29 of 32 cells fail on assertions only. There are 0 errors and
  0 load failures, and the 3 that pass are the controls.
- The flipped cell fails on main and on iteration 5 with `'COMPLETE' != 'PLANNED'`, the exact
  finding.
- The new `brief.md` cell fails on iteration 5 on byte-identity.
- 8 of the 10 mutations are killed, each by the cell aimed at it.

**(b) Production path? Yes.**

- Every `_Case` cell calls the real `driver.advance`. That runs
  `plan_policy.evaluate(before_do=True)`, then `leaves.run_sizer`, `_sizer_pass` and `_invoke`,
  which spawns a real `sh -c` with the bundle as its working directory.
- Only the builder process (`_invoke_leaf_resilient`) is faked, as in
  `test_evidence_provenance`.
- `_after_sizer`, `_opened_to_owner`, `_discard_verdict`, `_scrub_planted` and `_Hold.settle`
  are never stubbed.
- `_mode_kept` models a host: it denies `os.chmod` on the one bundle path. The separate sizer
  process is not affected by it.

**(c) Fixture includes the fault? Yes.**

- The sizer process itself writes the forged set (a passing `check-gates.json`, an accepted
  `SUMMARY.md`, a `patch.diff`) and appends to `brief.md`.
- It seals the bundle with a real `chmod 555 .`, `chmod 300 .` or `chmod 600 .`.
- The state is read by the real `state.state` while the bundle still has the mode the sizer
  left.

## Rejected alternatives, with their cost

1. **Keep `_discard_verdict`'s own reopen as well.** That keeps 6 lines (v5 `:2824-2829`) and
   2 dict entries over 5 lines (v5 `:2904-2908`) that can never fire: inside the outer block
   the bundle already has every owner bit, so the inner `_opened_to_owner` yields `None`.
2. **Read `now` inside the open block.** The cost is the same (2 lines moved). I rejected it:
   for `chmod 600 .`, the line would say "reads PLANNED" with no warning, while every later
   reader (`pdca status`, `flow`) reads that sealed bundle as UNPLANNED (3.12+), or fails to
   read it (3.11). M9 pins the choice.
3. **Audit unopened first, and open only if something needs taking out.** That costs about 10
   more lines (two audit passes, or a re-audit after opening). It also cannot work for
   `chmod 600 .` / `chmod 300 .`: those bundles cannot be audited at all until opened. It is
   also not what the carry-forward specified ("a single `_opened_to_owner(d)` block").
4. **Restore the launch mode instead of the sizer's.** The carry-forward says "set the mode
   back as the sizer left it". It also keeps the next beat refused by `_sizer_hold` until a
   human has looked.

## Residuals, for the human

- **T5 from iteration 5's review, deliberately NOT addressed.** The finding: once the reopen is
  denied and access is later restored, an undiscarded verdict is reused. The carry-forward
  says "ONE finding only … No other changes", so this round leaves it alone.
  - The path is unchanged. With `os.chmod` denied on the bundle, a verdict the sizer left
    behind `chmod 600 .` stays "unseen". `_verdict_reusable` keeps it out of the cache only
    while the bundle stays unwritable.
  - `test:640` covers only the still-denied beat.
  - A sizer cannot make that host itself. It runs as the driver's user, so if it can `chmod`
    the bundle, so can the driver. The case needs a host policy that denies `chmod` to the
    driver alone.
- **The opening window is wider than in iteration 5.** It now spans the audit, the take-out,
  the put-back and the verdict removal, where it used to be one rename and one unlink. A
  background process the sizer left could write into the bundle after the audit and before the
  mode is set back. That is #977's class ("A process the builder leaves running can plant or
  change a file after the last check", `docs/04-do.md`). The mode is set back in a `finally`,
  so a Ctrl-C there sets it back too.
- **A shut bundle stays shut.** It is set back as the sizer left it, and the next beat is
  refused by `_sizer_hold` ("cannot write to the bundle" / "cannot list the bundle") until
  someone opens it. The line says so ("Once the bundle can be listed and written to again…").
- **Unchanged from iteration 5:**
  - the P3 "a second audit routine" note from the iteration-4 advisory review;
  - a bundle made MORE permissive (#977);
  - plants under a pattern name in a bundle that cannot be listed even once opened;
  - #1038 (other bundles), `_sizer_key`, the Plan and Check readers of `sizing.json`;
  - the `release/0.59` backport, a separate cycle;
  - `deferred-findings.json`, which stays the human's.

## Commit-ready

- The target's `.pre-commit-config.yaml` holds only the secret guard: the machine-local-path
  block and two gitleaks scans. No formatter or linter is configured.
- `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` (local 8.21.2; the hook pins
  v8.30.1) exits 0 on each touched file and on `patch.diff`.
- No touched path matches the machine-local regex.
- `git diff --check` is clean, and the new file has no whitespace errors.
- No added line is over 99 columns; base has lines up to 110.
- `patch.diff` was built on a scratch index (`GIT_INDEX_FILE=.cache/v6/idx`, `read-tree 7bd3061`
  plus the three paths), so the worktree's own index is untouched. It applies to `7bd3061`.
- No template counterpart is needed: `docs/04-do.md` has no rendered copy, and no config key is
  added.
- I did not run `pre-commit` itself. It installs hook environments under `~/.cache`, outside
  this cycle's roots.

## Housekeeping

- Every scratch file is in the worktree's git-ignored `.cache/v6/`:
  - logs: `c4-final.log`, `t2-final.log`, `c5-final.log`, `t3-final.log` (the final tree);
    `c4.log`, `t2.log`, `c5.log`, `t3.log` (the same before the last docs-only reflow);
    `against-v5.log`, `mutate.log`, `mutate-2.log`;
  - tools: `mutate.py`;
  - copies: `leaves-base.py`, `leaves-v5.py`, `leaves-v6.py`, `test-v5.py`;
  - scratch indexes and bundles: `idx`, `idx-v5`, `idx-verify`, `mut/`, `against-v5/`.
    `idx-verify` is `7bd3061` with the bundle's `patch.diff` applied. Each file it yields is
    byte-identical (`cmp`) to the worktree's and to the bundle's test copy.
- The test is also at the brief's path in the bundle (`template/tests/test_sizer_provenance.py`).
- Nothing was written outside the harness roots, and nothing was pushed.

## T3 result

`engine/scripts/run-suite.sh` (`timeout 2400`). I ran it twice: before the last docs reflow
(`.cache/v6/t3.log`) and on the final tree (`.cache/v6/t3-final.log`). Both runs give the same
result:

- `PDCA-EVIDENCE: root suite FAILED (rc 1), driver suite FAILED (rc 1)`.
- **Driver suite:** `Ran 3810 tests … FAILED (failures=1, skipped=4)`. That is iteration 5's
  3808 plus this round's 2 new cells. The one failure is
  `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  `(family='claude', interactive=True)`: `Lists differ: ['PATH'] != []`.
- **Root suite:** `Ran 52 tests … FAILED (failures=1)`, in `test_render_and_run.test_render_then_slice`.
  Its stderr is the rendered suite's own run, `Ran 3810 tests … FAILED (failures=1,
  skipped=30)`, and that run's only failure is the same publisher test.
- `test_sizer_provenance` runs in both suites (the rendered one through `discover -s tests`)
  and fails in neither. Each suite's only failure is the publisher test.
- That failure is iteration 5's. Iteration 5 re-verified it on base `7bd3061`: the same test,
  the same `['PATH'] != []`. It comes from the root-owned sandbox copy
  `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` (dated Dec 3) on this host. No line of this
  round touches the publisher or sandbox-bin code, and the human ruled these T3 failures known
  and unrelated ("T3 failures are known/unrelated").
- Three driver tests read `docs/04-do.md` (`test_builder_sandbox_claude.py:1986`,
  `test_builder_sandbox_gemini.py:426`, `test_builder_sandbox_gemini_include_dirs.py:533`).
  Each reads only its own `### Where the … builder runs` section, and all three pass on the
  final tree.
