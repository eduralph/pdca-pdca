# Build notes — #840 merge-mode remark round (iteration 2)

Builder rationale for the human at sign-off. Withheld from the reviewer.

## Base

- Built in `$PDCA_WORKTREE` = `/home/eddie/pdca/pdca-harness.pdca-wt-l0`, detached at
  `99cab81` (`pdca-integrate: issue_782`), the same base as iteration 1. 838's work
  (`_remarks_block`, `state.MERGE_REMARKS`) is in it (`merge.py:657`, `state.py:56`), so
  `Depends on: 838` holds. 838's record shape still matches the brief; nothing to re-resolve.
- Start point: iteration 1's `patch.diff` (it applied cleanly, its 16 tests passed on this
  base). The carry-forward rejected three specific defects, not the design, so this
  iteration fixes those defects inside that design rather than rebuilding it. Every line
  number below is on `99cab81` plus this `patch.diff`.

## What the carry-forward asked, and what changed

### 1. C5 (a) / adversary — a §6 finding that cites only `path:line` was ignored

Iteration 1 held a thread only when a §6 row contained its opaque node id.

- `template/src/pdca_harness/merge.py:751` `_names_thread(row, tid, path)`: a row now holds
  a thread if it names the id as a whole token, OR the thread's file as a path token that
  ends in the file's name (`a.py`, `a.py:12`, `src/a.py`, `target/src/a.py` all hold a
  thread on `src/a.py`; `a.pyc`, `my_a.py`, `a.py.orig` do not). Used at `merge.py:793`.
- `template/src/pdca_harness/flow.py:3773` the carry-forward now tells the reviewer (who
  reads `brief.md`) to name the thread id and `path:line` in any finding about a thread,
  and says such a thread is never resolved.
- Why file-level and not `path:line`: the thread's line is on the pinned head, the
  reviewer cites lines on the patched tree, so exact lines rarely match. Matching the file
  can over-hold (any §6 row that mentions the file holds the thread). That is the safe
  direction: the thread stays open for you, as the brief requires ("NEVER auto-resolved").
- Ruled out "hold every thread while any §6 row exists": the reviewer always writes the
  Validation row as NEEDS-HUMAN (`leaves.py:3529` for the stub; the real reviewer does the
  same), so every thread would always be held and leg (5) could never pass.
- Ruled out "require the id in the prompt, and check for it" as the only rule: a finding
  without the id would still need a fallback. The instruction is in the carry-forward;
  the mechanical rule does not depend on it.

### 2. C5 (b) — hunk text could authorize resolving an untouched file; quoted names missed

Iteration 1 read paths with two regexes; one matched `+++ b/a.py` inside a hunk, and
neither decoded Git's C-quoted names.

