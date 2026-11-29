# Build notes — #921 merge-mode remark round: open and build (stage 1 of #840), iteration 6

Target: eduralph/pdca-harness @ main, built in the worktree off the stacked base
`pdca-integration/main-r779a4b382b38` (HEAD `8268424`, "pdca-integrate: issue_893", the
bundle's `stack-base-tip`). "new `file:line`" is a line in the patched tree; "v5 `file:line`"
is a line in iteration 5's tree (the lines the sign-off cites); "base `file:line`" is a line
on `8268424`. Paths are under `template/src/pdca_harness/` unless shown.

This iteration starts from iteration 5's patch (`iteration-v5/patch.diff`, applied as is; it
applied cleanly to `8268424`) and fixes the four items the human listed at sign-off, in
place. Items 1, 3 and 4 each have a test that is red against iteration 5's code. Item 2 is a
test-only item (the code was right): its test is green against iteration 5 and red against
each of three mutations of the rule it pins. Nothing else in the design changed; a summary
of the design is at the end so these notes stand alone.

## What changed (one entry per sign-off item)

1. **A merge commit with its own edit passed the "only this run's work" check.**
   `_not_only_pushed_here` listed extra commits with `git rev-list --no-merges` (v5
   `remark_round.py:274`), so it never looked at what a merge commit changes itself. Now one
   `git rev-list --parents <head> ^<pushed> ^<base_remote>/<base>` pass (new
   `remark_round.py:278-279`) lists every commit on the head that is neither this run's nor
   the base's, with its parents. A commit with fewer than two parents is refused as before
   (new `:283-288`, same message). Each merge goes to the new `_not_a_clean_merge` (new
   `:297-327`), which refuses unless the merge has exactly two parents, `git merge-tree
   --write-tree --no-messages <parent1> <parent2>` exits 0 (new `:308`; exit 1 means a
   conflict, so the merge holds a hand resolution), and the merge's own tree equals the tree
   merge-tree printed (new `:323`). Any git failure is a refusal too, and the message says
   merge-tree needs git 2.38 or later. The refusal line names the PR, the commit this run
   pushed, the head found and the merge commit: "remark round not opened for <PR>: the PR
   head holds work this run did not push — this run pushed <sha> to fix/50, and the PR head
   is <sha>; merge commit <sha> on it is not the clean merge of its parents: it carries an
   edit of its own (GitHub's conflict editor, or `git merge` and then an edit); a round
   records only the work this run pushed". Then the run stops as #838 leaves it. It still
   runs after the fetch and before anything is archived (new `:421`). A merge made by the
   merge step's own `gh pr update-branch` (new `merge.py:943-959`) is a clean merge, so it
   still opens a round, and the existing test for that case still passes.
2. **The exact `path:line` boundary had no test.** No production change: `_held`'s regex
   (new `remark_round.py:816`, v5 `:766`) was already right. The test the sign-off named
   now has a second leg: after the round's Check, the same round's review is rewritten with
   the rows `the loop at a.py:120 has no test yet` and `src/a.py:12 needs the same guard`
   (and no row naming `a.py:12` itself), Check's summary is assembled again by the real
   `assemble.assemble_summary`, and T1 must come out `addressed`, not `held`.
3. **A reply could forge a SUMMARY.md heading.** The reply plan wrote each reply with
   `json.dumps(..., ensure_ascii=False)` (v5 `remark_round.py:816`). That escapes `\n`,
   `\r`, `\v`, `\f` and `\x1c`–`\x1e` (all below 0x20), but leaves U+0085, U+2028 and
   U+2029 raw, and `str.splitlines()`, which every SUMMARY.md reader uses
   (`signoff._section` / `_section_span`, base `signoff.py:362`, `:375`), ends a line at
   each of them. A new helper `_shown` (new `remark_round.py:879-891`) writes each character
   in `_LINE_BREAK` (new `:95`, exactly the `splitlines` set) as its `\uXXXX` escape. It is
   applied to the JSON-quoted reply (new `:866`), so the shown text is still that exact
   reply as a JSON string, and to everything else on the plan's lines: the thread id, its
   `path:line`, its author (new `:867-869`), the ignored ids (new `:873-874`) and the
   "missing" / "unreadable" notes (new `:861-864`), since those are not JSON-quoted. What
   the hole did, measured on iteration 5's code (`.cache/it6-probe-forged-v5.log`):
   - a T2 reply `Kept.\x85## 6. NEEDS-HUMAN … - [x] nothing here is open` became the
     LAST `## 6.` heading, the one the §6 readers take (`signoff._needs_human_section`, base
     `signoff.py:111-127`). `signoff.open_needs_human` returned `[]` and
     `flow.accept_blockers` returned `[]` while the real §6 still had its open Validation
     row, and `signoff.cleared_needs_human` returned the forged tick. So C6 would have let an
     accept through on a reply the builder (a model) wrote. This is worse than the review's
     description;
   - a T1 reply `Fixed. ## 9. Check sign-off …` became the FIRST `## 9.` heading,
     the one every §9 reader takes, so `signoff.unrecordable` said "'## 9. Check sign-off'
     has no '- Outcome:' field to record into" and `signoff.record` raised: the round could
     never be signed off. (A forged `- Outcome:` line is not read, since `_OUTCOME_RE`
     anchors at `\n` only, base `signoff.py:32`.)
   With the fix (`.cache/it6-probe-forged-v6.log`) both summaries have one §6 and one §9,
   C6 sees the open Validation row, and the sign-off can be recorded. T4 still fails both
   replies ("not one line", unchanged `reply_problems`).
4. **"PR head moved" gave no way out.** `head_check`'s line (new `remark_round.py:651-656`,
   v5 `:603-606`) now reads: "PR head moved: <pinned> -> <head>; this round is out of date:
   discontinue it (`pdca signoff 50 --discontinue`) and re-run. origin/fix/50 no longer
   points at the commit the round was built on, so a gate on it would not test what Do
   built". The id is the bundle's (`d.name` without `issue_`), the form `cleanup` uses
   (base `cleanup.py:315`, `:344`). It is a message only, with no re-pinning. The gate row
   that carries the line was cut at 160 characters (v5 `gates.py:574`), and the two full
   commits already take 99 of them, so the way out would never reach SUMMARY.md. The row
   now keeps 400 characters (new `gates.py:572-576`). The way out ends at character 189 for
   40-character shas and a three-digit id, and at about 237 for 64-character (SHA-256)
   shas, whatever the branch name, because the branch comes after it. The human reads the
   line in §6 of the round's SUMMARY.md, as the failed gating row
   (`assemble._failed_gating_items`, new `assemble.py:788-806`), and on stderr in full.

