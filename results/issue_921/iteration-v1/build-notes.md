# Build notes — #921 merge-mode remark round: open and build (stage 1 of #840)

Target: eduralph/pdca-harness @ main, built in the worktree off the stacked base
`pdca-integration/main-r779a4b382b38` (HEAD `8268424`, "pdca-integrate: issue_893").
Line numbers below are on that base (`8268424`) unless marked "new". The brief cites
plain `main`; the integration base shifts some lines (e.g. the brief's `flow.py:3471-3477`
is `flow.py:3505-3511` here, `merge.py:540-555` is `merge.py:542-555`).

## What the change does

A new module, `template/src/pdca_harness/remark_round.py` (new), holds the round logic,
so the callers only call into it. It imports only `state` and `config` at load time,
because `worktree`, `gates` and `merge` read it (everything heavier is imported where used).

- **Trigger** — `flow._drive_and_act`'s merge branch (`flow.py:3505-3511`; new
  `flow.py:3533-3561`). `merge.merge_wave` gains a `stopped` collector (new
  `merge.py:162-181`), so the caller learns the one bundle this call stopped on; only that
  bundle is passed to `remark_round.open_round`. Dry runs never reach it (`p = None`).
- **Eligibility** — the thread query reads `authorAssociation` (`merge.py:550` → new
  `merge.py:557`) and `_review_threads` records it as `association` (new
  `merge.py:634-639`). `remark_round._eligible` accepts exactly OWNER / MEMBER /
  COLLABORATOR; any other value, a missing one or a non-string is `ignored:
  non-collaborator`.
- **open_round** checks, in order, and only then moves anything: rounds on; P's
  `merge-remarks.json` names the `pr_url` of P's `publish.json`; `threads` is a non-empty
  list; at least one collaborator thread; rounds left ("remark rounds exhausted …" names
  the PR and the open threads); a collaborator id new to the record; `[driver].worktree`
  on; `git fetch origin +refs/heads/<branch>:refs/remotes/origin/<branch>` succeeds
  (its commit is `pinned_head`). Then the iterate-do pre-archive steps
  (`driver._retire_cleared_deferrals`, `driver._carry_plan_advisory_ticks`,
  `driver.py:318`, `:344`), `driver._archive_iteration(d, n, include_brief=False)` with
  `n = driver._next_iteration_no(d)` (`driver.py:361`, `:457`), then the record
  (atomic temp+replace), then the carry-forward block appended to `brief.md`.
  `_carry_forward_into_brief` (`driver.py:369`) is never called.
- **Archive restore** — `_archive_iteration` gets an optional `moved` collector
  (new `driver.py:458`, `:500-503`). On any failure the reopen moves every collected file
  back (last first), removes the empty archive dir, restores the deferred ledger and the
  plan-advisory record it snapshotted before the pre-archive steps, writes no record, and
  the run prints "remark round not opened: … every file it had moved is back" after 838's
  line. A failed record write or carry-forward append is undone the same way.
- **Build base** — `worktree._target` (`worktree.py:76`) gets a first rung (new
  `worktree.py:100-102`): a live round returns `pinned_head`. A record with no usable
  commit returns a ref that resolves nowhere, so `ensure` / `rebuild_for_gate` fail closed
  instead of building on the target base.
- **Verifier base** — `gates._run_one`'s ladder (`gates.py:562`) gets rung 0 (new
  `gates.py:562-587`): for the per-fix verifier row of a live round it fetches
  `origin/<branch>`, fails the row closed with "PR head moved: <pinned> -> <now> (…)" or
  "PR head unreadable: …", else exports `PDCA_BASE=origin/<branch>` (the ref form the
  `Onto` rung uses, so the shipped verifier contract is unchanged). Both shas are at the
  start of the message so they survive the 160-char `path_line` cut. A gate-log file is
  written for the failed row too.
- **drift** — `drift.check_bundle` (`drift.py:73`) for a round bundle uses the target base
  and applies each `contribution` archive's `patch.diff` in order before `--check`ing
  `patch.diff` (new `drift.py:30-49`, `:98-108`). It never fetches the PR branch. Rejected
  archives are never listed in `contribution`, so they are never applied.
- **Reply plan** — `assemble.assemble_summary` (`assemble.py:570`) passes this Check's §6
  rows (from `collect_needs_human`, minus the STANDING Validation row and minus the
  plan-advisory findings; the deferred ledger's rows are added separately and never
  passed) to `remark_round.record_reply_plan` (new `assemble.py:599-607`), which writes
  `verdict` + `reply` into each of the round's thread entries and returns the
  `## Remark round N — reply plan` section, placed just before §9 (new `assemble.py:660`).
