# Build notes — issue 1118 / installable-package-proposal (iteration 3)

## Decision for the human first: 0008 still collides with draft PR #1199

This is unchanged from iteration 2 and is still the deferred C3 item. The brief's rule is:
"use 0008 if it is still free on Do's base … never hold".

- Do's base is `3192c44`. That is still `origin/main`: at build time,
  `git ls-remote https://github.com/eduralph/pdca-harness.git refs/heads/main` returned
  `3192c44…`.
- On that base, 0008 is free. `docs/design/proposals/{draft,accepted}/` holds 0001–0007.
  **So the patch uses 0008**, as criteria 1 and 4 require.
- `refs/heads/docs/proposal-0008-per-role-users` is still at `03d416b`. That is draft PR
  #1199, which adds `draft/0008-per-role-os-users.md` and an index row for 0008.
- Both PRs insert a line after the 0007 row (`@@ -25,6 +25,7 @@`). Whichever merges second
  gets a textual conflict, so the collision cannot land silently. ADR-0018 says numbers are
  never reused (`docs/design/adr/0018-proposal-and-spec-process.md:32-33`).
- If this proposal yields the number, it costs two edits:
  - rename the file to `0009-installable-package.md`;
  - change `0008` to `0009` twice in the one new README line.
- The proposal body never refers to its own number. Every `0008` in it is an ADR-0008
  citation.

## What the patch is

Docs only, against eduralph/pdca-harness @ main, base `3192c44`. `git apply --check -R`
passes on the patched worktree, and nothing else tracked changed. The patch has two files:

- **New `docs/design/proposals/draft/0008-installable-package.md`** (721 lines). Its
  frontmatter is `type: proposal`, `status: draft`, `author: Eduard Ralph`, the #1118
  `tracking-issue` and `created: 15.12.2026 02:59`.
- **One index row** in `docs/design/proposals/README.md:28`, shaped like the 0006 row (`:26`).

I built this round on iteration 2's draft. That draft passed T1, T2, C3's structure and C5.
I applied its patch to the worktree and rewrote only what the findings and my own review
touched.

## Criteria, with lines in the new file

1. **File and frontmatter.** `:1-11`. The template blockquote is at `:14-17`, as in the 0006
   peer.
2. **Template sections.** Motivation `:19`, Design `:50`, Alternatives considered `:587`,
   Graduation criteria `:608`, Security impact `:630`, Backward compatibility `:675` and
   Open questions `:704`.
3. **Design subsections.** `### 1.` to `### 7.` are at `:69`, `:96`, `:265`, `:325`, `:390`,
   `:436` and `:504`. Each states a decision, and the six points left open are under Open
   questions with their options.
4. **Index row.** `README.md:28`, numbered 0008 like criterion 1.
5. **Docs checkers.** All green on the final text. See Evidence below.
6. **Security impact.** Prose, covering the PyPI package, the release workflow with OIDC
   and package files outside the instance (`:630-673`). It has no
   `.oss-scanner/threat_model.md` citation, and no threat-model file was touched.

## The carry-forward: what changed for each finding

### T5 (a): what the equivalence test compares

The old text, "renders both … and fails on any difference", would fail on the intended
differences between a Copier render and a `pdca init` tree.

Now (`:192-213`):

- From the first packaged release on, the Copier template writes the shared files exactly
  as `pdca init` does. That covers the `[project]` answers, `schema` and the merge-file
  package parts.
- **Shared outputs** are the sync, instance and merge rows. They must match byte for byte.
- **Intended differences** come from the table:
  - the package and dropped rows exist only in the render;
  - `.pdca/manifest.json` exists only in `pdca init`.

  They are asserted to be on their own side, not just ignored.
- A rendered package file is also compared with the package's copy, filled in as the
  driver fills it.
- **Anything else** fails.

The section 5 case is at `:427-429`.

### T5 (b): Claude wrappers that lag changed overlays

- The manifest now records each sync file's input hashes: the package source, the wrapped
  body and the `[project]` values (`:221-223`).
- A new **behind** outcome (`:244-249`) fails when a sync file still matches the manifest
  but an input has changed.
- The driver itself refuses a Claude leaf whose wrapper is not what `pdca sync` would write
  now (`:256-263`). Its precedent is today's warning-only comparison
  (`template/src/pdca_harness/leaves.py:169-177`). A section 5 case covers it (`:430-432`),
  and so does a graduation bullet.

Rejected alternatives:

- **`doctor` alone.** `doctor` is not run before every launch, so a flow could still run
  two different bodies for one role.
- **Regenerating the wrapper at launch.** The wrapper is a committed instance file. Writing
  it under a live flow dirties the tree, and Claude Code finds it by itself
  (`leaves.py:8070-8071`).

### The advisory's low-severity item: `cli_name` in a wrapper's body

The re-templated sources now name the wrapper "body included", and say why: a Claude leaf
reads the wrapper as written (`:179-184`, citing `leaves.py:138-140`).

### Merge files' package part never set up by the migration

**Design.** Section 3 now has a table that defines each merge file's package part and what
counts as a local edit to it (`:301-324`):

