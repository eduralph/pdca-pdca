# Build notes: issue_1127 (flow-hold-publish-of-do-named-sibling), iteration 6

Target `eduralph/pdca-harness @ main`, base `bb9d9ec`. `patch.diff` = the iteration-5 patch
(applied cleanly to the base) plus this round's changes. Every `path:line` below is on the
patched tree (base + `patch.diff`). Test: `template/tests/test_flow_forged_sibling_publish.py`,
39 cells.

| file | +/− (whole patch) | v5 had |
|---|---|---|
| `template/src/pdca_harness/flow.py` | +523 / −57 | +454 / −53 |
| `template/src/pdca_harness/waves.py` | +20 / −1 | +26 / −4 |
| `template/src/pdca_harness/leaves.py` | +25 | +25 |
| `template/src/pdca_harness/queue.py` | +9 / −2 | +9 / −2 |
| `template/src/pdca_harness/config.py` | +9 | +9 |
| `docs/04-do.md` | +23 | +18 |
| test | +1101 | +847 |

## The carry-forward, finding by finding

### 1. A finished id the operator names got no Do-named hold

Cause: `flow_ids` skips a terminal id before `_drive_and_act`, so it was never one of the
`_Holding`'s members. A Do that named it produced no hold line. `holds` then said `"no-pr"`
(publisher for real) or nothing at all (stub).

Fix:
- `flow_ids` passes the ids it skipped as `reported=` (`flow.py:5884-5887`), and
  `_drive_and_act` hands them to `holding.attach(..., reported=reported)` (`flow.py:4994`).
- `_Holding._held` counts them among the bundles it knows (`flow.py:4283-4286`), and
  `_Holding._now` reports one that a naming covers (`flow.py:4314-4316`).
- Its line says "This run skipped it when it began and never drove it. Any earlier line of
  this run telling you to run `pdca publish N` no longer stands" (`flow.py:4342-4351`). That
  advice came from the no-PR hold line `flow_ids` printed at the start.
- `holds.update(holding.reasons())` comes after `_no_pr_holds` (`flow.py:5486-5493`), so
  `"do-named"` replaces `"no-pr"`.

Cells: `AFinishedIdItNames` (test:766-801), a stub-publisher one and a live-publisher one. The
live one also binds `_base_plans(finished=holding.live(finished))` (`flow.py:5137`): wave 1's
`waves.conflict_map` would otherwise read B's brief.

### 2. The late-rewrite guard (#695) failed open for a held bundle the run had folded

Cause: v5 passed `holding.live(accepted)` to `_report_late_rewrites`, so
`integrate.rewritten_carried` never saw B. B's branch was still on the line, and nothing
judged or named it.

Fix: the call passes `held=` (`flow.py:5472-5476`): the carried names the run holds now
(`holding.holds_name`). `_report_late_rewrites` (`flow.py:5514-5554`) lists each such
branch as unchecked, for every head the run itself recorded as taken
(`integrate._takers(carried, bases, line_prs)`: the line's, and each own base's). That is
the shape `rewritten_carried` gives a branch whose fetch failed. It reads nothing of B (no
`publish.json`, no target), and prints on the existing "could not check whether a branch
this run folded onto its line was rewritten since (…)" line, with
`_HELD_UNCHECKED` (`flow.py:5508-5511`) as the cause. `holds[B]` becomes `"unchecked"`, which
fails the run (`cli._results_rc`, `_FAILED_REASONS`) and is written last, so it outranks the
Do-named hold. That ordering is deliberate: a late-check failure has outranked every hold
since #695.

Cells: (d)-sub (test:569-597) and (k) (test:716-737), through `_late_unchecked`
(test:440-448). They assert the reason, the one late line, and "issue_20's published
branch".

**Deviation, for the human:** in (d)-sub the brief's literal (d) wording would give B the
reason `"not checked"`. B's branch is carried on the line, so B ends `"unchecked"` (exit 1).
Its hold line still says "not checked" and "stands", and C keeps `"not checked"`. Finding
2's own remedy ("report B's carried branch as unchecked") asks for exactly this.

### 3. Production hunks that no test could fail

Every hunk was reverted on its own and the module run. A temporary edit was written to the
worktree file and restored in `finally`; the restored tree was checked equal to
`patch.diff` with `cmp`. Results, as {hunk → cells that fail}:

