# Build notes: issue 933, attempt 3

Line numbers are on the worktree's base, `497ee4c`. The brief's were read at `3047b92` and have
moved. "Base" below means that tree without the patch.

## For sign-off, first

1. **The patch is 141,825 bytes, over this instance's size signal of 128,000.** Check will therefore
   recommend `iterate-plan`. Attempt 2 had 122,470. The growth is one kind of plant I found late: a
   hook that is not in the work tree when the driver compares, but that publish's own git then writes
   there. It ran on the base, and the brief's invariant covers it, so I did not leave it out. "A
   natural split" below says where to cut if you want two PRs.
2. **Three tests of the target's own suites fail in this sandbox, on the base and on the patch
   alike.** Run them once outside it. They are named under "What ran".
3. **I found older defects in publish that this patch does not fix.** The first is serious: with
   `push.default = upstream`, publish pushes the fix straight onto the base branch and reports
   success. They are listed at the end, and each needs an issue.
4. **One check I could not make.** I wanted to trace which files git opens during a publish, to
   confirm the list of what counts. The rules of this session blocked the tracing tools, so I dropped
   it. That the list is complete rests on git's documentation and the experiments below.

## What it does

Before the first publisher session of a run, the driver reads the git configuration and hooks of
every checkout the session can reach, and puts the reading on record. It reads them again when each
session ends, and once more in publish, right after the "checkout exists" test. If anything differs
or cannot be read, publish refuses that checkout before any other git command there. Later processes
refuse too, until the change is undone or the human deletes the record.

I ran the real `pdca publish` in a freshly rendered instance, with its own `pdca.toml` and shipped T4
gate. A leaf planted `core.fsmonitor` during a `--dry-run`. The dry run printed its plan and exited
0. The next process refused, naming the file, the key and the record. A second bundle, whose own
session changed nothing, was refused too. After the undo both published and no record was left.
Nothing planted ran.

## Changes

| Where (base) | What and why |
|---|---|
| `template/src/pdca_harness/checkout_baseline.py` (new) | The reader, the comparison and the record. Others call `before_session`, `after_session` and `refusal`. |
| `template/src/pdca_harness/publish.py:34` | Import. |
| `publish.py:61-71` | `_ensure_texts` puts `before_session` / `after_session` around the leaf, the second in a `finally`. If the record cannot be written, the leaf is not started. A dry run then goes on without texts. |
| `publish.py:204`, `:216`, `:276` | `dry_run` handed on; no T4 gate and a placeholder title for a dry run that has no texts. |
| `publish.py:361`, `:397-403` | `_check_repo` moves up, before `_fork_owner` runs `git remote get-url` (`:365`). |
| `publish.py:429-430`, `:1517` | The branch is cut from `<commit>^0`, for the commit host CI tested and now for a wave's tip too. Given a bare id, `git checkout` prefers a branch of that name. |
| `publish.py:561`, `:593`, `:597` | The `Onto branch` path: the owner is looked up after `_check_repo`. The dry run there never printed it, so its plan is unchanged. |
| `publish.py:1588`, `:1594`, `:1599` | With `cfg`, `_check_repo` asks `refusal` right after its "exists" test. With `base`, it also refuses when that name means another ref as well. `pdca revert` (`revert.py:126`) passes neither: out of scope, named in docs 03. |
| `publish.py:1610-1618` | `_current_ref` gives a name that `checkout` can take for no other branch. |
| `publish.py:1621-1630` | `_stash_worktree` unstages new files that are gone from the work tree, and says something was stashed only if git made an entry. |
| `template/src/pdca_harness/hold.py:35`, `:540` | `scheduled()`: the bundles this run drives and does not hold. |
| `template/src/pdca_harness/targets.py:7`, `:41-49` | `_checkout_place` split out of `_checkout_path`: the path before symlinks are followed. The record is named by it, so a checkout swapped for a link keeps its record. |
| `template/src/pdca_harness/publisher_confine.py:40-41`, `:152` | The two comments that said nothing protects the checkout. |
| `template/.gitignore.jinja:45` | `.publish-baselines/`. A test checks that no commit can carry a record. |
| `template/tests/test_publish_planted_git.py` (new) | 78 tests. |
| `docs/03-plan.md:611-614` | Residual 6 rewritten: what counts, when, what to do, and what is not covered (the brief's five, the driver's other git, and more). |
| `docs/08-command-reference.md:172`, `docs/09-configuration-reference.md:38`, `docs/11-troubleshooting.md:324` | The refusal, the new directory, and an entry under the message's own words. |
| `docs/design/architecture/06-runtime-view.md:66`, `08-crosscutting-concepts.md:219` | "One publish" and the publisher's row. |

