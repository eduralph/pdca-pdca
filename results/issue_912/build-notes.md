# Build notes — issue 912, iteration 4 (squash recovery names the re-run's line)

Base: the folded line holding #911's accepted patch, `pdca-integration/main-r779a4b382b38`
at `665fae3` (worktree `$PDCA_WORKTREE`, HEAD unchanged). Every `path:line` below is on that
tree with this patch applied, unless it says "base".

This attempt starts from iteration 3's patch (`iteration-v3/patch.diff`). The reviewers
found no logic bug in it (adversary: "I could not break the fix"; code review: "no logic bug
in the production change"). The carry-forward names two test gaps, both in the test file.
This round closes them and changes **no production code**: the `template/src/` hunks of
this `patch.diff` and of iteration 3's compare byte-equal (`cmp`, 831 lines). The docs get
one sentence. "The whole change" at the end restates the
full design, so this file stands on its own.

## The two carry-forward findings

### 1. Nothing tested the edge drop a dependent's own hold records (adversary)

The line is `template/src/pdca_harness/flow.py:1382`, `rerun.drop_on((repo, base), …)` in
`_runnable`'s squash hold. The adversary replaced it with `pass` and all 133 cases still
passed. I reproduced that (iteration 3's test file, that one line replaced: `Ran 133 tests …
OK`), then added two legs. Each one passes only if a *later* line reads a drop that only a
dependent's hold recorded (P is outside the batch, so the carry never sees it):

- **`test_a_drop_an_earlier_hold_asks_for_is_named_by_a_later_hold_naming_an_id`**
  (`template/tests/test_stack_squash_merge.py:2463`). The adversary's probe, exactly: batch
  `A, Z`, one target; A `Depends on: P` and `Conflicts with: O`; Z `Depends on: O`; O
  finished with its PR open (carryable); P squash-merged, branch deleted, record
  `_onto_record("P")` (never counts); an older line of `A, Z, O` that holds O but not P's
  merge. The test asserts A's hold prints first and names no line (`:2483-2487`), so Z's
  hold is the only place the line can come from. Z's hold must say "Naming issue_O too gives
  the re-run another line, <line>, and with the edge to issue_P dropped …" (`:2494-2495`),
  and after every printed step is followed, A must be built with P's merge (`:2488-2492`).
  The line it names is `pdca-integration/main-re9deaddf732d`, the same one the adversary
  reported.
- **`test_a_drop_a_hold_asks_for_is_named_by_a_later_stop_that_asks_for_none`**
  (`:2497`). The variant the adversary suggested for the `but=None` branch
  (`integrate.py:1850-1851`): D `Depends on: R, P`, P outside the batch; D's hold (before
  wave 0) asks for P's drop and names no line, because the run's line was cut after P's
  merge (`:2519-2521`). A, built in wave 0, is then squash-merged with a record that counts,
  so the fold's stop asks to re-issue without A and for no drop. The re-run without A
  continues an older line of `R, D, B`; only the drop D's hold recorded makes the stop name
  it (`:2529-2531`). This is iteration 3's
  `test_a_folds_stop_that_asks_for_no_drop_names_the_line_it_changes` (`:2139`) with P moved
  out of the batch, so the carry can no longer be the one recording the drop.

Results:

| Tree | leg 1 | leg 2 |
|---|---|---|
| this patch | pass | pass |
| this patch, `flow.py:1382` → `pass` | **fail**: `A built on pdca-integration/main-re9deaddf732d … which lacks …` | **fail**: `D built on pdca-integration/main-r75dfc0dcf477 … which lacks …` |
| base (C4 red leg) | **fail**, same outcome, same line | **fail**, same outcome, same line |

With that mutant the whole module runs 135 cases and exactly three fail: these two and the
rewritten finding-2 leg below (which also reads a hold-recorded drop). Before this round, the
same mutant failed nothing.

### 2. A test built `integrate.Rerun` by hand (code review, adversary)

Iteration 3's `test_a_drop_asked_on_another_repo_with_the_same_base_is_named_with_that_repo`
(in `FoldOfAGoneBranch`) built `integrate.Rerun(batch)`, called `drop_on`, and asserted on the
private `rerun.drops` dict. That broke the brief's rule ("import only modules, never a symbol
the change adds"), so on the base it errored with `AttributeError` instead of failing on an
assertion, and it tied the test to the record's layout.

**Fix:** the test is removed from `FoldOfAGoneBranch` and rewritten in `ReissueCarry`
(`:2533`), driven through `flow._drive_and_act` like every other #912 leg. Nothing in it
touches `Rerun` or any other symbol the change adds:

- Q targets `org/other @ main` and `Depends on: P`. P's record is org/repo's, so it never
  counts for org/other (`merged.counts_into`), and P is squash-merged into `main`. Q's hold
  (`_runnable`, `flow.py:1382`) records the drop on `("org/other", "main")` through
  production code.
- A, on `org/repo @ main`, is built in wave 0, then squash-merged with an `Onto branch`
  record, so the fold's stop (`_gone_branch`, `integrate.py:1849-1856`) has
  `but=("org/repo", "main")`. B `Depends on: A` so wave 1 exists and the fold runs.
- The test checks the stop's words only: it still names its own line `(for this batch
  without issue_A: <line>)`, and names the same line name again with `(org/other)` for the
  other repo's drop (`:2573-2575`). It also checks Q's hold names org/other as the repo and
  asks for the drop (`:2568-2570`).
- The fixture has one origin, so `org/other` maps to the same primary checkout
  (`:2544`, `cfg.repo_checkouts`). That works because only the hold reads org/other's
  checkout: Q is held, so no fold runs for org/other. With one origin, an outcome leg
  ("following every step builds with the merge") cannot tell the two repos' lines apart, so
  this leg checks only the printed message, as the code review allowed.

Results: passes on this patch. Fails on an assertion (not an error) on the base. Fails
under each of the three mutants that matter: compare base only at `integrate.py:2041`
(`t[1] != but[1]`), no repo label at `integrate.py:2042`, and `flow.py:1382` → `pass`.

The module docstring's sentence that excused the error (`:36-37`) is back to the base's
wording: every case now fails on its assertions without the fix. The C4 red run confirms
it: 15 failures, **0 errors** (iteration 3: 12 failures, 1 error).

## Docs

`docs/07-crosscutting.md:1039-1047`: the sentence that said a line asking you to name an id
also names that re-run's line where an edge was dropped now also covers a stop that asks to
re-issue without an id, and says a dependent's own hold counts as one of the lines that ask
for a drop. That is what the two new legs pin. `:1040-1043` carry the new words;
`:1044-1047` are the old words reflowed. The docs gate is clean on the final docs (below).
Judged by the reviewer, not C4.

## What I did not change, and why

- **Production code.** Neither finding asked for a code change ("The code itself is
  correct" — adversary). Keeping `flow.py` and `integrate.py` byte-identical to iteration 3
  means every earlier review and mutant result still holds for them.
- **The code review's two optional clean-ups.** (a) One helper for the three "delete X and
  Y on origin if it is / they are there" sentences (`flow.py:1406-1427`,
  `integrate.py:2014-2028`, `:2046-2055`), which the reviewer put at about 20 lines saved.
  (b) Moving `says`/`said` out of `Rerun` into a carry-local map. Both are "no behaviour
  change" by the reviewer's own account. (a) would rewrite three message builders in two
  files that are otherwise untouched this round, and the reviewer notes that `_every_step`
  reads branch names by pattern, so a wording slip there could pass the outcome legs. I left
  both for a follow-up rather than reopen reviewed code in a round meant to close test gaps.

## Tests (`template/tests/test_stack_squash_merge.py`)

| Finding | Test | Base | `:1382` removed | This patch |
|---|---|---|---|---|
| 1 | `test_a_drop_an_earlier_hold_asks_for_is_named_by_a_later_hold_naming_an_id` (`:2463`) | red (outcome) | red (outcome) | green |
| 1 | `test_a_drop_a_hold_asks_for_is_named_by_a_later_stop_that_asks_for_none` (`:2497`) | red (outcome) | red (outcome) | green |
| 2 | `test_a_drop_asked_on_another_repo_with_the_same_base_is_named_with_that_repo` (`:2533`) | red (message) | red (message) | green; red under the two `lines_unchecked` mutants too |

**(d) / (a-kept):** no assertion that exists on the base changed. Against iteration 3's test
file, the changes are: two legs added, one leg moved and rewritten (it was added by
iteration 3, so it is not on the base), and the module docstring (`:27-29`, `:36-37`). All
cases that predate #912 pass, #911's (a), (a2) and (a3) among them.

## Red → green (project runners)

- **C4** (`engine/scripts/run-verify.sh`, with `PDCA_BUNDLE` and `PDCA_WORKTREE`), on the
  final `patch.diff`: green leg `Ran 135 tests … OK`; red leg (production hunks reverted)
  `Ran 135 tests … FAILED (failures=15)`, no errors; `PDCA-EVIDENCE: C4 PASS — red without
  the fix, green with it`. The 15 are iteration 3's 12 behavioural failures plus the three
  legs above. Leg (f) passes on the base, by design. Afterwards `git diff` in the worktree
  was byte-identical to `patch.diff`.
- **T2** (`engine/scripts/run-docs-check.sh`): `lint_docs: OK`, 70 pages rendered, link
  audit OK.
- **T3** (`engine/scripts/run-suite.sh`), on the final `patch.diff`: root suite `Ran 52
  tests … OK`; driver suite `Ran 3045 tests … OK (skipped=2)`, so every `test_flow_*` case
  stays green. 3045 is iteration 3's 3043, plus three legs, minus the one moved out of
  `FoldOfAGoneBranch`.
- C4 and T3 each ran twice. The first runs started before my last comment-only edits to the
  test file (wording, one line wrap, an unused variable), so I re-ran both on the final
  patch. The results above are those re-runs; the first runs had the same counts.
- For the quick mutant runs I used the brief's own repro command under `timeout`
  (`cd template && PYTHONPATH=src timeout 600 python3 -m unittest tests.test_stack_squash_merge`).
  Each mutant was a one-line edit in the worktree, undone right after; the verdicts above
  come from the project scripts.

## Refute-your-own-test

- **(a) Genuine red?** Yes. With the production hunks reverted (run-verify.sh's red leg) all
  three new legs fail: the two outcome legs on "<id> built on <line> … which lacks <merge>",
  the two-repo leg on its message assertion. None errors. Removing only `flow.py:1382` turns
  all three red; comparing by base only (`integrate.py:2041`) or dropping the repo label
  (`:2042`) turns the two-repo leg red.
- **(b) Production path?** Yes. All three drive the real `flow._drive_and_act` over real git
  (bare origin, primary checkout, maintainer clone): the real `_runnable` holds, the real
  in-run fold and `_gone_branch`, and the real record. Only what the existing `ReissueCarry`
  cases stub is stubbed: `_drive_wave`, `_publish_bundle`, `publish.draft_texts` and `gh`.
  No test builds or reads `integrate.Rerun` any more.
- **(c) Fixture includes the fault?** Yes. In both outcome legs the older line exists on
  origin and is asserted to lack P's merge before the run (`:2477`; leg 2 through
  `_line_older_than_the_merge`), and the re-run is asserted to land on exactly that line name
  (`:2491`, `:2527`). P's merge is a real `git merge --squash` commit, its branch is really
  deleted, and its record really never counts. Leg 1 asserts the drop hold printed first and
  named no line, so the only way to pass is the later hold reading the recorded drop. Leg 2
  asserts D's hold named no line for the same reason. The two-repo leg's limit is stated
  above: one origin, so it checks words, not an outcome.

## The whole change (iterations 1–3's design, kept)

- **The record**, `integrate.Rerun` (`integrate.py:1896`): `without`, `named`, `drops`
  (target → ids whose edge a line asked dropped), `said`/`says` (each stop's message and how
  it is made). One per run, made in `_drive_and_act` (`flow.py:4024`) and passed to the
  carry, every `_runnable`, every own-base build (`_bundle_bases` → `build_bundle_base`) and
  every in-run fold.
- **Beside `reissue_line`**: `rerun_lines` (`integrate.py:1988`) gives "batch − without",
  then "∪ adds", at most two lines per base (decision 2; `all_or_none`, `:2006`).
  `reissue_line` (`:2014`) formats them for `DROP_PREREQ`; its first clause keeps the old
  form "(for this batch without …: <line>)". `lines_unchecked` (`:2031`) is the step a
  record-changing line adds on every target where an edge was dropped, keyed by
  `(repo, base)`, with a repo label for another repo's line (`:2041-2042`).
- **(i) The carry** (`_carry_finished`, `flow.py:2458`), split as the brief planned: judge
  every target, record every `squashed`/`squashed_drop` id and drop on every target
  (`:2593`), fold each target into a copy of the record (`:2607`) and take each stop whose
  message survived (`:2645`), make the taken stops' messages again (`:2647-2651`), then
  print every target's lines.
- **(ii) A stop** (`_gone_branch`, `integrate.py:1782`), of a fold or of an own base:
  records its id (and drop) before it makes its message (`:1839-1842`), names the record's
  lines, and names the changed lines on other drop targets (`:1849-1856`).
- **(iii) `_runnable`** (`flow.py:1104`): the plain hold records the ids it asks to name and
  names the naming re-run's line on drop targets (`:1356-1368`); the squash hold records its
  drop (`:1382`) and names the lines of the re-run that may put the dependent on them
  (`_rerun_puts_on_line`, `:1768`), the judged line aside only when no line asks to leave an
  id out (`:1393-1397`).
- **Docs**: `docs/07-crosscutting.md:891-904` and `:1026-1056`.

No `_every_step` contract form changed. Iteration 3's only new text was the `(<repo>)` label,
and only when the drops span two repos; this round adds no text to production.

## Housekeeping

I wrote target edits only in the worktree, and my three artifacts in the bundle
(`patch.diff`, this file, and a copy of the test at the brief's path,
`template/tests/test_stack_squash_merge.py`, byte-identical to the file in the patch). In
the worktree I also left six untracked scratch files at its root, none in the patch:
`.show_err.py` (prints a leg's `flow:` lines, used to check each new leg runs the path I
meant), `.c4.log`, `.t2.log`, `.t3.log` (gate output) and `.src_now.diff`, `.src_v3.diff`
(the production hunks of this patch and of iteration 3's, compared with `cmp`). None
matches a test-discovery pattern. Cleanup is the harness's, so I did not delete them. The
test runs leave `__pycache__` directories, which git ignores. The mutant runs edited one
line of `flow.py` or `integrate.py` at a time and undid it right after; for the run on
iteration 3's test file I swapped that file in and copied this patch's version back from
the bundle. After the first three mutants (run before the docs edit and before any
`patch.diff` existed) the `template/src/` and docs hunks in `git diff` matched iteration 3's
byte for byte; after the swap, and after each C4 run, `git diff` matched `patch.diff` byte
for byte.

## Commit-readiness

The target configures no Python formatter, linter or pre-commit hook: no
`.pre-commit-config.yaml`, `pyproject.toml`, `setup.cfg`, `tox.ini`, `.flake8` or ruff
config, no `core.hooksPath`, and only `*.sample` files in the hooks directory.
CI runs the docs checks (clean above), render checks, docs-immutability (07-crosscutting has
no frontmatter, so it is not covered) and DCO; publish adds the sign-off. The widest added
line is 98 characters; the test file's widest line on the base is 100. `git diff --check` is
clean, and the Python files compile.
