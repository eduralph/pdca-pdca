# Build notes — issue 782, round 6 (same-wave conflict refused at accept)

Target: eduralph/pdca-harness @ main, base `565b373`. Worktree: `$PDCA_WORKTREE`
(`/home/eddie/pdca/pdca-harness.pdca-wt`). Line numbers are on the patched tree unless marked
"base".

## What I did

The round-5 sign-off kept everything and asked for a rebuild that fixes one defect (three
parts), plus one optional change. I applied `iteration-v5/patch.diff` unchanged (it applies
cleanly to `565b373`) and changed only `template/src/pdca_harness/integrate.py` and the test
file. The other six files of the patch (`docs/07-crosscutting.md`, `flow.py`, `publish.py`,
`signoff.py`, `state.py`, `test_flow_slice.py`) are byte-for-byte round 5's: I checked each
with `git diff` against a temporary local commit of round 5.

## 1. The check left its own files in the shared worktree

**The defect, reproduced.** `_would_be` applies a sibling's patch to the shared integration
worktree. If the patch adds a file that `.gitignore` covers, `git add --all` skips it and
`_reset_tree` keeps it (`clean -ffd`, no `-x`). The next check that builds the same sibling
passes `git apply --check --cached`, then its real apply fails with "already exists in
working directory", and the candidate is refused "could not complete". I confirmed this with
the new leg against round 5's `integrate.py`: 12, which shares no file with anyone, was
refused with "issue_10's would-be commit could not be built: `git apply` failed onto
origin/main, though `git apply --check` passed".

**The fix.**
- `_paths_added` (integrate.py:990-1002) runs `git apply --numstat -z <patch>`. That lists
  every path the patch writes: new and changed files, a renamed or copied file by its new
  name, a deleted file by its old name. It keeps only the paths that do not exist in the
  tree right before the apply (`os.path.lexists`). I checked the `-z` output format on a
  scratch repo, including renames and a path with a tab and quotes in it.
- `_would_be` (integrate.py:965-987) lists those paths once `--check --cached` has passed.
  The apply, `add`, `commit` and the HEAD read then run inside a `try`. After the commit is
  made (:986), and after any later step fails (:983-985), `_remove_added` runs. On the
  failure path it runs through `_put_back_after`, so if the cleanup also fails, that error
  is chained to the first one.
- `_remove_added` (integrate.py:1005-1017) runs `git --literal-pathspecs clean -q -ffdx --
  <those paths>`. If that command fails, it raises `IntegrationTreeError`.

**Why each choice:**
1. *Only paths that were not there before the apply.* The check never removes a file it did
   not write. That keeps the sign-off's fail-closed rule: a leftover that is not the check's
   own still makes the real apply fail, and it stays put. It also covers an apply that fails
   half-way (an I/O error): whatever it wrote is removed too. So I do not rely on `git apply`
   being all-or-nothing.
2. *After the build, not before the apply.* The round-5 notes suggested cleaning the paths
   before the apply. That would delete a leftover that is not the check's own, and the
   existing fail-closed leg would break. Mutation B below shows that leg catches it.
3. *`git clean` on those paths, not a Python `unlink`.* `git clean` never removes a path the
   index holds, so a new file that went into the commit stays until the tree moves off the
   commit (the next checkout or reset removes it). `-x` takes the ignored ones.
   `--literal-pathspecs` stops `*`, `?` or `[` in a file name from matching other files. In a
   scratch repo, cleaning `we*ird.log` removed only that file and kept `weXXird.log`.
4. *Not a blanket `-x`* (in `_reset_tree` or here). It would remove the re-gate's build
   caches. Mutation A below: the new leg fails because its planted build-cache file is gone.
5. *Not building the commit from the index* (`git apply --cached`, no tree apply). Round 5
   ruled this out. Publish applies to the tree and then runs `git add --all` (base
   publish.py:303, :309), so an index-built commit would include the ignored file that
   publish leaves out, and the trial would merge a different tree.

**Empty folders.** `git clean` on a file path leaves an empty parent folder behind if the
apply created one (scratch-tested). This is harmless: git does not see empty folders. In a
scratch repo, a `git apply` that creates a file where an empty folder of the same name
sits, and a `git checkout` of a commit that tracks a file there, both exit 0.

## 2. Git's own words in the failed-apply message

- `_git_stderr` (integrate.py:220-225) runs git like `_git` does, but also returns git's
  stderr on one line. Only the real apply uses it (:969-972).
- The message now reads: "issue_10's would-be commit could not be built: `git apply` failed
  onto origin/main, though `git apply --check --cached` passed; git said: error: ten.log:
  already exists in working directory (in <wt>) — check that checkout and the bundle's
  patch, then re-run". I also changed "`--check`" to "`--check --cached`" in that message,
  because since round 5 that is the check that runs.
- It reaches stderr only. `flow._refuse_unchecked` (flow.py:409) keys the row by kind alone
  (`_same_wave_unchecked_row`, :420) and prints the cause through `_failure(exc)` (:435). The
  leftover leg now asserts that the row text does not contain "ten.log".
