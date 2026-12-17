# Build notes: issue 1201, draft proposal 0010 (instance surface), iteration 2

## What was built

The target is eduralph/pdca-harness @ main. The build base is Do's folded line, worktree HEAD
`8093bb7` ("pdca-integrate: issue_1200", which sits on `d8e5086`, draft 0009).

- **New:** `docs/design/proposals/draft/0010-installable-package-instance.md:1-448`.
- **Edited:** `docs/design/proposals/README.md:29`, one index row directly after the 0009 row
  at `:28`.

The patch touches no code, no `pyproject.toml`, no `copier.yml`, no workflow, no ADR, not 0009
and no threat-model file. The brief names no test file (docs only), so none ships, and C4
exits 77 by design.

## Preconditions (Cases / Numbering / Facts that moved)

- **0009 is present on the base** at `docs/design/proposals/draft/0009-installable-package.md`
  with `status: draft`, and its index row is at `README.md:28`. The "0009 absent → STOP" case
  does not apply. Every link uses the relative path `0009-installable-package.md`.
- **Numbering:** 0010 is free. `draft/` holds 0003–0006 and 0009; `accepted/` holds 0001,
  0002 and 0007. I did not take 0008, which belongs to #1199.
- **Every 0009 section the brief asks me to cite exists:**
  - "Core decision" (`0009:47`), with "Package identity" at `:69-74` and "Supersession" at
    `:63-67`;
  - "Item 4", including "Scope" (`:112`) and "Fitness to purpose" (`:170`);
  - "Item 5" (`:187`);
  - "Wheel contents" (`:317`);
  - "Constraints this design keeps" (`:327`);
  - "Instance surface" (`:348-368`), which carries the `cli_name` constraint at `:360-363`;
  - "Alternatives considered" (c) (`:379-383`).

  So no "not stated in 0009" gap applies.
- **Facts that moved:** `git ls-tree HEAD template/` still lists exactly the brief's
  `3192c44` set of 26 entries, the answers-file template included. Every row cites lines on
  `8093bb7`.

## Carry-forward: how each iteration-1 P1 is addressed (not the v1 approach)

1. **C5: migration's preservation rule contradicted the `pdca.toml` rewrite.** v1 recorded
   the answers in `pdca.toml` and had migration "move" them there. But `pdca.toml` always
   differs from the reference render: it is the most-edited file
   (`docs/10-upgrading-an-instance.md:34`). So the invariant forced a refusal of the very
   write v1 promised. The fix removes the cause instead of carving an exception:
   - **Answers move to an answers record**, an instance-owned file of its own that migration
     *creates* at an unused path (draft `:159-161`).
   - **Migration writes no other instance-owned file** (`:236-237`). `pdca.toml` stays
     byte-identical, and any schema number it needs is an item-3 schema step. Item 3 has its
     own content-preserving invariant (`:199-200`).
   - **Migration's writes are listed exhaustively**, each one inside the invariant
     ("these writes … and no others", `:225-234`). A changed **merge** file is refused like
     any other, because migration never guesses which lines are whose (`:230-232`). v1 never
     said how merge files cross migration, which was the same contradiction class in waiting.
   - **Alternatives** records "answers in `pdca.toml`" as not chosen, with this reason
     (`:279-281`).
   - **Deferred items reconciled.** The two brief items that touch this, "writing
     `schema = CURRENT` on migration" and the "fix path for a pre-packaged file with no
     `schema` key", stay deferred. They now name options that are consistent with the
     invariant. The `.copier-answers.yml` exemption item now says a hand-edited file is
     refused until an exemption is squared with the invariant.
2. **T5: overlays vs the drift invariant.** The decided pure function is now over **three
   inputs**: package version, answers and overlays (`:157-158`). `pdca sync` composes an
   overlay into the package-owned file it changes; a task prompt, which is no file, is
   composed by the driver at prompt-build time (`:62-65`). The drift invariant is stated over
   those three inputs (`:164-167`). An overlay edit then reads as "behind its inputs, run
   `pdca sync`", not as a contradiction.
3. **T5/advisory: `templates/*.tpl` pointed to an overlay item 1 never defined.** Item 1 now
   names **three** surfaces, "and no other": role bodies, artifact templates and task prompts
   (`:55-59`). Templates qualify because instances already extend them by appending a field
   (`docs/10-upgrading-an-instance.md:167-171`). The table row is at `:144`.

The advisory P2/P3 notes are cheap and close real ambiguity, so I folded them in (none is
build-blocking under the brief):

- an "extra" file is defined: an instance-added file at a path `sync` doesn't write is I
  (`:148-149`), and staleness is "a file the package wrote earlier" (`:167`);
- `bootstrap-tools.sh`'s `ROOT` resolution is deferred with both cited behaviours;
- the "instance's own `.claude/settings.json`" wording is fixed (`:76-78`).

## Other corrections to v1 found while re-verifying citations (each would invite a P1 "fact wrong")

- **`handoff_guard.py` was called a "STOP-discipline guard".** It is the interactive leaves'
  exit-contract check (`template/.claude/hooks/handoff_guard.py:2-10`). It is now described
  as such (`:73-76`, table `:120`).
