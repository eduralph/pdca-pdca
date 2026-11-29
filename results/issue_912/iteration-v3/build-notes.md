# Build notes — issue 912, iteration 3 (squash recovery names the re-run's line)

Base: the folded line holding #911's accepted patch, `pdca-integration/main-r779a4b382b38`
at `665fae3` (worktree `$PDCA_WORKTREE`, HEAD unchanged). Every `path:line` below is on that
tree with this patch applied, unless it says "base".

This attempt starts from iteration 2's patch (`iteration-v2/patch.diff`). The reviewers
passed its design (C1–C5, T1–T3 all PASS). This round fixes the three implementation findings
in the carry-forward and changes nothing else. Against iteration 2, this round's production
change adds 69 lines and removes 28, docstrings included (listed in "This round's diff"
below). "The whole change" at the end restates the full
design, so this file stands on its own.

## The three carry-forward findings

### 1. Nothing tested the carry keeping a fold stop's id (adversary, probe P3)

Added the adversary's probe P3 as
`test_a_stop_the_carry_keeps_is_in_the_re_run_a_later_hold_names`
(`template/tests/test_stack_squash_merge.py:2411`), with the exact shape they gave: `release`
cut from `main`; R and P finished on `main`, P out of the batch, squash-merged, its record
never counting; X finished on `release`, its PR open when the carry reads it, then
squash-merged into `release` with its branch deleted before the carry's `release` fold
fetches; D on `main` `Depends on: R, P`; E on `release` `Depends on: X`; batch `X, R, D, E`;
an older line of `R, D, E` on `main` holding R without P's merge. `_merged_once` got an
`into=` argument (`:2052-2058`, used at `:2064`) so X can be merged into `release`.

- With the take removed (`flow.py:2645-2646` replaced by `pass`), it fails on the outcome:
  `D built on pdca-integration/main-rde057d6c46f4 … which lacks …`. That is the line the
  adversary reported. Only this test and finding 2's catch that mutant (133 run, 2 fail),
  so the gap they found is closed.
- On the base it fails on the same line, for the same reason (the base names no line for a
  dependent judged on a line that has the merge).
- On iteration 2's code it passes, as it should: that code had the take.

### 2. A lost stop's id leaked into a kept stop's text (code review)

The cause: one copy of the record per target fold (`flow.py:2607`), and each stop's message
was fixed when it raised. When `_built_on_skipped` (`integrate.py:2822-2843`, called at
`:733`) later gives an earlier stop another cause, the carry correctly does not take that
id, but a later stop's text, already made, still says "for this batch without …, X, …".
Under the brief's `_every_step` contract that text asks to re-issue without X, so the re-run
the run's own lines prescribe drops X, and its line on another base is named nowhere.

**Fix (the reviewer's second option): make each kept stop's message again, from the record,
once every fold is over.**

- `integrate.Rerun` keeps, beside each stop's message (`said`), how that message is made from
  a record (`says`, `integrate.py:1931`). `Rerun.stop` records both and returns the message
  (`:1941-1947`); `Rerun.again` makes it again from the record as it stands (`:1949-1952`).
  `copy` and `take` carry `says` along (`:1938`, `:1979-1980`). Docstring: `:1912-1917`,
  `:1922-1923`.
- `_gone_branch` builds the message through a `say(record)` function and raises
  `rerun.stop(d.name, say)` (`integrate.py:1837-1856`). The text is byte-for-byte what
  iteration 2 printed for the same record; only where it is built moved. Docstring:
  `:1806-1809`.
- The carry keeps a list of the stops it takes (`flow.py:2597`, `:2646`), and after the last
  target's fold it makes each one again (`flow.py:2647-2651`), before step 4 prints anything.
  Docstring: `flow.py:2531-2535`.
- The in-run fold and a bundle's own-base build need nothing: their stop is printed at once
  with the run's record as it then stands, so nothing can replace it in between.

This also makes the adversary's "claim wording" note true rather than overstated: a carry
fold stop on the first target now knows a later target's kept stop, since it is made after
both. `docs/07-crosscutting.md:894-898` now says the carry's lines include its fold's stops.

**Why not the first option (a snapshot per stop).** The deciding point is the brief's
invariant, not size: "every carry line knows every id the carry re-issues without (on every
target)". A carry fold stop is a carry line (the carry prints it in step 4). With a snapshot
per stop, each kept stop would know only the pre-fold record plus its own id, so a stop made
before another kept stop (same fold, or a later target) would name a smaller set than the
carry's other lines. The union keeps the end result safe there, but the invariant's words
would not hold. Cost, for the record, the two are about the same size. Snapshots would need
`fold` to copy the record per bundle and hand each copy back to the carry:

