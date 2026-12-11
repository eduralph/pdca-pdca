# Build notes — issue 918 / sizer-writes-before-do-hold (iteration 4)

Target: eduralph/pdca-harness @ main `7bd3061`, worktree `pdca-harness.pdca-wt-l1`.

- `leaves.py:N` means `template/src/pdca_harness/leaves.py` on the patched tree
  (`7bd3061` + `patch.diff`); "base" means `7bd3061` itself.
- `test:N` means `template/tests/test_sizer_provenance.py`.

The design is unchanged from iterations 1–3:

- each sizer pass (first and escalated) gets the builder's listing and hold just before
  launch;
- once the pass stops, however it stopped, it is audited by the builder's rule: what it
  planted is taken out, what it changed is put back, and its verdict is discarded;
- ONE `_refuse` line raises `DoRefused`. That is not a `PolicyHold`, and no new exception
  type is added.

I started from iteration 3's `patch.diff`, applied unchanged to `7bd3061`. I changed only
two things:

- what this round's carry-forward names (items 1–3);
- one more gap of the same class, which I found by probing (item 4).

## Carry-forward (iteration 3) → change → the cell that pins it

### 1. C5: a Do-owned path the driver cannot read at launch was accepted

**Cause.** `_unreadable(before, owned)` leaves out every `_left_to_do` path (base
`leaves.py:3493`, patched `:3856`). That is the builder's rule: its Do paths are replaced
by copy-in from its output directory. A sizer has no copy-in.

- `_sizer_audit` compares fingerprints, and an entry that read `("", "?")` at launch and
  after the pass compares equal.
- So a sizer could unlock the brief's test file, rewrite it and lock it again, unseen.

**Fix.**

- `_sizer_hold` now refuses on `_unreadable(before, [])` (`leaves.py:2625`). With `[]`,
  nothing is left to Do: Do's top-level names and the brief's test paths count too.
- The line comes from `_refuse_unreadable(…, who)` (`:3866-3876`). For the sizer it says
  "could be neither seen nor undone; neither the sizer nor the builder was started".
  "Undone" because Do's paths are taken out, never put back.
- The builder's own line is byte-identical to base (`who="builder"` keeps "put back" /
  "the builder was not started").
- Consequence, stated in the `_sizer_audit` docstring (`:2681-2682`): `before` never holds
  a `?`, so an entry that cannot be read after the pass always differs from launch.

**Cell.** `test_a_do_owned_path_it_cannot_read_stops_them_too` (`test:654`), with two
subtests:

- the test file is `chmod 000`;
- its directory is `chmod 000`.

Each sizer unlocks the path, writes `forged`, and locks it again behind the same mode. The
cell asserts:

- spawns 0 and builder 0;
- the line names `"tests/test_x.py"` and says "neither the sizer nor the builder was
  started";
- the file still holds its launch bytes.

**Red on iteration 3** (its `leaves.py` swapped in):

- the file: `Do was not refused; the bundle reads BUILT`;
- the directory: `PermissionError raised, not DoRefused: … tests/.pdca-copy-in-…`. The
  builder ran and failed at copy-in.

### 2. T5: a verdict the driver could not look up was reported as discarded

**Cause.** `_discard_verdict` began with `os.path.lexists`, which answers `False` to a
denied lookup. With the bundle's search bit gone (`chmod 600 .`), the line said "its
verdict was discarded" while the file survived.

**Fix, part 1: three answers to "is it there".** `_there(p)` (`leaves.py:2634-2646`)
returns:

- `True`;
- `False` for `ENOENT` / `ENOTDIR`: not there, nor can be;
- `None` for any other error: unknown.

**Fix, part 2: report only what was verified.** `_discard_verdict` (`:2763-2780`) looks
the verdict up, takes it out unless it was shown gone, then looks it up AGAIN. It returns
one of four results, each verified:

- `""`: shown gone;
- `"emptied"`;
- `"kept"`;
- `"unseen"`.

**The line for "unseen"** (`:2855-2873`) says each of:

- "whether its verdict "sizing.json" is still there could NOT be seen, so it was neither
  shown gone nor taken out";
- "Do NOT trust";
- "Remove sizing.json by hand before anything else runs on this bundle … once it can be,
  a verdict left there could be taken for one the sizer gave".

**Fix, part 3: never reused while it stays so.** `_verdict_reusable` also requires
`_bundle_writable(p.parent)` (`:2733`).

- A verdict the driver could not look up sits in a bundle it cannot search, so cannot
  write either.
