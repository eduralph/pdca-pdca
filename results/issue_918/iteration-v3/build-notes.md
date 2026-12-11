# Build notes — issue 918 / sizer-writes-before-do-hold (iteration 3)

Target: eduralph/pdca-harness @ main `7bd3061`, in worktree `pdca-harness.pdca-wt-l0`.
Line numbers refer to the patched tree unless marked "main". Test lines are in
`template/tests/test_sizer_provenance.py`.

Iterations 1 and 2 set the design, and it stays. The sizer's first pass and its escalation
each get the builder's listing and hold just before launch. Once a pass stops, it is
audited by the builder's rule:

- what it planted is taken out;
- what it changed is put back;
- its verdict is discarded;
- ONE `_refuse` line raises `DoRefused`. That is not a `PolicyHold`, and no new exception
  type is added.

I started from iteration 2's patch, applied as-is to `7bd3061`, and changed only what this
round's carry-forward names. I also fixed two gaps of the same kind that I found while
doing so (items 1b and 3d).

## Carry-forward (iteration 2) → change → the cell that pins it

### 1. C5: a bundle that became unwritable launched the builder

The reviewer's spot check was a sizer that ran only `chmod 555 .`. It got no finding; the
builder ran, then `PermissionError` at copy-in.

- **1a. Fix.** `_after_sizer` now counts `sealed = not _bundle_writable(d)` as a finding
  (`leaves.py:2748`). `_bundle_writable` is `os.access(d, W_OK | X_OK)` (`:2594-2596`).
  - The line names it as "the bundle itself … can no longer be written to" (`:2758-2759`).
  - It adds "Do NOT trust that state or this bundle…" (`:2780-2783`).
  - The builder is not started. This follows the brief's case: "The bundle is unlistable
    or unwritable after the sizer → named as not to be trusted, with the state it reads".
- **1b. A gap the same finding exposed.** Take a sizer that leaves no verdict and seals the
  bundle (`chmod 555 .` alone).
  - Beat 1 is refused.
  - Beat 2 has nothing to unlink, so the sizer would run again. The bundle was already
    sealed at that launch, so a "changed since launch" test finds nothing, and the builder
    would be launched into the sealed bundle.
  - Fix: `_sizer_hold` now refuses before launch when the bundle cannot be written to
    (`:2615-2618`). The line says "neither the sizer nor the builder was started", as for
    an unlistable bundle (`:2612-2614`) or an unreadable entry.
  - This is also why the launch record needs no `writable` field: writable at launch is
    guaranteed (`:2748`).
- **Cells:**
  - `test_a_bundle_made_unwritable_and_nothing_else_stops_do_before_the_builder` (`:316`).
    Two subtests: the sizer leaves a verdict, or leaves none. Beat 2 is refused before any
    spawn in both: by the verdict that cannot be removed, or by the bundle itself.
  - `test_an_unwritable_bundle_is_named_with_the_state_it_reads_not_to_be_trusted` (`:285`)
    now also asserts "can no longer be written to".
- **Red on iteration 2's code:** both subtests fail with
  `PermissionError raised, not DoRefused: … .pdca-copy-in-…`. That is the reviewer's
  observation: the builder ran and failed at copy-in.

### 2. C5: when only listing fails, a new owned file was left in place and unnamed

- **Cause.** With the bundle unlistable, iteration 2 probed only the close marker. The
  reviewer's probe was `chmod 300` (enterable, not listable) after writing a new
  `notes.json`.
- **Fix.** `_sizer_audit` now probes by exact path every name the owner table spells out
  (`_named_owned`, `:2628-2633`, used at `:2659-2660`):
  - the table is `state.EVIDENCE_OWNERS`, `state.py:228-281`;
  - glob patterns are skipped, and so is `sizing.json`;
  - the close marker is among the probed names.

  A plant found this way is taken out and named. The comparison against the launch listing
  ignores case (`:2656-2658`). On a case-insensitive filesystem the probe `notes.json` hits
  a launch-time `Notes.json`, and that must not be taken out as a plant.
