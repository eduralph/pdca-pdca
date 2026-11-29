# Build notes: issue 806 / merge-mode-own-repo-only (attempt 2)

Target: eduralph/pdca-harness @ main, base `565b373`. Line numbers are in the patched tree unless
marked "base".

## What this attempt did about the carry-forward

v1 was sent back on T3: real `gh` was installed, but no real PR had ever been queried. So I
queried real PRs, through the production merge path, reads only.

**It found a real defect in v1.** Real `gh` errors span several lines: a bad token prints two, and
a `gh` without the field prints a list of every field. v1 copied `_pr_head`'s `.strip()[:200]`, so
its refusal would have broken across a dozen lines, with the STOP ending far from the bundle and PR
names. Criterion (a) asks for one stderr line. No stub showed this because every stub error was one
line. It is fixed at `merge.py:375` and pinned using the real error text.

**What is still your call:** T3 asked you to accept stub-only coverage or require host evidence. The
evidence below now exists, but the shipped tests are still all stubbed, as the brief specifies. The
reviewer does not see this file, so it may raise T3 again. Its view of the host is limited to the
`HOST_*` constants and the re-check commands beside them in `test_merge.py:744-761`.

## Real-host evidence

`gh` 2.103.3, logged in as eduralph, on 2026-11-02, against base `565b373` + this patch. I drove the
real `merge.merge_wave` and `_merge_one`. Only `gh pr view` reads reached the host. Every other
command (`edit`, `ready`, `checks`, `update-branch`, `merge`, all `git`) was recorded and answered by
a stub, so nothing was written to any PR. The script checked that only `view` calls were sent.

