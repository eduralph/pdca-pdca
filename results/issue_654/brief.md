# Brief — issue 654 / stack-refresh-continued-line-onto-current-base

> The Plan artifact (docs 02 §PLAN). Re-plan after three rejected build rounds
> (`iteration-v1..v3/`). This parent is SPLIT at Plan: the work ships as two children,
> drafted in `split-proposal.md` and filed by `pdca split 654 --accept`. The parent
> itself is not built. Do reads ONLY the children's `brief.md`.

- **Slug:** stack-refresh-continued-line-onto-current-base
- **Defect:** When a re-issued stack-mode run's pre-wave carry (`flow._carry_finished`, `template/src/pdca_harness/flow.py:1797`) continues the integration line an earlier run left on origin (#646), the line keeps the base it was cut from (`docs/07-crosscutting.md:949-951`: "the line does not follow the base"). After a gap, dependents build on an old `main`. Since #655 a dependent whose prerequisite merged into the base after the line was cut is held (`flow.py:933-942`), and the only way out is to delete the line on origin by hand (`docs/07-crosscutting.md:955-958`), which throws away the line's fold history.
- **Success criterion:** Both children COMPLETE and merged, in order: child-1 (the carry merges the current base into a continued line before wave 0, append-only, with a fallback to today's behaviour and one warning when the merge cannot be kept; the #655 hold text and docs updated) and child-2 (the refresh's work-preservation guard judges per line, attributed by `git blame` to the bundles' own commits, refusing more often rather than ever losing a bundle's line silently). Each child's own criterion is binding for its bundle; this parent has no test of its own.
- **Falsifiability:** Per child. Both go RED on the offline real-git fixture `StackFoldGit` (`template/tests/test_integrate_stack_bases.py:126`, a bare `origin` plus a checkout, `gh` stubbed), the way `template/tests/test_flow_merged_prereq_on_line.py:315-330` drives a continued line today.
- **Invariant to restore:** A dependent is built on a base that has every prerequisite's merged work AND every line a bundle of the batch put on the integration line — never on a base that lost one of them silently. Source: the #623 rule in `integrate.py:1537-1546` ("Not building the next wave on a line without that work") and the #655 rule in `flow.py:933-936` ("not built on a base missing them"). Where the two cannot both hold (the base merge would remove a bundle's line), the run keeps the bundle's line, says so, and leaves the base stale — the round-3 sign-off's "refuse more often" policy (`iteration-v3/SUMMARY.md` §9).
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Depends on:** none
- **Conflicts with:** 782, 843, 844, 740
- **Ordering note:** The children carry the real scheduling: child-2 `Depends on` child-1. Outside this split, 782, 843, 844 and 740 are PLANNED bundles whose briefs edit `flow.py`'s carry / wave code, `integrate.py` or the stack-mode section of `docs/07-crosscutting.md`; none builds on this one, so they are conflicts, not dependencies. 626 (COMPLETE) and 464 (split) from the v3 brief are dropped.
- **Surfaces:** data
- **Difficulty:** high
- **Scope:** See `split-proposal.md`. Decisions fixed here, for both children: (1) option A — refresh by an append-only merge of `<base_remote>/<base>` into the line; not a rebase, not a delete command. (2) The refresh runs whenever the carry continues a line found on origin, not only when a #655 hold would fire. (3) The guard refuses more often: a base merge that removes a line a bundle put on the line is dropped with a warning, even when the base edited that line on purpose; a false alarm costs one look, a silent loss costs a feature the operator believes shipped. (4) Option B (a `pdca` command that deletes a stale line) is NOT built here: file it as a follow-up issue at publish. / out of scope: refreshing a line between waves; merge mode (no line); the first fold of a run the carry did not use (it starts fresh, `integrate.py:602-603`); how lines are named or keyed (#591); the `line` carry hint for a foreign commit on the line (`flow.py:1454-1455`, `flow.py:1897-1905`), which no base merge can clear; a retry of a refused push; rename detection.
- **Cases:** Enumerated per child in `split-proposal.md` (each child's `Cases:` field ends with its own fail-closed default).
- **Repro instruction:** `template/tests/test_flow_merged_prereq_on_line.py:315-330` — after the first run holds D, the middle `_run([d], ["W", "D"])` with the line still on origin holds D again (`_held("does not have that merge", "may continue it")`) and leaves the line at `old`. Today that is the pinned behaviour; child-1 makes that re-run build D.
- **External dependencies:** none
- **Test file:** per child (`template/tests/test_flow_continued_line_refresh.py`, `template/tests/test_flow_continued_line_refresh_guard.py`), both new.
- **Citations expected:** per child.
- **Prior-art check (triage cycles):** `git -C ../pdca-harness log --oneline origin/main -n 30 -- template/src/pdca_harness/flow.py template/src/pdca_harness/integrate.py docs/07-crosscutting.md` → #646 carry, #655 hold, #626 squash naming, #727/#728/#729/#738/#747/#748 holds, #737 ("stop holding a bundle for a merge its own base already has"); nothing refreshes a continued line. `gh pr list --state open` (2026-11-02): no open PR touches those three paths. `gh pr list --state closed --search "is:unmerged closed:>=2026-10-20"`: none touches them. The v3 brief's closed-unmerged set (#637-639, #648-649, #598-600) was carried by #657/#615, none attempts this. Result: no prior art.
- **Supersedes:** `docs/07-crosscutting.md:949-958` ("the line does not follow the base … once the run ends, delete that line on origin, then re-run") and the hold text at `flow.py:939-942` — both rewritten by child-1's patch. PR #648's "Known limits" entry (pdca-pdca `results/issue_646`) recorded the stale base as accepted; the new ruling is this brief and the tracker comment child-1 posts at publish.
- **Disposition hint:** likely-fix (split at Plan — `split-proposal.md`; the driver marks this parent `split` at `--accept`)

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a
draft PR MAY happen during the cycle (useful for CI feedback). The PR MUST NOT be
marked ready before sign-off accepts.