- **`docs/principles.md` was P.** Sections 5 and 6 are **project-provided**
  (`template/docs/principles.md.jinja:87`, `:110`; `docs/10-upgrading-an-instance.md:146`),
  so with P a filled catalogue would fail drift and stop every leaf. It is now M (`:134`).
- **`.claude/settings.json` was P.** The driver merges the instance's `deny`/`ask` rules
  from it (`leaves.py:5447-5450`), and `handoff_guard.py:21-22` shows instance settings
  surviving merges. With P, an instance could keep no committed rule of its own, since
  `settings.local.json` is machine-local and git-ignored. It is now M (`:121`).
- **`examples/` was S "offered through `pdca init`".** S means never written into the
  instance, so the row contradicted itself, and the toy brief is named by instance path
  (`copier.yml:65-69`). It is now I.
- **v1's `.pre-commit-config.yaml` row claimed doctor compares it "byte for byte"**
  (`doctor.py:741-750`). Doctor compares the activation script's artifacts in the git
  directory, not this file's hook block. The row now cites the file's own hooks (`:14-38`).
- **The `$PDCA_WORKTREE` citation was wrong.** v1 cited `builder.md.jinja:21`, which holds
  only `$CLAUDE_PROJECT_DIR`. `$PDCA_WORKTREE` is at `template/agents/builder.md.jinja:46`.
- **Item 1's invariant was self-contradictory.** v1 said adaptations "survive every upgrade
  unchanged", while item 3 ships migrations that rewrite keys. It now says an upgrade changes
  them only through a schema migration the operator runs (`:80-82`).
- **The drift-row fix sent every changed P file to "an overlay".** Only three surfaces take
  one. The fix now names where the change belongs: an overlay, a merge part, a file of the
  instance's own, or upstream (`:170-172`).
- **The `cli_name` leaning moved.** v1 leaned "plain `pdca` everywhere", which arguably
  departs from 0009, `:360-363` ("the companion decides how an instance whose `cli_name`
  differs gets its own command (a shim `pdca init` writes, or an alias)"). It now leans to the
  shim, 0009's own mechanism. "No own command" is kept as option (c), flagged as reopening
  the point with 0009 (`:379-393`).
- **Added "Constraints this design keeps"** (`:258-269`): ADR-0008 and ADR-0016 (no pin),
  ADR-0018 `status: Proposed`, and the brief's Supersedes line (feeds the ADR-0007 successor
  under ADR-0019, unnumbered). The reference render now cites ADR-0008 directly, which names
  **Copier** as an allowed subprocess (`0008-stdlib-only-python.md:21-22`). v1 cited only
  `gh` through 0009.
- **Security impact (reference render)** adds a decision. Migration renders without trusting
  the template, so tasks, migrations and extensions are refused rather than run. The
  harness's template declares none (`copier.yml:13-59`: only `_subdirectory`,
  `_templates_suffix`, `_exclude`, `_message_after_copy`).

## Alternatives I ruled out, with their cost

- **Keep the answers in `pdca.toml` and allow migration an "append-only" edit to it.** This
  removes the symptom, not the cause:
  - the one invariant the brief marks must-decide would need a carve-out ("never edits a
    changed file, except …"), which is exactly what the reviewer flagged;
  - "append" is not even available. TOML requires top-level keys before the first table
    header, and `template/pdca.toml.jinja` opens `[project]` at `:4`. So a top-level
    `schema`/answers key would be an *insertion* into an instance-changed file, which is an
    edit.

  The chosen fix costs one new instance file (the answers record) and one Alternatives
  bullet (3 lines).
- **`[paths].templates_dir` as the template extension point**, the advisory's "simpler"
  option. It is not actually an extension point today for every reader:
  - only the driver's prompts use the configured directory (`leaves.py:1837-1839`, `:3001`,
    `:11714`);
  - role bodies name `templates/…` literally (`template/agents/planner.md.jinja:9`,
    `publisher.md.jinja:11`), and `commit-msg.txt.tpl` is reached only through that literal
    path.

  Calling it "the" extension point would be a factual claim partly wrong at path:line, a P1
  risk. It is a whole-directory swap with no doctor WARN. It is recorded under Deferred
  instead. Cost of the chosen route: one bullet in item 1's surface list.
- **Exclude overlay-composed files from the drift check, or make the wrappers read the body
  at run time.** The first guards the symptom and drops the invariant for the most-read
  files, the agents. The second is unavailable: a Claude agent file carries its body, and
  the driver copies `.claude/agents` into sandboxes as files (`leaves.py:8066-8081`). The
  chosen fix is one phrase in the decided function plus one sentence in item 1.
- **Auto-split a changed merge file** (rendered lines to the package part, the rest to the
  instance part). This rewrites a changed file, the same contradiction as the P1, and
  reordering changes meaning in order-sensitive formats: `.gitignore` negations, and the
  YAML `repos:` list in `.pre-commit-config.yaml`. The chosen approach refuses and lists a
  pre-split option under Deferred.

## Deviations to weigh at sign-off

