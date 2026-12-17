# Build notes — issue #1200, draft proposal 0009 (re-plan 2026-12-16 revision of v4)

## What the patch is

- Base: `origin/main` = `3192c44` (verified: `git rev-parse HEAD` = `origin/main` =
  `3192c4459d3a…`). Patch: `patch.diff`, 2 files, +531 lines, applies cleanly to `3192c44`
  (`git apply --cached --check` against a throwaway index of `3192c44`).
- `docs/design/proposals/draft/0009-installable-package.md` (new, 530 lines).
- `docs/design/proposals/README.md`: one index row after the 0007 row
  (`docs/design/proposals/README.md:27` on base). 0007 is the highest-numbered row on this
  base; 0008 (PR #1199) is not on `3192c44`.
- **Numbering:** 0009 is free on the base (`docs/design/proposals/draft/` holds 0003–0006,
  `accepted/` holds 0001, 0002, 0007). No fallback was needed.
- **Test file:** none, per the brief (docs-only; C4 exits 77 by design, INTEGRATION §4).

Inputs read: `brief.md`; the v4 draft `iteration-v4/patch.diff`, which the brief names as the
base to revise; the project's AGENTS.md/CLAUDE.md; the target files cited below. I read
nothing else from prior iterations.

## Facts re-checked on the base (`3192c44`, 2026-12-16)

Every `path:line` in the draft was opened on the base, including the ones v4 already used.
Two corrections against v4's citations:

- ADR-0007's quote "A library dependency cannot ship agent prompts, hooks, CI files and
  docs" is on `docs/design/adr/0007-copier-template-distribution.md:14-15`, not `:13-15`.
- ADR-0018's "draft / accepted = plan of record" is `0018-proposal-and-spec-process.md:36-38`.
  v4 cited `:30-45` for "changes nothing until accepted", which the text does not say. The
  draft now claims only "not the plan of record until accepted".

New citations, all verified: `template/Makefile:24` (`export PYTHONPATH := src`, the source
run contributors and the driver suites use); `template/src/pdca_harness/doctor.py:38`
(`--strict` escalates every non-OK row); `0006-least-privilege-agent-identity.md:559-561`,
`:567-570` and `:572-580`; `docs/design/proposals/README.md:26` (0006 is `draft`). Every
workflow uses `runs-on: ubuntu-latest` (grep over `.github/workflows/*.yml` and
`template/.github/workflows/*.jinja`), so "today's only CI runner" holds. Only
`scorecard.yml:23` and `triage-priority.yml:87` hold `id-token: write`, and neither uses
an `environment:`.

**PyPI names (moved-fact check):** I queried `https://pypi.org/pypi/<name>/json` on
16.12.2026 03:47 CET. `pdca-harness`, `pdca_harness` and `pdca` all returned 404. Item 7
keeps the name as decided.

## How the draft maps to the brief

- **Criterion 1** (file and frontmatter): frontmatter mirrors 0006:1-11 (`type`, `status:
  draft`, `author`, `tracking-issue` #1118, `created: 16.12.2026 03:50`).
- **Criterion 2** (template sections): all seven present.
- **Criterion 3** (Design subsections; four DECIDED points):
  - Core decision at draft :47-74. It defines the eject and its update path (`copier
    update`) and says the proposal supersedes ADR-0007 in part through ADR-0019, with the
    successor ADR unnumbered.
  - Item 4 at :76-166:
    - user mode is the default and the two hardened modes are opt-in (:83);
    - tamper detection in every mode (:89);
    - the confinement row fails closed in hardened modes and warns in user mode (:99);
    - the eject scope rule is kept, and no release record applies to rendered source (:110);
    - the "States each decided invariant covers" block covers every state the brief names,
      plus the default rule for unnamed states (:120-148);
    - fitness to purpose, with Linux, macOS, native Windows/WSL2 and the Copier path (:150).
  - Item 7 publishing authorization is decided (:216): tag-only environment, maintainer
    approval, publisher bound to the environment, control in settings per 0006 §4.
  - The narrowed RC invariant and its two constraints are decided (:248-267). PyPI-side
    removal is named as an accepted residual.
  - "Instance surface" (:312): #1201 is referenced only by issue link; one sentence per
    item; the console script `pdca` is stated as the constraint (item 2). A grep confirms no
    "0010", no `.oss-scanner`/`threat_model`, no `v1`–`v4` and no wikilinks.
- **Criterion 4** (index row): `| [0009](draft/0009-installable-package.md) | … | draft | [#1118](…) |`.
- **Criterion 5** (docs checks): green; evidence below.
- **Criterion 6** (Security impact, :379):
  - covers the four inputs in prose: the PyPI package, the release workflow and its tag-only
    environment, the hash record, and package files outside the instance;
  - says in bold that user-mode detection is not prevention;
  - states the trust bound, with the administrator as a trusted party, and that deleting
    the release is a DoS that fails closed and not a bypass;
  - does not cite or edit any threat-model file.
- **Settled in v1–v4:**
  - v1:
    - the eject is judged by the seed-denial rule (:110);
    - macOS and Windows are unsupported for the package, and the eject there is
      best-effort with no CI promise (:150-165);
    - the first-release gate is suites 1 and 2 (:194);
    - the `id-token` claim (:394).
  - v2:
    - extension code is covered (:99, Instance surface item 1);
    - privileged modes install the wheel only (:83);
    - sdist evidence: "the sdist is the wheel's only build input", with exact-file upload
      and no rebuild (:207);
    - a final is installable wherever a candidate is, within the narrowed guarantee (:262).
  - v3: collaborators never upload and hold no token (:233).
- **Deferred to implementation** (:473): all 15 entries the brief lists, with options. The
  re-plan items are marked as "policy decided" where the brief says so. Three extra entries
  are carried from v4: the import-path check, predecessor selection
  (`tests/test_update_compat.py:55-69`), and the hardened install location (v4's Open
  question 4, demoted to mechanism). One entry is new, the pre-install check mechanism
  (see judgment call 1).

## Judgment calls beyond the brief's text — please weigh at sign-off

Each one closes a gap where the brief's wording, taken literally, would overclaim or fail to
hold. The brief makes an overclaim a P1. None of them reverses a human decision.

1. **Verify before install, by a verifier that is not the files under check (draft :89-97).**
   The brief says the driver and `doctor` check the installed files, and that this "closes
   at first use" the window an out-of-band PyPI upload opens. A driver checking itself
   cannot keep that promise against a deliberate attacker. A malicious wheel carries its own
   `pdca_harness` checker, and can even ship a `.pth` that runs at interpreter start. So I
   decided an invariant: the first check of a release's files happens before install, by a
   verifier that did not come from them, through the supported install/upgrade path. The
   mechanism is deferred (options: pip's hash-checking mode, download-and-compare, an
   upgrade command of the already verified driver). The driver's own check at every start
   stays as the brief has it.
   - Cost: about 4 lines in item 4, one deferred entry, one residual. The residual is that
     an install outside the supported path, such as a plain `pip install`, gets only the
     self-check.
   - Rejected alternative: keep the brief's sentence as written. It is provably
     unenforceable against the threat it names, which is a P1 under the brief's definitions.
   - If the human prefers, drop the "closes at first use" claim instead. That is about −6
     lines.
2. **RC rule counted per interpreter version; one artifact shape; files deleted together
   (draft :262-267).** The brief's two constraints alone do not hold when releases differ in
   `Requires-Python`. Counterexample:
   - finals 1.0 (`>=3.11`) and 1.1 (`>=3.12`), and an older candidate 1.1rc1 (`>=3.11`);
   - yanking 1.0 is allowed by "never yank the last non-yanked final", because 1.1 is
     non-yanked;
   - on 3.11, plain pip then finds no installable final and selects 1.1rc1.

   I kept both constraints verbatim and added that they count per interpreter, plus v4's
   single shape (sdist + `py3-none-any` wheel) and a delete-together rule. Together these
   keep v2's settled "a final installable wherever a candidate is" true within the narrowed
   guarantee.
3. **Trust bound stated more narrowly than the brief's sentence (draft :407-415).** The
   brief says "detection holds against anyone who can put a file on PyPI or in the installed
   tree but cannot change the immutable release". Anyone who can put a file in the installed
   tree can also replace the checker: in user mode that includes a leaf, and in hardened
   modes the installing account. So the draft adds "and not against whoever can also change
   the checker". The draft also says that anyone who can *create* a release in the repo is
   trusted while no attestation binds the record to the workflow run, which is deferred.
   With `Contents: write` one can create a new immutable release carrying a forged record,
   and 0006 notes that this can even race the workflow
   (`0006-least-privilege-agent-identity.md:526-527`). Both additions narrow the claim; they
   never widen it.
4. **"The declaration lives with the install, where no leaf can withdraw it" (draft
   :141-147).** "Never quietly downgraded" only holds if a leaf cannot delete the hardened
   declaration. A declaration in `pdca.toml` would be leaf-writable, since it is an instance
   file under today's rule. Where exactly the declaration lives is deferred.
5. **A record on a mutable release counts as unverifiable (draft :129-134).** This is the
   enforcement half of the brief's "0009 requires an immutable release itself". Without it,
   that requirement has no driver-side consequence.
6. **Residual: a non-release install outside the instance root (draft :430-434).** The brief
   judges non-release sources "by today's seed-denial rule". That rule denies only the
   instance root, so a contributor's editable checkout elsewhere is covered by nothing but
   the WARN. I say so rather than imply that confined leaves cannot reach it.
7. **Precision fixes to v4 prose:**
   - "its environment" now reads "the virtual environment it is installed in", because the
     first could be read as environment variables;
   - a `sandbox = false` builder is described as one "whose commands run unsandboxed".
     `docs/04-do.md:1220-1222` says its Edit denies stay, so "nothing confines it" was
     inaccurate.

## Length: 530 lines against the brief's aim of about 300–400

I did not reach the aim, and I want to be explicit about it. v4 was about 522 lines, so this
draft is about the same length. Per section (v4 → this draft):

| Section | v4 | Now | Change |
|---|---|---|---|
| Item 4 | 70 | 91 | +21 |
| Item 7 | 112 | 92 | −20 |
| Alternatives | 17 | 24 | +7 |
| Security impact | 60 | 65 | +5 |
| Open questions | 25 | 14 | −11 |
| Deferred | 42 | 58 | +16 |
| Everything else | — | — | −10 |

- Item 4 gained the plan-review "States" block (29 lines), which replaced v4's
  administrator-default argument.
- Item 7 lost v4's attestation-based identification and OQ5, which the hash record
  supersedes, and gained publishing authorization (10) and the hash record (5).
- Alternatives gained the two rejected alternatives the re-plan requires.
- In Security impact, the trust-bound paragraph replaced the collaborator paragraph.
- In Open questions, OQ4 moved to Deferred and OQ5 was dropped.
- Deferred gained the 7 new brief entries.
- Everything else lost about 10 lines through tightening.

In short, the re-plan and plan-review added about 90 lines of content the brief requires.
The simpler item 4 removed about 35. Three tightening passes removed about 40 more. Going
further would mean dropping required content, which risks a P1, or the v1–v4 settled points.
If the human wants it shorter, these are the safest cuts, about −30 lines in total:

- the three deferred entries carried over from v4 (−10);
- the Graduation "Quality scenarios" line (−3);
- the per-section intro sentences in item 4 and Security impact (−8);
- merging item 7's "Hash record" paragraph into the item 4 trust-anchor bullet (−5);
- the residual bullet on shell startup files and PATH (−4).

## Evidence (criterion 5, and the forced refutation)

All checks were run through the project's own gate scripts, or the target's own checkers
as its CI runs them.

- `engine/scripts/run-docs-check.sh` (the T2-docs row, run from the instance root with
  `PDCA_WORKTREE` set) → exit 0, `PDCA-EVIDENCE: docs lint clean, site render + link audit
  clean`.
- `engine/scripts/run-host-ci.sh` (the gating host-ci-docs row, run from the patched
  worktree) → exit 0, `docs lint clean, site render + link audit clean`.
- The target CI's other checkers (`.github/workflows/docs-check.yml`), with the new file
  marked intent-to-add so that `git ls-files` sees it:
  - `docs_links.py` → `729 relative links in 83 Markdown files, 0 broken`;
  - `adr_index.py` → `16 ADRs, 0 problems`.
- The rendered site contains `design/proposals/draft/0009-installable-package.html`.

**Refute-your-own-test (answers recorded as required):**

- **(a) Genuine red?** There is no named test (docs-only, per the brief). For the docs gate
  that does bind criterion 5, I injected faults into the very file under check: a relative
  link to `../templates/no-such-proposal.md` and a `[[Wikilink]]`.
  `run-docs-check.sh` went red with exit 1:
  - `lint_docs: 1 problem(s) found`;
  - `render_site: ERROR dangling link in output: design/proposals/draft/0009-installable-package.html -> ../templates/no-such-proposal.md`;
  - `PDCA-EVIDENCE: docs lint FAILED (rc 1), site render + link audit FAILED (rc 1)`.

  I then restored the file from a `$TMPDIR` copy, confirmed it byte-identical (`cmp`), and
  re-ran: green.
- **(b) Production path?** Yes. The gates run the target's own checkers
  (`docs/publishing/tools/lint_docs.py`, `render_site.py --check`,
  `.github/docs-check/docs_links.py`, `adr_index.py`) on the patched worktree, not a copy.
- **(c) Fixture includes the fault?** Yes. The faults were injected into
  `0009-installable-package.md` itself, and the render was confirmed to include that page.
- **What no gate can show:** the prose criteria 1–4 and 6, and whether the decisions are
  sound. By design those are judged by reading at sign-off: C4 exits 77
  `PDCA-UNVERIFIABLE`, and INTEGRATION §4 sends that to §6.

## Commit-ready for the target

- Target hooks (`.pre-commit-config.yaml`):
  - `forbid-machine-local-files`: neither path matches its pattern;
  - gitleaks via stdin, as the hook runs it (`gitleaks stdin --no-banner --redact
    --ignore-gitleaks-allow`): exit 0 on both files. The local gitleaks is 8.21.2, while the
    hook pins v8.30.1. The content is plain prose and URLs with no secret-shaped strings.
- `git diff --check`: clean. The file ends with a newline.
- docs-immutability: adds one new draft and edits the index, both allowed
  (`.github/workflows/docs-immutability.yml:1-13`).

## External dependencies

`docs-render deps (.venv)` (the brief's only one) is present: `import markdown_it, yaml` OK
in the instance venv. No dependency was missing, so there is no NEEDS-HUMAN external
dependency.

## Worktree state left behind

The new file is marked intent-to-add (`git add -N`) in the Do worktree so the target's
`docs_links.py` sees it as tracked. Nothing else is staged and nothing is committed. The
sandbox placeholders (`.claude/*`, `.mcp.json`) are untracked and were not touched. No
push, no PR.
