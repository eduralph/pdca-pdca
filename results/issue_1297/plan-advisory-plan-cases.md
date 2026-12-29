# Plan cases: every-command-respects-an-unfinished-beat

Dimensions I went through: the record's state (absent / holds nothing / holds, i.e. an accept was planted / unreadable / driver still alive / moved away); each command in the brief, and the commands that write to bundles but are not named; when the bundle becomes held (at intake, before a step on the host, after a step on the host); the batch shape (named / CSV / split child / prerequisite / a scan of every bundle when no ids are given); dry run vs apply; base guards (inside or outside a run, `completed/`, cross-repo).

The brief does state one fail-closed rule: "the command does nothing to the bundle or the host, and its line names the record". It also covers most cells by name. The cells below are left unsaid, or the default rule gets them wrong.

- NEEDS-HUMAN — **After a step on the host, the bundle is held by the time the command writes its record, for every command except `publish` and `revert`.** (g) and the matching case ("`publish.json` or `revert.json` after that step … through one shared helper") cover only those two. Three other commands also take a step on the host and then write a record of it:
  - `split --accept`. The brief judges the bundle again only before "the first issue `split --accept` files". It says nothing about the later issues, or about writing the children once some issues are already filed.
  - Merge mode. `_merge_one` (`merge.py:802`) merges, then writes its non-final-wave mark (`mark`, issue #839) and the post-merge state.
  - `cleanup --apply`. It closes or comments on an issue, then writes the RESOLVED/DISCONTINUED record (`cli.py:355-363`).

  For these cells the default rule ("does nothing to the bundle") says skip the write. That loses the only record that the issue was filed or the PR was merged, so a rerun files the issue again or misreads the merge. That is the opposite of what (g) settles for `publish`. Decide whether (g) and its shared helper cover every command that takes a step on the host, or name each one. Also say whether the remaining issues of a split that is partly filed go on or stop.

- NEEDS-HUMAN — **`pdca record` is in neither scope nor out of scope.** It commits the bundles that `state` says are terminal-finished to the instance repo and, with `[records] mode = "pr"`, pushes and opens a PR (`record.py:1-15`, `cli.py:412-421`, `cli.py:507`). So it acts on the host because of a bundle's files, which is exactly what the invariant forbids. Yet the Defect line and (a) leave it out. The out-of-scope list covers only commands "that only read", and `record` is not one. `record.py` does appear in the Reuse list ("`record.py` … `waves.py`, `manual_test.py`"), so it is unclear whether Do must change it, and no criterion leg would catch Do skipping it. Add `record` to (a), with its no-ids form, or rule it out explicitly.

- NEEDS-HUMAN — **No ids given, so the command scans every bundle: what happens to a held bundle it meets, and to the exit code?** `cleanup` defaults to "every issue_* bundle" (`cli.py:364-365`), and `record` to "every terminal-finished bundle" (`cli.py:417-419`). (a) settles only "a bundle the operator named makes the command exit non-zero". (b) sets the skip-with-the-line rule for bundles that were not named, but only for `flow`. (d) covers only the root scans in `leaves.py`. For a held bundle that a no-ids `cleanup`/`record` run meets, the brief does not say whether it is skipped with the line or silently, or whether the run exits 0 or non-zero. The same gap applies to report mode, which is what `cleanup` does by default (dry run): if the bundle was named, does report mode refuse with a non-zero exit or report it? Today, without this change, a sweep like this archives or records the held bundle unless Do extends (b)'s rule to it.

- NEEDS-HUMAN — **A record whose driver is still alive (a `pdca gates` running in another process).** Every criterion leg uses a gate run "that was really killed (SIGKILL)". (e) and (f) split the record's states into "holds" and "holds nothing", and (f) has every command that writes "remove the record right before its first write". The brief never names the case where the record holds nothing yet because its driver is still running. If that case falls under (f), `publish`/`cleanup`/`split` would remove the record of a live run. The record's "judging" is put out of scope and left to #1294. But `dependency-state.json` shows 1294 as `PLANNED`, and nothing in the target tree at `02a45db` judges a record on disk (`hold.py:44-48`: "Outside a run every function here answers 'not held' and records nothing"). So nothing in the tree confirms that #1294 makes this distinction. Ask for one sentence, "a record whose driver is alive is never settled; the command refuses", and a test case for it, or confirm that #1294's brief owns it.

- NEEDS-HUMAN — **Some commands that write to bundles are covered only by the umbrella line in the Defect.** `revalidate`, `try` and `init-issue` appear in the Defect and in (a)/(Cases). But (f), "each command that writes to the bundle", has no list of commands, so a test cannot check every member. In the tree, at least `publish`, `revert`, `split`, `cleanup`, `revalidate`, merge mode, `record` and the `init-issue`/CSV intake write to bundles. Give (f) the same list of commands as (a), plus `record` if it goes in, so "each" can be checked.

Checked and found covered (no finding):
- the dependents' readiness check: it reads `state.state(p) != COMPLETE` (`flow.py:1471`, `:1781`), so a held prerequisite blocks its dependent as the brief's case says
- partners named in `Conflicts with`
- archived bundles under `completed/`
- a bundle moved by hand
- a bundle held by both the run and the record
- a merge-mode dry run, or a merge-mode attempt that finds nothing to do
- an unreadable record: the default rule holds it, and (f) stops if the record cannot be removed
- a split child that is held
- a run that stopped at a held bundle exits non-zero
- `status`/`waves`

<!-- pdca:leaf-complete -->
