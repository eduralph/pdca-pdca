# Build notes — issue 642 / deferred-items-rechecked-and-grouped

Fourth attempt. Line numbers are those of the patched tree (`main` @ `3047b92` plus
`patch.diff`); "was" gives the line on `main`. I worked from `brief.md` and its three
carry-forward blocks, and did not open the `iteration-v*/` archives.

## The change

Rounds 1 and 2 were rejected for one cause: a tick was matched by the row's text, and nothing said
which findings that row's checkbox stands for. Now every §6 row carries them.
`assemble.section6_rows` returns the rows, assembly renders them, and the iterate step reads the
human's ticks against the same rows. It reads them once, for both records it writes (the ledger
and the cleared plan findings). Round 3 found two gaps in the grouping itself; the table below
says how each is closed.

| Where | What |
|---|---|
| `template/src/pdca_harness/assemble.py:59-67` | `Section6Row`: a row's text and the findings a tick on it clears. None for IMPL, STANDING and no-verdict rows. |
| `assemble.py:260-271` | The three gate-row forms, shared by the code that writes them (`:853`, `:902`, `:923`; the text is unchanged) and the code that recognises them. Also the "label, then ` — `" pattern. |
| `assemble.py:691-759` (was `_deferred_needs_human`, `:671-700`) | `section6_rows`: hides (a, b) and groups (d). Its docstring replaces the comment named in Supersedes (2) and states the consent rule (3). |
| `assemble.py:762-803` | `_clean_pass`, `_group_label`, `_grouped_row`, and the two patterns that say how such a row is set (`ROW_COUNT`, `ROW_NEXT`). |
| `assemble.py:459-460` (was `:435`) | The comment named in Supersedes (1). |
| `assemble.py:620-622` (was `:599-602`) | Assembly renders `section6_rows`. |
| `assemble.py:551-580` (was `:526-559`) | `carry_plan_advisory_ticks` is told what was cleared. It no longer reads the SUMMARY itself. |
| `assemble.py:1175-1215` (was `:1070-1091`) | (c): a dependency marker needs its separator and a value. |
| `template/src/pdca_harness/autoiterate.py:356-386` (was `:351-431`) | `retire_cleared`: one reading, then both records. |
| `autoiterate.py:389-442` | `_cleared`: which row a tick is on, and what it clears. |
| `autoiterate.py:445-496` | `_edit_clears`, `_shown`: what a row that was ticked and edited still shows. |
| `template/src/pdca_harness/driver.py:140-142`, `:359-390` (was `:140-141`, `:358-398`) | The call site passes each finding with its kind. The separate step for plan ticks is merged into it. |
| `template/src/pdca_harness/signoff.py:166-181` (was `:166-174`) | `needs_human_rows`: §6 rows in order, open and ticked. `cleared_needs_human` uses it. |
| `docs/07-crosscutting.md:505-535`, `:555-556` (was `:505-517`, `:537`) | The ledger paragraphs. |
| `template/tests/test_deferred_rows_section6.py` | New: 36 tests. |
| `template/tests/test_autoiterate.py:2433` | One comment names the renamed function. |

**No existing test cell was restated.**

## The three rejections

| Round | Finding | Now | Test (`test_deferred_rows_section6.py`) |
|---|---|---|---|
| 1 | A tick on an identically worded IMPL row erased a deferred question | The IMPL row clears nothing, and the question has its own row. Two rows that read the same are told apart by their order; if one was deleted, the tick clears nothing. | `:681` |
| 1 | A tick on a group with a plan finding let that finding come back | Both records come from one reading (`autoiterate.py:380-385`). | `:734` |
| 1 | The docs sentence said the opposite of the code | "So does one the driver can't be sure you ticked" directly follows "…stays." again. The text on shared rows comes after "…clears neither." | docs only |
| 1 | No tests for STANDING, `no_verdict` and an ambiguous edited tick | One subtest per kind, and an ambiguity test with a control case. | `:446`, `:661` |
| 2 | A tick on an IMPL row recorded an identically worded plan finding as cleared | The plan record takes the findings the checkbox stood for. | `:746` |
| 3 | The old row of a removed gate named `T5 Judgment — the repo's own lint` was grouped | A labelled text with a gate-row form anywhere after its label is never grouped (`assemble.py:780-784`). | `:475` |
| 3 | `raised 2×` stayed, a wording was deleted, and the tick cleared it | The count proves nothing. An edited row clears the wordings it still shows, and no other. | `:595`, `:610`, `:756` (held only by Plan) |