| hunk reverted alone | failing cells |
|---|---|
| `_advance_one` held return `flow.py:956-957` | (d) every bundle held (A's post-beat state read) |
| serial sweep skip `flow.py:996` | 14 (h-cells and more) |
| pooled `eligible` filter `flow.py:1017` | h1 two lanes (B's state read by `_running`) |
| pooled slot check `flow.py:1047-1048` | h1 two lanes (B's beat begun) |
| `_adoptable` covers `flow.py:3809-3816` | h7 named split child |
| `rests_on` refusal `flow.py:4082-4096` | h7 child builds on a named bundle |
| adoption `remaining` filter `flow.py:4100-4101` | h7 child builds on a named bundle (B's brief read) |
| adoption `holding.learn` `flow.py:4104-4105` / `_reschedule(edges=)` | h7 adopted child builds on a named sibling |
| `_now` out-of-run prerequisites `flow.py:4312-4314` | (d), (j) ×5 |
| `_now` reported `flow.py:4314` | finished id ×2 |
| `_held` known set `flow.py:4283-4284` | 8 |
| `_held` archived copy `flow.py:4286` | (j) archived ×2 |
| `_drive_wave` `live()` `flow.py:4516` | 15 |
| stranded: candidates `flow.py:4723` / covers `flow.py:4739` | h7 planted split / h7 named child (`pdca flow 80` line, 80's state read) |
| `wave = holding.live(wave)` `flow.py:5131` | 9 |
| `_base_plans` built `flow.py:5136` | (d)-sub, (k), (k) conflict |
| `_base_plans` finished `flow.py:5137` | finished id, live |
| `_base_plans` bundles `flow.py:5138` | h6, (d)-sub, (k), (k) conflict |
| `_runnable` conflict map `flow.py:5151` | (k) conflict (wave 2 added for this) |
| adoption `live(runnable)` `flow.py:5263` / `complete` `flow.py:5269` | 15 each |
| `unpublished(live)` `flow.py:5358` | (d)-sub, (k), (k) conflict |
| fold `live(accepted)` `flow.py:5376` | (d)-sub, (k) |
| sweep `live(bundles)` `flow.py:5418` | 20 |
| results `_state_or_unreadable` `flow.py:5423-5425` | 20 |
| Act skip `flow.py:5427-5441` | (l) |
| conflict report filter `flow.py:5449-5450` | (k) conflict |
| no-PR filter `flow.py:5458-5460` | (d)-sub, (k), (k) conflict |
| late `live(accepted)` `flow.py:5472` | (d)-sub, (k), (k) conflict |
| late `held=` / held code `flow.py:5474-5476`, `5548-5554` | (d)-sub, (k) |
| holds order `flow.py:5486-5493` | finished id live, (k) conflict |
| `flow_ids` `reported=` `flow.py:5887` | finished id ×2 |
| `compute_waves` levelling `learn` `flow.py:5025-5026` | 11 |
| `waves.py:399-400` out-of-batch prereq edges | (d), (j) ×5 |
| `waves.py:415-416` conflict edges | (f) partner by edge |
| `queue.py:41-42` `only` | 26 |
| `leaves.py:7504` `_tell_run` at the retry check | (b) |
| `leaves.py:7567` `_tell_run` after the builder | 34 |

How the formerly unbound ones are now bound:
- **Read-spies** (test:239-270, 308-320). From the end of the beat whose Do named something
  (the first `flow._isolate(…, "build/check", …)` to return after the planting builder
  ended), every `state.state(d)`, `brief.parse_fields(bp)` and `brief.whole_field(bp)` is
  recorded by bundle name. `_driven_no_further` checks those reads too (`READS`,
  test:89, 409-412). The single read the design keeps is the results map's read of a held
  bundle's state (`flow._state_or_unreadable`, patched with `create=True` so the module still
  loads on `main`); it is not counted (`quiet`).
- **A faithful fake fold and own base** (test:358-390). They record what the real ones record:
  `carried[name] = head` (`integrate.py:831`), `held_out` for a bundle `fold_out` names, and
  `merged_heads` per member. Without these, `carried_heads` stays empty, the late check never
  runs, and finding 2 could not be tested.
- **New cells:**
  - (k) conflict, then named (test:739-764).
  - finished id ×2 (test:766-801).
  - h1 with two lanes (test:844-858).
  - h7 child builds on a named bundle (test:972-993).
  - h7 adopted child builds on a named sibling (test:995-1021).
- **Extended cells:**
  - (d) now covers A's reads and issue_90.
  - (d)-sub and (k) now cover reads and the late check.
  - (j) now covers B's own line and holds entry, and B driven no further.
  - h7-child now covers 80 driven no further, and no `pdca flow 80` advice.

Two hunks were removed instead of bound, because no test could ever fail them:
- `_warn_abandoned(holding.live(...))` on the spent-budget path (`flow.py:5179`, back to
  `main`'s code). It is unreachable once a Do has named anything. `_drive_wave` gets
  `max_passes=min(allowance, budget - spent)`, so with `allowance > 0` the budget cannot be
  spent while a later wave remains. With `allowance == 0`, `range(0)` builds nothing, so no Do
  runs and nothing is named. The diff is −2/+1, back to the base text.
- `waves.compute_waves` recorded a conflict edge also for a pair a dependency path already
  orders (v5: a 6-line `first/later` branch). That edge adds nothing: every edge of that path
  is already recorded, either an in-batch prerequisite (`waves.py:399-400`) or a conflict
  edge oriented earlier in the same loop (`waves.py:415-416`). `_Holding._held` propagates
  `resting` through any bundle (`flow.py:4287-4298`), so the later bundle is held through the
  path anyway. This is back to `main`'s `continue`, plus the 2-line record
  (`waves.py:411-416`), and the docstring now says so (`waves.py:374-381`).

### 4. Cell (d): the out-of-run prerequisite under a root named "not checked"

Cause: `_now` iterated members only, so issue_90 reached neither `holds` nor stderr. The v5
cell only asserted `_unchanged("issue_90")`.

Fix: `_now` also reports `outside`, the prerequisites an edge names that are not in the run
(`flow.py:4312-4317`). Their line says "It is not in this run: a bundle the run drives
declares it as a prerequisite, and nothing more is read of it" (`flow.py:4350-4351`).
They are held by id in `holds`. `cli._results_rc` only reads `holds.values()` for an id not
in `results` (`cli.py:800-805`), so no KeyError. (d) now asserts `holds["90"] == "not
checked"`, its one line with "It is not in this run", and issue_90 driven no further
(test:536-567). The (j) cells assert the same for an active or archived B outside the run.

### Also changed this round

- **Fail closed on a missing hold.** `_drive_and_act` raises if `_holds_do_named` installed
  none (`flow.py:4988-4994`), instead of v5's `_holding(cfg) or _Holding()`. That fallback
  would have run with a hold no Do could tell. This path is unreachable through the
  decorator, and no cell binds it.
- **Act line wording** (`flow.py:5427-5441`). Act is still skipped on *any* naming (fail
  closed). The line now names what was named and says that `pdca act` and a later run's Act
  still read it.
- **`docs/04-do.md:1048-1070`** now also covers: a finished skipped id is held and reported; a
  split child that builds on a held bundle is not adopted; a named child is neither adopted
  nor walked through; the end-of-run check names a held carried branch as not checked (exit
  1); and Act is skipped once anything is named.

## Rejected alternatives (with costs)

- **Finding 2: pass `accepted` unfiltered to `_report_late_rewrites`** (a 1-line change).
  Rejected: `rewritten_carried` → `_fold_candidates` → `_targeted` reads B's `patch.diff`, its
  `publish.json` (the planted one in (k)) and its brief's target. That breaks the hold and
  would judge B's branch by a record A's builder rewrote. The mutation "late live" fails 3
  cells for this reason.
- **Act skipped only when a naming covers an `issue_*` bundle Act would read**, an
  `act_would_read()` helper (about 12 lines). I drafted it and reverted it. Act reads every
  active COMPLETE `issue_*` bundle (`act.frozen_bundles`); any naming, the root included,
  may cover one, and guards fail closed (rubric). The only case the narrower rule would gain
  (a naming that covers no bundle Act reads) needs a cell that is green on `main` too.
- **Lanes=2 cell: make X wait on a `threading.Event` set when A's beat ends** (my first
  plan). Rejected because it is nondeterministic. A's refused Do stays PLANNED and is re-run
  in every round in which X progresses. #1038's root record is lstat-based
  (`leaves.py:6765`, `:6821`: mtime/ctime), so each re-run would catch X's concurrent Check
  writes, name X and hold it. A test lock around each beat (5 lines, test:272-277) keeps
  the pool's threads, slots, slot check and eligible filter real, and only keeps two beats
  from overlapping. #1038 itself tells the operator to run unconfined builders serially for
  this reason.
- **Binding `_warn_abandoned`'s filter with a test.** Not possible: the path is unreachable
  after a naming (see above). Keeping it would have been a 1-line filter no test can fail;
  removed.
- **Recording the hold on disk.** Out of scope (brief: persistence). It would also write
  into the named bundle, which the criterion forbids.

## Judgment calls the human should see

- **Sweep scope** (the deferred question from iteration 5). I kept v5's
  `_sweep_quietly(cfg, holding.live(bundles))` (`flow.py:5418`). The sweep reads each
  bundle's brief for the checkouts to reclaim, and nothing of a held bundle is read; `pdca
  sweep` reclaims what it leaves. The read-spies now bind this (20 cells fail with it
  reverted). If you decide the sweep should cover held bundles, those cells need the sweep
  counted as quiet, as the results map is.
- **(d)-sub / (k): `"unchecked"` outranks the hold.** See finding 2.
- **(g), and (i) under `none`, pass both ways by design.** (g) is the control; (i) is the
  no-crash guard.

## Residuals, not fixed (P3)

- A real `integrate.fold` reaching its gone-branch path reads each owner's `publish.json`
  for a message (`integrate.py:2485-2500`, `_owner_tips`), a held bundle's included. It
  takes no decision from it, the read does not go through the spied readers, and the in-run
  folds never hand it a held bundle. Untouched.
- The defensive `except` branches (`_Holding.__call__`, `holds_name`, `covers`, `rests_on`)
  and the RuntimeError above cannot be reached through the public path, and no cell binds
  them.
- The `done` branch of the hold line's wording ("no longer stands", for a bundle accepted
  this run but not pushed) is not told apart by a cell; it is text only.
- Lanes above 1 with several unconfined Dos naming each other's writes is #1038's
  documented limit. The brief puts lanes>1 copy-in out of scope.

## Self-refutation (forced)

- **(a) Genuine red? Yes.** `engine/scripts/run-verify.sh`, the C4 gate, run through the
  project's runner with `PDCA_BUNDLE` set to this output directory and `PDCA_WORKTREE` set to
  the worktree, printed: "PDCA-EVIDENCE: C4 PASS — red without the fix, green with it" (exit
  0). In the red leg (production hunks reverted with `git apply -R`, tests kept), 39 ran and
  36 failed. The 3 that pass are (g) and the two (i) `none` cells, by design. The per-hunk
  table above shows that each hunk on its own also turns at least one cell red. After the
  gate, `git diff HEAD` of the worktree was `cmp`-equal to `patch.diff`.
- **(b) Production path? Yes.** Every cell drives the real `flow.flow_ids` →
  `_drive_and_act` (with the real `_holds_do_named` hold), the real `driver.advance` and Do
  with #1038's check (`_after_builder` / `_siblings_changed` / `_tell_run`), the real Check
  (empty gates, stub reviewer), the real `waves`, `split.accept` and adoption, and the real
  pool for lanes=2. Faked: the builder process (`_invoke_leaf_resilient`, or `_invoke` for
  the retry cell), sign-off (stub), Act (`run_act` recorder), and in live cells the
  publisher, text pre-pass, fold, own base and same-wave check. The fakes record what the
  real steps record, so the production logic around them runs. C5: "1 added driver-suite
  test(s) import the production package 'pdca_harness'".
- **(c) Fixture includes the fault? Yes.** The planting builder really writes into B on
  disk during its run: a forged COMPLETE set, a rewritten brief or patch, a planted
  `publish.json`, decision or lineage. #1038's real walk detects it. Root-not-checked is a
  real EIO fault injected into the walk (`sib._Faults`). The lanes=2 cell runs the real
  `_beat_sweep_pooled` threads. No fixture leaves the named bundle out: it stays in the drive
  set, the batch, `accepted`, `carried` or the finished ids, as each cell needs.

## Gates and hooks run (all through the project's scripts, from the instance root)

- C4 `engine/scripts/run-verify.sh`: PASS (above).
- T2 `engine/scripts/run-docs-check.sh`: "docs lint clean, site render + link audit clean".
- C5 `engine/scripts/run-prod-path.py`: evidence above.
- T3 `engine/scripts/run-suite.sh`: rc 1, from the Do sandbox, not the patch.
  - **Driver suite** (`template/tests`, this module included): 4008 tests ran, with 1 FAIL
    and 1 ERROR. They are `test_leaf_sandbox_install.DoctorNestedUserns.test_real_installed_copy_nests`
    (the host's installed `bwrap` copy is not trusted in this sandbox) and
    `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`
    (`socket(AF_UNIX)` → `EPERM` in this sandbox). Both fail the same way with this patch's
    production hunks reverted (checked; the worktree was restored and `cmp`-equal to
    `patch.diff` afterwards).
  - **Root suite** (`tests/`): 3 errors, all `Permission denied` copying the sandbox's
    placeholder files out of the worktree (`.mcp.json`, `.claude/*`, which are not the
    target's and not in the patch) in `test_render_and_run`, `test_render_cli_name` and
    `test_update_compat`. So the render path, the one CI uses to run this module, could not
    be exercised here. The module runs directly in the driver suite above. Check's own T3
    runs outside this sandbox.
- Target commit hooks (`.pre-commit-config.yaml`): `gitleaks stdin --redact
  --ignore-gitleaks-allow` over each changed file and over `patch.diff` gave rc 0 everywhere.
  The forbid-machine-local-files pattern matches none of the patch's paths. The target has no
  formatter hook. No changed line is over 100 columns.
- CI coverage: `render-check.yml` → `tests.test_render_and_run` runs `unittest discover -s
  tests` in the rendered project, whose `tests/` is `template/tests`. So CI runs this module.

No external dependency was missing. Nothing was pushed, and no PR was opened.
