# Adversarial review: #1052 builder-gate-input-integrity (iteration 2)

**Evidence.** I re-ran the green leg on the patched target: `template/tests/test_gate_input_integrity.py`, 25 tests OK on git 2.53. For the red leg I used the frozen `gate-logs/C4-verify.log`. With the production change reverted it shows 65 subtest failures. All are AssertionErrors on the named legs, none is an ImportError. The cells drive production code, not a copy:
- `driver.advance`, with only `_invoke_leaf_resilient` faked;
- the real `worktree.for_gate`, `stage` and `for_publish`;
- the real `sweep.sweep`.

T3 has one red, the out-of-scope publisher PATH test (`gate-logs/T3-suite.log:1466`, `:3495`). The failure at `:83` (`test_render_then_slice`) wraps that same test. I could not fault the red→green proof.

The findings below are inputs the fix does not cover. Each one was reproduced by a scratch probe against the patched tree.

- NEEDS-HUMAN [impl] — **(P2) A planted branch `HEAD` survives when #1029's check also finds something, and a later put-back re-attaches it.**
  - **Where:** `template/src/pdca_harness/leaves.py:4502` runs `_lane_head_kept` only when `_git_redirects` found nothing.
  - **Case:** the builder appends one byte to the lane's `.git` (#1029 puts it back) and runs `git symbolic-ref HEAD refs/heads/main`.
  - **What happens:**
    - After the Do, copy-in is refused, which is correct. But the lane's HEAD is still `refs/heads/main`.
    - It is still there after `sweep.sweep(mode="clean")`: `sweep_lane` checks HEAD out without detaching it (`template/src/pdca_harness/worktree.py:1010`).
    - The next Do reads `held = "refs/heads/main"` (`leaves.py:4599`).
    - When that Do fails before spawn (`_new_output_dir` → `OSError`), `_put_back_branch` → `reattach` (`leaves.py:4556`) puts the lane back on `main`. The driver re-attaches the builder's planted branch.
  - **Impact:** no ref moved in the probe, so invariant (1) holds. But the brief's cell is missed: "After the builder stops, a lane HEAD that names a branch … is put back detached". So is the docs 04 claim "however it ended". Any porcelain git the operator runs in that lane moves `main`.
  - **Unwarranted claim:** the `_lane_head_kept` docstring says "every reset the driver runs in a lane detaches it first". That leaves out the sweep and the put-back.
  - **Fix:** `attached()` already checks `_lane_git_dir` before running any git, so the HEAD check can also run after #1029 has put everything back. Alternatively, have `sweep_lane` detach.

- NEEDS-HUMAN [impl] — **(P2: rare, but a permanent wedge) A legitimate base whose tree has a non-canonical file mode is refused as tampered.**
  - **Where:** `worktree.py:543` compares the commit's tree id with one rebuilt from the index (`_tree_id`, `worktree.py:412`).
  - **Cause:** git normalises modes in the index (`100664` becomes `100644`). `_tree_id` also writes `40000` where an old tree object may store a zero-padded `040000`. Subtrees unchanged since old history keep those bytes, so the tip of such a repo never matches.
  - **Probe:** a base tree holding `100664 old.txt` (made with `hash-object --literally`, then pushed). `ensure` returns None with: "the files checked out are not the tree of …: an object they were read from holds what its id does not say".
  - **Impact:** the message tells the operator to run `git fsck`. That exits 0 and names nothing, because `badFilemode` is info-level. Every Do and gate read on that repo is wedged, and the message blames a builder.
  - **Fix:** verify the tree objects as stored, hashing each `cat-file tree` body against its id from the root down. Then compare the index entries with the parsed entries, modes canonicalised. Add a green guard cell like the `text=auto` and `ident` guards.