- the `CLAUDE.md`/`AGENTS.md` block between HTML-comment markers;
- the `.gitignore` block between `#` markers;
- the `.claude/settings.json` keys and list entries, which the manifest records because
  JSON cannot hold markers.

`pdca.toml` is handled separately: its only package-owned line is `[project] schema`. A
marker counts only as a whole line outside a fenced code block. That follows the rubric's
"Hand-written Markdown parsing" class.

**How the migration now handles it.**

- Both sources write the parts from the first packaged release on. So `copier update`
  merges them into a rendered instance (`docs/10-upgrading-an-instance.md:12-13,29-30,49-52`).
- Phase 1 step 1 already requires `_commit` to be the package's release, and it now says
  that this update brings the parts in (`:446-452`).
- Step 3 checks that every merge file holds its part once, equal to the render's
  (`:465-467`). This is the "how Phase 3 detects local edits" that the finding asked for.
- Phase 2 explains why it rewrites nothing (`:485-487`). The manifest then records the
  parts (`:490-491`), and the migration test requires them (`:421-423`).

**Where I departed from the suggestion: Phase 2 does not rewrite the merge files.** The
alternative was to keep the markers only in the package and have Phase 2 locate the
rendered text in each instance file and wrap it. It needs three things this design does
not:

1. A difflib-based locator for the rendered run in 3 marked files.
2. A placement rule for instance lines that sit inside the rendered run. Moving them
   silently reorders the file. Stopping is the same stop as step 3, only later.
3. A marker-stripping exception in the equivalence test for those 3 files. That
   contradicts "shared outputs byte for byte".

An ejected instance would also come back without markers and need the rewrite again. The
chosen design adds none of these steps: the delimited form arrives through the existing
`copier update` merge, and step 3 verifies it.

### Phase 2 deleting whole dropped/package entries

- Phase 2 now removes, file by file, only the rendered files that step 3 found unchanged.
  It never removes a whole directory; it removes a directory only once it is empty
  (`:482-485`).
- Step 3 lists every file the instance added under a removed entry (`:468-471`). Such a
  file is kept and shown in the plan (`:477-479`). Under `src/pdca_harness/` it stops the
  run instead, because a module beside the driver extends it, which is the eject case.
- A changed role body or template is now kept as an overlay rather than stopping the run
  (`:461-464`). The old text told the instance to "move each change into an overlay" for a
  file that already sat at the overlay path.
- The `tests/` table note now matches (`:159`), and the migration test covers a test that
  survives and a `src/` module that stops the run (`:421-426`).

Rejected: stopping on every added file. It would force an instance's own tests out of
`tests/`, which the table says the instance keeps.

### Host-dependent integrity hash

The manifest now records a **package digest** (`:362-373`). It is the SHA-256 of the
sorted `RECORD` rows, path and hash, for files under `pdca_harness/`, without
`__pycache__/`.

- The text names what is left out and why: the launcher's interpreter line, `INSTALLER`,
  `REQUESTED`, `direct_url.json` and `.pyc` files.
- Wheel contents now say that all package data sits inside `pdca_harness/`, so the digest
  covers it (`:559-560`).
- A **digest** test installs one wheel into two environments, with and without `.pyc`
  files, and requires the same digest (`:433-434`).
- Security impact matches (`:655-667`).

Rejected:

- **The wheel's own RECORD.** An installed distribution keeps only the rewritten
  `.dist-info/RECORD`, not the `.whl`.
- **A hash list generated at build time and shipped in the package.** It needs a build step
  and cannot list itself. The row filter gives the same set through stdlib
  `importlib.metadata`.

### Migrated `pdca.toml` without a `schema` key

- Both sources now write `[project] schema` from the first packaged release on (`:274-279`).
  `copier update` therefore moves the number together with the keys.
- Step 3 requires the render's `schema` (`:465-467`).
- Phase 2 states that the migrated file names `schema = CURRENT`, and why: the render is of
  the package's own release (`:487-490`). The migration test asserts it (`:423`), and
  Backward compatibility matches (`:681-686`).
- The root of the bug was the old default "a file without it reads as schema 1". That
  default is replaced: a schema-less file is refused, by `pdca migrate` too, rather than
  guessed at (`:295-299`). The range-exemption bullet now says so (`:285-287`).

**Where I departed from the literal suggestion: Phase 2 does not overwrite `schema`
unconditionally.** Suppose an operator resolved a `copier update` conflict by keeping an
older layout and an older number. An unconditional `schema = CURRENT` would mislabel that
file. Step 3's check against the render catches the case.

The Copier template must write the line too. A rendered driver at a packaged release runs
the same range check, so without the line every rendered or ejected instance would hit
this bug again at the next schema bump.

## Consistency fixes from my own review (not flagged by anyone)

- **Scope of the new checks.** The `package-confinement` row and the wrapper check would
  have fired in rendered instances. The location rule refuses the instance root, and that
  is where a rendered instance's `.venv/` lives (`docs/10-upgrading-an-instance.md:39`). Do
  would then be refused everywhere, against "Rendered instances keep working". Both are now
  scoped to packaged instances (`:256-263`, `:386-388`, `:677-680`).
