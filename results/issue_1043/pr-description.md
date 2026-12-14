## Summary
**User impact:** Every automated review round takes as long as all its model reviewers added together, because they wait for one another. With several reviewers configured, each attempt at a change pays that wait again; in one measured downstream round it was about 31 minutes, where the slowest reviewer alone took about 18.5.

This PR adds an opt-in setting, `[driver] check_leaf_concurrency`, that lets the reviewers run at the same time. The default (`1`) keeps them running one after another.

Reported in [#1043](https://github.com/eduralph/pdca-harness/issues/1043).

## What to look at
To try it, set `check_leaf_concurrency = 0` (or `"all"`) under `[driver]` in `pdca.toml`, configure a reviewer and one or two advisory reviewers, and run a bundle through Check. A number such as `2` limits how many run at once.

What changes when you opt in:

- A round ends when its slowest reviewer does. The progress lines the harness prints for each one start with its name, for example `[reviewer]`. Raw standard output from `generic` and `gemini` reviewers is not prefixed.
- Memory limits now add up. `pdca doctor` warns if the combined limits across lanes exceed the machine's RAM, or if a concurrent reviewer has no limit the host can enforce. It only warns.
- A round with an interactive reviewer, or with two selected advisory reviewers sharing an `id`, still runs one at a time.
- If one reviewer stops on an unexpected error, the others are cancelled, and the next run repeats only the unfinished ones. An ordinary reviewer failure does not cancel anything.
- Ctrl-C cancels the round for `pdca run`, `lanes = 1`, or a `flow` wave of one bundle. In a wave of several bundles on several lanes it does not reach the running reviewers, which finish on their own.

One limitation to weigh: a reviewer that hits such an unexpected error on every run keeps cancelling the others, so with concurrency on, the main review may never be filed. Running one at a time does not have this problem, because the main review goes first.

## Root cause
The Check step called the reviewer and then looped over the advisory leaves, each call blocking until its model process exited (`driver.py:113-118` and the loop in `run_advisory_leaves` on `main` before this change). The leaves are independent: each copies the same frozen inputs into its own sandbox and writes only its own artifact and logs.

## Fix
- `leaves.run_check_leaves` is now the single entry for both a fresh round and a resumed one. At width 1 it makes the same two calls as before. Above 1 it runs the leaves on a bounded set of threads that inherit the caller's lane slot and `contextvars` context.
- Cancellation: inside the pool every child process gets its own process group, so the driver alone receives Ctrl-C and stops the children itself. A cancelled leaf records no final failure, so the existing resume logic runs it again.
- To keep cancellation from hanging, a pooled leaf's prompt is written from its own thread, and waits on the child's pipes are bounded.
- `config.py` parses the key. Anything other than an integer `>= 0` or `"all"` prints a note and means `1`. There is no environment override.
- `doctor.py` adds the "Check leaf memory budget" row, only when some round can run more than one leaf at a time.
- The key is documented in `docs/09-configuration-reference.md` and, commented out, in `template/pdca.toml.jinja`.

## Verification
Paths below are under `template/`, with line numbers as of this PR. "Test" means `tests/test_check_leaf_concurrency.py`.

- **Claim:** above width 1 the leaves really overlap and the width is a limit; width 1 keeps today's order.
  **Checked:** `src/pdca_harness/leaves.py:9987` (`run_check_leaves`), `:10061` (`_run_pooled`). Test `:285`, `:298`, `:354`.
- **Claim:** a round does not return before its leaves have run, and files the same artifacts as a sequential one.
  **Checked:** `src/pdca_harness/leaves.py:10135`. Test `:310`, `:452`, `:464`.
- **Claim:** both fresh and resumed rounds use the new runner, and worker threads keep the lane slot.
  **Checked:** `src/pdca_harness/driver.py:118`, `:191`. Test `:406`, `:480`.
- **Claim:** a cancel stops real child processes within seconds, and only unfinished leaves run again.
  **Checked:** `src/pdca_harness/progress.py:64` (`cancel_scope`), `:344` (own process group). Test `:680`-`:794`, `:988`, `:1022`.
- **Claim:** a prompt that cannot be written fails the attempt at any width, even if the child has already exited.
  **Checked:** `src/pdca_harness/progress.py:570`. Test `:1195`, `:1223`.
- **Claim:** `doctor` budgets the combined memory limits and prints nothing for sequential setups.
  **Checked:** `src/pdca_harness/doctor.py:514`, `:1209`. Test `:1354`-`:1449`.
- **Test:** `template/tests/test_check_leaf_concurrency.py`, 46 tests. With the production changes reverted, 38 fail; the other 8 cover behaviour that is meant to stay the same. All 46 pass with the change. The root suite, the offline driver suite, docs lint and the site render with its link audit also pass.
- **Not covered by the tests:** Ctrl-C from a real terminal (the tests send the signal to the driver), and the `doctor` row against a real `systemd-run` (the tests stand in for that probe).

Fixes #1043