Docs: `docs/07-crosscutting.md` says a merge on the head must be the clean merge of its
parents (`git merge-tree --write-tree`, git 2.38 or later; new `:1122-1126`), that a moved
branch leaves the round out of date and how to discontinue it (new `:1134-1137`), and that a
line-ending character in a reply shows as its `\u` escape (new `:1144-1145`). Module and
function docstrings in `remark_round.py` say the same (new `:28-32`, `:248-258`, `:351-354`,
`:634-636`).

## Calls I made (for the human to check)

- **Item 1 leaves the base's own merges out.** The adversary's sketch lists `git rev-list
  --merges head ^mine`. I kept `^<base_remote>/<base>` in the list, as iteration 5 did.
  Without it, every merge already on main (for example "Merge pull request #900") would be
  checked too, and any of those that resolved a conflict would refuse a round over work that
  is the base's, which `drift` applies anyway. A stale local base ref can only add commits to
  the list, so it can only refuse more, never let more through.
- **Item 1 trusts git's merge to match GitHub's.** A clean `gh pr update-branch` merge is
  compared with a local `git merge-tree --write-tree`. If GitHub's merge ever differs from
  local merge-ort for the same parents (rename detection, say), or the operator's git config
  changes merge options, the round is refused with a line naming the merge. That fails
  closed and says why. The fixture's update-branch is a real local `git merge`, so the test
  for that case cannot show GitHub's own behaviour; the Validation row already asks for a
  real round on a real host.
