# Build notes — issue 865 / merged-into-checks-patch-digest (iteration 3)

Base: the worktree at `$PDCA_WORKTREE`, HEAD `99cab81` (`pdca-integration/main-r779a4b382b38`:
`origin/main` 43b112c plus the folded 671 and 782). The brief's line numbers are on 43b112c.
Below, "now" cites the patched worktree. `patch.diff` is the whole change against 99cab81 (not a
delta on iteration 2). It also applies to bare 43b112c: `git apply --cached --check` against a
scratch index of 43b112c (`build/index-43b112c-v3`, inside the worktree's gitignored `build/`)
applies every hunk (`flow.py` at an offset of −423/−465 lines, `docs/07-crosscutting.md` −56,
`publish.py` +2).

Inputs read besides `brief.md`: `iteration-v2/patch.diff` and `iteration-v2/build-notes.md`, which
the carry-forward names as the previous attempt. This iteration starts from that patch. I also
skimmed `deferred-findings.json` only so as not to act on anything held for the human. I acted on
none of those items.

## Iteration 3 — the carry-forward, and what changed

### The finding

`_note_no_digest` printed the note meant for a record written before #865 for an `Onto branch`
record too (`mode: "stacked"`). Publish never writes a digest for that record (brief (f) leaves
that writer alone), so `merged.for_this_patch` returns `None` for it. Such a record does release
a dependent with no target of its own, because `merged_into` skips `counts_into` when there is no
target (`merged.py:136-141`). For that dependent the note said the record "predates #865" and told
the operator to re-publish. Both are false. The record is new, and `pdca publish` cannot add a
commit to the host PR once it has merged: `_publish_stacked` looks for an *open* PR with that head
and refuses otherwise (`publish.py:496-497`, `:528-534`).

### The change

- **Code.** `flow._note_no_digest` (`flow.py:1441-1477`) now has its own branch for an `Onto
  branch` record (`:1463-1470`):
  "flow: note — issue_P's publish record is an `Onto branch` commit on another PR's branch
  (fix/P), and publish records no patch digest for one, so whether that merged PR (URL) holds the
  accepted patch.diff is not checked; it counts as merged only for a dependent with no target of
  its own. If issue_P was rebuilt after that commit was pushed, that PR holds an older attempt."
  It says nothing about #865 and gives no `pdca publish` step. Everything else is unchanged: the
  same prefix, once per prerequisite per run (the shared `noted` set), and only after a yes.
- **Reachable only with no target.** With a target, `merged_into` refuses a `"stacked"` record
  before any note (`merged.py:136-141`). `_merge_prereqs` skips any drive-set bundle with no
  target (`flow.py:2318-2320`), so its `_released` call (`:2330`) always has one. So this branch
  prints only from `_runnable` (`:1267`), for a dependent with no target, which is what its last
  clause says.
- **Docstrings.** `_note_no_digest` (`flow.py:1442-1453`) describes both notes. `merged_into`
  (`merged.py:106-108`) now says a record with no digest is either one written before #865 or an
  `Onto branch` record, which counts only with no target.
- **Docs.** The no-target clause of the stack-mode passage (`docs/07-crosscutting.md:1022-1025`)
  now says such a dependent takes an `Onto branch` commit's merge too, but not an older attempt's
  merge. It also says the run notes that nothing checked which patch that merge holds. The words
  "but not one of an older attempt" fix a gap iteration 2 left in that same sentence: #865 refuses
  an older attempt even with no target (`merged.py:142-149`, pinned by
  `test_a_dependent_with_no_target_does_not_count_an_older_attempt`).
- **Test.** `test_an_onto_branch_record_gets_its_own_note_not_the_one_for_a_record_before_865`
  (`test_flow_out_of_batch_prereq_hold.py:597-616`). P has an `Onto branch` record (`mode:
  "stacked"`, base `origin/fix/P`, no digest) and its PR reads MERGED. D and E have `Depends on
  (merged): P` and no target. D, E and U are built. Exactly one `flow: note` line is printed, and it
  starts with the `Onto branch` wording, names the PR and says the merge was not checked. It does
  not say "predates", "pdca publish" or "re-publish", and it names neither dependent. The module
  docstring (`:16-18`) says so too.

### Why reword the note instead of skipping it

The reviewer offered either. Skipping is one condition in the early return:

```diff
-            or merged.for_this_patch(p, rec) is not None):
+            or merged.for_this_patch(p, rec) is not None or rec.get("mode") == "stacked"):
```

The reword is 8 lines (`flow.py:1463-1470`). I picked the reword because of the brief's fail-closed
rule: "Only a record with no digest key at all is trusted, with the note" (brief.md:49). An `Onto
branch` record has no digest key and is trusted for a dependent with no target. Skipping would make
it the one unchecked release that says nothing on stderr. With the reword, every merge counted
without a digest check is said once, and the note for this record says only true things. The cost
difference is about 7 lines of code and about 5 lines of test.

### An extra fix, not asked by the carry-forward: the step in the legacy note

The note for a record written before #865 ended with "If issue_P was rebuilt after that PR was
published, re-publish it (`pdca publish P`)." That PR has merged, so this is the same step for a
merged older attempt that iteration 1 was sent back for (C5) in the hold lines. When the rebuild
changes what the merged PR changed, publish's `git apply` refuses it. The same happens when the
`patch.diff` cannot be read, because publish reads that file too. The note now goes on
(`flow.py:1474-1477`): "...; if publish refuses it (the accepted patch changes what that PR
changed, or its patch.diff cannot be read), rebuild issue_P on its base (`pdca signoff P
--iterate-do`), then accept and publish the rebuild." That is the step `_older_attempt` gives in
the hold line (`flow.py:1505`, `:1515-1517`), and the real-git test
`test_a_rebuild_of_the_same_lines_is_rebuilt_on_main_and_then_releases_the_dependent`
(`test_merge_resume_stranded_prereq.py:1775`) exercises it. The (e) test asserts the new clause
(`test_flow_out_of_batch_prereq_hold.py:590-594`). **For the human:** this goes beyond the
carry-forward. I made it so the note's step does not fail the way iteration 1's did. If rule (e)
is reversed at sign-off, this note goes away along with everything else in it.