- `merge.py:786` now uses the harness's existing parser, `waves.diff_files`
  (`waves.py:476`): it reads only `diff --git` header lines (a hunk line always starts with
  ` `, `+`, `-` or `\`, so hunk text can never be read as a header) and decodes quoted
  names (`waves.py:413`), with its own test module (`template/tests/test_waves_quoted_paths.py`).
  The two regexes and `_touched` are gone; `merge.py:156` imports `waves` (no cycle:
  `waves` imports only `brief`, `state`, `config`).
- Ruled out `git apply --numstat -z` (git's own parser): run from a subdirectory of a repo
  it prints nothing (I reproduced it: from a subdir the output was `''`), and the bundle
  sits inside the instance repo, so it would need the target checkout passed down
  through `_answer_threads` → `_thread_verdicts` (cfg + `publish.json`'s `repo`, about 6
  more lines and a subprocess per merge) for no gain over a header-only parse.
- A forged header-only entry (`diff --git a/a.py b/a.py` with no change) is not a hole: I
  checked that `git apply --check` rejects such a patch ("patch with only garbage"), so
  publish cannot push it, and no thread is answered without a pushed round commit.
- Residual: an unquoted path containing ` b/` is ambiguous in a git header
  (`waves.diff_files`' own docstring says so). Only a file literally named that way hits it.

### 3. T5 / adversary / code review — a push whose record failed looked like someone else's push

Iteration 1 pushed, then wrote `round_commits`; a failed write left the harness's own
commit unrecognisable (direct publish returned `ROUND_HEAD_MOVED`, a flow re-run held D).

- Persistence order (AGENTS.md): `publish.py:694-708` builds the commit, writes its sha to
  `remark-round.json` as `pushing` (`publish.py:697`), and only then pushes. If that write
  fails, nothing is pushed.
- Recognition: `publish.py:665` — a branch tip equal to `pushing` is this round's own
  commit (it was built on `pinned_head`), so it is recorded, not refused.
- Records: `publish.py:735` `_record_round_commit` writes `publish.json` (`round_commits`
  once, the #839 marker hash) and then `remark-round.json` (`round_commit`, `pushing`
  dropped). A failed write prints that the commit is on the PR, that `pushing` is kept, and
  that `pdca publish <id>` (or a merge-mode run that waits for the bundle) finishes it.
- `publish.py:647` a round whose `round_commit` is recorded is done ("nothing to push").
- Flow re-run self-heal: `publish.py:763` `record_pushed_round`, called from
  `flow._merge_prereqs.takes()` (`flow.py:2142-2145`) before the marker is judged. It is a
  file read and nothing more for any bundle without a pending `pushing`. Without it, the
  re-run holds D with #839's line for a stale marker, which tells you to "close it,
  re-publish … and merge the new PR by hand" — wrong for a round bundle.
- Ruled out the tree-equality check (also suggested): it needs patch.diff applied to
  `pinned_head` in a scratch index and compared with the tip's tree (roughly 10–15 lines
  plus a temp index), and it would also accept a commit someone else pushed with the same
  tree, which the replies would then name as the round's commit. Sha equality on a record
  written before the push is exact.

### 4. Adversary — "(or raise remark_rounds), then re-run" does nothing

- Dropped the advice. `flow.py:3694-3697`: "Resolve them at the PR, then re-run." — the
  test follows it and the re-run merges P and builds D. Rounds open only in the run that
  stopped on the block (docstring at `flow.py:3650-3652`, docs `07-crosscutting.md:1128-1130`).
- Ruled out letting a re-run open rounds: that means re-driving a COMPLETE prerequisite
  through Do/Check inside #839's pre-wave walk (`flow.py:2078` onward). The brief puts the
  trigger in `_drive_and_act`'s merge branch and stranded PRs (839) out of scope.
- The same problem existed in the moved-head stop. `publish.py:671-677` now says the
  delta "needs a new remark round on the new head" (true wherever publish runs). The flow
  then says what happens: it opens the round, naming both shas (`flow.py:3741-3743`), or,
  with no rounds left, says the round's commit was not appended and that a human decides
  (`flow.py:3671-3674`, used at `:3689`, `:3697`, `:3708`, `:3717`). It no longer suggests a
  re-run there, because none would help (deferred finding 1 is that decision).

### Also fixed (code-review notes not in the carry-forward, small and clearly right)

- `flow.py:3683-3686`: the id filter runs before the "no threads" check, so a list with no
  usable id gives #838's stop, not "every thread was answered or declined".
- `flow.py:3721-3726`: an earlier round's thread still `open` (that round's commit never
  reached the PR) is dropped unless the host still lists it. Test: leg (g) with budget.
- `merge.py:744` `thread_where`: one `path:line` helper; flow uses it (`flow.py:3692`,
  `:3740`, `:3763`), replacing `flow._thread_where` and an inline copy in `_answer_threads`.

### Not changed, on purpose

- `leaves._pinned_plan_target` (`leaves.py:4019`, code-review reuse note): the plan review
  runs only from the Plan leaf (`leaves.py:1412`, `:1622`), which a round never re-runs, and
  `leaves.py` is outside the brief's Scope.
- `live_remark_round` has no end state (code-review note). After the merge, `pdca publish`
  short-circuits on `round_commit` (`publish.py:647`); drift on a round bundle is deferred
  finding 4.
- `flow._merge_way_out` (#839) still gives its generic stale-marker advice for a round
  bundle whose round commit never reached the PR (moved head, no rounds left). That is
  deferred finding 1, yours to decide.

## Things to weigh at sign-off

- The hold rule is conservative. A real reviewer's Validation row often cites the files
  the patch changed; any thread on such a file is then held and declined, the run stops,
  and you resolve it at the PR. Safe, but auto-resolve may fire less than hoped. Excluding
  the standing Validation row would let a reviewer who writes a thread's concern into
  that row go unheld; I did not do that.
- A crash between a successful reply mutation and its `replied:<sha>` save would post a
  second reply on the re-run. The brief's rule (record each step before the NEXT call) is
  followed; closing that window needs a read of the thread's comments before replying.
- The default stays off (`config.py:403`, `pdca.toml.jinja:222`), and the GitHub
  reply/resolve calls have only run against the stub host.
- "§9 `accepted`": an accept records the token `merged-wider` here (`signoff.py:22`), which
  maps to COMPLETE like `accepted`; the test asserts that token and that
  `state.state(iteration-v1)` reads COMPLETE.

## Test

`template/tests/test_merge_remark_round.py`, 21 cases (16 from iteration 1, 5 new; a copy
is at the same path in the bundle). New:
`test_d_a_finding_that_cites_only_where_it_is_holds_the_thread` (the adversary's case),
`test_e_text_the_delta_adds_never_names_a_file_it_does_not_change` (a new `note.txt` with
the line `++ b/a.py`), `test_e_a_file_git_quotes_in_the_diff_still_counts_as_changed`
(`café.py`; the test checks the header really is quoted),
`test_a_rerun_records_a_pushed_round_commit_then_answers_and_merges` and
`test_publish_records_its_own_pushed_commit_rather_than_refusing_it` (one `OSError` at the
`publish.json` write that records the round). Changed: the main path also checks that
`pushing` held the sha when the push ran and is gone after; leg (b) checks the advice and
follows it; leg (g) checks the no-budget line and the stale-thread drop. The builder stub
writes its diff with `-c core.quotePath=true`, Git's default, so a machine's own config
cannot hide the quoted-name case.

Leg map: (1)–(6) main path; (a) two cases; (b) two; (c) one; (d) two; (e) three; (f) one;
(g) two; (h) two; (i) three; record failure two; (j) the suites below.

## Evidence (all through the project's runners, each under `timeout`)

- **C4** — `engine/scripts/run-verify.sh`, `PDCA_BUNDLE=results/issue_840`,
  `PDCA_WORKTREE=/home/eddie/pdca/pdca-harness.pdca-wt-l0`, on this `patch.diff`
  (sha256 `90915d4c…1d0ec45f`): green `Ran 21 tests … OK`; red (production hunks
  reverted) `Ran 21 tests … FAILED (failures=15)`, no errors, no load failure;
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Afterwards the worktree
  diff is byte-identical to `patch.diff`. The 6 cases green on both legs are the "no round
  must open" guards: (a) off, (h) ×2, (i) ×3.
- **Against iteration 1's code** (production files reset to `99cab81` + iteration 1's
  patch, this test kept; then restored): 9 of 21 fail, one or more per finding —
  location-only §6 row (T1 got a reply), hunk text (T1 got a reply), quoted name (no reply),
  `pushing` absent (both record-failure cases and the main path), the "raise remark_rounds"
  line (leg b), and the moved-head lines (leg g ×2). Leg (g)-with-budget fails there on
  the opening line before it reaches the stale-thread check.
- **Suites** — `engine/scripts/run-suite.sh`: root suite `Ran 52 tests in 177.2s — OK`
  (copier importable, nothing skipped); offline driver suite
  `Ran 3022 tests in 184.6s — OK (skipped=2)` (3017 + 5 new); `PDCA-EVIDENCE: root suite
  OK, driver suite OK`. Covers `test_merge.py`, 838's `test_merge_review_remarks.py`, the
  flow, publish, waves (quoted paths) and cycle-evidence suites.
- **Docs** — `engine/scripts/run-docs-check.sh`: `lint_docs: OK`; 70 pages rendered,
  `link audit OK`.

## Refuting my own test (forced)

- **(a) Genuine red? Yes.** `run-verify.sh` reverted every production hunk and re-ran the
  module: 15 assertion failures, no errors. Separately, against iteration 1's code, the
  five new cases and the changed assertions fail on the exact defect each pins (above).
- **(b) Production path? Yes.** `flow.flow_ids` drives real `_drive_and_act`,
  `_drive_wave`, `driver.advance`, `gates.run_gates`, `assemble`, `_apply_decision` (C6),
  `publish.publish` / `_publish_round`, `merge.merge_wave` / `_merge_one` /
  `_answer_threads`, and on the re-run `_merge_prereqs` → `record_pushed_round`, on real
  git (bare origin, primary checkout, scratch clone). Stubbed: `gh` and the model leaves.
  The direct-publish case calls the real `publish.publish`. The injected fault is a
  stand-in for `leaves._replace_record` that raises once on one file and otherwise calls
  the real function.
- **(c) Fixture includes the fault? Yes.** The stub host really blocks the merge while
  threads are open, and 838's real `_remarks_block` reads them. The location-only finding
  is a real NEEDS-HUMAN bullet the real `assemble` turns into a §6 row, left open once.
  The `+++ b/a.py` line and the quoted `café.py` header are in the real `git diff` output
  (the test asserts both). The record failure happens after a real push to the bare
  origin, so the commit is really on the branch when the re-run starts.

## Commit-readiness

The target has no formatter, linter config or commit hook (no `.pre-commit-config.yaml`,
`pyproject.toml`, ruff/flake8 config, `core.hooksPath`, or non-sample hook). Checked:
`git diff --check` clean; no added code line over 100 columns (the one longer added line
is a Markdown table row in `docs/09-configuration-reference.md`, like its neighbours); an
`ast` pass finds no unused import in the changed modules or the test; the docs paragraph
wraps at 80 like its neighbours. DCO is added at publish (`commit -s`).

## Size

12 files, +1704 / −17 (production and docs +811 / −17, test +893). Iteration 1 was
+698 / +707. The sizer's seam ("round + append" vs "reply/resolve/merge") still holds:
findings 1, 2 and the advice fix sit in the second half (`merge.py`, the flow's stop
lines); finding 3 sits in the first (`publish.py`, the `_merge_prereqs` hook).
