# Build notes: issue 1200, iteration 2 (draft proposal 0009, installable package)

Base: `eduralph/pdca-harness@main` at `3192c44`, the worktree's HEAD and the same commit the
brief's facts were checked on, so no fact moved. All `draft:N` cites below are lines of the
new `docs/design/proposals/draft/0009-installable-package.md` in this patch.

## What the patch does

- New `docs/design/proposals/draft/0009-installable-package.md`, 464 lines. It is built
  from `docs/design/templates/proposal.md` (same frontmatter keys, blockquote and seven
  sections), with frontmatter and voice taken from
  `docs/design/proposals/draft/0006-least-privilege-agent-identity.md:1-14`.
- One index row at `docs/design/proposals/README.md:28`, directly after the 0007 row
  (`:27`). 0007 is the highest-numbered row on this base: #1199 (0008) has not merged, and
  `git ls-tree -r 3192c44 docs/design/proposals` has no 0008 or 0009 file.
- **Numbering:** I used 0009, which is free on the base. 0008 stays reserved for #1199, so
  the fallback was not needed.
- **No test file:** the brief says "Test file: none". C4 exits 77 by design.
- `patch.diff` covers only those two paths. It applies cleanly to `3192c44`: I ran
  `git apply --cached --check` against a temporary index read from HEAD, then applied it
  there. The applied blobs match the worktree files exactly (draft blob `242b395`).

## Carry-forward: how each finding was addressed

1. **C5 P1: the release-candidate (RC) invariant must hold continuously.** v1 had only
   "no RC before a final exists" (v1 draft:210-215). An RC could become selectable later,
   once the only final was withdrawn. v2 (draft:223-244) makes the invariant a standing
   rule about the index:
   - It defines a *plain* install, and an *eligible* final: on PyPI, not yanked, and its
     `Requires-Python` admits the interpreter.
   - "at every moment that a candidate is on PyPI and not yanked, every interpreter that
     the candidate admits has an eligible final."
   - It adds two duties:
     - upload an RC only if the rule still holds with that RC added (this also covers
       "no RC before the first final");
     - yank or delete a final only if the rule still holds without it. Otherwise, yank the
       exposed RCs first or publish a fixed final first.

   The `Requires-Python` clause covers the second way a final can stop satisfying a
   request. How the workflow reads the index, and whether a scheduled job watches it, are
   listed under Deferred (draft:462-464). Wording: deletion and `Requires-Python` are
   stated as causes that "can leave the candidates as the only match". For yanking,
   draft:229-230 says only that an installer "may also pass over a yanked one" (PEP 592).
   I did not verify how each installer handles yanked files. Counting a yanked final as
   ineligible is the conservative reading, so the rule holds either way.
2. **T5 P1, three parts.**
   - *Supported platforms vs release coverage.* v1 called the package supported on Linux
     **and macOS** (v1:136, :154), while every suite ran on Linux only (v1:175-178). v2:
     - The package is supported on Linux only (draft:157-161).
     - The invariant now reads "A shape is supported on a platform only while the release
       CI runs that shape's suites there" (draft:163-165).
     - Platforms are decided as Linux (draft:187-190).
     - The eject is supported on Linux, where `render-check.yml:26` exercises it, and is
       best-effort elsewhere (draft:159-161). v1's eject line, "supported wherever
       rendering is supported today" (v1:156), would have broken the new invariant.
   - *Gate for the first packaged release.* draft:181-185 decides that the first packaged
     release, its RCs and its final need suites 1 and 2 only. Suite 3 is required from the
     second packaged release on. Nothing is lost: until then no instance runs the package,
     and suite 1 covers every existing (ejected) instance.
   - *Workflow-permission claim.* v1 said every other job is read-only "as the existing
     workflows are" (v1:194-195). That is false:
     - `triage-new-issue.yml:18-19` grants `issues: write`;
     - `welcome-first-time-contributor.yml:19-20` grants `pull-requests: write`.

     v2 (draft:204-207) states the read-only rule for the new workflow only and says it is
     not today's norm. v1 also cited `render-check.yml:56-57` for the `test_workflows.py`
     requirement. v2 cites the test itself (`tests/test_workflows.py:1-13`, `:79-83`). The
     Security impact section also names the two workflows that already request
     `id-token: write` (`scorecard.yml:23`, `triage-priority.yml:87`). Their tokens name
     another workflow file, so they cannot publish (draft:368-370).