## Iteration 2's changes (kept unchanged; current line numbers)

1. **A merged older attempt whose rebuild changes the same lines (iteration 1's C5).** In
   `_older_attempt` (`flow.py:1480-1528`), the MERGED branch (`:1518-1521`) and the unreadable-state
   branch (`:1527-1528`) say: "If the accepted patch no longer applies to main (it changes what the
   older attempt changed), publish refuses it: rebuild issue_P on main first (`pdca signoff P
   --iterate-do`), then accept and publish the rebuild". The docs say the same
   (`docs/07-crosscutting.md:985-992`, `:1097-1102`). Real-git test:
   `test_a_rebuild_of_the_same_lines_is_rebuilt_on_main_and_then_releases_the_dependent`
   (`test_merge_resume_stranded_prereq.py:1775`). Both attempts write `P.txt`. The real publish
   refuses the rebuild with rc 1. After the real iterate transition, the rebuild is made on main
   (the fixture's `self.edits`, `:99`, `:251-256`) and the real publish then works. D is built on a
   base whose `P.txt` reads "rebuilt\n".
2. **Unreadable `patch.diff` (iteration 1's T5).** The hold line for a record with a digest and a
   patch that cannot be read (`flow.py:1506-1510`) says to restore the file, or, if it is lost, to
   close the PR, rebuild, then accept and publish the rebuild. It never says "re-publish" or
   "merge by hand". Docs: `docs/07-crosscutting.md:1073-1080`. `_merge_way_out`'s one remaining
   hand-merge text for an unreadable patch (`flow.py:2203-2208`) is reached only for a record that
   has no digest or whose digest matches the file's bytes. In both cases a hand merge does
   release D.

## The whole patch (iteration 1's design, current line numbers)

**One release rule, one comparison.** `merged._is_this_patch` (`merged.py:296-300`) is the only
comparison. It asks whether a digest is the patch's sha256 now, and it is never true when the
patch cannot be read. `marked_for_this_patch` (`:273-279`) and `for_this_patch` (`:282-293`) both
call it. `for_this_patch` returns `True` when every digest on the record (`patch_digest`, and
`merge_eligible_patch` if present) matches, `False` when one does not, and `None` when the record
has no digest key.

**`merged_into`** (`merged.py:88-150`): after the existing `counts_into` refusal, a record whose
`for_this_patch` is `False` is "not merged". It prints a `merged:` line modelled on that refusal
(`:142-149`). This runs with or without a target, so a #186 dependent with no target is covered.

**Publish writes the digest** (leg f): `publish.py:393` computes `merged.patch_hash(d)` just
before the steps that `git apply` the same file. `:443` stores it as `"patch_digest"`
(`merged.PATCH_DIGEST`, `merged.py:55`) in the new-PR and stacked-PR record. The `Onto branch`
writer (`publish.py:565-573`) is untouched, as (f) says.

**Hold lines (flow.py).**
- Stack mode, `_runnable`: a prerequisite whose record counts for D's base but whose digest is
  rejected goes into `older` (`:1244`, `:1309-1316`), never into `unmerged`, `carryable` or the
  squash path. Its own hold line is `:1338-1342`, and the runnable condition includes
  `not older` (`:1425-1427`).
- Merge mode: such a prerequisite stays in `unmerged`, and `_merge_way_out` calls
  `_older_attempt` (`:2190-2192`) before the "reopen it" and "not marked, merge by hand"
  branches. The superseded "merge this PR by hand as it stands" text is gone.
- `_merge_prereqs` judges a prerequisite's own prerequisite by the same `_released` (`:2330`).
- `_uncounted_squash`'s docstring (`:1538-1544`) now says a counting record can be a merged PR
  refused for its digest, and that returning `""` keeps it off the "drop the edge" path.

**The no-digest note (e).** `_released` (`:1432-1438`) calls `_note_no_digest` (`:1441-1477`)
only after a yes. One `noted` set per run (`:3905`) is passed to `_merge_prereqs` (`:3907`) and
to every wave's `_runnable` (`:3948`), so the note prints once per prerequisite per run, with its
own `flow: note —` prefix.

**Tests that pinned the opposite (Supersedes)**, reversed in iteration 1:
`test_merging_a_pr_for_another_patch_by_hand_does_not_release_the_dependent`
(`test_merge_resume_stranded_prereq.py:1534`), `_old_head_held` (`:1315`), and the marked
unreadable-patch case (`:928`). The last one was not in the brief's Supersedes list. Its old
second half asserted that a hand merge releases D, which contradicts the brief's fail-closed rule
and (h). **The human should confirm that reversal.**

## Alternatives ruled out (with cost)

- **Iteration 3: skip the note for an `Onto branch` record.** One condition (diff above), against
  about 8 lines for the reword. Rejected: it leaves the one unchecked release that says nothing,
  against brief.md:49 ("trusted, with the note").
- **Iteration 3: give the `Onto branch` note a step.** The only step I could name is to drop the
  brief's `Onto branch` field and publish the rebuild as its own PR, which is what publish's own
  refusal says (`publish.py:531-533`). I did not add it. No test here can run that path (it needs
  the `Onto branch` publisher against a merged host PR), and a step nobody has run is the kind of
  defect iterations 1 and 2 were sent back for. The note states the fact, and publish names the
  way out if the operator tries.
- **Iteration 3: make the `Onto branch` writer store a digest too.** Rejected: brief (f) says that
  writer is NOT changed. Its record would then be refused for a no-target dependent after a
  rebuild, which changes release behaviour the carry-forward did not ask about.
- **Iteration 2: probe at hold time whether the accepted patch still applies**, then give one
  step or the other. Merge mode's `_merge_way_out` has no checkout at hand. The probe would add a
  fetch plus a `git apply --check` per older-attempt prerequisite per dependent: about 30-40
  lines, plus a new failure mode. Publish already runs this check when it matters, and names the
  problem (`publish.py:400-402`).
- **Iteration 2: rebase the patch inside publish** (`git apply -3`). Rejected: it changes publish
  for every bundle, which is outside this brief.
- **Note printed inside `merged_into` with a `noted=` keyword.** `test_flow_slice.py:1991` asserts
  `merged_into` is called with exactly `(cfg, "X", "org/repo", "main")`. Changing that would pull
  `test_flow_slice.py` (2000+ lines, also touched by the 671/782 folds) into the patch and C4's
  test list. Keeping the signature and noting in flow costs about 30 lines and one extra record
  read after a yes.
- **A module-level memo in `merged.py`, reset per run.** Rejected: hidden global state, shared
  across test cases by direct `_runnable` calls.
- **Digest check before the `gh` read in `merged_into`.**
  `test_a_pr_for_another_patch_costs_the_walk_no_gh_read` pins 2 reads, and the `merged:` line
  could not then say "merged".
- **Make the walk's `takes()` also check `patch_digest`.** Out of scope: the brief calls the walk's
  rule "already correct".

## Not done / out of scope

- The deferred findings (`deferred-findings.json`) need human judgment and are not build work.
  I did not act on them. They include rule (e) itself and the adversary's probe 1 (inside a
  single merge-mode run, `merge_wave` → `_merge_one(mark=False)` can still merge an old PR for a
  bundle rebuilt in that same run).
- A dependent with no target whose prerequisite is an older attempt gets the #186 "not ready" line,
  with no re-publish step (`flow.py:1290-1292`). The brief asks only that the merge not count for
  it (Cases: "the digest rule still applies"). This is unchanged since iteration 1.
- The stack-mode pre-wave carry (`_carry_finished`), `merged.is_merged` and its callers, and a
  back-fill of digests are unchanged, as the brief scopes them.

## Sign-off decisions carried from Plan (not external dependencies)

**(e), the no-digest rule.** As the brief asks, a record with no digest is trusted, with one note.
The brief's own repro for the unmarked shape (`_opened("P")` with no digest, `_rebuilt_patch`,
`_merged_by_hand`, `_run(["D"])`) still reaches COMPLETE with `P.txt` after this patch. The only
difference is the note. Every `publish.json` on disk today is in that state until it is
re-published. Reversing the rule is a one-line change in `merged_into` (treat
`for_this_patch(...) is None` like `False` when the patch is non-empty and the record is not
`"stacked"`), plus flipping the (e) tests and every existing test that hand-merges a fixture PR.