```
# integrate.fold, before each _merge_published (+3 lines, + docstring sentence):
mine = rerun.copy() if skipped is not None and rerun is not None else rerun
_merge_published(..., rerun=mine)          # on a skip: stops[d.name] = mine
# + a `stops: dict[str, Rerun] | None` parameter on integrate.fold and flow._fold_lines,
#   passed through (+4 lines, + docstrings)
# flow._carry_finished: pass stops={} and take from stops[name] (2 lines changed)
```

That is about 10–12 lines over three functions and a new fold parameter. This fix is about
20 lines in `Rerun` (half of them docstring), a 6-line closure in `_gone_branch` and 7
lines in the carry.

**Test:** `test_a_stop_the_carry_keeps_names_no_id_of_a_stop_its_fold_then_lost`
(`test_stack_squash_merge.py:2439`). Two things about its shape:

- *Three ids, not two.* `_built_on_skipped` replaces only a failed bundle that holds the work
  of an earlier failed one (`integrate.py:2837`), so with two gone ids X then Y, only Y can be
  replaced, and Y raised after X anyway: no leak. "Only the first is overwritten" needs an
  earlier failure for it to hold: C, then X built on C, then Y. All three are squash-merged
  in the gap between the carry's read and its fold's fetch (three nested `_merged_once`).
- *Two targets.* On one target the leaked re-run's line is the one the leaky text itself
  names, so following every step deletes it and nothing goes wrong. The leak only bites
  where the leaked re-run's line is on a base no line names. So D is on `release`
  (`Depends on: R, P`, P squash-merged into `release`, never counting), and `release` has two
  older lines without P's merge: `R, D, E` and `X, R, D, E`.

Results:
- Iteration 2's code: fails on the outcome, `D built on pdca-integration/release-rde057d6c46f4`
  (the line of `R, D, E`) without P's merge: Y's text left X out.
- This patch with only the re-make removed (`flow.py:2651` → `pass`): the same failure, on the
  same line, and no other test fails.
- Base: fails on the outcome, `D built on pdca-integration/release-r1325256b09d3` (the line of
  `X, R, D, E`): each base stop names its own id only, and D's hold names no line.
- This patch: green. It also checks that C's stop, made before Y's existed, now names the
  same line as Y's (`:2480-2482`), and that X's line never asks to re-issue without X.

### 3. `lines_unchecked` compared the base only (code review)

- `lines_unchecked` now skips the caller's own target by the full `(repo, base)` pair
  (`integrate.py:2041`; signature `:2031-2032`, docstring `:2033-2040`). `_gone_branch` passes
  `but=(repo_spec, base)` (`:1837`, `:1851`).
- The three record keys already share one form, `publish._resolve_target(d)[0]`: `_runnable`
  (`flow.py:1249`, recorded at `:1382`), the carry's targets through `_fold_candidates` →
  `_targeted` (`integrate.py:366-374`, recorded at `flow.py:2593`), and `_gone_branch`
  (`integrate.py:1835`). Nothing to change there.
- A line on a repo other than the caller's is now written `<line> (<repo>)`
  (`integrate.py:2042`). Why: line names come from the base and the batch only, so the other
  repo's line has the same name as the caller's own. Without the repo, the stop would say
  "another line, L" for the very L it just named. Both callers pass their repo
  (`integrate.py:1851`, `flow.py:1364`). This is a sentence this patch added, not one of the
  forms the brief's `_every_step` contract pins, and `LINE_NAME` still reads the name.
  `docs/07-crosscutting.md:1042-1045` says it.

**Test:** `test_a_drop_asked_on_another_repo_with_the_same_base_is_named_with_that_repo`
(`test_stack_squash_merge.py:546`). It runs the real `integrate.fold` → `_gone_branch` over
real git, with a record holding a drop on `org/other`'s `main`, and checks the stop names that
line with its repo, and that the record ends with both drops.

