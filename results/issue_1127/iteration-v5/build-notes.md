# Build notes — issue_1127 (flow-hold-publish-of-do-named-sibling)

Target: `eduralph/pdca-harness @ main`, worktree HEAD `bb9d9ec` (= `origin/main`). Lines
marked *main* are on `bb9d9ec`; every other `path:line` is on the patched tree. The test is
`template/tests/test_flow_forged_sibling_publish.py`, also in this output dir at that path.

## 1. What was wrong, and the invariant restored

#1038 names each bundle under the bundle root that an unconfined Do builder changed outside
its own bundle (or the root itself, "not checked") and refuses that Do. Nothing in the flow
run read those names: on *main* the same `pdca flow` run went on reading the named bundle's
files as its state. It built it (`flow.py:4192` *main*), auto-iterated, settled and signed it
off, counted it as an accepted sibling (`_same_wave_siblings`, `flow.py:330-346` *main*),
adopted children from a lineage planted in it, drafted, published and folded it, and ran Act
over it (`flow.py:5021-5024` *main*).

Invariant restored: **from the moment a Do of the run names a bundle (or the root), the run
takes nothing more from that bundle's files and writes nothing into it.** It is not built,
iterated, settled, signed off, counted, adopted from, drafted, published, folded or merged.
What builds on it is held by the edges the run scheduled with, and no Act runs.

## 2. The change, by file (patched-tree lines)

**How the names reach the run.**
- `template/src/pdca_harness/config.py:14`, `:363-370`: a RUNTIME-ONLY field
  `Config.do_named`, a callable or None (`init=False, repr=False, compare=False`, like
  `defer_settled_rows` above it). It is not a pdca.toml key, so `pdca.toml.jinja` is
  unchanged.
- `template/src/pdca_harness/leaves.py:7099-7117`: `_tell_run()` turns `_siblings_changed`'s
  paths into root-relative names (`issue_7`, `completed/issue_7`, or `""` for the root and for
  anything that cannot be placed). It calls `cfg.do_named(do_bundle, names)`. It never
  raises, so the Do's own outcome stands. It is called at both #1038 check points:
  - `leaves.py:7504`, the retry check, before `_RetryHalt` (cell b);
  - `leaves.py:7567`, in the `finally` once the builder stops, before copy-in or the
    builder's own failure decides how the Do ends (cells a and c).

  So the names reach the run on every exit. That is the brief's "cannot go green from a
  flow.py filter alone".

**The edges the run scheduled with.**
- `template/src/pdca_harness/waves.py:356-357`, `:362`, `:374-381`, `:399`, `:411-419`:
  `compute_waves(..., edges=)` fills, in the same pass over the briefs:
  - every declared prerequisite, from all three fields via `declared_deps`, in the batch or
    not, as `DEPENDS_ON`;
  - each `Conflicts with` pair as `later → first`, `CONFLICTS_WITH`. This covers both the
    name-lower orientation and a pair a dependency path already ordered.

  The conflict loop's behaviour is unchanged. It now records which side went first instead
  of a bare `continue`.

**The hold.** All in `template/src/pdca_harness/flow.py`.
- `:4182-4447`, the hold itself:
  - `_Holding` (`:4197`). It is per-run and in memory only, and it is the `cfg.do_named`
    sink. It is locked (`RLock`), because Dos call it from lane threads.
  - `_naming` (`:4255`) matches the bundle itself, an enclosing path, or the root, compared
    case-blind. For a bundle outside the run it also matches its `completed/` copy.
  - `_held` (`:4271`) closes over the recorded edges, through any node, so an out-of-run
    prerequisite's in-run dependents are held (cell j).
  - `_now` (`:4295`) prints one line per newly held member.
  - Fail-closed: `__call__` records the root if the names can't be read; `holds` and
    `covers` return True on any error.
  - `_holds_do_named` (`:4436`) installs a fresh `_Holding` for each `_drive_and_act` call
    and puts the old value back in `finally`. The only callers are `flow_batch` and
    `flow_ids` (`:5636`, `:5815`), never re-entrant.
