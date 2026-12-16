# Build notes — issue #1200, draft proposal 0009 (iteration 7: carry-forward from v6)

## What the patch is

- **Base:** `3192c44` (`git rev-parse HEAD` in the Do worktree = `3192c4459d3a…`). This is
  the commit the brief checked on 2026-12-15 and 2026-12-16, so no fact has moved.
- **`patch.diff`:** 2 files, +598 lines, made with `git diff HEAD` over exactly those two
  paths.
  - `docs/design/proposals/draft/0009-installable-package.md`: new, 597 lines.
  - `docs/design/proposals/README.md`: one index row directly after the 0007 row
    (`docs/design/proposals/README.md:27` on base). That is the highest-numbered row here,
    because 0008 (PR #1199) is not on `3192c44`.
- **Applies cleanly:**
  - forward, onto a pristine `3192c44` tree, using a throwaway `GIT_INDEX_FILE` in
    `$TMPDIR` (`git apply --cached --check` → OK);
  - in reverse, on the worktree (`git apply -R --check` → OK).
- **Numbering:** 0009 is still free. `draft/` holds 0003–0006 and `accepted/` holds 0001,
  0002 and 0007. No fallback was needed.
- **Test file:** none, as the brief says (docs only; C4 exits 77 by design, INTEGRATION §4).
  This output directory holds `patch.diff` and this file only.

### Inputs read, and why each one beyond `brief.md`

- **`brief.md`**, plus this instance's `AGENTS.md` and `CLAUDE.md`.
- **`iteration-v6/patch.diff`.** The brief says to revise the previous draft rather than
  rewrite it. v6 is v4 revised twice, and the carry-forward cites v6's line numbers.
- **`iteration-v6/check-review.md`, `check-advisory-code-review.md` and `SUMMARY.md`.**
  - These hold the C5 finding in full ("### C5 finding").
  - The advisory review holds a P2 that sits on the same seam: the attestation option needs
    `id-token: write` before the suites.
- **`iteration-v6/build-notes.md`,** for the previous rationale. Neither it nor anything
  else here re-decides v1–v6's settled points.
- **`deferred-findings.json`,** read **only to avoid touching** its 10 held items. They are
  plan-review points that the re-plan already absorbed into the brief, plus the
  PyPI-side-removal residual that the brief excludes on purpose. This revision changes none
  of them.
- **The cited peer `0006-least-privilege-agent-identity.md`** (`:1-14`, `:500-600`), for its
  release, attestation and environment design. Also every target file the draft cites, all
  re-printed from `3192c44` (see "Facts re-checked").

## The carry-forward finding and its root cause

**C5 — P1.** The approved release wheel has no install-source verdict in CI before the
upload. The hardened modes require the *published* PyPI wheel. But the PyPI upload waits for
suite 2, and suite 2 must show a verified hardened install passing. So the first final can
never be published. The reviewer asked for a verdict for that pre-upload state that still
refuses an ordinary locally built wheel.

**The root cause is two-deep. The finding names the first layer; I fixed both, because
fixing only the first leaves a P1 the next round would find.**

1. **Install-source identity was tied to the transport (PyPI), not to the record.**
   - v6 said "an install of a published release, the PyPI wheel".
   - So the same bytes counted as a release source after the upload but not before it.
2. **The record's origin could not be established before the suites.**
   - v6 defined the **approved run** by the admission of its *publishing* job (v6 draft
     :230-231). That job runs after the suites.
   - v6 required origin to be "the approved run for that tag made it".
   - So even with a release-wheel verdict, suite 2 could not establish the origin of any
     record before the upload. The positive hardened case would still fail, now as
     "unverifiable record", which also fails closed.
   - The advisory P2 found the same knot from the mechanism side: attestation needs
     `id-token: write`, which v6 gave only to the publishing job, after suite 2. v6's
     Deferred entry ("a hash record whose origin suite 2 can establish before the release
     is published") had filed a policy contradiction as mechanism.

## The changes (decided policy; mechanism stays deferred)

All line numbers below are in the new draft, `docs/design/proposals/draft/0009-installable-package.md`.

### 1. Release wheel is identified by the record, not the index (the C5 verdict)

- **Install source** (`:146-157`). A **release wheel** is "the one wheel file that a release
  tag's approved run built and listed in its record". It is that file wherever it was
  fetched from: from PyPI, or, before the upload, from the approved run itself, whose suites
  install it in each mode. "There too it is a release source, and a verified hardened
  install of it passes" (`:150-151`).
- **Every other build stays non-release:** "a wheel or sdist built locally or by any run but
  an approved one" (`:156-157`).
- **Install mode** (`:158-167`) puts both verdicts side by side, which is what the reviewer
  asked for. "A wheel built locally and installed root-owned under one fails, while the
  approved run's own wheel, so installed by its suites, meets that requirement"
  (`:163-165`).
- **"Published wheel" → "release wheel"** in Install modes (`:86-88`), the precedence clause
  (`:162`) and suite 2 (`:205-208`). Tamper detection's pre-install check now refuses "a
  file", not "a download" (`:97`).
- **Graduation's suite-2 bullet** is now explicitly "on the run's own release wheel before
  the upload". It names "a wheel built locally" among the refused states (`:403-408`).
- **A note for the human, not in the draft:** a byte-identical rebuild elsewhere *is* the
  release file (same hash), and trusting it is harmless, since the bytes are the released
  ones. I left this out of the draft because it is an edge case inside a check (P2 under
  the brief's severity rules).

### 2. Approval comes before the record; origin has two legs

- **Publishing authorization** (`:243-257`). The job that makes the hash record runs in a
  tag-only environment that requires the maintainer's approval. "A run on a release tag
  whose record job that second environment admitted is the tag's **approved run**: a release
  is approved before its record is made, and its publishing job waits for the suites and
  for its own admission" (`:248-250`).
- **Hash record** (`:259-266`). The record job makes the record before the suites, "so they
  check the record the release will carry". The publishing job, after the suites pass,
  creates the immutable release with the record. The record is now trusted for "which files
  make up the release: the files it publishes and those an install of its wheel holds".
  That is what gives the release wheel a checkable identity.
- **Trust anchor and origin** (`:131-145`). Origin = "the approved run for that tag made it
  **and published it**, which that run does only after the release's suites have passed".
  - The release suites are "the one place that needs only the first" (`:137-139`).
  - "A check that cannot establish that it runs in those suites requires both" (`:139`).
    This sentence keeps the brief's default rule ("warns in user mode") from applying to
    this state, which would be a weakening.
  - The covered failure states gain "one that an approved run made but never published, as
    when a suite failed" (`:143-144`).
- **Why the second leg is needed.** Once the record exists before the suites, a run whose
  suites failed leaves a genuine record behind in its artifacts. Without the publication
  leg:
  - anyone with `Contents: write` could create a release carrying that record;
  - v6's own claim "Being able to create a release … is not enough" would become an
    overclaim, which the brief makes a P1.

  With the leg, that claim still holds: Security impact `:457-460`, "a record on a release
  the approved run did not publish has no established origin, even when that run made it".
- **The bound on the suites-only state** is stated too: "Before publication only the
  approved run's own suites check its record, which only the files that run built match"
  (`:462-463`). The worst case, if a check were fooled into that state, is that a genuine,
  maintainer-approved build of the tag that was not (yet) published runs as trusted. That
  is not attacker code.

### 3. Credential placement: two tag-only environments (closes the advisory P2 without a regression)

- **Release workflow** (`:232-235`). "Only its publishing job holds a credential that PyPI
  accepts, and only that job and the job that makes the hash record hold one that item 4's
  origin check accepts; neither builds the files or runs the suites, so no build backend and
  no code under test ever holds one."
- **Publishing authorization** (`:246-248`). The record job's environment has "the same rule
  and approval, which no publisher names, so its tokens cannot upload".
- **Why two environments.** My first cut put both jobs in one environment. Reviewing my own
  diff, I found that this regresses v6:
  - The PyPI trusted publisher is bound to repository + workflow file + environment, so a
    record job in that environment, approved *before* the suites, would get OIDC tokens
    PyPI accepts.
  - "Only the publishing job can upload, after the suites and the maintainer's second look"
    would then rest on the record job's `permissions:` block. That is workflow content,
    against 0006 §4 "enforced by settings, never by workflow content"
    (`0006-least-privilege-agent-identity.md:572-580`).
  - With two environments, the upload restriction stays a *setting*, as it was in v6.
- **Deferred origin entry** (`:549-558`). The two options (attestations or signatures) are
  now "made in an admitted job, the only kind that holds such a credential". The advisory
  P2 conflict is resolved at the policy level, not left as a footnote. Also open: "how a
  check establishes that it runs inside the approved run's suites".
- **Security impact.**
  - The release-workflow paragraph (`:434-449`) names both environments, and says that only
    the publishing job, after the suites, can upload.
  - It adds an honest residual: "a build backend that alters what it builds can still get
    files published through the workflow, which then records them as they are"
    (`:446-449`).
  - The trust bound (`:455-457`) lists the build backend among those who "act inside" a
    release run, so the two paragraphs agree.
- **Consistency edits:**
  - "its environments" in Alternatives (`:377`);
  - "tag-only environments" in Graduation (`:399`);
  - the audit entry (`:580`);
  - the Candidate-CI entry (`:572-574`) now says the run's own record is handed to the
    suites "without an admitted job's credential";
  - the identify entry (`:537-541`) now names telling a release wheel from a wheel built
    elsewhere as detection mechanism.

### Rejected alternatives, with their cost

| Alternative | Diff cost | Why rejected |
|---|---|---|
| (a) Only the carve-out: "the CI wheel counts as a release source" | ≈ +4 lines (one sentence in Install source, one word in Install mode) | Does not restore the invariant. Origin is "the approved run made it", and the run is not approved until the publishing job is admitted, after suite 2. So suite 2's positive case still cannot pass, now as "unverifiable". This is the latent P1 described above. |
| (b) Two-phase release: publish the immutable GitHub release (wheel, sdist, record) first, run the suites against it, upload to PyPI last | ≈ the same size in the draft | Every suite failure burns the version: a deleted immutable release's tag "can never be reused" (`0006-…:514-515`). It also publishes a record for untested files, and makes the GitHub release a second install source. |
| (c) A CI-only test record or trust root for suite 2 | ≈ +3 lines | The release gate would prove the hardened pass against a stand-in, not the production origin check. That is the same hollow evidence the Do rules forbid. |
| (d) One environment for both jobs | −2 lines compared with the chosen text | The record job, approved before the suites, would hold tokens PyPI accepts. That regresses v6's settings-enforced upload rule and breaks 0006 §4 (above). |
| (e) Keep v6's "Only its publishing job holds `id-token: write`" and force the signature option for the record | ≈ −3 lines | It decides a mechanism the brief puts under Deferred. And `id-token` is a `permissions:` key, i.e. workflow content, so it is not a settings control anyway. |

## C4 — NEEDS-HUMAN (exit 77)

C4 is structural and the brief accepts it (Falsifiability: a docs-only patch makes
`run-verify.sh` exit 77, and INTEGRATION §4 routes it to the human). No build change can or
should alter it: shipping a test for prose would be a fabricated test. The human judges
criteria 1–4 and 6 by reading at sign-off. Criterion 5 is machine-checked (evidence below).

## Please weigh at sign-off (decision-level; the draft decides them, and you may override)

1. **A second tag-only environment, with two approvals per release.**
   - The maintainer approves the record job, which starts a release, and later the
     publishing job, after seeing the suites pass.
   - Creating that environment is out of this cycle's scope, as the brief says. Its audit is
     deferred (`:580-582`).
2. **The suites-only exception to the publication leg** (`:137-139`) is bounded to records an
   approved run made (`:462-463`). How a check *establishes* that it is in those suites is
   mechanism and stays deferred (`:556-557`). When it cannot establish that, it requires
   both legs.
3. **The added residual** about a build backend that alters what it builds (`:446-449`). It
   claims less, not more. Pinning the build backend is mechanism.

## Facts re-checked on the base (`3192c44`, 16.12.2026)

- **Every `path:line` the draft cites** was re-printed with `git show 3192c44:<path>` in this
  session, in four batches:
  - ADRs 0002/0007/0008/0016/0018/0019;
  - draft 0006 `:510-511, :518-557, :526-529, :559-561, :567-570, :572-580, :585-591`;
  - `copier.yml`, `pyproject.toml.jinja`, `leaves.py` (11,797 lines), `guard.py`,
    `doctor.py`, `bootstrap-tools.sh`, `install.ps1`, `install-leaf-sandbox.sh`,
    `act.md.jinja`, `template/Makefile`;
  - the workflows, `tests/test_workflows.py` and `tests/test_update_compat.py`;
  - the architecture §8/§10 lines, and `docs/01/03/04/05/10`.

  All still say what the draft claims. This revision adds no new citation; it reuses
  0006 `:526-529`, `:559-561`, `:572-580` and `:585-591`.
- **PyPI names (moved-fact check).** `https://pypi.org/pypi/<name>/json` returned 404 for
  `pdca-harness`, `pdca_harness` and `pdca` on 16.12.2026 05:13 CET. Item 7 keeps the name
  decided (`:223-226`).
- **Scans of the draft:**
  - no "0010";
  - no relative link to the companion (#1201 appears only as an issue link, `:352`);
  - no `.oss-scanner` or `threat_model`;
  - no wikilinks;
  - no process vocabulary (brief, iteration, re-plan, P-levels, v1–v6, reviewer).
- **Frontmatter:** `created: 16.12.2026 05:13`, the time of this build. `type`, `status`,
  `author` and `tracking-issue` are as criterion 1 requires.

## Length: 597 lines against the brief's aim of about 300–400 (P3, open)

v6 had 564 lines. This revision adds +33, measured per section by heading boundaries:

| Section | v6 | v7 | Δ |
|---|---|---|---|
| Item 4 (Trust anchor, Install source, Install mode, wording) | 99 | 111 | +12 |
| Item 7 (Release workflow, Publishing authorization, Hash record) | 97 | 106 | +9 |
| Security impact | 69 | 74 | +5 |
| Deferred to implementation | 69 | 73 | +4 |
| Graduation criteria | 23 | 25 | +2 |
| Item 5 (suite 2) | 33 | 34 | +1 |
| Every other section | — | — | 0 |

Every added line serves the C5 fix and its two root-cause layers. I trimmed only where my own
additions repeated each other (Install source, Candidate CI). I did not cut v1–v6 decided
text. At iteration 7 the brief's severity rule leaves P3 open, and cutting settled text is
how a closed P1 reopens. The v6 notes list about 22 lines that could be cut without changing
any decision, if the human wants it shorter. The Graduation quality-scenarios line is **not**
one of them: the template asks for "which quality scenarios (architecture §10)"
(`docs/design/templates/proposal.md`, Graduation criteria).

## Evidence (criterion 5) and the forced refutation

All runs used either the project's own gate scripts, or the target's checkers exactly as
`.github/workflows/docs-check.yml` runs them.

| Step | Command | Result |
|---|---|---|
| **T2-docs** (advisory row) | `engine/scripts/run-docs-check.sh`, from the instance root with `PDCA_WORKTREE` set | exit 0, `PDCA-EVIDENCE: docs lint clean, site render + link audit clean`, 77 pages |
| **host-ci-docs** (gating row) | `engine/scripts/run-host-ci.sh`, from the patched worktree | exit 0, `PDCA-EVIDENCE: host CI parity on the patched tree — docs lint clean, site render + link audit clean` |
| Checker tests | `python3.12 -I -m unittest discover -s .github/docs-check` | 6 OK |
| Docs 04 permission mode | `test_docs_permission_mode.py` with the instance venv | 6 OK |
| Relative links (base-loaded checker) | `git show 3192c44:.github/docs-check/docs_links.py \| python3.12 -I -` | `729 relative links in 83 Markdown files, 0 broken` |
| ADR index (base-loaded checker) | `adr_index.py`, the same way | `16 ADRs, 0 problems` |

Run notes:
- The instance venv's Python is 3.14.4, with the pinned markdown-it-py 3.0.0 and PyYAML
  6.0.2 (`docs-check.yml:38`). The host's `python3.12` matches CI's version for the steps
  that need no renderer.
- For the permission-mode test, the bare `python3.12` lacks `markdown_it`, which CI installs
  in its "Install renderer dependencies" step. So I ran it with the venv instead.
- The new draft is marked intent-to-add (`git add -N`) so that `docs_links.py`'s
  `git ls-files` sees it, as it would see a committed file in CI.

**Refute-your-own-test answers:**

- **(a) Genuine red? Yes, on the final content.**
  - There is no named test (docs only, per the brief). For the gates that bind criterion 5,
    I recorded the final file's sha256 (`194f16d6…`).
  - I then injected two faults into my rewritten Trust-anchor bullet (`:137`): a dangling
    relative link `../../adr/0019-no-such-adr.md` and a `[[Wikilink]]`.
  - All three checkers went red and named the file and line:
    - `run-docs-check.sh` → exit 1 (`lint_docs: ERROR: …0009-installable-package.md:137:
      Obsidian wikilink`; `render_site: ERROR dangling link in output:
      design/proposals/draft/0009-installable-package.html -> ../../adr/0019-no-such-adr.md`;
      `PDCA-EVIDENCE: docs lint FAILED (rc 1), site render + link audit FAILED (rc 1)`);
    - `run-host-ci.sh` → exit 1, with the same two errors;
    - `docs_links.py` → rc 1 (`:137: broken link`).
  - I restored the snapshot, `sha256sum -c` confirmed the file byte-identical, and both gate
    scripts were green again.
  - An earlier pass did the same at `:133` on the pre-final text, with the same result.
- **(b) Production path? Yes.** The gates run the target's own checkers
  (`docs/publishing/tools/lint_docs.py`, `render_site.py --check`, and the base-loaded
  `.github/docs-check/docs_links.py` and `adr_index.py`) on the patched worktree, not a copy
  of them.
- **(c) Fixture includes the fault? Yes.** The faults went into
  `0009-installable-package.md` itself, the file the patch adds, in the passage this
  iteration rewrote. The render includes that page.
- **What no gate can show:** prose criteria 1–4 and 6, and whether the decisions are sound.
  By design those are judged by reading at sign-off (C4 exit 77 → §6).

## Commit-ready for the target

The target's `.pre-commit-config.yaml` hooks were run as they run, with the **pinned
gitleaks v8.30.1 binary** (rev `83d9cd6…`) that is already built in the local pre-commit
cache (`~/.cache/pre-commit/repohamnhskc/golangenv-default/bin/gitleaks`). I executed it in
place and did not write to the cache. Running `pre-commit run` itself would have needed a
writable `~/.cache` and a Go toolchain, which this host lacks. So each hook was run on the
same content it would see:

- **`forbid-machine-local-files`:** its regex matches neither path.
- **`gitleaks` (staged diff):** `gitleaks git --pre-commit --redact --ignore-gitleaks-allow`
  over the worktree's unstaged diff, which is exactly this patch (~42 KB) → "no leaks
  found", rc 0.
- **`gitleaks-staged-blobs`:** `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow`
  over each file's exact bytes → rc 0 for both.

Also checked:
- `git diff --check`: clean. The file ends with a newline and has no trailing whitespace.
  Every line over 92 columns is a v6 title, link or code span that cannot be broken.
- `docs-immutability`: the patch adds a new draft and edits an index, both allowed.

## External dependencies

`docs-render deps (.venv)`, the brief's only one, is present: markdown-it-py 3.0.0 and
PyYAML 6.0.2 import in the instance venv. No dependency is missing, so there is no
NEEDS-HUMAN external-dependency line.

## Worktree state left behind

In the Do worktree `pdca-harness.pdca-wt-l0`:
- the new draft is marked intent-to-add;
- `docs/design/proposals/README.md` is modified;
- nothing else is staged and nothing is committed.

The checker runs left git-ignored `__pycache__/` directories. The gate scripts rendered into
their own `mktemp` directories, not `./build`. The sandbox placeholders (`.claude/*`,
`.mcp.json`) are untracked and untouched. No push and no PR.