- **Cell:** `test_an_owned_file_planted_in_a_bundle_made_unlistable_is_still_taken_out`
  (`:346`).
- **Red on iteration 2:** "the planted notes.json was kept".

### 3. T5: a refused pass's verdict was reused on a cache hit when removal failed

- **Cause.** Iteration 2 only named a verdict it could not remove. The next beat's
  `run_sizer` compared the stamp before any refusal check, and a matching `brief_sha`
  returned the planting pass's verdict without a spawn (main `leaves.py:2366-2369`).
- **3a. Fix: make the verdict ineligible on disk.** `_discard_verdict` (`:2718-2727`) first
  tries to take the verdict out. If it cannot, `_empty_in_place` (`:2691-2715`) truncates
  it to zero bytes, which is no verdict (`_read_sizing` → `None`), so no stamp is left to
  match. It only truncates when all of these hold:
  - the entry is a regular file of its own (`lstat`: `S_ISREG`, `st_nlink == 1`);
  - it opens with `O_NOFOLLOW | O_NONBLOCK`;
  - the opened file is the same inode `lstat` saw (`st_dev`, `st_ino`).

  So nothing is ever written into another file. The line says "could NOT be taken out, so
  it was emptied where it is" (`:2775-2776`).
- **3b. Fix: guard the cache hit.** `run_sizer` reads a cached verdict only from a file
  that passes `_verdict_reusable` (`:2373`, `:2683-2688`): a regular file of its own that
  the driver can write, as `_stamp` leaves it. When the driver can neither remove nor
  empty a verdict, it is always one of these:
  - a link;
  - a second name for another file;
  - a file the driver may not write.

  Each fails the guard. The beat then goes to `_sizer_pass`, whose pre-launch unlink
  refuses while that file cannot be removed (`:2539-2546`). The line says "could NOT be
  taken out or emptied", and adds "Do NOT trust".
- **3c. Cells:**
  - `test_a_stuck_verdict_stamped_for_this_brief_is_emptied_and_never_reused` (`:383`):
    - the sizer copies in a verdict whose `brief_sha` equals the real cache key, computed
      by `_forged_sizer` (`:175-185`) with `leaves._sizer_key` from the final config;
    - it also plants `patch.diff`;
    - rename and unlink are denied for `sizing.json`, the same injection style as
      iteration 2 and `test_do_input_hold._failing`.

    The end-result assertions come first: builder at 0 calls, spawns at 1, beat 2 refused.
    On iteration 2 this fails as "Do was not refused; the bundle reads BUILT": the cache
    hit ran Do on the forged verdict.
  - `test_a_verdict_the_driver_can_neither_take_out_nor_empty_is_never_reused` (`:404`) uses
    real modes, POSIX non-root. Each subtest has a matching-stamp verdict plus `chmod 555 .`:
    - a read-only file (`chmod 444`);
    - a symlink out of the bundle;
    - a hard link to a file outside the bundle.

    Each asserts beat 2 is refused, spawns at 1, builder at 0, and that the outside file is
    byte-identical: nothing was written through.
- **3d. Covered too: the sealed bundle with a verdict.** The `left_a_verdict=True` subtest
  of `:316` is the real-mode case where removal fails (the directory is 555) but the file
  is writable, so it is emptied.

### 4. P2 (advisory): `sizing.json` made a link to a Plan file

- **Fix:**
  - `_after_sizer` counts a `sizing.json` that is not a regular file of its own as a
    finding (`odd`, `:2747`; `_own_file`, `:2673-2680`). That covers a symlink, a hard
    link (`st_nlink > 1`), a directory or a FIFO.
  - The discard step renames the link name aside and deletes that name only. The target
    is never touched.
  - Defence in depth: `_stamp` now writes to a fresh unowned `.pdca-stamp-…` file and
    `os.replace`s it over `sizing.json` (`:2268`, `:2500-2515`), so it never writes through
    what is there. The old `write_text` followed links: with `sizing.json → ~/.bashrc` the
    driver would have overwritten that file.
