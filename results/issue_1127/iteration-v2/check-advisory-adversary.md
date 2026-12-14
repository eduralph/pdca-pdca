# Adversarial review — issue 1127 (flow-hold-publish-of-do-named-sibling)

Lens: refute the red→green evidence and the verdict, and find an input that breaks the fix.
All `path:line` refs are to the patched tree at `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [impl] — **A named bundle is still signed off, auto-iterated and settled in the same wave, and the run writes an accept into it (P2).** `_drive_wave` drops a named bundle only from `_build_all` (`template/src/pdca_harness/flow.py:4242-4243`). Three loops later in the same pass still walk the whole `wave`, all before `_hold_named` (`flow.py:5080`): the auto-iterate loop (`flow.py:4253-4256`), the settle loop (`flow.py:4264-4277`), and the sign-off `pending` list (`flow.py:4281-4283`), which is fed into `_apply_recorded_decision` / `run_signoff_batch` (`flow.py:4318-4340`). **Failing case, run as a probe on the patched tree:** A and B are in one wave. A's unconfined builder plants into B a `patch.diff`, a passing `check-gates.json`, a `SUMMARY.md` with `## 6. NEEDS-HUMAN` / `- (none)` and an empty §9 (so B reads AWAITING_SIGNOFF), and a `signoff-decision` file reading `accept`. The sign-off leaf is in command mode. The run opens no session. It prints `flow: issue_2 — applied the 'accept' sign-off decision already recorded in the bundle; no new session`. It writes `- Outcome: merged-wider` / `- By / date: T / 2026-12-13` into B's §9 through `signoff.record` (`flow.py:222`) and deletes the planted `signoff-decision` (`flow.py:242`). Only then does it print B's hold line, which says "must not be trusted… Check it by hand (what each named path is…)". B ends COMPLETE with a sign-off that names the operator and that this run wrote, so the next `pdca flow` / `pdca publish` publishes it. With the stub sign-off, `_stub_signoff` does the same with no planted file: it ticks every §6 box and records the accept. A planted `iterate-plan` reaches `driver.run_issue` (`flow.py:252-253`), which archives the named bundle's files. This contradicts the patch's own claims: "Such a bundle is driven no further in that wave" (`flow.py:4568`), "it is driven no further in this run" (`flow.py:4235`), and the brief's out-of-scope rule "nothing is written there". This is the round-1 finding class (the hold is taken only after `_drive_wave`), now closed for the build beat only. **Fix:** add `not _named_by_a_do(cfg, d)` to all three loops. Add a cell in which B reads AWAITING_SIGNOFF and carries a planted `signoff-decision`. It should assert that no decision is applied and that B's `SUMMARY.md` bytes do not change.

- NEEDS-HUMAN [human] — **A bundle pushed in an earlier wave and named later is still handed to every later fold.** `_hold_named` skips any bundle in `pushed` (`flow.py:4594`). Such a B stays in `accepted` and goes into each later stack fold (`flow.py:5188-5191`). The fold reads B's `publish.json` again each time (`integrate.py:263`, `_published_ref`). It merges the tip of whatever branch that record names, as long as the tip extends the head the run carried (`integrate.py:1583-1606`). So if A's builder rewrites B's `publish.json`, which #1038 then names, that record steers a later fold. The brief scopes out "already published… it cannot be unpublished", and `docs/04-do.md:1060-1061` gives the reason as "that push cannot be taken back". But leaving B out of *later* folds would not take a push back, and the brief's invariant lists "folded". This is from code reading only and was not run: it needs a real push. An unconfined builder that can push could also push onto B's branch directly, which #1038 cannot see, so this closes only part of that gap. The human decides whether this needs a follow-up issue.

## Refutation attempts that failed (evidence holds)

- **Red→green, run again locally** on a copy of `$PDCA_TARGET/template`. Green: 16/16. Red, with `flow.py`, `leaves.py` and `config.py` restored from HEAD: 15 F, and only the control `Control.test_a_complete_set_no_do_named_is_still_published` passes. This matches `gate-logs/C4-verify.log`. Restoring **only** `leaves.py` also turns the same 15 red, so cell (c) cannot go green from a `flow.py` filter alone, as the brief requires.
- **Can the tests fail?** I removed each guard one at a time, and each removal turned at least one test red:
  - the fold filter `flow.py:5191`
  - the `_advance_one` skip `:954`
  - `named_partners` `:1308`
  - the named-deps block `:1318`
  - the no-PR filter `:5250`
  - the `_build_all` filter `:4243`
  - the wave filter `:4934`
  - the before-retry hand-off `leaves.py:7494`
  - the `finally` hand-off `leaves.py:7557`, which turned 14 red
  - handing names over only on the copy-in path, which turned (c) red

  The tests run the real `_drive_and_act`, the real Do, and the real retry wrapper for (b). None of them is a tautology.
- **Control (g)** plants the same bytes before A's sibling record is taken, and stays published. So the hold depends only on whether a Do of the run named the bundle.
- **`[driver].lanes = 2` probe**, same wave: B is not published, and both bundles are held. This is the fail-closed behaviour the brief accepts.
- **Ways the hold could be lost that I checked and found none:**
  - No `dataclasses.replace` / `copy` / `deepcopy` of `Config` would drop the `init=False` field `do_named`.
  - `_drive_and_act` runs once per `flow_ids` / `flow_batch` (`flow.py:5451`, `:5630`), so no new `_DoNamed` starts partway through a run.
  - `_drop_builder_tmp` never raises (`leaves.py:6442`), so the `finally` always reaches `_hand_named`.
  - `cli._results_rc` handles the new `"untrusted"` reason like any other hold (`cli.py:800-805`): exit 3, or 1 for a bundle that does not read COMPLETE.
- **Minor, no action:** in the single-wave cells (a)–(c), the `folded` / `merged` assertions in `_held` cannot fail, because no fold or merge runs after the last wave (`flow.py:5130`). The fold and merge legs are pinned by other cells instead (`AfterAPublishThatOnlyTried`, `ADependentOfIt.test_merge_mode`). The fold-filter mutation above confirms this.

<!-- pdca:leaf-complete -->