- **Item 1 adds a git version need, only for rounds.** `git merge-tree --write-tree` came in
  git 2.38 (October 2022). On older git a round whose head holds any merge is refused, with
  the version in the line; a head with no merge on it never calls merge-tree. This host has
  git 2.53. No doctor row was added: nothing in the build was blocked, and a WARN row for
  every instance seemed wider than the sign-off allows. If you want one: `id = "git >= 2.38
  (remark rounds)"`, `cmd = "git merge-tree --write-tree HEAD HEAD"`, `level = "WARN"`.
- **Item 3 escapes, and does not replace.** `signoff.record` turns line breaks into spaces
  (base `signoff.py:296`), but the reply plan shows the text #923 will post and the human
  signs off, so the plan must show it exactly. An escaped JSON string reads back as the
  reply (the test checks `json.loads` of each shown reply against the raw one).
- **Item 3 does not touch the brief.** The round's carry-forward block in `brief.md` and the
  builder notice (`_thread_lines`, new `remark_round.py:586-595`) quote each line of a
  thread's body with `> `, but print the thread's id, path, author and url unescaped. I
  checked whether that matters: the brief's field readers take the first match of each field
  (`brief.parse_fields` `setdefault`, base `brief.py:23-31`; `whole_field`, `:37-67`), so a
  forged field line in the appended block cannot override a field the brief has; it could
  only add one the brief lacks, and only through a host-supplied path or login holding
  U+2028 on a collaborator's thread. I left it, since the sign-off said not to widen scope.
  If you want it closed, it is `_shown(...)` on those four values in `_thread_lines`.
- **Item 4's "re-run" leads to a held bundle.** After `pdca signoff <id> --discontinue`, a
  re-run names the discontinued round and holds P and its dependents (iteration 5's item 4,
  `flow._terminal_hint` and the `"round"` hold). The line says what the sign-off asked for.
  What ends a discontinued round's hold is your §10 follow-up. Also unchanged: a failed
  gating C4 row is an `[impl]` §6 item, so with `auto_iterate` on, a moved head can be
  rebuilt on the same `pinned_head` and fail the same way until the auto-iterate budget is
  spent.
- **Item 2 re-runs the round's Check in the same test** instead of a second test method:
  same production path (`assemble.assemble_summary` → `record_reply_plan` → `_held`), and
  the rows sit in the test the sign-off named. The round is left waiting for its sign-off
  there, so the second assembly does not overwrite an accepted §9.
- **Size.** 221,905 bytes of patch (iteration 5: 208,142). Production code this iteration:
  +95 / −26 lines in two files (`remark_round.py` +92/−25, `gates.py` +3/−1); docs +12/−3;
  tests 52 → 55 cases, 1637 → 1766 lines. Added production lines over the whole patch are
  about 77 KB, under the 150 KB split threshold the sign-off used.
- **Left alone**: the code review's two minor notes outside the sign-off list
  (`ignored_threads` lists every round's ignored threads, which only matters once #923 allows
  a second round; the `getattr` on `remark_rounds`), and every deferred human decision.

## Rejected alternatives, with their cost

- **Item 1: keep `--no-merges` and add a second `rev-list --merges --parents` call.** Same
  checks, one more git call and about 4 more lines; one `--parents` pass gives both lists.
- **Item 1: refuse only merges with conflicts (merge-tree exit 1).** One comparison fewer
  (about 5 lines shorter), but it lets through exactly the review's probe: a clean merge
  with an edit added before the commit.
- **Item 1: rebuild the expected tree (base + contribution patches) and compare it with the
  head's.** Catches the same cases, but needs a temporary index and `git apply --cached` per
  archive, and a context patch can fail where git's three-way merge succeeds, a new
  false-refusal mode on every head the merge step updated: about 30 lines (iteration 5's
  estimate).
- **Item 3: `ensure_ascii=True`.** One word, but every non-ASCII character of a reply
  (`é`, `ü`, an emoji) would show as `\uXXXX`, so the human signs off a harder-to-read text,
  and it would not cover the id, path and author on the same line, which are not
  JSON-quoted. `_shown` is one helper (1 line of code) and 7 call sites.
