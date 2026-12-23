# Build notes — #1252: a marker line counts only when it names a dependency

Base: `main` @ `3047b92`. Line numbers below are on that base unless marked "patched".

## What changed

| Where | Change |
|---|---|
| `template/src/pdca_harness/assemble.py:1083-1087` | The line match ("starts with the marker, holds the words anywhere") is now `_DEP_MARKER_RE` (the wider prefix) and `_names_external_dep` (the rule). The item is cut from the raw line as before, so its text is unchanged. |
| new block after `assemble.py:1067` (patched `:1070-1104`) | The rule: one regex with the brief's four forms, one for "no name", and the two steps that take the markup out of the line first. |
| `assemble.py:1079` (patched `:1117-1125`) | The docstring sentence that described the old match now describes the rule. |
| `docs/04-do.md:300` | One sentence: a marker line that only runs on in prose, or says `none` or `n/a`, declares nothing. |
| `template/tests/test_dependency_marker_prose.py` | New. |

`dependency_halt.py` is untouched. It still gets its names from the same parser (`dependency_halt.py:87`), so §6 and the halt cannot disagree.

## How the rule relates to attempt 4

I started from attempt 4's one-line rule, as the brief allows, and compared it with a hand-written reading of the brief's text over every sequence of up to five tokens from small sets. It gives the right verdict for every listed line, but it drops two kinds of named dependency that the brief's general wording keeps:

- A code span with a spaced dash or a `)` in it, such as `` …: `none — legacy` ``. The brief calls everything in a code span literal text; attempt 4 cut the name at that dash and read `none`.
- A value that starts with a dash, such as `…: --none`. Attempt 4 took the dashes for more separator.

So I kept its approach and changed two things: only one separator is taken off, and a code span keeps its backticks unless it holds the marker's words or a `none`. Over all 2,476,099 sequences of five well-formed pieces (closed code spans, bold, names, `none`, the separators), the patch drops nothing that attempt 4 keeps.

With malformed pieces it does drop a few that attempt 4 keeps. All of them have a blank code span right after the words, or a code span there that itself says "external dependency" where the name should be. I left those: neither names anything.

The price of the change is a few more false rows, one tick each: doubled separators such as `…: — none`, or a stray backtick next to `none`. They fall under the brief's fail-closed rule.

Nothing looks at any line but the marker line; `_BLOCK_RE` and `_heading_lines` are not back.

## What I ruled out

- **Reusing attempt 4's function unchanged.** The rule is 35 lines here (patched `assemble.py:1070-1104`) against 41 there, so there was no saving to set against the two dropped shapes above.
- **Replacing each code span by one placeholder.** This was my first version, and no shorter. A stray backtick then hides the rest of the line: ``external dependency`: `protoc` `` was dropped.
- **Ignoring markup only around the name, not in the whole line.** This saves the `_` regex and its loop, 3 lines. But a whole line in italics (`_…: none_`) then either stays a false row, or a name such as `none_` is lost.

## Refuting my own test

- **(a) Does it go red without the fix? Yes.** `run-verify.sh` reverts the production hunks and gets 25 failures, all assertion failures: 9 prose lines, 12 `none` lines, the three lines the brief marks "new", and the §6 test. The two other `none` lines start with `_`, which hid the marker on the old tree. The guards (36 named lines, 15 empty-marker cases, 9 other prefixes) pass on both trees, as the brief predicts. To show they can fail, I changed the rule in 43 ways, one part at a time; the test caught every one. The first round of that found four gaps in the test, now closed.
- **(b) Does it drive production? Yes.** It calls `assemble._declared_external_deps` and `dependency_halt.declared_dependencies`, and goes through `gates.run_gates` and `assemble.assemble_summary` to a real `SUMMARY.md`. Nothing is mocked.
- **(c) Does the fixture hold the fault? Yes.** The §6 test puts every prose and `none` line into one build-notes file, next to one real declaration.

## What I ran

- C4 `run-verify.sh`: PASS, red without the fix and green with it. T2, host-CI docs parity and C5: clean.
- `test_external_dependency_section6.py`, `test_builder_dependency_halt.py` and `test_evidence_provenance.py`: green, unchanged.
- Kept items have exactly today's text: compared with the parser from `HEAD` on 253,400 lines.
- **Driver suite:** 4,190 tests, 1 failure and 1 error. Both also occur on the unpatched base, because of my sandbox: it forbids Unix sockets, and it shows the trusted `bwrap` under another owner.
- **Root suite:** the update-compatibility tests pass with the patch. The render test cannot pass in my sandbox. It re-runs the driver suite in a rendered project, and the same three tests fail there with the patch and without it: the two above, and `test_no_pdca_toml_is_clean_error_not_traceback`, because `/tmp` is not writable for me and Python then puts its temporary files inside the project. So the T3 row at Check is the real evidence for this test.
- **Commit hooks:** the machine-local-files hook has nothing to object to. gitleaks finds nothing, but I ran the installed 8.21.2, not the pinned 8.30.1: `pre-commit` could not fetch that through my sandbox. The target configures no formatter.

## For sign-off

- No dependency was missing, and nothing needs a manual check.
- The brief's count over 10,247 build-notes files (695 to 660) was made with attempt 4's rule. I did not repeat it, because those files belong to other cycles and projects. It can only differ where a file holds one of the shapes described above.
- **A slip of mine, outside the task.** I first put scratch files into `$TMPDIR/probe` without noticing that the directory already existed, then moved the whole directory into the worktree. That took along `why_misshapen.py`, a file of another session from 2026-12-21. I moved it back at once, with its content, mode and timestamp intact. I had written `brief_lines.py` and `show.py` there; if files with those names already existed, they were overwritten. I saw no sign of that, but cannot rule it out.
- My scratch files are in `.probe-1252/` in the worktree, untracked and not in the patch.