- Once the bundle is searchable again but not yet writable, the cache still passes over
  it. `_sizer_pass`'s pre-launch unlink then refuses the beat (`:2541-2548`).

**Fix, part 4: `blind`.** A `sizing.json` whose lookup is denied is no verdict. It is a
finding of its own (`:2804-2805`, clause `:2826-2828`).

**Cells.**

- `test_a_verdict_the_driver_cannot_look_up_is_never_called_discarded_nor_reused`
  (`test:450`) uses real modes. The sizer copies in a verdict stamped with this brief's
  real cache key (`_forged_sizer`), then runs `chmod 600 .`.
  - Beat 1's line must not say "its verdict was discarded". It must say "could NOT be
    seen" and "Do NOT trust", and name `brief.md`.
  - Then `chmod 500 .`, and beat 2 must be refused before any spawn: spawns 1, builder 0.
  - Finally the file is byte-identical to the forged one: it really survived.
- `test_a_verdict_the_driver_may_not_look_up_is_no_verdict` (`test:489`) covers the
  policy-only shape. `_verdict_hidden` denies `os.lstat` on `sizing.json` alone; no mode
  can show such a denial.

**Red on iteration 3.**

- The first cell: `PermissionError raised, not DoRefused: … .pdca-copy-in-…` at beat 2.
  The cache hit on the forged verdict launched the builder into the `500` bundle. That is
  the "ineligible for reuse" half. The wording half is pinned by mutation M3 below.
- The second cell: iteration 3's audit was clean, and the builder's own pre-launch check
  refused under the builder's name.

### 3. P3: a Do-owned path the sizer removed was reported as "could NOT be put back" plus "Do NOT trust"

**Fix.** `_sizer_audit` sorts each entry that differs from launch by `_there`
(`leaves.py:2696-2712`):

| Lookup now | Entry | Goes to |
|---|---|---|
| `None` (denied) | any | `unseen` |
| `True` | absent at launch | `planted` |
| `False` | absent at launch | no change (see below) |
| `True` | Do's own, or the snapshot | `planted` |
| `False` | Do's own | `went` |
| either | anything else | `changed` (put back) |

- "No change" for an entry absent at launch and still not there: what differs is a
  non-directory above it, under an unowned name.
- `went` (`_SizerAudit`, `:2657-2663`) is a finding in its own right. Its clause is "Do's
  own and there when the sizer started, went while it ran; Do's own files are not put
  back, as the builder writes them anew" (`:2841-2844`).
- `went` is not in the distrust condition (`:2857-2862`). That matches the builder's rule:
  base `_audit_bundle` never counts a missing Do path as changed (base `:3162`).
- `unseen` is named as "can no longer be looked up … neither put back nor taken out"
  (`:2833-2836`), and it IS distrusted.

**Cells.**

- `test_one_it_removed_is_named_as_gone_and_the_next_do_writes_it` (`test:690`). The test
  file and `build-notes.md` are there at launch, and the sizer `rm`s both. The cell
  asserts:
  - both are named, with "went while it ran";
  - the line has neither "could NOT be put back" nor "Do NOT trust";
  - builder 0, PLANNED, no `sizing.json`;
  - then, with a verdict-only sizer: builder 1, BUILT, and the test file is the
    builder's.
- `test_one_it_hid_is_named_as_unseen_not_gone` (`test:712`). The sizer runs
  `chmod 000 tests`. The line says "can no longer be looked up", not "went", and says
  "Do NOT trust". This pins the unseen/went split: without it, a hidden path would read
  as harmlessly gone.

**Red on iteration 3:**

- the first: `'could NOT be put back' unexpectedly found`;
- the second: `'can no longer be looked up' not found`.

### 4. Same class, found by probing: an unreadable `sizing.json` blamed the builder

Iteration 1's carry-forward flagged a refusal that blamed the wrong leaf. Here is the same
shape:

- a sizer that leaves `sizing.json` at mode `000` passed iteration 3's clean audit, since
  it is a regular file of its own;
- `_read_sizing` then gives `None`;
- the builder's pre-launch check (`leaves.py:6732`) refused with "a change the builder
  made to it". The builder never ran.

**Fix.** `odd` now also covers a `sizing.json` the driver cannot open and read
(`_content(…)[0] == "file"`, `:2806-2809`). The clause names the case (`:2829-2832`).

**Cell.** `test_a_verdict_the_driver_cannot_read_is_no_verdict_and_the_sizer_is_named`
(`test:475`). It is red on iteration 3: there the line was the builder's.