- **T4** — `cli.contribution_problems` (`cli.py:1289`) adds `remark_round.reply_problems`
  (new `cli.py:1329-1332`); `_contribcheck` (`cli.py:1242`) checks replies even before
  the publish texts are drafted (new `cli.py:1271-1278`), so a Check-time T4 sees them.
- **Live round holds** — `publish.publish` refuses first thing (new `publish.py:158-167`,
  before the guard at `publish.py:158` and the `--force-with-lease` push at `:314-321`);
  the flow's publish loop skips round bundles before drafting (new `flow.py:3479-3487`);
  `merge._merge_one` refuses a live round before any `gh` call (new `merge.py:788-797`);
  `flow._merge_way_out` returns the round line (new `flow.py:1632-1636`); and
  `flow._terminal_hint` gives the round line instead of `rm -rf` (new `flow.py:2164-2166`).
- **Exit code** — every bundle a run meets with a live round goes into `holds` as
  `"round"` (new `flow.py:3654`, and `flow.py:3943-3944` for a COMPLETE one `flow_ids`
  skips), which makes `cli._results_rc` return 3 when nothing else failed; with Q left
  PLANNED it is 1 anyway.
- **Config** — `[driver].remark_rounds` (new `config.py:397-403`, parse new
  `config.py:771-781`, warn-and-fall-back as `merge_wait_secs` does at `config.py:753-763`).
- **state** — `REMARK_ROUND` in `CYCLE_EVIDENCE_ONLY` (`state.py:183` → new `:193-200`),
  `REMARK_RESPONSES` in `DOWNSTREAM_OF_BRIEF` (`state.py:121` → new `:168-169`).
- **Docs** — `docs/07-crosscutting.md` merge-mode text (after the 838 sentence, new
  `:1111-1132`), `template/pdca.toml.jinja` comment (new `:208-221`, commented
  `# remark_rounds = 0`), one row in `docs/09-configuration-reference.md` (new `:59`).

## Calls I made that the brief left open (for the human to check)

1. **`_merge_one` refuses a live round** (`merge.py:792`). Not in the brief's merge.py
   scope list, but needed for its own invariant "no `gh pr merge` is ever made for P's
   pre-round head". The brief reasons that a COMPLETE P is never driven again; it misses
   one path: the round's sign-off is left undecided (AWAITING_SIGNOFF), a later run
   accepts it, and `merge_wave` would then ready and merge the PR's pre-round head if the
   threads had been resolved by hand. Leg (m) drives exactly that path and asserts no
   `gh pr merge`.
2. **Builder prompt** — `leaves._build_prompt` says "patch.diff — a unified diff against
   the brief's target branch" (`leaves.py:2609`). For a round that is wrong and a real
   builder following it would produce a diff that does not apply on `pinned_head` (the
   gate then fails closed). I appended `_round_notice` (new `leaves.py:2633-2649`), empty
   outside a round so every other prompt is byte-identical (`test_builder_retry` pins
   that and stays green).
3. **T4 reply rules** (my choice; the brief says only "breaks its rules"): every
   collaborator thread of the current round has a reply that is non-empty, one line, and
   at most 500 characters. A missing reply is a T4 failure, so leg (t) (responses missing)
   would fail T4 where T4 runs. I think that is right — #923 has nothing to post otherwise
   — but it is a judgment call.
4. **Missing responses file → every thread `declined`**, even one a §6 row names. The
   brief states both rules; I read the missing-file rule as the more specific one.
5. **Record fields** — besides the brief's `{path, line, author, outdated, status}` each
   entry also has `url` and `round` (which round opened it). `round` is how the reply plan
   and T4 pick the current round's threads; #923 needs `url`.
