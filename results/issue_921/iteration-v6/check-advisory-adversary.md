# Adversarial review — issue #921, build 6

Scope: the four fixes the iteration-5 sign-off asked for (merge-commit provenance, `path:line` hold boundaries, line-break escaping in the reply plan, the "PR head moved" way-out), plus what they touch. I re-ran the bundle test at `$PDCA_TARGET` (55 OK) and broke each fix in a sandbox copy to see whether its test goes red.

## Findings

- NEEDS-HUMAN [impl] — **A moved (or unreadable) PR head makes auto-iterate rebuild the round for nothing, then sends the human the wrong advice.** `template/src/pdca_harness/gates.py:574-577` reports the head check as `result="fail"` with `element=chk.get("tier")` (`C4`). `template/src/pdca_harness/assemble.py:804` therefore tags it IMPL. A rebuild cannot fix it: nothing in this child re-pins, so every rebuild lands on the same `pinned_head` and fails the same way. Probe: the head-moved scenario from `test_a_pr_head_moved_before_check_fails_the_verifier_naming_both_commits`, run with `cfg.auto_iterate = True`, `max_auto_iters = 3`, `max_passes = 6`. Result: 3 round builds, new archives `iteration-v2/` and `iteration-v3/`, `auto-iterate.json` = `{"count": 2}`, and stderr shows `auto-iterate 1/3` and `2/3`, each with the same `PR head moved` line. After that the size backstop fires ("2 round(s) already spent") and tells the human to answer `iterate-plan` and `pdca split`. That contradicts the "discontinue it" way out that fix 4 added (`template/src/pdca_harness/remark_round.py:652-656`). "PR head unreadable" (branch deleted after a hand merge, or offline) takes the same path. Fix: report a failed round head check as a HUMAN item, for example as `unverifiable` or with an element that maps to HUMAN, so auto-iterate declines it. Add a test with `auto_iterate` on that asserts one round build and no size-backstop line.
- NEEDS-HUMAN [human] — **The way-out text "discontinue it … and re-run" leads to a re-run that changes nothing in this child.** See `template/src/pdca_harness/remark_round.py:653-654` and `docs/07-crosscutting.md:1137`. Probe: head moved, round signed `discontinue`, then `flow [P, Q]` again. Naming Q is refused before any run ("declared dependency '50' is neither in this batch nor an existing COMPLETE bundle", which `cli.py:674` turns into a refusal). Naming P alone prints "already terminal (DISCONTINUED), skipped" plus the round line (the existing `test_m_a_discontinued_round_is_named_and_held_on_a_later_run`). No new round opens on the new head, and the record stays live, so P and its dependents stay held. The human asked for this exact wording and deferred "what ends a discontinued round's hold" to §10. So this is a wording call, not a defect: either keep "re-run" knowing it only reprints the hold, or say plainly that the PR is now the human's to finish by hand until #922/#923.

## Attempted refutations that did not land

- **Each fix's test can fail.** I broke each fix in a sandbox copy of the patched tree:
  - Disabling `_not_a_clean_merge` (`remark_round.py:289-293`) turns both `test_r_a_merge_on_the_pr_head_*` tests red, while `test_r_a_head_the_merge_step_brought_up_to_date_still_opens_a_round` stays green.
  - Making `_shown` (`:891`) a no-op turns `test_k_a_reply_cannot_start_a_line_of_its_own_in_summary` red.
  - Dropping the lookahead or the lookbehind in `_held` (`:816`) turns `test_d_…` red at its new `a.py:120` / `src/a.py:12` rows.
  - Dropping "this round is out of date" (`:652`) turns `test_a_pr_head_moved_…` red.

  The C4 gate's red leg reverts the whole production change, so on its own it does not prove these four tests were red before this round's fixes. These mutations cover that gap.
- **Ways around the provenance check** (`remark_round.py:278-327`). None got through:
  - A one-parent commit on top (a committed suggestion, or an empty CI re-trigger) is caught by `:283`.
  - A merge that brings in another branch has that branch's commits listed as non-merges.
  - `-s ours` merges and merges with an edit fail `tree != clean` (`:323`).
  - A conflict resolved by hand exits 1 from `merge-tree` (`:309`).
  - An octopus merge is refused (`:305`).
  - Parent order does not matter for a clean merge.
  - The base ref it excludes is fresh, because `merge._base_read` / `_wait_for_update` fetch `base_remote` just before the update lands (`merge.py:447`, `:486`).

  One trade-off: an empty "re-run CI" commit is refused too. That fails closed, and it matches the human's iteration-4 instruction to refuse any commit the run did not push.
- **The test's publish stand-in matches production.** It is a parallel copy (`test_merge_remark_round_open.py:328-348` replaces `flow._publish_bundle`). The provenance check depends on its main assumption, that `refs/heads/<branch>` in the target checkout is the pushed commit. Production publish does the same thing: `checkout -B` then commit then `push --force-with-lease`, in `_checkout_path(cfg, repo_spec)` (`publish.py:311-331`, `:256`), the same checkout `remark_round._checkout` reads. No mismatch found.
- **Escape coverage** (`remark_round.py:95`). The character class matches exactly the 10 characters that `str.splitlines` breaks on (checked against every code point). The test uses U+2028, U+2029 and `\x85`. `signoff._section_span` is purely line-based, with no fence or comment handling, so a backtick or `<!--` in a mid-line reply cannot hide a heading. T4 (`:911`) rejects the same characters.
- **The 7 tests that pass before the fix** (`f_*`, `j_*`, `p_*`) all assert that no round opens. They guard against over-triggering, not the feature, so passing before the fix is expected.

Gates: C4, T2 and T3 logs are clean (3036 driver tests OK, 2 skipped; the root suite OK). T4 was deferred because no PR body has been drafted yet; the round's reply check runs through `pdca contribcheck` and is covered by `test_k_*`.

<!-- pdca:leaf-complete -->