- **Item 4: keep the 160-character cap and squeeze the line.** Two 40-character shas plus
  "PR head moved: " take 99 characters, leaving 61. "; round out of date: `pdca signoff 921
  --discontinue`, re-run" is 61 characters for id `921` and 62 for `1234`, so it breaks at
  four-digit ids; with SHA-256 the shas part alone is 147. It also drops the wording the
  sign-off asked for.
- **Item 4: put the advice first, the shas after it.** The shas then fall past 160 for any
  real branch, and criterion (2) needs both named in the failure.

## Tests

Three new cases and two extended ones in `template/tests/test_merge_remark_round_open.py`
(55 cases now), plus two helpers. `assemble` (an existing module) is now imported; the file
still imports no symbol the change adds.

| Item | Case | Red against iteration 5's code because |
|---|---|---|
| 1 | `test_r_a_merge_on_the_pr_head_with_an_edit_of_its_own_opens_no_round` (new `:1685`): after P's publish, main moves; a reviewer merges main into `fix/50` with `git merge --no-commit`, edits `b.py:4` and commits the merge (`_merge_main_by_hand`, `:1657`). Asserted on the fixture: the merge's parents are the pushed commit and main's tip, `rev-list --no-merges` finds nothing extra (so iteration 5's check passes it), its tree differs from `git merge-tree --write-tree` of its parents, and P's merge was tried on it (`_refused_merge_on_the_head`, `:1673`). Then: no round, P as #838 leaves it, one line naming the PR, "is not the clean merge of its parents", the pushed commit and the head. | a round opened on that head (`remark-round.json` written) |
| 1 | `test_r_a_merge_on_the_pr_head_that_resolved_a_conflict_by_hand_opens_no_round` (new `:1703`): main changes `a.py:12`, which P's fix changes too; the reviewer merges main into `fix/50` and resolves the conflict with main's line, dropping that part of the fix (asserted). Same checks; the line says "resolves a conflict between its parents by hand". | a round opened on that head |
| 1 | `test_r_a_head_the_merge_step_brought_up_to_date_still_opens_a_round` (unchanged, `:1719`): guards item 1 against refusing the merge step's own clean update. | green there too (a guard, not a regression test) |
| 2 | `test_d_only_a_row_raised_this_round_naming_the_exact_path_line_holds` (extended, `:743`, second leg from `:761`): rows `a.py:120` and `src/a.py:12` must not hold T1. | green against iteration 5 (the code was right); red under each mutation of `_held`'s regex: bare `re.escape(f"{path}:{ln}")` (the adversary's), no lookbehind, no lookahead (`.cache/it6-mutate-held.log`: each `{'T1': 'held', …} != {'T1': 'addressed', …}`) |
| 3 | `test_k_a_reply_cannot_start_a_line_of_its_own_in_summary` (new `:1155`): T1's reply forges a `## 9.` heading with U+2028, T2's a `## 6.` heading with a tick, using `\x85` and U+2029; the round waits for its sign-off. Asserted: one `## 9.` and one `## 6.` line by `splitlines`, `signoff.unrecordable` is "", `open_needs_human` is not empty, `cleared_needs_human` is `[]`, each shown reply reads back by `json.loads` as the exact reply, the verdicts are unchanged, and T4 fails both replies. | two `## 9.` lines (`2 != 1`) |
| 4 | `test_a_pr_head_moved_before_check_fails_the_verifier_naming_both_commits` (extended, `:631`): the row says "this round is out of date" and "discontinue it (`pdca signoff 50 --discontinue`) and re-run"; the round SUMMARY's §6 has the failed-gate row with the way out and the new head; no line suggests `pdca publish`. | the row is cut at 160 characters and has no way out |

## Runs

Quick runs used the command the C4 gate itself runs for this test (`cd template &&
PYTHONPATH=src python3 -m unittest tests.test_merge_remark_round_open`), each under
`timeout`. The gates were the project's own scripts from the instance root, each under
`timeout 3600` (the configured `default_timeout_secs`), with `PDCA_BUNDLE` = this bundle and
`PDCA_WORKTREE` = the worktree. Logs are in the worktree's git-ignored `.cache/`.

