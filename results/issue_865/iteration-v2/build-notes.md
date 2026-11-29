# Build notes — issue 865 / merged-into-checks-patch-digest (iteration 2)

Base: the worktree at `$PDCA_WORKTREE`, HEAD `99cab81` (`pdca-integration/main-r779a4b382b38`:
`origin/main` 43b112c plus the folded 671 and 782). The brief's line numbers are on 43b112c.
Below, "now" cites the patched worktree. `patch.diff` is the whole change against 99cab81 (not a
delta on iteration 1). It also applies to bare 43b112c: `git apply --cached --check` against a
scratch index of 43b112c applies every hunk (`flow.py` at an offset of −423/−465 lines,
`docs/07-crosscutting.md` −56, `publish.py` +2).

## Iteration 2 — the carry-forward, and what changed

Iteration 1 was rebuilt for two implementation findings. Both are fixed. The rest of the
patch is iteration 1's, unchanged.

### 1. A merged older attempt whose rebuild changes the same lines (C5, adversary)

**The finding.** For a merged older attempt, the hold line's only step was "re-publish so the
accepted patch lands on main as well". A revised fix usually changes the same lines as the first
attempt. Its patch was made on a main without that attempt, so once the old PR has merged, the
re-publish's `git apply` (`publish.py:301`) refuses it with "patch may not apply against
origin/main — rebase the fix" (`publish.py:400-402`). The record keeps the old digest and D stays
held. The hold was safe, but the step it gave did not work. The (g2) test could not see this,
because its rebuild writes a different file (`P2.txt`, `_rebuilt_patch`,
`test_merge_resume_stranded_prereq.py:1308-1313`).

**The change.**
- `flow._older_attempt` (now `flow.py:1463-1511`): two new text pieces, `rebuild` (`:1488`) and
  `applies` (`:1498-1500`). The MERGED branch (`:1501-1504`) now reads, in merge mode:
  "… re-publish (`pdca publish P`) so the accepted patch lands on main as well, and merge the new
  PR by hand, then re-run. If the accepted patch no longer applies to main (it changes what the
  older attempt changed), publish refuses it: rebuild issue_P on main first (`pdca signoff P
  --iterate-do`), then accept and publish the rebuild". Stack mode gets the same text with its
  own `then`, because both modes share the function. A PR whose state cannot be read may have
  merged, so it gets the same sentence, starting "If it has merged and …" (`:1509-1511`). OPEN and
  CLOSED do not: the older attempt is not on the base in those cases.
- Why `pdca signoff <id> --iterate-do`: it is the CLI's iterate (`cli.py:386`, `:1521-1522`).
  `worktree.ensure` fetches the base and hard-resets the worktree to it before every Do
  (`worktree.py:345-379`), so the rebuild is made on main with the older attempt already in it,
  and its patch applies there. Why "accept and publish": `pdca signoff --accept` publishes by
  default (`cli.py:1556-1565`), and so does the flow. I did not write "then `pdca publish P`" as a
  separate step. Running publish again after an accept that already published makes `gh pr
  create` fail on the open PR, and publish then writes a record with an empty `pr_url`
  (`publish.py:413-453`).
- Docstrings: `_older_attempt` (`flow.py:1464-1480`), `_merge_way_out` (`:2134-2139`) and
  `_runnable` (`:1163-1165`).
- Docs: the stack-mode passage (`docs/07-crosscutting.md:985-993`) and the merge-mode release
  rule (`:1095-1100`). Both now say that the re-publish has to apply on top of the merged older
  attempt. When the two change the same lines, publish refuses it, and the prerequisite is
  rebuilt on the base first, then accepted and published. Neither says the older attempt leaves
  the base (g2).