3. **P1: eject vs the confinement verdict.** v1 failed every user-writable install,
   "an editable checkout" included (v1:138-140), before every model leaf (v1:111-115). That
   covered today's rendered instance, which runs `pip install -e .` into a user `.venv`, and
   so contradicted "keeps today's confinement". v2:
   - A new **Scope of the verdict (decided)** (draft:110-120): the verdict covers the
     package shape only. An ejected instance is judged by today's rule, the seeds' denial of
     the instance root (`leaves.py:6288-6301`), and keeps that rule's known gaps
     (`10-quality-risks-glossary.md:46`; interactive leaves; `sandbox = false`, per
     `docs/04-do.md:1220-1222`). The driver identifies its shape positively; when it
     cannot, the package rule applies and fails closed. The detection mechanism stays
     deferred (draft:444-445).
   - The user-writable bullet (draft:139-142) now names "an editable install of a checkout
     outside the instance" and adds "An ejected instance's own `.venv` is the eject shape,
     not this case."
   - Graduation (draft:339-340) requires that an ejected instance still runs its model
     leaves under today's rule. Windows, which is eject-only, therefore keeps running.
4. **P1: macOS support vs release CI.** I took the finding's option (a). macOS is not
   supported for the package until a macOS runner joins suites 2 and 3 and a location that
   meets the invariant is named (draft:143-146). Open question 3 (draft:419-422) lists both
   options. I rejected (b), deciding a macOS location now, because the default location
   item 4 decides (`/usr/local/lib/pdca-harness/`) is commonly user-owned on an Intel
   Homebrew Mac. That is the same kind of platform question as Windows, as the finding
   says, and the brief gives no fact to settle it with.
5. **Code-review P3s** (fixed although the brief defers P2/P3, because they are factual
   cites):
   - `_fenced` now cites `leaves.py:4532-4537` (draft:443);
   - `sandbox-install` now cites `template/Makefile:77-78` (draft:134);
   - "today's" before `v0.60.0-rc2` is dropped (draft:220).

The 9 deferred findings in `deferred-findings.json` are for the human, so I left them
alone. The brief's 9 known mechanism items are all listed under "Deferred to
implementation" (draft:431-464), with two more that the v2 decisions created: how the
import-path clause is checked, and how the RC rule's index is checked or watched.

## Other changes from v1, and why

- **Supersession** (draft:70-76). ADR-0019 stamps whole documents
  (`0019-supersession.md:21-33`). So "supersedes ADR-0007 in part" now says how that
  works: the successor ADR supersedes ADR-0007 as a document, restates the part that still
  holds (Copier as the eject, updated with `copier update`), and is numbered only when it
  is written.
- **Wheel-only administrator install** (draft:125-127). Building an sdist as root would run
  its build backend as root. Security impact (draft:362-363) relies on this.
- **Alternative (d)** (draft:327-329): a user-owned environment inside the instance root.
  Rejected, because a leaf that nothing confines could still rewrite the driver.
- **Accuracy hedges from the final read-through.** A leaf with passwordless or cached
  `sudo` holds the administrator's rights. The Fitness sentence now says "without the
  administrator's rights" (draft:134-136), and the passwordless-`sudo` case is listed as an
  accepted residual (draft:390-392).
- **Version source** is static in the release commit (draft:246-252). I checked what that
  does to release practice: `v0.60.0-rc1`, `v0.60.0-rc2` and `v0.60.0` are already on
  three different commits (`479b82f`, `15df13e`, `ed160f9`). Giving each tag its own
  static version therefore changes no tagging practice.

## Length: 464 lines against "about 300–400"

Per section: Motivation 30, Core decision 36, Item 4 68, Item 5 37, Item 7 81,
Constraints 20, Instance surface 20, Alternatives 18, Graduation 21, Security impact 43,
Backward compatibility 15, Open questions 21, Deferred 34.

