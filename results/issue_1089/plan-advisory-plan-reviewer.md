Bash was unavailable in this run (every command failed with `apply-seccomp: … Permission denied`); this review was done with Read, Grep and Glob only, so the brief's `main 7bd3061` SHA was not checked against git. Every `leaves.py` / test line the brief cites was checked by reading the target source, and they match.

# Plan advisory — plan-reviewer — issue 1089 / lane-git-restore-through-aliased-ancestor

What I attacked: the root cause, the criterion, the scope, the target and dependencies, and the thread.

- **Root cause:** it holds. `_put_back`'s `os.path.isdir(p) and not os.path.islink(p)` (`leaves.py:4612-4613`) follows ancestors, and then `rename` + `rmtree` (`:4615-4618`). The gitfile put-back goes through it at `:4746-4747`, and `_git_symlinks` runs only later, at `:4752`. This matches the thread.
- **Target:** `main` resolves.
- **Dependencies:** none are declared and there is no `dependency-state.json`. The issue has no comments to ignore.
- **Test counts:** the 56-cell count in (d) matches `test_builder_sandbox.py` (I counted every `def test_`).

The findings are about the criterion's power and some hidden scope.

- NEEDS-HUMAN — **The success criterion does not falsify the wrong fix the brief itself warns about.** The Invariant's self-test says: "guarding only the `gitfile` line (`:4746`) leaves the common dir's own files when the common dir or an ancestor is aliased (`fix(own, None)` at `:4744-4745` deletes through it), and leaves `detach_at` / the `HEAD` put-back in a linked lane". Yet criteria (a)–(d) contain one red cell, and it aliases only the lane worktree. A patch that guards only `:4746` passes all four. Planner action: add at least one red cell that aliases the common dir (or the target checkout dir) and plants `common/commondir`, so `fix(own, None)` at `:4744-4745` would delete through it. Otherwise, narrow the Invariant and Scope claims to what is tested. As written, Check cannot verify the claim "every put-back and git call".

- NEEDS-HUMAN — **(b) and (c) are already green on `main`, so (c) as written adds nothing.** The brief's own Defect says "Do refuses only afterwards, naming `<lane>/.git` and `<lane>`". That means `DoRefused`, PLANNED, no `patch.diff`, and "the refusal line names the aliased path" all hold today. The brief also admits that only (a) goes red. Sharpen (c) into something the fix changes. For example: stderr has no "was changed while the builder ran; put back/removed" line (`fix()`'s text, `leaves.py:4710-4711`) for any path under the lane. Or: the line naming `<lane>` is printed before or instead of any put-back line.

- NEEDS-HUMAN — **The Cases list several behaviour changes that have no cell, so they are unreviewable scope.** None of these maps to a criterion:
  - "Lane worktree dir replaced by a real directory (same path, new inode) → aliased: refused"
  - "The common dir itself, or the target checkout dir, or any ancestor above them, replaced → refused"
  - "The chain cannot be read (lstat error) → refused"
  - "Between retries (`settle=False`)… no retry is spawned in an aliased lane" (`:6419-6422`)

  `_Fake` always exits 0 (`test_builder_sandbox.py:137`), so the retry path at `:6419` is never reached by (a). Either give each of these fail-closed changes a cell, or mark them as unasserted, so that Do does not ship untested refusals that the reviewer must take on faith.

- NEEDS-HUMAN — **Two Cases contradict each other on a renamed-away lane.** One says "Lane worktree dir renamed away, nothing in its place → today's behaviour stands: the put-back fails and is named". The fail-closed rule says "The chain cannot be read (lstat error) → refused, nothing written", and an `lstat` of a missing lane is exactly that error. Today's path tries `_put_back(<lane>/.git)`, `open(tmp,"xb")` fails, and the line reads "could NOT be put back; move it out by hand" (`:4709`). The new rule would refuse with a different line. Say which one wins, so that Do and the reviewer don't each pick one.

- NEEDS-HUMAN — **The brief's list of git calls in `_lane_head_kept` is incomplete.** The Defect names only `detach_at` (`:6134`) and the `HEAD` put-back (`:6141`). But `worktree.attached(wt)` and `worktree.head(wt)` (`:6123-6124`) run git in the lane first: `symbolic-ref` at `worktree.py:1207`, and `_commit_id`. In the repro, by then the restored gitfile inside the stand-in leads back to the real lane git dir (`attached` → `_lane_git_dir`). If the stand-in reads as detached, the early return at `:6127-6129` also calls `_settle_launch(wt)`, which writes the launch record through the lane path. The Invariant ("every … git call") covers these, but Do works from the Defect's list. Add `:6123-6124` and `_settle_launch` (`:6129`, `:6143-6144`) to that list.

- NEEDS-HUMAN — **Extending the launch record has consumers the brief doesn't name.**
  - **Unpacking:** `_GitLinks` is a 5-field NamedTuple (`leaves.py:4503-4511`), and `_git_redirects` unpacks it positionally: `common, before, gitfile, ids, lane = links` (`:4697`). Adding a field breaks that line unless the unpack changes too.
  - **Hold before Do:** `_scan_git` is "ONE rule for the hold before Do and the record at launch" (`:4516-4517`). Recording or checking ancestor identities there also changes the pre-launch hold (`_git_hold_before_do`, `:4580`).
  - **Sandbox grants:** the record feeds `_git_denies` / `_git_writes` (`:5190-5230`), and through them the claude and codex sandbox grants.

  The only regression net in the criterion is (d), the 56 cells of one module. But `_after_builder` and the lane HEAD path are also exercised in `test_gate_input_integrity.py` (for example `:954`, which patches `_git_links`, and the #1052 lane-HEAD cells). The per-family `test_builder_sandbox_{claude,codex,gemini}*.py` modules exercise them as well. Widen (d) to those modules, or name them as the regression gate.

- NEEDS-HUMAN — **Check whether the absolute "no symlink" wording is safe.** The Invariant reads: "If any directory on the path is now a symlink … the path is aliased", and Cases read "every directory the same device+inode and no symlink". That is safe only if every recorded path is fully resolved at launch. The target is resolved (`publish._checkout_path`, `publish.py:766-767`), and the lane is derived from it. The fixture also resolves `self.tmp` (`test_builder_sandbox.py:148-150`), so a symlinked ancestor at launch (macOS `/var`, or a symlinked `$HOME/src`) is never exercised. State the rule as "differs from launch", not "is a symlink", or confirm that every recorded path is a realpath. Otherwise the fix can fail closed on every Do for such hosts, and no cell would catch it.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
