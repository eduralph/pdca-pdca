# Build notes — issue 1118 / installable-package-proposal (iteration 2)

## Decision for the human first: proposal number 0008 collides with open draft PR #1199

The brief's rule is: "use 0008 if it is still free on Do's base … never hold". Criterion 1
says the same: "… if 0008 is taken on Do's base". Do's base is `3192c44`, which is still
`origin/main` (`git ls-remote origin refs/heads/main` returned `3192c44…`). On that base,
0008 is free: `docs/design/proposals/{draft,accepted}/` hold 0001–0007. **So this patch uses
0008, as the brief's criterion requires.**

After Plan, though, a second proposal claimed the same number:

- **Open draft PR #1199**, "docs: proposal 0008, per-role OS users for the loop". It was
  created 2026-12-15T00:36:52Z, from branch `origin/docs/proposal-0008-per-role-users`
  (`03d416b`), for issue #1198 (milestone 0.70.0).
- It adds `docs/design/proposals/draft/0008-per-role-os-users.md` and an index row for 0008.
- Its README hunk is the same one this patch adds (`@@ -25,6 +25,7 @@`, after the 0007 row).
- The brief's prior-art line "Open PRs: none" was true at Plan time and is not true now.

What follows:

- If both merge as they are, two proposals carry 0008. ADR-0018 says a number is "never
  reused" (`docs/design/adr/0018-proposal-and-spec-process.md:32-33`).
- Both PRs insert a line at the same README spot. Whichever merges second therefore gets a
  textual conflict. The collision cannot land silently; the base-catch-up at publish will
  surface it.
- If this proposal yields the number, it costs two edits:
  - `git mv docs/design/proposals/draft/0008-installable-package.md …/0009-installable-package.md`;
  - change `0008` to `0009` twice in the new README line (the link text and the path).
- The proposal body never refers to its own number. All seven `0008` hits in it are
  ADR-0008 (stdlib-only) citations. The frontmatter carries no number.

I did not renumber unilaterally. The brief names the base-relative rule explicitly. Picking
0009 against criterion 1 as written would likely draw a reviewer finding. You own both PRs.

## What the patch is

Docs only, against eduralph/pdca-harness @ main, base `3192c44`:

- New `docs/design/proposals/draft/0008-installable-package.md` (591 lines), built from
  `docs/design/templates/proposal.md`:
  - frontmatter: `type: proposal`, `status: draft`, `author: Eduard Ralph`,
    `tracking-issue: …/issues/1118`, `created: 15.12.2026 02:19`;
  - the template's blockquote, as the 0006 peer has it
    (`docs/design/proposals/draft/0006-least-privilege-agent-identity.md:1-17`);
  - the seven template sections.
- One index row in `docs/design/proposals/README.md:28`, shaped like the 0006 row (`:26`).

The patch is `git diff` of exactly those two paths. `git apply --check -R` passes on the
patched worktree. Nothing else tracked changed.

## How each criterion is met

1. **File and frontmatter.** As above.
2. **Template sections.** Motivation (:19), Design (:50), Alternatives considered (:467),
   Graduation criteria (:488), Security impact (:505), Backward compatibility (:547) and
   Open questions (:574).
3. **Design subsections.** `### 1.` to `### 7.` follow #1118's order (:69, :91, :217, :256,
   :307, :342, :385). Each one states a decision. Points left open are listed under Open
   questions with their options. There are six:
   - two template sources or one;
   - the `cli_name` shim;
   - where the manifest lives;
   - the `pdca` alias;
   - how long the eject is supported;
   - new this round: the single-user warning.
4. **Index row.** Present, with the same number (0008).
5. **Docs checkers.** All green on the final text (Evidence below).
6. **Security impact.**
   - Written in prose, like 0005 and 0006.
   - It covers the three inputs: the PyPI package, the release workflow with OIDC trusted
     publishing, and package files outside the instance.
   - No `.oss-scanner/threat_model.md` citation, and no threat-model file touched.

## The carry-forward: what changed for each finding

