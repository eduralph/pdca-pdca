# Adversarial review — issue 894 (refresh guard by line-text counts)

I re-ran the bundle's evidence on the patched tree at `$PDCA_TARGET`. `test_flow_continued_line_refresh_guard.py` gives 32/32 green and #893's `test_flow_continued_line_refresh.py` gives 15/15. The C4 red leg (`gate-logs/C4-verify.log`) fails on assertions and on `UnicodeDecodeError`, never on an import. The tests drive `flow._drive_and_act` on real git, so they exercise the production path. I could not refute the evidence for the legs the brief lists.

I then wrote three histories outside the brief's legs, using the suite's own helpers (`RefreshGuard`/`ContinuedLineRefresh`, real git, `gh` stubbed). All three break the rule as the docs state it.

- NEEDS-HUMAN [human] — **False refusal that sticks when a bundle is cut from a newer base, and the base only edits its own line.** `template/src/pdca_harness/integrate.py:2570-2574` (`first`) and `:2493` (`folded.update(*first.values())`) count every commit on a carried owner's first-parent chain since the line's cut as folded work. That includes the base commits between the line's cut and the owner's fork point.
  - **Repro.**
    - `main` has `base.txt` = `b1 b2`, and W is folded onto the line, which sets the cut.
    - `main` adds `b3` to `base.txt`. No bundle ever touches this file.
    - X is cut from that newer `main` and carried in re-run 1, which is kept.
    - `main` then **edits** its own `b3` to `b3-edited`. This is not a revert.
    - Re-run 2 prints `refresh dropped — … would remove issue_X's work …: the lines put in base.txt (issue_X) would be gone or changed`.
  - **Why it matters.**
    - This contradicts the patch's own docs (`docs/07-crosscutting.md:1193-1194`: "the changes your base made to its own lines, reverts included, never count").
    - It also contradicts the brief's Scope ("Files only the base changed are never judged").
    - The documented limit (`docs/07-crosscutting.md:1238-1241`) admits only "your base **reverting** one of them". In fact, any later edit or deletion of any line those base commits added, in any file, triggers it, and the warning blames the bundle.
    - Nothing changes between re-runs, so every later re-run drops the same way. That is failure (b) coming back.
  - **Why the tests miss it.** Leg (iii) (`template/tests/test_flow_continued_line_refresh_guard.py:332-342`) passes only because W and X are cut from the same commit as the line.
  - **A possible bound.** Stop part 2 at the owner's recorded `publish.json` `cut_from`, which `integrate.py:1406` already reads. That changes the brief's definition of part 2, so a human has to decide it.

- NEEDS-HUMAN [human] — **Silent loss when the base reverts a bundle's line and adds the same text elsewhere in the file.** `integrate.py:2525` compares only counts per file.
  - **Repro.**
    - W adds `    log()` inside `def a()` of `f.py`; X is unrelated; both are on the line.
    - `main` merges W, reverts it, and adds `def c():\n    log()`.
  - **Result.** The refresh is **kept** with no warning, and `flow: carried issue_W, issue_X` is printed. The tip D is built on has no `log()` in `a()`.
  - **Why it matters.** This is failure (a), the loss #623 exists to prevent, for any single-line bundle change of a common text (`return None`, `}`, `pass`, a log call).
    - It breaks the brief's Default rule ("never keeps a refresh on a guess") and the Invariant ("refuse more often").
    - The docs cover only "a bundle's line your base moved within its file counts as kept" (`docs/07-crosscutting.md:1234`). A revert plus an unrelated addition is not a move, and the docs do not list it.
  - **Decision needed.** The cause is built into counting text without position, which the brief chose. At minimum, document it as a limit.

- NEEDS-HUMAN [human] — **Undocumented false alarm: the base adds its own text that matches a line folded work removed.** `integrate.py:2526` (`back`).
  - **Repro.**
    - `f.lua` is `if a … end / if b … end`; W deletes the `b` block.
    - `main` prepends its own new block `if c then / z / end`.
  - **Result.** The refresh is dropped with "the lines taken out of f.lua (issue_W) would come back". That is false: none of W's removed block comes back; only the base's new `end` raises the count.
  - **Why it matters.**
    - The way-out text (`integrate.py:2241-2244`, "only removed or changed its own copy") does not cover this case.
    - The known-limits paragraph (`docs/07-crosscutting.md:1231-1233`) lists only the delete/edit side.
    - In code with repeated closing lines (`}`, `end`, `fi`, `)`), a bundle that deleted any block makes every later base block in that file drop the refresh, and the drop repeats until the line is deleted.
  - **Decision needed.** Whether to accept this false-alarm rate, and how to document it and word the way out, is a scope decision.

- Note, not a tag (the brief requires #893's (iii-b) test to pass unchanged, so this is not iterable): in #893's (iii-b) case, `integrate.py:2539` names "cut" owners from `own` only and ignores `first`. One warning line therefore reads "would remove folded work: the lines put in w.txt (issue_W) would be gone…; w.txt (last changed by de58884c04ae on …) would go back…". The same file gets two different owners, and the headline says `folded work` although W is named.

- NEEDS-HUMAN [human] — **T3 red looks environmental, so this verdict is provisional on it.** `gate-logs/T3-suite.log` has two failures:
  - `test_leaf_workspace_admission…publisher_git_check…` fails on a `PATH` mismatch (lines 2107-2125 and 5915-5934).
  - `test_render_and_run.test_render_then_slice` fails after leaf `overloaded_error 529` retries (lines 83-148).
  - Neither touches `integrate.py` or the refresh. Confirm both on host CI before treating T3 as clean.
<!-- pdca:leaf-complete -->
