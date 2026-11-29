Bash was unavailable in this run (the sandbox failed with `apply-seccomp: … Permission denied`), so this review used only Read, Grep and Glob.

# Plan cases — advisory on issue_782 (same-wave-conflict-refused-at-accept), Plan round 4

Dimensions I enumerated:
- run shape: final wave or not, publish on or off, stack or merge mode, dry run or not, adoption growing `wave_list`;
- the candidate: patched with a target, no `patch.diff` (close marker), empty patch, no usable target, `Onto branch`, own base (#727);
- each sibling: buildable, not buildable, texts fail T4, publish fails, already being held;
- `pre`: the line tip or `<remote>/<base>`;
- check infrastructure;
- the session decision after a refusal: none, accept, tick+accept, iterate-plan, iterate-do, discontinue;
- the bundle's own record files: refusal record, the "offered" marker, the park marker;
- other entry points: a re-run of `pdca flow`, `pdca signoff`, `pdca run`.

The brief has a `Cases:` section that covers most of these cells. It also states a fail-closed rule (brief.md:369-372). Three cells are still unsaid. In two of them the stated rule gives the wrong answer or no answer.

- NEEDS-HUMAN — **A candidate with nothing to publish is unsaid, and the fail-closed rule would refuse it forever.** This covers a close-disposition bundle, one with an empty `patch.diff`, and one with no usable target. The target separates these states:
  - `state.py:360` treats a bundle with only a `CLOSE_MARKER` and no `patch.diff` as past Do.
  - `integrate._has_patch` (`integrate.py:194-197`) and `_targeted` (`:344-352`) drop no-patch and no-target bundles from `_fold_candidates` (`:245-253`).
  - `unpublished` says outright: "A patched bundle with no target is neither" (`integrate.py:264`).

  So the fold never merges such a bundle, and it cannot be in a same-wave conflict. The brief does not say this. Its Definitions build the would-be commit as "its `patch.diff` applied on the ref publish cuts its branch from" (brief.md:100). The Cases section says "The candidate's own would-be commit: `cut_base` None or does not build → refused 'could not complete'" (brief.md:346), and "no usable target" is listed as a `cut_base` None cause (brief.md:76). Read literally, a close or no-change bundle accepted after a same-target sibling has nothing to `git apply`. Under brief.md:369-372 it is then refused "could not complete", and a tick only retries the same failure (e2). The brief should state one line: "a candidate that is not a `_fold_candidates` member (no / empty `patch.diff`, a close marker, no usable target) needs no trial and is accepted as today". It should also say which leg asserts this, or that it is out of scope with today's behaviour kept.

- NEEDS-HUMAN — **The fail-closed rule only covers the trial. It says nothing about the bundle's own record files.** The rule at brief.md:369-372 is worded as "anything not listed that keeps the check from completing". The slice also adds three driver-written records that other paths read:
  - the refusal record (`state.SAME_WAVE_REFUSAL`);
  - the "offered once" marker;
  - the park marker (brief.md:280-283, :314-317, :321-323).

  The brief does not say what happens when one of these is missing, unreadable or malformed. One example is a marker left by a run that crashed between writing the marker and writing §9. Another is a refusal record whose `step` uses the old wording: brief.md:297 rules out migrating it, but does not say whether reading it should fail. Do will invent a policy for each case, and the brief does not decide whether each one fails toward "offer a session" or toward "park". Add one sentence, for example: "an unreadable marker reads as absent (the bundle is offered as today); an unreadable refusal record is ignored and the check re-runs".

- NEEDS-HUMAN — **A parked iterate-plan reached by a path other than `pdca flow` is unsaid.** Leg (i) records `iterate-plan` in §9 but does not archive B (brief.md:206-214). The target maps that §9 outcome to `ITERATE_PLAN`, not `AWAITING_SIGNOFF` (`state.py:26`, `:191`, `:386`), and `ITERATE_PLAN` is not in `HALTED` (`state.py:32`). So between runs a parked B looks like an ordinary iterate-plan bundle to every other entry point.

  The brief covers only "the next `pdca flow` run naming B" (brief.md:212). It also says the marker is "cleared only once the bundle is UNPLANNED at the start of the next run" (brief.md:316-317). Three cells are left open:
  - **(i)** `pdca run B` or `pdca signoff B --iterate-plan` re-opens, re-plans and rebuilds B by hand between flow runs. B then reaches the next flow run as AWAITING_SIGNOFF with the park marker still present, never having been UNPLANNED at a run start. Is it parked again or offered a fresh session?
  - **(ii)** A later `pdca flow` run that does not name B. Does it leave the marker alone?
  - **(iii)** `pdca signoff B --accept` on a parked bundle. §9 is already set, so what does the CLI do?

  Leg (j) covers the standalone re-plan only for a refused bundle, not a parked one. Either say the marker is cleared by any archive to UNPLANNED, whoever does it, or put these paths out of scope with today's behaviour named.

Checked and found covered:
- the run-shape gates (brief.md:21-26, :337-339) match `flow.py:3470-3486`, including `_adopt_split_children` growing `wave_list` after the wave (`flow.py:3421`; the ruled split-during-last-wave follow-up);
- a sibling whose texts fail T4, or whose publish fails after the refusal (`flow.py:3451-3461` → `held_unpushed` `:3486-3493`), is the (k) / 0.62 cell;
- a carried finished id is part of `pre` (#747);
- `pre` with or without a line;
- `Onto branch` and own-base cuts (a4);
- every session decision after a refusal (h–i2, k);
- C6 runs before the check (k, run 2);
- dependency 780 resolves: `dependency-state.json` shows it exists and is COMPLETE, as the Ordering note says.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