The structure that passed round 1 stays: T1, T2, C3 and C5 all passed. The rejected parts
were rewritten.

- **T5, schema recovery** (old `:188`, `:428`).
  - The old draft said "every driver command" refuses an out-of-range schema, and then
    named `pdca migrate` as the fix. That fix would refuse the same file.
  - Now (`:226-243`): the package declares `CURRENT` and `OLDEST`. Every command **except**
    `pdca migrate` refuses a file outside that range. `pdca migrate` reads every schema from
    1 to `CURRENT`, because the package keeps every step it has shipped. It refuses only a
    file newer than `CURRENT`, so "the command that a refusal names never refuses the same
    file".
  - A step that cannot apply writes nothing.
  - Every upgrade instruction now says `pdca migrate --write` (4 places: :230, :334, :556,
    :568).
  - The rejected alternative: keep the range check on `migrate` too. Then an instance on
    schema 1 under a package at `CURRENT = 5` would have to install releases 2, 3 and 4 in
    turn, since each runs only on `CURRENT - 1`. That is four installs instead of one
    command.
- **T5, rendered-instance migration** (old `:258-288`).
  - In the old order, step 1 wrote `pdca.toml` before step 2's local-change check, and
    files were removed before the manifest was written.
  - Now (`:342-383`): phase 1 does every check and writes nothing in the instance:
    1. the worktree is clean, and `_commit` equals the package's release;
    2. the original render is reproduced;
    3. every local change is reported, then the run stops;
    4. the full plan is printed.
  - Then phase 2 applies the plan in a separate worktree, with the manifest written last.
  - **Where the original bytes come from:** Copier renders the answers file's `_src_path` at
    `_commit` from the instance's answers, as `copier update` renders "your current
    release" (`docs/10-upgrading-an-instance.md:47-52`). This is the reviewer's own pointer.
    Copier runs as a subprocess, which ADR-0008 already allows
    (`docs/design/adr/0008-stdlib-only-python.md:21-22`).
  - **Interruption:** the run follows the documented upgrade procedure (separate worktree,
    one reviewed commit, `docs/10-upgrading-an-instance.md:67-90`). An interrupted phase 2
    has changed only that worktree and committed nothing. Removing the worktree restores the
    starting point.
  - Rejected: an in-place migration with a journal. It would need three new mechanisms: a
    journal file format, a resume/rollback command, and a `doctor` state for a half-migrated
    instance. The worktree route needs none, because the guide already prescribes it for
    `copier update`.
  - Rejected sources for the original bytes:
    - Hashes shipped per release cannot work. Rendered bytes depend on each instance's
      answers: `{{ project_name }}` is in 9 of 11 wrappers, and `{{ cli_name }}` is in 15
      files.
    - The instance's own git history cannot separate rendered bytes from local edits
      committed alongside them.
  - Requiring `_commit` to equal the package's release keeps the migration a change of
    distribution only. It also means the rendered `pdca.toml` already carries that
    release's schema (Backward compatibility, `:552-557`).
- **Wheel contents and the build check** (old `:329-333`, `:246-247`).
  - The class definitions now say what the wheel carries (`:102-112`):
    - sync: the file;
    - package: the entry;
    - instance: a skeleton;
    - merge: a skeleton plus the package part.
  - The classes are one data table that `pdca init`, `pdca sync`, `doctor` and the build
    check all read (`:114-116`).
  - Wheel contents (`:440-456`) lists the four groups. I checked it against the table: 14
    instance and merge skeletons, 5 merge parts, all sync rows and all package rows.
  - The build check (`:326-330`) asserts that list from the same table.
  - A new **migration** case in the package suite (`:337-339`) checks the "stops with the
    instance byte for byte unchanged" property.
- **`harness-sync` inconsistency** (old `:177-180` vs `:409`).
  - An **overlay** outcome is added to the row's definition (`:212-215`). It is
    informational and never fails. It warns when the default an overlay shadows changed
    since the last `pdca sync`; the manifest now records those defaults' hashes (`:192-197`).
  - Security impact (`:533-539`) now points at that outcome by name.
