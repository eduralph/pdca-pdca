# Adversarial review — issue 922 (merge-mode remark round publish), iteration 8

Verdict: I could not break the main path. The red→green proof holds, and each fix the
iteration-7 sign-off asked for has a test that fails when that fix is reverted. Three
smaller findings are below. One is a real crash and worktree leak on an unusual input.
One is a test gap. One is a design question about which human comments the hold can see.

## Evidence re-run

- I re-ran `template/tests/test_merge_remark_round_publish.py` against `$PDCA_TARGET`
  (Python 3.14, real git). All 16 tests pass. `gate-logs/T3-suite.log` shows the driver suite
  green (3078 tests, 2 skipped), and the brief's leg (j) suites are not edited by the diff.
- The C4 red leg (`gate-logs/C4-verify.log`) is coarse. On the folded base every test fails
  for one reason ("no open thread is a collaborator's"), so C4 alone does not show that the
  iteration-8 fixes are each tested. I checked that separately: I broke each fix in a copy of
  the patched tree, one at a time, and ran the matching test. Every one went red:
  - Host CI given the bundle's `patch.diff` instead of the snapshot (`publish.py:824`):
    `test_p` "patch.diff edited and put back" fails.
  - `wt = path` moved after the `worktree add` return-code check (`publish.py:840-847`):
    `test_o` "a post-checkout hook that fails" fails.
  - The new `overflow_remove` dropped from `worktree.for_publish` (`worktree.py:625-627`):
    `test_o` "…, host CI declared" fails.
  - The `_ARCHIVE` / `is_dir` check on `contribution` removed (`publish.py:684-685`): `test_h`
    `contribution ["."]` fails. (`[]` is still refused because the archive name is not a string.)
  - `open_round` returning `""` instead of `exhausted(cfg, d)` (`remark_round.py:530`), or the
    cap line removed from `flow._merge_prereqs`: `test_g` fails, in its later-run subtest and in
    its main body.
  - Change requests ignored (`merge.py:709-710`): `test_n` and `test_k` fail. Bot-type check
    removed (`remark_round._is_bot`): `test_b` and `test_k` fail. Snapshot comparison, tree
    check or parent check removed: each `test_m` subtest fails. Merge marker always written,
    or never written: `test_h` and the criterion fail. Open-PR URL not compared: `test_l` fails.
- The tests drive production code (`flow.flow_ids` → `publish.publish` → `_publish_round`)
  with real git and only `gh` stubbed. They do not reimplement anything. Criterion (4)'s
  snapshot (`_checkout_state`) compares HEAD, every local branch, the index, the status
  including ignored files, the stash, the worktree list and every file's bytes. It also checks
  which git commands ran against the operator's checkout.

## Findings

- NEEDS-HUMAN [impl] — A `patch.diff` that is not valid UTF-8 crashes the round publish when
  `[gates] host_ci` is declared, and it leaves a worktree registered beside the operator's
  checkout. The round path reads the snapshot as bytes (`publish.py:710`) and decodes it
  leniently for the gitlink check (`publish.py:735`). `git apply --cached` accepts such a
  patch, so steps 5 and 9 pass (`publish.py:813`). Step 10 then passes the snapshot to
  `worktree.for_publish`, which calls `patch.read_text(encoding="utf-8")` (`worktree.py:633`)
  after the worktree already exists. That raises `UnicodeDecodeError`, but only `WorktreeError`
  is caught there (`worktree.py:649`) and in `_host_ci_passes` (`publish.py:1411`). So the
  overflow tree is never removed, and the exception leaves `_publish_round`, whose `finally`
  only removes the commit worktree (not created yet) and the temp dir. I reproduced this by
  calling `for_publish(d, repo, sha, patch=<diff adding a line "caf\xe9">)` on a scratch repo:
  it raised `UnicodeDecodeError`, and `git worktree list` then showed
  `repo.pdca-wt-ovf-<pid>-0`. This breaks "the worktree is removed" and criterion (4)'s
  unchanged `git worktree list` for that input. Through the flow you get "its round publish
  raised (UnicodeDecodeError…)"; through `pdca publish` you get a traceback. The ordinary
  publish never gets here, because it decodes `patch.diff` strictly at `publish.py:190` before
  creating any tree. The round path is the first caller to hand `for_publish` bytes it has not
  decoded. Likelihood is low: it needs a non-UTF-8 source file in the delta, and Check has to
  let it through. Fix: read bytes in `for_publish` (or catch `ValueError` with the
  `WorktreeError` cleanup), and add one host-CI subtest with a Latin-1 line.
- NEEDS-HUMAN [impl] — No test checks the order the brief requires: the cap check (step 5)
  before the hold (step 6), and "a re-run at its cap makes no change-request read". In a copy,
  I added a `_human_remarks(...)` call (which makes the `latestOpinionatedReviews` query) just
  before `used = _rounds(old)` (`remark_round.py:536`). Both `test_merge_remark_round_publish`
  and `test_merge_remark_round_open` still passed (61 tests OK). `test_g`'s re-run cannot catch
  this, because the reopen archived `merge-remarks.json`, so `open_round` returns at
  `remark_round.py:530` before either check. The only test that reaches the cap check with a
  remarks file, `test_b_rounds_already_used_open_none_and_say_exhausted`
  (`test_merge_remark_round_open.py:776-811`), does not check the calls it made. The code is
  correct today (`:536` comes before `:540`). One assertion there, "no
  `latestOpinionatedReviews` call", would lock the order in.
- NEEDS-HUMAN [human] — The hold only sees inline review threads (first comment only,
  `merge.py:558`) and CHANGES_REQUESTED reviews (`merge.py:576`, `:710`). Two kinds of human
  writing are invisible to it: a person's top-level review submitted as COMMENTED with no
  inline thread (e.g. "please don't merge, the approach is wrong"), and an ordinary PR
  conversation comment. On a PR whose only threads are bot threads, a round therefore opens and
  pushes a commit even though a person has written on the PR. The brief chose
  `latestOpinionatedReviews` knowing it "skips comment-only reviews", and this child never
  merges, so the merge itself is still protected here. But the 2026-11-20 decision ("Comments
  from anyone else are not acted on. That PR is not merged") reads wider than "threads and
  change requests". #923's planned pre-merge check ("no unresolved thread") would miss these
  comments too. The human should decide at #923's Plan whether comment-only reviews and
  conversation comments by non-bots also hold the PR. This is the same kind of gap as the
  accepted "reply inside a bot thread" limit, but it is not written down anywhere.

## Refutation attempts that did not land

- A round accepted on a later `flow` run (deferred sign-off) is not pushed by that run.
  `test_g`'s subtest asserts this. The output tells the operator clearly what to do: two lines
  say "`pdca publish 50` pushes it", and the cap line comes after them. This matches the brief
  ("the ordinary publish loop still skips a live round").
- Re-running `pdca publish` after a successful push whose record write failed does not create
  a second commit. With no `pushed` entry it rebuilds the commit on `pinned_head`, and the
  plain push is rejected as a non-fast-forward because origin is already at the round commit.
- `pdca publish --no-pr` on a live round still pushes. That matches `--no-pr`'s own help
  ("push the branch but don't open the draft PR") and the docstring at `publish.py:157-159`.
- The flow's draft/T4 pre-pass cannot judge a round's texts: live rounds are added to
  `published` (`flow.py:3516-3520`) before `to_publish` is built.
- Linked-worktree ref sharing (hooks in the throwaway tree can write the operator's refs) is
  left out on purpose. The sign-off parked it as undecided and said not to change it in this
  rebuild.

<!-- pdca:leaf-complete -->