### 5. T3: a pre-existing failure, re-verified on base this round

See "T3" below.

## Evidence, through the project's runners

### C4: `engine/scripts/run-verify.sh`

Run from the instance root, with `PDCA_BUNDLE`/`PDCA_WORKTREE` set and `timeout 900`.

- Result: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- Log: `.cache/v4/c4.log`, in the worktree (git-ignored).
- **Green leg:** `Ran 27 tests … OK`.
- **Red leg** (the production hunks reverted): `Ran 27 tests … FAILED (failures=34)`.
  - 0 errors and no `_FailedTest`.
  - 24 of the 27 cells fail. The 3 that pass are the no-false-positive controls, which
    must pass on main:
    - `test:734`;
    - `test:746`;
    - `test:756`.
- Main fails the brief's cells as the brief predicts:
  - (a): `'COMPLETE' unexpectedly found in ('COMPLETE', 'BUILT')`;
  - (b) and (e): `Do was not refused; the bundle reads BUILT`;
  - (d): `'COMPLETE' != 'PLANNED'`.
- Afterwards `git diff` in the worktree is byte-identical to `patch.diff`, so the script's
  restore worked.

### Against iteration 3's implementation

I swapped iteration 3's `leaves.py` into the worktree (base plus `git apply --include`),
ran the module, and restored it, checked with `cmp`.

- Result: `Ran 27 … FAILED (failures=7)`.
- Exactly this round's 6 cells fail (7 with subtests):
  - `test:450`, `test:475`, `test:489`;
  - `test:654` ×2;
  - `test:690`, `test:712`.
- All 20 of iteration 3's cells still pass.

### Mutation check

The tool is `.cache/v4/mutate.py`; the log is `.cache/v4/mutate.log`. It removes one
mechanism at a time, runs the module, and restores the file. The final `cmp` against the
saved copy was OK. Each mutation fails at least one cell:

| Mutation | Fails |
|---|---|
| M1: no launch readability check of Do's paths (`:2625`) | `test:654` ×2 |
| M2: cache reuse without `_bundle_writable` (`:2733`) | `test:450` |
| M3: `_discard_verdict` by `lexists` (iteration 3) | `test:450`, `test:489` |
| M4: the audit's lookup by `lexists` (no `unseen`) | `test:712` |
| M5: a gone Do path sent to the put-back (iteration 3) | `test:690` |
| M6: `blind` not a finding | `test:489` |
| M7: an unreadable verdict is a verdict (iteration 3) | `test:475` |

### Scratch probes, not shipped

`.cache/v4/probe_918.py` ran five sizer scripts. Each was refused, with builder 0:

