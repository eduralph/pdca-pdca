# Build notes — #921 merge-mode remark round: open and build (stage 1 of #840), iteration 7

Target: eduralph/pdca-harness @ main, built in the worktree off the stacked base
`pdca-integration/main-r779a4b382b38` (HEAD `8268424`, "pdca-integrate: issue_893", the
bundle's `stack-base-tip`). "new `file:line`" is a line in the patched tree; "v6 `file:line`"
is a line in iteration 6's tree (the lines the sign-off cites). Paths are under
`template/src/pdca_harness/` unless shown.

This iteration starts from iteration 6's patch (`iteration-v6/patch.diff`, applied as is; it
applied cleanly to `8268424`) and fixes the two items the human listed at sign-off, in place.
Each has new tests that are red against iteration 6's code. The moved-head wording is
unchanged, as asked. A summary of the whole design is at the end so these notes stand alone.

## What changed (one entry per sign-off item)

1. **A moved or unreadable PR head was routed to auto-iterate.** The round's head-check
   failure row (v6 `gates.py:574-577`) carried `element = "C4"`, so
   `assemble._failed_gating_items` (v6 `assemble.py:804`) tagged it IMPL and auto-iterate
   rebuilt on the same `pinned_head` until the size backstop fired.
   - The gate now marks that row `stops_rebuilds: true` (new `gates.py:580`, comment
     `:566-568`). Its `element` stays `C4`, so the 5/5/1 matrix still files the failed
     verifier under C4 (`gates._assemble_matrix` groups rows by element).
   - `_failed_gating_items` makes a marked row HUMAN whatever its element, and carries the
     mark onto the §6 item (new `assemble.py:812-814`, docstring `:805-807`). The item type
     gains one defaulted field, `NeedsHumanItem.stops_rebuilds` (new `assemble.py:57-62`).
   - `autoiterate.eligible` stops the loop on such an item the way it stops on the size
     backstop's item, by kind (new `autoiterate.py:229-232`). So auto-iterate declines even
     when other IMPL findings sit beside the moved head (see "Calls I made" for why this
     goes past tagging the row HUMAN).
   - `flow._maybe_auto_iterate` names the row on stderr when it declines for it, as it
     already does for the size backstop (new `flow.py:351-364`): "flow: issue_50 — not
     auto-iterating: C4 fix verified FAILED (gating) — PR head moved: <pinned> -> <head>;
     this round is out of date: discontinue it (`pdca signoff 50 --discontinue`) and
     re-run. …". That line carries the way out, so the human gets it at the decline too.
   - Both failures the sign-off names take this path: "PR head moved" and every "PR head
     unreadable" line (`remark_round.head_check`, new `remark_round.py:643-663`), since the
     gate marks any `why` it returns.
2. **Gates ran in place for a live round with no resolvable target.** `for_gate`
   (v6 `worktree.py:669-670`) and `rebuild_for_gate` (v6 `:283-284`) returned "no worktree"
   when `_target` was None, so `gates._run_checks` ran every gate in the instance root.
   - Both now call `_refuse_round_in_place(d, _NO_TARGET)` first (new `worktree.py:681` and
     `:294`), which raises `WorktreeError` for a live round only. `gates._run_checks`
     already turns that into one gating "C4 Verification (worktree mismatch)" fail row and
     runs no gate (`gates.py:375-384`). An ordinary bundle keeps the old fallback.
   - `_NO_TARGET` (new `worktree.py:107-109`) is the reason text `ensure` already used, now
     shared by all three callers (`ensure` at new `:414`).
   - The refusal says "built and gated" instead of "built" (new `worktree.py:102-104`); it
     still contains "never in place", which the iteration-4 test checks.
   - What it fixed, measured on iteration 6's code with the ambient `PDCA_*` variables
     removed (`.cache/it7-probe-in-place-v6-clean.log`): the verifier row failed "PR head
     unreadable: …/no-checkout is not a git checkout", and a T3 suite row beside it RAN
     with no `PDCA_WORKTREE` (in the instance root) and recorded `pass`. With the fix
     (`.cache/it7-probe-in-place-v7.log`): one fail row "issue_50: its target checkout
     cannot be resolved …", and no gate ran.

Docs:
- `docs/07-crosscutting.md` says a failed head check is the human's and stops auto-iterate
  (new `:1143-1145`), and that a live round's gates fail when its target checkout cannot be
  resolved (new `:1165-1166`).
