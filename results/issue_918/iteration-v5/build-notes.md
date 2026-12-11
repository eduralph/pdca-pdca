# Build notes — issue 918 / sizer-writes-before-do-hold (iteration 5)

Target: eduralph/pdca-harness @ main `7bd3061`, worktree `pdca-harness.pdca-wt-l0`.

- `leaves.py:N` means `template/src/pdca_harness/leaves.py` on the patched tree
  (`7bd3061` + `patch.diff`); "base" means `7bd3061` itself.
- `test:N` means `template/tests/test_sizer_provenance.py`; `docs:N` means `docs/04-do.md`.

The design is unchanged from iterations 1–4, as the human's carry-forward asked ("keep this
slice and rebuild"):

- each sizer pass gets the builder's listing and hold just before launch;
- once it stops, however it stopped, it is audited by the builder's rule;
- one `_refuse` line raises `DoRefused`.

I applied iteration 4's `patch.diff` unchanged to `7bd3061` (`git apply --check` clean). I
then changed only what this round's carry-forward names, plus one wording fix of the same
kind it found (item 3).

## Carry-forward (iteration 4) → change → the cell that pins it

### 1. C5: a verdict that could not be discarded became reusable once access returned

**Cause.** In iteration 4, a sizer that left a verdict stamped for this brief and then
sealed the bundle got "kept" or "unseen" from `_discard_verdict`. The verdict could not be
taken out of a bundle with no write bit, nor looked up in one with no search bit.
`_verdict_reusable` kept it out of the cache only *while* it stayed so. Once an operator
opened the bundle, it was a regular writable file of its own, its stamp matched, and
`run_sizer` returned it (`leaves.py:2375-2377`). The sizer, and its audit, were skipped. The
reviewer's `review-cache.log` shows this, and so does my run against iteration 4 below.

**Fix: remove the cause, not guard the reuse.** The verdict is now taken out even from a
sealed bundle.

- `_opened_to_owner(d)` (`leaves.py:2779-2802`) handles the bundle's own mode. If the owner
  lacks any of `rwx` on the bundle directory, it adds them for one block, then sets the exact
  previous mode back in a `finally`. That covers `chmod 555 .`, `chmod 600 .`, `chmod 000 .`
  and the like.
  - A sizer can change the bundle's mode only as its owner, and it runs as the driver's own
    user. So whenever a sizer could seal the bundle, the driver can open it again.
  - It opens nothing when the owner already has `rwx`, or when the mode cannot be read or
    set (a bundle another user owns).
- `_discard_verdict` (`leaves.py:2805-2832`) tries the plain removal first. Only if the
  verdict is still there, or cannot be looked up, does it open the bundle and remove it again
  (`:2824-2827`). Under the opened bundle, `_scrub_planted` takes out any shape: a read-only
  file, a hard link (only this name; the other is untouched), a symlink (only the link), or a
  directory.
- New outcome `"reopened"`, verified rather than assumed: `_mode_of(d) == was` must hold after
  the `finally` (`:2829`). If the mode reads otherwise, the outcome is `"left open"`, so the
  line never claims a set-back it cannot show.
- New line clauses (`leaves.py:2904-2908`):
  - "its verdict was discarded (the driver opened the bundle to itself for that alone, then
    set its mode back as the sizer left it)";
  - or "… and its mode could NOT be shown set back as the sizer left it".
- The bundle's mode is set back as the *sizer* left it, not as it was at launch. So the brief's
  case still holds as written: "The bundle is unlistable or unwritable after the sizer →
  named as not to be trusted, with the state it reads". The `sealed` clause and "Do NOT
  trust" are unchanged, and the next beat is still refused by `_sizer_hold` ("cannot write to
  the bundle") until the operator opens it.

