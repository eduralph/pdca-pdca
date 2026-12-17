# Advisory code review — issue 1201 (proposal 0010, round 4)

Lenses: correctness defects the patch introduces, and reuse or simplification. The patch is
docs only: a new `docs/design/proposals/draft/0010-installable-package-instance.md` and one
index row in `docs/design/proposals/README.md`. For a document, "correctness" means two
things: every cited `path:line` holds on the target, and the document does not contradict
itself in a way the brief grades P0 or P1.

## Verdict

**Clean on both lenses. I found no P0 or P1 defect introduced by this round.** Nothing here
is tagged `[impl]`, and nothing here needs a rebuild.

## What I verified on `$PDCA_TARGET`

- **Citations.** I spot-checked about 60 of the draft's `path:line` citations and every one
  resolves to the claimed content. They include:
  - `leaves.py:150-157`, `:2216`, `:3133-3135`, `:5447-5450`, `:6175-6180`, `:8066-8081`,
    `:1837-1839`, `:3001` and `:11714`;
  - `guard.py:56-59`, `gates.py:243` and `:1048`, `config.py:536-539`, `:903`, `:975-976`
    and `:1038-1046`, `cli.py:28-40`, `doctor.py:1126-1130`, `families.py:10-16`;
  - `copier.yml:33-54`, `:65-69`, `:90-93` and `:237-239`;
  - `template/pdca.toml.jinja:26`, `:446-448`, `:509`, `:649-651`, `:740-790`, `:1136` and
    `:1228`;
  - `template/Makefile:16`, `:24-25`, `:53-61` and `:85-95`;
  - `test_builder_sandbox_claude.py:1070-1071` and `:1230-1232`;
  - `docs/10-upgrading-an-instance.md:5-8`, `:34-39`, `:47-58`, `:116-120`, `:147` and
    `:167-171`;
  - ADR-0007 `:27-30`, ADR-0008 `:21-22`, ADR-0016 `:27` and `:34-36`, ADR-0018 `:4` and
    `:36-38`;
  - `docs/design/architecture/10-quality-risks-glossary.md:26` and `:29` (Q7 and Q10).
- **Classification coverage.** The table at
  `docs/design/proposals/draft/0010-installable-package-instance.md:145-176` covers every
  top-level entry of `template/` and every entry under `template/.claude/`,
  `template/scripts/` and `template/docs/` on this base. That includes `.claude/commands/`,
  `.secret-guard/`, `scripts/checks/`, `scripts/install.ps1` and the answers-file template.
- **0009 cross-references.** The sections cited by name exist in
  `docs/design/proposals/draft/0009-installable-package.md`: "Core decision" `:47`, "Item 4"
  `:76`, "Item 5" `:187`, "Wheel contents" `:317`, "Constraints this design keeps" `:327`,
  "Instance surface" `:348`, alternative (c) in "Alternatives considered" `:379` and
  "Security impact" `:419`. The item-by-item constraints in 0009's `:348-368` are restated
  faithfully.
- **Gate evidence.** `gate-logs/host-ci-docs.log` reports that lint and the site link audit
  are clean, which covers the relative link to `0009-installable-package.md`. The index row
  sits directly after the 0009 row (`docs/design/proposals/README.md:29`).

## Advisory notes (no rebuild; the brief defers P2 and P3)

- P3 (wording) — `docs/design/proposals/draft/0010-installable-package-instance.md:111-113`
  says `init` and `sync` "write only instance assets shipped in its wheel", which restates
  0009's Item 2 constraint (`0009-installable-package.md:360-361`). But `:190` also has
  `init` write the **answers record**. The record is generated from the operator's answers
  and is not a shipped asset. The draft can be read consistently if the record counts as a
  shipped skeleton filled in with the answers, so this is not a P1 contradiction. A
  half-sentence at `:111-113` would remove the ambiguity, for example "…and the answers
  record they are filled from".
- P3 (precision) — `docs/design/proposals/draft/0010-installable-package-instance.md:379-380`,
  in Graduation, says "turning an answer off removes only the file it gates". Turning
  `ship_merge_guard` off also rewrites the builder and publisher wrappers, which drop their
  hook registration (`template/.claude/agents/builder.md.jinja:10-22`,
  `template/.claude/agents/publisher.md.jinja:11-21`). The Security impact section says this
  correctly at `:408-410`. The criterion is only about removal, so it is not wrong, but a
  test written from it literally might not assert the wrapper rewrite.
- Reuse / simplification: none. The draft points to existing mechanisms rather than
  inventing parallel ones: `[families.<name>]`, `_find_root`, `argv[0]` naming and the
  `notes_cmd` resolution in `doctor`.

<!-- pdca:leaf-complete -->
