# Plan advisory — plan cases (coverage)

Inputs available: `brief.md` and `dependency-state.json` only. There is no `notes.json` and
no `sources/` in this bundle, so I could not check the thread. Grounding: target at
`3192c44` (`origin/main`, the brief's own checked commit).

Dimensions enumerated:
- (A) prerequisite #1200 / proposal 0009: state, number and path on Do's base;
- (B) the contents of 0009 that the brief tells Do to cite;
- (C) the number this proposal takes;
- (D) the line the PR publishes onto (main vs the folded integration base) and the shared
  index file;
- (E) the template entry set to classify, including conditional entries;
- (F) the default rule for cells the brief does not list.

C is covered: the Numbering field says 0008 is never taken, 0010 is the next free number
above 0009 or the one after it, and Do never holds. E is mostly covered. The conditional
`_exclude` entries at `copier.yml:33-34` and `copier.yml:49-54` fall under "Files written
conditionally on an answer or flag get their own row". The answers-file entry
(`template/{{ _copier_conf.answers_file }}.jinja`) is listed. The rest:

- NEEDS-HUMAN — **No single default rule for cells the brief does not list.** The brief says
  "**Cases:** none: one path, a document." It then states two local no-hold rules: Numbering
  "Never hold", and Facts that moved "A moved fact never blocks Do". Neither covers the cells
  below. Both rules point the same way. Adding one line would settle every cell below: "Any
  state not listed here: do not hold. Write against Do's base as it is, record the deviation
  under Open questions and in build-notes, and keep today's index shape." Without it, Do
  picks a policy for the 0009-absent cell itself, and Check finds a different one.
- NEEDS-HUMAN — **(A) The prerequisite is not yet built, and the brief does not say what Do
  does if 0009 is missing from the base.** `dependency-state.json` gives `"1200": {"exists":
  true, "state": "PLANNED"}`, and `docs/design/proposals/draft/` on `3192c44` holds only
  0003–0006. The Falsifiability field says an absent 0009 "turns both red". It does not say
  whether Do holds, writes the draft with a placeholder link, or refuses. The brief also does
  not cover these cases:
  - 0009 lands under a different number, for example because 0009 was taken when child 1
    ran. Numbering covers this proposal's own number. Criteria 1 and 4 still hard-code
    "links 0009 by relative path" and "directly after the 0009 row".
  - 0009 is in `accepted/` rather than `draft/`, which changes the relative link.

  State that every 0009 reference follows child 1's actual number and path on Do's base. Say
  whether "0009 absent" is a hold or a refuse; it should not be a silent write.
- NEEDS-HUMAN — **(B) Sections of 0009 the brief cites without checking they exist.** The
  brief tells Do to cite 0009's "wheel-contents and support-shape sections" (Ordering note),
  "the constraint 0009 states" on namespaced `cli_name`, and "cite 0009 by section for every
  decision". The brief covers only a conflict with 0009 ("record it under Open questions").
  It does not cover the case where 0009 has no such section or states no `cli_name`
  constraint. Facts that moved covers only facts about today's harness, at path:line. The
  `cli_name` decision is a P1 "MUST settle", and the namespacing need is real (`copier.yml:91-96`).
  So this cell decides whether Check raises a P1. Say whether Do then decides the point
  itself or lists it as an open question with options.
- NEEDS-HUMAN — **(D) Publish line vs verify line.** Criterion 5 and the Falsifiability field
  are judged on `$PDCA_VERIFY_BASE`, the folded integration branch that carries 0009. The
  target is `eduralph/pdca-harness @ main`. On a PR to `main` opened before #1200's PR
  merges, `.github/workflows/docs-check.yml` will run `render_site.py --check` and
  `.github/docs-check/docs_links.py` ("every relative link points at a tracked file",
  workflow lines 13-14 and 58-71). The link to 0009 then dangles there, and the
  `README.md` index row "directly after the 0009 row" has no 0009 row to follow. Both bundles
  also edit the same index table, so the two PRs conflict textually in any order. The brief
  does not say:
  - whether the PR stacks on #1200's branch or targets `main`;
  - whether a red host docs-check is expected until #1200 merges;
  - who resolves the index conflict.
- NEEDS-HUMAN — **(E, minor) Which ref fixes the classification set.** The brief says
  "every top-level entry of `git ls-tree origin/main template/` on Do's base". Those are two
  refs: `origin/main` and the integration branch. They differ if anything folded into the
  wave touches `template/`. Name one. The integration base matches the rest of the brief.
  Facts that moved partly covers this, but it speaks of facts, not of the set to enumerate.

Everything else I enumerated is covered or explicitly out of scope:
- number collisions;
- conflicts with 0009 (they go under Open questions);
- mechanism points (they go to the deferred list);
- conditional template rows;
- frontmatter, which matches `docs/design/templates/proposal.md:2-8` and the peer
  `0006-least-privilege-agent-identity.md:1-10`;
- the template's sections (`proposal.md:19-46`).
<!-- pdca:leaf-complete -->