No file goes into a bundle, so `state.EVIDENCE_OWNERS` is unchanged. `pdca revert` uses
`_current_ref` and `_stash_worktree` too and gains the same two fixes.

## Round 2's findings

| Finding | Now | Test |
|---|---|---|
| A change in who can run a hook was missed | The driver asks what git asks: can this user run it (`os.access`), whatever the mode bits say | `test_the_executable_bit_alone` |
| A change deep in a hooks directory was missed | Everything below it is read. Two exceptions, both in docs 03: a hooks path that holds the checkout, and a git directory | `test_what_a_hook_reads_below_a_hooks_path_that_is_the_work_tree` and others |
| An incomplete record cleared the guard | A digest covers the whole record, and the verdict is plain equality of two readings | `test_a_record_that_is_not_whole_refuses` |
| A dry run lost its plan when no record could be written | It prints the plan and exits 0. The leaf is not started, and a real publish still refuses | `test_a_file_where_the_records_belong` |
| Every old bundle's checkout was read | Only those of the run's scheduled bundles, the listed ones, and this bundle's own | `test_the_checkout_of_a_bundle_the_run_does_not_drive_is_not_read`, `test_nor_is_that_of_a_bundle_the_run_holds` |

Round 1's findings stay fixed: the order of entries counts, each run has its own entry in the record,
no record means no session, a dry run compares nothing, a deleted record is put back, a refusal always
leaves the record it names, and an include is read whether or not its condition holds.

## Hooks that only publish's own git writes out

This needs a hooks directory in the work tree, such as `core.hooksPath = .githooks`. A session can
leave a hook where the work tree doesn't show it, and publish's own `checkout`, `stash` or `commit`
then puts it there and runs it. In each case below the planted hook ran on the base, and it does not
on the patch.

| Where the session leaves the hook | What the patch does |
|---|---|
| In HEAD, deleted from the work tree | What HEAD has at each hooks or configuration path counts |
| Staged as a new file, deleted from the work tree | Unstaged before the stash, with a line on stderr |
| In an older stash entry | Publish restores only an entry it made itself |
| In a tag or branch named like the base (`origin/main`) | Refused: git cannot tell which one is meant |
| In a branch named by a commit's id | Publish uses `<id>^0`, which no branch can shadow |
| In an object that `git replace` puts in place of the base's | Replacements count |
| Behind `info/sparse-checkout`, an autostash, a link in the git directory, or a second name (hard link) of a file there | Each of these counts |

The tests are the class `NotInTheWorkTree` and `test_what_git_reads_in_place_of_a_tracked_hook`.

**A natural split.** That class, `_committed`, the notes on links and second names in `_links` and
`_met`, the `base` check in `_check_repo`, and the changes to `_pin_checkout`, `_current_ref` and
`_stash_worktree` could be a PR of their own: about 16 KB, which brings the rest just under the
signal. Docs 03 would then have to name the gap until the second PR lands.

## Mistakes in my own drafts, now closed

1. **The comparison itself ran a plant.** An early rule asked git about the index, and git runs
   `core.fsmonitor` for that. No question goes to the index any more. I planted 47 command keys and
   24 hooks at once in eight shapes of checkout, and the comparison ran none of them.
2. **A worktree of the checkout that lies inside it was always let through.** With a relative
   `core.hooksPath` and `submodule.recurse`, publish's own `git push` ran a hook only that worktree
   had (`test_a_worktree_of_the_checkout_with_hooks_of_its_own`).
3. **Three refusals of a checkout nobody had touched**: one copied with hard links, one whose lane has
   a submodule, and one where the operator's base is a symref to another remote branch.
4. **A message printed a path that a new `core.hooksPath` names**, so a value
   (`test_a_value_that_leads_to_one_is_not_printed`).

## Rejected

- **`-c core.hooksPath=/dev/null` and the like**: ruled out by the brief.
- **Guarding in `leaves.run_publish`**, as attempt 2 did. `_ensure_texts` is its only production
  caller. The guard there cost 3,951 bytes in `leaves.py` and 700 in another test file; here it is a
  dozen lines in `_ensure_texts`, and `leaves.py` stays free for issues 710 and 981.
- **`<commit>^0` in the plan as printed**: two existing dry-run tests pin that text, so it is put in
  when publish runs.
- **A hooks path that holds the checkout** (`core.hooksPath = ..`): reading all of it would take in what
  publish itself writes there, and always refusing it would break (d). So only the programs directly in
  it count.