- If `_paths_added` cannot read the patch, `_would_be` raises a plain `IntegrationError`
  naming that step, so the candidate is refused. A sibling is never left out for this: only
  the three sibling-own tests leave one out.

## 3. `_reset_tree`'s docstring

integrate.py:2656-2668. The docstring said an ignored file never makes a checkout or merge
refuse, which no longer covered every git step in that tree. It now adds that `git apply`
is the exception, that the check's apply removes what it added, and that an ignored file
anything else left still fails that apply (so the check does not complete).

## Optional (my call): "left out" lines only once the check has completed

- `same_wave_clash` now collects the left-out siblings (integrate.py:841, :852, :884) and
  prints them only after the tree is back and the lock is released (:895-896). A check that
  fails prints none of them. So a "could not complete" refusal never sits next to a line
  saying the candidate "was checked against the rest of its wave".
- `_left_out` (:908-915) now says "was checked" instead of "is checked". The docstring
  sentence is at :804-807.
- I chose this over the reviewer's first option (print after `_prepare_worktree`). With that
  option, a failure after the fetch (the candidate's own build, or a merge) would still have
  produced the contradiction.

The fetch retry from round 5 (`attempts=2`) is unchanged.

## Tests (`template/tests/test_flow_same_wave_accept_trial.py`)

New legs:
- `test_an_ignored_file_a_siblings_patch_adds_is_removed_after_each_build` (:1169) — the leg
  the sign-off asked for. Setup: `.gitignore` = `*.log`. Wave 0 is 10 (changes line 2 of
  shared.txt and adds ten.log), 11 (eleven.txt) and 12 (twelve.txt). Wave 1 is 20, which
  depends on 12. All three wave-0 bundles accept in name order, and nothing is planted.
  The leg asserts:
  - 10, 11, 12 and 20 are published. 11 and 12 have no row of this feature. No refusal and
    no "left out" line. `holds` is empty and rc is 0.
  - 10's commit was built twice in the one tree (`would_be` count 2), and both trials merged
    10. So the second build ran exactly where round 5 failed.
  - Neither 10's would-be commit nor its pushed branch contains ten.log. The check and
    publish skip the ignored file the same way.
  - After the run, the integration worktree still exists and holds no ten.log. An ignored
    build-cache file that 10's session planted there is still present with its content.
  - The leg sets `[driver].sweep_worktrees = "off"` (:1181). With the default `"clean"`, the
    run removes the integration worktree when it ends (flow.py:1054, `sweep.py`; default at
    base config.py:409). Then "no ten.log after the run" would pass only because the whole
    tree is gone. My first run of this leg showed that: the `wt/.git` guard failed. `"off"`
    is a real setting, and it is the one where a leftover would also carry into later runs.
- `test_only_a_check_that_completes_names_a_sibling_it_left_out` (:1289) — pins the optional
  change. 10 has no cut. 11's first check fails at the fetch: it is refused, and no "left
  out" line is printed. After a tick, the retry completes, prints the line once (after the
  refusal line), and accepts 11.

Changed legs:
- `_tree_fault_while_10_is_built` (:1029-1066): its injected "apply" fault now also wraps
  `integrate._git_stderr` (patched with `create=True`), because the apply step goes through
  that helper now.
- `test_a_failed_apply_after_a_siblings_check_passed_refuses` (:1087): the expected
  message now says `--check --cached`.
- `test_an_ignored_leftover_where_a_siblings_patch_adds_a_file_keeps_it_a_partner` (:1097):
  same scenario and the same fail-closed outcome. The planted leftover still refuses, and it
  is still there at the retry. It now also requires git's words naming `ten.log` on stderr,
  and requires that they are not in the row (:1149-1153).

## Evidence (each run through the project's runner, wrapped in `timeout`)

**C4** (`engine/scripts/run-verify.sh`, `PDCA_BUNDLE` and `PDCA_WORKTREE` set, run on the
final `patch.diff`): **PASS**.
- Green: `test_flow_same_wave_accept_trial` 36/36 OK; `test_flow_slice` 108 OK.
- Red (production hunks reverted): **34 failures, 0 errors**. The two legs that pass on both
  sides are (b) `test_a_shared_file_that_merges_cleanly_is_accepted` and (g)
  `test_the_last_wave_is_not_checked`, as in round 5: they cover behaviour that does not
  change. All four new or changed legs fail.
- After the run, the worktree matched `patch.diff` byte for byte again.