**Deviation from the brief, kept from iteration 2.** The brief's fail-closed rule says a hold line
"gives `pdca publish <id>`". For the unreadable-patch hold line I give the restore/rebuild step
instead, because publish reads the same file and cannot push it. The older-attempt lines (MERGED,
OPEN, CLOSED, unknown state) still give `pdca publish <id>`.

## Refuting my own test (forced)

- **(a) Genuine red? Yes.** `engine/scripts/run-verify.sh` (the C4 gate, run from the instance
  root with `PDCA_BUNDLE` and `PDCA_WORKTREE` set, under `timeout 1800`) reverted the production
  hunks, kept the tests, and got `FAILED (failures=9)` for the stack module (43 tests) and
  `FAILED (failures=21)` for the merge module (142 tests). No module failed to load (no
  `_FailedTest` in the log). The green leg was `OK` / `OK`, and the verdict `PDCA-EVIDENCE: C4
  PASS`. On the red leg the new test fails at `assertEqual(len(notes), 1)` with "0 != 1": the base
  prints no note at all.
  I also ran the current tests against **iteration 2's** production code (its `flow.py` and
  `merged.py` hunks applied, current tests kept). Exactly 2 cases failed. The new test failed
  because the note began "carries no patch digest (it predates #865) … re-publish it (`pdca
  publish P`)", which is the wrong note the reviewer reported. The (e) test failed on the missing
  "if publish refuses it …" clause. So the new assertions catch this iteration's change, not
  only the original fix. The worktree was restored from `patch.diff` and checked byte for byte
  (`git diff | cmp - patch.diff`).
- **(b) Production path? Yes.** The test drives `flow.flow_ids` through the real `_runnable`,
  `_released`, `merged.merged_into`, `merged.for_this_patch` and `_note_no_digest`. Stubs, as the
  module already had them: `gh pr view` (a stub in front of `subprocess.run`), the build leaf
  (`_drive_wave`, which records the names it was given), `_publish_bundle`, `draft_texts` and
  `do_plan_batch`. Nothing in the note's path is stubbed.
- **(c) Fixture includes the fault? Yes.** The record has the shape `_publish_stacked` writes
  (`mode: "stacked"`, a `base` of `<remote>/<branch>`, a `pr_url`, no digest key;
  `publish.py:565-573`). The PR reads MERGED, and the dependents have no target, which is the
  only case where such a record releases anything. That is the exact cell the reviewer found.
  The fault is the note's text, and the test asserts that text.

## Other checks

- C4: `PDCA-EVIDENCE: C4 PASS` (above). Log: `build/c4-865-v3.log` in the worktree.
- T3 (`engine/scripts/run-suite.sh`, under `timeout 3000`): root suite `Ran 52 tests … OK`,
  offline driver suite `Ran 3027 tests … OK (skipped=2)`, `PDCA-EVIDENCE: root suite OK, driver
  suite OK`. Log: `build/t3-865-v3.log`.
- T2: `lint_docs.py` → `lint_docs: OK`. `render_site.py --check --out build/site-865-v3` → 70
  pages, link audit OK. These are the two commands `run-docs-check.sh` runs. I ran them directly so
  the render output stays in the worktree's gitignored `build/` and not in a temp directory.
- Commit-ready: the target has no formatter or pre-commit config (no `.pre-commit-config.yaml`,
  `pyproject.toml` or `setup.cfg`; `template/pyproject.toml.jinja` is for rendered instances), no
  workflow runs a Python linter, and no git hooks are installed. Every added Python line is ≤ 100
  characters and every added docs line ≤ 82, and `git diff --check` is clean.
- **Conflicts with 861 / #906:** both edit `_runnable`'s hold lines and `docs/07-crosscutting.md`,
  and #906 also edits `test_merge_resume_stranded_prereq.py`. Expect a rebase. This iteration's
  docs edit is one sentence (`:1022-1025`).

No new external dependency. Nothing in this iteration needs a NEEDS-HUMAN marker beyond the
sign-off decisions above, which the brief already raises.
