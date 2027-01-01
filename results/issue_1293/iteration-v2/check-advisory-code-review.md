# Advisory code review: issue 1293

No blocking correctness bug found. One low-severity finding.

- NEEDS-HUMAN [impl] — `docs/10-upgrading-an-instance.md:185` (cause: `template/src/pdca_harness/gates.py:1718`): the upgrade note says "Two set-ups that worked stop", but there is a third. A runner that starts with the shell's dot builtin, such as `runner = ". ./engine/env.sh && cargo xtask"`, passed the old check, which let any first word starting with `.` through, and worked wherever rows run from the instance root. Its first word is now the bare name `.`, so the row fails with `delegated runner '.' not found on PATH — install it or fix [gates].runner`, advice that does not fit. I ran the old and the new `_delegated_cmd` on `. ./engine/env.sh && echo`: the old command exits 0, the new one is refused. Refusing it follows the brief's fail-closed rule, so the code can stay; name this form in the note with its way out (the row's own `cmd`, or a wrapper script as the runner).

## Checked, nothing to report

- **Round 1 findings.** Both are fixed. `x.sh/` and `x.sh/.` are refused, and an operator directly after the first word (`x.sh>out.txt`) ends that word. Tests cover both.
- **First-word parsing** (`gates.py`, `_first_word` / `_runner_cmd`). I probed about 20 forms, including escapes, comments, globs, command substitution, assignment prefixes, a carriage return and a NUL. None raised, and none resolved to a script other than the one named. The extra `shlex.split` is not redundant: it refuses unbalanced quotes in the later words.
- **Callers.** `_run_one` and `publish._t4_passes` are the only users of `_delegated_cmd`, and both take the new three-part result. The new `None` from `_t4_passes` is falsy, and its one production caller, `_through_t4`, handles it.
- **Wave stop, carry and publish.** The configuration wording appears only when every failing gating row (for publish, every row that did not pass) is a runner error. Mixed failures keep the ordinary wording.
- **Reuse and efficiency.** There is one resolution rule, used by every path, with no duplicated logic or hot-path cost worth raising.
- **Tests.** The new tests run real scripts and real gates. `gate-logs/C4-verify.log` shows them red without the fix, and `gate-logs/T3-suite.log` shows the full suite green. I did not re-run the suites.

<!-- pdca:leaf-complete -->
