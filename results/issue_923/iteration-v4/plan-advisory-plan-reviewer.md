Bash was unavailable in this run (apply-seccomp failed before any command started). This review was done with Read, Grep and Glob only.

# Plan review: merge-mode-remark-round-reply-resolve-merge (#923)

I checked the brief's citations against the target. These all resolve exactly as cited: `merge.py:161/525/532/617/739/862/879-887/924-929/939-946`, `remark_round.py:111/132/172/194/213-218/257/302/490/856/980`, `merged.py:56/92/159/219/274`, `flow.py:832/1428/1637/1657/1703/2905/3517/3997-4004/4033-4034`, and `test_integrate_stack_bases.py:126`. `dependency-state.json` shows 921 and 922 as existing and COMPLETE. The brief already says the base is `3abc3af` and not main. The findings below are what is still left.

- NEEDS-HUMAN — **"An ended round is no longer live" lists only some of `remark_round.live`'s callers, and leaves out the one that can do damage.** Design D (brief line 23) names the readers that must treat an ended round as over: `_merge_one`, `is_merged`/`merged_into`, `_runnable`, `_merge_way_out`, the wave hold, the terminal-skip hold, worktree, gates, cleanup and revert. The target has more callers: `publish.py:170`, `drift.py:94`, `cli.py:1581,1592`, `flow.py:499,669,1831,2181`, and `remark_round.read` itself (`remark_round.py:141`, which returns None when `live()` is False).
  - `publish.py:170` is the one that matters. If D is built by changing `live()`, a later `pdca publish` of an ended bundle takes the ordinary path. That path cuts a fresh branch and force-pushes `patch.diff`, which is now just the round's delta, over the PR. `ENDS` (`remark_round.py:107-113`) warns about exactly this.
  - Changing `live()` also makes `read()` return None for an ended record. That breaks D's own promise that "the record stays as the audit trail", and the brief's goal of "the bundle alone answers what changed".
  - The brief should say whether `live()` keeps meaning "a record exists" with a new `ended()` predicate beside it, or whether `live()` changes. It should also say, for each caller above, which meaning that caller gets. At minimum, publish, `open_round` and `read` must keep treating an ended record as a round. No leg tests publish or drift on an ended round.

- NEEDS-HUMAN — **The dry-run plan can't be reached where Design A puts the reply step.** Design A runs the reply step "past the `is_merged` skip (`:928-929`) and the merge marker (`:939-946`)". But a dry run returns at `merge.py:924-926`, before `is_merged`. C's last bullet says the dry run must "print each read and mutation it would make", and leg (s) tests that.
  - As written, Do would have to either move the dry-run return (which changes #838's dry plan for every bundle) or add a second dry branch.
  - The live-round refusal at `:879-884` also runs "in a dry run too" (comment `:875`). A says a done-publish round now goes past it, so a dry run's behaviour changes there too.
  - The brief should say where the dry-run reply plan is printed, and confirm the non-round dry plan stays byte-identical.

- NEEDS-HUMAN — **One citation is wrong.** Design A puts `merged.merged_into`'s no-fix return at `:124-125`. On the target, `merged.py:124-125` is `into = ...` and `st = pr_state(...)`. The no-fix return is `merged.py:117-118` (`if has_patch(d) is False: return True`). It reads `has_patch`, not `patch.read_text`, so an unreadable patch is not treated as a no-fix there. The bundle-with-round exception has to be placed at `:117`, and it has to keep the `has_patch is None` fail-closed case.

- NEEDS-HUMAN — **The scope is several fixes under one slug.** Tracker #923 (`notes.json`) asks for four things: reply, resolve, record `declined`, and "then re-run `merge_wave`". The brief adds four more mechanisms, each of which has gone red on its own before:
  - D: proof-of-merge for queued and already-merged PRs.
  - E: a per-round patch hash and a new marker rule.
  - F: a pending-merge mark and a pre-wave pick-up. This is explicitly with **`remark_rounds = 0`** too, and widens #839's contract (`docs/07-crosscutting.md:1069-1078`).
  - G: one shared merge path that replaces both the wave boundary and the pre-wave caller.

  Legs q and r turn red and green with no remark round at all. They fix #839's resume gap, not #923. Human decision (2) "One slice; no further split" does cover this, so it isn't a violation. But the brief should state that F (rounds off) is in fact a #839 fix, and that it collides with #926/PR #938 over exit codes and holds. The brief's "Ordering note" admits that collision but doesn't change the order. Today the tracker issue doesn't describe F at all, and the #839 comment only lands "before publish".

- NEEDS-HUMAN — **Thread leg (g) was quietly redefined.** The issue's binding design says "`ignored: non-collaborator` threads are never touched", and its leg (g) is "a non-collaborator thread is never replied to or resolved". The brief's leg (g) is now "a person's comment inside T1", and the non-collaborator case is gone.
  - On the target, `remark_round.py` has no "non-collaborator" or "ignored" concept. Threads are scoped by `_is_bot` (`:257`) and `_bot_thread` (`:270`), so the old case probably can't happen anymore. That may well be right.
  - But the brief should say so ("superseded by #922's bot-only scoping, `remark_round.py:270-274`"), so a reviewer comparing against the tracker doesn't flag the missing leg.

- NEEDS-HUMAN — **The falsifiability evidence comes from a different test.** Line 74 cites `iteration-v3/gate-logs/C4-verify.log` ("32 failures pre-fix, 100 passing post-fix") as proof that C4 "earned this red on the same test path". This brief rewrites the test (new legs l, m, n, o, p, q, r) and tells Do not to carry over v3's resume parts. A v3 log says nothing about whether these new legs go red. In particular, it doesn't show that legs q and r fail on `3abc3af` for the stated reason (`flow.py:4033-4034` returning early, and the `:3997-4004` skip) and not because of a fixture gap. The brief should drop that sentence or limit it to the reply-step legs v3 actually covered.

- NEEDS-HUMAN — **Some binding decisions can't be checked from this bundle.** Decisions marked "carried" from the iteration-1 and iteration-2 sign-offs, and every supersession that cites `iteration-v3/SUMMARY.md` §9, aren't in `notes.json`. The tracker thread has no comments (`"comments":[]`). The human should confirm at sign-off that these are the rulings they actually made. The most important one is "the round's sign-off on its reply plan is the permission to … merge in the same run, with no pause before the merge".

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
