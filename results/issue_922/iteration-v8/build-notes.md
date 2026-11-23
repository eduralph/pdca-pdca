# Build notes — issue 922 / merge-mode-remark-round-publish (attempt 8)

Target: eduralph/pdca-harness @ main, built on the folded base (main + #921), worktree
`/home/eddie/pdca/pdca-harness.pdca-wt` at `ef54eff` ("pdca-integrate: issue_921").
All `path:line` below are on that tree with this `patch.diff` applied.

The iteration-7 sign-off kept attempt 7's design and asked for six fixes. So this attempt is
attempt 7's patch (`iteration-v7/patch.diff`, applied unchanged first) plus those fixes; I read
only `iteration-v7/patch.diff` and `iteration-v7/build-notes.md` (my own previous rationale),
not the reviews. Everything attempt 7's notes say about the main path still holds, except
where a section below says otherwise (`iteration-v7/build-notes.md`, items 1 and 5 of
"Decisions" are superseded).

## What this attempt changed, by carry-forward item

### 1. Host CI certifies the same bytes the commit is made from (C5)

- `publish.py:822-824` — step 10 calls `_host_ci_passes(..., pinned, patch=snapshot)`, the
  temp-file copy of `patch.diff` read once at step 3a (written at `publish.py:791-792`).
- `publish.py:1361-1362` — `_host_ci_passes` takes a keyword `patch` (default `None`);
  `publish.py:1408-1410` passes it on only when given, so the new-PR and stacked paths call
  `worktree.for_publish(d, repo, sha)` exactly as before (an existing suite,
  `template/tests/test_host_ci.py:450`, stubs `for_publish` with three positional arguments and broke
  when I always passed `patch=`; I changed my call, not that suite).
- `worktree.py:597-598`, `:632` — `for_publish` takes `patch` and applies it instead of
  `d/patch.diff` when given.
- Test: leg (p), case "patch.diff edited and put back" (`test_merge_remark_round_publish.py:994-1006`):
  the publisher leaf makes `patch.diff` add a file while it drafts; a second host-CI command
  copies the original back after CI ran, so step 12's bundle-vs-snapshot check passes and the
  push happens. Asserts the tree CI recorded equals the pushed commit's tree. Red on attempt
  7's code (CI recorded base + the edited patch).

### 2. No worktree left behind when `git worktree add` fails (C5)

- I checked git first (git 2.53, a scratch repo): with a post-checkout hook that exits 3,
  `git worktree add --detach` exits 3, keeps the worktree, prints the hook's message on stderr
  and "HEAD is now at …" on stdout.
- `publish.py:841-843` — step 12 sets `wt = path` before the add, so the `finally`
  (`overflow_remove`) always runs. An add that failed before making anything costs one failed
  `worktree remove` plus a `prune` (best effort, as `overflow_remove` already is).
- `publish.py:600-608` — `_git_says` now takes the `error:` / `fatal:` / `!` / `remote:` lines
  first, then the last stderr line, then the last stdout line. Before, it took the last line of
  stderr+stdout, which for this failure was "HEAD is now at …", not the hook's words.
- `worktree.py:625-630` — the same leak in `for_publish` (host CI's worktree, step 10):
  `overflow_remove` before it raises. **This touches a helper the new-PR and stacked paths use
  too** (they leaked the same way); the change is cleanup on failure only, no message or
  success path changes. I did it because the round's own guarantee ("the worktree is removed",
  criterion (4)'s `git worktree list`) fails without it whenever host CI is declared. Worth a
  look at sign-off since the brief puts the new-PR path out of scope.
- Tests: leg (o) cases "a post-checkout hook that fails" (no host CI: stops at "the throwaway
  worktree", the line carries "post-checkout says no") and "…, host CI declared" (stops at "the
  host CI gate") — `test_merge_remark_round_publish.py:950-978`. Both check criterion (4)'s
  snapshot (`git worktree list` included) and that no overflow directory is left. The stop
  line for the host-CI case still says "see the lines above"; `for_publish`'s own message does
  not include the hook's words. I left that message alone (new-PR path text).

### 3. Empty or "." `contribution` refused at step 2

- `publish.py:664-668`, `:684-687` — step 2 now requires `contribution`'s last entry to be an
  `iteration-v<n>` name of a directory in the bundle; anything else stops at "its records"
  naming `contribution`. Step 8 (`publish.py:794-801`) then moves the texts into that archive
  with no check of its own (the old inner check came after the `dst.exists()` skip, which is the
  bug the sign-off found: `d / "" / name` is `d / name`). The dry run's plan uses the same
  checked name.
- A pushed round whose archive directory was later deleted by hand is now refused at step 2
  rather than reported done at step 3; that follows "a malformed record is refused at step 2".
- Tests: leg (h) cases "no contribution" and `contribution ["."]`. Red on attempt 7's code
  (the round committed with the first publish's `commit-msg.txt` and pushed).

### 4. Tighter test assertions

- Leg (h) now asserts the step of every case (`stopped at {step}: `,
  `test_merge_remark_round_publish.py:795`): "its records" for the record cases, the three
  `pushed` ones included; "the submodule check"; "the T4 gate". It also asserts no round texts
  were drafted for every case stopped before step 8 (the first publish's `commit-msg.txt`
  still at the top level, nothing moved into `iteration-v1/`), and exactly one round draft for
  the T4 case, where T4 judges the round's own texts.
- Leg (m) asserts the step of every case (`:934`); "a hook rejects the commit" now needs
  "stopped at the commit: " and the hook's own "a hook says no" (before, "the commit" also
  matched "the commit's tree …").

### 5. "remark rounds exhausted" on an ordinary second flow run (T5)

What I found (a probe of the second `flow_ids([P, Q])` on attempt 7's code): the trigger is not
reached at all. P is COMPLETE, so `flow_ids` skips it as terminal (`flow.py:3997-4004`); the
merge before wave 0 (`flow._merge_prereqs`) takes it, since it is marked for its patch, and
`_merge_one` refuses it as a live round (`merge.py:855-860`); Q is held by `_runnable`. No
`merge_wave` runs, so `open_round` is never called. The sign-off's cause is the second half:
even where the trigger IS reached on a later run — a round accepted by that later run, then
refused at that wave's merge — its remarks file was archived by the reopen and `_merge_one`
never writes a new one for a live round, so `open_round` returned `(False, "")` at the
remarks-file check (`remark_round.py:526-530`) before the cap.

The fix reads the cap from the round record alone, in both places a later run meets the round:

- `remark_round.py:295-317` — `exhausted(cfg, d)`: the cap line for a live round whose
  `rounds` has reached `[driver].remark_rounds`, else "" (rounds off, no round, below the cap,
  unreadable record). It lists the threads the record still has `open` (labelled "threads open
  in its remark-round.json", since no host read is made). `_exhausted` (`:295-297`) formats the
  line for both callers.
- `remark_round.py:526-530` — `open_round`'s no-remarks return now returns `exhausted(cfg, d)`
  instead of "". **Deviation from the brief's step (3)**, which said `(False, "")` there; the
  brief assumed a later run still had the earlier stop's `merge-remarks.json` at the top level,
  which the reopen archives. Non-live bundles and live rounds below the cap get "" exactly as
  before; nothing is read from the host.
- `flow.py:1829-1833` — after the merge before wave 0 refuses a live round, the flow prints
  `exhausted`'s line once. No host call (the round record only).
- What is still not covered: `pdca flow <P>` naming only the round, with no bundle depending
  on it, never reaches a merge step, so it prints `line` (the sha) and no cap line. I did not
  add a third call site (`flow_ids`' terminal skip) because the flow with Q would then print
  the cap line twice.
- Tests (through the flow, no direct trigger call, no recreated remarks file):
  leg (g)'s second `flow_ids([P, Q])` (`test_merge_remark_round_publish.py:707-718`) and a
  subtest where the round is accepted only by the second run (`:720-733`), both asserting one
  cap line naming the PR and T1/T2, no hold line, no `latestOpinionatedReviews` call, nothing
  pushed, Q not built (`_rounds_exhausted`, `:735-744`).
- Docs: `docs/07-crosscutting.md:1201-1204`; module docstring `remark_round.py:22-24`;
  `open_round` docstring.

### 6. Docs retry advice (T5)

- `docs/07-crosscutting.md:1195-1201` — a failed step up to and including the push records
  nothing and `pdca publish <id>` retries it; a record write that fails after a successful push
  is called out separately: the commit is on the PR, the line names the commit and the file,
  do not re-run publish, record the commit by hand (`pushed` / `round_commits`). This matches
  the stop line at `publish.py:882-886`. `_publish_round`'s docstring says the same
  (`publish.py:636-644`).

### Not changed, as the sign-off asked

The linked-worktree ref sharing (hooks in the throwaway worktree can write the operator's
`refs/stash` and `refs/heads/*`) is untouched, and the docs' "never touched" claim is as it was.

## Decisions carried over from attempt 7 that still stand

From `iteration-v7/build-notes.md` ("Decisions"), still true here: dry run on an empty delta
writes nothing (item 2); `round_commits` checked at step 2 (item 3); a missing `patch.diff` is
an empty delta (item 4); the step-7/step-8 order (item 6); the changes to #921's suite
`test_merge_remark_round_open.py` (item 7, not edited further in this attempt); how the
criterion's "none recorded" checks are scoped (item 8); C4 runs both changed test files (item 9).
Item 1 (no cap line on a re-run) and item 5 (host CI reads the bundle's `patch.diff`) are
replaced by sections 5 and 1 above.

One test-harness change: the wrapper around `publish.publish` now dirties the operator's
checkout before it runs a case's one-shot hook (`test_merge_remark_round_publish.py:289-293`),
because the dirt includes `git checkout -B fix/50`, which a failing post-checkout hook would
otherwise break inside the test itself.

## Red → green, and the three questions

All through the project's gate scripts, from the instance root, with `timeout`:

- **C4** `engine/scripts/run-verify.sh` (`PDCA_BUNDLE` = this bundle, `PDCA_WORKTREE` = the
  worktree) on the final `patch.diff`: green leg — `test_merge_remark_round_open` 61 tests OK,
  `test_merge_remark_round_publish` 16 tests OK; red leg (production hunks reverted, tests kept)
  — 61 tests FAILED (47 failures, 5 errors; 52 of 61 methods red), 16 tests FAILED (43
  failures, 14 errors; **16 of 16 methods red**); no `_FailedTest`.
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Afterwards the worktree is
  byte-for-byte base + `patch.diff` (re-diffed and `cmp`'d).
- **T2** `engine/scripts/run-docs-check.sh`: `lint_docs: OK`, `render_site: link audit OK`.
- **T3** `engine/scripts/run-suite.sh` on the final `patch.diff`: root suite 52 tests OK
  (render + update-compat, so the `pdca.toml.jinja` change renders and updates), driver suite
  3078 tests OK (2 skipped). `PDCA-EVIDENCE: root suite OK, driver suite OK`, exit 0. (An
  earlier T3 run failed in the root suite because of my own scratch repo; see Housekeeping.)
- Before the final T3, the leg (j) suites and their neighbours, run directly with a timeout
  (`test_merge*`, `test_publish*`, `test_worktree`, `test_merged`, `test_host_ci`,
  `test_flow_merged_prereq_*`): 469 tests OK. `test_publish*.py`, `test_merge.py`,
  `test_merge_review_remarks.py`, `test_merge_resume_stranded_prereq.py` and `test_host_ci.py`
  are unedited.
- Cross-check: the new test file against attempt 7's source (exported to `.scratch/v7src`):
  exactly the six new cases fail — (g), (h) "no contribution" and `contribution ["."]`, (o)'s
  two post-checkout cases, (p) "patch.diff edited and put back"; the tightened assertions pass
  there, as they should (attempt 7 behaved right in those cases; the old assertions were only
  loose).

**(a) Genuine red?** Yes. C4's red leg (every production hunk reverted) fails all 16 methods
on assertions, not imports (the file imports only modules; `review_bots` is set as a plain
attribute). For this attempt's six fixes I also reverted each one alone in a scratch copy of
`src` (`.scratch/mut/<name>`, run with `PYTHONPATH` pointing there); each turned exactly its
own case red:

| fix reverted | red case |
| --- | --- |
| host CI given the bundle's `patch.diff`, not the snapshot | (p) patch.diff edited and put back |
| `wt = path` back after the add's return-code check | (o) a post-checkout hook that fails |
| `for_publish` no longer removes a failed add | (o) …, host CI declared |
| `_git_says` back to "last line of stderr+stdout" | (o) a post-checkout hook that fails (hook's words) |
| no `contribution` check at step 2 | (h) no contribution; (h) contribution ["."] |
| no cap line after the pre-wave merge refusal | (g) second `flow_ids([P, Q])` |
| `open_round` back to `(False, "")` with no remarks | (g) round accepted by the later run |

**(b) Production path?** Yes. Every case runs `flow.flow_ids` (or `cli.main`) with the real
driver, worktrees, merge step (`_merge_prereqs` and `merge_wave`), `remark_round.open_round`
and the real round publish against a real bare origin. Host CI is real `[gates] host_ci`
commands run by `_host_ci_passes` in the real `for_publish` worktree. Only the model leaves and
`gh` are stubbed.

**(c) Fixture includes the fault?** Yes. The failing post-checkout hook is a real hook in the
operator checkout's `.git/hooks`, so git really keeps the worktree. The edited `patch.diff` is
really rewritten by the publisher leaf and really put back by a host-CI command between
steps 10 and 12. The bad `contribution` values are written into the real `remark-round.json`.
The second flow run really starts from the first run's on-disk state (pushed round,
archived remarks file).

## Commit-readiness

The target has no formatter or pre-commit config (`.pre-commit-config.yaml`, `pyproject.toml`,
`setup.cfg`, `ruff.toml` absent), no `core.hooksPath`, and no installed hooks in the primary
checkout (`pdca-harness/.git/hooks` holds only `*.sample`); CI checks DCO and docs only.
CONTRIBUTING.md asks for DCO sign-off (`git commit -s`), done at publish. Every changed Python
file compiles (`py_compile`); added code lines are at most 100 characters (the only longer
added lines are two Markdown table rows in `docs/09-configuration-reference.md` from attempt
7, which T2 accepts). `patch.diff` applies cleanly to `ef54eff` (`git apply --cached --check`
in a scratch index).

## Housekeeping

- `.scratch/` in the worktree is untracked and not in `patch.diff`: probe scripts, the
  mutation runner and its copies of `src`, the export of attempt 7's `src`, scratch indexes and
  gate logs.
- I made a scratch git repo there to check git's post-checkout behaviour. That broke T3's root
  suite on its first run: `tests/test_update_compat.py:95-101` copies every top-level entry of
  the worktree into a new repo, the nested repo became a gitlink with no `.gitmodules`, and
  copier's clone failed (`fatal: No url found for submodule path '.scratch/gitexp/repo'`).
  Renaming its `.git` is blocked here (protected path), so I moved the folder to
  `.scratch/__pycache__/gitexp`: gitignored, and skipped by that copy's `__pycache__` ignore.
  The re-run passed. If the harness reuses this worktree for Check, nothing nested is left
  outside `__pycache__`. No file was deleted; nothing was written outside the worktree and this
  bundle.