**Against the defect itself** (round 5's `integrate.py` put back, the current test file):
- New leg: FAIL. 12 is `AWAITING_SIGNOFF`, refused "could not complete" by the apply failure
  quoted above.
- Leftover leg: FAIL. The refusal has no "git said".
- Ordering leg: FAIL. Two "left out" lines instead of one (the first came from the check that
  then failed at its fetch).

**Mutations** (one at a time, the file restored afterwards):

| Mutant | Leg | Result |
|---|---|---|
| A: `_remove_added` runs a blanket `git clean -q -ffdx` (no paths) | new leg | FAIL: "the check removed an ignored file it did not write" |
| B: `_paths_added` also keeps paths that were already there | leftover leg | FAIL: the planted leftover was removed after the failed apply (`still_there` False) |

When I first ran mutant A, the leg ERRORed (`FileNotFoundError` reading the cache file). I
then added an `assertTrue(cache.is_file(), …)` before the read, and re-ran mutant A: it now
fails on that assertion.

**Offline driver suite** (`cd template && PYTHONPATH=src python3 -m unittest discover -s
tests`): 2982 OK, 2 skipped. Round 5 had 2980; the two new legs are the difference.

**T3** (`engine/scripts/run-suite.sh`, run on the final tree): root render/update-compat
suite 52 OK; offline driver suite 2982 OK, 2 skipped (`PDCA-EVIDENCE: root suite OK, driver
suite OK`).

**T2**: the docs are unchanged this round, so I did not re-run it.

The bundle test module alone takes about 17 s.

## Refuting my own test (forced)

**(a) Genuine red?** Yes. C4's red leg gives 34 failures on assertions with 0 errors. The
new leg also fails against round 5's code (the defect itself), and against mutant A. The
fail-closed leg fails against mutant B. The ordering leg fails against round 5's early print.

**(b) Production path?** Yes.
- Every run goes through `flow.flow_ids` and the real `_drive_wave` → `_apply_decision` →
  `_same_wave_refused` → `integrate.same_wave_clash` → `_would_be` → `_paths_added`,
  `_git_stderr`, `_remove_added`, on real git in the real integration worktree.
- The check itself is never stubbed.
- The stand-ins are: `gh` (answered), Do (the stub writes `patch.diff` from the same content
  the publish stub pushes), and the reused publish stub for 10. That stub stages with `git
  add --all`, as publish does.

**(c) Fixture includes the fault?** Yes.
- 10's patch really adds a file the base's `.gitignore` covers.
- 10 is really built twice in the same worktree (`would_be` count 2, and both trials merged
  it), so the second build runs where round 5 failed.
- With round 5's code, the same fixture refuses 12.
- The build-cache file is a real ignored file in the real worktree.

## Risks and limits a reviewer should know

- **Argument length.** `git clean` gets one argument per path the patch adds. A patch adding
  tens of thousands of files could pass the OS limit. The check would then raise and refuse
  (fail-closed, not fail-open), and the files would stay until the run's end-of-run sweep
  removes the worktree (default `"clean"`). I did not split the list into chunks.
- **Publish has the same kind of leftover in its own checkout.** `publish.publish` runs `git
  apply` then `git add --all` in the primary checkout (publish.py:298-320; base :300-322)
  with no cleanup step, so an ignored file a patch adds stays there. I did not test whether
  a later re-publish of that bundle then fails at its apply. It is out of scope here; the
  human may want an issue for it.
- **A leftover that is not the check's own still refuses.** This is fail-closed by design;
  someone has to remove the file. Stderr now names it.
- **Cost:** one extra `git apply --numstat` per would-be commit, and one `git clean` only when
  the patch adds files.
- Everything else from the round 4 and 5 notes still applies: the base can move between the
  accept and publish, the stale row after a partner's failed publish is the 0.62 follow-up,
  and the rebuild cost is O(n²).

## Files outside the patch

- `.cache/scratch-782/` inside the worktree. The target's `/.cache/` rule ignores it, so it
  is in no diff. It holds the scratch repos for the git checks above, the saved round-6
  `integrate.py` diff and copy I used for the red runs, a scratch index (I used it to check
  that `patch.diff` applies to `565b373`), and runner logs (`c4.log`, `t3.log`,
  `driver-suite.log`, `red-names.txt`, `all-names.txt`). I did not delete them; the harness
  reclaims the worktree.
- I made a temporary local commit of round 5 in the worktree to diff against. Before
  handing off, I reset HEAD back to `565b373` without touching the files. The worktree now
  holds the base plus `patch.diff`, with the new test file untracked.

## Commit readiness

- The target has no formatter config, no pre-commit config and no commit hooks. Its CI runs
  DCO, docs-check, render-check and a docs-immutability guard on `docs/design/`, which this
  patch does not touch.
- Every added line is at most 100 characters, and `git diff --check` is clean. Both touched
  files compile.
- The test imports modules only. Every symbol the fix adds is reached through `getattr` or
  `create=True`, so the red leg loads and fails on assertions.
- DCO sign-off comes from publish's `git commit -s`.

## For publish (unchanged)

The brief's `Supersedes:` asks for a comment on #782 quoting both narrowings: the C2
carve-out of the 2026-10-27 check-failure ruling, and the one-id split-parent narrowing.
That belongs in publish's tracker comment, not in this patch.

I needed no external dependency beyond the brief's (none), so Do raises no NEEDS-HUMAN item.
