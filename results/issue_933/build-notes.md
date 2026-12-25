# Build notes: issue 933, attempt 4

Line numbers are on the target branch at `12cf61c`, the worktree's base, unless a table says "now".
Then they are in the patched file. "The base" means that tree without the patch. "Attempt 3" is
`iteration-v3/`.

## For sign-off, first

1. **Your three changes are in.** Publish refuses instead of unstaging.
   `branch.<name>.vscode-merge-base` no longer counts as a change. The docs, comments and docstrings
   say so. Everything else is attempt 3's patch, moved to the new base.
2. **Please confirm one step past your wording.** You wrote "a new file that is staged but gone".
   Publish also refuses for a *changed* file that is staged and gone. That happens where a sparse
   checkout leaves the file out, and a hook planted there ran under attempt 3. The price: an operator
   who has staged a change to such a file must commit it or take it out before publishing. To undo
   this step, drop `or entry[0] in "MT" and entry[1] == " "` from `_only_staged_refusal`, and the
   tests `test_one_it_staged_where_a_sparse_checkout_leaves_the_operators_out` and
   `test_a_link_to_one_that_it_staged_there`.
3. **One way to hide a hook in the index is still open.** Docs 03 names it ("Not covered", item 4). A
   session stages another version of a hook you track, then puts the file back with its size and
   times. Git sees no difference then, so restoring the stash writes the staged version out. I
   reproduced it on the base and on this patch. The hook that ran was one git calls during that restore
   (`post-index-change`). An ordinary `pre-commit` was written out but did not run. Closing this takes
   15 more lines. I tried them in a scratch copy, and left them out because you said not to widen the
   scope. The sketch is at the end.
4. **The patch has 155,665 bytes; you accepted 142 KB.** Since attempt 3, tests grew by 9 KB, code by
   3 KB and docs by 2 KB. Check's size signal (128,000) will show again.
5. **Three tests of the target's own suites fail in this sandbox, on the base and on the patch
   alike.** They are named under "What ran". Run them once outside it.
6. **Publish has older defects that this patch does not touch.** Three of them put something on
   GitHub that is not the patch you accepted, or not where it belongs. They are listed below, each
   for an issue of its own.

## What changed since attempt 3

| Where now | What |
|---|---|
| `publish.py:1676` `_only_staged_refusal` (new) | Asks `git status` what is staged and the work tree whether each file is there. If one is not, it returns the refusal, which names it. |
| `publish.py:1650`, in `_check_repo` | Asks that on both publish paths, after the comparison. `pdca revert` passes no `cfg`, so for it nothing changes. |
| `publish.py:1714` `_stash_worktree` | No longer unstages anything. Kept: only an entry that this push made counts as a stash. |
| `publish.py:38` | The import has a line of its own. So the patch merges without a conflict with the open PR for issue 710 (tried with `git merge-tree`). |
| `checkout_baseline.py:82`, `:295` | `_VSCODE_KEY`, beside `_DRIVER_KEYS`. |
| `checkout_baseline.py:803`, `:817` | `listed` is split out of `_said`, so both refusals print and escape names in the same way. |
| `docs/03-plan.md` (residual 6), `docs/08-command-reference.md`, `docs/11-troubleshooting.md`, `06-runtime-view.md` | Both behaviours, the way out, an entry under the new message's own words, and the open limit. |

How publish decides:

- **It always asks, not only after a session.** The comparison never reads the index, since that would
  run a planted `core.fsmonitor`. So a session that only stages something leaves no record, and a
  later process could not know of it.
- **It asks after the comparison**, because `git status` runs `core.fsmonitor`. By then that is known
  to be the operator's own.
- **It looks at the work tree itself.** Attempt 3 asked only whether anything was at the path. So a
  planted hook still ran with an empty directory in its place, or below a symlinked directory. Both
  are "staged but gone" to git.
- **If `git status` fails, it refuses**, since it cannot tell.
- **The message says `git reset -- <file>`.** That works in each of these states. `git rm --cached` and
  `git restore --staged` fail for a file that is marked `skip-worktree`.

I did not run VS Code. The key's name is the one you gave. The test has a `post-checkout` hook write it,
because git runs that at the moment the editor would see the switch.

## All changes, by line on the base

Under `template/src/pdca_harness/` unless a path says otherwise.