## The criterion, by test

| Criterion | Tests |
|---|---|
| (a) | `:208`, `:237`, `:294` |
| (b) | `:261`, `:281` |
| (c) | `:362`, `:369`, `:377` (§6 and the Do halt) |
| (d) | `:395`, `:401`, `:412`, `:419`, `:425`, `:438`, `:446`, `:475`, `:494`, `:706` |
| (e) | `:518`, `:525`; its limits: `:531` to `:700` |
| (f) | `:811`; unreadable ledger: `:817` |

## What I tried and ruled out

- **The count as proof that every wording is meant.** That is what round 3 rejected.
- **Counting a wording as shown when its words occur anywhere in the edited row.** This would save
  about 28 lines (`autoiterate.py:463-496`). I ran it against the new tests: 28 cases go red. In 25
  of them a tick clears a wording the human had deleted, because another wording quotes it, opens
  or ends with it, or reads like it.
- **My own first reader in this attempt.** It took any quoted words for a wording of their own, and
  accepted several edited wordings at once. A stricter fuzz run showed the hole: delete one wording,
  add a note to another that quotes it, and the tick cleared the deleted one (318 of 24,000 hostile
  rows). The reader now takes the wordings out one by one, longest first. Words that a missing
  wording could account for don't count, and an edited wording counts only if it's the only one
  missing.
- **Looking up the names of removed gates in the archives**, so that only real gate rows stay out
  of a group. It would take about 7 more lines:

  ```python
  past = set()
  for p in d.glob("iteration-v*/check-gates.json"):
      try:
          past |= {r.get("check") for r in json.loads(p.read_text(encoding="utf-8"))["rows"]}
      except (OSError, ValueError, KeyError):
          pass    # that round's gates stay unknown
  ```

  It can't replace the rule I use, which is one condition (`assemble.py:781`): a gate whose
  archive is missing or unreadable would be grouped again, which is round 3's finding. The price
  of my rule is that a reviewer's finding that itself contains ` FLAKY — ` or another form keeps
  its own row.
- **Keeping two readers of the ticks**, one per record. That was the cause of round 2. One reader
  is also shorter in `driver.py` (24 lines in, 32 out).
- **Marking twin rows in their text**, for example "(deferred)". The entry would no longer read as
  it does today, and the brief rules out row ids. Reading the rows in order takes 12 lines in
  `signoff.py`.
- **Aligning the edited row with `difflib`.** Considered, not built. It tells which characters
  survived, and for two near-twins those are the same characters. The rule for a missing near-twin
  (`autoiterate.py:495-496`) would still be needed on top.

## Refuting my own tests

- **(a) Genuine red? Yes.** `engine/scripts/run-verify.sh` takes the production change out and runs
  the tests again: 30 of 36 go red (161 failures counting subtests, no error, no failed import).
  The 6 that stay green guard what must not change: (f), the unreadable ledger, a single wording,
  entries without a label, a declared dependency, and a lone finding that contains quotes. I also
  broke the patched code one rule at a time, 102 times. The tests caught 101 (95 by the new file, 6
  only by `test_autoiterate.py`). The one left removes an early return (`driver.py:382-383`) that
  only saves work.