- Inside a wave, all lines in `flow.py`:
  - `_advance_one` (`:956`) returns False for a bundle named while its beat ran, so its
    state is not read again;
  - the serial sweep (`:996`), the pooled sweep (`:1017`), and a pooled slot before it
    starts (`:1047-1048`) skip held bundles;
  - `_drive_wave` (`:4491-4497`) re-reads its `live()` view at every step. A Do of this very
    wave can name a sibling, so the same pass must not build (`:4512`), auto-iterate
    (`:4522`), settle (`:4533`), queue (`:4552-4553`), offer, or decide it (`:4596`,
    `:4614`);
  - the accept check's siblings are the live wave only (`checked`, `:4558`, cell h6);
  - the no-progress comparison ignores a bundle held mid-pass (`:4573`).
- Between waves, in `_drive_and_act`: setup at `:4963-4996`; each wave leaves its held
  bundles before anything reads them (`:5101`). The same live filter is applied to:
  - the own-base plans (`:5106`);
  - the conflict map (`:5121`);
  - the budget warning (`:5150`);
  - split adoption (`:5234`);
  - `complete` and with it publish, drafting, merge mode and `accepted` (`:5240`);
  - the stack unpushed check (`:5329`);
  - the fold (`:5347`).

  A bundle pushed in an earlier wave keeps its push, and no later fold carries it (cell k).
- Split children:
  - `_adoptable` (`:3809`) neither adopts nor walks through a child a naming covers. It
    judges by path only, before reading anything.
  - `_adopt_split_children` (`:4078-4105`, `:4145`) does not adopt a child that declares it
    builds on a held bundle. It reads only the child's own brief (`rests_on`). It re-levels
    only the live remainder and learns the new edges.
  - `_warn_stranded_split_children` (`:4702`, `:4718`) reads no held parent or covered
    child.
- End of run:
  - the sweep gets only live bundles (`:5389`);
  - the results map stays TOTAL: a held bundle reports its on-disk state through
    `_state_or_unreadable` (`:5461`), never raising;
  - no Act while any naming stands. One line says so, with the `pdca act log` advice in the
    wording of the existing skip line (`:5397-5407`; *main* `flow.py:842-844`);
  - conflict holds, no-PR and late-rewrite checks skip held bundles (`:5418`, `:5427`,
    `:5439`);
  - `holds` gets `do-named` / `not checked` / `do-named-edge` after the fold, merge and
    no-PR holds, which those reads no longer vouch for, and before a late rewrite
    (`:5456`).

**The rest.**
- `template/src/pdca_harness/queue.py:13`, `:31-42`: `awaiting_signoff(cfg, *, only=None)`.
  A name outside `only` is not read at all. The other callers (`cli.py:1209`, tests) pass
  nothing and are unchanged.
- `docs/04-do.md:1048-1066`: the #1038 limits text is amended with everything the brief
  lists:
  - the hold is for this run only, and nothing on disk records it;
  - a later `pdca flow` skips the bundle as complete, and may advise `pdca publish` for a
    missing PR;
  - `pdca publish <id>` will publish it;
  - no Act while held, but a later `pdca act` or due Act reads it (`act.frozen_bundles`);
  - check it by hand.
- `template/tests/test_flow_forged_sibling_publish.py`: the new module (section 4).

## 3. Alternatives considered (with cost)

