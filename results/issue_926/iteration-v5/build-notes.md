# Build notes — issue #926 (no-pr-hold), iteration 5

Base: the worktree at `665fae3` (`pdca-integrate: issue_911`): main 43b112c + #782 + #865 +
#911, the fold the brief names as `$PDCA_VERIFY_BASE`. Every `path:line` below is on that
base with `patch.diff` applied, unless it says "base". Paths are under
`template/src/pdca_harness/` unless they start with `docs/` or `template/tests/`.

The iteration-4 carry-forward says round 4's production fix is sound and asks for three
narrow items, each with its own test leg, and nothing else. So this attempt starts from
`iteration-v4/patch.diff` (it applied cleanly to `665fae3`) and changes only what the three
items need. Everything else in round 4's patch is byte-for-byte unchanged.

## Item 1 — a finished id held "no-pr" on a re-run goes into `held_finished`

**What changed.** `_carry_finished` takes a new keyword, `no_pr` (`flow.py:2384`): the
finished ids the run's no-PR check held. In the per-target loop, such an id is marked not
clean, with reason `_NO_PR_CARRY` and hint `"no_pr"`, and its PR state is not read
(`flow.py:2476-2478`). Everything after that is the carry's existing not-clean path, with no
new rule:

- it is left out of the fold (`clean`, `flow.py:2499`), so its branch never reaches the line;
- it goes into `held`, which is `_drive_and_act`'s `held_finished` (`flow.py:2544`), so
  `_runnable` holds every bundle whose plain `Depends on` names it (`flow.py:1329`);
- `_cascade_not_clean` (`flow.py:2490`) marks the finished ids built on it as not clean too
  (#652), so their dependents wait as well;
- a finished id with no patch whose `Depends on` reaches it waits with it (#728,
  `flow.py:2559`);
- it gets the carry's one stderr line, which names the bundles it holds and points at its
  hold line for the step. From the format at `flow.py:2552-2555`, with `_NO_PR_CARRY`
  (`flow.py:2041`) and the new hint (`flow.py:2037`): "flow: issue_A (finished in an earlier
  run) is not carried onto pdca-integration/main-r…: no PR holds its accepted patch (its hold
  line above says why) — holding issue_B this run; take the step that line gives, then
  re-issue." I kept the hold line's own phrase ("is on no PR against its target") out of this
  line, so each held bundle still has exactly one hold line.

`_drive_and_act` passes the ids its `_NoPrCheck` has held (`flow.py:4153-4154`). By then
those are the terminal filter's answers (`flow_ids` runs first) plus any adoption's, so the
check is not re-run and nothing is read twice. Under merge mode the carry does not run at all
(`flow.py:4149`), and there `_runnable` already holds a dependent of a stale prerequisite
through `merged.merged_into`'s digest test (#865, `merged.py`'s `for_this_patch` call in
`merged_into`), so nothing changes there. I read that from the code; no new test covers
merge mode for this item.

Docstrings: `_carry_finished` (`flow.py:2441-2446`), the `holds` paragraph of
`_drive_and_act` (`flow.py:4030-4031`), and the comment at `flow.py:4142-4143`. Docs 07: a
clean prerequisite is now one "the no-PR check above did not hold"
(`docs/07-crosscutting.md:919-920`), and the cascade sentence says "by the no-PR check or
from its PR state and head" (`:926`).

**What I ruled out, with the cost.** The narrower option ("A") was to add the held ids to
`held_finished` in `_drive_and_act` and drop them from the `finished` list passed to
`_carry_finished`: about 4 lines, against about 10 for what I did (1 keyword, 3 loop lines, 1
hint, 1 constant, the call-site keyword). Option A fixes probe P2 but misses two cases that
the existing carry already handles for any not-clean id:

1. A finished C built on A's earlier attempt (C `Depends on: A`, published while that attempt
   was current) has A's old commit on its branch. With A dropped from the carry's list,
   `_cascade_not_clean` never sees A, C is judged clean and carried, and C's dependent gets
   the rejected attempt through C. The third new test is this case. Against round 4's code
   it fails with "carried issue_A, issue_C … before wave 0" and B COMPLETE
   (`build-verify-vs-v4.log:365-382`). Under option A it would say "carried issue_C".
2. A finished id with no patch whose `Depends on` reaches A: `_reached` stops only at fold
   candidates, so with A dropped that id is not held, and its own dependents are built on a
   base missing A. I reasoned this one from the code and did not test it.

The extra 6 lines buy both, through code that already exists. That is why I chose this one.

## Item 2 — a record with no `repo` field is this repo's