v1 had 418 lines. The new decided text that the carry-forward required adds about 50:
scope of the verdict (11), first packaged release (5), the platforms invariant (4), the RC
standing rule (about 22 against v1's 6), the macOS bullet and its open question (8), and
the permission correction (3). I recovered some of that: I removed v1's list of workflow
files (v1:188-190) and shortened several passages.

I stopped trimming at 464 lines. What remains is either a template section (Security
impact, 43 lines, carries the three inputs that criterion 6 names) or mandated by the
brief (the Deferred list, 34 lines). The draft contains no procedure: no algorithm, no
hash input, no step order and no fixture shape. Interpreter flags (`-P`/`-I`) and `RECORD`
details appear only in the Deferred list, where the brief puts them.

## Alternatives I weighed for this iteration

- **RC rule: never upload RCs to PyPI at all.** This would make the invariant hold
  trivially. I did not decide it, because where RCs go is a release-practice choice the
  brief defers. The standing rule allows it anyway: an implementation that never uploads
  satisfies "upload only if the rule holds" trivially. Cost of the standing rule instead:
  draft:223-244, 22 lines against v1's 6.
- **Eject: hold it to the package rule.** This would fail every existing instance and every
  native Windows host, which is the contradiction the reviewer found. Rejected.
- **Item 5: leave platforms entirely to an open question.** That would leave an in-scope
  item without a decision (P1 under the brief). Rejected: Linux is decided, and only the
  extension to macOS and Windows stays open.

## Facts re-checked during this run

- **PyPI:** the JSON API returns 404 for `pdca-harness`, `pdca_harness` and `pdca` on
  2026-12-15 (draft:194-195).
- **Driver size:** `template/src/pdca_harness/leaves.py` is 11,797 lines (`wc -l`;
  draft:29).
- **Issues:** I fetched #1118, #1079, #1058, #1059, #1195–#1197, #342, #495 and #1201 from
  the public GitHub REST API, because `gh` is not authenticated in the sandbox. #1201's
  title says "proposal 0010", but the draft refers to it only by issue link
  (`grep 0010` finds nothing).
- **Citations:** a script resolved every `path:line` cite in the draft against the
  worktree and checked that the cited content matches. All passed. It ran after the last
  edit that touched a cite; the final three wording edits added none.

## Checks run on the patched worktree

| Check | Result |
|---|---|
| T2-docs row: `engine/scripts/run-docs-check.sh` (advisory) | lint clean; `render_site` wrote 77 pages; link audit OK; EXIT=0 |
| host-ci-docs row: `engine/scripts/run-host-ci.sh` (gating) | "docs lint clean, site render + link audit clean"; rc=0 |
| `.github/docs-check/docs_links.py` | 729 relative links in 83 Markdown files, 0 broken |
| `.github/docs-check/adr_index.py` | 16 ADRs, 0 problems |
| docs-check unit tests and `test_docs_permission_mode.py` | Ran 6 OK each (run earlier in this session) |
| `docs-immutability.yml` | not runnable locally; from its logic, new drafts and index edits are allowed |
| Target commit hooks (`.pre-commit-config.yaml`) | see below |

**Commit hooks.** The target's hooks are a machine-local file filter and gitleaks using
its built-in rules (`.secret-guard/activate.sh:288`, `useDefault = true`). There is no
formatter.
- The filter's regex matches neither path.
- `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` on both files: no leaks.
  This used the local gitleaks 8.21.2; the hook pins v8.30.1.
- I did not run `pre-commit run`. It would fetch the pinned gitleaks repository and write
  pre-commit's cache under `~/.cache`, which is outside my write roots.

## Forced refutation

- **(a) Genuine red? Yes, for the machine-checkable part.** No behavioural test exists:
  the brief says "Test file: none", and C4 returns 77 by design. Criteria 1–4 and 6 are
  judged by reading at sign-off. Three things show the checks bind this patch:
  - **Artifact presence:** `git cat-file -e 3192c44:docs/design/proposals/draft/0009-installable-package.md`
    fails, because the draft is absent on the base, and `README.md:28` has no 0009 row
    there.
  - **NC1, broken relative link:** I appended `[a missing ADR](../../adr/0099-missing.md)`
    to the draft in place. T2 failed (rc=1, "1 dangling output link(s), 1 unresolved
    source link(s)"), host-ci failed (rc=1), and `docs_links.py` failed (rc=1, naming
    `0009-installable-package.md:466`).
  - **NC2, Obsidian wikilink:** I appended
    `[[0007-copier-template-distribution]]`. T2 failed with "docs lint FAILED (rc 1)".

  I restored the file from a copy in `$TMPDIR` after each control. Its blob hash is again
  `242b39597e…`, the blob in `patch.diff`.
- **(b) Production path? Yes.** The gates ran the target's own checkers
  (`docs/publishing/tools/lint_docs.py`, `render_site.py --check`,
  `.github/docs-check/docs_links.py`) on the patched worktree, through this instance's own
  wrapper scripts. Nothing was a copy or a stand-in.
- **(c) Fixture includes the fault? Yes.** The fixture is the real worktree at the base
  commit plus the actual patch, and the negative controls put the faults into the real
  draft file.

## For the human at sign-off

There is no missing external dependency, so there is no NEEDS-HUMAN external-dependency
marker. The one dependency the brief lists, `docs-render deps (.venv)`, is present, and
the gates ran with it. C4 = 77 sends the design to you. The points I would read first:

1. **The default setup changes.** Installing and upgrading the package becomes a `sudo`
   action into an environment the administrator owns (draft:122-136). That is the price of
   the confinement invariant.
2. **macOS and native Windows stay on the eject** for the package path (draft:143-152,
   Open questions 2 and 3). If you run harness hosts on macOS, they keep working as they
   do today, but they do not get the package.
3. **The RC rule is a standing duty on the release workflow and on anyone who yanks a
   final** (draft:238-242). The simpler practice, never uploading RCs to PyPI, also
   satisfies it.
4. **Length** is 464 lines against "about 300–400" (see above).
