# Advisory code review: issue #1201 (draft proposal 0010)

Lens: correctness defects the patch introduces, plus reuse and simplification. The patch
changes docs only: a new draft, `docs/design/proposals/draft/0010-installable-package-instance.md`,
and one index row in `docs/design/proposals/README.md:29`. So "correctness" here means two
things. First, every cited path:line must be true. Second, the decisions must not contradict
each other.

**Result: no P0 or P1 findings, so nothing is tagged `[impl]`.**

- I spot-checked about 50 of the cited `path:line` claims against the target. Every one
  holds. The checked citations include:
  - the `leaves.py` lines 150-157, 2216, 3133-3135, 5447-5450, 8066-8081, 1837-1839, 3001
    and 11714;
  - `config.py:536-539`, `:903`, `:975-976` and `:1038-1046`, plus `cli.py:28-40` and
    `guard.py:56`;
  - `copier.yml` lines 13, 33-54 and 65-69;
  - every `docs/10-upgrading-an-instance.md` line the draft cites;
  - ADR-0007:27-30, ADR-0008:21-22, ADR-0016:27 and :34-36, and ADR-0018:4 and :36-38;
  - Q7 and Q10 at `docs/design/architecture/10-quality-risks-glossary.md:26` and `:29`.

  The draft also cites 0009 by section. Those labels all exist in
  `docs/design/proposals/draft/0009-installable-package.md`: "Package identity" at :69,
  "Item 4" at :76, "Fitness to purpose" at :170, "Item 5" at :187 (suites 2 and 3 at
  :205-214), "Wheel contents" at :317, "Instance surface" at :348, and alternative (c) at
  :379.
- The classification table covers every entry that `git ls-tree HEAD template/` lists on
  this base, plus the full contents of `template/.claude/`, `template/scripts/` and
  `template/docs/`. None is missing.
- The fixes from rounds 1 and 2 are consistent with the rest of the draft:
  - Overlays now cover three surfaces, artifact templates included (`:54-65`).
  - Answers live in a separate answers record, so migration leaves `pdca.toml`
    byte-identical (`:170-179`, `:261-262`).
  - `AGENTS.md` and the interactive wrappers are written whatever the families (`:113-121`,
    `:138`).
  - The drift invariant (`:181-195`) now has three inputs: the package version, the answers
    and the overlays. `pdca.toml` routing is no longer one of them.

  I found no remaining case where one stated invariant is broken by another decision in the
  draft.
- P3 (deferred to implementation): the `.claude/agents/*.md` row is classed P
  (`docs/design/proposals/draft/0010-installable-package-instance.md:129`), but the rule at
  `:160-161` makes an agent the instance adds under `.claude/agents/` instance-owned (I). The
  text resolves this, but the row would be clearer as "every shipped wrapper".
- P2 (deferred to implementation): `README.md` is classed I as "the instance repository's own
  scaffolding" (`docs/design/proposals/draft/0010-installable-package-instance.md:140`).
  However, `template/README.md.jinja:44-46`, `:108-110` is harness-usage text built on
  `make install`, `make setup` and `sudo make sandbox-install`. Migration leaves every
  I file byte-identical (`:261`, `:398`) and removes the `Makefile` (D, `:141`). A migrated
  instance's README would therefore document commands that no longer exist. Separately,
  whatever skeleton `pdca init` writes would never follow the package again. This concerns
  how the skeleton is written, not a decision, so per the brief's severity rule it gets no
  tag.

Nothing to report on the reuse and simplification lens: the change is prose and an index
row, with no code. The gate evidence agrees:
- `host-ci-docs` and `T2-docs` pass, so the link to 0009 and the index row resolve.
- C4 reports unverifiable (exit 77) by design for a docs-only change (`brief.md`
  "Falsifiability").
- T4 is deferred to publish.

<!-- pdca:leaf-complete -->
