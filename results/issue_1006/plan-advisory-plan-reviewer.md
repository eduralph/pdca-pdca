# Plan review — issue 1006 / operator-allow-read-checked-against-read-denies

I tried to fault the root cause, the target and the scope, and could not. The brief's citations all match `3047b92`:
- `_carry_operator_denies` passes only `filesystem["denyRead"]` (`leaf_confine.py:847`).
- The comparison is at `:814-815`.
- `_PROC_READ_DENY` is defined at `:233` and seeded only into `reads` (`:671`), never into `denyRead`. The comment at `:227-232` explains why.

This matches the issue body: "checked only against the harness's sandbox `denyRead` … not against its Read-tool denies such as `Read(//proc/**)`". The issue cites `leaves.py:3739`, which is out of date since the #1196 move, and the brief correctly re-cites it. There is one spawn site (`:1276`), and the review and advisory leaves both reach it, as the existing cell's loop shows (`test_driver_slice.py:2490`). The plan seed (`:1368`) does not carry operator denies, so it is rightly out of scope. There are no `Depends on` ids and no `dependency-state.json`. The scope is one comparison plus one docs sentence (`docs/05-check.md:1101-1108`).

The faults below are in the success criterion.

- NEEDS-HUMAN — **Criterion (b) cannot tell a general fix from a `/proc`-only special case, although the brief says it does.** The brief says (b) shows "the rule is general, not a `/proc` special case" by patching `leaf_confine._PROC_READ_DENY`. That constant is the very value a special-case fix would read. Take an implementation that strips `_PROC_READ_DENY` to a path and appends it to the `harness` list at `:847`. It never looks at `policy["permissions"]["deny"]`, yet it passes (b), because `:671` reads the patched global at call time. The invariant the brief restores is "by ANY channel it writes … Read-tool rule". To test that, (b) must add a harness Read rule that is *not* `_PROC_READ_DENY` and is not covered by `denyRead`. One way: put an extra `Read(//srv/harness-only/**)` into `policy["permissions"]["deny"]` before calling `_carry_operator_denies`. Another: have the cell assert that the comparison uses the seeded `permissions.deny`. As written, (b) gives a false sense of generality.

- NEEDS-HUMAN — **Some (a)/(b) cells can be green on the unpatched tree unless each cell states the operator `denyRead` it depends on.** An allow is carried only if it lies under the operator's own `denyRead` with `..` folded, in its *as-written* spelling (`_at_or_under(folded, anchors)`, `:812-813`). The anchors are spellings of the operator's deny paths (`:803-806`), not of the allow's link targets.
  - The symlink cell in (a), "a path through a symlink to `/proc`", fails that check under `denyRead: ["/proc"]` alone: `~/p/self` does not lie under `/proc` as written. So it is already dropped on `main`, for the wrong reason.
  - The Repro instruction says only "the `denyRead` / `allowRead` pair above", which is `["/proc"]`.
  - The same applies to (b): it never says the operator denies `/srv/harness-only`. Without that, both (b) allows are dropped on `main` as "outside your own denyRead".

  The brief claims "(a) and (b) fail on the unpatched tree". That holds per cell only if each one names its anchoring deny: `~` (or the link's parent) for the symlink cell, and `/srv/harness-only` for (b). Each RED should also be checked per cell, not as a group. The `/srv/ro/../../proc/1` cell is fine, because it folds under `/proc`. Note that the stderr assertion ("named on stderr in the existing NOT carried line") passes for both reasons for dropping, so it cannot catch this.

- NEEDS-HUMAN — **The wildcard case rests on an assumption that nothing checks.** The brief's Cases say every wildcard harness Read rule (`:607`, `_CLAUDE_PROJECT_DENIES`) "lies inside a config dir already in `denyRead`", so the allow is "dropped by that entry already". That matches `:682-683`, which adds every config-dir spelling to `deny_read`. But `_reaches` (`:~`, docstring "``?``, the one wildcard") treats `*` literally. So a fix that feeds those rules to `_meets` unchanged is correct only because of that coverage. Since the brief says "Do not weaken this", it should either require a cell (or an assertion in the code) that every harness Read rule containing `*` lies under a harness `denyRead` entry, or tell Do to strip from `**`/`*` onward before comparing. Otherwise, a later change to how config dirs are denied silently reopens this bug class, and nothing in (a)–(c) catches it.

<!-- pdca:leaf-complete -->