- **(b) Production path? Yes.** Every round runs the real beats: `gates.run_gates` with real
  commands, `assemble.assemble_summary`, `flow._maybe_auto_iterate` for an unattended round, and
  `signoff.record` plus `driver.advance` for the human's. One test makes `collect_needs_human`
  fail, to show that a failed reading clears nothing. No other production code is replaced.
- **(c) Does the fixture include the fault? Yes.** The gates really fail, flake (red first, green on
  the confirm run), can't run, are pending, deferred or gone. The ledgers hold stale gate rows,
  several wordings per label, near-twins and wordings that quote each other. The human's edits
  delete, annotate and reword. In `:261` and `:706` the harness writes the ledger itself, over
  several rounds.

## Checks

| Check | Result |
|---|---|
| `engine/scripts/run-verify.sh` | C4 PASS |
| `engine/scripts/run-docs-check.sh` | clean |
| Driver suite | 4219 tests, 1 failure and 1 error. `main` without the patch has the same two (4183 tests). |
| Template-repo suite | 62 tests, 1 failure |
| `gitleaks`, as the repository's commit hook runs it, on every changed file | no leaks found |

**My sandbox causes every one of these failures; none comes from the patch.** The driver runs
Check's gates outside it.

- I ran both suites with `engine/scripts/run-suite.sh` on a clean clone of `3047b92` plus the patch.
  In the worktree itself, three template-repo tests can't copy `.mcp.json`, a placeholder the
  sandbox puts there.
- Driver suite: `test_publisher_gh_finds_no_login_in_the_os_keyring_either` needs a Unix socket,
  which is not permitted here. `test_real_installed_copy_nests` needs the installed `bwrap` copy to
  pass its trust check, and it doesn't in here.
- Template-repo suite: `test_render_then_slice` renders an instance and runs the driver suite in it.
  That inner run has the same two problems and a third,
  `test_no_pdca_toml_is_clean_error_not_traceback`: it needs a temp directory outside the project,
  and `/tmp` isn't writable here.

I also checked the reading of ticks at scale, with wordings chosen to be confused:

| What I tried | Result |
|---|---|
| Every way to delete wordings from a shared row of 2 to 4, the rest as rendered (25,792 rows) | exactly the deleted ones stay |
| The same with notes beside others, and with quotes, separators or the count changed (372,658 rows) | no deleted wording is cleared |
| Random edits of one shared row (40,000) | no deleted wording is cleared |
| Random edits of a whole §6 with plan findings (64,000) | nothing is cleared that no ticked row shows, or that an open row still shows |
| The old reading against the new one where nothing is grouped (20,000 cases) | no difference |

Where it can't tell two wordings apart, the tick clears neither, so a few come back although the
row still showed them.

The repository has no formatter or linter to run. Its commit hooks look for secrets and
machine-local files, and no changed path is one of the latter.

## For the human at sign-off

1. **The three rulings under Supersedes need your word.** The one with a cost is (3): one tick on a
   shared row clears every wording in it, even if two reviewers meant different things. The row
   says so itself: `(raised 3×; one tick clears every wording)`.
2. **A dependency marker now needs its separator.** On `main`, any line that opened with the words
   was an item, also `NEEDS-HUMAN external dependency protoc — no compiler` or
   `NEEDS-HUMAN external dependency (protoc): no compiler`. Now the colon has to follow the words, or
   a dash with both parts after it. (c) wants a wrapped sentence that opens with the same words to
   be no item, and in general the two can't be told apart. The builder's role file already says to
   match the marker exactly. `none — <reason>` has the documented form, so it stays an item.
3. **"Eight words" is counted as Act counts them**, so the dash after the label is one of them.
4. **A deferred gate row that could belong to two gates** is hidden only when both pass cleanly. That
   happens when a gate's name or its evidence contains ` FLAKY — ` or another of the forms.
5. **Two identical rows can stand in §6**: this round's IMPL row, and a deferred question with the
   same words. Each has its own tick.
6. **After an update**, an old SUMMARY may show one row for such a pair. A tick on it clears
   nothing, and the question comes back open.