- **C4 (77, NEEDS-HUMAN).** No change, by design (brief, Falsifiability). I ship no test.
  A file-existence "test" would be exactly the vacuous proxy the role forbids. The
  machine-checkable criterion 5 is shown red→green below.
- **Advisory nits** (not `[impl]`, fixed because they were cheap):
  - "doctor has no such check": now cites the secret-guard byte-for-byte check as
    precedent (`template/src/pdca_harness/doctor.py:741-750`). The claim is narrowed to
    "nothing compares an instance's harness-owned files with a release".
  - The `docs-check.yml` cite is now `:20-21,27-29`, and the claim gains the read-only
    `permissions:` that `:20-21` actually shows.
  - "finds its instance from the working directory" now cites
    `template/src/pdca_harness/config.py:632,1038-1045`.
  - The unproven "keys are renamed and moved between releases" claim is replaced with cited
    evidence. The driver carries fallbacks for older config shapes
    (`template/src/pdca_harness/leaves.py:141-143`, configs that bake `--agent` into `argv`).
    `git log` shows no `pdca.toml` key rename I could cite.
- **The validation item** (the single-user warning when leaves can run unconfined). This is
  the human's call, but the design now fails closed (`:278-289`):
  - a writable package (or a writable parent up to `/`, the #1079 gap) **fails** as soon as
    any leaf runs unconfined;
  - a leaf the row cannot show to be confined counts as unconfined;
  - it stays a warning only while every leaf is confined;
  - that residual choice is listed as an Open question with its options (`:588-591`).
  - A new **integrity** check (`:290-294`) restores the tamper evidence that `git status`
    gave the rendered `src/`. It compares installed files with the `RECORD` hashes
    (`importlib.metadata`, stdlib), and `RECORD`'s own hash with the committed manifest.

## Facts I corrected or added (all checked on `3192c44`)

I ran a script over the final text that extracts every `path:line` citation and prints the
cited lines: **75 distinct citations, 0 missing files, 0 out-of-range**. I read each printed
line against its claim. These differ from the previous draft:

- **`PCDA/`.** The old draft said "the roles … read it by path". No role body references it
  (a grep over `template/agents/` finds 0 files). It is now cited as linked from
  `template/CLAUDE.md.jinja:5` and `template/AGENTS.md.jinja:44`.
- **The Act routing rule.** The Motivation now cites it: `template/agents/act.md.jinja:37-42`.
  It was uncited before.
- **The guard copy.** The cite adds `leaves.py:6165`, where `root = Path(cfg.root)`, so it
  shows the guard is read from the instance root.
- **Narrower cites.** `families.py` is now `:15-16,161-162`, and `.secret-guard` is
  `doctor.py:751-753`, the `git show refs/remotes/origin/HEAD:…` line.
- **Copier conditionals.** There are more than the brief listed:
  - the interactive wrappers (`copier.yml:49-52`);
  - `AGENTS.md`, rendered only when a leaf runs Codex (`:53-54`).

  Both are now in the table and the parameterization section.
- **Today's ownership split.** It comes from `docs/10-upgrading-an-instance.md:12-39`. Three
  entries change owner: `README.md`, `CONTRIBUTING.md` and `engine/README.md` are
  template-owned today (`:26`) and become instance files. Each change is noted in the table.
- **The location rule's basis.**
  - the confined builder's write roots: `template/pdca.toml.jinja:572-577`;
  - "every other role writes into the bundle directory": `template/AGENTS.md.jinja:23-24`;
  - the bundle root under the instance by default: `copier.yml:165-168`.
- **`template/templates/tracker-comment.md.tpl.jinja`** also carries render-time values. The
  "re-template every package-owned source" decision covers it; it is not named separately.
- **Facts carried over from round 1 and re-checked:**
  - 45,944 driver lines, and 11,797 in `leaves.py`;
  - `{{ cli_name }}` in 15 files;
  - 26 top-level `template/` entries, plus 23 files under `.claude/`, `scripts/` and `docs/`;
  - `pdca.toml.jinja` is 1,280 lines with 31 `{% %}` tags.
- **PyPI names.** I re-checked them today: `pdca-harness`, `pdca_harness` and `pdca` all
  return 404 from `https://pypi.org/pypi/<name>/json`.
- **Issue states.** I checked these through the public GitHub API, read-only, because `gh`
  is not authenticated in this sandbox:
  - open: #1058, #1059, #1079, #1195–#1197, #714, #1198;
  - closed: #342, #495.

## Evidence: the docs checkers

All of these were run through the project's own scripts against `$PDCA_WORKTREE`:

| Check | Result |
|---|---|
| T2 `engine/scripts/run-docs-check.sh` | exit 0: `PDCA-EVIDENCE: docs lint clean, site render + link audit clean`; 77 pages (76 on the base) |
| gating `host-ci-docs` `engine/scripts/run-host-ci.sh` (from the worktree) | exit 0, same evidence line |
| `.github/docs-check/docs_links.py` | 724 relative links in 83 files, 0 broken |
| `.github/docs-check/adr_index.py` | 16 ADRs, 0 problems |
| `unittest discover -s .github/docs-check` | 6 tests OK |
| `docs/publishing/tools/test_docs_permission_mode.py` | 6 tests OK |

`docs-immutability`, which I read rather than ran: an added file with `status: draft` is
editable, and `README.md` is not a numbered document. No other test or tool reads the
proposals tree: `git grep` finds only `test_adr_index.py`, `docs-immutability.yml` and
`render_site.py`.

## Refute-your-own-test (a/b/c)

The brief names no test file (docs-only; C4 is 77 by design). These answers apply to the
machine-checkable criterion 5.

- **(a) Genuine red? Yes, twice, both through the project's T2 runner.**
  1. With the draft moved aside, the index row dangles. The runner reported
     `render_site: ERROR dangling link in output: design/proposals/index.html ->
     draft/0008-installable-package.md` and `FAILED (rc 1)`, exit 1. With the draft
     restored: exit 0.
  2. With the proposal's ADR-0007 link given the wrong depth (`../adr/…`), it reported
     `ERROR dangling link … 0008-installable-package.html -> ../adr/0007-…`, exit 1. The
     original was restored byte for byte from a copy, and the correct link was confirmed
     present.
- **(b) Production path? Yes.** The runners call the target's own `lint_docs.py` and
  `render_site.py` by path, plus the `docs-check.yml` checkers. Nothing is re-implemented.
- **(c) Fixture includes the fault? Yes.** The checkers scan the real patched worktree, with
  the new file and the index row in it. The red legs mutated that same tree.

Criteria 1–4 and 6 are judged by reading at sign-off, as the brief says.

## Commit-readiness

The target's `.pre-commit-config.yaml` runs two hooks:

- **forbid-machine-local-files.** Neither path matches its pattern.
- **gitleaks.** `gitleaks stdin --ignore-gitleaks-allow` is clean on both files.

Both files have no trailing whitespace, no tabs, no CRLF, and end with a newline. Long lines
occur only in Markdown table rows, as in the existing index. The target has no Markdown
formatter hook.

## Housekeeping and environment

- The new file is staged intent-to-add (`git add -N`) in the worktree index. That lets
  `docs_links.py`, which reads only `git ls-files`, see it, and puts it in `git diff`.
- Nothing was committed or pushed, and no PR was opened.
- One working file sits outside the two roots I was given: the citation-extraction script
  `$TMPDIR/pdca1118/cites.py`, under the sandbox's `/tmp/claude-1000`. The role asks for
  working files inside the worktree; I noticed too late. It is 25 lines and read-only in
  effect. I did not remove it (cleanup is the harness's).
- The brief's external dependency `docs-render deps (.venv)` was present: the T2 runs used
  `.venv/bin/python3` with `markdown_it` and `yaml`. I hit no undeclared dependency, so
  there is no NEEDS-HUMAN marker.