**What still leaves "emptied" / "kept" / "unseen".** Only a host that will not let the driver
open the bundle (`chmod` fails: another user owns it) or will not let it remove the verdict
even then (a policy no file mode shows). A sizer cannot cause either: it cannot `chown`, and
setting policy or immutable attributes needs privileges. For those, iteration 4's handling
is kept unchanged: emptied where possible, `_verdict_reusable` (`leaves.py:2733-2741`), the
"remove it by hand" line, and the honest "could NOT be seen".

**Cells.**

- `test_a_verdict_left_in_a_bundle_the_sizer_sealed_is_never_reused_once_it_is_opened`
  (`test:525`): **the cell the human asked for** ("restores access and advances again"). It
  has four subtests:
  - a read-only file + `chmod 555 .`;
  - a symbolic link out of the bundle + `chmod 555 .`;
  - a hard link + `chmod 555 .`;
  - a plain copy + `chmod 600 .` (unsearchable).

  How each subtest runs:
  - The verdict is stamped with this brief's real `_sizer_key` (`_forged_sizer`, `test:247`).
  - It is ONE script that forges and seals on its first spawn and writes a fresh verdict
    (`confidence: medium`) on later ones (`_first_spawn`, `test:259`). The config, and so
    the cache key, never changes between beats.
  - After beat 1 the test opens the bundle the way an operator would: `chmod 755` the
    bundle and `chmod 644` whatever regular file is left at `sizing.json`. For the hard
    link, it also removes the other name, so the verdict would be a file of its own.
  - Then it advances again.

  What it asserts, the reuse first:
  - spawns == 2 ("the sealed pass's verdict was reused");
  - builder 1, BUILT, and the verdict is the fresh one;
  - no verdict was left after beat 1;
  - the mode was set back as sealed;
  - the forged outside file is byte-identical (nothing written through a link);
  - the line says "discarded … opened … for that alone" and "Once the bundle can be listed
    and written to again", and does not say "by hand before anything else runs".
- `test_a_bundle_made_unwritable_and_nothing_else_stops_do_before_the_builder` (`test:403`)
  is rewritten for the new outcome, so iteration 4's "emptied" assertion is gone.
  - A spy (`_modes_set`, `test:147`) pins the exact modes the driver sets on the bundle:
    `[0o755, 0o555]` with a verdict, `[]` without one, so the bundle is never opened
    needlessly.
  - The next, still-sealed beat is refused by "cannot write to the bundle".
- `test_a_mode_that_could_not_be_set_back_is_never_said_to_be` (`test:440`). The host lets the
  first `chmod` through and refuses the second (`_mode_set_once`, `test:129`). The line must
  say "could NOT be shown set back", never "then set its mode back".
- `test_a_verdict_the_driver_cannot_open_the_bundle_for_is_never_called_discarded`
  (`test:572`): iteration 4's "unseen" cell, kept under the one condition that still
  produces it. `_mode_kept` (`test:113`) makes `os.chmod` fail on the bundle path, as for a
  bundle another user owns. It asserts "could NOT be seen", never "discarded", and no reuse
  while the bundle is unwritable.
- `test_a_stuck_verdict_stamped_for_this_brief_is_emptied_and_never_reused` (`test:498`) gets
  one more beat after the host-policy stub is lifted. The emptied verdict is not reused:
  spawns == 2, refused again.

### 2. T5: only the exact `sizing.json` entry is exempt from the audit

**Cause.** `_sizer_audited` exempted every name whose casefold is `sizing.json`. But
`state.evidence_owners` (`state.py:293-299`) folds case, so a distinct `SIZING.JSON` on a
case-sensitive filesystem is driver-owned. Yet the driver never reads it as the verdict
(`_read_sizing` opens `d / "sizing.json"`). So it was neither audited nor the verdict.

**Fix.**

- `_sizer_audited` is now `name != SIZING_FILE and bool(state.evidence_owners(name))`
  (`leaves.py:2593-2601`).
