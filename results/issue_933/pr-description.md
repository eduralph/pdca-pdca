## Summary
**User impact:** When you publish an accepted fix, the AI session that writes the
commit message and PR text could leave something behind in your local copy of the
target project that then ran, unnoticed, under your own GitHub login as the fix
was pushed. It affects anyone who lets that session run on their own machine.

With this PR, publishing stops and pushes nothing if the checkout's git settings
or hooks changed while such a session was open, and tells you what changed. Hooks
and settings you had before keep working.

Reported in [#933](https://github.com/eduralph/pdca-harness/issues/933).

## What to look at
The main part is a new module that reads what git would use in a checkout before
a session and compares it afterwards, plus where publishing asks for that
comparison.

To try it: use a publisher stand-in that writes the two texts and also runs
`git -C <checkout> config core.fsmonitor <script>`, then publish. Before this PR
the script runs and the branch is pushed. Now publishing refuses and names the
file and setting.

Behaviour you might not expect (all deliberate):

- A change **you** make during a session is refused too, for example
  `git config --global user.name …` in another terminal. A run that is still
  going also refuses changes made after the session.
- To accept a change, undo nothing and delete the record file named in the
  message. Re-running never accepts it by itself.
- Publishing also refuses while a file is staged in the checkout but missing from
  its work tree, with or without a session. Your index is left as it was.
- It also refuses when the base name (such as `origin/main`) matches another ref
  as well.

This is not a sandbox. The session can still forge or delete the record and kill
the run, and other git commands the harness runs in a refused checkout (fold, a
later wave's base, merge mode, `pdca revert`) are not guarded yet. The full list
of limits is in `docs/03-plan.md`, STOP discipline, item 6.

## Root cause
The publisher session is unsandboxed and can reach the real checkout by its path,
and local git needs no network or login to write config or hooks there. Publish
then ran `fetch`, `checkout`, `commit` and `push` in that checkout with the
operator's credential, executing whatever was there.

## Fix
- `checkout_baseline.py` (new) records, per checkout, config at every scope and in
  every included file, hooks directories, attributes files and the repositories
  inside. It uses only `git config` reads and `git rev-parse`, so reading runs no
  planted code. `branch.<name>.remote`, `.merge`, `.rebase` and
  `.vscode-merge-base` are ignored.
- The record is written before a session, compared when it ends and again in
  publish. It is kept under `process/.publish-baselines/` (gitignored in the
  template) so a later process still refuses. If it cannot be written, the
  session is not started.
- In `publish.py` the checkout test now runs before the remote owner is looked
  up, on both publish paths.
- Related gaps closed: the branch is cut from `<commit>^0`; the ref to return to
  is resolved so it cannot name another branch; and a `git stash push` that saves
  nothing no longer leads to popping an older entry.

Disabling hooks and fsmonitor with `-c` on publish's git was rejected: a planted
filter command would still run, and your own hooks would be silenced.

## Verification
Paths are under `template/src/pdca_harness/` unless shown otherwise.

- **Claim:** what a session plants does not run, and nothing is pushed.
  **Checked:** `publish.py:77-88` (record before the session, compare in a
  `finally`), `publish.py:1637-1640` (refusal in the checkout test),
  `checkout_baseline.py:687`, `:729`, `:767`.
  **Test:** `EachPlantAlone`, `WhatElseCounts`, `NotInTheWorkTree`.
- **Claim:** it also holds on the `Onto branch` path, for a later bundle in the
  same run, and in a later process.
  **Checked:** `publish.py:619-625`.
  **Test:** `OntoBranchAndTheFlowsOrder`, `AcrossProcesses`, `TwoRunsAtOnce`,
  `InABatch`.
- **Claim:** your own setup still works, and two bundles publish into one checkout.
  **Checked:** `checkout_baseline.py:77-82`.
  **Test:** `TheOperatorsOwnSetup`, `TwoBundlesInOneCheckout`.
- **Claim:** staged-only files are refused without being unstaged, and
  `pdca revert` behaves as before.
  **Checked:** `publish.py:1676-1711`.
  **Test:** `WhatTheOperatorHasOnlyStaged`.

The tests are in `template/tests/test_publish_planted_git.py` (new). The file
fails without the fix and passes with it; the cases that guard existing behaviour
pass either way. The root and driver suites, the docs lint and the site render
with its link audit pass.

Fixes #933
