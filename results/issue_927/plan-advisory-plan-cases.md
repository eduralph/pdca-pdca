Bash was unavailable in this run (apply-seccomp: nested userns refused); this review used Read, Grep and Glob only.

# Plan cases — wave-mode-none

Inputs I enumerated: batch shape (independent / `Conflicts with` / `Depends on`-family edges / `Merges with` / `Onto branch` / a target base that is a sibling's branch), bundle record (`stack-base`, `stack-base-tip`, legacy `Stacks on`), publish outcome (texts not ready / push fails / `gh pr create` fails / PR opened), and run mode (dry-run, `--no-publish`, re-run). The brief has a `Cases` table and states a default rule (brief line 17). Most cells are covered. Four are not, and one of them contradicts the default rule:

- NEEDS-HUMAN — **The `Onto branch` cell contradicts the brief's own fail-closed rule and invariant.** Cases (line 17) says "`Onto branch` bundle → allowed, published as today", and Scope (line 16) says "`Onto branch` under `"none"` is allowed and unchanged". The same line 17 also says "any path not listed that would create, push, … anything other than the bundle's own branch and draft PR is a defect". The Invariant (line 13) says "the driver writes nothing to the host beyond each bundle's own branch and draft PR", and the Defect (line 3) says "each accepted bundle has a draft PR". Today `Onto branch` takes `publish.py:225-228` → `_publish_stacked` (`publish.py:472`). That path runs `git push <remote> HEAD:<branch>` (`publish.py:504`) onto **another PR's head branch** and opens no draft PR of its own. Do cannot satisfy both sentences. The human has to decide one of two fixes: (i) carve `Onto branch` out of the invariant and the default rule by name, or (ii) refuse or hold it under `"none"`. No criterion leg exercises the cell either way.

- NEEDS-HUMAN — **Publish failures before `gh pr create` are an unsaid cell, and the default rule does not reach holds or exit codes.** The Publish outcome dimension lists only "PR opened → (a)" and "`gh pr create` fails → no-pr hold (e)". Two other states exist today:
  - The texts are not ready (`flow.py:3459-3461`).
  - The publish fails at or before the push.

  Both are held only inside the stack-fold `else` branch: `held_unpushed` is filled at `flow.py:3486-3493` and reported as an `"unpushed"` hold at `flow.py:3567`. That branch is also what holds the bundle's `Conflicts with` partners through `_runnable(unpushed=…)` (`flow.py:786-788`; docstring `:742-748`). Under `"none"` the brief skips that whole branch (Scope: "fold-or-merge (`:3472`)" becomes `== "stack"`), so it never says:
  - whether such a bundle is held and what the run exits with (0, or a hold exit);
  - whether a `Conflicts with` partner in a later wave is still held. Under `"none"` that partner is built "on the plain base", which removes the reason #629 gave for the hold.

  The default rule only covers host writes and dependency edges. It names no rule ("keep today's behaviour" or "hold") for hold and exit-code cells, so Do will pick one.

- NEEDS-HUMAN — **`Merges with` groups under `"none"` are unsaid, and the default rule's wording can be read two ways.** Today the strict check (`waves.py:149-156`) and the tolerant check (`waves.py:379-385`) look at groups only under `"merge"`; "any other mode ignores it" (`waves.py:24-26`). Nothing merges under `"none"`, so ignoring groups looks right, but the brief never says so. The default rule says "a dependency edge in any form not listed is refused". A `Merges with` group "adds no edge" (`waves.py:24`), yet a builder could read it as a dependency in another form and refuse it. The brief should name this cell: ignored as under `"stack"`, or refused.

- NEEDS-HUMAN — **A dependency declared only through `Repo + branch target` (a target base that is a sibling's fix branch) is unsaid.** The target already detects this state: `_batch_branch_producer` (`publish.py:813-817`, `:821-832`) calls it "the documented stack-mode practice" (`publish.py:799-802`) and refuses it under `"merge"` only (`publish.py:295-299`). Under `"none"`, (c) refuses every declared `Depends on` / `Depends on (merged)` / `Stacks on` edge. So a bundle that chains through its target base, with no edge declared, either:
  - shares a wave with its producer and is built before that branch exists, or
  - opens a PR against a branch this run produced.

  The fail-closed clause "a dependency edge in any form not listed is refused" does not catch it, because no edge is declared. The human has to decide whether this is refused (mirror the merge-mode route-2 refusal), allowed (the PR is a draft and nothing merges), or explicitly out of scope.

- NEEDS-HUMAN — **Some cells in the Cases table have no criterion leg.** "Run: dry run / `--no-publish` → nothing folded, no host write" (line 17) and the `Onto branch` cell map to no leg (a)–(g). The `Conflicts with` cell maps to (a), but (a) is written over "independent A and C" and does not assert the later member's base. If these cells are in scope, they need a leg a gate can check. Otherwise the reviewer finds them by hand.

Checked and covered (no finding):
- A leftover `stack-base-tip` is neutralised once the `:236` gate leaves `wave_base` empty: `wave_stacked`/`cut_from_tip` at `publish.py:251,261` stay False, and `read_stack_base_tip` already returns "" without a marker (`publish.py:710`).
- `_uncounted_squash` (`flow.py:997`) and `_others_build_on` (`publish.py:841`) are already gated on `!= "stack"`.
- Edges to offered seed children (`waves.py:104`) fall under the stated default rule ("refused").

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