- `_named_owned`, the by-name probe for an unlistable bundle, uses the same exact rule
  (`:2661`). That is no behaviour change: the owner table spells only `sizing.json`.
- On a case-insensitive filesystem, a verdict a sizer wrote under another case is now
  audited and taken out (fail-closed). The prompt names the exact path
  (`leaves.py:2300`), so an obedient sizer never does that.
- The docstring says all this, and so does the docs paragraph (`docs:910-911`).

**Cells.** `OnlyTheExactVerdictNameIsTheSizers` (`test:649`). Each skips unless the
filesystem tells case apart (`_case_tells_apart`, `test:273`).

- `test:654`: a `SIZING.JSON` written beside a valid verdict is taken out and named, the
  verdict discarded, builder 0, PLANNED.
- `test:666`: a `SIZING.JSON` there at launch and changed by the sizer is put back
  byte-identical and named ("was put back as it was then").

### 3. Same kind, found while re-reading: the re-run clause for a sealed bundle

In iteration 4, a sealed or unlistable bundle with no verdict left ended the line with "A
re-run spawns the sizer again". That was not true while the bundle stayed sealed:
`_sizer_hold` refuses first. Now that "reopened" makes this case the common one, the clause
reads "Once the bundle can be listed and written to again, a re-run spawns the sizer again"
(`leaves.py:2932-2933`). The "kept"/"unseen" hand-removal clause now applies to exactly
those two outcomes (`:2927`, was `elif discarded:`). Pinned at `test:432` and
`test:568-570`.

Docs: the #918 paragraph (`docs:891-928`) now says that the verdict is taken out of a sealed
bundle and the mode set back, and why. It also says which hosts can still leave one, and
that only the exact `sizing.json` is the sizer's.

## Evidence, through the project's runners

### C4: `engine/scripts/run-verify.sh` (instance root, `PDCA_BUNDLE`/`PDCA_WORKTREE` set, `timeout 900`)

- Result: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Log:
  `.cache/v5/c4.log` (git-ignored, in the worktree).
- **Green leg:** `Ran 30 tests … OK`.
- **Red leg** (production hunks reverted, i.e. main): `Ran 30 tests … FAILED (failures=38)`,
  with 0 `ERROR:` and 0 `_FailedTest` lines.
  - 27 of the 30 cells fail. The 3 that pass are the no-false-positive controls in
    `AVerdictOnlyPassIsNoFinding` (`test:887-917`), which must pass on main.
  - Main fails the brief's cells exactly as the brief predicts:
    - (a) `'COMPLETE' unexpectedly found in ('COMPLETE', 'BUILT')`;
    - (b) and (e) `Do was not refused; the bundle reads BUILT`;
    - (d) `'COMPLETE' != 'PLANNED'`.
  - The new C5 cell on main: the builder is launched into the sealed bundle
    (`PermissionError … .pdca-copy-in-…`), and in the unsearchable shape `1 != 2: the sealed
    pass's verdict was reused`. The T5 cells: `Do was not refused; the bundle reads BUILT`.
- Afterwards `leaves.py` is byte-identical to my copy (`cmp`), so the script's restore
  worked.

### Against iteration 4's implementation

This is the carry-forward's own question: does the new test bind what iteration 4 got wrong?
I swapped iteration 4's `leaves.py` in, ran the module, and restored it (`cmp` OK). I built
that `leaves.py` from base plus `iteration-v4/patch.diff` on a scratch index.

- Result: `Ran 30 … FAILED (failures=9)`, each failure on the property it pins:
  - C5 cell: `1 != 2 : the sealed pass's verdict was reused` (read-only, hard link,
    unsearchable) and `the sealed pass's verdict stayed in the bundle` (symlink);
  - T5 cells: `Do was not refused; the bundle reads BUILT` ×2;
  - sealed-bundle cell: `[] != [493, 365]` (no open) and the re-run clause;
  - set-back cell: iteration 4 emptied the verdict instead.