| Where | What and why |
|---|---|
| `checkout_baseline.py` (new) | The reader, the comparison and the record. `publish.py` calls `before_session`, `after_session`, `refusal` and `listed`. |
| `publish.py:37` | Import. |
| `publish.py:61-68` | `_ensure_texts` puts `before_session` and `after_session` around the leaf, the second in a `finally`. If the record cannot be written, the leaf is not started. A dry run then goes on without texts. |
| `publish.py:204`, `:215`, `:276` | `dry_run` handed on. No T4 gate, and a placeholder title, for a dry run that has no texts. |
| `publish.py:361`, `:397-403` | `_check_repo` moves up, before `_fork_owner` runs `git remote get-url`. |
| `publish.py:429-430`, `:1516` | The branch is cut from `<commit>^0`, for the commit host CI tested and for a wave's tip. Given a bare id, `git checkout` prefers a branch of that name. |
| `publish.py:561`, `:593`, `:597` | The `Onto branch` path: the owner is looked up after `_check_repo`. |
| `publish.py:1588`, `:1594`, `:1600` | With `cfg`, `_check_repo` asks for both refusals. With `base`, it also refuses when that name means another ref as well. |
| `publish.py:1611-1618` | `_current_ref` gives a name that `checkout` can take for no other branch. New after it: `_only_staged_refusal`. |
| `publish.py:1624-1630` | `_stash_worktree` says something was stashed only if git made an entry. |
| `hold.py:35`, `:528` | `scheduled()`: the bundles this run drives and does not hold. |
| `targets.py:7`, `:42-49` | `_checkout_place`, split out of `_checkout_path`: the path before symlinks are followed. The record is named by it, so a checkout swapped for a link keeps its record. |
| `publisher_confine.py:40-41`, `:152` | The two comments that said nothing protects the checkout. |
| `template/.gitignore.jinja:45` | `.publish-baselines/`. |
| `template/tests/test_publish_planted_git.py` (new) | 91 tests. |
| `docs/03-plan.md:611-614` | Residual 6 rewritten: what counts, when, what to do, what is not covered. |
| `docs/08-command-reference.md:172`, `docs/09-configuration-reference.md:38`, `docs/11-troubleshooting.md:324` | The refusals, the new directory, two entries under the messages' own words. |
| `docs/design/architecture/06-runtime-view.md:66`, `08-crosscutting-concepts.md:217` | "One publish", and the publisher's row. |

No file goes into a bundle, so `state.EVIDENCE_OWNERS` is unchanged. Why the parts from attempt 3 are
as they are, and what was ruled out there, is in `iteration-v3/build-notes.md`.

## Rejected this round

- **Comparing what is staged with the file that is there.** It closes the hole in item 3 above. It
  costs 15 lines and four more git commands for each publish (sketch at the end). In the scratch copy
  the hole was closed and all 91 tests stayed green. Besides the scope, one thing speaks against it: it
  can refuse a staged file that is in order. I tried a file with a clean filter whose output differs
  each time, as some encryption filters do. The sketch refuses it; the base and this patch publish.
- **Refusing only for files in a hooks directory.** You asked for any such file. Without a record,
  publish also does not know which directories those are: it would have to read the whole checkout
  each time.

## The three questions

- **(a) Genuine red? Yes.** The project's C4 runner on the final outputs: 91 tests OK with the fix. With
  only the production hunks reverted, 71 fail and 6 end in an error, because they need something the
  fix adds. The 14 that pass either way guard what must keep working: (d), (e), the second half of
  (f), what is not read, `pdca revert`, VS Code's key, and "nothing else staged is a reason to
  refuse". Against attempt 3's code, 12 of the 13 new tests fail; the 13th is that last one. I also
  broke this round's code in 27 ways, one at a time. The tests caught 26. The one they miss only lists
  a file twice in a message.
- **(b) Production path? Yes.** Each case starts the driver as a process of its own, which calls
  `publish.publish`, `publish.draft_texts` or `revert.revert`. The driver starts the leaf itself, as a
  script in the publisher's place. One case runs the whole `pdca flow`. Four tests call a function
  directly, for what no run can show.
- **(c) Fixture includes the fault? Yes, measured.** 66 tests expect a refusal. On the base the planted
  code ran in 58 of them. The other eight plant nothing that could run on this host: they judge the
  message, a harmless key, an unreadable index, the operator's own staged file, or a link that git
  itself refuses since 2.45.1. On the patch the planted code ran in one of the 66, after the human had
  accepted it by deleting the record, as it should.

## What ran

| Check | Result |
|---|---|
| C4 (`run-verify.sh`) on the final outputs | PASS: red without the fix, green with it |
| Full suites (`run-suite.sh`), clean clone with the patch | driver suite 4298 tests, 1 failure, 1 error; root suite 62 tests, 1 failure |
| The same on the base | driver suite 4207 tests, 1 failure, 1 error; root suite 62 tests, 1 failure |
| `run-docs-check.sh` | lint clean, render and link audit clean |
| `run-prod-path.py` | the added test imports the production package |
| The new tests on Python 3.11 and 3.13 (3.14 above) | 91 OK on each |
| gitleaks on each file as committed; machine-local files | clean (8.21.2 here, the hook pins 8.30.1); none |