6. **Stop lines** — when a round opens, the 838 refusal line ("STOP: later waves are NOT
   run; resolve at the PR, then re-run") still prints first, because `_merge_one` prints it
   before the caller knows a round will follow. The next two lines say a round opened and
   then how it ended. Making 838's line round-aware would mean threading round logic into
   `merge._refuse`; I left it.
7. **`round` hold on a skipped COMPLETE id** in `flow_ids` (`flow.py:3943`): changes that
   function's documented contract ("an id skipped here is never held"); docstring updated.
   Without it, `pdca flow P` on an accepted round exits 0.
8. **Exhausted (leg b) is unreachable through the real `_merge_one` in this child**: rounds
   used ≥ 1 implies a live record, and a live record is refused before any merge attempt
   (call 1 above). The check is implemented as specified (it is needed once #923 re-runs
   `merge_wave`), and leg (b) drives it with `merge.merge_wave` replaced by a stub that
   writes the remarks and reports the stop. Leg (p)'s "remarks for another PR" case uses
   the same stub, because the real 838 writer always uses the record's own `pr_url`.

## Rejected alternatives, with their cost

- **`merge_wave` returning the stopped bundle** instead of a collector: every caller
  compares its result as an int — 25 call sites across `test_merge.py`,
  `test_merge_onto_branch.py`, `test_merge_resume_stranded_prereq.py`,
  `test_merge_retarget.py`, `test_merge_review_remarks.py` and `flow.py:3507`. The
  collector is 4 added lines and touches none of them.
- **Restoring a failed archive by listing `iteration-v<n>/`** instead of collecting moves:
  `_archive_iteration` flattens a brief-named test file inside the bundle to its basename
  (`driver.py:494`: `arch / Path(name).name`), so a listing cannot put it back where it
  came from. The collector is 3 lines in `driver.py` and exact.
- **The live-round merge guard in `flow`** instead of `_merge_one`: `_merge_one` has two
  callers (`merge_wave`, and `_merge_prereqs` at `flow.py:1796`), so one 10-line guard in
  `merge.py` covers both; in `flow` it would be two copies.

## Tests run

- New test, through the project's C4 runner (`engine/scripts/run-verify.sh`, with
  `PDCA_BUNDLE` / `PDCA_WORKTREE` set and `timeout 1200`): green leg `Ran 27 tests … OK`;
  red leg (production hunks reverted) `Ran 27 tests … FAILED (failures=19, errors=5)`;
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. The worktree was checked
  byte-equal to `patch.diff` afterwards.
- Offline driver suite (`cd template && PYTHONPATH=src python3 -m unittest discover -s
  tests`): `Ran 3008 tests … OK (skipped=2)`. It started before my last two edits (the
  builder-prompt notice and a docstring rewrap), so I re-ran `test_builder_retry`,
  `test_carry_forward`, `test_rubric`, `test_merge`, `test_merge_review_remarks` and the
  new test on the final code: `Ran 164 tests … OK`.
- Root suites with copier (`.venv/bin/python3 -m unittest discover -s tests` at the repo
  root, the T3 command): `Ran 52 tests … OK`, nothing skipped.
- Docs lint (`docs/publishing/tools/lint_docs.py`): OK. I did not run
  `render_site.py --check`, because it writes a `build/` tree and I had nowhere allowed to
  put it; the T2 gate runs it.
- No formatter or commit hook is configured in the target (no pre-commit config, no
  installed hooks; CI runs DCO, docs checks and the root suites). Every added Python line
  is ≤ 100 characters, the file's style.

## Refuting my own test

- **(a) Genuine red?** Yes. `run-verify.sh` reverted every production hunk and 20 of the
  27 cases failed or errored (the errors are a missing `remark-round.json` being read —
  the test ran; it is not a load failure, which the runner checks for). The 7 that stay
  green without the fix are the "no round must open" legs — (f) ×2, (j) ×3, (p) ×2 —
  which the old code also satisfies; they guard against a later change opening rounds
  where it must not.
- **(b) Production path?** Yes. The run goes through `flow.flow_ids` → the real
  `_drive_and_act`, the real `merge.merge_wave` / `_merge_one` / `_remarks_block` /
  `_review_threads`, the real `driver.advance` and `_archive_iteration`, real git
  worktrees (`worktree.ensure`, `rebuild_for_gate`), the real `gates.run_gates` with a real
  subprocess verifier that records its env and resolves `PDCA_BASE` in the worktree, the
  real `assemble`, `drift.check_bundle`, `publish.publish`, `config.Config.load` and
  `cli.contribution_problems`. Stubbed: the three model leaves (the builder stub edits the
  real worktree and writes its `git diff`), `flow._publish_bundle` (cuts, commits and
  pushes the branch to the real bare origin and writes `publish.json`),
  `publish.draft_texts`, and `gh`. Legs (b) and (p-other-PR) also stub `merge_wave`
  (see call 8).
- **(c) Fixture includes the fault?** Yes. The `gh` stub reports the PR `BLOCKED` with
  three unresolved threads (two collaborators, one CONTRIBUTOR whose body must not leak)
  and `gh pr merge` fails as the host does; the PR branch is real on a bare origin, so
  `pinned_head` is a real fetched commit. "Head moved" pushes a real commit to the branch
  during Do; "fetch fails" really deletes the branch on origin; the archive failure is a
  real `OSError` from `Path.rename` on `SUMMARY.md`; the stale sibling's file sits in the
  real sibling bundle.

## Housekeeping

- Early on I redirected one test run's output to `/tmp/pdca921-merge.log`, outside the
  allowed roots. I noticed and stopped; that file is still there (I may not delete it).
- `git add -N` marks the two new files intent-to-add in the worktree index, so
  `git diff` includes them in `patch.diff`. Nothing was committed, pushed or opened.
- A copy of the test is in the bundle as `test_merge_remark_round_open.py`, as earlier
  bundles do.