- All 21 other cells pass on iteration 4 as on this build.

### Mutation check (`.cache/v5/mutate.py`, log `.cache/v5/mutate.log`)

Each mutation removes one mechanism, runs the module, and restores the file (`cmp` OK).
All six are killed:

| Mutation | Caught by |
|---|---|
| M1 `_opened_to_owner` never opens | `test:403`, `test:525` ×4 |
| M2 opens but never sets the mode back | `test:403`, `test:525` ×4 |
| M3 casefold exemption again (iteration 4) | `test:654`, `test:666` |
| M4 `elif discarded:` (the "remove by hand" text for a verdict already gone) | `test:403`, `test:525` ×4 |
| M5 open the bundle even when the verdict is already gone | `test:403` (the `_modes_set` spy) |
| M6 say "set back" without reading the mode back | `test:440` |

M5 survived on the first try: with the mode set back, a needless open leaves no trace in the
bundle. So I added the `_modes_set` spy, which records the modes the driver sets on the
bundle path and passes each call through.

### T2, C5

- **T2** (`run-docs-check.sh`): `docs lint clean, site render + link audit clean` (76
  pages). Log: `.cache/v5/t2.log`.
- **C5** (`run-prod-path.py`): `1 added driver-suite test(s) import the production package
  'pdca_harness'`. Log: `.cache/v5/c5.log`.

### T3: `engine/scripts/run-suite.sh` (`timeout 2400`, log `.cache/v5/t3.log`)

I ran it on the final tree. The only edit after the first run was to docstrings: an AST
compare of the two `leaves.py` versions, with docstrings blanked, came out identical. I
re-ran it anyway.

- Result: `PDCA-EVIDENCE: root suite FAILED (rc 1), driver suite FAILED (rc 1)`. Both fail
  on the SAME single test and on nothing else. There are no `ERROR:` lines; the
  `overloaded_error 529` lines are printed by passing retry tests.
  - **Driver suite:** `Ran 3808 tests … FAILED (failures=1, skipped=4)`. That is iteration
    4's 3805 plus this round's 3 new cells. The one failure is
    `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
    `(family='claude', interactive=True)`: `Lists differ: ['PATH'] != []`.
  - **Root suite:** `Ran 52 tests … FAILED (failures=1)`, in `test_render_and_run.test_render_then_slice`.
    Its stderr is the rendered suite's run, `Ran 3808 tests … FAILED (failures=1,
    skipped=30)`, and that run's only failure is the same publisher test.
  - `test_sizer_provenance` runs in both suites (the rendered one through `discover -s
    tests`, which is what `render-check.yml` runs) and fails in neither.
- **Not this patch's failure. Re-verified this round:**
  - with base `7bd3061`'s `leaves.py` swapped in (restored after, `cmp` OK),
    `tests.test_leaf_workspace_admission` gives `Ran 62 tests … FAILED (failures=1)`: the
    same test, the same `['PATH'] != []`. With the patch it gives the same 62 and the same 1.
    Logs: `.cache/v5/publisher-base.log`, `.cache/v5/publisher-patched.log`.
  - This host has the root-owned sandbox copy `/usr/local/lib/pdca-harness/sandbox-bin/bwrap`
    (dated Dec 3), which the leaf's PATH gains, as iteration 4 found.
  - No production `+`/`-` line of `patch.diff` touches the publisher or the sandbox-bin
    code. The one "sandbox" match in the patch is the test fixture's
    `_sandbox_host_problem` stub, mirrored from `test_evidence_provenance`.
  - The human's carry-forward rules these T3 failures known and unrelated ("API overload
    529, publisher PATH, bwrap trust … not build work").

## Refute-your-own-test

### (a) Genuine red? Yes

- The C4 red leg (production hunks reverted, i.e. main): 27 of 30 cells fail (38 failures
  with subtests), on assertions only. There are 0 errors and 0 load failures. The 3 that pass
  are the controls that must pass on main.
- Against iteration 4's implementation, all 9 new or changed assertions fail. The C5 cell
  fails on the reuse itself (`1 != 2: the sealed pass's verdict was reused`), which comes
  first in the cell.