- Iteration 2's code: fails on the message (no `org/other` line named).
- Mutant "compare base only" (`:2041`): fails. Mutant "no repo label" (`:2042`): fails.
- Base: it **errors** (`AttributeError: … no attribute 'Rerun'`), since the base has no
  record at all. It cannot fail on an assertion there. The module docstring says so
  (`:35-38`). The binding red for this test is the two mutants and iteration 2's code above.
- Why not a full two-repo run: the fixture has one origin. A second needs a second bare
  origin, primary checkout and maintainer clone, plus a `gh` stub that reads two origins.
  Pointing two repo specs at one checkout is not valid either: both would fold onto one
  branch in one worktree.

For you to decide (the adversary's other half of this finding, held in
`deferred-findings.json`): whether multi-repo batches whose repos share a base name are in
scope at all. This change only adds text when the recorded drops span two repos; a
single-repo run's messages are unchanged (all 130 earlier cases pass untouched).

## Tests (`template/tests/test_stack_squash_merge.py`)

| Finding | Test | Base | Iteration 2 | This patch |
|---|---|---|---|---|
| 1 (P3) | `test_a_stop_the_carry_keeps_is_in_the_re_run_a_later_hold_names` (`:2411`) | red | green (red with the take removed) | green |
| 2 | `test_a_stop_the_carry_keeps_names_no_id_of_a_stop_its_fold_then_lost` (`:2439`) | red | red | green (red with the re-make removed) |
| 3 | `test_a_drop_asked_on_another_repo_with_the_same_base_is_named_with_that_repo` (`:546`) | error | red | green (red under both mutants) |

Iteration 2's eleven #912 cases (legs b, b2, c, f and the follow-ups) are unchanged and pass.

**(d) / (a-kept):** no existing assertion changed. Against iteration 2's test file, the only
changed lines are the module docstring (`:20-28`, `:35-38`) and `_merged_once`'s new `into`
argument and docstring (`:2052-2058`, `:2064`). All 119 cases that predate #912 pass, #911's (a), (a2)
and (a3) among them.

## Red → green (project runners)

- **C4** (`engine/scripts/run-verify.sh`, `PDCA_BUNDLE` + `PDCA_WORKTREE`), on the final
  `patch.diff`: green leg `Ran 133 tests … OK`; red leg (production hunks reverted)
  `Ran 133 tests … FAILED (failures=12, errors=1)`; `PDCA-EVIDENCE: C4 PASS — red without the
  fix, green with it`. The 12 failures are iteration 2's ten plus findings 1 and 2, each on
  the outcome ("<id> built on <line> … which lacks <merge>"); the error is finding 3's test.
  Leg (f) passes on the base, by design. Afterwards `git diff` in the worktree was
  byte-identical to `patch.diff`.
- **T2** (`engine/scripts/run-docs-check.sh`): `lint_docs: OK`, 70 pages rendered, link audit
  OK.
- **T3** (`engine/scripts/run-suite.sh`): root suite `Ran 52 tests … OK`; driver suite
  `Ran 3043 tests … OK (skipped=2)`, so every `test_flow_*` case stays green. 3043 is
  iteration 2's 3040 plus the three new cases.
- For the quick mutant and cross-version runs above I used the brief's own repro command,
  narrowed to one module or case, under `timeout`
  (`cd template && PYTHONPATH=src timeout 300 python3 -m unittest …`). The verdicts above come
  from the project scripts.

## Refute-your-own-test