- **Carry the names on the Do's exception instead of a callback (rejected).** Leaves would
  have to attach the names at every exit:
  - the copy-in `DoRefused`;
  - the `_RetryHalt` conversions (*main* `leaves.py:7486`, `:7488`, `:7494`, `:7500`);
  - the builder's own failure (*main* `leaves.py:7642` `raise err`), plus an arbitrary
    exception from the builder (cell c raise).

  Flow would then have to dig them out of `_isolate`, which swallows every `Exception`
  (*main* `flow.py:54`, 14 call sites). In the pooled path the names would still have to
  cross from lane threads to the main thread through a shared, locked sink, which is what
  `_Holding` is. The callback costs 34 added lines (`git apply --numstat`): config.py +9,
  and leaves.py +25, which is `_tell_run` plus its two call sites. It reaches every exit by
  construction, because it runs right after the #1038 check, before the Do decides how to
  end.
- **Remove a named bundle from the run's lists (rejected on correctness).** `bundles` feeds
  `results`, which must answer for every id (`flow_ids` docstring, "TOTAL"; `cli._results_rc`
  reads it, `cli.py:754-805`). `accepted` and `wave_of` feed the fold and the
  own-base plans. So each consumer reads a filtered view (`holding.live`) instead. That is
  about 25 call sites in flow.py, each one line.
- **A pseudo-state from `state.state` for a named bundle (rejected).** `state.state` is a pure
  file reader called throughout the package. Overriding it globally would change its
  contract for every caller, and it would leak across runs in one process. No line count:
  the contract change rules it out.
- **A marker file (rejected by the brief).** "Nothing on disk records this hold"; persisting
  is out of scope.
- **Leave the queue and sweep reads in place (considered).** Both were read-only and
  exception-isolated. But the brief says "the run reads no named bundle's brief after
  naming", and both reads were avoidable:
  - the queue: +9/−2 lines in queue.py, one argument in flow.py;
  - the sweep: one argument and a 3-line comment.

  The cost of the sweep change: a target checkout that only a held bundle names is not
  reclaimed by this run's sweep. `pdca sweep` (no bundle list) still reclaims it.

## 4. The test module: design and deviations from the brief

It drives `flow.flow_ids` offline:
- a temp instance beside a local git target (bare origin, clone, `main` pushed);
- every builder the `generic` family (unconfined);
- the builder process faked at `leaves._invoke_leaf_resilient`, or at `leaves._invoke` under
  the real retry wrapper in (b);
- Check real (empty gates, stub reviewer), sign-off the production stub, `lanes = 1`.

It imports only symbols on `main`. The cited fixture module is loaded by path (`importlib`,
as other suites here do), so its cases do not run twice.

Every step B must never reach is a call-through spy recording (step, bundle) in order. Every
byte under B is snapshotted when A's builder ends. Each cell asserts its OWN claim first,
then the generic "driven no further / byte-identical / held" checks.

Deviations and findings:
- **(i) contradicts the brief's premise in the default wave mode.** The brief says "Pre-fix
  the run does not crash here". Under `wave_mode = "stack"` (the default), the reverted run
  DOES raise out of `flow_ids`. The dry fold after wave 0 reads every accepted bundle's
  brief for its target:
  - *main* `flow.py:4980` → `integrate.py:575` → `:283` → `:379` → `publish.py:739` →
    `brief.py:343` → `:125` → `:26`;
  - the error is `UnicodeDecodeError` / `IsADirectoryError`.

  So (i) is split in two:
  - under `none` (no fold), as the brief designed, green on both legs
    (`test_i_an_undecodable…`, `test_i_a_named_brief_replaced…`);
  - under `stack`, red→green (`test_i_in_stack_mode_…`). The fix also removes a crash the
    brief did not know of.

  Each (i) cell fails with a message ("the run stopped: flow_ids raised …"), not an ERROR.
- **(d) root fixture.** It is `WhatCannotBeCheckedAfterwards`'s `_Faults(list_at=B)`, switched
  on inside A's builder as that fixture does, and subclassed to cut the listing short once
  (`_ListingCutShortOnce`, test `:103`). With the fault left on, #1038's own pre-launch check
  refused every later Do. "C and D never built" then passed on the reverted tree for the
  wrong reason (seen on the red leg). One-shot makes the run's hold the only thing keeping
  them unbuilt.