- **Length: 448 lines, against "about 300–400".** The first pass of this iteration was 505;
  I cut it by tightening prose without dropping any decision, invariant or citation. The
  remaining weight:
  - the classification table is 33 lines, required at entry level with conditional rows;
  - the Deferred list is about 47 lines: the brief's 13 items (1 parameterization, 4 sync
    and drift, 3 schema, 5 migration), plus 6 from verification (templates_dir, tooling
    root, last-written record, merge pre-split, config naming removed entries, shim
    location);
  - the P1 fixes needed new decisions: the answers record, overlay composition, migration's
    write set, and the merge-file refusal.

  There is no step-by-step procedure. "What migration writes" is an unordered set of
  permitted writes, and order stays deferred.
- **Classification changes vs v1** (P→M for `docs/principles.md` and `.claude/settings.json`,
  S→I for `examples/`): each is cited above. A merge file is refused at migration if
  changed, so these add refusals for real instances. That is a fitness question for the
  human, not a consistency one.
- **The drift row stops all model leaves**, including after an overlay edit until
  `pdca sync`. This is deliberate and consistent with 0009's tamper row, but the human may
  prefer WARN. The deferred "wrappers that lag a changed overlay" item is where that would be
  softened.

## Verification

C4 exits 77 by design. Criteria 1–4 and 6 are checked by reading; criterion 5 is mechanical.

- **The instance's T2 runner** (the row's `cmd`), run from the instance root with
  `PDCA_WORKTREE` set: `cd …/pdca-pdca && ./engine/scripts/run-docs-check.sh` →
  `PDCA-EVIDENCE: docs lint clean, site render + link audit clean` (78 pages), exit 0.
- **The gating host-CI runner**, run from the worktree as the row does:
  `engine/scripts/run-host-ci.sh` → `docs lint clean, site render + link audit clean`, exit 0.
- **The target's `docs-check.yml` legs**, with each checker taken from the base commit as
  `docs-check.yml:59-84` does:
  - `docs_links.py` → 737 relative links in 84 files, 0 broken (new file intent-to-add);
  - `adr_index.py` → 16 ADRs, 0 problems;
  - `unittest discover -s .github/docs-check` → 6 OK;
  - `test_docs_permission_mode.py` → 6 OK.
- **The patch applies cleanly:** `git apply --cached --check patch.diff` against a pristine
  index at `8093bb7`, and `git apply --check --reverse` against the worktree.

### Self-refutation (forced)

- **(a) Genuine red? Yes.**
  - On the base `8093bb7` the deliverable is absent: `git cat-file -e HEAD:…/0010-…` fails,
    and the base README has 0 matches for `0010`.
  - Criterion 5 goes red. I replaced the 0009 link with `0099-installable-package.md`:
    - the T2 runner exited 1 with
      `render_site: ERROR dangling link in output: design/proposals/draft/0010-installable-package-instance.html -> 0099-installable-package.md`;
    - `docs_links.py` exited 1 with
      `…/0010-installable-package-instance.md:20: broken link: 0099-installable-package.md`.

    I restored the file (`cmp` byte-identical) and re-ran it green.
  - With the new file untracked, `docs_links.py` also flags `README.md:29`. So the index row
    itself is under the check.
- **(b) Production path? Yes.** These are the target's own checkers (`lint_docs.py`,
  `render_site.py --check`, `docs_links.py`, `adr_index.py`), run through this instance's
  own T2 and host-CI runners on the worktree. Nothing is re-implemented.
- **(c) Does the fixture include the fault? Yes.** The render covered the new page
  (`design/proposals/draft/0010-installable-package-instance.html` exists in the output), and
  the injected broken link sat in that page. `docs_links` counted the new file: 84 files and
  737 links tracked, against 83 and 730 without it.

## Commit hooks (target `.pre-commit-config.yaml`)

- `pre-commit run --files <both files>` could not initialise the gitleaks hook environment.
  The sandbox proxy aborted the fetch of `github.com/gitleaks/gitleaks` ("Proxy CONNECT
  aborted"). I did not work around the proxy.
- Instead I ran each hook's own entry with the locally installed tools, on the staged blobs,
  then unstaged again:
  - `forbid-machine-local-files`: neither path matches its pattern
    (`.pre-commit-config.yaml:22`);
  - `gitleaks git --pre-commit --staged --redact --ignore-gitleaks-allow` → no leaks;
  - the staged-blobs entry (`.pre-commit-config.yaml:36`, `git cat-file blob ":0:$f" |
    gitleaks stdin …`) → no leaks for either file.
- Caveat: the local gitleaks is 8.21.2, while the hook pins v8.30.1
  (`.pre-commit-config.yaml:24`). The files are prose Markdown with no credentials. The
  publish commit runs the real hook with network access.
- This is a hook I could not run as-is, not a missing dependency of the slice. The slice's
  declared dependency, `docs-render deps (.venv)`, is present and every check ran. So no
  NEEDS-HUMAN external-dependency marker is raised.

## Worktree state left behind

The two changes are in `$PDCA_WORKTREE`, unstaged: `README.md` is modified and the 0010 file
is untracked. The temporary staging and intent-to-add were reset. Nothing was committed or
pushed, and no PR was opened.
