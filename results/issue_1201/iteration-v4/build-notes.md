# Build notes: issue 1201, draft proposal 0010 (instance surface), iteration 4

## What was built

The target is eduralph/pdca-harness @ main. The build base is Do's folded line: worktree HEAD
`8093bb7` ("pdca-integrate: issue_1200"), which is `3192c44` plus draft 0009 and its index row
and nothing else (`git diff --stat 3192c44 8093bb7`: 2 files, 598 insertions).

- **New:** `docs/design/proposals/draft/0010-installable-package-instance.md:1-549`.
- **Edited:** `docs/design/proposals/README.md:29`, one index row directly after the 0009 row
  at `:28` (unchanged from v3).

This iteration starts from the v3 patch, applied unchanged to the worktree, and amends it for
the two round-3 P1 findings. Every other v3 decision stands. The patch is docs only. It has
no code, `pyproject.toml`, `copier.yml` or workflow change, touches no ADR, does not edit
0009, and creates or edits no threat-model file. The brief names no test file, so **no test
ships**, and C4 exits 77 by design (INTEGRATION §4).

## Preconditions (Cases / Numbering / Facts that moved)

All are unchanged from v3 and re-checked on `8093bb7`:

- 0009 is at `docs/design/proposals/draft/0009-installable-package.md` (`status: draft`), and
  its index row is at `README.md:28`.