- **Green:** `Ran 55 tests … OK` (about 10 s).
- **Red against iteration 5's code** (this iteration's test file, iteration 5's
  `remark_round.py` and `gates.py`): `Ran 55 tests … FAILED (failures=4)`, exactly the four
  cases in the table for items 1, 3 and 4 (`.cache/it6-v5-red.log`). Item 2: see the table.
- **C4** (`engine/scripts/run-verify.sh`, on the final patch): green leg `Ran 55 tests …
  OK`; red leg (every production hunk reverted to the base) `Ran 55 tests … FAILED
  (failures=46, errors=6)`; `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`
  (`.cache/it6-c4-final.log`). By test method, 48 of 55 are red (unittest counts each
  failing subtest); the 7 that stay green are the "no round opens" cases (f ×2, j ×3, p ×2),
  the same 7 as in iteration 5, which the base also satisfies since it never opens a round.
  The worktree was byte-equal to `patch.diff` afterwards (sha256 `c776736a660c76bf…`).
- **T3** (`engine/scripts/run-suite.sh`, on the final patch): root suite (render +
  `copier update`) `Ran 52 tests … OK`; driver suite `Ran 3036 tests … OK (skipped=2)`
  (3033 in iteration 5, plus the 3 new cases). That covers `test_merge.py`,
  `test_merge_review_remarks.py` and the flow suites (`.cache/it6-t3-final.log`).
- **T2** (`engine/scripts/run-docs-check.sh`, on the final patch): `docs lint clean, site
  render + link audit clean`.
- **C5** (`engine/scripts/run-prod-path.py`): `1 added driver-suite test(s) import the
  production package 'pdca_harness'`.
- **Formatter / hooks:** the target configures none (no pre-commit config, no
  `core.hooksPath`, only `.sample` hooks, no Python linter config, no CI lint job). By the
  repo's own conventions, over the whole patch: no added Python line over 100 characters
  (the one long added line is a Markdown table row in `docs/09-configuration-reference.md`,
  from iteration 1), no trailing whitespace, no tabs; the touched modules compile; an AST
  check finds no unused import in `remark_round.py`, `gates.py` or the test file.
- **Patch:** `git diff 8268424` in the worktree, byte-equal to `patch.diff`; `git apply
  --check` passes on a clean export of `8268424` (`.cache/it6-fresh/`).

## Refuting my own test