- Each of the six new mechanisms goes red under its own mutation (M1–M6).

### (b) Production path? Yes

- Every `_Case` cell calls the real `driver.advance`. That runs
  `plan_policy.evaluate(before_do=True)`, then `leaves.run_sizer`, `_sizer_pass` and
  `_invoke`, which spawns a real `sh -c` with the bundle as its working directory.
- Only the builder process (`_invoke_leaf_resilient`) is faked, as in
  `test_evidence_provenance`.
- `_opened_to_owner`, `_discard_verdict`, `_mode_of`, `_sizer_audited` and `_after_sizer`
  are never stubbed.
- The new host stubs model a host, not the code: `_mode_kept` and `_mode_set_once` deny
  `os.chmod`, and `_modes_set` only records it and passes it through. Each touches the one
  bundle path and nothing else; the sizer, a separate process, is unaffected.

### (c) Fixture includes the fault? Yes

- The sizer process itself forges a verdict carrying the real cache key for this brief and
  config.
- It seals the bundle with real modes (`chmod 555 .`, `chmod 600 .`, `chmod 444 sizing.json`)
  and real `ln` / `ln -s`.
- The test opens the bundle again with real `chmod` and removes the hard link's other name,
  which is what made iteration 4 reuse the verdict.
- The spawn counter outside the bundle proves the second spawn, and the outside forged file
  is compared byte for byte.
- The T5 cells write a real `SIZING.JSON` on a case-sensitive filesystem.

## Rejected alternatives, with their cost

The brief names an invariant to restore: "No cached verdict from a planting pass ever reaches
the builder". So the deciding question is whether a change removes the cause (the verdict
surviving the refused beat) or only guards the symptom (its reuse).

- **A tombstone record outside the bundle** (e.g. under `<instance>.pdca-do/`). It would be
  written when the verdict could not be discarded, checked in `run_sizer` before reuse, and
  cleared once a pre-launch unlink succeeds.
  - Cost: about 20 production lines and a new path for the docs.
  - It guards the symptom only: the forged verdict stays in the bundle.
  - It is driver state outside `results/issue_<id>/`, against "State is the files in
    `results/issue_<id>/`; nothing is hidden in a database" (instance `CLAUDE.md`).
  - It fails open if the record is lost or cannot be written.
- **An in-bundle stamp the sizer cannot forge** (inode / ctime / HMAC beside the verdict).
  It does not bind: a same-uid sizer can read and write everything the driver can, then seal
  the bundle so the driver cannot replace it. It would also change `_sizer_key` caching,
  which the brief rules out of scope.
- **Never reuse a command-mode verdict.** This changes caching, which is out of scope, and
  pays a model call every beat (`leaves.py:2362-2368`).
- **Make the verdict file writable, then empty it, without opening the bundle.** That is
  about 5 lines, but it covers only the read-only shape:
  - a hard link cannot be emptied without emptying its other name (`ln notes.json
    sizing.json` would empty `notes.json`);
  - a symlink must not be written through;
  - in an unsearchable bundle the file cannot be reached at all.
- **Open the bundle for the WHOLE after-sizer cleanup**, so that stuck plants are taken out
  too and a sealed forged set never reads COMPLETE.
  - Production cost: about 10 lines (compute `sealed`/`unlisted` before opening, then run
    `_sizer_audit` … `_discard_verdict` inside `_opened_to_owner`).
  - It changes 3 existing cells (`test:372`, `test:461`, the unsearchable shape of
    `test:525`) and the docs paragraph.
  - It goes against the brief's explicit case: the unwritable bundle is "named as not to be
    trusted, with the state it reads, mirroring the builder's residual". It also adds a
    second difference from the builder's rule, which has no opening; the advisory review
    already flagged the routines as parallel (P3).
  - The verdict is different in kind from a stuck plant: the driver reads it back *silently*
    to decide whether to skip the sizer, while a stuck plant is named and holds the bundle
    past PLANNED or under "Do NOT trust". So I opened the bundle for the verdict alone. The
    wider opening is a follow-up for the human to decide.

