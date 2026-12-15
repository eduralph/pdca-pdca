# Build notes — issue 1118, iteration 4 (draft proposal 0008, installable package)

Target: `eduralph/pdca-harness` @ `main`, base `3192c44` (the same commit Plan checked, so no
fact moved). Deliverable: `docs/design/proposals/draft/0008-installable-package.md` (new,
888 lines) and one index row in `docs/design/proposals/README.md:28`. Docs only. Below, "the
draft" means the delivered file; `:N` is a line in it.

## Starting point and approach

I started from the iteration-3 draft (`iteration-v3/patch.diff`, which the carry-forward
names) and did not rewrite it. Its round-1 and round-2 fixes held, and the v3 advisory review
confirmed them (`check-advisory-code-review.md`, last bullet). Rewriting from scratch would
have dropped three rounds of verified content. Every round-3 finding is fixed in place below.
The v3→v4 text diff is 411 changed lines in 30 hunks.

**Numbering.** 0008 is free on Do's base: `docs/design/proposals/` has 0001–0007 only, and the
index ends at the 0007 row. The brief's Numbering rule ("use 0008 if it is still free on Do's
base … Never hold") therefore keeps 0008. The deferred C3 item names a competing draft PR,
#1199, that uses the same number. Which draft keeps 0008 is held for the human
(`deferred-findings.json`). It is not build work, and I did not touch it.

## Round-3 findings and their fixes

### T5 (reviewer), four parts

1. **An initial RC can reach plain installs** (v3 `:541`, `:612`). pip installs a
   pre-release whenever no final satisfies the requirement. I checked this with `packaging`
   26.0 (what pip uses). With only `0.62.0rc1` on the index, `SpecifierSet("").filter`
   returns the rc. That holds after a final exists too: with finals and rcs on the index,
   `>0.61.0` and `==0.62.*` select `0.62.0rc1`. So a "first release only" rule does not
   close the class.
   **Fix: candidates never go to PyPI.**
   - Their wheel and sdist are attached to the candidate's GitHub pre-release. The target
     already publishes candidates as GitHub pre-releases (`README.md:237-238`).
   - The PyPI job refuses any pre-release version: draft `:661-677`, `:684-688`.
   - Graduation now covers the first release explicitly: draft `:748-753`.
   - Publishing candidates to PyPI once a final exists is kept as an Open question with its
     cost: draft `:879-882`.
2. **The shared re-gate lacks a packaged install path** (v3 `:201`). Today the workflow runs
   `pip install -e .` and `{{ cli_name }} gates`
   (`template/.github/workflows/check-gates.yml.jinja:29-32`). Neither works in a packaged
   instance. **Fix** (draft `:169-188`): the one shared file tells the layout from the tree
   and fails closed.
   - Manifest and no `src/pdca_harness/`: it installs the manifest's version. A candidate is
     installed from its pre-release. Then it runs `pdca sync --check`, which now also checks
     the digest (`:263-265`).
   - `src/pdca_harness/` and no manifest: `pip install -e .`, as today.
   - Both or neither: it fails.

   It runs the gates as `python -m pdca_harness.cli`, which both layouts provide
   (`template/src/pdca_harness/cli.py:1644`, `template/Makefile:25`), so the file names no
   `cli_name` and stays byte-equal in both sources. A **re-gate** test leg was added
   (`:513-516`), along with a Backward-compatibility bullet (`:835-838`).
3. **Migration leaves write collisions unchecked** (v3 `:460`, `:481`). **Fix**, in two parts:
   - Step 3 now requires `pdca.toml` to hold the render's value for each answer that decides
     which files exist (`:565-570`). The decisions read only those answers (`:213-219`), so
     the retained config calls for exactly the files that step 3 vetted.
   - Step 4 checks every destination the plan writes (`:580-589`). A destination is free
     only when nothing is there, or when it holds an unchanged rendered file that the plan
     replaces. Anything else is a collision, and the run stops. Phase 2 writes only to free
     destinations (`:591-593`).

   The migration test leg now includes the reviewer's `ship_ci_workflow=false` scenario (the
   instance's own workflow must stay untouched) and the collision cases (`:502-512`).
