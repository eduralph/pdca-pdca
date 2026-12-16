# Build notes: issue 1200, iteration 4 (draft proposal 0009, installable package)

**Base:** `eduralph/pdca-harness@main` at `3192c44`. This is the worktree's HEAD and
`origin/main` at build time. It is the same commit the brief's facts and iterations 1–3
were checked on, so no fact moved.

**Line references:**
- `draft:N` is line N of `docs/design/proposals/draft/0009-installable-package.md` in this
  patch.
- `v3:N` is line N of the iteration-3 draft (`iteration-v3/patch.diff` line N+18), which is
  how the carry-forward cites it.

**Inputs beyond `brief.md`.** The carry-forward cites `v3:205`, `:358` and `:367`, and says
not to re-submit the rejected approach unchanged. To do that I read:
- `iteration-v3/patch.diff`, `check-review.md` and `build-notes.md`;
- `deferred-findings.json`, only so my edits would not collide with the items held for you.

Nothing in that file was acted on. It is not build work.

## What the patch does

- **Draft.** `docs/design/proposals/draft/0009-installable-package.md`, 522 lines.
  - It starts from the iteration-3 draft. That draft was applied unchanged to the same base
    (`git apply --check`, then `git apply`).
  - I then changed only what the iteration-3 P1 needs, plus the consistency edits that P1
    forced.
  - Frontmatter `created:` is now this build's time.
- **Index row.** `docs/design/proposals/README.md:28` is the 0009 row, directly after the
  0007 row (`:27`), unchanged from v3.
  - 0007 is still the highest-numbered row on `3192c44`: `git ls-tree` shows no 0008 or
    0009 file.
  - #1199 (0008) has not merged.
- **Numbering.** 0009 is free on the base, so the fallback was not needed.
- **No test file.** The brief says "Test file: none". C4 exits 77 by design.

## The iteration-3 P1 (T5, the only `[impl]` finding) and what changed

The finding: "Define the trust placed in PyPI owners and maintainers. Their token-based
upload rights survive OIDC registration, so the stated workflow-only claim leaves an upload
path outside the tested-artifact gate."

**What was wrong in v3.** I checked each point against PyPI's documentation and Warehouse
source, pinned at commit `cdf1d771afffa87a0b465587346c517a7a5b0bf9`.

- **v3:367** said the release workflow "becomes the one place that can put a version on the
  index". That is false.
  - PyPI's collaborator roles: a Maintainer "can upload new releases" and an Owner "can
    upload releases".
  - `warehouse/forklift/legacy.py:897-926`: when an API token uploads to a project that
    has a trusted publisher, Warehouse emails the project's users, "once per (API token,
    project) combination", and the upload goes ahead.
  - `warehouse/packaging/models.py` has no project flag that would require trusted
    publishing. No setting closes the token path.
- **v3:358-362** said "what reaches the index was built and tested … by the release
  workflow". This is false for the same reason.
- **v3:205** ("only tested files are published") is true of the workflow. It is kept. But
  the index had a second, unguarded path.

**What v4 decides:**