- **Cells:**
  - `test_a_link_to_a_plan_file_is_taken_out_and_never_written_through` (`:439`), subtests
    `ln` and `ln -s`, with `notes.json` = `{"keep": "me"}`. Asserts notes.json is
    byte-identical, sizing.json is gone, a refusal, and builder at 0.
  - `test_a_link_at_sizing_json_is_replaced_not_written_through` (`:458`) is a direct cell
    on `_stamp`, which exists on main.
- **Red on iteration 2:** "Do was not refused; the bundle reads BUILT". The stamp went
  through the link: `{"band": "ok", "brief_sha": …} != {"keep": "me"}`.
- **Side effect:** a FIFO at `sizing.json` is now a finding before anything reads it. On
  main, `_read_sizing`'s `read_text` would block on it.

### 5. Advisory, minor

- `_put_back_said(hold, who=label)` (`:2770`): the escalated pass's put-back clause now
  says "sizer (escalated)", matching the rest of its line.
- `_sizer_prompt(d, cfg)` is back inside the advisory `try` (`:2550`), as on main
  (main `:2515`). A failure building the prompt again falls back to the structural
  estimate. `_after_sizer` runs on that path too and finds nothing.

### 6. Iteration-1 items stay covered

| Iteration-1 item | Cell |
|---|---|
| Rubric snapshot removed | `:504` |
| Rubric snapshot written | `:521` |
| Nested test path through a link | `:541` |
| Plant-then-fail (`FORGE; exit 3`) | `:240` |
| Unreadable-entry wording | `:566` |
| Interrupt | `:249` |

All pass. Main's line for the unreadable entry still differs from the sizer's, so that
cell stays red on main.

### 7. T3

See "T3" below. The failure is pre-existing and host-dependent, and it reproduces on base.

## Rejected alternatives, with their cost

- **Restore the bundle's own mode (`chmod` back) instead of refusing a sealed bundle.**
  - Why not:
    - The builder's rule has no such put-back (docs/04-do.md "What this does not cover
      yet": "only as far as the driver can still read and change that bundle").
    - The brief's case says "named as not to be trusted … no Do this beat".
    - "Apply the provenance rule the builder already has, don't invent a second one."
  - Cost sketch, sizer side (~10 lines):
    - a `mode` field on `_SizerLaunch`;
    - `os.chmod(d, launch.mode)` before the audit in `_after_sizer`, with an `OSError`
      path;
    - a clause naming the put-back.
  - Cost sketch, builder side, to keep one rule: the same in `_bring_in` (`:4096`) and
    `_after_builder_line` (`:4198`), about 8 more lines plus cells in
    `test_evidence_provenance.py`. That changes the builder's behaviour outside this brief.
  - It would also turn "not to be trusted" into "put right", which is a policy call for
    the human.
- **A durable "this verdict was refused" marker that the cache reads.** Removal fails
  almost only when the bundle directory is unwritable, so no sibling marker can be created
  either. A marker outside the bundle breaks "state is the files in `results/issue_<id>/`".
  Emptying in place plus the reuse guard needs no new file.
- **Guard `_read_sizing` itself (`O_NOFOLLOW`, `S_ISREG`) for every reader.**
  - Cost: ~10 lines in `_read_sizing` (`:2310-2323`).
  - It would also change every free reader:
    - `current_sizing` → `cli.py:1030`, `:1036`, `:1070`;
    - `plan_policy.py:165`, at BUILT;
    - the splitter prompt.

    Those are Plan- and Check-side readers the brief puts out of scope.
  - The one reader that gates Do is `run_sizer`'s cache hit, and its guard is one line
    (`:2373`).