- Its auto-iterate section now lists three stops instead of two (new `:519-543`), with a
  link to the merge-mode text (`#waves-in-execution`).
- `template/pdca.toml.jinja` says the same in the `auto_iterate` comment (new `:72-77`).
- Docstrings in `autoiterate.py` (`:30-40`, `:205-228`, the `write_decision` refusal text
  `:474-476`), `flow.py` (`:311-316`), `remark_round.py` (`:46-52`, `:639-642`) and
  `worktree.py` (`:90-99`, `:281-289`, `:674-675`) match.

## Calls I made (for the human to check)

- **Item 1 goes one step past "report it as HUMAN".** Tagging the row HUMAN alone makes
  auto-iterate decline only when that row is the only IMPL item. If the round's review (or
  another gate) raises one IMPL finding beside it, auto-iterate still rebuilds, every
  rebuild fails the same head check, and the size backstop then advises
  `iterate-plan`/`pdca split`: the same contradiction the review found. Measured with a
  HUMAN-only variant (my fix with the `stops_rebuilds` stop removed from `eligible`,
  `.cache/it7-human-only-mutation.log`): the moved-head and deleted-branch cases pass, and
  the case with a `T3 Runtime — …` review finding beside the moved head rebuilds 3 times
  (`auto-iterate 1/3`, `2/3`). So the row also stops the loop. Cost over HUMAN-only: about 6
  more code lines (the field, the `eligible` condition, the `flow` print condition), plus
  the docs that listed "two stops". If you want HUMAN-only, revert new
  `autoiterate.py:229-232` to the size check alone; the case
  `test_a_pr_head_moved_beside_an_implementation_finding_is_built_once_too` then goes red.
- **The marker is a row key, not text matching.** The size backstop is recognised by its
  text (`size_signal.is_size_item`). For this row I used a structured key, as the codebase
  does for a gate row's kind (`element`, #264): the §6 text is built from the instance's
  own gate label, and a reviewer finding that quotes "PR head moved" must not stop the
  loop.
- **Left alone: the "worktree mismatch" row stays IMPL.** For a live round whose target
  cannot be resolved, the synthetic row `gates.py:380-384` has `element = "C4"`, so with
  auto-iterate on it would write one `iterate-do`. Do then fails closed at `ensure` (new
  `worktree.py:412-415`) before any builder call, as the iteration-4 tests show. The
  sign-off named that mechanism ("which gates.py:377-384 already turns into a gating red"),
  so I did not change it. Marking it too would be about 3 lines (the same key on that row
  when `remark_round.live(bundle)`).
- **Left alone: `rebuild_for_gate` with worktrees off.** Its `not cfg.worktree` branch (new
  `worktree.py:290-291`) still returns None for a live round. Its only caller, `for_gate`,
  refuses that case first (new `:676-678`), so no production path reaches it; the
  docstring says so (`:284-286`). Adding `_refuse_round_without_worktree(d)` there is one
  line if you want it.
- **Left alone: `template/tests/test_autoiterate.py:10`** still says "Exactly two things
  stop the loop" in its module docstring. It describes that file's #264/#409 scope, which
  is unchanged; I did not edit another test file for prose.
- **Noticed while probing (no change):** gate commands inherit the driver's environment
  (`gates._merged_env`), so the test fixture's gate rows see the ambient `PDCA_*`
  variables of whoever runs the suite. My first probe recorded `PDCA_WORKTREE` = this
  build's worktree for a row that ran in place. No assertion in the new tests reads the gate
  environment, and the inherited ones passed in iteration 6's real Check, so I left it.
- **Size.** 245,363 bytes of patch (iteration 6: 221,905), 22 files (`autoiterate.py` is new
  to the patch). This iteration: production +87/−45 lines in 6 files (about 15 of them code,
  the rest comments and docstrings), docs +14/−5, `pdca.toml.jinja` +5/−3, tests +112/−5
  (55 → 59 cases). Added production bytes over the whole patch: about 80 KB (iteration 6:
  about 74 KB by the same count), under the 150 KB split threshold the sign-off used.

## Rejected alternatives, with their cost

- **Report the head check as `unverifiable` instead of `fail`.** About 1 line, and
  `_unverifiable_items` would make it HUMAN. But `unverifiable` does not gate
  (`gates._finalize` counts only `fail`), so Check would read `overall: pass` on a head it
  never tested, against criterion (2) ("the gate fails with 'PR head moved'"). It would
  also not stop the loop beside other IMPL items.
