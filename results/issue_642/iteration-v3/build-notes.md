# Build notes — issue 642 / deferred-items-rechecked-and-grouped (third attempt)

For the human at sign-off. A plain `path:line` is the target branch, `main` at `3047b92`; "new" marks
a line after the patch. Two files come up throughout:

- **the ledger** — `deferred-findings.json`, the findings auto-iterate deferred;
- **the plan record** — `plan-advisory-cleared.json`, the plan reviewer's findings you ticked before
  an iterate (#603).

## Result

Success criteria (a) to (f) hold through `assemble.assemble_summary`. The C4 gate is red without the
fix and green with it. The reason the last attempt was rejected is fixed at its cause, not only for
the reported case.

## Why the last attempt was rejected, and what is different now

The last attempt matched ticks to §6 rows for the ledger only. The plan record still compared the
ticked text with the plan findings' text, as on `main` (`assemble.py:542-549`). So a tick on a T5
IMPL row also recorded a plan finding of the same words that stood open in a grouped row.

I reproduced that on the last attempt's code first. The same cause had a second effect that the
review did not report: with the *group* ticked and the IMPL row still open, the ledger was emptied
but the plan finding was not recorded, so it would have come back.

| What you tick | Last attempt | Now |
|---|---|---|
| Only the IMPL row; the group is left open, or deleted | Ledger keeps both findings, plan finding recorded as cleared | Nothing is cleared in either file |
| Only the group; the IMPL row is left open | Ledger emptied, plan finding not recorded | Cleared in both files |

There is now one reading of the ticks for both files:

1. `assemble.section6` (new `:749`) builds the §6 rows. Each row carries the findings its checkbox
   holds. An IMPL, `Validation` or no-verdict row holds none.
2. `autoiterate._read_ticks` (new `:384`) rebuilds the same rows and decides, once, which findings
   the ticks cleared.
3. `autoiterate.retire_cleared` (new `:353`) writes both files from that one answer.
   `carry_plan_advisory_ticks` (new `:527`) no longer reads `SUMMARY.md` at all.

The points of the first rejection stay fixed:

- A tick clears only what its own checkbox shows, now for both files.
- The docs paragraph around "So does one whose tick…" is untouched. The new rules are two separate
  paragraphs (`docs/07-crosscutting.md`, new `:505` and `:534`).
- Tests cover IMPL, `Validation` and no-verdict rows never joining a group, and an edited tick that
  could be either the group or another row.

## Changes by file

**`template/src/pdca_harness/assemble.py`**

- `:599-602` — §6 is rendered from the rows of `section6` (new `:601`).
- `:671-700` — `_deferred_needs_human` is replaced by `section6` and its small helpers
  (new `:684-828`). The comment at `:674-676` that the brief supersedes is rewritten there.
- `:431-435` — the other superseded comment: a deferred flaky row is still deferred, but is asked
  again only until that gate passes cleanly.
- `:526-559` — `carry_plan_advisory_ticks` is handed the cleared findings instead of matching text.
  `:482` is the comment on its file, since ticks are now read before either kind of iterate.
- `:750`, `:798`, `:819` — the three writers of gate rows use named constants (new `:673-676`), so
  what recognises such a row cannot drift from what writes it. Their output is unchanged.
- `:1070-1091` — the dependency parser. The loose test at `:1086` ("starts with the marker and
  contains the words") is replaced by `_DECLARED_DEP_RE` (new `:1201`).
- `:14`, `:18`, `:20` — imports.

**`template/src/pdca_harness/autoiterate.py`**

- `:351-431` — `retire_cleared` is split into `retire_cleared` and `_read_ticks`.
- `:19`, `:70`, `:78`, `:115`, `:177` — module docstring, import, and comments that named the old
  functions.

**`template/src/pdca_harness/driver.py`**

- `:358-381` — `_retire_cleared_deferrals` passes the items, not only their texts (`:375-376`), and
  now serves both files.
- `:141`, `:384-398` — the separate step for the plan record is gone.

**`docs/07-crosscutting.md`** — one paragraph after `:503` (what §6 shows), one after `:517` (what a
tick clears), and `:536-537` now says "every deferred finding that's still open".

**`template/tests/test_deferred_rows_section6.py`** — new, 29 tests.

## Refuting my own test

**(a) Does it fail without the fix? Yes.** `engine/scripts/run-verify.sh` reverted the production
files and ran it again: 118 failures and no errors, in 22 of the 29 tests. Every criterion that must
be red is: (a), (c), (d) and (e). The other 7 tests are guards and pass on both trees: (f), the
unreadable ledger, gate states that must keep a row visible, declarations that must still count,
entries without a plain label, findings that only mention a gate, and a tick given before the round
was deferred.
Run against the *last attempt's* code, the same file has 33 failures; 30 of them are ticks on a row
worded like a deferred or a plan finding.

**(b) Does it drive production code? Yes, and nothing is mocked.** §6 comes from
`assemble.assemble_summary`; ticks are read back by `signoff.record` and `driver.advance`; accept is
`flow.accept_blockers`; the Do halt is `dependency_halt.declared_dependencies`. The test writes only
what a bundle holds (brief, patch, gates, review, advisory files, ledger) and the human's marks in
`SUMMARY.md`. No leaf runs.

**(c) Does the fixture contain the fault? Yes.** It puts the confusable rows side by side: an IMPL,
`Validation` or no-verdict row worded exactly like the deferred question; a plan finding inside a
group, deferred before or not; two gates sharing one `check` where one is failing or flaky; a hidden
gate row and an edited tick that resembles it.
As a further check I planted 64 single faults in the finished code, one at a time. The new file
catches 63. The other one, a ledger copy bringing back a cleared plan finding, is caught by the
existing test at `test_autoiterate.py:2417`.

## Checks run

| Check | Result |
|---|---|
| C4 gate, `run-verify.sh`, on the final patch | PASS: red without the fix, green with it |
| `patch.diff` applied to a clean clone at `3047b92` | Applies; files identical to the worktree |
| Full driver suite, patched | 4212 tests; 1 failure, 1 error |
| Full driver suite, unpatched, for comparison | 4183 tests; the same failure and error |
| Template-repo suite, patched and unpatched | 62 tests; the same 1 failure on both trees |
| Docs lint, site render and link audit; host-CI parity | Clean |
| Production-path gate | OK |
| gitleaks (the target's commit hook), run by hand on the patch and the new test | No leaks. The target has no formatter |
| 25,000 random §6 mark-ups against an independent model of the tick rules | No difference |
| 8,000 random ledgers against an independent reading of (a) and (d) | No difference |

The suites are **not green in this session, with or without the patch**. The same tests fail with the
same messages on both trees:

- `test_publisher_gh_finds_no_login_in_the_os_keyring_either` needs a Unix socket, which this
  session's sandbox refuses.
- `test_real_installed_copy_nests` finds a `bwrap` copy that it does not trust here.
- `test_no_pdca_toml_is_clean_error_not_traceback` fails only inside the rendered copy, and is what
  fails the template-repo suite together with the other two. I did not trace its cause.

**Copies of this instance's 208 bundles, rendered with the old and the new code:**

- 126 have no ledger or an empty one: `SUMMARY.md` is byte-identical.
- 82 have entries: 1268 §6 rows become 1164. There are 67 grouped rows, of 2 to 4 wordings. Every old
  row is still there word for word, and the rest of each `SUMMARY.md` is unchanged.
- None of the 854 entries is a gate row, so the first fault is proven by the tests, not by real data.

## Please confirm at sign-off

**The three rulings the brief asks you to confirm:**

1. A flaky row is still deferred, but a later clean pass of that gate settles it.
2. Rows are grouped by their 5/5/1 label, never by similar wording.
3. One tick on a grouped row is consent for every wording it shows, even where two rounds or two
   reviewers raised different concerns.

**What I decided where the brief is silent:**

- **Two rows that read exactly the same.** If an IMPL, `Validation` or no-verdict row has the very
  words of a deferred or plan finding, one tick does not say which row you meant. Nothing is cleared
  until both are ticked. On `main`, ticking one and deleting the other cleared a plan finding.
- **An entry worded like this round's IMPL or `Validation` row** now has its own row beside it. On
  `main` it was hidden behind that row.
- **An entry worded like a no-verdict row the harness wrote** (a gate that still cannot run) is shown
  once, as today. A tick there leaves the entry in the ledger.
- **Plan ticks now need this round's gates and review to be readable**, because the rows are rebuilt
  from them. If they are not, no tick counts, the driver prints a warning, and everything is asked
  again.
- **An open row you edited** now also protects a plan finding it could be about, not only ledger
  entries.
- **Iterate-plan** now writes the plan record too, just before archiving it with the plan review.
- **`raised N×` counts different wordings**, not rounds.
- **Act** counts a grouped row once, under its first wording. That follows from (d).

## Known limits

- You can add a note to a grouped row you tick, but `raised N×` must stay in the line. The tick then
  counts for every wording, even one you cut out of it.
- An edited tick on a finding shorter than 20 characters matches nothing. That is today's floor
  (`autoiterate.py:117`).
- If a gate is dropped from the matrix and its name opened with a 5/5/1 label and a dash, its old row
  looks like a reviewer's finding and can be grouped. No entry on this machine is of that kind.
- `none needed`, `(none)` or `n/a` after the marker still give an item, as does a sentence with a
  colon or dash right after the words. This errs towards showing.
- The comment in `template/pdca.toml.jinja:70-72` ("put back into §6 at handover, where you must clear
  each one") is left alone. It is out of the brief's scope, still right for every row §6 shows, and a
  change would reach every instance's config at its next update.

## Ruled out, with cost

- **Patching only the plan reader of the last attempt.** One line in its
  `carry_plan_advisory_ticks`, plus building `others` and handing it down: 7 changed lines. I built it
  in a scratch copy and ran the new tests on it.

  ```diff
       ticked = {autoiterate._row_text(line) for line in signoff.cleared_needs_human(summary_path)}
  +    ticked -= others      # texts of the IMPL, Validation and no-verdict rows
       ticked |= grouped
  ```

  It fixes the reported case, but 20 of the new checks still fail. The second case in the table above
  is still there, and a plan finding with an identical twin row can no longer be cleared at all, not
  even with both ticked. It also keeps two readings, which the brief's invariant rules out. One
  reading is not bigger: the production diff is +322/−146 lines, against +311/−110 for the last
  attempt.
- **Making twin rows differ, with a suffix or an id.** That is the row id the brief excludes, whatever
  it costs.
- **Letting an open row always protect a finding of the same words.** One line more in `_read_ticks`,
  `kept.update({line} & known)`. I ran it too: it breaks (e), because a ticked group keeps a wording for
  as long as an IMPL, `Validation` or no-verdict row of the same words is open.
- **Recognising a gate row by its text alone**, without this round's gates. One parameter less on
  `_group_label`, but a reviewer's wording that contains ` unverifiable — ` would never be grouped. It
  makes no difference to the 161 labelled entries on this machine.
- **A flag telling `retire_cleared` not to write the plan record at iterate-plan.** I built it, a
  parameter handed down from the driver, and took it out: it had no observable effect, because
  iterate-plan archives that file with its evidence.

## Existing tests

None restated. One comment in `test_autoiterate.py:2433` names the function that replaced the old
one. The four suites the brief names stay green.

## What I read and what I left behind

- Besides the brief, I read the two earlier attempts under `iteration-v1/` and `iteration-v2/`, since
  the carry-forward points at them, and this instance's bundles, read-only, for the comparison above.
- The worktree holds one untracked scratch directory of mine, `.scratch642/`. It is not in the patch.
  Its `live/` folder has copies of this instance's bundles, so it must not be committed.