| Case | Real answer | rc | Writes it tried |
|---|---|---|---|
| Fork PR, eduralph/pdca-harness#857 | `{"isCrossRepository":true}` | 1 | none |
| Own-repo PR, eduralph/pdca-harness#888 | `{"isCrossRepository":false}` | 0 | `ready`, `merge` (intercepted) |
| OPEN fork PR, cli/cli#14783 | `true` | 1 | none |
| OPEN own-repo PR, cli/cli#14907 | `false` | 0 | `ready`, `merge` (intercepted) |
| Fork PR #857, pre-wave walk | `true` | 1 | none |
| No such PR (#999999) | exit 1, GraphQL error | 1 | none |
| Bad token (`GH_TOKEN`) | exit 1, HTTP 401, two lines | 1 | none |
| Network down (proxy on a closed port) | exit 1, connection refused | 1 | none |
| Field `gh` does not know | exit 1, field list | 1 | none |
| Bad token, pre-wave walk | exit 1, HTTP 401 | 1 | none |

Exact lines it printed, for the three shapes:

```
!!! merge: issue_X (https://github.com/eduralph/pdca-harness/pull/857) was NOT merged — its head is on a fork, and merge mode readies and merges only PRs whose head is in the base repository. STOP: later waves are NOT run, and the PR is left draft or ready, as it was. Merge the PR by hand, or run this batch in the default [driver] wave_mode = "stack", then re-run (the run resumes idempotently).

!!! merge: issue_X (https://github.com/eduralph/pdca-harness/pull/857) was NOT merged — its head is on a fork, and merge mode readies and merges only PRs whose head is in the base repository. issue_D is held; the PR is left draft or ready, as it was; merge the PR by hand, then re-run.

!!! merge: issue_X (https://github.com/eduralph/pdca-harness/pull/888) was NOT merged — whether its head is in the base repository could not be read (`gh pr view`: HTTP 401: Bad credentials (https://api.github.com/graphql) Try authenticating with: gh auth login -h github.com), and merge mode readies and merges only PRs whose head is in the base repository. STOP: later waves are NOT run, and the PR is left draft or ready, as it was. Fix what stopped the read, then re-run (the run resumes idempotently).
```

To check the two answers yourself (read-only, about ten seconds):

```
gh pr view https://github.com/eduralph/pdca-harness/pull/857 --json isCrossRepository   # expect true
gh pr view https://github.com/eduralph/pdca-harness/pull/888 --json isCrossRepository   # expect false
```

Limits of this evidence:

- **No real write was run.** I was told not to mark any PR ready, so the ready, rollup and merge steps
  after a `false` answer were intercepted. Those steps are not changed by this patch.
- **The two target-repo PRs are already merged**, and that repo has no open PRs. For those two I
  stubbed `merged.is_merged`, or it would have returned before the read. The cli/cli pair are open
  and went through the real `is_merged`.
- **"A `gh` without the field" is simulated.** I have no old `gh`, so the script swapped the field name
  on its way to real `gh` (`isCrossRepositoryX`). The error is real; the name in it differs.
- **Only `gh` 2.103.3 on github.com.** GitHub Enterprise and other `gh` versions were not run. If one
  of them lacks the field or errors, the refusal is the fail-closed one above.
- The script was one-off and is not shipped (see "Ruled out").

## The change

- `template/src/pdca_harness/merge.py:355-377`: new `_own_repo(pr_url) -> (own, why)`. One
  `gh pr view <url> --json isCrossRepository`, parsed as `_pr_head` does (`merge.py:336`). `own` is
  `True` only on the JSON boolean `false` (`cross is False`, so `0`, `null` and `"false"` refuse),
  `False` on `true`, and `None` when the answer cannot be used. That three-way return follows
  `_base_read`, whose `behind is None` means "could not read". The brief said "(ok, why) or similar".
- `merge.py:375`: the error is joined onto one line, which `_pr_head` (`merge.py:351`) does not do.
- `merge.py:877-896`: the call and refusal in `_merge_one`. It sits after the `expected_checks_error`
  refusal (base `:837-843`) and before `_target_base` (base `:849`, now `:902`). `if not own` treats
  `False` and `None` the same, so a failed read cannot fall through. It uses `_next(held, ...)`,
  returns 1, and has nothing to undo.
- The marker block (`merge.py:858`) did not move, so criterion (d) holds with no marker code changed.
- `merge.py:121-127`: module docstring paragraph, as the file does for each merge rule.
- `merge.py:754`: `_target_base` docstring now says "before this asks the host anything", since the
  probe now comes first.
- `docs/07-crosscutting.md:967-970`: the sentence on the check.
- `docs/10-upgrading-an-instance.md:98-100`: the upgrade note. This doc has no list of per-release
  notes, so it follows the paragraph on releases.

## Other v1 review findings, and what I did

Done:

- **Exit code not pinned.** The advisory showed `if r.returncode == 0` could be deleted with every
  test green. `test_failed_own_repo_read_is_not_believed_whatever_it_printed` now covers it.
- **Misleading way out.** v1 told a fork PR to "fix what stopped the read" and told a failed read to
  "merge it by hand". Each now gets its own ending (`merge.py:887-890`). I also made the failed-read
  tests stub only the probe, so the base read stays healthy and the red fails on behaviour.
- **Stale comments.** `test_merge_retarget.py:14-16` and `:232-235`.
- **Module docstring.** Added, as above.

Left alone, on purpose:

- **Duplicated parse in `_own_repo` and `_pr_head`.** The brief asks for the mirroring and puts
  `_pr_head` out of scope.
- **Hold reason at `flow.py:1788-1790`.** See "Follow-ups".

## Tests

`template/tests/test_merge.py`:

- `:764` `_refused`: a helper asserting the exact call log (the one read and nothing after it), rc 1,
  and ONE stderr line naming the bundle, the PR and the rule, and saying STOP. v1 checked these across
  all of stderr, which is how the multi-line problem got past it.
- `:97` `_gh` gains `own_repo=`, answering only the probe.
- `:748-761` `HOST_*`: real `gh` answers and errors. `HOST_NO_FIELD` has the field name swapped in and
  the list cut short, and its comment says so. The others are as captured.
- `:780` refused before ready. `:789` refused with another base, no retarget. `:793` the host's real
  fork answer. `:797` three real errors, quoted on one line, and not sent to a by-hand merge. `:820`
  exit 1 with `false` on stdout. `:824` seven unusable answers. `:839` own-repo merges, on the real
  `false`, with one read before the base read. `:848` marker kept, second attempt refused, record
  otherwise unchanged, no `base` written. `:877` malformed setting refused before the read.
- `:1296` and `:1308`: the `_Host` pair from "Dropped topology".

`template/tests/test_merge_resume_stranded_prereq.py`:

- `:1099` a fork PR in the walk: held wording, and **the named way out is followed**: merged by hand,
  the dependent goes on.
- `:1118` an unusable answer in the walk: its own wording, no by-hand advice, and once the read works
  the PR merges unattended and the dependent goes on.

Stubs taught the answer: `test_merge.py:91` and `:970`, `test_merge_retarget.py:107`,
`test_merge_third_remote.py:141`, `test_merge_review_remarks.py:167`, `test_merge_onto_branch.py:53`,
`test_merge_resume_stranded_prereq.py:190`. The brief also lists `test_merge_group.py` and three
`test_flow_*` files. They needed no edit: I logged every call to the read across the whole driver
suite, and no test in those files reaches it.

Already pinned, unchanged: dry-run (`test_dry_run_shells_nothing`), already merged
(`test_already_merged_skipped`), `"stacked"` record (`test_merge_onto_branch.py`).

## Departures from the brief, for sign-off

1. **Criterion (c) names three pinned call logs. Four more assertions needed the same change,** as in
   v1. Each pins call order or "no `gh` call", and the probe is one more call. No other expectation
   moved. The retarget pair follows directly from the brief's own case "`_target_base` refusal ...
   now AFTER a `false` probe".
   - `test_merge.py:213` `test_readies_before_merging`: indexes shifted by one.
   - `test_merge_onto_branch.py:162` `test_new_pr_and_modeless_records_still_merge`: same.
   - `test_merge_retarget.py:236` batch-produced target: expected `[]`, now `[probe]`.
   - `test_merge_retarget.py:296` no target base: same.
2. **One rename the brief did not ask for:** `test_batch_produced_target_is_refused_before_any_gh_call`
   became `..._any_gh_write`, because the old name stopped being true.
3. **`_Host` answers the probe in its own branch** (`test_merge.py:970`), not by adding the key to its
   fixed `view` object as the brief words it. That object's path runs `_land_update` and logs to
   `views`, so sharing it would make the probe count against `lag` and move the tests that count reads.
4. **New this attempt: the stop on a fork PR also names stack mode** ("or run this batch in the
   default [driver] wave_mode = "stack""). The brief only asks for the STOP ending. I added it because
   the operator the issue names, a fork contributor, may hold no merge rights, so "merge by hand" alone
   gives them no way out. The wording follows the `"stacked"` refusal at `merge.py:831`. It is at the
   wave boundary only: in the walk, I did not confirm stack mode would release an out-of-batch
   prerequisite, so that text says only what the brief asks and the walk test proves.
5. **New this attempt: `_own_repo` is not a strict mirror of `_pr_head`.** It has the three-way return
   and the one-line error, for the reasons above.

## Refuting the test

- **(a) Genuine red? Yes.** `run-verify.sh` on the final patch: with production reverted, `test_merge`
  21 failures, `test_merge_onto_branch` 2, `test_merge_retarget` 6, `test_merge_resume_stranded_prereq`
  2. No errors and no load failures. I read the messages this time, which v1 did not. The brief's repro
  on reverted production gives these `gh pr` calls (my listing leaves out the `gh pr checks` reads):
  - Same base, rc 0: `view headRefOid,baseRefName`, `gh pr ready`, `view`, `view`, `gh pr merge`.
  - Another base: `view`, `gh pr edit --base main`, `view`.
  - With the fix, both cases: `gh pr view --json isCrossRepository`, then rc 1 and nothing else.
- **(b) Production path? Yes.** Every test goes through the real `merge_wave` or the real flow walk, with
  only `subprocess.run` stubbed. The helper is never patched. The real-host run above drove the same
  code with real answers.
- **(c) Fixture includes the fault? Yes.** The stubs answer `true` with otherwise healthy data, so the
  new check is the only thing that can stop the merge, and the answers are captured from a real fork PR.
  The real-host run included real fork PRs, open and merged.

I also broke each check on purpose, one at a time, and ran the tests. All nine were caught: exit code
ignored; falsy counts as own-repo; anything but `true` counts as own-repo; error quoted over several
lines (v1's form); ways out swapped; held text loses the way out; read moved after `_target_base`; read
moved above the marker; read moved above the dry-run and merged skips.

Across the whole driver suite, only the 10 new #806 tests ever get a refusal from the read, so no
existing test passes for the wrong reason.

## Results

All on the final tree, through the project's wrappers:

- C4 `engine/scripts/run-verify.sh`: `C4 PASS — red without the fix, green with it`.
- T2 `run-docs-check.sh` and host CI parity `run-host-ci.sh`: clean.
- T3 `run-suite.sh`: root suite 52 OK, driver suite 2958 OK (2 skipped). v1 was 2955.
- C5 and T4 not run by me: C5 has no new test file to look at, and T4 is deferred to publish.
- Formatter and hooks: none to run. No `.pre-commit-config.yaml`, no `core.hooksPath`, no active hook
  in the git hooks directory, and no formatter or linter named in `.github/`, `CONTRIBUTING.md`,
  `template/Makefile` or `template/pyproject.toml.jinja`. `git diff --check` is clean, no added line
  is over 97 columns, and the patch applies to a clean index of `565b373`.
- `docs-immutability.yml` only guards `docs/design/...`, so these doc edits are not affected.

## Ruled out

- **Shipping a live-host test, skipped by default.** About 40 lines: a 15-line router, a 20-line runner,
  an env-var gate, plus PR URLs that can go stale, and two more skips in every run. The brief says `gh`
  is "stubbed in every test" and "No live host", and nothing would run it. The `HOST_*` constants pin
  the answers instead, with commands to re-check them. If you want the live test, it is a small add.
- **An `OSError` guard in `_own_repo`.** About 3 lines and a test. With no `gh`, the real run raises
  `FileNotFoundError` at `merged.py:72` (`is_merged`), before the probe and before any write. So the
  guard only matters if `gh` vanishes between those two calls, and even then the exception stops the run
  before any write, as `_pr_head` does today.
- **Reading `contribution_model` from config.** Out of scope in the brief, and config can be wrong.
- **Probing after `_target_base`.** It can run `gh pr edit` on a fork PR. The mutation above shows this
  goes red.
- **Patching the helper in stubs.** It bypasses the parse the tests exist to check, and breaks the red
  leg with an `AttributeError`.

## Deferred findings (yours, not build work)

`deferred-findings.json` holds six. I acted on none as new work. So you can clear them quickly:

| Finding | Where it stands |
|---|---|
| T5: dropping fork-PR merge support, and the prior-art search | **Needs you.** Dropped as the brief decided: `test_merge.py:1296`, `docs/10-upgrading-an-instance.md:98`. |
| "Left as found" is false if the probe follows `_target_base` | Handled: probe comes first. `test_merge.py:789`. |
| Exact call logs would break | Handled: see departure 1. |
| The fork-checkout test | Split as the brief decided: `test_merge.py:1296`, `:1308`. **The brief leaves the final call to you.** |
| The issue's helper instruction | Helper written and stubs still answer, as the brief's "Departure" says. |
| Marker on a refused fork PR | Kept, and pinned: `test_merge.py:848`. |

## Follow-ups (not in this patch)

- **`_pr_head` has the same multi-line problem** (`merge.py:351`), and it can show: a token that expires
  after the probe would hit it. A one-line change, out of scope here per the brief.
- **`flow.py:1788-1790`** gives a dependent the general reason "its PR did not pass the merge gates ...
  resolve that". That is true but vague for a fork PR, though it points at the `merge:` line that has
  the right way out. Saying more needs either a second read, which breaks "one read per attempt", or a
  different return type from `_merge_one` for its callers (`merge.py:180`, `flow.py:1779`).
- **Backport to `release/0.59`:** a separate publish, per the brief.

## Process

- I read `iteration-v1/` (patch, notes, reviews) and `deferred-findings.json` because the carry-forward
  points at that attempt. I re-applied v1's patch and worked from there. I also opened `flow.py`, the
  gate scripts and two CI workflows to check specific claims.
- Scratch files are all in the worktree's git-ignored `.cache/`: gate logs, the real-host log
  (`real-host.log`), a temporary index and a few temp directories. They are not in `patch.diff`, and
  v1's stray-file slips did not recur.
- Real-host reads went to two repos. cli/cli is someone else's public repo, and I only read it, because
  the target repo has no open PRs.