- **(j) `Depends on (merged)`.** With B merely COMPLETE, the existing #647 wait ("not merged
  into main") held C on the reverted tree too, so the cell was red only for the missing hold
  line. B now has a PR record for the target, and `merged._pr_view` (its only `gh` call,
  `merged.py:231`) answers MERGED for that PR alone. Pre-fix, C is built, which is the brief's
  "C (f, j) is built".
- **(h6)** needed a non-final wave. My first fixture left E out of the run, so there was one
  wave, no `_SameWave` (*main* `flow.py:4861-4863`), and a vacuous green on both legs. The
  red leg caught it. Now E (`Depends on: C`) is in the run, and a clean D builds beside C, so
  the accept check is seen to run (`assertTrue(seen)`) and never to be handed B. The clash
  fake clashes only when B is among the siblings.
- **(h7)** needed a real lineage record (`version`, `id`; `split.py:633-662`). The bare
  `{"children": …}` is "no readable children record" and adopted nothing even pre-fix.
- **(b)** counts attempts per Do output dir. Every attempt reruns with the same `kw`
  (`leaves.py:1105-1107`), so a retry reuses its dir. The earlier "one spawn" check was
  counting a later pass's re-drive of A as a retry.
- **(h1-child)**: A's plant writes fixed bytes. The run re-drives a refused A on every pass
  in which another bundle progressed (existing behaviour), so an appending plant changed the
  child's bytes through A's own later builders, not through the run.
- Two read spies were added to the "never again" steps:
  - `target` (`publish._resolve_target`), which publish, the fold and the sweep act on;
  - `§6` (`signoff.open_needs_human`), the queue's read.

  They bind the last two edits; see 5(a).

## 5. Forced self-refutation

**(a) Genuine red? YES.** I ran the C4 gate script itself, `engine/scripts/run-verify.sh`,
with `PDCA_BUNDLE` = this output dir and `PDCA_WORKTREE` = the worktree, under `timeout`.
- Green leg: 33 run, OK.
- Red leg (production hunks reverted with `git apply -R --exclude=tests/* --exclude=template/tests/*`):
  33 run, **30 failures, 0 errors, no load failure**. Verdict
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- The 3 green on the reverted tree are exactly the designed ones:
  `test_g_control…` and the two `none`-mode (i) cells.

Each red's FIRST failing assertion is the cell's own claim (from the red-leg log):

| Cell | First failing assertion on the reverted tree |
|---|---|
| (a), (c) ×2 | B handed to `publish`/`draft` |
| (b) | B published; the no-retry precondition held, #1038's own |
| (d) | C and D built |
| (d-sub), (k) | B handed to a later fold |
| (e) | B's Do spawned |
| (f) ×4, (j) ×5 | C's Do spawned |
| (h1) rewritten brief | B's Do spawned |
| (h1) deleted brief | B handed to the planner |
| (h2) | auto-iterate |
| (h3) | settle |
| (h4) | sign-off batch |
| (h5) ×2 | apply-recorded |
| (h6) | B counted as accepted sibling `[['issue_20'], …]` |
| (h7) | children 60/70 adopted and COMPLETE |
| (h7-child) | `80` adopted |
| (i-stack) ×2 | "the run stopped: flow_ids raised …" |
| (l) | `leaves.run_act` called |

The last two edits each bind on their own. Undoing only the sweep filter: 15 cells fail on
`target`. Undoing only the queue `only=`: 5 cells (h2–h5) fail on `§6`. Both were restored,
and the module is green again.

**(b) Production path? YES.**
- The test calls production `flow.flow_ids` end to end. That includes the real
  `leaves.prompt_for` Do path and its #1038 walk; the refusals print on stderr in every
  cell.
- The changed code (`_Holding`, `_tell_run`, `compute_waves(edges=)`, every `live()` filter,
  `queue.awaiting_signoff(only=)`) is not faked anywhere.