- New real-git test, merge mode:
  `test_a_rebuild_of_the_same_lines_is_rebuilt_on_main_and_then_releases_the_dependent`
  (`test_merge_resume_stranded_prereq.py:1775-1813`). Both attempts add `P.txt` (first "P", then
  "rebuilt"). The old PR is merged by hand, and D is held with the new sentence. The real
  `publish.publish` returns 1 with its own "patch may not apply against origin/main" and leaves
  the digest alone, and D is still held. Then the step is followed. The real iterate runs
  (`_iterated`: the `signoff.record(action="iterate-do")` + `driver.advance` transition the CLI
  takes). A flow run rebuilds P. Its stub build now writes `P.txt` in the real worktree cut from
  main and records `git diff --cached` as `patch.diff` (`_drive_wave`'s new `edits`, `:251-256`).
  That worktree held the older attempt's `P.txt` (`:1802`). The real publish now returns 0 and
  records the new digest. D stays held until the new PR is merged by hand, and is then built on a
  base whose `P.txt` reads "rebuilt\n" (`:1812`). The check is on file content, not file name.
- Fixture additions, both empty by default so no existing case changes: `self.edits` (`:99`) and
  `self.base_text` (`:96`, filled at `:243-244`).
- `_older_merge_held` (`:1590-1609`) asserts the new sentence, so every merged-older-attempt case
  in the merge module checks it. In the stack module: the MERGED case
  (`test_flow_out_of_batch_prereq_hold.py:512-514`) and the unreadable-state case (`:560-561`)
  assert it, and the OPEN and CLOSED cases assert it is absent (`:542`, `:552`).

### 2. Unreadable `patch.diff`: the remaining hand-merge advice (T5)

**The finding.** The docs said that a prerequisite whose `patch.diff` cannot be read holds the
dependent, and told the user to "merge its PR by hand". With a digest on record,
`merged_into` refuses that merge (`merged.py:141-148`), so following the advice left D held.

**The change.**
- Docs (`docs/07-crosscutting.md:1064-1079`): the unreadable patch is now its own item, not
  grouped with "no `brief.md`" and "no target". A hand merge releases the dependent only when the
  record has no digest (a legacy record) or a digest the file's bytes still match. That is the
  only case where the line says to merge by hand. Otherwise the step is to restore the file and
  re-run, or, if it is lost, to close the PR if it is open, rebuild
  (`pdca signoff <id> --iterate-do`), accept and publish the rebuild, and merge the new PR. The
  release rule (`:1100-1101`) and the stack-mode passage (`:993-997`) say the same.
- Code: `_older_attempt`'s unreadable branch (`flow.py:1489-1493`) no longer offers
  "re-publish" for a file publish cannot read. Publish reads it as UTF-8 text first
  (`publish.py:174-175`), then `git apply`s it (`:301`). The line now says: "restore that file,
  then re-run, or, if it is lost, close the PR if it is open, rebuild issue_P on main (`pdca
  signoff P --iterate-do`), then accept and publish the rebuild, and merge the new PR by hand,
  then re-run".
- The one hand-merge text left for an unreadable patch (`_merge_way_out`, `flow.py:2186-2191`) is
  reached only for a record with no digest, or with a digest that matches the file's bytes (not
  text, but what its PR was published from). A comment and the docstring (`:2139-2142`) say so.
  In both cases a hand merge does release D.
- Tests: (h) (`test_merge_resume_stranded_prereq.py:1827-1850`) asserts the restore/rebuild step
  and that neither "re-publish" nor "merge the PR by hand" is offered. The marked NOT_TEXT case
  (`:928-945`) asserts the rebuild text and no "re-publish". The legacy unmarked case
  (`:951-958`) now follows its "merge the PR by hand" advice and shows that D is released, with
  the no-digest note. That is the docs' one remaining hand-merge case, so it is pinned working.

**A deviation from the brief, for the human.** The brief's fail-closed rule says such a line
"gives `pdca publish <id>`". For the unreadable-patch line I dropped the bare `pdca publish` step,
because publish reads the same file and cannot push it. That step would fail, which is the same
kind of defect this iteration fixes. The line names the rebuild instead, and the accept publishes
it. The older-attempt lines (MERGED, OPEN, CLOSED, unknown state) still give `pdca publish <id>`.

## The whole patch (iteration 1's design, current line numbers)

**One release rule, one comparison.** `merged._is_this_patch` (`merged.py:295-299`) is the one
comparison: is this digest the patch's sha256 now? It is never true when the patch cannot be
read. `marked_for_this_patch` (`:272-278`) and the new `for_this_patch` (`:281-292`) both call it.
`for_this_patch` returns `True` when every digest on the record (`patch_digest`, and
`merge_eligible_patch` if present) matches, `False` when one doesn't, and `None` when there is no
digest key (a legacy record).

**`merged_into`** (`merged.py:88-149`): after the existing `counts_into` refusal, a record whose
`for_this_patch` is `False` is "not merged". It prints a `merged:` line modelled on that refusal
(`:141-148`). This runs with or without a target, so a #186 dependent with no target is covered.

**Publish writes the digest** (leg f): `publish.py:393` computes `merged.patch_hash(d)` just
before the steps that `git apply` the same file, and `:443` stores it as `"patch_digest"`
(`merged.PATCH_DIGEST`, `merged.py:55`) in the new-PR and stacked-PR record. The `Onto branch`
writer is untouched, as (f) says.