- 0010 is free. I did not take 0008 (#1199).
- Every 0009 section I cite exists, including the two new citations this round:
  - "Item 5", suite 2, the driver's offline suite against the release wheel (`0009:205-208`);
  - "Core decision", the one-copy invariant (`0009:59-61`).
- No fact moved.

## Carry-forward: how each round-3 P1 is addressed

### C5: when may migration report success if a gate needs a retired file?

**The cause.** v3 never defined migration's success condition. It removed unchanged D and S
entries (`0010-…:250`), kept `pdca.toml` byte-identical (`:261-262`), and deferred "whether
migration lists such references before it writes". So a `make check` gate row
(`template/Makefile:94-95`) survived verbatim while its `Makefile` was removed.

**The class is wider than `make`.** Two members of the same class are broader than the
reviewer's example:

- **The stock gating T4 row** runs `{{ cli_name }} contribcheck`
  (`template/pdca.toml.jinja:1228`, `gating = true`). Its console script comes from the
  rendered install (`template/Makefile:16`, `:53-61`). Migration removes `src/` and
  `pyproject.toml` but leaves `.venv`, which is gitignored (`template/.gitignore.jinja:5`) and
  no entry of `template/`. That script then stops working. This hits every instance whose
  `cli_name` is not `pdca`, pdca-pdca included.
- **Rows that run host tooling** by path, such as `scripts/bootstrap-tools.sh`, which is
  class S and removed.

A fix for `make` alone would be the next round's P1.

**Decision** (`0010-…:264-275`, "Migration success (decided invariant)"):

- **The invariant:** migration never reports success while a command the instance runs names
  something the move takes away. It refuses before its first write when one does.
- **What the move takes away:** each D and S entry it removes, plus what those entries
  provided:
  - the `Makefile`'s targets, whose self-test runs the rendered driver and its tests
    (`template/Makefile:24-25`, `:85-95`);
  - the rendered `cli_name` script, wherever the instance has no command of that name for
    the installed package (Open question 3).
- **What counts as "a command the instance runs":** a command in the instance's own files
  or parts:
  - a `pdca.toml` row, such as a gate row, which Check runs from the instance root
    (`template/src/pdca_harness/gates.py:243`);
  - a script, workflow or hook that such a row, the package's host tooling or the
    instance's CI runs.

  I scoped "from the instance root" to Check. The integration re-gate runs repo-scoped rows
  from the folded tree (`gates.py:519`), so an unscoped claim would be false.
- **The residual is named:** a command a script assembles only at run time is beyond what
  migration reads (Deferred).

**Follow-through** in each place the invariant touches:

- **What the operator runs** (`:277-289`): the third refusal reason, and the way out. A
  driver-test row such as `make check` is dropped, because the release suites now test the
  driver (0009, "Item 5", suite 2). A driver or host-tooling row runs through `pdca` or the
  `cli_name` command of Open question 3.
- **Two alternatives** (`:340-346`):
  - Remove the entries and let the gate fail later. Rejected: this is the reviewer's exact
    complaint.
  - Keep each named entry as the instance's own. Rejected: the self-test needs `src/`, a
    second driver copy, which 0009's one-copy invariant rules out.
- **Graduation** (`:364-367`): a fixture with a `make check` gate row must be refused, naming
  the row.
- **Backward compatibility** (`:435-437`).
- **Open question 3** (`:472-477`). Each option meets the invariant. Gates run with
  `shell=True` (`gates.py:1048`, which reaches `subprocess.Popen` with no `executable` at
  `template/src/pdca_harness/progress.py:346-350`). That is `/bin/sh -c`, which reads no
  operator alias, so under (b) or (c) a `cli_name` row must run `pdca`.
- **Deferred** (`:538-544`):
  - the reading mechanism, modelled on how `doctor` resolves the `notes_cmd` tool
    (`template/src/pdca_harness/doctor.py:1126-1130`);
  - README prose naming `make install` (`template/README.md.jinja:44-46`, `:108-110`).
    Nothing runs it, so the invariant leaves it alone. This was the round-3 advisory P2, and
    it stays deferred.

**A latent contradiction found and fixed on the way.** v3's deferred `cli_name` item said
migration writes the shim "for a migrated one". But Open question 3 (a) places the shim
"beside the install and never inside the instance", and Recovery says migration "changes
nothing outside it but its own scratch render" (`:291-294`). Both cannot hold. The deferred
item (`:545-549`) now asks how a rendered instance gets the command *before* it migrates.
It also names the stale `.venv` script of that name.

**A residual I named rather than decided** (`:526-528`). A row pointed at `pdca` before the
move runs the installed package while the instance is still rendered, until the move is
committed. 0009 does not say that the package refuses to run in an ejected instance
(`0009:152-154`, `:495-497`). This is an ordering case, which the brief classes as P2 ("a
step order"). I first wrote an option that would accept the rewrite in migration's own
working-tree change. I removed it, because it would amend two decided rules (the clean-tree
refusal and "`pdca.toml` stays byte-identical") from inside the Deferred list. v3 avoided
that pattern on purpose.

### T5: the security comparison with deleting the guard file

**The wrong claim.** v3's `:364-366` said that turning the merge guard off through the
answers record "reaches no further than deleting that hook does today". That is false for
the Claude builder:

- deleting the hook while the wrapper still registers it makes Do refuse
  (`template/src/pdca_harness/leaves.py:6175-6180`;
  `template/tests/test_builder_sandbox_claude.py:1230-1232`);
- the supported guard-off shape, with neither file nor registration, launches
  (`test_builder_sandbox_claude.py:1070-1071`).

**The rewrite** (`:389-402`) now says, each part checked at the cited line:

- What the answer means: off where host governance enforces the STOP discipline
  (`copier.yml:237-239`).
- With it off, `sync` writes neither hook nor registration. That is today's render with the
  answer off (`copier.yml:34`; `template/.claude/agents/builder.md.jinja:10-22`). The Claude
  builder launches without a hook, and other families get no `gh` shim (`guard.py:58-59`,
  "best-effort" at `:16-17`).
- **It goes further** than deleting the hook alone. Deletion also drops the other families'
  shim, but it makes the Claude builder refuse.
- **It goes no further** than a leaf nothing confines reaches today, by deleting the hook and
  editing the registration out. The driver never reads `ship_merge_guard`: it appears only
  in refusal text at `leaves.py:6180`, `:6186` and `:6194`.
- **The package-instance bound:** a changed answer alone changes no file. The drift row fails
  and model leaves stop until `sync`. `sync` removes the guard as a reviewable diff. A leaf
  nothing confines can run `sync` itself, so the row detects and does not prevent. This
  matches the "detection is not prevention" sentence just before it.

**Evidence for the facts.** Code reading at each cited line. The round-3 reviewer also reran
both tests, and the round-3 T3 row ran the driver suite green on this same base (`Ran 4079
tests`, `OK (skipped=5)`, `root suite OK, driver suite OK`, iteration-v3
`gate-logs/T3-suite.log:3890-3893`). I did not re-run them: the instance's runner
(`engine/scripts/run-suite.sh`) runs only the whole suite, my patch changes no code, and the
rules forbid a hand-rolled single-test invocation.

## Rounds 1–2 fixes: not regressed

I left these v3 parts unchanged:

- the three overlay surfaces (`:54-65`);
- the answers record outside `pdca.toml`, so migration leaves `pdca.toml` byte-identical
  (`:171-179`, `:261-262`);
- the unconditional `AGENTS.md` and interactive wrappers (`:113-121`, `:130`, `:138`);
- the three-input drift and sync invariants (`:181-202`).

The new success invariant only refuses. It edits nothing, so it cannot conflict with the
migration or sync invariants. It runs before the first write, which the Recovery wording
("before every check has passed") already covers.

## Advisory notes folded in

- **P3:** `.claude/agents/*.md` now reads "Every shipped Claude wrapper" (`:129`). One word,
  and it matches the rule at `:160-161`.
- **P2 (README):** listed under Deferred (`:542-544`), not decided, per the brief's severity
  rule.

## Alternatives I ruled out, with their cost

| Alternative | Size | Why ruled out |
|---|---|---|
| C5 minimal: one sentence, "migration refuses on a gate row that runs `make`" | about 2 lines | Leaves the stock gating T4 row (`pdca.toml.jinja:1228`) and host-tooling paths in the same class. That is the next round's P1. |
| C5: migration rewrites the offending rows itself | about 3 lines, but a decision change | Reopens the round-1 P1. `pdca.toml` is the file instances edit most (`docs/10-upgrading-an-instance.md:34`), and migration may not edit a changed file. |
| C5: migration keeps any D or S entry a row names | about 2 lines | Keeping what `make check` needs means keeping `src/` and `tests/`, a second driver copy that 0009's one-copy invariant forbids. Recorded as an Alternative (`:343-346`). |
| T5: delete the sentence | −3 lines | Criterion 6 requires the inputs `sync` writes from to be described. The answers record now decides whether the STOP guard exists, and dropping the sentence would hide that. |

The chosen C5 fix is about 41 added lines in total:

| Part | Lines |
|---|---|
| Invariant paragraph | 13 |
| Operator paragraph | +4 |
| Alternatives | 7 |
| Graduation | +1 |
| Backward compatibility | +1 |
| Open question 3 | 6 |
| Deferred | +9 (including the interval item) |

The T5 fix is +13 lines, and the P3 fix is +0.

## Deviations to weigh at sign-off

- **Length: 549 lines, against "about 300–400"** (v3: 495). The +54 lines are the two P1
  fixes and their follow-through, and nothing else. Per section:

  | Section | Lines |
  |---|---|
  | Item 2 | 114 |
  | Item 6 | 64 |
  | Deferred | 64 |
  | Security impact | 49 |
  | Item 1 | 44 |
  | Open questions | 44 |
  | Alternatives | 37 |
  | Item 3 | 32 |
  | Graduation | 27 |

  I did not cut decided content to meet the target: a missing decision is a P1, and length
  is not. There is still no step-by-step procedure. The success invariant states *what*
  must hold. *How* references are read stays deferred.
- **Behaviour change vs v3:** every rendered instance whose `cli_name` is not `pdca` is now
  refused at migration until its T4 row finds a command for the installed package. That is
  intended: without it, the move would break a gating row.

## Verification

C4 exits 77 by design. Criteria 1–4 and 6 are checked by reading, and criterion 5 is
mechanical. I ran everything on the **final** bytes, base `8093bb7` plus the patch:

- **The `T2-docs` row's command.** `PDCA_WORKTREE=… ./engine/scripts/run-docs-check.sh`, run
  from the instance root, printed `PDCA-EVIDENCE: docs lint clean, site render + link audit
  clean` and exited 0. The site rendered 78 pages with the link audit OK.
- **The gating `host-ci-docs` row's command.** `…/engine/scripts/run-host-ci.sh`, run from
  the patched worktree, printed `PDCA-EVIDENCE: host CI parity on the patched tree — docs
  lint clean, site render + link audit clean` and exited 0.
- **The rest of `docs-check.yml`.** Each checker ran from the base commit, as `:59-84` run
  them (`git show HEAD:<checker> | python3 -I -`), with the new file intent-to-add:
  - `docs_links.py`: 737 relative links in 84 files, 0 broken;
  - `adr_index.py`: 16 ADRs, 0 problems;
  - `unittest discover -s .github/docs-check`: 6 tests OK;
  - `test_docs_permission_mode.py`: 6 tests OK.
- **The patch applies.** `git apply --cached --check patch.diff` succeeds onto a pristine
  index read from `8093bb7`, and `git apply --check --reverse` succeeds against the worktree.

### Self-refutation (forced)

- **(a) Genuine red? Yes.**
  - On base `8093bb7` the deliverable is absent: `git cat-file -e HEAD:…/0010-…` fails, and
    the base README has 0 lines naming `0010`.
  - I injected the brief's named fault by changing the 0009 link (`0010-…:20`) to
    `0099-installable-package.md`:
    - the host-CI runner exited 1 with `render_site: 1 dangling output link(s), 1 unresolved
      source link(s)` and `site render + link audit FAILED (rc 1)`;
    - the T2 runner exited 1 the same way;
    - `docs_links.py` exited 1 with `…/0010-installable-package-instance.md:20: broken link:
      0099-installable-package.md`.

    I restored the link with the inverse `sed`. All three went green again.
  - The index row is under the check too. With the draft untracked, `docs_links.py` exited 1
    with `docs/design/proposals/README.md:29: broken link:
    draft/0010-installable-package-instance.md` (730 links in 83 files).
  - **Limit:** the two P1 content fixes are prose decisions. No mechanical check binds
    "migration has a success condition" or "the guard comparison is correct", so those are
    judged by reading. I checked every new factual claim against the cited line (above).
- **(b) Production path? Yes.** These are the target's own checkers (`lint_docs.py`,
  `render_site.py --check`, `docs_links.py`, `adr_index.py`, plus the checkers' tests). They
  ran through this instance's own `T2-docs` and `host-ci-docs` runners, and through the
  base-commit copies exactly as `docs-check.yml` runs them. Nothing is re-implemented.
- **(c) Does the fixture include the fault? Yes.** The render covered the new page, since the
  injected dangling link was reported in it. `docs_links` counted the new file: 84 files and
  737 links with it, against 83 and 730 without.

## Commit hooks (target `.pre-commit-config.yaml`)

The target has no formatter hook. Its hooks are `forbid-machine-local-files` and two gitleaks
entries pinned at v8.30.1.

- `pre-commit run --files <both files>` (pre-commit 4.7.0, scratch `PRE_COMMIT_HOME`) failed to
  initialize gitleaks. The sandbox proxy refused `https://github.com/gitleaks/gitleaks`
  ("Proxy CONNECT aborted").
- Building the pinned golang hook would also need a Go toolchain and module downloads from
  several more hosts. I did not widen network access to fetch and run them for two prose
  files.
- Instead, with both files staged, I ran each hook's entry with the locally installed tools,
  on the final bytes, then unstaged:
  - `forbid-machine-local-files`: neither path matches its `files` pattern;
  - `gitleaks git --pre-commit --staged --redact --ignore-gitleaks-allow`: no leaks found;
  - the `gitleaks-staged-blobs` entry, run verbatim: no leaks found for either file.
- **Caveat:** the local gitleaks is 8.21.2, and the hook pins 8.30.1. The publish commit runs
  the real hook with network access.
- The slice's declared dependency, `docs-render deps (.venv)`, was present, and every
  criterion-5 check ran. The hook that could not initialize is not an unlisted dependency of
  the slice, so no NEEDS-HUMAN external-dependency marker is raised.

## Worktree state left behind

- The two changes are in `$PDCA_WORKTREE` and unstaged: `README.md` is modified, and the 0010
  file is untracked. Every temporary staging and intent-to-add was reset.
- HEAD is still `8093bb7`. Nothing was committed or pushed, and no PR was opened.
- The untracked `.claude/*` and `.mcp.json` entries are sandbox placeholders. They are not
  mine, and I left them untouched.