4. **A missing manifest can suppress the confinement checks, and the clean-install recipe
   cannot be reached** (v3 `:347`, `:386`, `:614`).
   - **Independent recognition** (`:444-463`). The packaged-or-rendered decision now comes
     from the running driver: is `pdca_harness/__init__.py` a file in the `pdca-harness`
     dist's `RECORD`? The manifest must then agree, and a 2×2 table gives each result. A
     deleted manifest makes both rows fail and refuses every leaf, so it no longer turns the
     checks off. A **layout** test leg was added (`:517-519`).
   - **Install recipe.** The publisher is "Not sandboxed", and the interactive leaves have no
     OS sandbox (`docs/design/architecture/08-crosscutting-concepts.md:172,179-180`). So
     today the writability check fails for every operator-writable install, and the draft
     now says so (`:398-404`). It names the root-owned install (`:435-442`). Graduation
     uses that recipe and also requires the writable install to fail (`:754-760`). The
     test-matrix preamble installs as root wherever `doctor` must be clean (`:485-487`).

### Advisory code review, four NEEDS-HUMAN [impl]

- **The `cli_name` shim and the Makefile wrapper had no rows.** Three rows were added for
  files that no template entry produces (`:165-167`): the manifest (a new sixth class,
  `:118-120`), `scripts/<cli_name>` (instance) and the Makefile wrapper (instance).
  - The equivalence matrix now turns `cli_name` and `--with-makefile` both ways. Shared
    outputs are limited to rows that have a template entry, and the intended differences name
    the three init-only rows (`:226-241`).
  - The build check (`:489-493`) and the wheel contents (`:700-702`) list both skeletons.
  - The eject treats the wrapper at `Makefile` as a collision (`:473-475`).
- **A bundle root outside the instance was not refused.** Location now refuses the bundle
  root as resolved after `PDCA_BUNDLE_ROOT` (`:385-392`, citing
  `template/src/pdca_harness/config.py:773-778`). The driver evaluates the row in the run's
  own environment before launching any leaf (`:427-433`), so a per-run override is covered.
- **The answers-file comparison could stop a clean instance.** Step 3 exempts the answers
  file, citing the documented `_src_path` hand-edit (`docs/01-render-and-integrate.md:23-31`,
  `docs/10-upgrading-an-instance.md:39`): draft `:557-564`. Phase 2 removes it anyway
  (`:594`). A test case was added (`:505-506`).
- **The fix for a missing `schema` line could not work before the first packaged release.**
  Each case now gets its own working fix (`:335-343`):
  - a pre-packaged release runs `copier update` to a packaged release, then
    `pdca init --from-rendered`;
  - an instance on a packaged release restores the line from git history.

### C4 (NEEDS-HUMAN, by design)

This is docs only, so `run-verify.sh` exits 77. Per the brief and INTEGRATION §4, the human
judges the draft by reading it. There is nothing to build here. See "Verification" below for
what was checked mechanically.

## What I found myself, beyond the findings (and fixed)

- **Layout signal.** I first used `pyproject.toml` as the CI layout sign. A packaged instance
  may keep a `pyproject.toml` for its own tooling, so I switched to `src/pdca_harness/`. That
  is also the sign §4 uses for "the instance's own source".
- **A candidate in CI.** While a candidate is being soaked, the manifest names `X.Y.0rcN`,
  which PyPI never holds. Without a pre-release fallback, the packaged CI branch would fail.
  That fallback is in `:177-179`.
- **`pdca init` starts from the failing layout row** ("the package, no manifest"). Section 6,
  step 1 therefore asks for the three package checks, not the layout check (`:540-543`), and
  §4 names `pdca init` as the one command that starts there (`:461-463`).