- **Counting ignore rules**, to see that a session switches off an operator's own untracked hooks
  directory: tools write `.gitignore` files of their own at any time (pytest's cache has one), so this
  would refuse checkouts nobody planted in. It is a named limit, and the base does the same.
- **Finding where a submodule that only the base has will be**: publish learns the path from its own
  fetch. The way round it is to look for each submodule's relative hooks path in every directory of
  the work tree: about nine lines, and any directory of that name would then count. A named limit too.

## The three questions

- **(a) Genuine red? Yes.** The project's C4 runner, on the final outputs: with the fix 78 tests OK;
  with only the production hunks reverted 61 failures and 6 errors. The 11 that pass either way guard
  what must keep working: (d), (e), the second half of (f), and "this is not read" cases. The 6 errors
  are tests that need a function or a record file the fix adds. I also broke the fix in 94 ways, one
  rule at a time: the tests caught all 94.
- **(b) Production path? Yes.** Each case starts the driver as a process of its own, which calls
  `publish.publish` / `publish.draft_texts`. The driver starts the leaf itself, as a script in the
  publisher's place. One case runs the whole `pdca flow`. Three tests call the reader directly, for
  what no run can show (a hanging git, an unreadable hook, another user's directory).
- **(c) Fixture includes the fault? Yes.** 39 cases plant something and expect a refusal. On the base
  35 of them ran the planted code; on the patch none did. The other four: three only judge how the
  message is printed, and in `test_a_link_in_a_submodules_place` git itself refuses the link since
  2.45.1, so on this host the base neither runs nor pushes. That one shows only that the driver names
  the change.

## What ran

| Check | Result |
|---|---|
| C4 (`run-verify.sh`) on the final outputs | PASS, red without the fix and green with it |
| Full suites (`run-suite.sh`) on a clean copy with the patch | driver suite 4353 tests, 1 failure, 1 error; root suite 57 tests, 1 failure |
| The same runner on the base | driver suite 4275 tests, 1 failure, 1 error; root suite 57 tests, 1 failure |
| `run-docs-check.sh` | lint clean, render and link audit clean |
| `run-prod-path.py` | the added test imports the production package |
| gitleaks on each touched file; no machine-local file | clean (8.21.2 here, the hook pins 8.30.1) |

The failures are the same on both trees and come from this sandbox:

- `test_publisher_gh_finds_no_login_in_the_os_keyring_either`: Unix sockets are not allowed here.
- `test_real_installed_copy_nests`: the installed sandbox program is not trusted here.
- `test_render_then_slice`, the root suite's one failure: it runs the driver suite in a rendered
  instance, where the two above fail and `test_no_pdca_toml_is_clean_error_not_traceback` as well.

Publishing two bundles in a row works in 13 shapes of checkout: with submodules, sparse, detached,
dirty, with git's automatic maintenance and its own fsmonitor daemon on, and so forth. One reading of
this worktree, with 64 repositories inside, takes 0.3 s. No external dependency was missing.

## Limits

Docs 03 lists what an operator should know. Two more details:

- A git-ignored hook that waits where only the base has a submodule still runs, if that submodule has a
  relative hooks path and `submodule.recurse` is on. I reproduced it: the patch does not refuse this.
- A symlink to a checkout, configured as a checkout of its own, has its own record. Each one refuses,
  and each is accepted on its own.

**Refusals you may not expect:**

- An editor that writes a key such as `branch.<name>.vscode-merge-base` during a run.
- With a relative `core.hooksPath`, a tool that adds or removes a worktree *inside* the checkout during
  a run, if that worktree has hooks there.
- A hook that writes into its own hooks directory while publish commits. That stops the run's next
  bundle.
- A bundle that joins the run later, for a checkout nothing named before.

## Older defects, each for an issue of its own

1. **With `push.default = upstream`, publish pushes the fix straight onto the base branch** and reports
   success (`publish.py:360`). `checkout -B <branch> origin/main` (`:341`) makes `main` the upstream, so
   git pushes there. I reproduced it on the base: `main` moved on `origin`, there was no `fix/…` branch,
   and the exit code was 0.
2. **`git add --all` (`publish.py:348`, `:572`) commits a repository or worktree that lies in the
   checkout, not ignored, into the PR** as a submodule link. The comment above it says "nothing stray".
   I reproduced this one too.
3. **From reading only, not reproduced:** publish does not check that `patch.diff` is still the one you
   accepted once the publisher session has ended, and it goes on when its own `git stash push` fails.

**Fixed on the way**, since the same lines were at fault: publish took an operator's older stash entry
when only a submodule was dirty, and it left the operator on a detached HEAD when a tag had their
branch's name.

**The follow-up the brief names:** the driver's other git in a refused checkout (the fold, a later wave's
base, merge mode, `pdca revert`) can still read a planted setting. Docs 03 says so.

Scratch: `build/do-933/` in the worktree (git-ignored), and one small directory `modes.*` directly under
the sandbox's temporary directory.