- **One audit core shared with `_audit_bundle` / `_audit_known` (advisory P3,
  optional).** The sizer audit differs in four places:

  | | `_sizer_audit` (`:2636-2670`) | `_audit_bundle` (`:3424-3443`) / `_audit_known` (`:3446-3459`) |
  |---|---|---|
  | Check / sign-off files | taken out | `held`, left in place |
  | Do-owned top-level entries | planted | `direct`, judged against copy-in |
  | The wrapper's logs | audited | skipped by `_audited` |
  | Unlisted probe | every spelled-out owned name | close marker only |

  - A shared core needs three switches, e.g.
    `_audit_core(d, before, owned, *, keep_later, do_direct, probe)`. That is about +25 / −20
    lines and three builder call sites changed (`_bring_in`, `_after_builder_line`,
    `_Hold.before_retry`).
  - It puts the builder's tested paths at risk for no behaviour change.
  - Not done. It is a P3 to answer with a follow-up issue, which the human files; Do does
    not write to the tracker.

## Red → green, through the project runner

Command, from the instance root:

```
PDCA_BUNDLE=…/results/issue_918 PDCA_WORKTREE=…/pdca-harness.pdca-wt-l0 \
  timeout 900 ./engine/scripts/run-verify.sh
```

Result on the final `patch.diff`: `PDCA-EVIDENCE: C4 PASS — red without the fix, green
with it`. The log is in the worktree's git-ignored `.cache/c4-918-v3-final.log`.

- **Green leg:** `Ran 21 tests … OK`.
- **Red leg** (production hunks of `leaves.py` reverted): `Ran 21 tests … FAILED
  (failures=27)`.
  - 18 cells fail on assertions; with subtests that is 27 failures. There are 0 errors and
    no `_FailedTest` (load failure).
  - The 3 that pass are the no-false-positive controls (`:587`, `:599`, `:609`), which
    must pass on main.