The failures are the same on both trees and come from this sandbox:

- `test_publisher_gh_finds_no_login_in_the_os_keyring_either`: Unix sockets are not allowed here.
- `test_real_installed_copy_nests`: the installed sandbox program is not trusted here.
- `test_render_then_slice`, the root suite's one failure. It runs the driver suite in a rendered
  instance, where the two above fail, and `test_no_pdca_toml_is_clean_error_not_traceback` as well.

**A flaky test, also on the base.** In one of four runs of the rendered instance,
`test_cli_reports_one_line_and_exits_2` failed too. `test_check_leaf_concurrency` leaves four pipes
open. Python warns about them on stderr whenever it next collects garbage, and that once was while the
other test was reading stderr. The base's log has the same warnings. This patch opens no such pipe.

No external dependency was missing.

## Refusals you may not expect

- A new file that is staged and then deleted, or a staged change to a file that a sparse checkout
  leaves out, stops every publish into that checkout until it is committed or taken out.
- With a relative `core.hooksPath`, so does a tool that adds or removes a worktree *inside* the checkout
  during a run, if that worktree has hooks there.
- A hook that writes into its own hooks directory while publish commits stops the run's next bundle.
- So does a bundle that joins the run later, for a checkout nothing named before.

Any other key an editor writes to the git configuration during a session or a run is still refused, as
you asked.

## Older defects, each for an issue of its own

I reproduced 1 to 4 on the base and on this patch.

1. **With `push.default = upstream`, publish pushes the fix straight onto the base branch** and reports
   success (`publish.py:360`). `checkout -B <branch> origin/main` (`:341`) makes `main` the upstream, so
   git pushes there. `main` moved on `origin`, and there was no `fix/…` branch.
2. **Publish goes on when its own `git stash push` fails** (`publish.py:1628`), and then commits what is
   staged into the PR.
   - A tracked file is marked `skip-worktree` or `assume-unchanged`, and its staged version differs
     from the work tree's. The staged version lands in the PR, exit code 0, and the checkout stays on
     the fix branch. A session can use this to add something to a PR that nobody reviewed.
   - In a checkout with no commit yet, a new staged file lands in the PR.
3. **`git add --all` (`publish.py:348`, `:572`) commits a repository that lies in the checkout, not
   ignored, into the PR** as a submodule link.
4. **Publish loses what you staged where the work tree has a later version** (`publish.py:1639`).
   `git stash pop` without `--index` brings back the work tree's version only.
5. **From reading only:** publish does not check that `patch.diff` is still the one you accepted once
   the publisher session has ended.

**The follow-up the brief names:** the driver's other git in a refused checkout (the fold, a later wave's
base, merge mode, `pdca revert`) can still read a planted setting. Docs 03 says so.

## Sketch: the 15 lines that would close item 3

For `_only_staged_refusal`. It asks git again for the staged files that git takes to be unchanged, with
an index that has no file times in it.

```diff
-    only = [entry[3:] for entry in os.fsdecode(r.stdout).split("\0")[:-1]
-            if (entry[0] == "A" or entry[0] in "MT" and entry[1] == " ") and not there(entry[3:])]
+    entries = [entry for entry in os.fsdecode(r.stdout).split("\0")[:-1] if entry[0] in "AMT"]
+    only = [entry[3:] for entry in entries
+            if (entry[0] == "A" or entry[1] == " ") and not there(entry[3:])]
+    same = {entry[3:] for entry in entries if entry[1] == " "}.difference(only)
+    if same:
+        def ask(*args: str, given: str = "", **env: str) -> str:
+            return subprocess.run(["git", "-C", str(repo), *args], input=given, text=True,
+                                  errors="surrogateescape", capture_output=True,
+                                  env={**os.environ, **env}).stdout
+        listed = ask("ls-files", "-s", "-z").split("\0")[:-1]
+        with tempfile.TemporaryDirectory() as tmp:
+            index = {"GIT_INDEX_FILE": os.path.join(tmp, "index")}
+            ask("update-index", "-z", "--index-info", **index, given="".join(
+                f"{line}\0" for line in listed if line.partition("\t")[2] in same))
+            ask("update-index", "-q", "--refresh", **index)
+            only += ask("diff-files", "--name-only", "-z", **index).split("\0")[:-1]
```

It would also turn the first case of defect 2 into a refusal. It does not see a changed executable bit
where `core.fileMode` is false.

Scratch files are in `build/do-933/` in the worktree (git-ignored). My probe scripts also left two small
directories, `pdca-933-flag-*` and `pdca-933-way-*`, directly under the sandbox's temporary directory.
