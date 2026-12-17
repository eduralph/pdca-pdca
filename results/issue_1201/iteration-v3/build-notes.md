# Build notes: issue 1201, draft proposal 0010 (instance surface), iteration 3

## What was built

The target is eduralph/pdca-harness @ main. The build base is Do's folded line: worktree HEAD
`8093bb7` ("pdca-integrate: issue_1200"), which is `3192c44` plus draft 0009 and its index
row and nothing else. `git diff --stat 3192c44 8093bb7` shows 2 files; `template/`,
`copier.yml`, the upgrade guide and the ADRs are unchanged.

- **New:** `docs/design/proposals/draft/0010-installable-package-instance.md:1-495`.
- **Edited:** `docs/design/proposals/README.md:29`, one index row directly after the 0009 row
  at `:28`.

The patch has no code, `pyproject.toml`, `copier.yml` or workflow change. It touches no ADR,
does not edit 0009, and creates or edits no threat-model file. The brief names no test file
(it is docs only), so **no test ships** and C4 exits 77 by design (INTEGRATION §4). The
machine check is criterion 5, below.

## Preconditions (Cases / Numbering / Facts that moved)

- **0009 is present on the base** at `docs/design/proposals/draft/0009-installable-package.md`
  (`status: draft`), and its index row is at `README.md:28`. The "0009 absent → STOP" case
  does not apply. The draft links it by its relative path `0009-installable-package.md`
  (`0010-…:20`).
- **Numbering:** 0010 is free. `draft/` holds 0003–0006 and 0009, and `accepted/` holds 0001,
  0002 and 0007. I did not take 0008, which belongs to #1199.