**Against iteration 2's `leaves.py`.** I swapped it in with `git show` + `git apply
--include`, then restored the file and checked with `cmp` that the worktree diff equals
`patch.diff`. Result: `FAILED (failures=12)`. Exactly this round's cells fail:

| Finding | Cells |
|---|---|
| C5a | `:316` ×2, `:285` |
| C5b | `:346` |
| T5 | `:383`, `:404` ×3 |
| P2 | `:439` ×2, `:458` ×2 |

Every other cell passes on iteration 2, which already had those fixes.

**Mutation check.** I removed one mechanism at a time with the scratch tool
`.cache/mutate-918.py`; the log is `.cache/mutate-918-final.log`. The file was restored
and checked with `cmp` after the run. Each mutation fails at least one cell:

| Mutation | Failing cells |
|---|---|
| M1: no cache-reuse guard (`:2373`) | `:404` ×3 |
| M2: no empty-in-place | `:316` (verdict), `:383` |
| M3: no `sealed` finding | `:316` ×2, `:404` (read-only), `:285` |
| M4: no `odd` finding | `:439` ×2 |
| M5: no by-name probe | `:346` |
| M6: stamp written through `sizing.json` | `:458` ×2 |
| M7: reuse without the `os.access` check | `:404` (read-only) |
| M8: empty without the one-link check | `:404` (hard link) |
| M9: no pre-launch writability refusal | `:316` (no verdict: a second spawn) |

## Refute-your-own-test

- **(a) Genuine red?** Yes.
  - `run-verify.sh` reverted the production hunks. 18 of 21 cells then failed on
    assertions (27 with subtests), with 0 errors and 0 load failures. The 3 that pass are
    controls that must pass on main.
  - Main's failures are the defect itself. For example, (a) gives `'COMPLETE' unexpectedly
    found`, and (b) and (e) give "Do was not refused; the bundle reads BUILT".
  - Separately, this round's 12 failures go red against iteration 2's implementation, and
    each mechanism goes red under its own mutation.
- **(b) Production path?** Yes.
  - Every `_Case` cell calls the real `driver.advance`. That goes through
    `plan_policy.evaluate(before_do=True)` (`plan_policy.py:164`), then `leaves.run_sizer`,
    `_sizer_pass` and `_invoke`, which spawns a real `sh -c` with the bundle as its cwd.
  - Only the builder process (`_invoke_leaf_resilient`) is faked, as
    `test_evidence_provenance._Fake` is; the builder is not under test.
  - The audit, discard, reuse guard and stamp are never stubbed. `:458` calls the
    production `_stamp` directly.
  - Two cells inject OS failures:
    - `:383` wraps `os.rename/replace/unlink/remove` for `sizing.json`;
    - `:249` raises an interrupt after a real spawn.
  - Every permission cell uses real modes, set by the sizer process itself.
- **(c) Fixture includes the fault?** Yes. The sizer process itself really does each of
  these:
  - `chmod 555 .` and `chmod 300 .`;
  - `ln` / `ln -s` of `sizing.json` to `notes.json`, or to a file outside the bundle;
  - `chmod 444 sizing.json`;
  - copies in a verdict whose stamp is the real cache key for this brief and config;
  - plants the forged Check / sign-off / Do set;
  - rewrites or deletes the Plan and driver entries.

  Nothing is curated out. Spawn counters outside the bundle prove each spawn (1, 2, or 0).
  Each "outside" file is compared byte for byte.

## T2, C5, T3 (the project's gate scripts, run on the final tree)

- **T2** (`run-docs-check.sh`): `lint_docs: OK`, `render_site: wrote 76 page(s)`,
  `link audit OK`. Log: `.cache/t2-918-v3-final.log`.
- **C5** (`run-prod-path.py`): `1 added driver-suite test(s) import the production package
  'pdca_harness'`.
- **T3** (`run-suite.sh`): `PDCA-EVIDENCE: root suite FAILED (rc 1), driver suite FAILED
  (rc 1)`. Log: `.cache/t3-918-v3-final.log`. Each suite has ONE failure, the same one, and
  it is not this patch's:
  - Root suite: `Ran 52 … FAILED (failures=1)`. The failure is
    `test_render_and_run…test_render_then_slice`, whose rendered-project suite reported
    `Ran 3799 … FAILED (failures=1, skipped=30)`.
  - Driver suite: `Ran 3799 … FAILED (failures=1, skipped=4)`.
  - 3799 = 3778 other tests + these 21 cells. The skip counts equal iteration 2's.
  - The failure in both is
    `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
    `(family='claude', interactive=True)`, with `Lists differ: ['PATH'] != []`.
  - **It reproduces on base.** I ran `tests.test_leaf_workspace_admission` with base
    `leaves.py` (`git show HEAD:…`), then restored it and checked with `cmp`:
    `Ran 62 tests … FAILED (failures=1)`, same assertion. Log:
    `.cache/base-publisher-env.log`.
  - Cause, from iteration 2's analysis: this host has a root-owned
    `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` (#950), which `_with_sandbox_bin` puts
    on `PATH` for a claude leaf. This patch does not touch that function.
  - The carry-forward's T3 ask ("confirm clean render and offline runs on the publish
    host") is the human's. Per the rubric, this out-of-scope failure needs its own issue.
  - I could not reproduce the review host's `test_leaf_sandbox_install.py:1299` trust
    failure here (that module passes in both runs above).
- I also ran T3 once on the tree before the last two production fixes (items 1b and 3a's
  inode check). It had the same single failure. Log: `.cache/t3-918-v3.log`.
- **Order of the last runs.** After the final T3, T2, C5, mutation and iteration-2 runs,
  one more edit was made: a comment moved one line in `:392-393` of the test. It changes
  no code and no assertion. C4 was then re-run on the final `patch.diff`, with the same
  result (21 OK; red 27 failures, 0 errors), and `patch.diff` was re-checked with
  `git apply --check` and gitleaks.

## Residuals, for the human

- **A verdict that is neither removed nor emptied, yet passes `os.access`.** This needs a
  host that denies the driver in a way `os.access` cannot see: an LSM policy, or a test's
  monkeypatch. A same-uid sizer cannot cause it. It denies only through modes, links and
  file types, and the guard sees all three. The line says "Do NOT trust" and "Remove
  sizing.json by hand first".
- **A human who leaves a refused verdict in place.** If the human makes the bundle and
  the file writable again but, against the line, leaves a refused pass's verdict there,
  it is reused if its stamp matches. No marker can prevent that without a place to write
  one (see "rejected").
- **Plants under a pattern in an unlistable bundle.** Such a plant (`iteration-v*`,
  `check-advisory-*.md`, `plan-advisory-*.md`, `check-*.error.log`, …) cannot be found.
  The line says the bundle could not be listed and is not to be trusted.
- **A case-sensitive filesystem with two names differing only in case.** A new
  canonical-case entry beside a launch-time entry of the same name in another case is taken
  for that entry in the unlistable probe. That is chosen so a case-insensitive filesystem
  never takes a launch-time entry out as a plant. The bundle is still refused and named as
  unlistable.
- **A sizer that leaves a background process.** That process can change the bundle after
  the audit. The builder has the same residual, and confining leaves is #977. The atomic
  stamp at least never writes through what such a process leaves at `sizing.json`.
- **Fail-closed behaviour changes, all limited to a command-mode sizer with `size_guard`
  on:**
  - A bundle the driver cannot write to now refuses before the sizer starts. On main the
    sizer ran, then Do launched the builder and failed at copy-in.
  - A cached `sizing.json` is not reused when it is a link, has a second name, or is not
    writable by the driver. The beat runs one fresh paid sizer pass instead, or is refused
    while the file cannot be removed.
  - `_stamp` replaces the file instead of writing in place. A leftover
    `.pdca-stamp-…` is unowned, so no state.
- **Out of scope, per the brief:**
  - a sizer writing outside its bundle (#1038);
  - confining it (#977);
  - the key `_sizer_key`, which is unchanged;
  - Plan and Check readers of `sizing.json`.
- **Backport:** `release/0.59` is a separate cycle with the same test.
- **Deferred findings** (`deferred-findings.json`) are unchanged from iteration 2's notes:
  - items 1–3 are settled by the brief's criterion, and this build follows it;
  - items 0 (overlap with #1066 / #1089) and 4 (citations) are Plan's and the human's.
- **Validation row** from Check: "is refusing and asking for operator repair enough for
  the deployed sizer?" That is the human's call. This patch audits the bundle and does not
  confine the leaf.

## Commit-ready

- The target's `.pre-commit-config.yaml` holds only the secret guard: a machine-local-file
  path block and two gitleaks scans. No formatter or linter is configured; Python is
  `>=3.11` (`template/pyproject.toml.jinja:10`).
- I did not run `pre-commit` itself, which can install hook environments under `~/.cache`,
  outside this cycle's roots. Instead:
  - `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` exits 0 on each of the
    three touched files and on `patch.diff`. This is gitleaks 8.21.2 locally; the hook
    pins v8.30.1.
  - No touched path matches the machine-local regex.
  - `git diff --check` is clean.
  - The longest added Python line is 99 columns.
  - `patch.diff` applies cleanly to `7bd3061` (`git apply --cached --check` on a scratch
    index).
  - `docs/04-do.md` has no rendered copy under `template/`, which holds only INTEGRATION,
    fork-discipline and principles.

## Housekeeping

Every scratch file is in the worktree's git-ignored `.cache/`:

- logs: `c4-918-v3*.log`, `t2-918-v3*.log`, `t3-918-v3*.log`, `c5-918-v3*.log`,
  `v2-vs-v3-*.log`, `base-publisher-env.log`, `mutate-918*.log`;
- tools and copies: `mutate-918.py`, `leaves-v3.py`, `check.diff`;
- the scratch index `idx-918`.

Nothing was written outside the harness roots, and nothing was pushed.
