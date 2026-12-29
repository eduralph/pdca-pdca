# Adversarial review: issue #1297, iteration 4

**Result: the fix is not refuted.** This round's two code fixes hold. One gap next to fix 1 needs a ruling. It is not a regression, and it does not break the letter of the brief.

## For the human

- NEEDS-HUMAN [human] — `template/src/pdca_harness/publish.py:620` (`again=pr_failed`): `pdca publish --no-pr` still ends in the forged push that this round closes for a failed `gh pr create`.
  - **Reproduced** with the test file's own fixture. A `pdca gates` is killed while its row still runs. `pdca publish 7 --no-pr` pushes, exits 0 and removes the record. The row then writes `patch.diff`, and the bundle still reads `COMPLETE`. `pdca flow 7` exits 3 and advises "Publish it with `pdca publish 7`". That command exits 0 and force-pushes the row's patch: `f` on `origin/fix/7-hold` goes from `fixed` to `forged`, and a PR is opened.
  - **Controls:** if the row writes nothing, the re-run pushes `fixed`. If `gh pr create` fails instead, the record stays, the bundle reads `HELD` and nothing is pushed.
  - **Why it needs a ruling:** the command succeeded, so by (f) its record may go, and `docs/05-check.md:714` says so on purpose ("its PR, if it opens one"). But `publish.json` has an empty `pr_url` in both cases, and `flow` advises the same re-run. The sign-off ruled only on `pr_failed`.
  - **If it should be covered:** `again=not pr_url` looks sufficient (not tried), plus a test and the sentence in docs 05. No test in `test_unfinished_commands.py` uses `--no-pr`. Otherwise, name it beside the known limits in ADR-0026.

## Minor, no rebuild needed for these alone

- P3, `template/src/pdca_harness/cli.py:174`: the exit-status text of `pdca flow --help` lacks the rule that this round added to the two quality-cycle pages (a run stopped by a record, or with a bundle that reads `HELD` at its end, exits 1, not 3). `docs/08-command-reference.md:94` introduces its summary as "from the tool's own help", but the sentences this diff adds at `:105` are not in that help.
- `template/src/pdca_harness/integrate.py:1315` (`_none_held`): no test pins the check *before* the read, which the sign-off asked for. With the first `ask()` removed, the four tests I ran for this round stay green. The check after a failed read gives the same line, so I found no input where the outcome differs.

## What I tried and could not refute

- **Red to green.** I re-ran the new file on the patched tree: 73 tests, OK. I did not re-run the red leg. `gate-logs/C4-verify.log` shows 279 failures on the base, all assertion failures and no import errors. 67 of the 73 tests are red there. The other 6 are guards for behaviour that already held, such as (j), the live window. The tests run the real CLI in new processes, against a real git origin and a scripted `gh`.
- **Fix 1, `publish.py:620`.** With `again=False`, 2 tests go red (10 subtests). I also ran a failed `gh pr create` followed by `flow 7 8` in stack, merge and none mode, with and without a later row write. The remote did not move, 8 was not built, and a write by the row always gave `HELD`. A `gh` killed by a signal behaves the same.
- **Fix 2, `integrate.py:1217` and `:1272`.** With the checks after the read removed, 8 subtests go red.
- **Unreadable files in a held bundle.** I made each of 7 files of a held bundle non-UTF-8, across 4 kinds of edge and 3 wave modes, and ran `waves`, `status`, `queue`, `cleanup`, `record` and `flow`. There was no traceback. No bundle that depends or stacks on the held one was built, and each such `flow` named the record.
- **Holds that appear late.** In stack mode I had the hold appear at 9 further points of a run (fold, carried tips, base plans, late-rewrite check and others), with 3 kinds of unreadable file. There was no traceback, and every run exited 1 with 7 reading `HELD`.
- **Docs items 3 and 4.** Both quality-cycle summaries and the ADR-0026 limit say what the sign-off asked for.
- **No existing assertion changed (h).** The only test file in the diff is the new one.

Not re-run here: the full driver suite (T3) and the host CI check. For those I rely on the frozen logs, which are green.

<!-- pdca:leaf-complete -->
