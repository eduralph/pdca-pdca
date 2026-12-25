# Build notes: issue 933, attempt 2

Line numbers are on the worktree's base, `497ee4c` (main with issue 710 folded in). The brief's
were read at `3047b92` and have moved.

## What it does now

Before the first publisher session of a run, the driver reads the git configuration and hooks of
every checkout that session can reach, and puts the reading on record. It reads them again when
each session ends, and once more in publish, right after the "checkout exists" test. If anything
differs, or cannot be read, publish refuses that checkout before any other git command there.
Later processes refuse too, until the change is undone or the human deletes the record.

I also ran the real `pdca publish` in a rendered instance, with its shipped T4 gate. A planted
`core.fsmonitor` was refused in the same run and in later processes, and it held back a second
bundle whose own session changed nothing. After the undo both bundles published.

## Changes

| Where (base) | What and why |
|---|---|
| `template/src/pdca_harness/checkout_baseline.py` (new) | The reader, the comparison and the record. Others call three functions: `before_session`, `after_session`, `refusal`. |
| `template/src/pdca_harness/leaves.py:66`, `:8039` | Import; `run_publish` takes `dry_run`. |
| `leaves.py:8086-8088` (after) | `before_session`. If a record cannot be written, the leaf is not started and stderr says why. |
| `leaves.py:8103-8109` | `after_session` in a nested `finally`, once the leaf's copy is gone (the copy can stand inside another checkout). |
| `template/src/pdca_harness/publish.py:34`, `:61`, `:67`, `:204` | Import; `dry_run` handed on to the session. |
| `publish.py:362-374` | The fork owner and the `gh pr create` words move into `pr_create()`, so a real run asks `git remote get-url` only after the comparison. The dry run prints what it did before. |
| `publish.py:401`, `:593` | Both publish paths hand `cfg` to `_check_repo`. |
| `publish.py:561` | On the `Onto branch` path the owner is read after `_check_repo`. |
| `publish.py:1588`, `:1598-1600` | `_check_repo` asks `refusal` right after the exists test. `pdca revert` also calls it, without `cfg`, and stays as it was (out of scope, named in docs 03). |
| `template/src/pdca_harness/targets.py:41-49` | `_checkout_place` split out of `_checkout_path`: the path before symlinks are followed. The record is named by it, so a checkout swapped for a link keeps its record. |
| `template/src/pdca_harness/publisher_confine.py:38-41`, `:149-152` | The two comments that said nothing protects the checkout. |
| `template/src/pdca_harness/hold.py:32-35` | Its docstring lists every scan of the bundle root; mine is a new one. No code. |
| `template/.gitignore.jinja:44` | `.publish-baselines/`. |
| `template/tests/test_leaf_workspace_admission.py:1692` | One line: `process/` exists before the root is made read-only. That test is about the state file alone; without the line the new "no record, no session" rule stops it first. |
| `template/tests/test_publish_planted_git.py` (new) | 61 tests. |
| `docs/03-plan.md:609-614` | Residual 6 rewritten, with what is not covered. |
| `docs/design/architecture/06-runtime-view.md:63-66`, `08-crosscutting-concepts.md:219` | "One publish" and the publisher's row. |
| `docs/08-command-reference.md:172`, `docs/09-configuration-reference.md:38`, `docs/11-troubleshooting.md:323` | The new refusal, the new directory, and an entry under the message's text. |

## Iteration 1's findings

Each test named here fails on attempt 1's source.

| Finding | Now | Test |
|---|---|---|
| A changed order of two entries was missed | Entries are compared in the file's order | `test_two_entries_of_one_key_put_the_other_way_round` |
| One run's clean end lost another run's baseline | A record holds one entry per run, under a lock. A run removes its own entry, or a dead run's that a comparison cleared | `TwoRunsAtOnce` (2) |
| A session started without a record | It is not started, and nothing of the attempt is kept | `TheRecordCannotBeWritten` (2) |
| A dry run that drafts texts compared | It compares nothing. It stores its last reading, which the next publish judges | `DryRun` (2) |
| The leaf deletes its record | Put back from memory when the session ends, and again in publish | `test_when_the_leaf_deleted_the_record_as_well` |
| The message named a record that was not there | A refusal always leaves the record it names | `test_a_change_after_the_session_leaves_the_record_it_names` |
| An include whose condition does not hold yet | Every included file is read, whatever its condition | `test_a_file_an_include_names_while_its_condition_does_not_hold`, `test_a_file_included_by_such_a_file` |

## Holes I found while testing, now closed

Each of these ran code in publish on the unpatched base, with the branch pushed. The number is how
often it ran.

- A submodule re-pointed by its `.git` file or by `commondir` (3 each). A repository inside the
  work tree that keeps its own git dir (3), one the leaf stages (3), also in a directory no one
  can list (3).
- A submodule the operator's branch does not have, under `submodule.recurse` (11).
- A checkout another user owns, allowed by `safe.directory`, as on a container's mount (3). A
  reader that lets git discover the submodule is refused there and sees nothing, so mine names
  the git dir.
