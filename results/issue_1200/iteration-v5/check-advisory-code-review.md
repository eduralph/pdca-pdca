# Advisory code review: issue #1200, draft proposal 0009 (docs only)

Lens: correctness defects the patch introduces, plus reuse and simplification. The patch is
docs only: one new draft and one index row. "Correctness" here means (a) whether each cited
`path:line` fact about today's harness holds on the target, and (b) whether two decided
rules in the draft give different verdicts for the same state. I graded findings with the
brief's severity rules: only a P0/P1 finding carries `[impl]`.

**Citations checked and correct on the target (`3192c44`).** Each of these matches what the
draft says:
- `leaves.py:668-670` (the "Any error ⇒ False" docstring), `:693-718`, `:4532-4537` and
  `:6288-6301`
- `doctor.py:38` (`--strict`) and `guard.py:56`
- `template/pyproject.toml.jinja:6,7,9,10,14,17`
- `copier.yml:13,90-97`
- `render-check.yml:26,38,49-61`
- `template/Makefile:16,24,53-61,77`
- `bootstrap-tools.sh:79-88`, `install.ps1:1-14` and `install-leaf-sandbox.sh:36`
- `test_workflows.py:1-13,79-83`
- `test_update_compat.py:55-69`: `--merged HEAD` does return HEAD's own tag
- `scorecard.yml:23` and `triage-priority.yml:87`: the only two `id-token: write`
  workflows, and neither uses an `environment`
- the ADR-0007/0008/0016/0018/0019 line ranges
- `0006-…md:559-561,567-570,572-580`
- `10-quality-risks-glossary.md:20,26-29,46`
- `03-plan.md:622-623`, `04-do.md:1220-1222`, `05-check.md:1039-1040`,
  `10-upgrading-an-instance.md:18,87-96` and `act.md.jinja:37-42`
- the index row at `docs/design/proposals/README.md:26`

I found no wrong factual claim. The T2-docs and host-ci-docs gates pass, so no link
dangles.

## Findings

- NEEDS-HUMAN [impl] — **P1 (two decided rules contradict for one state).** Take a
  declared hardened install whose source is not the published wheel, for example a wheel
  built locally and installed root-owned. Two rules in the draft give it different verdicts:
  - "Install source" (`docs/design/proposals/draft/0009-installable-package.md:135-140`)
    treats any non-release source "as an eject … with an unverified-source WARN row".
  - "Install mode" (`:141-147`), together with "Both take the published wheel only"
    (`:86-87`), says a declared hardened mode that `doctor` cannot verify "fails and is
    never quietly downgraded to the warning".

  So the same state gets WARN under one rule and FAIL under the other. The brief's "Policy
  vs mechanism" rule (brief criterion 3) treats leaving a state's behaviour unclear like a
  deferral. The fix is one sentence of precedence, most likely "a hardened declaration
  overrides the eject treatment: a non-release source under a hardened declaration fails".
  That would also match the draft's own "Any other state" default at `:148`.

- P2 (deferred to implementation) — the release workflow has an ordering gap.
  - Suite 2 must show "a verified hardened install passes" and that a mismatch stops the
    driver, against "the release's wheel" (`:185-187`, `:366-368`).
  - Publishing waits until every suite has passed (`:212-214`).
  - The hash record only exists once the tag-bound workflow writes it onto the immutable
    release (`:227-231`).
  - Under the Install-source rule (`:135-140`), a wheel the workflow built itself that has
    no record yet is treated as an eject.

  So before publication, suite 2 cannot run tamper detection on the real record unless the
  record is attached to a draft release, or staged some other way, before the suites run.
  The deferred entry "Candidate CI needs inputs that exist when it runs" (`:509-510`) only
  partly covers this; naming the hash record there would make it complete. This is
  mechanism, so it is not for this cycle.

- P3 — one graduation criterion cannot be checked. "No PyPI collaborator holds an upload
  token" (`:365`) is something the project cannot observe: PyPI does not show one user's
  API tokens to another. A policy that collaborators hold none, plus a check of the
  collaborator list, is the checkable form.

- P3 — the draft is 530 lines (`:1-530`). The brief aims for about 300–400 and expected the
  simpler item 4 to come in under v4's ~510. Candidates to trim:
  - the long trust-anchor and residual paragraphs under Security impact (`:379-442`)
    partly repeat Item 4 (`:120-148`);
  - Backward compatibility (`:444-457`) repeats the Install-source and Fitness text.

  This is the brief's aim, not a rule.

- P3 (cosmetic) — `:104` runs to 114 columns against the file's roughly 92-column wrap.
  The rewrap was missed where "(item 1)." was inserted. Lint passes.

No reuse or efficiency findings apply: the patch has no code. The draft already sends the
reuse of `_root_owned_unwritable` to Deferred to implementation (`:488-490`).

<!-- pdca:leaf-complete -->
