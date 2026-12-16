# Build notes — issue #1200, draft proposal 0009 (iteration 6: carry-forward from v5)

## What the patch is

- Base: `3192c44` (`git rev-parse HEAD` in the Do worktree = `3192c4459d3a…`, the same commit
  the brief checked on 2026-12-15 and 2026-12-16).
- `patch.diff`: 2 files, +565 lines, generated with `git diff HEAD` over exactly the two
  paths. `git apply -R --check` on the worktree passes, so it applies forward on `3192c44`.
  - `docs/design/proposals/draft/0009-installable-package.md` (new, 564 lines).
  - `docs/design/proposals/README.md`: one index row right after the 0007 row
    (`docs/design/proposals/README.md:27` on base). That is the highest-numbered row on this
    base, because 0008 (PR #1199) is not on `3192c44`.
- **Numbering:** 0009 is still free. `draft/` holds 0003–0006, `accepted/` holds 0001, 0002
  and 0007, and `git cat-file -e 3192c44:…/0009-installable-package.md` fails. No fallback
  was needed.
- **Test file:** none, as the brief says (docs only; C4 exits 77 by design, INTEGRATION §4).
  This output directory holds `patch.diff` and this file only.

### Inputs read, and why each one beyond `brief.md`

- `brief.md`, plus this instance's `AGENTS.md` and `CLAUDE.md`.
- `iteration-v5/patch.diff`. The brief says to revise the previous draft rather than
  rewrite it. v5 is v4 revised once, and the carry-forward cites v5's line numbers.
- `iteration-v5/check-review.md` and `iteration-v5/check-advisory-code-review.md`. The
  carry-forward block cuts off in the middle of its fourth finding ("Two rules in the draft
  give it different verdicts:."). These two files hold the four findings in full.
- `iteration-v5/build-notes.md`, `check-gates.md` and `session-carry-forward`, for my own
  earlier rationale and the gate shapes.
- `deferred-findings.json`. The carry-forward names it as held for the human, so I read it
  **only to avoid touching those points**. Its 10 items are plan-review points the re-plan
  already absorbed, plus the PyPI-side-removal residual that the brief excludes on purpose
  (brief "Not a P1"). This revision changes none of them.
- The cited peer `docs/design/proposals/draft/0006-least-privilege-agent-identity.md`, and
  every target file the draft cites. I re-opened each one on `3192c44` (see below).

## The carry-forward, finding by finding

Line numbers are in the new draft (`docs/design/proposals/draft/0009-installable-package.md`)
unless a path is given.

### 1. C5 — P1: no fail-closed outcome when the record's origin cannot be established

**The finding.** v5 said that anyone who can create a release is a trusted party "while no
attestation binds the record" (v5 draft :411-413). `Contents: write` can create a release
on a tag before the workflow does (`0006-least-privilege-agent-identity.md:526-529`), so
that release can hold an immutable, forged record that no one approved.

**The change (decided policy, mechanism deferred):**
- Item 7 defines the **approved run**: a run whose publishing job the tag-only environment
  admitted (:230-231). The approved run creates and publishes the immutable release that
  carries the record (:239-241). Item 4's tamper-detection paragraph names it as the
  record's author (:89-90).
- Item 4, "Trust anchor and origin" (:129-138), decides the policy. Nothing trusts a
  record, not the supported install and not the driver, until its **origin** is
  established: the approved run for that tag made it. Otherwise the record is unverifiable
  and **fails closed in every mode**. That covers a mutable release
  (`0006-…:559-561`) and a release that `Contents: write` created before the workflow did
  (`0006-…:526-529`). The existence of a release, even an immutable one, never establishes
  origin.
- Security impact (:423-435) drops the carve-out. Detection does not hold against an
  administrator, against whoever can approve or act inside a release run, or against
  whoever can change the checker. Being able to create a release "is not enough": such a
  release fails closed, so creating one first is, like deletion, a DoS and not a bypass.
- Deferred (:519-525) gives two mechanism options for establishing origin:
  - the build-provenance attestation design that 0006 already lays out for its release
    assets (`0006-…:510-511`, `:518-557`), checked with `gh`;
  - a signature by a key that only the environment's admitted jobs receive (`0006-…:585-591`).
- ADR-0008 bullet (:307-311): the origin check uses no third-party package. ADR-0008
  itself allows `gh` as a subprocess (`docs/design/adr/0008-stdlib-only-python.md:21-22`).
  Without this bullet, the old wording "with the standard library alone" would contradict
  the `gh` option.
- Graduation (:376-384): the release is published by the approved run, and suite 2 shows
  that "a record whose origin is not established" starts no model leaf.

**Why the policy is enforceable, not only stated.** The brief makes "provably
unenforceable" a P1, and a policy no mechanism can meet would also be a P0, because every
record would fail and the core decision could not work. So I checked that the option set
is real:
- 0006 `:526-557` already designs this binding for its own assets: an attestation by the
  release workflow at the tag, trigger `push`, bound to an approved run, with release tags
  reserved to the maintainer (`:510-511`);
- `gh` is a tool the driver already runs and `doctor` already checks
  (`template/src/pdca_harness/doctor.py:1117-1124`).

**Rejected alternatives:**
- *Keep the carve-out and call release creators trusted.* That is the flagged defect: it
  leaves an unapproved record inside the trust boundary. Cost is not the reason for
  rejecting it.
- *Decide the mechanism now* (attestation + `gh` + run-attempt binding). That breaks the
  brief's design-depth rule (mechanism goes to Deferred). It would also pull in roughly
  the 40 lines of 0006 `:518-557`. In 0009 that is about +15–20 lines of procedure, against
  the chosen +18 lines spread over policy, trust bound and one deferred entry.

### 2. T5 — P1: one sdist graduation requirement

**The finding.** v5's Graduation required "the sdist and wheel its suites installed"
(v5 :362), while its Deferred list left open "whether a release also installs from the
sdist" (v5 :523).

**The change.** One requirement, decided in item 7 (:222-225): the suites install the
wheel, the package's one supported install file. The sdist is published as its source,
not as an install path. Its evidence is that it is the tested wheel's only build input
(the brief's own wording for the v4 P3). A wheel built from the sdist anywhere else is a
non-release source (item 4).
- Graduation (:376-380): "the wheel its suites installed and the sdist that wheel was
  built from".
- Deferred (:554-557) keeps only the bounded part, as the brief requires the entry to stay.
  The evidence covers the release run's own build, not a rebuild elsewhere. "Whether to add
  a reproducibility check is open; graduation does not wait on it."

This is consistent with decisions the draft already made:
- the hardened modes take the published wheel only (:86-87);
- Install source already treats "a wheel or sdist built locally" as a non-release source
  (:145);
- item 5's rule that no supported path goes unexercised by release CI now holds, because
  the sdist is not a supported install path.

The v2 settled point ("evidence for the published sdist as well as the wheel") holds:
exact-file upload with no rebuild (:220-222), plus the wheel being built only from it.

**Rejected alternative:** *make the suites also install from the sdist.* That creates an
install path the hardened modes forbid, so the draft would contradict itself again. It
would also add a suite dimension: install from the sdist in each supported mode, which
for user mode plus two hardened modes is 3 more suite-2 legs. The chosen form costs +3
lines in item 7, ±1 in Graduation, and +2 in Deferred.

### 3. Advisory — P1: two decided rules gave one state different verdicts

**The finding.** Take a hardened declaration over a non-release source, for example a
locally built wheel installed root-owned. v5's Install source rule gave it WARN, while its
Install mode rule gave it FAIL.

**The change.** Install source (:139-146) now opens with "Unless a hardened mode is
declared (next state), every other source is judged by today's seed-denial rule". Install
mode (:147-155) states the precedence in bold: "a hardened declaration takes precedence
over the eject treatment", with that exact example failing. This is the reviewer's
suggested sentence. It also matches the brief's "never quietly downgraded" and the default
"Any other state" rule (:156). Graduation suite 2 (:381-384) adds "a hardened declaration
over a non-release source".

**I restructured rather than only appending the sentence.** The clause now governs both
the eject sentence and the "any other source" sentence, so an ejected instance under a
hardened declaration cannot be read as both "named without a warning" and "fails".

**Rejected alternative:** let the eject treatment win, so the state gets WARN. That
contradicts the brief's Install-mode rule ("fails and is never quietly downgraded") and
the brief's default.

### 4. C4 — NEEDS-HUMAN (exit 77)

This is structural and the brief accepts it (Falsifiability: a docs-only patch makes
`run-verify.sh` exit 77, and INTEGRATION §4 routes it to the human). No build change can
or should alter it: shipping a test for prose would be a fabricated test. The human judges
criteria 1–4 and 6 by reading at sign-off. Criterion 5 is machine-checked (evidence below).

## One consistency fix beyond the four findings — please weigh at sign-off

**Existing ejects and `doctor --strict`.** v5 said existing rendered instances "keep
working unchanged". It also gave a source run an unverified-source WARN row "which
`--strict` escalates". An eject's driver is an editable install of its rendered source
(`template/scripts/bootstrap-tools.sh:88`), and the docs recommend `pdca doctor --strict`
for CI (`docs/01-render-and-integrate.md:506`). Read literally, every existing instance's
documented CI would turn red after the update, contradicting "unchanged". A reviewer could
fairly call that a P1 under "two decisions contradict".

**The fix:**
- An ejected instance's own rendered source is the eject itself, which `doctor` names
  without a warning (:141-142).
- The unverified-source WARN stays for every other non-release source, as the brief
  requires (:142-145).
- Backward compatibility (:466-478) says a `--strict` run is unaffected for ejects and
  still escalates the WARN for any other source checkout.
- How the driver tells an eject's own source from any other is a deferred mechanism
  (:508-511).
- The "behind the newest final" warning is scoped to package instances (:126-128, :315-318,
  :558-560), so ejects gain no new row.

**Why this reading of the brief.** The brief's Install-source text says other sources are
"treated *as* an eject … and `doctor` reports it as an unverified source in a WARN row".
The WARN attaches to those other sources, not to the eject they are likened to. Nothing in
the brief puts a WARN on a genuine eject.

**Rejected alternative:** keep the WARN on ejects and reword Backward compatibility to
admit a CI break. That breaks the documented `--strict` CI of every existing instance and
gains no security, because the eject is judged by today's rule either way. Cost of the
chosen fix: +5 lines.

## P2/P3 items from the v5 reviews

The brief's severity rule leaves P2/P3 for implementation. I took the two that cost one
line each and change no decision, and left the rest:
- *Taken:* the P2 ordering gap. Suite 2 needs a record it can check before publication,
  so the "Candidate CI needs inputs" entry now names it (:539-541).
- *Taken:* the P3 cosmetic 114-column line in Confinement is rewrapped (:99-108).
- *Not taken:* the P3 that "no PyPI collaborator holds an upload token" (:379-380) cannot
  be checked. It rewords a v3-settled point and changes no decision; it is left for
  implementation.
- *Not taken:* the P3 on length (below).

## Facts re-checked on the base (`3192c44`, 2026-12-16)

- **Every `path:line` the draft cites was printed and read on the base in this session.**
  All of v5's citations still hold (the base has not moved).
- **New citations, all verified:**
  - `docs/01-render-and-integrate.md:506` (`pdca doctor --strict … — for CI`);
  - `docs/design/adr/0008-stdlib-only-python.md:21-22` ("External tools (`git`, `gh`, …)
    are invoked as subprocesses and checked by `pdca doctor`");
  - in `0006-least-privilege-agent-identity.md`:
    - `:526-529` (the `Contents: write` race, and "publication by the workflow cannot be
      proven");
    - `:510-511` (the tag ruleset reserving tags to the maintainer);
    - `:518-557` (the release workflow, the attestation design and the binding to an
      approved run);
    - `:585-591` (secrets live only in environments, which admit only listed refs and
      require approval).
- **PyPI names (moved-fact check):** `https://pypi.org/pypi/<name>/json` returned 404 for
  `pdca-harness`, `pdca_harness` and `pdca` on 16.12.2026 04:33 CET. Item 7 keeps the name
  decided (:210-213).
- **Scans of the draft:** no "0010", no relative link to the companion (#1201 appears only
  as an issue link, :330), no `.oss-scanner` or `threat_model`, no wikilinks, and no
  process vocabulary (brief, iteration, re-plan, P-levels, v1–v5).

## Length: 564 lines against the brief's aim of about 300–400

This revision adds 34 lines to v5's 530. Every one comes from the carry-forward:

| Change | Lines |
|---|---|
| C5 origin: policy, approved-run definition, trust bound, deferred options, ADR-0008, graduation | +18 |
| Eject / `--strict` consistency | +5 |
| T5 sdist | +5 |
| Precedence | +5 |
| P2 record in candidate CI | +1 |

Nothing else grew. I did not attempt the 300–400 aim:
- the brief says "start from the v4 draft and revise it … Do not rewrite from scratch";
- this cycle only rebuilds for P0/P1;
- every v5 paragraph passed review, and cutting decided text is how a settled point
  regresses into a P1.

If the human wants it shorter, these cuts change no decision, about −22 lines in total:
- the Deferred entries carried over from v4: the import-path check (:529-530, −2), the
  hardened install location (:531-535, −5) and predecessor selection (:561-564, −4);
- the Graduation "Quality scenarios" line (:391-393, −3);
- the residual bullet on shell startup files, PATH and `sudo` (:458-460, −3);
- Backward compatibility's install-step bullet, which repeats Fitness to purpose (:473-476,
  −4).

Reaching about 400 would mean cutting about 160 lines of decided content, which the brief's
criteria and the v1–v4 settled list require.

## Evidence (criterion 5) and the forced refutation

All runs use the project's own gate scripts, or the target's checkers exactly as
`.github/workflows/docs-check.yml` runs them. The interpreter is the instance venv's
`python3` (3.14.4) with the pinned renderer dependencies (markdown-it-py 3.0.0,
PyYAML 6.0.2, as `docs-check.yml:38` pins them).

- `engine/scripts/run-docs-check.sh` (the **T2-docs** row, run from the instance root with
  `PDCA_WORKTREE` set) → exit 0, `PDCA-EVIDENCE: docs lint clean, site render + link audit
  clean`.
- `engine/scripts/run-host-ci.sh` (the gating **host-ci-docs** row, run from the patched
  worktree) → exit 0, `PDCA-EVIDENCE: host CI parity on the patched tree — docs lint clean,
  site render + link audit clean`.
- The rest of `docs-check.yml`, with the new file marked intent-to-add so that
  `git ls-files` sees it:
  - the checkers' own tests: 6 OK;
  - `test_docs_permission_mode.py`: 6 OK;
  - `docs_links.py`: `729 relative links in 83 Markdown files, 0 broken`;
  - `adr_index.py`: `16 ADRs, 0 problems`.
- The render to `./build` (git-ignored, `.gitignore:10`) contains
  `design/proposals/draft/0009-installable-package.html`, and both proposal index pages
  link to it.

**Refute-your-own-test answers:**

- **(a) Genuine red? Yes.**
  - There is no named test (docs only, per the brief). For the gates that bind criterion
    5, I recorded the file's sha256 (`6e99b3aa…`). I then injected two faults into the file
    under check at :65: a dangling relative link `../../adr/0019-no-such-adr.md` and a
    `[[Wikilink]]`.
  - All three checkers went red, naming the file and line:
    - `run-docs-check.sh` exit 1 (`lint_docs: … :65: Obsidian wikilink`; `render_site:
      ERROR dangling link in output: design/proposals/draft/0009-installable-package.html
      -> ../../adr/0019-no-such-adr.md`; `PDCA-EVIDENCE: docs lint FAILED (rc 1), site
      render + link audit FAILED (rc 1)`);
    - `run-host-ci.sh` exit 1 with the same two errors;
    - `docs_links.py` rc 1 (`:65: broken link`).
  - I reverted the edit, `sha256sum -c` confirmed the file byte-identical, and all three
    were green again.
- **(b) Production path? Yes.** The gates run the target's own checkers
  (`docs/publishing/tools/lint_docs.py`, `render_site.py --check`,
  `.github/docs-check/docs_links.py` and `adr_index.py`) on the patched worktree, not a
  copy of them.
- **(c) Fixture includes the fault? Yes.** The faults went into
  `0009-installable-package.md` itself, the file the patch adds, and the render was
  confirmed to include that page.
- **What no gate can show:** prose criteria 1–4 and 6, and whether the decisions are
  sound. By design those are judged by reading at sign-off (C4 exit 77 → §6).

## Commit-ready for the target

- `.pre-commit-config.yaml` hooks, run as the hooks run them. `pre-commit` itself would
  fetch the pinned gitleaks into `~/.cache`, which is outside my write roots.
  - `forbid-machine-local-files`: neither path matches its regex.
  - gitleaks, both hooks (`gitleaks stdin --no-banner --redact --ignore-gitleaks-allow`
    over each file's exact content): rc 0 on both. The local gitleaks is 8.21.2, while the
    hook pins v8.30.1. The content is prose and URLs with no secret-shaped strings.
- `git diff --check`: clean. The file ends with a newline and has no trailing whitespace.
- `docs-immutability`: the patch adds a new draft and edits an index, both allowed
  (`.github/workflows/docs-immutability.yml:7-13`, "Adding new documents and editing
  indexes/READMEs stays allowed").

## External dependencies

`docs-render deps (.venv)`, the brief's only one, is present (markdown-it-py 3.0.0 and
PyYAML 6.0.2 import in the instance venv). No dependency is missing, so there is no
NEEDS-HUMAN external-dependency line.

## Worktree state left behind

In the Do worktree:
- the new draft is marked intent-to-add (`git add -N`) so the target's `docs_links.py`
  sees it as tracked;
- `docs/design/proposals/README.md` is modified;
- a git-ignored `build/` directory holds the CI-shaped render.

Nothing is staged beyond the intent-to-add entry, and nothing is committed. The sandbox
placeholders (`.claude/*`, `.mcp.json`) are untracked and untouched. No push and no PR.