- **Rejected: whole-`[project]` equality in step 3.** `[project]` holds keys that an instance
  edits, such as `rubric_file`, `rubric_section` and `author`
  (`template/src/pdca_harness/config.py:904-928`), so that rule would stop clean instances.
  Step 3 therefore compares only the file-deciding answers.
- **Consistency for `pdca sync`.** It never writes over a file that the manifest does not
  record (the **missing** outcome, `:285-288`), the same rule the migration follows.
- **Version source against candidates.** Each tagged commit carries its own version, so a
  final gets its own commit (`:651-654`). The target README does not require a final to share
  its candidate's commit (`README.md:237-241`).
- **The shim and `PATH`.** Role bodies keep naming `cli_name`, so the shim goes on `PATH`.
  The CLI names itself from `argv[0]` (`template/src/pdca_harness/cli.py:28-40`). See
  `:634-638`.
- **A line-leading `#1195`** in the Motivation was re-wrapped. It was not a heading (no
  space after `#`), but the form is fragile.

## Alternatives ruled out, with their cost

- **Candidates on PyPI once a final exists.** The `packaging` run above shows that `==0.62.*`
  or `>0.61.0` would still install an rc unasked. I kept this as an Open question, not the
  decision.
- **A final-only install rule (`pip --only-final`).** It protects only the installs that pass
  the flag, and third parties' plain installs are not under our control. The flag is also
  absent from the pip 25.1.1 here (`pip install --help` lists only `--pre`).
- **A maintainer hand-attaching CI artifacts to the pre-release** (no `contents: write`).
  This is cheaper in privilege, but the soaked bytes would then pass through a laptop. I
  chose a job that holds `contents: write` and builds nothing (`:687-688`). Its reach beyond
  the upload is stated in Security impact (`:796-804`).
- **A collision check alone, without answer agreement.** That needs three more rules than the
  chosen design:
  - remove a rendered sync file that the retained config no longer calls for;
  - write the skeleton of a called-for merge file that the render omitted;
  - define the AGENTS.md block when a file is newly called for.

  The chosen design (answer agreement plus the destination check) needs one rule per step.
- **Dropping `--with-makefile`** would have saved the wrapper row and about five lines. The
  reviewer's suggested fix was rows, so I kept the feature and added the row.
- **Recognizing the layout by distribution name** (`pdca-harness` vs
  `<slug>-pdca-harness`). This breaks when both are in one venv. Checking RECORD membership
  of the running `__init__.py` is exact. An editable dev install of `pdca-harness` fails
  closed under it, which matches the Integrity leg (RECORD has no hashes for source files).

## Verification (docs only, no test file; the brief's "Test file: none")

I used the instance's own gate scripts, both green on the patched worktree:

- `PDCA_WORKTREE=… ./engine/scripts/run-docs-check.sh` (T2): `lint_docs: OK`, 77 pages
  (76 on base), `link audit OK`, rc 0.
- `engine/scripts/run-host-ci.sh` from the patched tree (the gating host-ci-docs row):
  lint and render both clean, rc 0.

The remaining steps of the target's `docs-check.yml` were also run:

- the base copy of `.github/docs-check/docs_links.py`: 724 relative links in 83 files,
  0 broken;
- the base copy of `adr_index.py`: 16 ADRs, 0 problems;
- the checker tests: 6 OK;
- `test_docs_permission_mode.py`: 6 OK.

Note: `docs_links.py` resolves links against `git ls-files` (`docs_links.py:8,291`). While
the new draft is untracked, it reports the index row's link as broken. CI sees the file
committed. I used `git add -N` (intent-to-add) in the worktree so that the scanner and
`git diff HEAD` see the file as CI will. The T2 and host-ci rows do not use `git ls-files`.

**Refuting my own evidence. Is the check binding?**

