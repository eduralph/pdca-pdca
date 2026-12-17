# Advisory code review: proposal 0009 (installable package)

**Lens:** this review looks for correctness defects the patch introduces, and for chances to reuse or simplify. The patch is docs-only: it adds `docs/design/proposals/draft/0009-installable-package.md` and one index row in `docs/design/proposals/README.md`. The "code" here is the factual claims, the cited path:lines and the links. I checked them against the target at `$PDCA_TARGET` (base `3192c44`).

**Verdict: clean on both lenses.** There is no P0 or P1 finding and no `[impl]` item. Two P3 notes follow. Under the brief's severity rule they need no rebuild.

## What I verified (no finding)

- **`leaves.py` citations hold.** `template/src/pdca_harness/leaves.py:664` (`SANDBOX_BIN_DIR`), `:668-678` (`_root_owned_unwritable`), `:693-718` (`sandbox_bin_dir`), `:6288-6301` (the claude builder's seed denies `root` and `bundle_root`, at `:6299`) and `:4532-4537` (`_fenced` names the bundle root) all say what the draft claims. The file has 11,797 lines, as the draft states.
- **Template and install citations hold.** These all match: `template/Makefile:16`, `:53-61` and `:77-78`; `template/scripts/install.ps1:1-14`; `template/scripts/bootstrap-tools.sh:79-88` (`pip install -e`); `template/scripts/install-leaf-sandbox.sh:36`; `template/src/pdca_harness/guard.py:56`; `template/pyproject.toml.jinja:1-3`, `:6`, `:7`, `:9`, `:10`, `:14` and `:17`; and `copier.yml:13` and `:90-97`.
- **CI and test claims hold.**
  - `.github/workflows/render-check.yml:26` is `ubuntu-latest` and `:38` is Python 3.12.
  - The draft says only two workflows request `id-token: write`. A grep finds exactly two: `scorecard.yml:23` and `triage-priority.yml:87`.
  - `tests/test_workflows.py:1-13` and `:79-83` match.
  - The predecessor-selection caveat at `tests/test_update_compat.py:55-69` is correct: `--merged HEAD` includes a tag on HEAD itself.
- **ADR and document citations hold.** These match: ADR-0007 `:13-15`, `:21-22` and `:29-30`; ADR-0008 `:19-20`; ADR-0016 `:27` and `:34-36`; ADR-0018 `:4` and `:30-45`; ADR-0019 `:21-33`; 0006 `:510-524`; `docs/10-upgrading-an-instance.md:18`, `:87-101`; `08-crosscutting-concepts.md:160-161`; `10-quality-risks-glossary.md:20`, `:26-29` and `:46`; `docs/04-do.md:1220-1222`; `docs/03-plan.md:622-623`; `docs/05-check.md:1039-1040`; and `template/agents/act.md.jinja:37-42`.
- **Index row and frontmatter are correct.** The row sits directly after the 0007 row, the highest on base (`docs/design/proposals/README.md:27`). The frontmatter mirrors the 0006 peer. The companion is referenced only as the #1201 issue link. The `T2-docs` and `host-ci-docs` gate logs report "link audit OK".
- **No internal contradiction found.** The two contradictions carried forward from the earlier rounds are resolved in this text:
  - eject vs. confinement: the item 4 "Scope" paragraph, `docs/design/proposals/draft/0009-installable-package.md:122-133`;
  - macOS vs. release CI: `:157-160` and `:178-182`.

## Advisory notes (P3, deferred to implementation; no `[impl]`)

- P3 (deferred to implementation): `docs/design/proposals/draft/0009-installable-package.md:223-224` says "The wheel is built from the sdist, so the suites that install the wheel exercise the sdist too." That is only partly true. Building the wheel exercises the sdist's build path. It does not exercise any sdist content the wheel leaves out, and it does not exercise a source install. Wording such as "the sdist's build is exercised by producing the tested wheel" would claim no more than the evidence shows. This is a wording point only; no decision changes.
- P3 (deferred to implementation): `docs/design/proposals/draft/0009-installable-package.md:300-301` says "`doctor` warns when an instance is behind it", meaning the newest final. Two things are left unsaid:
  - Under Open question 4, option (a) (one environment per host, `:445`), the installed version belongs to the host, not the instance.
  - The check has to read the index over the network.

  The draft does not say what `doctor` does when the index cannot be reached. Because the check only warns, failing open looks right, but the text should say so. This belongs in the "Deferred to implementation" list (`:449`); it is not a design defect.

<!-- pdca:leaf-complete -->
