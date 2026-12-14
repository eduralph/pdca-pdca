# Plan review: issue 1127 / flow-hold-publish-of-do-named-sibling

Checked against the target at bb9d9ec (`origin/main`). The cited lines resolve and say what
the brief claims: `leaves.py:7012-7096`, `:3305-3312`, `:7476-7486`, `:7541`, `:7543-7642`;
`flow.py:330-345`, `:4192-4286`, `:4756-4772`, `:4873-4986`, `:5022-5029`, `:5187`,
`:5373-5382`; `publish.py:158-163`; `act.py:87-94`; `waves.py:136`. The root cause holds up:
the names reach only `_siblings_said`, `DoRefused` keeps only `output`, and on the failure
path `raise err` at `:7642` drops `redirects`. The criterion can be tested as red→green
cells. The findings below are the problems left.

- NEEDS-HUMAN — **The byte-identical criterion cannot be met under `lanes > 1` without a
  second change inside `leaves.py` copy-in.** The criterion says, with no condition, that
  the run "writes nothing into B" and that "B's files (every byte under B) are the same at
  the end of the run as when A's builder finished". With `[driver].lanes` > 1, the pooled
  beat sweep (`flow.py:996-1024`) can have B's own Do running in another lane when A's Do
  names B. That Do's copy-in (`leaves.py:7600-7625`) then writes into B after the naming.
  A filter in `flow.py` cannot stop that write. Only a check of a shared, thread-safe name
  set at copy-in can. The brief calls a `lanes = 2` cell "wanted, not required" and only
  says the names "must be safe to record from lane threads". It never says whether B's
  in-flight copy-in must be refused. The planner should do one of two things. (1) Limit the
  byte-identical clause to `lanes = 1` and say what happens to a Do that is already running
  in another lane. (2) Make the copy-in refusal part of the scope and add a required cell
  for it.

- NEEDS-HUMAN — **Cell (d) conflicts with cell (k) and the fail-closed rule.** Cell (d)
  says that when the root is named "not checked", "every other bundle of the run **not yet
  pushed** is held". In the root case, bundles pushed in earlier waves are named too
  (`leaves.py:7046-7052` returns `[root]`, which covers every bundle). Cell (k) says a named
  bundle that was already pushed "is not handed to any later wave's stack fold". As (d) is
  written, earlier-pushed bundles stay eligible for later folds (`flow.py:4983-4986`
  `_fold_lines(... accepted ...)`) after the root has been named untrusted. (d) also does
  not say whether out-of-run prerequisites under the root (cell (j)'s case) hold their
  in-run dependents. The planner should restate (d) as: every bundle under the root,
  whether pushed or not, in the run or not, is treated as named, with (k)'s "the push
  stands, no later fold" rule. Otherwise Check will be testing against two different
  rules.

- NEEDS-HUMAN — **The prerequisite edge kinds are under-specified.** Cells (f) and (j)
  cover only `Depends on` and `Stacks on`. `waves.py` also schedules `Depends on (merged)`
  (comment at about `waves.py:131-133`: "an archived (completed/) prereq satisfies Depends
  on / Depends on (merged) (#171)"). The fail-closed rule may cover it, but no cell does. A
  Do that hand-builds the dependents set from two edge kinds would pass every required
  cell. The planner should add a `Depends on (merged)` sub-cell to (f) or (j), or state that
  the hold follows every dependency edge `waves` scheduled with.

- NEEDS-HUMAN — **The Falsifiability evidence is stronger than it says.** The red claim is
  "established by execution ... attempt v4's module of the same name ran 29 FAIL / 1 pass".
  The v4 module did not have cells (h1)-(h7), (i), (j), (k) or (l). The Re-plan record says
  these were added after v4 (items 1, 3 and 4). So the execution evidence covers the v4
  cells only. Red for the new cells rests on code reading. The planner should reword this
  as "established for the v4 cells; the new cells' red is argued from code". The C4 gate
  should then be relied on to show that each new cell actually goes red, especially (h6),
  (k) and (l), whose offline faking of command-mode publish and the fold is the harder
  part.

- NEEDS-HUMAN — **The scope is much wider than the tracker's ask, and that was decided, not
  hidden. It is recorded here so sign-off sees it.** The issue asks only: "in a flow run,
  skip publishing (and hold, with a reason) any bundle a Do in that run named as changed".
  The brief adds three things: holding B from build, iterate, settle, sign-off, the
  same-wave check and split adoption (h1-h7); holding the dependents of out-of-run
  prerequisites (j); and suppressing the Act trigger (l). The Act suppression is a separate
  behaviour change to `_maybe_run_act` (`flow.py:5022-5024`). It also does not close the
  exposure it targets: `act.frozen_bundles` (`act.py:87-94`) will still read B as frozen
  material on the next `pdca act` or the next due run. The brief's own doc amendment should
  say that, next to the `pdca publish` warning. The human confirmed this scope at the v4
  sign-off and at Plan on 2026-12-13, so this is not a request to reopen it.

I tried to fault the root-cause framing, the target and branch, and the prior-attempt
handling, and could not. `Repo + branch target` is `main` at bb9d9ec, which matches the
target checkout. No `Depends on` or `Stacks on` is declared and no `dependency-state.json`
is present. The v4 crash (an unconditional `waves.conflict_map` over a garbled brief) is
carried forward correctly as a "do not repeat" item and as cell (i).
<!-- pdca:leaf-complete -->