`publish.on_pr_target` now reads a missing `repo` as the target's repo before it tests the
record (`publish.py:878`). That is the reading `_batch_branch_producer` uses
(`publish.py:962`). Docstring: `publish.py:875-876`. `merged.py` is not edited, as the brief
says: the record is copied with `repo` filled in, then `merged.counts_into` is asked as
before. Only a missing key counts. A record whose `repo` is present but empty, or names
another repo, is still off target, which is `rec.get("repo", repo_spec)`'s rule too.

The off-target hold line now reads the repo the same way (`flow.py:2875`). So a no-`repo`
record held for its base reads "is for org/repo @ main", not "is for ? @ main". This is one
expression. I changed it because otherwise the line would point at the repo as the cause when
the check no longer treats it as one. Docs 07: `docs/07-crosscutting.md:868-869`.

## Item 3 — the merge-mode sentence, narrowed

`docs/07-crosscutting.md:891-893` now says "a bundle whose record names no PR, in a wave that
is not the last, still stops that wave's merge, and the run exits 1, as before".
`_merge_one` stops only on an empty `pr_url` (`merge.py:784`). A record that still names an
earlier attempt's PR does not stop it. That case is #864's (PR #910), so the docs say nothing
about it here.

Its test leg is the existing (h2) guard,
`test_merge_mode_stops_on_a_non_final_wave_bundle_with_no_pr`
(`template/tests/test_flow_no_pr_hold.py:623`). It is exactly the narrowed sentence's case:
N's `gh pr create` fails, so its record names no PR, the merge stops ("wave 0 did not merge;
STOPPING"), and the run exits 1. It is green in every run below. A docs-only change has no
production code to revert, so no new red leg is possible for it. The other case (an earlier
attempt's URL) needs a green checks rollup, which the fixture's `gh` stub cannot give (the
adversary hit the same limit), and changing it is #864's job.

## The test file — `template/tests/test_flow_no_pr_hold.py` (32 cases, 3 new)

| Case | Item | Line |
|---|---|---|
| `test_a_finished_prerequisite_on_no_pr_is_not_carried_into_its_dependent` | 1, probe P2 | `:391` |
| `test_a_finished_id_built_on_one_held_on_no_pr_is_not_carried_either` | 1, the cascade (#652) | `:422` |
| `test_a_record_with_no_repo_field_is_this_repos` | 2, probe P1 | `:506` |

- **P2** reproduces the adversary's probe. A is published (`a.txt`), iterated, and its rebuild
  (`a2.txt`) is accepted with its texts failing, so it is never published. Then `pdca flow A
  B`, with B `Depends on: A`. It asserts that B stays PLANNED with no record, that no `carried
  issue_A` line appears and the carry's not-carried line does, that B is "skipped —
  prerequisite(s) not ready (A)", that the holds are `{A: no-pr}` with one hold line, and
  exit 1 (B left unbuilt, so 1 wins over 3, `cli._results_rc`). Then it follows A's line: the
  real `pdca publish A` pushes the rebuild and is refused as a duplicate of the open PR, the
  PR's URL goes back in the record, and the re-run is clean. A is carried, B is COMPLETE, and
  B's PR diff is exactly `a2.txt` and `b.txt`: the accepted A, not `a.txt`.
- **Cascade**: `pdca flow A C` builds C on the line holding A's earlier attempt (the test
  asserts C's PR diff is `a.txt` and `c.txt`). Then A is iterated and its rebuild is never
  published, and `pdca flow A C B` runs with B `Depends on: C`. It asserts B stays PLANNED,
  nothing is carried, C's line names A as the cause, the holds are `{A: no-pr}`, and exit 1.
- **P1**: a COMPLETE L whose record has no `repo` and no digest, its PR open. `pdca flow L` is
  clean, with exactly one note, and the record is unchanged (its `pr_url` is kept). Then the
  brief is retargeted to `release`, and the same record is held off-target, its line naming
  "org/repo @ main". So the rule is "missing means this repo", not "missing matches anything".

**One fixture change.** The `gh` stub now reports an opened PR's head as GitHub does: its
branch's tip on origin (`template/tests/test_flow_no_pr_hold.py:206-212`). The carry needs
it. `_finished_head` (`flow.py:1958`) calls a finished id not clean when the head is empty
("PR head (none reported) is not in …"). With the old stub's `headRefOid: ""`, no carry could
happen in this fixture, and probe P2 could not be reproduced. Only `_finished_head` reads an
OPEN PR's head (`merged.merged_head` needs MERGED), and none of round 4's 29 cases reaches
the carry. All 29 pass unchanged.

## Evidence

All runs used the project's own scripts in `engine/scripts/`, each under `timeout`.

- **C4, `run-verify.sh`, on the final patch** (`build-verify.log`): `PDCA-EVIDENCE: C4 PASS —
  red without the fix, green with it`. Green leg: 25 + 32 + 142 tests OK. Red leg (base):
  the new file `FAILED (failures=22)` of 32, every one a `FAIL` (an assertion), no `ERROR`.
  The two other touched test files are OK on both legs.
- **Against round 4's production code**: `iteration-v4/patch.diff`'s production and docs
  hunks plus this round's test files (`build-vs-v4/patch.diff`), put in the worktree for the
  run and then restored. `git diff 665fae3 | cmp - patch.diff` was clean afterwards. The
  same runner gives a green leg `FAILED (failures=3)` of 32: exactly the 3 new cases, each on
  the symptom the review reported (`build-verify-vs-v4.log:365-414`):
  - P2: "carried issue_A (finished in an earlier run) onto … before wave 0", then B
    COMPLETE;
  - cascade: "carried issue_A, issue_C …", then B COMPLETE;
  - P1: "its PR (https://example.test/pr/L) is for ? @ main, but its brief now targets
    org/repo @ main", exit 3.
  This comparison is what ties this round's tests to this round's changes.
- **T3, `run-suite.sh`** (`build-suite.log:2413-2417`): root suite `Ran 52 tests … OK`;
  driver suite `Ran 3061 tests … OK (skipped=2)` (round 4: 3058, plus the 3 new);
  `PDCA-EVIDENCE: root suite OK, driver suite OK`. After this run I reworded one sentence of
  the `_carry_finished` docstring (`flow.py:2441-2446`) and nothing else. The patch it ran
  on is kept as `build-vs-v4/suite-run.patch.diff`, and diffing it against `patch.diff`
  shows only that docstring. C4 was then re-run on the final patch (the result above).
- **T2, `run-docs-check.sh`**: `docs lint clean, site render + link audit clean` (70 pages),
  run after the last docs edit. The target CI's two other docs checkers, run from the base
  commit as its CI does (`git show 665fae3:<checker> | python3 -I -`): `docs_links: 631
  relative links in 76 Markdown files, 0 broken`; `adr_index: 14 ADRs, 0 problems`.
- **C5, `run-prod-path.py`**: `1 added driver-suite test(s) import the production package
  'pdca_harness'`.
- **Commit-readiness**: the target has no pre-commit config, no active git hooks (only
  `*.sample`, no `core.hooksPath`), and no formatter or linter config. `git diff --check` is
  clean, and no added line is over 100 characters (counted per character, not per byte).

## Self-refutation (forced)

- **(a) Genuine red? Yes.** On the base, `run-verify.sh` reverts the production hunks in
  place: 22 of 32 cases fail, all on assertions (the module loads, since it imports base
  modules only). The binding red for this round is the one against round 4's code, where
  exactly the 3 new cases fail and the other 29 pass. P2 and the cascade fail there because
  B ends COMPLETE on A's rejected attempt. P1 fails because the record is held as off-target.
- **(b) Production path? Yes.** The route is `cli._flow` → `flow.flow_ids` (the real
  terminal filter and `_check_no_pr`) → `_drive_and_act` → the real `_carry_finished` (a real
  `integrate.carry_view` fetch, a real fold onto a line on the bare `origin`) → the real
  `_runnable` → the real `_publish_bundle` / `publish.publish`. The step is followed with the
  real `publish.publish`, whose return code and stderr the case asserts. Only the build and
  accept, the texts pre-pass and `gh` are stubbed.
- **(c) Fixture includes the fault? Yes.** A's earlier attempt is really published (a real
  push, its PR opened in the stub), and its rebuild is really accepted and never pushed, so
  origin's `fix/A-fix` really holds `a.txt`. The stub reports that real tip as the PR head,
  and that is why the carry folded it on round 4's code ("carried issue_A … at e67f6d5…" in
  the vs-v4 log). For the cascade, C really is built on the line holding A's earlier merge
  (asserted from C's PR diff). For P1, the record on disk really has no `repo`.

## Not changed, and why

- **The `base_remote` false hold** (adversary finding 2): out of scope this round per the
  sign-off ("fails safe; follow-up").
- **Adopting an open PR** (#928): out of scope.
- **`merged.py`**: not edited, as the brief says. A no-`repo` legacy record still does not
  count as merged for a dependent (`merged.counts_into`). That rule is merged.py's, not this
  check's.
- **The #843 annotation** (the brief's Supersedes): a tracker write at publish, not done
  from Do.

## Files I wrote outside the three artifacts

In the bundle directory: `build-verify.log`, `build-suite.log` (both replace round 4's builder
logs of the same names; the gate's copies of round 4's runs stay in
`iteration-v4/gate-logs/`), `build-verify-vs-v4.log`, `build-vs-v4/patch.diff` (the patch for
the round-4 comparison) and `build-vs-v4/suite-run.patch.diff` (the patch the T3 run used).
The test file is at the brief's path in the bundle (`template/tests/test_flow_no_pr_hold.py`)
and in the worktree, where it is marked intent-to-add (`git add -N`) so `git diff` shows it.
I deleted nothing.