- **Every 0009 section I cite exists:** "Core decision" `0009:47` (with "Supersession"
  `:63-67` and "Package identity" `:69-74`), "Item 4" `:76` ("Scope" `:112`, "Fitness to
  purpose" `:170`), "Item 5" `:187` (suite 2 `:205`, suite 3 `:209`), "Wheel contents" `:317`,
  "Constraints this design keeps" `:327`, "Instance surface" `:348-368` (the `cli_name`
  constraint is at `:360-363`), "Alternatives considered" (c) `:379-383`, "Security impact"
  `:419` and "Backward compatibility" `:493`. So no "not stated in 0009" gap applies.
- **Facts that moved:** none. `git ls-tree HEAD template/` lists the brief's 26 entries, the
  answers-file template included.

## Carry-forward: how each iteration-2 P1 is addressed

Both P1s hit the same row, `AGENTS.md`, from two sides. I fixed each at its **cause**, not at
the row.

### T5: does `AGENTS.md` follow the recorded answers or the effective routing?

The cause is wider than `AGENTS.md`. Today's file set is keyed on answers that `pdca.toml`
can contradict after `init`:

- each interactive leaf has its own `family` key (`template/pdca.toml.jinja:649-651`,
  `:740-790`);
- a builder variant takes its own `family` (`template/src/pdca_harness/leaves.py:2216`) and is
  picked per brief at run time (`leaves.py:3133-3135`).

So the same ambiguity hits the four interactive wrappers (`copier.yml:46-52`), and not only
`AGENTS.md` (`:53-54`). The template already concedes this for the builder and reviewer
wrappers. It ships them unconditionally because it "can't see runtime pdca.toml variants"
(`copier.yml:39-44`, #228).

**Decision** (`0010-…:113-121`, "Conditional rows"):

- no package-owned file or part depends on which family runs a leaf;
- `sync` writes every Claude wrapper and `AGENTS.md` whatever the families;
- a conditional row is a whole package-owned file gated on an answer in the record, never on
  `pdca.toml`. Only `ship_ci_workflow` and `ship_merge_guard` remain (`copier.yml:33-34`);
- no merge file is conditional.

The table rows follow (`:130`, `:138`). The family answers seed `pdca.toml` at `init` and are
not kept (`:174-175`). That leaves one source for routing, `pdca.toml`.

I checked that this is achievable without new content. No package-owned or merge file uses a
family answer except through `_exclude`. A grep of every P and M template file finds only
`project_name`, `cli_name`, `ship_merge_guard`, `contribution_model`, `bundle_root`,
`process_dir`, `project_description`, `default_branch`, `author_name` and the tracker answers.
`CLAUDE.md` is already unconditional (it is not in `copier.yml:18-54`), so an unconditional
`AGENTS.md` is symmetric with it.

### C5: drift requires the conditional `AGENTS.md` gone, but sync must keep its instance part

I closed this two ways. Either alone would leave a hole.

1. **No conditional merge file exists** (above). So no answer change can call for removing
   `AGENTS.md`.
2. **The drift invariant now covers only the package's content** (`0010-…:181-187`):
   - "no package-owned file or part that the package wrote earlier and these inputs no longer
     call for remains. The instance's part of a merge file is outside the check";
   - where a release stops calling for a merge file's package part, the instance's part stays
     as a file of the instance's own.

   The sync invariant matches (`:197-202`). Sync removes only package files and parts that
   are no longer called for, and never the instance's part of a merge file.

   Point 1 alone is not enough. An **upgrade** that drops a merge file's package part (the
   version is one of the three inputs) would bring back exactly the C5 contradiction under
   v2's wording, "no file the package wrote earlier … remains".

I also added the one failing state the drift row's fix list did not name (`:191-193`): a file
the instance added at a path its inputs now call for. The fix is to move it aside or turn the
answer back off. Migration's write set covers the files a render left out, which now exist in
every package instance: an interactive wrapper (`:251-253`) and `AGENTS.md` (`:254-257`). Both
are written only at a path that neither the reference render nor the instance uses, so the
migration invariant still holds.

### Not the rejected approach

v2 kept `AGENTS.md` conditional ("M, if a leaf runs `codex`") and its drift clause covered
whole files. Both are gone. The decision is new: conditions never depend on families. It is
backed by an alternative bullet (`:304-310`), a graduation criterion (`:337-339`), a
security-impact sentence (`:367-370`) and a backward-compatibility clause (`:396-398`).

## Advisory notes from round 2, folded in (cheap, and they close real ambiguity)

- **P3 wording:** "Without the driver" now reads "Without the render" (`:28`).
- **P3 citation range:** "every key with a default" now cites all of `Config.load`,
  `config.py:630-984`, with `templates_dir` at `:903` (`0010-…:206-208`). I checked the claim:
  `Config.load` makes about 100 `.get(` calls and has no `data["…"]` indexing.
- **P2, migration refusing pdca-pdca's merge files:** not changed. The brief defers P2s, and
  the pre-split option is still listed (`:490-491`). This is part of the open
  fitness-to-purpose NEEDS-HUMAN from round 2, which is the human's.

## Other consistency fixes found while re-verifying (each would invite a P1)

- **The M class said "one delimited part".** `docs/principles.md` has generic sections 1–4
  and 7–8 around the project's sections 5–6 (`template/docs/principles.md.jinja:87`, `:110`,
  `:126`). It now says "delimited parts" (`:109`).
- **Open question 1 cited `copier.yml:33-54` as the model for "conditionals become rows".**
  That span now includes conditions this draft drops. It now cites the two that stay,
  `:33-34` (`:413`).
- **Open question 1 said "the few names left (`project_name`, `cli_name`)".** That was false:
  `CLAUDE.md.jinja` also prints `bundle_root`, `process_dir` and `project_description`, and
  `check-gates.yml.jinja` prints `default_branch`. It is now non-exhaustive (`:414-415`).
- **Values both the record and `pdca.toml` hold.** These are the bundle root
  (`template/pdca.toml.jinja:26` vs `template/CLAUDE.md.jinja:14`), the tracker (`:446-448` vs
  `templates/tracker-comment.md.tpl.jinja:4-6`), and `base_remote`, which `init` derives from
  `contribution_model` (`:509`).
  - *Decided:* `sync` writes the record's value, and drift does not compare the two
    (`0010-…:176-178`).
  - *Deferred:* how to surface a disagreement (`:462-466`).
  - I **dropped** v2-style option text "sync reads them from `pdca.toml`, a fourth input".
    That option would amend the decided three-input invariant from inside a deferred list.