1. **"Upload rights on PyPI (decided)", draft:211-236, new in item 7.** It states the two
   facts above, with sources. The project's PyPI collaborators are named as trusted parties
   of the release chain, bound by three rules:
   - **Who** (draft:220-221). Only someone who can already push a release tag in the
     repository is made a collaborator, so PyPI adds no principal.
   - **What for** (draft:222-227). Collaborators keep the project's settings: its trusted
     publisher, its collaborators, and the yanks and deletions that the RC rule governs.
     They **never upload**. There is no manual or emergency upload, not even to create the
     project: a pending trusted publisher lets the workflow's first upload create it (PyPI
     docs, "Creating a PyPI project with a Trusted Publisher"). No collaborator keeps an
     upload-capable API token, account-wide tokens included.
   - **Only the workflow's files are releases** (draft:228-236).
     - The workflow uploads every file with a PEP 740 publish attestation.
     - PyPI accepts attestations only on a trusted-publishing upload
       (`warehouse/attestations/services.py:38-46`: "Attestations are only supported when
       using Trusted Publishing").
     - PyPI verifies each attestation against the identity of the publisher that uploaded
       it (`services.py:142-160`).
     - So a file whose attestation is missing, or names another publisher, is "no part of
       a release, even inside a release the workflow made". It is handled as a compromised
       collaborator account and removed under the RC duties (draft:266-270).
     - How the index is checked is deferred.
2. **Names** (draft:192-193). "Registering is outside this proposal, and under the upload
   rights below the workflow's first upload does it". Without this, "never upload" could
   read as contradicting a hand registration.
3. **Security impact** (draft:386-442):
   - "adds four inputs";
   - the PyPI-package paragraph is corrected (draft:390-392);
   - the workflow paragraph now says "the only way a release reaches the index, though not
     the only way a file can" (draft:398-399);
   - "maintainer account on GitHub" removes the clash with PyPI's "Maintainer" role;
   - **new paragraph** "The PyPI project's collaborators" (draft:413-420): the trust bound,
     PyPI's 2FA requirement for uploads and management (PyPI blog, 2023-12-13), and the
     attestation distinction. The parallel is proposal 0006's rule for GitHub release
     assets ("There is no manual asset upload, because a manually uploaded asset would carry
     no attestation", `0006-least-privilege-agent-identity.md:523-524`);
   - **new accepted residual** (draft:440-442): a collaborator account that is taken over,
     or a token kept against the rule, can upload a stray file, and a plain install can take
     it until the file is found and removed.
4. **Graduation** (draft:365-367):
   - every published file carries the workflow's attestation;
   - every collaborator can push a release tag;
   - item 7's index check finds the attestation on every file.
5. **Open question 5** (draft:475-480): attestations at install time, which would close the
   residual window. Options:
   - (a) accept the window (the draft's stance);
   - (b) the upgrade verifies attestations with an external tool, which leaves the driver
     stdlib-only (`0008-stdlib-only-python.md:19-22` names external tools as subprocesses);
   - (c) install only by hashes recorded outside PyPI.
6. **Deferred** (draft:512-516). The existing "how the release workflow reads the index"
   bullet now covers both reads: the RC invariant and files without the attestation. It
   says why PyPI's own email cannot replace that read: it is sent once per token.

**Why this shape.** The brief's P1 class includes a supply-chain invariant that is
"provably unenforceable as stated". Rule 2 (collaborators never upload) is a trust rule
that PyPI cannot enforce. So the index-level property does **not** rest on it:

- Rule 3 is mechanically checkable whatever a collaborator does, because PyPI itself refuses
  attestations on token uploads and binds each attestation to the uploading publisher.
- A rogue second trusted publisher added by a compromised owner is caught by "names another
  publisher".
- The rule is per file because PyPI accepts new files into an existing version. A
  platform-tagged wheel slipped into a workflow release would be preferred by pip over
  `py3-none-any`; hence "even inside a release the workflow made".
- The window between a stray upload and its removal is stated as a residual (draft:440-442),
  not hidden. Closing it is Open question 5.

**Kept consistent with the decided release-candidate invariant (draft:247-261).** The
residual speaks of a stray *file*, "whatever its version". It does not say the RC rule
breaks. Under rule 3 a stray pre-release is no release candidate, so the decided RC
invariant and the residual do not contradict each other. An earlier wording of mine
("outside the tested-file gate and the release-candidate rule") would have read as a
contradiction, so I dropped it.

## Alternatives I weighed, with costs

- **(a) Trust the collaborators and add no detection.** About 6 lines. Rejected: the
  tested-artifact gate would still have an unchecked second path, so the finding would
  stand.
- **(b) Decide install-time verification now** (Open question 5, option (b) or (c)).
  - Cost: the "Default install location" paragraph (draft:117-128) and a graduation bullet
    change, about 8 more lines.
  - It adds either a Sigstore-capable external verifier on the host, or a new trusted hash
    channel. The latter is a fifth input for Security impact.
  - Rejected for this round: it decides a mechanism and a new dependency beyond the P1's
    ask, with ADR-0008 implications. It is offered to you as Open question 5 instead.
- **(c) No human collaborators.** Impossible: a PyPI project needs an owner, and owners
  register the trusted publisher.
- **(d) A PyPI organization account.** It does not change any member's token rights, so it
  solves nothing here.
- **(e) Rely on PyPI's token-upload email as the detection.** Rejected: it fires once per
  (token, project) (`legacy.py:900`). It is listed in Deferred as not sufficient alone.

## Facts checked during this run

All checks were run on 2026-12-16.

- **PyPI docs:**
  - collaborator roles;
  - trusted-publisher security model, which says "Trusted Publishers are registered to
    projects, not to users" and "treat your Trusted Publishers as if they are API tokens";
  - attestations, which say "PyPI will reject non-Trusted Publisher attestations at upload
    time", and that `pypa/gh-action-pypi-publish` produces them by default;
  - attestation security model, which says a release "attested by a new identity … or has
    no attestation at all" is observable;
  - Integrity API;
  - pending publishers, which "create the project when used for the first time" but do not
    reserve the name.
- **PyPI blog, 2023-12-13.** 2FA has been required since 2024-01-01 for uploads and
  management actions.
- **Warehouse at `cdf1d771…`:**
  - `forklift/legacy.py:897-926`;
  - `attestations/services.py:38-46` and `:142-160`;
  - `packaging/models.py`, which has no require-trusted-publishing flag.

  The draft links pinned permalinks, so the cited lines cannot drift.
- **PyPI names.** `pdca-harness`, `pdca_harness` and `pdca` still return 404 from
  `pypi.org/pypi/<name>/json` (checked at 01:08 CET). draft:190-191 stands.
- **Target cites added this round:**
  - `0006-least-privilege-agent-identity.md:523-524`: the "no manual asset upload" sentence;
  - `0008-stdlib-only-python.md:19-22`: stdlib-only driver, with external tools as
    subprocesses.
- **All 67 backticked `path:line` cites** were resolved by a script against `3192c44`. It
  printed each cited span (0 unresolved, 0 out of range), and I read every one against its
  claim; all match.
  - The extensionless `template/Makefile:16`, `:53-61`, `:77-78` and `:77` are outside the
    script's pattern, so I checked them by hand. They match.
  - No "0010" anywhere. The companion is #1201 by issue link only (draft:323).

## Length: 522 lines against "about 300–400"

v3 had 469.

| Section | Lines |
|---|---|
| Item 7 | 112 |
| Item 4 | 70 |
| Security impact | 60 |
| Deferred | 41 |
| Item 5 | 37 |
| Core decision | 33 |
| Motivation | 27 |
| Graduation | 25 |
| Open questions | 25 |
| Instance surface | 23 |
| Constraints | 19 |
| Alternatives | 17 |
| Backward compatibility | 13 |

The P1 fix costs about 53 lines:

| Addition | Lines |
|---|---|
| Decided paragraph | 26 |
| Security paragraph | 9 |
| Residual | 3 |
| Graduation | 2 |
| Open question 5 | 6 |
| Deferred merge | +2 |
| Names clause and reflow | about 5 |

I made up about 4 of those by tightening my own text: the email fact moved into item 7, and
the Security paragraph was shortened. I did **not** cut text that earlier rounds reviewed.
Every P1 in rounds 1–3 was a cross-item contradiction, and a trim of reviewed text is how one
reappears. The new text has no procedure: no algorithm, step order, fixture or flag.

## Checks run on the patched worktree

| Check | Result |
|---|---|
| T2-docs row (`engine/scripts/run-docs-check.sh`, from the instance root, `PDCA_WORKTREE` set) | lint OK; 77 pages; link audit OK; exit 0 |
| host-ci-docs row (`engine/scripts/run-host-ci.sh`, from the worktree) | "docs lint clean, site render + link audit clean"; exit 0 |
| `.github/docs-check/docs_links.py` (`python3 -I`) | 730 relative links in 83 Markdown files, 0 broken |
| `.github/docs-check/adr_index.py` | 16 ADRs, 0 problems |
| `unittest discover -s .github/docs-check` | 6 tests OK |
| `docs/publishing/tools/test_docs_permission_mode.py` | 6 tests OK |
| `git diff --check` | clean |
| Apply check | `patch.diff` applies to `3192c44` in a throwaway index (`$TMPDIR`). Blobs equal the worktree's: README `1d7fc2c`, draft `59bff7c` |

**Commit hooks** (`.pre-commit-config.yaml`): the machine-local filename filter and gitleaks.
There is no formatter.

- Neither path matches the filter regex.
- `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` exits 0 on both files,
  including the new Warehouse permalinks with their 40-hex SHA.
- There is no `.gitleaks.toml` and no policy under `.secret-guard/`, so the default rules
  apply.
- I used local gitleaks 8.21.2; the hook pins v8.30.1. I did not run `pre-commit run`: it
  would install the pinned hook into `~/.cache/pre-commit`, outside my write roots.
- Template parity (rubric): the patch touches no `template/` path, no workflow pin and no
  `pdca.toml` key. `docs/design/` is not rendered into instances (`copier.yml:13`).

## Forced refutation

- **(a) Genuine red? Yes, for what can be checked mechanically.** The substance of this
  round's P1, whether the trust model is adequate, is judged by reading. C4 exits 77 by
  design (brief, "Falsifiability"). Within that:
  - **Artifact presence.** On `3192c44` the draft is absent (`git cat-file -e` fails) and
    the README has 0 `| [0009]` rows. The patched tree has the draft and exactly 1 row, at
    `:28`, after 0007 at `:27`.
  - **The specific defect.** The v3 draft contains "becomes the one place that can put a"
    (1 hit). v4 has 0. "Upload rights on PyPI (decided)" goes from 0 in v3 to 1 in v4. This
    is adjacent evidence that the false claim is gone, not proof that the new model is
    sound.
  - **NC1, a broken relative link** appended to the real draft:
    - T2 exit 1 ("1 dangling output link(s), 1 unresolved source link(s)");
    - host-ci exit 1;
    - `docs_links.py` exit 1.
  - **NC2, an Obsidian wikilink** appended:
    - T2 exit 1 ("Obsidian wikilink [[...]]" at `:524`);
    - host-ci exit 1;
    - `docs_links.py` exit 0, as expected: a wikilink is not a relative link.
  - **Restoring.** After each control the file was truncated back to its original size.
    The sha256 equals the original (`a0ebbfee…`), and the blob equals the patch's
    (`59bff7c`).
- **(b) Production path? Yes.** The gates ran the target's own checkers on the patched
  worktree, through this instance's gate scripts and the workflow's own invocations:
  `lint_docs.py`, `render_site.py --check`, `docs_links.py` and `adr_index.py`. Nothing was
  a copy.
- **(c) Fixture includes the fault? Yes.** The fixture is the real worktree at the base
  commit plus the actual patch. The negative controls injected their faults into the real
  draft file.

## For the human at sign-off

No external dependency was missing, so there is no `NEEDS-HUMAN external dependency`
marker. The brief's one dependency, `docs-render deps (.venv)`, is present:
`markdown_it 3.0.0` and `yaml 6.0.2` import in the instance `.venv`, and both docs gates ran
with them.

1. **Read the new decided rules** at draft:211-236. They have operational consequences:
   - no PyPI API token exists for anyone, ever;
   - the PyPI project is created by the release workflow's first upload, through a pending
     trusted publisher. So the name cannot be reserved before that upload. A squatter in
     between hits the Names contingency (draft:190-194).
2. **The residual window** (draft:440-442). It is accepted by default. Open question 5
   (draft:475-480) is your call if you want it closed.
3. **The deferred C5 item** held for you (registry-side removal of the last final) is
   untouched. The Deferred bullet keeps v3's "a removal on PyPI's side" wording (draft:514).
4. **Length**: 522 lines (see above).

**Worktree state left behind** (the harness reclaims it):

- The new draft is marked intent-to-add (`git add -N`) in the worktree's index, so the
  `git ls-files`-based `docs_links.py` sees it as CI will. That is the only git state I
  changed.
- The throwaway apply-check index is in `$TMPDIR`, not in the worktree.
- The sandbox's `.claude/*` and `.mcp.json` placeholders were not staged or touched.
