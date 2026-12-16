# Plan review — #1200, proposal 0009 (installable package), re-plan 2026-12-16

I tried to fault the root cause, the success criterion, the scope and the target. I checked
every path:line the brief cites about the target at `3192c44` (HEAD of `$PDCA_TARGET`):
- `template/pyproject.toml.jinja:6,7,9,10,17`
- `copier.yml:13,94-97`
- `.github/workflows/render-check.yml:38`
- `template/Makefile:77`
- `leaves.py:6288-6301`, and `_root_owned_unwritable` at `leaves.py:668`
- `adr/0018:4` and 0019, both `status: Proposed`
- `adr/0016:27`
- 0006 `:1-14`, `:567-570` and `:572-580`
- the `id-token: write` holders, which are only `scorecard.yml` and `triage-priority.yml`
- `install.ps1`
- the docs checkers
- the index, where 0007 is the highest row

All of them hold. The scope is a single docs deliverable, with no smuggled code change, and no
`Depends on` is declared. The findings below are the places where the brief sets up a
foreseeable P1 at Check.

- NEEDS-HUMAN — **The narrowed RC invariant is DECIDED, but the one case that can break it is filed as mechanism.** The brief makes the invariant a must-decide point: "nothing the project does, whether an upload, a yank or a deletion, ever leaves a release candidate as what a plain `pip install` selects". It also rejects the alternative "keeping RCs off public PyPI". But it lists "an initial RC must not reach plain installs" under *Deferred to implementation → Release and CI*. On a name with no final release, pip installs a pre-release when that is the only version available. So publishing a first RC would be the project's own action, and it would break the decided invariant. The same goes for a project yank of the only non-yanked final. Whether the first publication on the name must be a final, and whether the project may ever yank the last final, are policy decisions the invariant depends on, not mechanism. If the draft leaves them in the deferred list, a Check reviewer can fairly call the invariant "provably unenforceable as stated" (P1). Suggestion: move both to the decided RC subsection as constraints, and keep only the fixture/check shape deferred.

- NEEDS-HUMAN — **The trust anchor for tamper detection is left open, yet the brief has the draft claim detection "closes at first use".** Brief, Item 4: a file uploaded to PyPI outside the workflow "cannot match the release's record, so the 'window …' that v4 had to accept closes at first use". The deferred list then leaves open "whether the record is covered by an attestation or signature", and the brief never decides that the release carrying the record is immutable. The peer the brief cites says a mutable release's assets can be replaced by anyone with `Contents: write` (`0006-least-privilege-agent-identity.md:560-564`). It also says downloads are trusted "through the attestation, not the notes" (`:567-570`). And 0006 is itself only a draft (`proposals/README.md:26`), so its immutable-release regime cannot be assumed to be in force. As stated, the invariant holds only against an actor who has PyPI credentials and no repository write. Suggestion: either DECIDE that the hash record lives on an immutable, tag-created release, or have the brief require the draft to bound the "closes at first use" claim to that threat. Otherwise this is a supply-chain overclaim, which the brief itself says is still a P1.

- NEEDS-HUMAN — **"Fails closed in every mode" has no decided behaviour for a missing record.** The brief decides that a *mismatch* fails closed (Item 4). It defers "what happens offline" and the choice between fetching the record per check and storing it beside the package. In the same deferred list, the v4 P3 sets the precedent that a PyPI-index read "warns and fails open when the index cannot be reached". If Do carries that fail-open stance over to the hash record, which is an easy reading, anyone who can block the GitHub fetch can bypass tamper detection. That contradicts the decided "every mode, fail closed". Suggestion: state the invariant for "record unavailable" (fail closed, or an explicitly accepted residual), and keep only the fetch and storage mechanism deferred.

- NEEDS-HUMAN — **The tracker record does not carry the re-plan decisions the brief relies on.** `notes.json` is #1200's body, and it still states the pre-re-plan plan:
  - Item 4: "the installed package location is never inside any leaf's write roots, and `doctor` verifies this and fails closed". The brief reverses this to a user-install default where the row "warns and does not fail".
  - The companion is "proposal 0010". The brief now forbids referring to it by number.
  - ADR-0018 is a P0 trigger. The brief moves it to P1.

  `comments` is `[]`, so the human's 2026-12-16 sign-off rulings (user-mode default, tag-only publishing, narrowed RC guarantee, no split) appear nowhere on the tracker. A Check or sign-off reviewer who grounds on the issue will see a draft that contradicts its own issue. Suggestion: post the rulings as a comment on #1200, or update the body, before Do, so that the reversal of v4's confinement default can be traced to a human decision.

<!-- pdca:leaf-complete -->