- **Validate before the first write.** Phase 1 step 1 now checks `package-confinement`
  (`:446-447`), so Phase 2's `doctor` is not the first to find a misplaced install.
- **`pdca sync` and `pdca.toml`.** The merge-class definition and the wheel-contents list
  said `pdca sync` keeps `pdca.toml`'s part current, against "changed only by
  `pdca migrate`". Fixed at `:114-116` and `:568-571`.
- **Wrapper frontmatter.** With the launch refusal, an edited `tools:` list
  (`template/.claude/agents/builder.md.jinja:8`) has no overlay and forces an eject. Model
  and effort are already `pdca.toml` keys (`leaves.py:193-200`). Stated at `:89-94`.
- **Role-body row in section 1.** It now cites how a Claude leaf really gets its role:
  `--agent`, with the CLI resolving the wrapper (`leaves.py:138-140,147-148`). The old cite
  was `:6064`, the builder-only frontmatter reader.

## Evidence: the docs checkers, on the final text

| Check | Result |
|---|---|
| T2 `engine/scripts/run-docs-check.sh` (instance root, `PDCA_WORKTREE` set) | exit 0, `PDCA-EVIDENCE: docs lint clean, site render + link audit clean`, 77 pages |
| gating `host-ci-docs` `engine/scripts/run-host-ci.sh` (cwd = patched worktree) | exit 0, same evidence |
| `docs_links.py`, run from the base commit as the workflow does | 724 relative links in 83 files, 0 broken |
| `adr_index.py`, run from the base commit | 16 ADRs, 0 problems |
| `unittest discover -s .github/docs-check` | OK (6 tests) |
| `docs/publishing/tools/test_docs_permission_mode.py` | OK (6 tests) |
| Citation check (inline script, no file written) | 81 distinct `path:line` cites, all files present, all in range on `3192c44` |

On the citation check: the script's first pass flagged `template/.claude/agents/builder.md.jinja:25`
as out of range. That was a false positive. The file's 25th line, the `{% include %}`,
has no trailing newline, so `wc -l` counts 24 while `awk` counts 25.

`docs-immutability`: "Adding new documents and editing indexes/READMEs stays allowed"
(`.github/workflows/docs-immutability.yml:13`).

## Refute-your-own-test (a/b/c)

The brief names no test file. The change is docs only, and C4 is exit 77 by design. I ship
no test, because a file-existence "test" would be the vacuous proxy the role forbids. These
answers apply to criterion 5's machine check.

- **(a) Genuine red? Yes, twice**, both through the project's T2 runner on this text:
  1. With the draft moved aside, the run printed `render_site: ERROR dangling link in
     output: design/proposals/index.html -> draft/0008-installable-package.md` and
     `FAILED (rc 1)`, exit 1.
  2. With the ADR-0007 link one level too shallow (`../adr/…`), it printed `ERROR dangling
     link … 0008-installable-package.html -> ../adr/0007-copier-template-distribution.md`,
     exit 1.

  Both mutations were undone with `mv` from an in-worktree copy. The SHA-256 before and
  after was the same (`354fb576…`, before the final wording edits).
- **(b) Production path? Yes.** The runners call the target's own `lint_docs.py` and
  `render_site.py` by path, plus the `docs-check.yml` checkers from the base commit.
  Nothing is re-implemented.
- **(c) Fixture includes the fault? Yes.** The checkers scan the real patched worktree, and
  the red legs mutated that same tree.

Criteria 1–4 and 6 are judged by reading at sign-off, as the brief says. C4's
`PDCA-UNVERIFIABLE` (77) is the known, accepted shape (brief, Falsifiability).

## Commit-readiness

The target's `.pre-commit-config.yaml` runs two hooks, and both pass:

- **forbid-machine-local-files**: neither path matches its pattern.
- **gitleaks**: `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` exits 0 on
  both files.

Both files have no trailing whitespace, tabs or CRLF, and both end with a newline. No prose
line is over 95 characters; only Markdown table rows are longer, as in the existing index.

## Housekeeping

- The new file is staged intent-to-add (`git add -N`) in the worktree index. That lets
  `docs_links.py`, which reads `git ls-files`, see it.
- Nothing was committed or pushed, and no PR was opened.
- This round I wrote no working files outside the two roots. The citation checks ran as
  inline heredocs, and the red-leg backups were moved back. The gate scripts make and
  remove their own `mktemp` directories.
- One scratch file is left in my output directory: `.build-notes-prev.tmp`. It is a copy of
  these notes from before I corrected seven line references. The driver copies only the
  three artifacts, and cleanup is the harness's, so I did not remove it.
- The external dependency `docs-render deps (.venv)` was present: the instance's
  `.venv/bin/python3` has `markdown_it` and `yaml`. I hit no undeclared dependency, so
  there is no NEEDS-HUMAN marker.
- One read-only network call, `git ls-remote` against github.com, checked that `main` had
  not moved and that the 0008 branch was still where it was.
