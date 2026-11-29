Bash was unavailable in this run (sandbox start failed: `apply-seccomp: … Permission denied`); review done with Read/Grep/Glob.

# Plan review — issue #782 (round 4 brief)

Checked and found sound: the root cause matches the tracker body (`notes.json`). `_apply_decision` only runs the C6 guard (flow.py:177-179). The publish loop (flow.py:3426-3462) runs before the fold's `held_out` (flow.py:3503-3510). `Depends on: 780` resolves: `dependency-state.json` says `"780": COMPLETE`, and cli.py:1538-1542 unlinks `signoff-decision`. The other cited anchors resolve on the target: flow.py:134/215/526/1164/1186/1325/1797/1969/2830/2900-2915/3092/3763, integrate.py:245/308/355/1855/1882/2165, signoff.py:177-215, publish.py:257-303, cli.py:667/707/798, and StackFoldGit at test_integrate_stack_bases.py:126. The faults are below.

- NEEDS-HUMAN — **The C2 carve-out can let a candidate through when the check itself is broken, and no test leg covers that.** The brief puts the same failure on both sides of the rule:
  - *Treated as the sibling's own fault (sibling left out):* Definitions (brief:76-77) and Cases (brief:342) list "its cut ref cannot be checked out" and "`patch.diff` does not apply".
  - *Treated as a check failure (refuse):* the C2 design pointer (brief:290) says a failure in "lock, fetch, `checkout -B`, …" still raises. Building a sibling's would-be commit is publish's own `checkout -B <branch> <cut>` + `git apply` (publish.py:302-303).
  
  So a `checkout -B` or `apply` failure caused by the shared worktree (a dirty or half-reset tree, an index lock) gets read as "the sibling can't be built". Every sibling is then dropped, and "with none left, the accept needs no trial" (brief:79) accepts the candidate. That breaks the fail-closed rule (brief:369-372) and the 2026-10-27 "no shared-path fallback" ruling. Leg (e) avoids the case on purpose: "A's must still build, so the fault is keyed on B's patch, not on every `apply`" (brief:151-152). Ask the planner for two things:
  1. A deterministic way to tell the two apart. For example: the cut ref does not resolve, or `git apply --check` rejects the patch on a clean tree → the sibling's fault. Any other checkout/apply failure → refuse.
  2. A leg that injects a tree fault during a sibling's build and asserts the candidate is refused "could not complete", not accepted.

- NEEDS-HUMAN — **(e5) can pass without testing the premise of the C2 ruling.** The ruling says a sibling left out "will never push" (brief:47-49). (e5) lets the test fake 10's failed publish with "the stub's `publish_fails` hook" (brief:186-188). That hook is not on the target: the reused `_publish_bundle` stub (test_flow_same_wave_conflict.py:131-142) always `return True` and publishes `self.changes[iid]` via `fx._publish`, never `patch.diff`. With the hook, the test asserts by fiat that "the trial dropped 10" matches "publish could not push 10". Leg (a4) checks that cut ref and tree match publish only for bundles that *do* build, never the failing case. Require the other option the brief already allows (the stub runs publish's real fetch/checkout/`git apply` on `patch.diff`), or add a negative (a4) case.

- NEEDS-HUMAN — **The brief changes the tracker's scope but doesn't record it as superseded.** The tracker body (notes.json, Goal) says "The last wave, one-wave runs, **single-issue `flow`** … do not change". The brief makes the rule bind "a one-id `pdca flow <split-parent>` whose adopted children form several waves" (brief:22-23), with its own exit-code wording (rc 0 or 3, brief:381-383). The target supports the mechanics: docs/07-crosscutting.md:796-798, and `_adopt_split_children` at flow.py:3421. But `Supersedes:` (brief:430-437) and the planned tracker comment cover only the C2 narrowing. Two gaps follow:
  - Someone reading the tracker will see behaviour change for a shape the tracker excludes.
  - That shape is in scope yet "a dedicated test leg for the one-id split-parent shape" is explicitly out of scope (brief:392). So its exit-code claim, documented in docs :792-803, can't be checked.
  
  Either list it under `Supersedes:` with its ruling source and add one leg, or drop it from the Goal.

- NEEDS-HUMAN — **The change is bigger than its one-line Scope description.** Besides the accept-time refusal, Do will:
  - Refactor publish's production path: extract `publish.cut_base` + `_checkout_base` "shared with `publish`" (brief:282). This changes how every publish computes `checkout_base` (publish.py:261-265), not just the trial.
  - Build a cross-run park/unpark mechanism (`_park_replan` / `_unpark` / `_replan_unparked`) that re-plans B "before the Plan pre-pass, `_build_all`, flow.py:526 and the wave layout" of the *next* run (brief:211-213). The tracker's leg (i) only asks that B "is not re-planned, rebuilt or re-checked in the same run".
  - Add a new `apply_now=False` branch inside `_apply_decision` (flow.py:210-211).
  
  Each of these is accepted by earlier rulings and was reviewed clean in round 3. Still, the human should confirm at sign-off that the publish refactor and the next-run re-plan ordering belong in this bundle and not in follow-ups. Rebasing onto 843/844/893/894 (which "edit the wave/publish/fold block", brief:423-428) makes every extra touched function a likely conflict.

Attempted to fault the root cause, the dependency/target resolution and the C1/docs amendments; could not. The findings above are about the C2 carve-out's fail-closed boundary, how well (e5) tests it, and how the scope is recorded.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