- What is faked:
  - the builder process;
  - `leaves.run_act`, replaced by a recorder (the Act leaf is an interactive session);
  - `merged._pr_view` (gh), only in (j)-merged;
  - in the command-mode cells (h6, d-sub, k) only, the steps that push or ask a host:
    `publish.publish`, `publish.draft_texts`, `integrate.fold`,
    `integrate.build_bundle_base` (it pushes a real branch at `main` and fetches it, so A's
    real worktree resolves its base) and `integrate.same_wave_clash`.
- Every other spy calls through.

**(c) Fixture includes the fault? YES.**
- A's unconfined builder really writes into B's directory on disk during A's Do (forged
  COMPLETE set, rewritten or deleted brief, planted §9 / decision / split / lineage /
  `publish.json`).
- The real #1038 walk detects it and refuses A. B is a member of the run, or in (j) a real
  COMPLETE prerequisite on disk, active or under `completed/`.
- In (k) and (d-sub), B was really accepted, "pushed" and folded in wave 0 before A names it.
- The root case injects the disk fault the cited fixture injects.
- Nothing is curated out: (d) keeps an out-of-run COMPLETE prerequisite (`issue_90`) in the
  tree, and its bytes are asserted unchanged.

## 6. Suites run (project runner, under `timeout`)

All runs below are on the final tree. After each run, `git diff` of the worktree is
byte-identical to `patch.diff`.
- `run-verify.sh` (C4): PASS, as above.
- `run-prod-path.py` (C5): "1 added driver-suite test(s) import the production package
  'pdca_harness'".
- `run-docs-check.sh` (T2): docs lint clean, site render + link audit clean.
- `run-suite.sh` (T3), run twice on the patched tree, the second time after the last
  production edit. Same result both times:
  - **Offline driver suite:** 4002 run; 1 failure and 1 error, both environmental:
    - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`:
      `socket(AF_UNIX)` is EPERM in this sandbox;
    - `test_leaf_sandbox_install…test_real_installed_copy_nests`: the host bwrap trust.

    Both fail identically on the reverted tree (run with only the test file applied).
  - **Root suite:** 56 run; 3 errors, all environmental (`test_render_then_slice`,
    `test_namespaced_cli_name…`, `UpdateCompat.setUpClass`). They `copytree` the worktree and
    hit this sandbox's unreadable `.mcp.json` / `.claude/*` placeholders (EACCES). Check's T3
    runs them in its own environment.
- Docs lint (`docs/publishing/tools/lint_docs.py`): OK.
- Commit hooks: the target configures only gitleaks and the machine-local-file guard
  (`.pre-commit-config.yaml`); there is no formatter or linter. `gitleaks stdin --redact
  --ignore-gitleaks-allow` over every changed file and over `patch.diff`: clean. No touched
  path matches the guard. No private context: no local paths or names in the patch.

## 7. Residuals for sign-off (not hidden)

- **`lanes > 1`**: every brief cell runs `lanes = 1`. The lane paths (`flow.py:956`,
  `:1047-1048`, the locked `_Holding`) are argued, not exercised. The brief allows a Do of B
  already running in another lane to finish and copy in, and the run takes nothing from it.
- **What still reads a held bundle**: only the end-of-run results map (`_state_or_unreadable`,
  `flow.py:5461`), which must report every id. It is fail-closed ("unreadable") and never
  raises.
- **Exit code**: unchanged `cli._results_rc` (`cli.py:754-805`). A naming Do is always
  refused (PLANNED), so such a run exits 1 whatever the holds say. An edge-held dependent
  left PLANNED also counts toward 1, because `do-named-edge` is not in `_UNBUILT_HOLDS`.
  This was left as is: the run already failed.
- **Not persisted (by the brief)**: a later run, `pdca publish <id>` and a later Act read the
  bundle's files as they are. The hold line and docs/04-do.md say so.
- No NEEDS-HUMAN external dependency: git ran locally; `gh` and the network were not needed
  (faked where named above).
