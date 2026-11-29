# Adversarial review — issue 923 (iteration 8)

I tried to break the fix and could not find an input that makes it merge, end a round or
post a reply wrongly. What I did find are four checks that no test pins. You could plant a
bug in any of them and all 57 new tests would still pass. One more item, for the live trial,
is something I could not check offline.

## Findings

- NEEDS-HUMAN [impl] — The exact-suffix rule for "our reply" has no test. In
  `template/src/pdca_harness/merge.py:1057` (`signed = body.endswith(suffix)`), I changed the
  check to `suffix in body`, so any mention of the suffix counts. The whole new file stayed
  green (57/57). Brief C asks for "that exact suffix, not any mention of the sha". The code
  gets this right, but nothing stops a later change from breaking it. Concrete case: the `gh`
  account is often the operator's own login. Say it writes in T1: "I checked
  `(addressed in <sha>)`, but line 14 is still wrong". Today that is correctly held as a
  person's comment. With the planted bug it would be taken as our reply: nothing posted, T1
  resolved, P merged over the human's open objection. Add a leg where the viewer's comment
  holds the suffix mid-body. It should assert no mutation, no merge and the person-hold line.

- NEEDS-HUMAN [impl] — Three smaller checks also survived a planted bug, each with 57/57
  green:
  (1) `merge.py:1176`: a `resolved:<other sha>` status treated as done. Brief C sends any
  unknown status to the default rule, and so does the code, but no test has this status.
  (2) `template/src/pdca_harness/remark_round.py:249`: the threads walked in reverse instead
  of thread-id order. Brief C requires that order, and it decides which thread a failed call
  leaves for the re-run.
  (3) `merge.py:1601`: always dropping `merge_requested` when the round ends. Brief D says
  that after a wait across runs the entry stays beside `ended`. The one test that checks this
  (`template/tests/test_merge_remark_round_resolve.py:1224`) only covers a PR that already
  reads MERGED when the re-run starts. That path never reaches line 1601. Nothing covers a
  re-run whose own wait sees the queue land.
  The cheapest of these to add is (3): a re-run with `merge_requested` set, the PR OPEN at
  first and MERGED after one `_sleep`. Assert both `ended` and `merge_requested`. These are
  small test gaps, not wrong behaviour.

- NEEDS-HUMAN [human] — For the decision-8 live trial (not checked here, so not a refutation):
  `merge.py:1000` asks GitHub for `viewer { login __typename }` before any reply. I think,
  but could not confirm offline, that GitHub refuses that query for a GitHub App
  installation token (such as Actions' `GITHUB_TOKEN`). If so, every published round would
  stop in the reply step with nothing posted, and its dependents would be held. The failure
  is safe (no wrong merge) but would make the feature unusable with that kind of token. Add
  one `gh auth` setup like that to the trial checklist, beside the pending-review case the
  iteration-7 sign-off already lists.

## What I tried and could not refute

- The red→green evidence holds up (`gate-logs/C4-verify.log`). With the production hunks
  reverted, all 57 tests in the new file fail. Each one fails on its own leg's assertions,
  not in the shared setup `_published()`
  (`template/tests/test_merge_remark_round_resolve.py:532-548`), which passes on the
  reverted code. 17 of the failures are at `_refused` (`:625`), 5 at `_ended` (`:639`), and
  the rest at the leg's own assertions. With the fix, I re-ran the file locally: 57 OK. The
  full suite (`gate-logs/T3-suite.log`) shows 3136 OK, with 2 skips.
- A first round opened before wave 0, which no leg covers (`template/src/pdca_harness/flow.py:1896-1916`,
  `_merge_rounds` before wave 0). Run 1 had `remark_rounds = 0`, so P was blocked and the run
  stopped. Run 2 set `remark_rounds = 1`. The step before wave 0 opened round 1, drove it,
  published it, replied on T1 and resolved it, and recorded T2 `declined`. It then merged P,
  wrote `ended`, built Q, and the run exited 0.
- The full success path under `merge_requires = "required"` (`merge.py:2024-2031`). The
  second `gh pr merge` was pinned to the round commit. The round ended, Q built, and the run
  exited 0.
- Planted bugs that the tests did catch: dropping the head check before the merge under
  `"all"` (`merge.py:2015`); dropping the last round commit when round 2 opens
  (`remark_round.py:749`); not adding round passes to the run's total
  (`flow.py:3838`); dropping the date check on a `merge_requested` entry
  (`remark_round.py:199`); and acting on a `replied:<other sha>` thread (`merge.py:1163`).
- The iteration-7 fixes, each checked against its code and test:
  - the two records must name the same PR (`merge.py:1110-1117`, tested at `:1873`);
  - a merged head that is not a commit sha never ends the round (`merge.py:1423-1424`,
    tested at `:1909`);
  - an incomplete `merge_requested` entry gets the "remove it if it is stale" hint
    (`remark_round.py:190-199`, tested at `:1699`);
  - the merge is pinned under `"required"` (`merge.py:2030`, tested at `:1833`, which
    asserts the pin);
  - a CLOSED PR after the merge request never ends the round (tested at `:1952` and
    `:1977`);
  - round passes count against the run's total (tested at `:2009`).
  Each one holds.
- Nothing in `check-gates.json` looks wrongly granted. The C5 gate's "imports the production
  package" is weak by itself. But the tests drive `flow.flow_ids` and `merge.merge_wave` on
  the real git fixture, so they do run the production code.
<!-- pdca:leaf-complete -->