- NEEDS-HUMAN [human] — **(P2, pre-existing, but now over-claimed) Builder files inside a submodule directory reach the gate.**
  - **Where:** `_not_base` skips gitlinks (`worktree.py:520`, `:546`). `git clean -ffdxq` does not descend into a tracked gitlink path.
  - **Probe:** the base holds a gitlink `sub` that was never initialised. The builder writes `sub/conftest.py` and `sub/.hidden-gate-override`. `for_gate` and `stage` both return the lane with those files in it, next to the applied patch.
  - **Over-claim:** this behaviour predates the patch. But two statements now claim more than is true, and the brief's invariant (3) covers this case:
    - `docs/04-do.md:504`: "The tree is proven to be the base… every tree the driver hands over is hashed";
    - the `rebuild_for_gate` docstring: "A green then attests exactly base + patch.diff".
  - **Decision for a human:** refuse a non-empty gitlink directory, empty it on the gate read, or check an initialised submodule against its recorded commit. A builder may run `submodule update --init` for a real reason. At minimum, add the case to docs 04's "What it still does not cover".

- NEEDS-HUMAN [human] — **(P3) "Spawned" is recorded when the prompt is asked, before the process exists.**
  - **Where:** `leaves.py:4728` sets `run["spawned"]` inside `prompt_for`. `_invoke` is only entered after `prompt(attempt)` has been evaluated (`leaves.py:901`).
  - **Probe:** a reused lane on `lane-own`, with `leaves._invoke` raising `FileNotFoundError("claude")` (CLI not installed, or a sandbox wrapper missing). No builder process ran. The Do ended in PLANNED without raising, and the lane was left detached at the base with the base's files, not back on `lane-own`.
  - **Conflict:**
    - `docs/04-do.md:349` declares this intended: "that includes a builder whose command could not be started".
    - The `_do_build_command` docstring says "every way this Do can stop before its builder is spawned".
    - The v5 §9 ruling says "a refused launch must not leave a reused lane changed from attached to detached".
    - This is the rubric's "partial state on failure" class.
  - **Decision for a human:** does a launch whose process never started count as spawned? If not, set the mark only after `Popen` succeeds, for example through an `on_spawn` hook passed into `_invoke`.

- NEEDS-HUMAN [human] — **(P3) A FIFO in the shared object store hangs every driver git.**
  - **Inconsistency:** the patch guards against FIFOs at the lane's `HEAD`, `.git`, `commondir`, `gitdir` and `logs/HEAD` (`worktree.py:150`, `:210`), because "git waits for ever on a FIFO there". Yet builders keep write access to `objects/` (remedy (b)).
  - **Probe:** after `mkfifo .git/objects/info/alternates`, `git rev-parse HEAD^{commit}` blocks until it is killed.
  - **Impact:** that call is the first git of every gate read (`worktree.py:768`). It runs under the lane lock, and `_git_out` (`worktree.py:132`) has no timeout. The operator's own git blocks too.
  - **Routing:** this is liveness, not integrity, and it reaches the primary checkout, not only lanes. Send it to #1054, which grants `objects/`, or list it in docs 04's "What it still does not cover".

**Refutation attempts that did not land:**
- **Filter round-trip:** a CRLF swap under `eol=lf`, an `ident` injection, and a swapped `.gitattributes` that has to survive its own round trip. All are refused.
- **Lying commit-graph:** a commit-graph that gives the base a different tree is caught by the commit-body hash plus `_tree_id`.
- **Index-less reset:** `read-tree --reset -u` with no index, over a file replaced by a directory and the reverse, overwrites as `reset --hard` did. Nothing wedges.
- **Binary hunk:** with an empty object directory, git applies the hunk's own data and checks it against its id.
- **Other per-worktree files:** `config.worktree` is handled by #1029, and git hash-checks a split index's `sharedindex.*` itself.
- **Sweep locking:** the sweep holds the lane lock (`_lane_busy_guard`).
- **T3:** the only red is the out-of-scope publisher PATH test.
<!-- pdca:leaf-complete -->
