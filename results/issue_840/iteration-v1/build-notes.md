# Build notes — #840 merge-mode remark round

Builder rationale for the human at sign-off. Withheld from the reviewer.

## Base

- Built in `$PDCA_WORKTREE` = `/home/eddie/pdca/pdca-harness.pdca-wt-l0`, detached at
  `99cab81` (`pdca-integrate: issue_782`). `origin/main` (`43b112c`) and 838's merge
  (`381a78d`, PR #849) are both ancestors of it, so the brief's `Depends on: 838` holds and
  this builds on 838's accepted result.
- The brief's line numbers were taken against `origin/main 3c11556` plus 838's then-unmerged
  patch. On this base they moved; every citation below is against `99cab81` plus this patch.
- 838's record shape matches the brief's description: `merge._remarks_block` writes
  `{pr_url, mergeStateStatus: "BLOCKED", reviewDecision, merge_error, threads: [...] | null,
  changes_requested_by}` (base `merge.py:686-693`), `_merge_one` unlinks it at the start of
  each non-dry attempt (base `merge.py:779-780`), `state.MERGE_REMARKS` is in
  `DOWNSTREAM_OF_BRIEF` (base `state.py:175`). Nothing to re-resolve.

## What changed, where (post-patch line numbers)

- `template/src/pdca_harness/state.py`
  - `:64` `REMARK_ROUND = "remark-round.json"`, `:69` `REMARK_RESPONSES = "remark-responses.json"`.
  - `:194` `REMARK_RESPONSES` in `DOWNSTREAM_OF_BRIEF` (archived with its attempt).
  - `:225-226` `REMARK_ROUND` in `CYCLE_EVIDENCE_ONLY` (survives the archive, like
    `auto-iterate.json`); the comment block above it says why.
  - `:432` `live_remark_round(d)`: the one reader every base rung asks. Live = `rounds` a
    positive int and `pinned_head`/`branch` non-empty strings.
- `template/src/pdca_harness/worktree.py`
  - `:98-100` new first rung in `_target`: a live round returns `(primary, pinned_head)`.
    Every caller (`ensure`, `rebuild_for_gate`, `stage`, `for_gate`, overflow, lane lock)
    goes through `_target`, so Do and every gate read base on the pinned head.
  - `:110` `_on_origin(d, base_ref)` and its three uses (`:264`, `:334`, `:379`): the
    pinned head lives on `origin`, so `origin` is fetched as for a stacked base when the
    base remote is another remote.
- `template/src/pdca_harness/gates.py:563-570` rung 0 of the verifier base ladder
  (`:567` reads the round): a live round exports `PDCA_BASE=<pinned_head>` and nothing else.
- `template/src/pdca_harness/drift.py:63-68` `_resolve_base` returns
  `("origin", branch, pinned_head)` for a live round (`:66`).
- `template/src/pdca_harness/config.py:397-403` `remark_rounds: int = 0`;
  `:778-793` parse, bad or negative value falls back to 0 (off) with a note; `:904` passed in.
- `template/pdca.toml.jinja:208-221` the knob with its comment, `remark_rounds = 0`.
- `template/src/pdca_harness/publish.py`
  - `:57` `ROUND_HEAD_MOVED = 3`, the return code for "branch moved past the pinned head".
  - `:226-237` dispatch on `remark-round.json` before the `Onto branch` dispatch. A file
    that is present but not a live round is refused (nothing pushed): the new-PR path would
    otherwise push the delta as a fresh branch off the base with `--force-with-lease`,
    i.e. overwrite the PR.
  - `:602` `_publish_round` (plain push at `:628`, moved-head refusal at `:669-675`):
    fetch `origin`; already-appended check (tip in
    `round_commits` with parent `pinned_head` → nothing to push); refuse with
    `ROUND_HEAD_MOVED` if `origin/<branch>` is not at `pinned_head`; host-CI gate pinned to
    `pinned_head`; `checkout -B <branch> <pinned>`, `apply --check`, `apply`, `add --all`,
    `commit -s`, plain `push origin HEAD:refs/heads/<branch>`. Record: keeps
    `mode`/`pr_url`/`base`/`repo`, gains `round_commits`; a `merge_eligible` record's
    `merge_eligible_patch` hash is updated to the new `patch.diff` (otherwise #839's
    `marked_for_this_patch` would refuse the PR on a later run, since the bundle's
    patch changed). Then `round_commit` in `remark-round.json`.
- `template/src/pdca_harness/merge.py`
  - `:174-193` `merge_wave(..., stopped=)` names the bundle the wave stopped on.
  - `:733-743` the two GraphQL mutations; `:750` `_touched` (paths a diff changes);
    `:760` `_names_thread`; `:765` `_responses`; `:775` `_thread_verdicts` (the
    "addressed" rule); `:798` `_graphql`; `:818` `_answer_threads`.
  - `:1055-1065` `_merge_one` calls `_answer_threads` (`:1059`) after `_target_base` and
    before the ready-mark; a failure refuses with nothing to undo.
  - `:70-79` module docstring paragraph for #840.
- `template/src/pdca_harness/flow.py`
  - `:3558` `_merge_wave_rounds` (the loop: merge → reopen → `_drive_wave([P])` → publish →
    merge again), `:3611` `_publish_remark_round` (draft + T4 + `publish.publish`),
    `:3627` `_thread_where`, `:3633` `_open_remark_round` (trigger + reopen),
    `:3732` `_remark_carry_forward`.
  - `:4156-4163` the merge branch of `_drive_and_act` calls `_merge_wave_rounds` (`:4160`)
    instead of `merge.merge_wave` (the brief's `flow.py:3080-3084`, which is `:3949-3954`
    on this base).
- Docs: `docs/07-crosscutting.md:1095-1126`, the merge-mode bullet right after the #838
  sentence; `docs/09-configuration-reference.md:59`, one row for `remark_rounds` (not named
  in the brief's Scope, but the reference lists every `[driver]` key and a knob missing
  from it is a docs gap).
- Test: `template/tests/test_merge_remark_round.py` (16 cases); a copy sits at the same
  relative path in the bundle, where `driver._archive_iteration` looks for it.

## Decisions and what I ruled out

1. **Reply/resolve lives in `merge._merge_one`, not only in the flow.** The brief puts
   "reply/resolve and the re-run in merge.py" and leg (f) needs the *re-run* to resolve a
   thread a failed call left `replied:<sha>`. On a re-run P is COMPLETE, so `flow_ids`
   skips it as terminal; the only code that still reaches P is `flow._merge_prereqs` →
   `merge._merge_one` (for D, which depends on P). So `_answer_threads` runs at the top of
   every non-dry `_merge_one` attempt. It is a no-op for a bundle with no live round, so
   no existing path changes. Ruled out: a flow-only step between publish and `merge_wave`
   — it would leave leg (f)'s re-run merging (or blocking) with T1 never resolved.
2. **`round_commit` in `remark-round.json` (a key beyond the brief's shape).** The
   answering step needs the sha to name in the reply, and must know whether this round's
   commit is on the PR at all. `publish.json`'s `round_commits` only lists pushed commits,
   so after a moved-head refusal its length no longer equals `rounds` and indexing it by
   round would name the wrong commit. One extra key, written by publish after the push,
   removed implicitly at the next reopen (the record is rewritten).
3. **An accepted round that is not on the PR refuses the merge** (`_answer_threads`
   returns a reason when threads are `open` and `round_commit` is missing). Merging there
   would land a PR without the delta the bundle says was accepted — the exact
   bundle-vs-PR mismatch #547 is about. This is before the ready-mark, so nothing to undo.
4. **Leg (g), "a new round opens on the new head if budget remains", is made true in the
   same run.** On `ROUND_HEAD_MOVED`, `_merge_wave_rounds` opens the next round directly,
   reading the PR's unresolved threads from the host (`merge._review_threads`), pinned to
   the new head (`merge._pr_head`). Ruled out: retrying `merge_wave` and letting the host
   block again — point 3 refuses that merge before it reaches the host, by design, so the
   message would have been false. The leftover (an accepted round archived but never
   pushed) is the "reconciling a PR branch someone pushed to" the brief puts out of scope;
   the docs say `round_commits` lists the round commits that reached the PR.
5. **"Needs-human" for leg (d)** = any SUMMARY §6 row (ticked or not) that names the
   thread id as a whole token (`merge._names_thread`). The reviewer reads the carry-forward,
   which lists each thread by id, so its §6 finding names it. A held thread is recorded
   `declined` (it gets neither call and never re-triggers a round), which is what the brief
   says for every unanswered thread. Whole-token match so `PRRT_x1` is not `PRRT_x10`.
6. **Round pass budget.** Each round gets `allowance` (= the wave allowance) and is not
   charged to the run's pool. The brief: `remark_rounds` is the ONLY cap on rounds.
   Charging the pool would make the pool a second cap, and a round could starve the next
   wave of its admission (`flow.py` admission rule at the top of the wave loop). Bound:
   `remark_rounds × max_passes` passes per bundle.
7. **Texts re-drafted.** The reopen moves `commit-msg.txt` / `pr-description.md` into
   `iteration-v<N>/` next to the archived attempt, so `publish.draft_texts` drafts and
   T4-gates the round's own texts (`_ensure_texts` is only-if-missing; without the move the
   round's commit would reuse the first PR's commit message). `pr-description.md` is drafted
   and gated but not posted (no `gh pr create`); posting it as a PR comment is not in the
   brief.
8. **Reopen order: record first, then archive, then brief.** A reopen that dies part-way
   then leaves the bundle COMPLETE (nothing rebuilds it) rather than PLANNED with no record
   (which would rebuild on `origin/main`). The reopen is wrapped in `_isolate`.
9. **Malformed `remark-round.json`** (present but not live): publish refuses, the trigger
   refuses (rounds spent unknown). Worktree/gates/drift treat it as "no round" — `_target`
   cannot raise without changing its contract for `path()`/`lane_lock`; the file is only
   written by the harness in one step (`leaves._replace_record`).
10. **Branch-moved detection** uses `refs/remotes/origin/<branch>` after a fetch, the same
    place `_publish_stacked` reads, and the plain push is the second guard (the host refuses
    a non-fast-forward if it moves between the fetch and the push).

## Test notes

- Thread ids in the test are `PRRT_t1`/`PRRT_t2`/`PRRT_t3` (realistic GitHub node-id shape),
  standing for the brief's T1/T2/T3. Plain `T1`/`T2` would collide with the harness's tier
  labels (T1–T5) that appear in §6 rows, and the needs-human rule would hold them.
- The builder stub calls the real `worktree.ensure` (what Do does first) and writes
  `patch.diff` as `git diff --cached` of what it changed there; so leg (2)'s "worktree HEAD"
  is production `_target` + `ensure`, and the gate line is production `rebuild_for_gate` +
  `_run_one` (the verifier row logs `PDCA_BASE` and the HEAD of the tree it was handed).
- The `gh` stub is a small host: PR state, draft flag, threads per PR, `mergeStateStatus`
  computed from unresolved threads / a CHANGES_REQUESTED review, real merges and "Update
  branch" on the bare origin via the scratch clone, and both mutations recorded.
- In the main path, T2's reviewer resolves T2 by hand once the round's commit lands
  (`on_round_push`), so the re-merge is not blocked by the declined thread. Leg (b) is the
  same setup without that, and shows the stop.
- Leg (6) asserts on `cli._status` output as rendered (`COMPLETE issue_P [PR <url>]`).
- The brief says "§9 `accepted`". In this codebase an accept records the §9 token
  `merged-wider` (`signoff.py:22`; both `merged-wider` and `accepted` map to COMPLETE,
  `state.py` `_OUTCOME_TO_STATE`). The test asserts the token is `merged-wider` and that
  `state.state(iteration-v1)` reads COMPLETE, i.e. the archived accept stands.

## Leg → test case

| Brief | Test case |
|---|---|
| (1)–(6), (c) in passing | `test_a_round_rebuilds_on_the_pr_head_appends_one_commit_answers_and_merges` |
| (a) | `test_a_no_round_with_remark_rounds_off`, `test_a_the_default_is_off` (dataclass + a pdca.toml without the key) |
| (b) | `test_b_a_thread_still_open_after_the_last_round_stops_the_run`, `test_b_a_new_thread_on_the_rounds_commit_opens_a_second_round_for_it_alone` |
| (c) | `test_c_a_round_neither_needs_nor_spends_auto_iterate` (`auto_iterate` off, `max_auto_iters = 0`) |
| (d) | `test_d_a_thread_raised_for_the_human_is_never_resolved` |
| (e) | `test_e_addressed_without_a_change_to_its_file_is_declined` |
| (f) | `test_f_a_failed_resolve_stops_without_merging_and_the_rerun_finishes_it` |
| (g) | `test_g_a_branch_that_moved_is_refused_with_nothing_pushed`, `test_g_with_budget_left_the_next_round_is_pinned_to_the_new_head` |
| (h) | `test_h_a_block_with_no_threads_opens_no_round` (`[]`), `test_h_threads_that_could_not_be_read_open_no_round` (`null`) |
| (i) | `test_i_a_dry_run_opens_no_round`, `test_i_no_publish_opens_no_round`, `test_i_stack_mode_opens_no_round` |
| (j) | the suites below |

## Evidence

All runs through the project's runners (INTEGRATION §3), each under `timeout`.

- **C4 red→green** — `engine/scripts/run-verify.sh` with
  `PDCA_BUNDLE=results/issue_840`, `PDCA_WORKTREE=/home/eddie/pdca/pdca-harness.pdca-wt-l0`,
  on the final `patch.diff` (sha256 `9873330b…822faa30`):
  - green leg: `Ran 16 tests … OK`;
  - red leg (production hunks reverted, test kept): `Ran 16 tests … FAILED (failures=10)`,
    no errors, no load failure;
  - `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`; afterwards
    `git diff` in the worktree is byte-identical to `patch.diff`.
  - The 6 cases that stay green on the red leg are the "no round must open" guards — (a)
    off, (h) ×2, (i) ×3. They assert absence (no archive, no record, no second build, no
    mutation), which holds before and after the fix by design; they bind against a round
    opening where it must not.
- **Offline driver suite** — `cd template && PYTHONPATH=src python3 -m unittest discover
  -s tests`: `Ran 3017 tests in 151.4s — OK (skipped=2)`. Covers `test_merge.py`,
  838's `test_merge_review_remarks.py`, 839's `test_merge_resume_stranded_prereq.py`, the
  flow, publish, worktree, gates, drift and cycle-evidence suites (the last iterates over
  `DOWNSTREAM_OF_BRIEF` / `CYCLE_EVIDENCE_ONLY`, so it exercises both new names). Run
  before the last three edits — two test-only (assertions in place of two `KeyError`
  lookups; an unused import removed) and one docstring rewrap in `merge.py`; the new
  module was re-run green after each, and the C4 run above is on the final patch.
- **Root suites** (`pdca.toml.jinja` changed) — `python3 -m unittest discover -s tests`
  with the instance venv (copier importable): `Ran 52 tests in 143.7s — OK`, no skips.
- **Docs** — `docs/publishing/tools/lint_docs.py`: `lint_docs: OK`;
  `render_site.py --check`: 70 pages, `link audit OK`.

## Refuting my own test (forced)

- **(a) Genuine red? Yes.** `run-verify.sh` reverted every production hunk of
  `patch.diff` (`git apply -R --exclude=tests/* --exclude=template/tests/*`) and re-ran the
  module: 10 assertion failures. The main case fails at its first round check —
  `AssertionError: 0 != 1` on "the builder, once" (no round was ever built); leg (g) fails
  with "no remark round reached sign-off"; the default case with `None != 0`.
- **(b) Production path? Yes.** The run goes through `flow.flow_ids` → real
  `_drive_and_act` / `_drive_wave` / `driver.advance` / `gates.run_gates` /
  `assemble` / `_apply_decision` (C6) / `publish.publish` / `merge.merge_wave` /
  `_merge_one`, on real git (bare origin + primary checkout + a scratch clone). Only the
  model leaves (builder, reviewer, sign-off, publisher texts) and `gh` are stubbed. The
  builder stub's worktree comes from production `worktree.ensure`; the gate's tree from
  production `rebuild_for_gate`; the push from production `_publish_round`; replies and
  resolves from production `_answer_threads` through the stubbed `gh api graphql`.
- **(c) Fixture includes the fault? Yes.** The `gh` stub's host really blocks the merge
  (`gh pr merge` exits 1 and `mergeStateStatus` reads `BLOCKED`) while unresolved threads
  exist, and 838's real `_remarks_block` reads them through the stub's `reviewThreads`
  query to write `merge-remarks.json`. Nothing hands the flow a pre-made record. For (g) a
  real commit is pushed onto the PR branch on the bare origin during the round's sign-off;
  for (f) the resolve mutation really fails once; for (b) a thread really stays open, or a
  new one is really posted when the round's commit lands.

## Commit-readiness

The target has no formatter, linter config or pre-commit hook (no `.pre-commit-config.yaml`,
no installed hooks, no ruff/flake8 config; CI runs the docs check, render check and DCO).
Checked: `git diff --check` clean; all changed modules and the test compile; no added line
over 100 columns (the files' own limit); docs paragraph wrapped at 80 like its neighbours;
an AST pass found no unused import in the new test (the one it found was removed). DCO is
added by publish (`commit -s`).

## Size

12 files, +1405 / −17 (production and docs +698, test +707). The brief's sizer banded it
"watch" and named the seam "round + append" (legs 1–4) vs "reply/resolve/merge" (leg 5) if
it did not converge. It converged as one slice; the seam is still visible in the code:
`publish._publish_round` + `flow._open_remark_round` vs `merge._answer_threads`.