- **Give the row a blank `element`.** About 1 line, and a blank element is HUMAN. But the
  matrix files rows by element, so the failed verifier would leave the C4 cell ("no gate
  configured") and sit outside the 5/5/1. It would not stop the loop either.
- **Match the §6 text in `eligible`, like `is_size_item`.** About the same size as the
  chosen fix, but it ties auto-iterate to the wording of `_failed_gating_items` and
  `head_check`, and any finding that quotes the line would stop the loop.
- **Never auto-iterate a live round.** About 2 lines in `_maybe_auto_iterate`, but a round
  whose delta breaks a test is a real IMPL finding a rebuild on the same head can fix; leg
  (o) relies on rounds being rebuilt on `pinned_head`.
- **Item 2: refuse in `_target` itself.** One place instead of two, but `_target` is also
  read by `path`, `lane_lock` and `stage` (`pdca try`), where None means "nothing to
  show/lock" and raising would change those read-only paths. The sign-off named the two
  branches.

## Tests

Four new cases in `template/tests/test_merge_remark_round_open.py` (59 cases now), plus
three helpers (`_push_onto_the_pr` `:662`, `_head_lost_with_auto_iterate_on` `:668`,
`_built_once_and_handed_over` `:679`) and one `setUp` counter (`:194`). The file still
imports only modules, never a symbol the change adds.

| Item | Case | Red against iteration 6's code because |
|---|---|---|
| 1 | `test_a_pr_head_moved_with_auto_iterate_on_is_built_once_and_handed_over` (`:702`): auto-iterate on, `max_auto_iters = 3`, `max_passes = 6` (the review's probe), someone pushes onto `fix/50` after the round's build, the human discontinues at sign-off. Asserted: one round build, no `iteration-v2/`, no `auto-iterate.json`, no "auto-iterate 1/" and no "size backstop" on stderr or in the round's SUMMARY, one round sign-off, the §6 "FAILED (gating) … PR head moved" row is HUMAN (by the real `collect_needs_human`), and one "not auto-iterating" line naming it and the way out. | 3 round builds (`3 != 1`); the log shows `auto-iterate 1/3`, `2/3`, then the size backstop's `iterate-plan` advice |
| 1 | `test_a_pr_head_moved_beside_an_implementation_finding_is_built_once_too` (`:708`): same, and the round's review raises `T3 Runtime — …`, an IMPL finding. Same assertions, and that finding is the only IMPL item in §6. | 3 round builds; also red under the HUMAN-only variant (see "Calls I made") |
| 1 | `test_a_pr_head_deleted_with_auto_iterate_on_is_built_once_and_handed_over` (`:719`): the PR branch is deleted after the round's build ("PR head unreadable"). Same assertions. | 3 round builds |
| 2 | `test_q_a_live_round_whose_target_cannot_be_resolved_is_never_gated_in_place` (`:1618`, beside the worktree-off test): the round waits for sign-off; a T3 suite row is added beside the verifier; the target checkout is pointed at a path with no git checkout. Asserted: an ordinary bundle's `for_gate` / `rebuild_for_gate` still return the in-place fallback; the round's both raise `WorktreeError` naming "its target checkout cannot be resolved" and "never in place"; `gates.run_gates_dry` gives one gating fail row with that reason, prints "no gate was run", and neither gate row ran; the round's state and record are unchanged. | `WorktreeError not raised` (both reads), and the verifier row says "PR head unreadable … not a git checkout" instead; the probe shows the suite row ran in place |

## Runs

Quick runs used the command the C4 gate itself runs for this test (`cd template &&
PYTHONPATH=src python3 -m unittest tests.test_merge_remark_round_open`), each under
`timeout`. The gates were the project's own scripts from the instance root, each under
`timeout 3600` (the configured `default_timeout_secs`), with `PDCA_BUNDLE` = this bundle and
`PDCA_WORKTREE` = the worktree. Logs are in the worktree's git-ignored `.cache/`.

- **Green:** `Ran 59 tests … OK` (`.cache/it7-file-green.log`). The suites around the
  shared modules I touched (auto-iterate, size signal, gates, worktrees, §6 assembly,
  merge, 18 modules): `Ran 526 tests … OK` (`.cache/it7-shared.log`).
- **Red against iteration 6's code** (this iteration's final test file, iteration 6's
  production files): `Ran 59 tests … FAILED (failures=6)`, exactly the four new cases (the
  item-2 case fails in both subtests and the main body) (`.cache/it7-v6-red-final.log`,
  `.cache/it7-v6-red-final-file.log`).
- **C4** (`engine/scripts/run-verify.sh`, on the final patch): green leg `Ran 59 tests …
  OK`; red leg (every production hunk reverted to the base) `Ran 59 tests … FAILED
  (failures=50, errors=6)`; `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`
  (`.cache/it7-c4.log`). By test method, 52 of 59 are red; the 7 that stay green are the
  same "no round opens" cases as in iteration 6 (f ×2, j ×3, p ×2), which the base also
  satisfies. The worktree was byte-equal to `patch.diff` afterwards.
- **T3** (`engine/scripts/run-suite.sh`): root suite (render + `copier update`) `Ran 52 tests
  … OK`; driver suite `Ran 3040 tests … OK (skipped=2)` (3036 in iteration 6, plus the 4 new
  cases). That covers `test_merge.py`, `test_merge_review_remarks.py` and the flow suites
  (`.cache/it7-t3.log`).
- **T2** (`engine/scripts/run-docs-check.sh`): `docs lint clean, site render + link audit
  clean`, including the new `#waves-in-execution` link (`.cache/it7-t2.log`).
- **C5** (`engine/scripts/run-prod-path.py`): `1 added driver-suite test(s) import the
  production package 'pdca_harness'` (`.cache/it7-c5.log`).
- **Formatter / hooks:** the target configures none (no pre-commit config, no
  `core.hooksPath`, only `.sample` hooks, no Python linter config or CI lint job; neither
  pyflakes nor ruff is installed here). By the repo's own conventions, over the whole patch:
  no added Python line over 100 characters, no trailing whitespace, no tabs; the touched
  modules compile; an AST check finds no unused import in the six touched modules or the
  test file.
- **Patch:** `git diff 8268424` in the worktree, byte-equal to `patch.diff` (sha256
  `08150e7d2bfcaea8…`); `git apply --check` passes on a clean export of `8268424`
  (`.cache/it7-fresh/`). The bundle's `test_merge_remark_round_open.py` is byte-equal to
  the one in the patch.

## Refuting my own test

- **(a) Genuine red? Yes.** With iteration 6's production code (the rejected approach) and
  the final test file, all four new cases fail on their own defect: three rebuilds on the
  same head ending in the size backstop's advice, and a gate read that does not refuse and
  runs the suite row in place. The case with an IMPL finding beside the moved head is also
  red under the narrower "HUMAN tag only" fix, so it pins the loop stop itself. With every
  production hunk reverted (C4's red leg), all four are red as well.
- **(b) Production path? Yes.** The item-1 cases run `flow.flow_ids` → the real
  `merge.merge_wave` and `remark_round.open_round` → the real Do worktree on `pinned_head` →
  the real `gates._run_one` round rung and `head_check` (a real `git fetch` against the bare
  origin) → the real `assemble.assemble_summary` / `collect_needs_human` →
  `flow._maybe_auto_iterate` → `autoiterate.eligible`. The item-2 case calls the real
  `worktree.for_gate`, `worktree.rebuild_for_gate` and `gates.run_gates_dry`. Stubbed, as
  in every earlier iteration: the model leaves (builder, reviewer, sign-off),
  `flow._publish_bundle` (it cuts and pushes to the real bare origin), `publish.draft_texts`
  and `gh`.
- **(c) Fixture includes the fault? Yes.** The PR branch really moves on origin (a second
  clone pushes a commit, new content each time it is called) or is really deleted there
  after the round's build, and auto-iterate is really on with room for more rebuilds than
  the size backstop allows: on iteration 6's code the same fixture rebuilds three times and
  fires the backstop. In the item-2 case the target checkout really is unresolvable (the
  config points at a path with no git checkout), a real non-verifier gate row sits beside
  the verifier, and on iteration 6's code that row really ran in place
  (`.cache/it7-probe-in-place-v6-clean.log`).

## Housekeeping

- Read beyond the brief, as the carry-forward points there: `iteration-v6/patch.diff`
  (applied as the starting point), `iteration-v6/build-notes.md`, `session-carry-forward`,
  `size-signal.json` and the two advisory reviews, for the findings behind the sign-off
  items.
- Temporary local commits (iteration 6's patch, then this iteration's work) kept the work
  safe while I ran iteration 6's code against the new tests. HEAD is back at `8268424`
  with every change uncommitted (`git reset --mixed`; the two new files are intent-to-add
  so `git diff` shows them). Nothing was pushed or opened.
- Scratch work is in the worktree's git-ignored `.cache/`: `it7_probe_in_place.py` and its
  three logs, `it7-fresh/` (a clean export of the base for `git apply --check`), and the
  logs named above (`it7-v6-red*.log`, `it7-human-only-mutation.log`,
  `it7-file-green.log`, `it7-shared.log`, `it7-c4.log`, `it7-t3.log`, `it7-t2.log`,
  `it7-c5.log`). Nothing was deleted; no remove command was run.

## The design (iterations 1–6, with this iteration's changes)

A module, `remark_round.py`, holds the round logic. It imports only `state` and `config` at
load, because `worktree`, `gates`, `merge`, `merged`, `cleanup` and `revert` read it.

- **Trigger** — `flow._drive_and_act`'s merge branch: `merge.merge_wave` gains a `stopped`
  collector so the caller learns the one bundle this call stopped on; only that bundle goes
  to `remark_round.open_round`, with whether this run pushed it and the passes left in the
  run's pool. Dry runs never reach it.
- **Eligibility** — the thread query reads `authorAssociation` (recorded as `association`);
  exactly OWNER / MEMBER / COLLABORATOR count.
- **open_round** checks, in order, before anything moves: rounds on; P's
  `merge-remarks.json` names the `pr_url` of its `publish.json`; non-empty `threads`; a
  collaborator thread; rounds left ("remark rounds exhausted …"); a collaborator id new to
  the record; P pushed this run; `[driver].worktree` on; a pass left; `origin/<branch>`
  fetches (`pinned_head`); that head holds only what this run pushed, with at most the base
  merged in, each merge on it the clean merge of its parents. The reopen snapshots the
  deferred ledger, the plan-advisory record, the round record and `brief.md`, runs
  iterate-do's pre-archive steps and `_archive_iteration`, then writes the record and the
  carry-forward; any failure or interrupt puts every file back.
  `_carry_forward_into_brief` is never called.
- **Build base** — first rung of `worktree._target`: a live round returns `pinned_head`;
  with worktrees off, `ensure` and `for_gate` fail closed, and so does every in-place
  fallback of `ensure`, `for_gate` and `rebuild_for_gate` (the last two this iteration).
- **Builder prompt** — `builder_notice`, from the record.
- **Verifier base** — rung 0 in `gates._run_one`: fetch `origin/<branch>`, fail the row with
  "PR head moved: <pinned> -> <now>; this round is out of date: discontinue it … and
  re-run" or "PR head unreadable: …", else `PDCA_BASE=origin/<branch>`. A failed row is
  marked `stops_rebuilds`: a HUMAN §6 item that stops auto-iterate (this iteration).
- **drift** — target base + each `contribution` archive in order + `patch.diff`; never
  fetches the PR branch.
- **Reply plan** — `assemble.assemble_summary` passes this Check's own §6 rows to
  `record_reply_plan`, which records `verdict` + `reply` per thread and shows them before §9,
  every line-ending character escaped; changed files come from `git apply --numstat -z`, a
  reversed-pass name only for a rename's source.
- **T4** — `cli.contribution_problems` adds `remark_round.reply_problems`; `_contribcheck`
  checks replies before its no-fix return.
- **Holds** — `publish.publish` refuses first; the wave loop names and holds every
  live-round bundle it drove, publishing or not; `_merge_one` refuses before its no-fix
  return; `merged.is_merged` / `merged_into` read a live round as not merged; `_runnable`
  holds its dependents, publishing or not; `cleanup` reports it and `revert` refuses it;
  `pdca signoff` exits non-zero on an accepted or discontinued round; `_merge_way_out` and
  `_terminal_hint` give the round line, any terminal state; a skipped terminal round bundle
  is held as `"round"` in `flow_ids`. An accepted round's line says how the round ends.
- **Auto-iterate** — three stops while IMPL work remains: the size backstop, a
  `stops_rebuilds` row (this iteration), and `max_auto_iters`.
- **Size backstop** — an archive whose §9 is an accept is not a spent round.
- **Config / state / docs** — `[driver].remark_rounds` (warn and fall back to 0, like
  `merge_wait_secs`); `REMARK_ROUND` in `CYCLE_EVIDENCE_ONLY`, `REMARK_RESPONSES` in
  `DOWNSTREAM_OF_BRIEF`; `docs/07-crosscutting.md`, `template/pdca.toml.jinja`,
  `docs/09-configuration-reference.md`.
