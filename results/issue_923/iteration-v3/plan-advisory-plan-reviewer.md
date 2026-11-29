Bash was unavailable in this run (sandbox failed to start: `apply-seccomp: ... Permission denied`); review done with Read/Grep/Glob.

# Plan review — merge-mode-remark-round-reply-resolve-merge (#923)

- NEEDS-HUMAN — **The tracker thread could not be checked: no `notes.json` and no `sources/` in the bundle.** The cwd holds only `brief.md` and `dependency-state.json`. The "Design (binding, from #840)" block, and the claim that #922's round "stops with 'reply to / resolve the addressed threads, then re-run'", cannot be checked against any comment. Before sign-off, a human should confirm that the binding design really is #840's latest word and that no later comment changes it.

- NEEDS-HUMAN — **The prerequisite is not on main, so the base is wrong today and the Reproduction is false.** `dependency-state.json` gives `"922": {"exists": true, "state": "PLANNED"}`. The brief's Reproduction says "With #922 on main, a published round stops …". On the target, a search for `round_commits|remark-round|remark_rounds|remark rounds exhausted|reply to / resolve` in the whole tree finds nothing. So the RED step (Falsifiability: "after the round's publish, no … mutation is recorded") cannot even be set up on `main`. Nothing on main publishes a round. The bundle has to stack on 922's branch, or be held until 922 merges; `Repo + branch target: … @ main` alone strands it.

- NEEDS-HUMAN — **#921 is used directly but not declared.** The design and criterion consume #921's artifacts: the "addressed" rule, `remark-responses.json`, the "held by a this-round §6 row" rule, and the `ignored: non-collaborator` marking. None of these exist on main: there are no matches for `remark-responses|non-collaborator` under `template/`. Only `Depends on: 922` is declared. If 922 does not itself declare 921 and land it first, legs (e) and (g) have nothing to read. Declare 921 explicitly, or state that it comes in through 922.

- NEEDS-HUMAN — **The cited "#922 stop line" is not #922's.** The scope says it replaces "#922's stop line with the `merge_wave` re-run in `flow.py` (`:3471-3477`)". On main, `template/src/pdca_harness/flow.py:3471-3477` is the existing generic merge-mode branch:
  - `if merge.merge_wave(...): print("flow: wave {k} did not merge; STOPPING — later waves not run.") ; break`
  
  That code predates #922. Replacing it would change merge-mode failure handling for every wave, not only remark rounds, which is a hidden second change. Once 922 lands the line numbers will move as well. The brief should point at 922's actual stop line, and say explicitly that the generic `did not merge; STOPPING` path stays as it is.

- NEEDS-HUMAN — **Leg (f) tests #922's behaviour, which is out of scope.** "With `remark_rounds = 2` and a NEW thread T3 on the round commit, a second round opens for T3 only". Opening a round and the "remark rounds exhausted" budget stop are round-opening and budget logic. The brief puts that outside scope ("Out of scope: … the push (#922)"). Either the budget and stop-line wording are #922's, and this leg only re-asserts them (they are already covered by "#922's tests stay green" in leg (h)), or this bundle is quietly adding or changing them. Pick one. As written, a failure in leg (f) cannot be assigned to either bundle.

- NEEDS-HUMAN — **Criterion (3) is unexplained and probably cannot be checked as written.** "`pdca status` lists P with its state as any bundle; the archive is `iteration-v1/`." Nothing in the design says why an `iteration-v1/` archive would appear. On main, `iteration-vN/` is created by iterate-to-Plan/Do archiving (`state.py:325`, `test_split.py:1785`), not by a merge or a remark round. "with its state as any bundle" names no expected state value. A reviewer cannot falsify this. Name the expected `pdca status` state for P (e.g. `MERGED`/`COMPLETE`) and the step that creates `iteration-v1/` and what it should contain, or drop the clause.

- NEEDS-HUMAN — **The reply text is undefined.** "use the exact reply text shown in SUMMARY.md". Which SUMMARY.md (the bundle's? #840's?), and which section? Criterion (1) only checks that the reply is "naming the round sha". The de-duplication rule in the design ("a reply naming the sha") and leg (b) both depend on matching that text. Without a fixed template, the de-dup match is not specified. Give the literal format, or the matching rule (e.g. "body contains the full 40-char sha").

- NEEDS-HUMAN — **The de-dup read cannot reuse the existing thread reader, and the brief does not say so.** `merge._THREADS_QUERY` (`merge.py:542-555`) asks only `comments(first: 1)`. `_review_threads` (`merge.py:582`) drops resolved threads and pages threads, not comments. The design's "page the thread's whole comment connection" therefore needs a new per-thread, comment-paged GraphQL query that handles the cursor and failures. That is real added surface. The brief's citations list `_remarks_block` (`:639`) but not `_review_threads` / `_THREADS_QUERY`, the peer that the cursor-loop and "None means unknown" pattern should copy (`merge.py:597-636`). Add that citation, so Do copies the existing never-endless paging rule (`cursor in followed → None`) instead of inventing one.

- NEEDS-HUMAN — **Scope check, otherwise sound.** The `merge.py` peer citations resolve on main:
  - `_refuse` `:525`
  - `_remarks_block` `:639`
  - `_merge_one` `:762`
  - rollup gate around `:888-896`
  
  `docs/07-crosscutting.md:1033-1037` holds the #838 remarks paragraph where the new sentence belongs. Apart from the findings above, I tried to fault the reply/resolve/de-dup/head-check core as a single logical fix and could not.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