**Hold lines (flow.py).**
- Stack mode, `_runnable`: a prerequisite whose record counts for D's base but whose digest is
  rejected goes into `older` (`:1244`, `:1308-1316`), never into `unmerged`, `carryable` or the
  squash path. Its own hold line is `:1338-1342`, and the runnable condition includes
  `not older` (`:1425-1427`).
- Merge mode: such a prerequisite stays in `unmerged`, and `_merge_way_out` calls
  `_older_attempt` (`:2173-2175`) before the "reopen it" and "not marked, merge by hand"
  branches. The superseded "merge this PR by hand as it stands" text is gone.
- `_merge_prereqs` judges a prerequisite's own prerequisite by the same `_released` (`:2313`).
- `_uncounted_squash`'s docstring (`:1514-1527`) now says a counting record can be a merged PR
  refused for its digest, and that returning `""` keeps it off the "drop the edge" path.

**The no-digest note (e).** `_released` (`:1432-1438`) calls `_note_no_digest` (`:1441-1460`) only
after a yes. One `noted` set per run (`:3888`) is passed to `_merge_prereqs` (`:3890`) and to every
wave's `_runnable` (`:3931`), so the note prints once per prerequisite per run, with its own
`flow: note —` prefix.

**Tests that pinned the opposite (Supersedes)**, reversed in iteration 1:
`test_merging_a_pr_for_another_patch_by_hand_does_not_release_the_dependent` (`:1534`),
`_old_head_held` (`:1315`), and the marked unreadable-patch case (`:928`). The last one was not in
the brief's Supersedes list. Its old second half asserted that a hand merge releases D, which
contradicts the brief's fail-closed rule and (h). **The human should confirm that reversal.**

## Alternatives ruled out (with cost)

- **Iteration 2: probe at hold time whether the accepted patch still applies**, then give one
  step or the other. Merge mode's `_merge_way_out` has no checkout at hand. Stack mode has one
  (`_carry_checkout` with `views`). The probe would add a fetch plus a `git apply --check` per
  older-attempt prerequisite per dependent: about 30-40 lines, plus a new failure mode (what does
  the line say when the fetch fails?). The answer can also go stale before the human acts,
  because main moves. Publish already runs this exact check when it matters, and names the
  problem (`publish.py:400-402`). The line now says what to do when that check refuses.
- **Iteration 2: rebase the patch inside publish** (`git apply -3`). Rejected. It changes publish
  for every bundle, which is outside this brief's scope, and the reviewer asked for no automatic
  conflict resolution.
- **Note printed inside `merged_into` with a `noted=` keyword.** `test_flow_slice.py:1991` asserts
  `merged_into` is called with exactly `(cfg, "X", "org/repo", "main")`. Adding `noted=` breaks
  it, and fixing that would pull `test_flow_slice.py` (2000+ lines, also touched by the 671/782
  folds) into the patch and C4's test list. Keeping the signature and noting in flow costs about
  30 lines and one extra record read after a yes.
- **A module-level memo in `merged.py`, reset per run.** Rejected: hidden global state, shared
  across test cases by direct `_runnable` calls.
- **Digest check before the `gh` read in `merged_into`.** `test_a_pr_for_another_patch_costs_the_walk_no_gh_read`
  pins 2 reads, and the `merged:` line could not then say "merged".
- **Make the walk's `takes()` also check `patch_digest`.** Out of scope: the brief calls the walk's
  rule "already correct". No normal path writes a matching mark hash with a different
  `patch_digest`, and if one did, the release would still refuse it.

## Not done / out of scope

- The 11 deferred findings (`deferred-findings.json`) need human judgment and are not build work.
  I did not act on them. One is the adversary's probe 1: inside a single merge-mode run,
  `merge_wave` → `_merge_one(mark=False)` can still merge an old PR for a bundle rebuilt in that
  same run. That path is outside the release decision this brief scopes.
- The stack-mode pre-wave carry (`_carry_finished`), `merged.is_merged` and its callers, and a
  back-fill of digests are unchanged, as the brief scopes them.
- The non-UTF-8-patch wording nit from the code review (`has_patch` None but `patch_hash`
  readable is called "cannot be read") is not a carry-forward item and is unchanged.

## Sign-off decision carried from Plan (not an external dependency)

