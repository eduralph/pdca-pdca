# Plan cases — advisory review of `installable-package-proposal-core` (proposal 0009)

Grounded on the target at `$PDCA_TARGET` (`3192c44`, the same base the brief checked).
There was no `notes.json` and no `sources/` dir in this run, so these findings rest only on
the brief and the target.

Dimensions enumerated: proposal number (0009 free / taken; 0008 held by #1199 open /
merged / closed), the companion reference (0010 number, file present / absent), the index
row position (0008 row absent / present), cited facts (unchanged / moved; PyPI names free /
registered), the docs-check gates (pass / red). Default rule: the brief **does** state one:
"Never hold" (Numbering) and "A moved fact never blocks Do; state it as of Do's base"
(Facts that moved). Every unlisted fact falls under that rule, so the missing-default
finding does not apply. Three cells are still left open:

- NEEDS-HUMAN — **The numbering fallback runs into the companion's number.** The brief
  says: "If 0009 is taken on Do's base, take the next free number above it … Never hold."
  It also hard-codes the companion as "the companion draft 0010 (tracked by #1201)"
  (criterion 3), and the header says "proposal 0010 (child 2)". The next free number above
  0009 is 0010. In that cell Do would file this proposal as 0010, while its "Instance
  surface" subsection says items 1, 2, 3 and 6 are "specified in the companion draft 0010",
  which would mean itself. The brief should say how to refer to the companion: by tracking
  issue #1201 only, with no number, or as "the next number after this one". It should also
  say whether 0010 is reserved for the companion the way 0008 is reserved for #1199.
  Today nothing reserves it: the only "0010" on the target is ADR-0010
  (`docs/design/adr/README.md:66`), and `docs/design/proposals/draft/` stops at 0006.
- NEEDS-HUMAN — **It is not said whether to link to the companion or only name it.** The
  companion file does not exist on the target (`docs/design/proposals/draft/` has
  0003–0006 only), and it will not exist on Do's base because it is "the next wave".
  Criterion 3 asks Do to name 0010, and criterion 5 / Falsifiability say a "broken
  relative link … turns both red". A natural Markdown link such as
  `[0010](0010-….md)` therefore fails the gating `host-ci-docs` row. That is exactly the
  out-of-the-clean-path round this leaf exists to prevent. State the rule: refer to the
  companion by issue link (`#1201`) and plain text, never by a relative file link.
- NEEDS-HUMAN — **#1199 merged before Do's base is a state the Ordering note does not
  cover.** The note says "Insert the 0009 row after the 0007 row; whichever PR merges
  second rebases a one-line conflict". That covers #1199 open and #1199 merging after this
  PR. It does not cover #1199 already merged on Do's base. Then the 0008 row follows the
  0007 row (`docs/design/proposals/README.md:22` is the 0007 row today), and "after the
  0007 row" taken literally puts 0009 above 0008. Say "insert after the highest-numbered
  row", or say which of the two the reviewer accepts. The closed-unmerged #1199 cell is
  covered by "never take it, even if it is still free". If #1199 is renumbered or
  withdrawn, the brief is silent. That falls under the "Never hold" default and is a
  minor cell.

Checked and covered (no finding): the PyPI name registered since 2026-12-15 (Facts that
moved → open question). Citing the threat model, which the template's Security-impact
prompt invites (`docs/design/templates/proposal.md:39-40`), is explicitly forbidden by
criterion 6. `docs-immutability` allows a new draft and an index edit
(`.github/workflows/docs-immutability.yml:11-13`). The ADR-0007 title matches
`docs/design/adr/0007-copier-template-distribution.md:9`. ADR-0019 exists. The cited
`template/pyproject.toml.jinja:6,7,9,17` and `copier.yml:13,94-97` lines match.

<!-- pdca:leaf-complete -->
