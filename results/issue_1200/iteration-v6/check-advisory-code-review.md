# Advisory code review — proposal 0009 (installable package)

Scope: `patch.diff` is docs only. It adds `docs/design/proposals/draft/0009-installable-package.md` (564 lines) and one row in the `docs/design/proposals/README.md` index. My lens is correctness bugs the patch introduces plus reuse and simplification. For a design draft, that means wrong claims at cited path:line, broken links or structure, and contradictions between decided rules. I checked everything against the patched working tree at `$PDCA_TARGET` (base `3192c44`).

## Findings

None of these is P0 or P1, so none is tagged `NEEDS-HUMAN`. The brief (Review severity) says P2/P3 findings are advisory and do not trigger a rebuild.

- **P2 (deferred to implementation): one of the deferred options for proving where the hash record came from conflicts with a decided rule.** At `docs/design/proposals/draft/0009-installable-package.md:217-218` the draft decides that "Only its publishing job holds `id-token: write`". At `:221-222` that job uploads only after every suite has passed. Suite 2 has to show "a verified hardened install passes" (`:193-195`, `:381-382`). That needs a record whose origin is already proven before publication, which the draft itself notes at `:540-541`. The first option at `:519-522` is a build-provenance attestation, made with `actions/attest-build-provenance` as in 0006 `:520-521`. That action also needs `id-token: write`. So the attestation could only be made in the publishing job, which runs after suite 2, and suite 2's positive case could never pass. The signature option (`:523-524`) has no such conflict. Suggest the implementation slice records this limit beside the option at `:519-522` (attest in another job inside the release environment, or relax the `:217` rule for that job), so the option is not chosen and only then found to be unworkable.
- **P3: length.** The brief asks for "about 300–400 lines" and expected the simpler item 4 to bring the draft below v4's ~510. This draft is 564 lines (`docs/design/proposals/draft/0009-installable-package.md:1-564`). The "Deferred to implementation" list (`:496-564`) and the Security impact section (`:395-462`) account for most of the excess. This is a conformance nit, not a correctness defect.

## Verified clean

- **Citations:** I checked every target path:line the draft cites, and each says what the draft claims:
  - `copier.yml:13`, `:90-97`
  - `template/pyproject.toml.jinja:6,7,9,10,14,17`
  - `leaves.py:668-678`, `:693-718`, `:4532-4537`, `:6288-6301`
  - `guard.py:56`
  - `doctor.py:38`
  - `bootstrap-tools.sh:79-88`
  - `template/Makefile:16,24,53-61,77`
  - `install.ps1:1-14`
  - `install-leaf-sandbox.sh:36`
  - `render-check.yml:26,38,49-61`
  - `tests/test_workflows.py:1-13,79-83`
  - `tests/test_update_compat.py:55-69`, which confirms the self-update hazard in its `--merged HEAD` claim
  - `scorecard.yml:23`, `triage-priority.yml:87` (neither uses an `environment:`)
  - ADR-0007 `:14-15,21-22,29-30`, ADR-0008 `:19-22`, ADR-0016 `:27,34-36`, ADR-0018 `:4,36-38`, ADR-0019 `:21-33`
  - draft 0006 `:510-511,526-529,559-561,567-570,572-580`
  - `10-quality-risks-glossary.md:20,26-29,46-47`
  - `08-crosscutting-concepts.md:160-161`
  - `docs/04-do.md:1220-1222`, `docs/05-check.md:1039-1040`, `docs/03-plan.md:622-623`, `docs/10-upgrading-an-instance.md:18,87-96`, `docs/01-render-and-integrate.md:506`
- **Structure and links:**
  - The frontmatter matches 0006's shape.
  - The relative links (`../../adr/…`, `../../architecture/…`, `0006-…md`) resolve.
  - The companion is referenced only as the #1201 issue link.
  - The index row sits directly after the 0007 row, the highest on the base.
  - The `T2-docs` and `host-ci-docs` gates pass.
- **Reuse:** the draft defers to existing helpers rather than redefining them: it reuses `_root_owned_unwritable` (`:512`) and the builder's `_fenced` bundle-root fence (`:505-507`). I found no duplicated logic.

<!-- pdca:leaf-complete -->