- **(a) Genuine red?** Yes. With the production hunks reverted (run-verify.sh's red leg),
  findings 1 and 2 fail on the outcome, naming the line D was built on and the merge it lacks.
  Finding 3's test errors on the base (no record exists there), so its genuine red is the two
  mutants and iteration 2's code, each failing on the message. Each fix part was also removed
  on its own (take; re-make; pair compare; repo label), and each removal turns its test red.
- **(b) Production path?** Yes. Findings 1 and 2 drive the real `flow._drive_and_act` over
  real git (a bare origin, a primary checkout, a maintainer clone): the real
  `_carry_finished`, `integrate.fold`, `_built_on_skipped`, `_gone_branch`, `_runnable` and
  the record. Only what the existing `ReissueCarry` cases stub is stubbed: `_drive_wave`,
  `_publish_bundle`, `publish.draft_texts` and `gh`. `_merged_once` wraps the real
  `flow._fold_lines` and only squash-merges around it. Finding 3 calls the real
  `integrate.fold` on a real gone branch.
- **(c) Fixture includes the fault?** Yes. Every older line exists on origin and is asserted
  to lack P's merge (`:2457-2458`; P3 through `_line_older_than_the_merge`). The squash
  merges are real `git merge --squash` commits, and X really is built on C (its branch is cut
  from C's), so `_built_on_skipped` really replaces X's stop: the test asserts X's line names
  C's work and never asks to re-issue without X (`:2478-2479`). In P3 the run's own line is
  asserted to have P's merge (`:2427`), so the named line is the re-run's other one.

## This round's diff (against iteration 2)

`flow.py`: `:1364` (repo), `:2531-2535` (docstring), `:2597`, `:2646-2651` (keep and re-make).
`integrate.py`: `:1806-1809` (docstring), `:1837-1856` (`say`, `rerun.stop`), `:1912-1917`,
`:1922-1923`, `:1931`, `:1938`, `:1941-1952`, `:1979-1980` (`Rerun`), `:2031-2042`
(`lines_unchecked`). Docs: `docs/07-crosscutting.md:894-898`, `:1041-1045`. Test file: the
three cases, `_merged_once`'s `into`, the module docstring.

## The whole change (iteration 1's design, kept)

- **The record**, `integrate.Rerun` (`integrate.py:1896`): `without`, `named`, `drops`
  (target → ids whose edge a line asked dropped), `said`/`says` (each stop's message and how
  it is made). One per run, made in `_drive_and_act` and passed to the carry, every
  `_runnable`, every own-base build (`_bundle_bases` → `build_bundle_base`) and every in-run
  fold.
- **Beside `reissue_line`**: `rerun_lines` gives "batch − without", then "∪ adds", as at most
  two lines per base (decision 2; `all_or_none`). `reissue_line` formats them for
  `DROP_PREREQ`; its first clause keeps the old form "(for this batch without …: <line>)".
  `lines_unchecked` is the step a record-changing line adds on every target where an edge
  was dropped.
- **(i) The carry**, split as the brief planned: judge every target, record every
  `squashed`/`squashed_drop` id and drop on every target, fold each target into a copy of the
  record and take each stop whose message survived, make the taken stops' messages again,
  then print every target's lines.
- **(ii) A stop** (`_gone_branch`), of a fold or of an own base: records its id (and drop)
  before it makes its message, names the record's lines, and names the changed lines on
  other drop targets.
- **(iii) `_runnable`**: the plain hold records the ids it asks to name and names the naming
  re-run's line on drop targets; the squash hold records its drop and names the lines of the
  re-run that may put the dependent on them (`_rerun_puts_on_line`), the judged line aside
  only when no line asks to leave an id out.
- **Docs**: `docs/07-crosscutting.md:891-904` and `:1025-1052`.

No `_every_step` contract form changed. The only new text this round is the `(<repo>)` label,
and only when the drops span two repos.

## Housekeeping

I wrote only inside the worktree and this bundle. In the bundle: `patch.diff`, this file,
and a copy of the test at the brief's path, `template/tests/test_stack_squash_merge.py`
(byte-identical to the file in the patch, as iteration 2's bundle had). I overwrote
`patch.diff` with drafts while working and restored the worktree from it after each
experiment, checking `git diff` against it each time. My first T3 run sent its output to
`/dev/null` by mistake, so I stopped it with `pkill` and ran it again. A loop I started to wait
for that second run never ended (its `pgrep -f` matched its own command line), and the harness
stopped it at its time limit. The suite run itself had finished on its own, and the T3 result
above comes from that run's output. A test process killed
mid-run can leave fixture temp dirs under `/tmp`; I did not check for them or remove any
(cleanup is the harness's). The harness keeps background-command output under
`/tmp/claude-1000/`. `py_compile` and the test runs left `__pycache__` directories, which git
ignores.

## Commit-readiness

The target configures no Python formatter, linter or pre-commit hook (no
`.pre-commit-config.yaml`, no `core.hooksPath`, no active hooks). CI runs the docs checks
(clean above), render checks and DCO; publish adds the sign-off. The widest added line is 97
characters (the files' existing widest are 100–106, all on the base). `git diff --check` is
clean, and the three Python files compile.