## Residuals, for the human

- **The open window.** While `_opened_to_owner` holds the bundle open (one rename and one
  unlink), a background process the sizer left could write into it. Background processes
  are #977's. The mode is set back in a `finally`, so a Ctrl-C there sets it back too.
- **A host that defeats the opening.** If another user owns the bundle (so `chmod` fails),
  or a policy denies removal even then, the result is "emptied" / "kept" / "unseen" as in
  iteration 4. The line says to remove the verdict by hand, and `_verdict_reusable` keeps it
  out of the cache only while it stays as it is. A sizer cannot produce this host. In the
  far narrower case where such a policy also refuses the *second* `chmod` without a
  removal, the line does not say that the mode was left open (only "reopened" / "left open"
  report the mode).
- **Case-insensitive filesystems.** A sizer that writes its verdict as `Sizing.json` is now
  refused there (fail-closed). The prompt gives the exact path, so a sizer that follows it is
  unaffected.
- **The wider opening above**, as a follow-up candidate.
- **Unchanged from iteration 4:**
  - the builder-side analogue of the unreadable-Do-path check (out of scope);
  - a bundle made MORE permissive (#977);
  - Python 3.14 reading an unsearchable bundle as UNPLANNED (the line reports that state, and
    says "Do NOT trust");
  - plants under a pattern name in an unlistable bundle;
  - #1038 (other bundles), `_sizer_key`, the Plan and Check readers of `sizing.json`;
  - the `release/0.59` backport, a separate cycle.
- **Deferred findings** (`deferred-findings.json`) stay the human's: the overlap with
  #1066/#1089, the citations, and the C1 prior-art confirmation. Also the P3 "a second audit
  routine" decision from the iteration 4 advisory review.

## Commit-ready

- The target's `.pre-commit-config.yaml` has only the secret guard: a machine-local-path
  block and two gitleaks scans. No formatter or linter is configured.
- `git diff --check` is clean. The longest added line is 99 columns, inside the file's own
  norm (base has lines up to 110).
- No touched path matches the machine-local regex.
- gitleaks (`gitleaks stdin --no-banner --redact --ignore-gitleaks-allow`, local 8.21.2; the
  hook pins v8.30.1) exits 0 on each touched file and on `patch.diff`. I did not run
  `pre-commit` itself: it installs hook environments under `~/.cache`, outside this cycle's
  roots.
- `patch.diff` applies to `7bd3061` (`git apply --cached --check` on a scratch index).
- No template counterpart is needed: `docs/04-do.md` has no rendered copy under `template/`.
  No config key is added.

## Housekeeping

- Every scratch file is in the worktree's git-ignored `.cache/v5/`:
  - logs: `c4.log`, `c4-red.log`, `t2.log`, `c5.log`, `t3.log`, `mutate.log`,
    `against-v4.log`;
  - tools: `mutate.py`;
  - copies: `leaves-base.py`, `leaves-v4.py`, `leaves-v5.py`, `leaves-v5-pre-mutate.py`;
  - scratch indexes: `idx-918`, `idx-check`, `idx-verify`;
  - `patch-verify.diff`: the final diff rebuilt on `idx-verify`, which `cmp` matched
    byte for byte against the bundle's `patch.diff`.
- `.cache/v5/v4tree/` is an empty leftover from a first attempt to build iteration 4's copy:
  `git apply` ignores paths outside its working directory, so it applied nothing. The copy
  was then built on the scratch index.
- Nothing was written outside the harness roots, and nothing was pushed.
