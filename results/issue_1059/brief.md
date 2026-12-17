# Brief — issue 1059 / leaves-safety-modules

> The Plan artifact (docs 02 §PLAN). Human-authored. Do reads ONLY this file.
> This is the PARENT of a split (human decision at Plan, 2026-12-15): it is not built as
> one cycle. `split-proposal.md` beside it carries the three children; `pdca split 1059
> --accept` files them as sub-issues and materialises their bundles.

- **Slug:** leaves-safety-modules
- **Defect:** `template/src/pdca_harness/leaves.py` is 11,797 lines on `origin/main`
  (`3192c44`); the issue measured 8,057, and #505 measured ~3.3k on 2026-10-22. Most of the
  growth is safety and confinement code in the same module as the prompts and beat entry
  points, so a credential deny and a prompt edit land in one file. A security-relevant
  change can't be reviewed or tested as a unit, the open `area:leaves` fixes conflict with
  each other, and every `copier update` rewrites one 12k-line file. Measured clusters on
  `origin/main` (see `split-proposal.md` for the per-child cuts):
  - publisher copy and env scrubbing: `leaves.py:11125-11621`, ~500 lines;
  - review/advisory/plan-advisory leaf confinement: `leaves.py:8066-9435`, ~1,370 lines;
  - Do input hold/copy-in/bundle audit: `leaves.py:3379-4518`;
  - git-link safety: `leaves.py:4519-5527`. These two Do-side blocks total ~2,150 lines.
- **Success criterion:** each child's own criterion (`split-proposal.md`). The parent is
  done when its three children are: each named cluster lives in its own module, with
  `leaves` importing it and never the reverse, and both suites pass. Existing tests change
  only where a `mock.patch` target follows a moved symbol.
- **Falsifiability:** per child. Each child names a NEW boundary test under
  `template/tests/` that is red on `origin/main` (the module does not exist, and `leaves.py`
  still defines the symbols) and green after. C4 (`engine/scripts/run-verify.sh`) earns that
  red because it reverts the production hunks (the new module and the `leaves.py` cut) and
  keeps the test.
- **Invariant to restore:** the security-relevant confinement code of the leaves sits in
  modules of its own that a reviewer can read and test without the leaf logic. The
  dependency runs one way: `leaves` → the safety modules, never back, eagerly or lazily.
  Source: #505 §1 ("break the import cycles … extract the shared low-level pieces"), and
  target AGENTS.md § Review rubric (one change per PR, reviewable as a unit).
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Ordering note:** split into three children (human decision, 2026-12-15), because one
  Do cannot move ~4k lines across 276 test patch sites on `leaves`. All three children edit
  `leaves.py` (its import block and their own cut regions), so they declare `Conflicts with`
  one another and land in separate waves. #1076 depends on child 1 (the publisher-copy
  module is the light home `sweep` needs). The parent itself builds nothing. Not split out, and left to #711 (LeafRunner) / #716 (roles as
  data):
  - the invocation core (`_invoke`, retry, memory cap, residue harvest, `leaves.py:347-1627`);
  - the builder launch/settings block (`leaves.py:5528-6729`), which depends on both the
    child-2 and child-3 code;
  - the sibling put-back (`leaves.py:6730-7319`);
  - the prompts.

  `flow.py` (5,475 lines) is out of scope.
- **Surfaces:** data
- **Difficulty:** high
- **Scope:** move the publisher-copy, leaf-confinement and Do-input-safety clusters out of
  `leaves.py` into their own modules, with no behaviour change (per child) / out of scope:
  the invocation core, builder launch, sibling put-back, prompts (#711/#716), `flow.py`, any
  behaviour or message change, and any fix to the open `area:leaves` bugs.
- **Cases:** none: one path (a no-behaviour-change move; each child's criterion carries
  the test-seam rule).
- **Repro instruction:** `git -C ../pdca-harness show origin/main:template/src/pdca_harness/leaves.py | wc -l`
  → 11797.
- **External dependencies:** none
- **Test file:** per child (see `split-proposal.md`).
- **Citations expected:** Do must cite path:line on the target branch for every change.
- **Prior-art check (triage cycles):**
  - Merged history, `git -C ../pdca-harness log --oneline origin/main -- template/src/pdca_harness/leaves.py`:
    208 commits. Grepping for split/extract/move/refactor finds only the `pdca split`
    feature commits (`a022aeb`, `b743081`, …), none that restructure the module.
  - Closed-unmerged PRs touching `leaves.py`/`sweep.py`/`integrate.py`/`doctor.py`
    (INTEGRATION §5 command): 1088, 983, 975, 967, 648, 639, 600, 599, 598. All are
    behaviour fixes; none extracts a module.
  - Open PRs: none.
  - Plan of record: #505 §1 (open, Milestone 0.70.0) proposes the split; #711/#716 (open)
    take the invocation core and the prompts.
- **Supersedes:** none
- **Disposition hint:** likely-fix

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a
draft PR MAY happen during the cycle (useful for CI feedback). The PR MUST NOT be
marked ready before sign-off accepts.
