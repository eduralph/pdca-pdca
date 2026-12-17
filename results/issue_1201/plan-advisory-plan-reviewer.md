# Plan advisory — plan-reviewer (brief: proposal 0010, instance surface of a packaged pdca-harness)

Grounded on the target at `3192c44` (`git log -1` in `$PDCA_TARGET`). The brief's
template top-level list matches `git ls-tree HEAD template/` exactly. The
`[families.<name>]` override is real (`template/src/pdca_harness/families.py:16,162`). The
peer frontmatter is at `docs/design/proposals/draft/0006-least-privilege-agent-identity.md:1-10`,
and the template sections are in `docs/design/templates/proposal.md:19-46`. The
`[impl]` auto-iterate line is at `template/src/pdca_harness/assemble.py:348`. The faults
are below.

- NEEDS-HUMAN — **I could not check the brief against the tracker record, because there is none in the bundle.** This bundle has no `notes.json` and no `sources/`; the cwd holds only `brief.md` and `dependency-state.json`. So nothing here backs three claims the whole deliverable rests on:
  - that #1118's instance-side items are numbered "1, 2, 3, 6";
  - that the remaining items belong to child 1 (#1200);
  - the "human decision, Plan 2026-12-15" on design depth and review severity.

  If #1118's numbering differs, criterion 3 ("one clearly headed subsection for each of #1118's items 1, 2, 3 and 6") points at the wrong items, and so do the P1 rule "an in-scope item has no decision". Attach the #1118 thread and the re-plan record, or quote the item list in the brief.
- NEEDS-HUMAN — **ADR-0019 is mislabelled.** The brief's `Supersedes:` line says that at acceptance 0010 "contributes to the ADR that supersedes ADR-0007 in whole or in part (ADR-0019)". On the target, ADR-0019 already exists as `docs/design/adr/0019-supersession.md`, "# 0019. How a frozen document is superseded" (status Proposed). That is the supersession *process*, not a successor to ADR-0007. If Do copies this line into the proposal, the brief's own P1 rule ("a factual claim about today's harness is wrong at its cited path:line") makes it a self-inflicted P1. Reword it to "the ADR that supersedes ADR-0007, per the ADR-0019 process" and leave the successor unnumbered.
- NEEDS-HUMAN — **The P0 rule calls ADR-0018 accepted, but it is not.** The P0 definition reads "silently breaks an accepted ADR: 0008 stdlib-only, 0016 instances not pinned, or 0018 the proposal process". `docs/design/adr/0018-proposal-and-spec-process.md` has `status: Proposed`. ADR-0008 is Accepted, and ADR-0016 is Accepted with "Instances are not pinned" at `docs/design/adr/0016-strangler-migration.md:27`. A reviewer can argue whether a breach of 0018 is P0 at all, and that P0/P1 line decides whether a rebuild runs. Either call 0018 "proposed, honoured by convention" or drop it from the P0 list.
- NEEDS-HUMAN — **The prerequisite is still only PLANNED, and the branch target contradicts the stated base.** `dependency-state.json` lists `1200: {exists: true, state: "PLANNED"}`.
  - **Gates can go red for the wrong reason.** Criteria 4 ("directly after the 0009 row") and 5 ("an 0009 file absent from the base … turns both red") only hold once #1200's patch is accepted and folded. Today `docs/design/proposals/README.md:19-27` stops at the 0007 row, and `docs/design/proposals/draft/` stops at 0006. Run before #1200 lands, the `host-ci-docs` and `T2-docs` rows go red because of the base, not the patch. That is the opposite of what the Falsifiability section says those rows prove.
  - **The base is named two ways.** `Repo + branch target: eduralph/pdca-harness @ main` says main, while Falsifiability says the base is "this wave's folded integration branch (`$PDCA_VERIFY_BASE`)". State which one Do builds on, and make "#1200 accepted and folded" an explicit precondition rather than an ordering note.
- NEEDS-HUMAN — **One of the two machine checks names a script that is not on the target.** Falsifiability names the advisory row as `engine/scripts/run-docs-check.sh`. That script exists nowhere in the target tree: `find` turns up only `template/engine/scripts/run-verify.sh`, and no `run-docs-check.sh`. If it lives only in the running instance, say so, as the brief does for `assemble.py:348` ("this instance's"). Otherwise criterion 5's second check cannot be run.
- NEEDS-HUMAN — **Criterion 3 has no pass/fail line, and the brief admits it.** Each subsection "states a decision and the invariant it must hold, or names the point as an open question with options". Every in-scope item may therefore pass as an open question, so a draft that decides nothing still meets criteria 1–4 and 6. Only the separate "Decision-level points the proposal MUST settle" list stops that, and it too allows "or list it as an open question". The brief should say which of the four points (parameterization, schema, migration invariant, namespaced `cli_name`) must be *decided* rather than deferred. The migration invariant reads as mandatory, but this is not stated as a criterion.

I tried to fault the scope and found nothing to report. It is one document plus one index row. Index edits are allowed by `.github/workflows/docs-immutability.yml:13`, and editing 0009 or ADRs is explicitly excluded. I found no hidden second change.

<!-- pdca:leaf-complete -->