- **`cli_name` deferred item:** it is aligned with 0009 `:360-363` ("a shim `pdca init`
  writes") instead of reopening which command writes it (`:494-495`).
- **Backward-compatibility citation:** it now uses `copier.yml:46-54`, which covers both the
  wrappers and `AGENTS.md`. The upgrade guide's `:149` covers only `AGENTS.md` (`:398`).

## Alternatives I ruled out, with their cost

- **Just clarify the row: "AGENTS.md: M, if an answer names `codex`" plus v2's drift clause.**
  This is about 2 changed lines. It answers T5's question but keeps the cause. A Codex variant
  routed by `pdca.toml` still runs without the file, and the four interactive wrappers carry
  the same defect (`copier.yml:46-52` vs `pdca.toml.jinja:740-790`). That is the next round's
  P1. C5 also survives: answer-driven removal of a conditional merge file needs the
  general-drift fix anyway.

  The chosen fix costs about 25 lines:

  | Part | Lines |
  |---|---|
  | Decided paragraph | 9 |
  | Two table notes | 0 net |
  | Alternative bullet | 7 |
  | Graduation bullet | 3 |
  | Security sentence | 3 |
  | Backward-compatibility clause | 2 |
  | Drift and sync wording | about 4 |

- **Condition the files on `pdca.toml`'s effective routing.** This makes instance config a
  fourth input of sync and drift. A variant is picked per brief at run time
  (`leaves.py:3133-3135`), so no sync can fix the file set ahead of time. It is recorded as
  the second half of the alternative bullet (`:307-310`).
- **Make `AGENTS.md` P (no instance part)** so no merge file is conditional. This takes Codex
  project context away from the instance unless an overlay surface exists for it, and item 1
  allows only three surfaces (`:55-56`). That reopens the iteration-1 overlay P1. Rejected.
- **Make `AGENTS.md` unconditional without the general drift wording.** This saves about 4
  lines but leaves the upgrade-driven case open (see C5 above).

## Deviations to weigh at sign-off

- **Length: 495 lines, against "about 300–400"** (v2 was 448). The added 47 lines are the two
  P1 fixes and their reconciliation (about 25 lines), the deferred dual-value item (5), and
  the drift fix list and migration-write wording (about 6). Per section:

  | Section | Lines |
  |---|---|
  | Item 2 (incl. the 31-row table the brief requires at entry level) | 114 |
  | Deferred (the brief's 13 items plus 7 from verification) | 53 |
  | Item 6 | 47 |
  | Item 1 | 44 |
  | Security impact | 38 |
  | Open questions | 38 |
  | Item 3 | 32 |
  | Alternatives | 30 |
  | Graduation criteria | 26 |

  There is no step-by-step procedure. "What migration writes" is an unordered set of
  permitted writes, and ordering stays deferred (`:482`). I chose not to cut decided content
  to meet the target, because a missing decision is a P1 and length is not.
- **Behaviour change vs today:** a package instance that never runs Codex or Claude
  interactively still carries `AGENTS.md` and the four interactive Claude wrappers. That is
  inert, and it mirrors `CLAUDE.md` today. A migrated instance gains them where its answers
  left them out (`:396-398`). They are written only at unused paths, so this adds no
  migration refusals.
- **Carried from v2, unchanged:**
  - the drift row stops all model leaves, including after an overlay edit until `pdca sync`.
    This is consistent with 0009's tamper row; the human may prefer WARN, and the deferred
    "wrappers that lag a changed overlay" item is where that would be softened;
  - merge files are refused at migration when changed. That is the open fitness question.

## Verification

C4 exits 77 by design. Criteria 1–4 and 6 are checked by reading; criterion 5 is mechanical.
Each command below ran once against the worktree (base `8093bb7` plus the patch):

- **The instance's T2 runner, the `T2-docs` row's `cmd`.** I ran
  `PDCA_WORKTREE=… ./engine/scripts/run-docs-check.sh` from the instance root. It printed
  `lint_docs: OK`, `render_site: wrote 78 page(s)`, `link audit OK` and
  `PDCA-EVIDENCE: docs lint clean, site render + link audit clean`, and exited 0.
- **The gating `host-ci-docs` runner.** I ran `…/engine/scripts/run-host-ci.sh` from the
  worktree (its cwd is the patched tree) and got
  `PDCA-EVIDENCE: host CI parity on the patched tree — docs lint clean, site render + link audit clean`,
  exit 0.
- **The rest of the target's `docs-check.yml`.** Each checker ran from the base commit, as
  `docs-check.yml:59-84` does (`git show HEAD:<checker> | python3 -I -`), with the new file
  intent-to-add so it counts as tracked:
  - `docs_links.py`: 737 relative links in 84 files, 0 broken;
  - `adr_index.py`: 16 ADRs, 0 problems;
  - `unittest discover -s .github/docs-check`: 6 tests OK;
  - `test_docs_permission_mode.py`: 6 tests OK.
- **The patch applies cleanly in both directions:**
  - `git apply --cached --check patch.diff` onto a pristine index read from `8093bb7`
    (a throwaway `GIT_INDEX_FILE` under `$TMPDIR`);
  - `git apply --check --reverse patch.diff` against the worktree.

### Self-refutation (forced)

- **(a) Genuine red? Yes.**
  - On base `8093bb7` the deliverable is absent: `git cat-file -e HEAD:…/0010-…` fails, and the
    base README has 0 lines mentioning `0010`.
  - Criterion 5 goes red on the fault the brief names. I changed the one 0009 link
    (`0010-…:20`) to `0099-installable-package.md`:
    - the T2 runner exited 1 with `render_site: 1 dangling output link(s)` and
      `site render + link audit FAILED (rc 1)`;
    - `docs_links.py` exited 1 with
      `…/0010-installable-package-instance.md:20: broken link: 0099-installable-package.md`.

    I restored the link with the inverse `sed`. `git diff HEAD -- <both files> | cmp - patch.diff`
    is byte-identical.
  - The index row is under the check too. With the new file untracked, `docs_links.py` exited 1
    with `docs/design/proposals/README.md:29: broken link: draft/0010-installable-package-instance.md`
    (730 links in 83 files). It went back to 0 broken once the file was intent-to-add again.
- **(b) Production path? Yes.** These are the target's own checkers (`lint_docs.py`,
  `render_site.py --check`, `docs_links.py`, `adr_index.py`, plus the checkers' own tests). They
  ran through this instance's own T2 and host-CI runners, and through the base-commit copies
  exactly as `docs-check.yml` runs them. Nothing is re-implemented.
- **(c) Does the fixture include the fault? Yes.**
  - The render covered the new page: the injected dangling link was reported in it.
  - `docs_links` counted the new file: 84 files and 737 links, against 83 and 730 without it.

## Commit hooks (target `.pre-commit-config.yaml`)

The target has no formatter hook. Its hooks are `forbid-machine-local-files` and two gitleaks
entries pinned at v8.30.1 (`.pre-commit-config.yaml`).

- `pre-commit run --files <both files>` (pre-commit 4.7.0) could not initialize the gitleaks
  environment. The sandbox proxy refused the fetch of `https://github.com/gitleaks/gitleaks`
  ("Proxy CONNECT aborted"), and no Go toolchain is installed to build the golang hook. I did
  not work around the proxy.
- Instead I staged both files and ran each hook's own entry with the locally installed real
  tools, then unstaged again:
  - `forbid-machine-local-files`: neither path matches its `files` pattern;
  - `gitleaks git --pre-commit --staged --redact --ignore-gitleaks-allow`: no leaks found;
  - the `gitleaks-staged-blobs` entry, run verbatim (`git cat-file blob ":0:$f" | gitleaks stdin …`):
    no leaks found for either file.
- **Caveat:** the local gitleaks is 8.21.2; the hook pins 8.30.1. The files are prose Markdown
  with no credentials, and the publish commit runs the real hook with network access.
- This is a hook that could not run as-is, not a missing dependency of the slice. The slice's
  declared dependency, `docs-render deps (.venv)`, was present and every criterion-5 check
  ran. So no NEEDS-HUMAN external-dependency marker is raised.

## Worktree state left behind

- The two changes are in `$PDCA_WORKTREE` and unstaged: `README.md` is modified, and the 0010
  file is untracked. The temporary staging and intent-to-add were reset.
- HEAD is still `8093bb7`. Nothing was committed or pushed, and no PR was opened.
- The untracked `.claude/*` and `.mcp.json` entries in the worktree are sandbox placeholders.
  They are not mine, and I left them untouched.