- **(a) Genuine red? Yes.**
  - Pre-patch, the base lacks the deliverable: `git cat-file -e HEAD:…/0008-…md` fails, and
    the README on `HEAD` has 0 occurrences of `0008`. Criteria 1 and 4 are red before the
    patch.
  - Negative control for criterion 5: I rewrote the ADR-0019 link in the draft to
    `0019-supersessionX.md`. `render_site.py --check` gave rc 1 ("1 dangling output link"),
    and `docs_links.py` gave rc 1 (`0008-…md:47: broken link`).
  - I then restored the file byte-identical (sha256 `e1415862…e8e1` before and after).
- **(b) Production path? Yes.** The checks are the target's own checkers, run by path (and
  for the scanners, the base commit's copies, as `docs-check.yml:61-83` does). They are not
  re-implementations.
- **(c) Does the fixture include the fault? Yes.** The fault went into the real deliverable,
  in the real patched worktree, and the scan ran over the whole docs tree with the draft
  tracked, as CI sees it.

Criteria 1–4 and 6 can be checked only by reading the diff. I checked them myself:

- **Criterion 1 (frontmatter).** The keys and order match the peer
  `0006-least-privilege-agent-identity.md:1-14`. `created` is restamped to this build's time,
  as every earlier iteration did.
- **Criterion 2 (sections).** The draft has the template's seven `##` sections
  (`docs/design/templates/proposal.md:19-46`).
- **Criterion 3 (Design subsections).** Design has `### 1.`–`### 7.`, one per #1118 item.
  The classification table covers all 26 top-level entries of `git ls-tree HEAD template/`
  plus all 23 files under `.claude/`, `scripts/` and `docs/`.
- **Criterion 4 (index row).** The row mirrors 0006.
- **Criterion 6 (Security impact).** Security impact is prose, does not cite
  `.oss-scanner/threat_model.md`, and creates no threat-model file.

I also re-checked these numbers on the base:

- 45,944 driver lines, and `leaves.py` at 11,797 lines;
- `{{ cli_name }}` in 15 files;
- 31 `{% %}` tags in `pdca.toml.jinja`, and 1,280 lines;
- 11 wrappers.

**Commit-ready.** The target's hooks are the secret guard (`.pre-commit-config.yaml`:
forbid-machine-local-files and gitleaks), with no formatter.

- `gitleaks stdin --ignore-gitleaks-allow` reports "no leaks found" for both files.
- Neither path matches the forbidden-file pattern.
- `git diff --check` is clean, and the file ends with a newline.
- `patch.diff` reverse-applies cleanly to the worktree (`git apply --check -R`), so it
  applies to `3192c44`.

## Housekeeping the human should know

- I applied the v3 patch to the worktree as the starting point, then edited it. The
  worktree index has the new draft as intent-to-add (see above). Nothing was committed or
  pushed, and no PR was opened.
- I made scratch files under the sandbox's `$TMPDIR` (`/tmp/claude-1000/v3cmp/`): the
  reconstructed v3 file, the v3→v4 diff, the backup for the negative control and a render
  output. The role asks that working files stay in the worktree. I used `$TMPDIR` because the
  sandbox directs temporary files there, and I put no stray files in the target tree. I have
  not deleted them; cleanup is the harness's.
- The output directory also holds `build-notes.md.pre`. It is a copy of these notes from
  before I corrected some line ranges, and the driver does not copy it into the bundle. I left
  it there because cleanup is not mine to do.
- No external dependency beyond the brief's `docs-render deps (.venv)`, which is present
  (`.venv/bin/python3 -c 'import markdown_it, yaml'` passes). No NEEDS-HUMAN dependency line.
- Left for the human, as designed:
  - Validation (fitness-to-purpose of package-by-default and of the root-owned install
    requirement);
  - the C4 77 read;
  - the eight deferred findings, including the #1199 numbering collision.