**(e), the no-digest rule.** As the brief asks, a record with no digest is trusted, with one note.
The consequence: the brief's own repro for the unmarked shape (`_opened("P")` with no digest,
`_rebuilt_patch`, `_merged_by_hand`, `_run(["D"])`) still reaches COMPLETE with `P.txt` after this
patch. The only difference is the note. Every `publish.json` on disk today is in that state until
it is re-published. Reversing the rule is a one-line change in `merged_into` (treat
`for_this_patch(...) is None` like `False` when the patch is non-empty), plus flipping the (e)
tests and every existing test that hand-merges a fixture PR.

## Refuting my own test (forced)

- **(a) Genuine red? Yes.** `engine/scripts/run-verify.sh` (the C4 gate, run with `PDCA_BUNDLE`
  and `PDCA_WORKTREE` set) reverted the production hunks, kept the tests, and got
  `FAILED (failures=8)` (stack module, 42 tests) and `FAILED (failures=21)` (merge module, 142
  tests). The green leg was `OK` / `OK`, and the verdict `PDCA-EVIDENCE: C4 PASS`. No module failed
  to load. On the red leg the new test fails at `_held_line`: "'issue_D' unexpectedly found in
  ['issue_D']". D was built on the older attempt, which is the defect. The extended legacy case
  fails because the note is missing.
  I also ran the current tests against **iteration 1's** production code (its production hunks
  applied, current tests kept): 9 failures, all of them cases that check this iteration's wording:
  the new same-file test; `_older_merge_held`'s four callers
  (`test_merging_a_pr_for_another_patch_by_hand_does_not_release_the_dependent`,
  `test_a_hand_merged_unmarked_…`, `test_a_hand_merged_pr_for_another_patch_holds_on_a_merged_edge_too`,
  `test_re_publishing_after_an_older_attempt_merged_lands_the_rebuild_too`); (h); the marked
  NOT_TEXT case; and the stack module's MERGED and unreadable-state cases. So the new assertions
  catch this iteration's change, not only the original fix. The worktree was restored to
  `patch.diff` and checked byte for byte with `cmp`.
- **(b) Production path? Yes.** The merge-mode legs run `flow.flow_ids` through the real
  `_merge_prereqs`, `_runnable`, `merged.merged_into`, `_merge_way_out` / `_older_attempt` and
  `worktree.ensure`, on real git (`StackFoldGit`: a bare origin and a primary checkout). The new
  test runs the real `publish.publish` twice (refused, then accepted) and the real iterate
  transition. Stubs, as the suite already had them: `gh` (a stub in front of `subprocess.run`
  that really merges on origin), the build leaf (`_drive_wave`, which now writes its change in
  the real worktree cut from main), and the accept. The stack module stays offline, as the brief
  says.
- **(c) Fixture includes the fault? Yes.** The older attempt is really merged into origin/main
  (`_merged_by_hand` → `git merge --no-ff`). The rebuild really overlaps it (both add `P.txt`).
  The real publish's `git apply` really refuses it (rc 1, "patch may not apply against
  origin/main"). D's base after the way out is checked by content (`P.txt` == "rebuilt\n").

## Other checks

- Full offline driver suite (`cd template && PYTHONPATH=src python3 -m unittest discover -s
  tests`, the INTEGRATION §3 command): `Ran 3026 tests … OK (skipped=2)`.
- `python3 docs/publishing/tools/lint_docs.py`: `lint_docs: OK`.
  `render_site.py --check`: 70 pages, link audit OK. Its output goes to the gitignored `build/`.
- Commit-ready: the target has no formatter or pre-commit config (no `.pre-commit-config.yaml`,
  `pyproject.toml` or `setup.cfg`), and no workflow runs a Python linter. Every added Python line
  is ≤ 100 columns, docs lines ≤ 82, and `git diff --check` is clean. I kept two pre-existing
  docs lines byte-identical (`docs/07-crosscutting.md:1080-1081`) to keep the diff small: #861
  and open PR #906 also edit this file.
- **Conflicts with 861 / #906:** both edit `_runnable`'s hold lines and `docs/07-crosscutting.md`,
  and #906 also edits `test_merge_resume_stranded_prereq.py`. Expect a rebase.

## A process slip, recorded

I wrote one file outside the harness roots by mistake: `/tmp/claude-verify-865.log`, the output
of the first C4 run. I did not remove it, because cleanup is the harness's job. Later runs piped
their output directly. The scratch index for the 43b112c apply check is
`build/index-43b112c`, inside the worktree's gitignored `build/`.