- `git replace` on a tracked hook (1): publish's own `checkout -B` then brings in the leaf's.
- **The secret guard's own files** (1). Its `pre-commit` hook runs `.git/secret-guard-run`, which
  is outside the hooks directory. The brief leaves out scripts that a hook calls. I covered only
  these files, because the harness itself has operators install them and
  `doctor._GUARD_ARTIFACTS` already lists them. All other such scripts stay a residual.
- The operator's own attributes file (11): it has a filter of theirs run on whatever the leaf says.
- A brief the leaf points at a checkout of its own, a missing checkout it creates, and a checkout
  swapped for a link.

## Not covered (docs 03 says so)

The five residuals the brief lists, and:

- the driver's other git in a refused checkout: fold, per-bundle base, merge mode, `pdca revert`;
- an object the leaf forges in the checkout's object store, for a tracked hook. I tried it: it runs;
- hooks of an `origin` that is a directory on this host, and the system-wide attributes file;
- what is written after the comparison, and git that a T4 check runs in the checkout before it.

## What I ruled out, and what it would cost

- **Switching off hooks and fsmonitor on publish's git.** Ruled out at Plan: filters still run, and
  the operator's own hooks stop.
- **One record file per run.** Saves the lock (`_locked`, 20 lines). But the human would have to
  find and delete several files to accept a change, and the brief asks for one per checkout.
- **A dry run that just leaves its record open.** Saves about 15 lines (`_settled`, and the
  `closing` handling in `_end`, `_keep` and `_load`). But a configuration change the operator makes
  after a preview would then refuse the next publish, against (f).
- **Finding inner repositories from the index** instead of walking the tree. Needs `git ls-files`,
  which (a) does not allow before the refusal, and misses what `add --all` stages later. The walk
  costs little: 30,000 files in 0.02 s. 100 checked-out submodules take 0.73 s and 1,207 git calls.
- **Checking objects for forgery.** `git fsck` takes 0.85 s on this repository's 12,800 objects and
  grows with them, and it is another git command. Hashing commit, trees and hook in the driver
  would be about 30 lines, for tracked hooks only. Left as a residual.
- **Reading the hooks again after `checkout -B`.** Would refuse every base whose tracked hooks
  differ from those on the operator's branch.

## The three questions about the test

- **(a) Genuine red? Yes.** With the production change reverted, 51 of 61 fail and 2 error. Those
  2 need what only the fix adds: the module itself, and the record's lock file. The 8 that pass on
  both sides are the guards: the operator's own setup (4), two bundles in one checkout, a change
  after the session, a lane, and a clean dry run. On attempt 1's source, 31 fail and 2 error.
- **(b) Production path? Yes.** Each driver step is a process of its own that calls
  `publish.publish` or `publish.draft_texts`, which start the leaf through `leaves.run_publish`.
  One test drives a whole `flow`. The only stand-in is the script in the model's place. One test
  calls the reader directly, to shorten its time limit.
- **(c) Fixture includes the fault? Yes.** On the base each plant really runs under publish and the
  branch is pushed. By design there are four exceptions: the login in a key, the file name and the
  `user.name` change plant no code, and git 2.53 itself refuses a link in a submodule's place
  (older versions the harness accepts do not).

I also broke the new module in 41 places, one at a time. The first round left 12 unnoticed, which is
where nine of the tests come from. Now 40 are caught. The other only raises the time limit from half
a second to 30, so its test passes, later.

## What ran

- `run-verify.sh` (C4): PASS. I left the one-line change in `test_leaf_workspace_admission.py` out
  of the patch I gave it, because that module has a test this build sandbox blocks (next point).
- Driver suite: 4,336 tests, 1 failure and 1 error, and the same two on the unpatched base.
  `test_publisher_gh_finds_no_login_in_the_os_keyring_either` needs a Unix socket, which the
  sandbox forbids. `test_real_installed_copy_nests` finds the installed `bwrap` untrusted in here.
  Attempt 1's gate log has the whole suite green outside the sandbox.
- Root suite: run from a clean copy, because the sandbox leaves placeholder files in the worktree.
  The rendered instance's inner run fails on those two and on
  `test_no_pdca_toml_is_clean_error_not_traceback`, because `/tmp` is read-only here. A render of
  the base fails on the same three. The update-compat tests pass from a clone with the release tags.
- 24 copies of the new tests at once: all pass. Docs lint, site render and link audit: clean.
  gitleaks on each file: clean. No formatter is configured in the target.

## For the human

1. **A follow-up issue is needed** for the driver's other git in a refused checkout (fold, per-bundle
   base, merge mode, `pdca revert`). Docs 03 says "a follow-up issue"; there is no number yet.
2. **I went past the brief's list** with the secret guard's files, `git replace`, the operator's own
   attributes file, every repository inside the checkout, and the docs 08, 09 and 11 lines. Each can
   be taken out on its own.
3. **Size.** The module is 767 lines, 508 of them code; attempt 1's was 525 and 344.
4. **Refusals you may not expect:**
   - Publish's own stash rewrites a CRLF file in a tracked hooks directory under
     `core.autocrlf=input`, so the next bundle there is refused, naming that file.
   - If a hook rejects publish's commit, git leaves the patch in the work tree, as today. Where the
     patch touches a tracked hooks directory, the next publish is refused until that is put back.
   - A dead run's entry stays while another process has its pid. It can only refuse more.
5. The 14 deferred findings are untouched. Nothing was pushed and no PR was opened.