| Probe | Result |
|---|---|
| `chmod 000 .` | unlisted + sealed + every entry unseen + verdict unseen; "Do NOT trust" |
| `chmod 000 brief.md` | put back, with its launch mode (`664` under this host's umask) |
| `brief.md` swapped for a directory | put back; the unowned `x` left alone |
| the escalated pass plants FORGE + `chmod 600 .` | every forged file named (stuck or unseen); "Do NOT trust" |
| `tests/` replaced by a file | the test path named as gone |

### T2, C5

- **T2** (`run-docs-check.sh`): `docs lint clean, site render + link audit clean` (76
  pages). Log: `.cache/v4/t2.log`.
- **C5** (`run-prod-path.py`): `1 added driver-suite test(s) import the production package
  'pdca_harness'`.

### Related suites

14 modules that touch the changed code ran: `Ran 682 … OK (skipped=2)`.

- the sizer and size-guard modules;
- `test_sizing*`, `test_split`, `test_plan_policy_split_child`;
- `test_evidence_provenance` and `test_do_input_hold`;
- `test_builder_sandbox_claude`, `test_worktree`, `test_revalidate`;
- `test_dependency_guard`, `test_gate_input_integrity`, `test_merge_resume_stranded_prereq`.

Log: `.cache/v4/related.log`.

### T3: `engine/scripts/run-suite.sh`, red on one pre-existing test only

Run from the instance root, with `PDCA_BUNDLE`/`PDCA_WORKTREE` set and `timeout 1800`.
Log: `.cache/v4/t3.log`.

- Result: `PDCA-EVIDENCE: root suite FAILED (rc 1), driver suite FAILED (rc 1)`.
- Both suites fail on the SAME single test, and on nothing else (no `ERROR:` anywhere in
  the log):
  - **Driver suite** (`template/tests`): `Ran 3805 tests … FAILED (failures=1,
    skipped=4)`. The one failure is
    `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
    `(family='claude', interactive=True)`: `Lists differ: ['PATH'] != []`.
  - **Root suite:** `Ran 52 tests … FAILED (failures=1)`. The one failure is
    `test_render_and_run.test_render_then_slice`. Its stderr is the rendered suite's run,
    `Ran 3805 tests … FAILED (failures=1, skipped=30)`, and that run's only failure is the
    same publisher test. The `overloaded_error 529` lines in that stderr are printed by
    passing retry tests; they are not a failure.
  - `test_sizer_provenance` runs in both: the driver suite directly, and the rendered suite
    through `discover -s tests`. So it is in CI too (`render-check.yml` runs
    `tests.test_render_and_run`).
- **Why this is not this patch's failure:**
  - No `+`/`-` line of `patch.diff` names the publisher, `_with_sandbox_bin`
    (`leaves.py:735`, the same line on base) or `sandbox-bin`. The only "sandbox" in the
    patch is the test fixture's `_sandbox_host_problem` stub, mirrored from
    `test_evidence_provenance`.
  - This round I re-ran `tests.test_leaf_workspace_admission` both ways:
    - with base `7bd3061`'s `leaves.py` swapped in (restored after, `cmp` OK):
      `Ran 62 tests … FAILED (failures=1)`, the same test, the same `['PATH'] != []`;
    - with the patch: the same 62 tests and the same 1 failure.
  - **Cause:** this host has a root-owned copy of `bwrap` at
    `/usr/local/lib/pdca-harness/sandbox-bin/bwrap`. That is the
    directory `leaves.py:653` names for issue #950's sandbox copy. So the leaf's PATH has
    that directory prepended and differs from the probe's PATH.
- **The carry-forward's T3 ask** ("confirm runtime on the publish host") stays the
  human's. This Do beat runs on this host, not on the publish host. It was pre-existing
  and NEEDS-HUMAN in iteration 3, and it still is. If the test is meant to hold on a
  host with that copy installed, that is a separate issue about the test, outside this
  brief.

## Refute-your-own-test

### (a) Genuine red? Yes

- `run-verify.sh` reverted the production hunks. 24 of 27 cells then failed (34 failures
  with subtests), on assertions only: 0 errors, 0 load failures. The 3 that pass are the
  controls that must pass on main.
- Main's failures are the defect itself. For example, (a) reads COMPLETE.
- Separately, this round's 6 cells fail against iteration 3's implementation, and each new
  mechanism goes red under its own mutation (M1–M7).

### (b) Production path? Yes

- Every `_Case` cell calls the real `driver.advance`. That runs
  `plan_policy.evaluate(before_do=True)`, then `leaves.run_sizer`, `_sizer_pass` and
  `_invoke`, which spawns a real `sh -c` with the bundle as its working directory.
- Only the builder process (`_invoke_leaf_resilient`) is faked, as
  `test_evidence_provenance._Fake` is. The builder is not under test.
- `_sizer_hold`, `_sizer_audit`, `_there`, `_discard_verdict`, `_verdict_reusable` and
  `_after_sizer` are never stubbed.
- The two injections (`_verdict_stuck`, `_verdict_hidden`) wrap `os` calls for the one
  name `sizing.json`. They model a host policy, not the code.

### (c) Fixture includes the fault? Yes

The sizer process itself does each of these, with real modes:

- `chmod 000 tests/test_x.py` and `chmod 000 tests`, after rewriting the file;
- `chmod 600 .` beside a verdict that carries the real cache key;
- `chmod 000 sizing.json`;
- `rm` of Do's own files.

Nothing is curated out. Spawn counters outside the bundle prove each spawn (0, 1 or 2),
and the surviving verdict is compared byte for byte.

## Rejected alternatives, with their cost

- **Fix `_unreadable` for the builder too**, by dropping its `_left_to_do` exclusion
  (`leaves.py:3862-3863`).
  - That is a 1-line diff, but it changes which entries the builder's
    `_take_hold`/`_do_build_command` refusal covers (`:6732`) for every command-mode Do.
  - The builder's Do paths are replaced by copy-in and judged by `direct`/`stale`.
  - It would need new builder cells in `test_evidence_provenance.py`, and it is outside
    this brief's scope ("Plan-beat leaves …, the Check leaves, and the publisher" are out,
    and the builder's own rule is the peer to mirror, not to change).
  - Raised below as a follow-up.
- **Use `_there` in the unlisted probe too** (`:2691-2692`, `os.path.lexists` today).
  - In a fully inaccessible bundle (`chmod 000 .`) every name the owner table spells out
    (~40) would turn "maybe there", go to `_scrub_planted`, and be named "could NOT be
    taken out". That is a line of names that mostly do not exist.
  - The unlisted clause and "Do NOT trust" already cover that bundle.
  - Cost: 1 line changed, plus ~40 false names per such refusal.
- **Close the "human leaves a refused verdict in place" residual with a durable marker.**
  - Iteration 3 rejected this: no writable place is left in the bundle, and a place
    outside it breaks "state is the files in `results/issue_<id>/`".
  - A stamp the sizer cannot forge would need a secret the same-uid sizer cannot read.
    That changes `_sizer_key` caching, which the brief puts out of scope.
- **Restore the bundle directory's own mode.** Iteration 3 rejected this, unchanged: the
  builder's rule has no such put-back, and the brief's case says "named as not to be
  trusted".

## Residuals, for the human

- **A human who restores access but leaves a refused verdict in place.**
  - If its stamp matches, it is reused.
  - The line says to remove it by hand first. For "kept"/"unseen" it also says why: "once
    it can be, a verdict left there could be taken for one the sizer gave".
  - This needs the human to act against the line.
- **A follow-up candidate, the builder-side analogue of C5** (out of scope; for the human
  to file; Do does not write to the tracker). A Do path unreadable at the BUILDER's launch
  is left out of its `_unreadable` (`:3856`), and two `?` compare equal in its `direct`
  check (`_audit_bundle`). With a configured command sizer, this patch's launch check runs
  first and covers it. Without one (stub, or `size_guard = "off"`), the builder's own check
  does not.
- **A bundle directory made MORE permissive** (`chmod 777 .`) is not audited, by the sizer
  or by the builder. Confining leaves is #977.
- **On Python 3.14** an unsearchable bundle reads UNPLANNED: `Path.exists` answers `False`
  on `EACCES`. The line reports that state and says "Do NOT trust" (sealed). The probe
  above shows it.
- **A FILE where the test path's directory should be.** The next beat's launch check
  refuses with "cannot read ["tests/test_x.py"]", because `_fingerprint` maps `ENOTDIR`
  to `?`. It fails closed, and the builder's copy-in refuses the same bundle too
  (`_dest_refusal`: "is not a directory").
- **Unchanged from iteration 3:**
  - a background process the sizer leaves (#977);
  - plants under a pattern name in an unlistable bundle;
  - the case-insensitive probe trade-off;
  - the out-of-scope items (#1038, `_sizer_key`, the Plan and Check readers of
    `sizing.json`);
  - the `release/0.59` backport, a separate cycle.
- **Deferred findings** (`deferred-findings.json`) stay the human's: overlap with
  #1066/#1089, the citations, and the C1 prior-art confirmation. Items 1–3 there are
  settled by the brief's criterion, which this build follows.
- **The Validation row** ("is detection and repair within one bundle enough for the
  deployed sizer?") is the human's call. This patch audits the bundle and does not confine
  the leaf.

## Commit-ready

- The target's `.pre-commit-config.yaml` has only the secret guard: a machine-local-path
  block and two gitleaks scans. No formatter or linter is configured. Python is `>=3.11`.
- `git diff --check` is clean.
- The longest added line is 99 columns, within the file's own norm; base has lines up to
  110.
- No touched path matches the machine-local regex.
- `patch.diff` applies to `7bd3061` (`git apply --cached --check` on a scratch index).
- gitleaks: see below.
- `docs/04-do.md` has no rendered copy under `template/`, which holds only INTEGRATION,
  fork-discipline and principles. So no template counterpart is needed.

gitleaks (`gitleaks stdin --no-banner --redact --ignore-gitleaks-allow`):

- It exits 0 on each of the three touched files and on `patch.diff`.
- The local version is gitleaks 8.21.2; the hook pins v8.30.1.
- I did not run `pre-commit` itself: it installs hook environments under `~/.cache`, outside
  this cycle's roots.

## Housekeeping

- Every scratch file is in the worktree's git-ignored `.cache/v4/`:
  - logs: `c4.log`, `c4-red.log`, `t2.log`, `c5.log`, `t3.log`, `related.log`,
    `mutate.log`;
  - tools: `mutate.py`, `probe_918.py`;
  - copies: `leaves-v3.py`, `leaves-v4.py`, `leaves-base.py`,
    `leaves-v4-mutate-orig.py`;
  - the scratch index `idx-918`.
- Nothing was written outside the harness roots, and nothing was pushed.