- **(a) Genuine red? Yes.** Against iteration 5's code, the rejected approach, the cases for
  items 1, 3 and 4 fail on their own defect (4 failures): the round opens on the hand-made
  merge (both cases), SUMMARY.md has two `## 9.` lines, the moved-head row has no way out.
  Item 2's case cannot be red against iteration 5, whose code was right; it is red under
  each of three mutations of the boundary it pins. With every production hunk reverted
  (C4's red leg), 48 of 55 cases are red.
- **(b) Production path? Yes.** Item 1 runs `flow.flow_ids` → the real `merge.merge_wave` /
  `_merge_one` → `remark_round.open_round` → `_not_only_pushed_here` → `_not_a_clean_merge`,
  with real git (`rev-list`, `merge-tree --write-tree`) against a bare origin. Item 2 runs the
  real `assemble.assemble_summary` → `record_reply_plan` → `_held`. Item 3 runs the real
  round (the builder stub only writes the responses file) and reads SUMMARY.md with the real
  `signoff` readers and `cli.contribution_problems`. Item 4 runs the real `gates._run_one`
  round rung → `head_check` and the real §6 assembly. Stubbed, as before: the model leaves,
  `flow._publish_bundle` (cuts and pushes to the real bare origin), `publish.draft_texts` and
  `gh`.
- **(c) Fixture includes the fault? Yes.** Item 1's merge commits are real, pushed to the
  bare origin from a second clone, and the test asserts the fault is there: the parents,
  nothing found by iteration 5's `--no-merges` check, a tree that differs from the clean
  merge (or the fix's line dropped), and the merge tried on that head. Item 3's replies
  really hold U+2028, U+2029 and `\x85`, and on iteration 5's code they did forge the
  headings (the probe log shows C6 reading an empty forged §6). Item 4's branch really moved
  on origin after the round's build. Item 2's rows are real near misses of `a.py:12`.

## Housekeeping

- Read beyond the brief, as the carry-forward points there: `iteration-v5/patch.diff`
  (applied as the starting point), `iteration-v5/build-notes.md`, `session-carry-forward`,
  and the three `check-*` reviews, for the findings behind the sign-off items. The
  `review-evidence/` probes they cite are not on disk; the new cases do what they describe.
- Two temporary local commits (iteration 5's patch, then this iteration's changes) kept the
  work safe while I ran iteration 5's code against the new tests. HEAD is back at
  `8268424` with every change uncommitted (`git reset --mixed`; the two new files are
  intent-to-add so `git diff` shows them). Nothing was pushed or opened.
- Scratch work is in the worktree's git-ignored `.cache/`: `it6-probe-forged.py` and its two
  logs (the forged-heading probe on iteration 5's and this code; the probe class also re-ran
  the inherited cases, which is noise in the v5 log), `it6-mutate-held.sh` and its log,
  `it6-fresh/` (a clean export of the base for `git apply --check`), and the logs
  `it6-v5-red.log`, `it6-c4-run.log`, `it6-c4-final.log`, `it6-t3-run.log`,
  `it6-t3-final.log`, `it6-t2-run.log`, `it6-c5-run.log`. Nothing was deleted; no remove
  command was run.
- The bundle's `test_merge_remark_round_open.py` is replaced with this iteration's copy,
  byte-equal to the one in the patch.

## The design (iterations 1–5, with this iteration's changes)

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
  merged in, each merge on it the clean merge of its parents (this iteration). The reopen
  snapshots the deferred ledger, the plan-advisory record, the round record and `brief.md`,
  runs iterate-do's pre-archive steps and `_archive_iteration`, then writes the record and
  the carry-forward; any failure or interrupt puts every file back.
  `_carry_forward_into_brief` is never called.
- **Build base** — first rung of `worktree._target`: a live round returns `pinned_head`;
  with worktrees off, `ensure` and `for_gate` fail closed, and every other in-place fallback
  of `ensure` does too.
- **Builder prompt** — `builder_notice`, from the record.
- **Verifier base** — rung 0 in `gates._run_one`: fetch `origin/<branch>`, fail the row with
  "PR head moved: <pinned> -> <now>; this round is out of date: discontinue it … and
  re-run" (this iteration) or "PR head unreadable: …", else `PDCA_BASE=origin/<branch>`.
- **drift** — target base + each `contribution` archive in order + `patch.diff`; never
  fetches the PR branch.
- **Reply plan** — `assemble.assemble_summary` passes this Check's own §6 rows to
  `record_reply_plan`, which records `verdict` + `reply` per thread and shows them before §9,
  every line-ending character escaped (this iteration); changed files come from `git apply
  --numstat -z`, a reversed-pass name only for a rename's source.
- **T4** — `cli.contribution_problems` adds `remark_round.reply_problems`; `_contribcheck`
  checks replies before its no-fix return.
- **Holds** — `publish.publish` refuses first; the wave loop names and holds every
  live-round bundle it drove, publishing or not; `_merge_one` refuses before its no-fix
  return; `merged.is_merged` / `merged_into` read a live round as not merged; `_runnable`
  holds its dependents, publishing or not; `cleanup` reports it and `revert` refuses it;
  `pdca signoff` exits non-zero on an accepted or discontinued round; `_merge_way_out` and
  `_terminal_hint` give the round line, any terminal state; a skipped terminal round bundle
  is held as `"round"` in `flow_ids`. An accepted round's line says how the round ends.
- **Size backstop** — an archive whose §9 is an accept is not a spent round.
- **Config / state / docs** — `[driver].remark_rounds` (warn and fall back to 0, like
  `merge_wait_secs`); `REMARK_ROUND` in `CYCLE_EVIDENCE_ONLY`, `REMARK_RESPONSES` in
  `DOWNSTREAM_OF_BRIEF`; `docs/07-crosscutting.md`, `template/pdca.toml.jinja`,
  `docs/09-configuration-reference.md`.
