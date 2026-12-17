# Build notes: issue 1201, draft proposal 0010 (instance surface), iteration 5

## What was built

The target is eduralph/pdca-harness @ main. The build base is Do's folded line: worktree HEAD
`8093bb7` ("pdca-integrate: issue_1200"), which is `3192c44` plus draft 0009 and its index row.

- **New:** `docs/design/proposals/draft/0010-installable-package-instance.md:1-586`.
- **Edited:** `docs/design/proposals/README.md:29`, one index row directly after the 0009 row
  at `:28`. It is byte-identical to the v4 row.

This iteration starts from the v4 patch, applied unchanged to the worktree (`git apply
--check` clean on `8093bb7`). It then amends it for the two round-4 P1s, as the sign-off
asked ("Not oversized… keep the document whole… Fix both in the draft, DECIDED").

- **Scope of the change.** Every hunk against the v4 draft is in Item 6 or in text that
  depends on it. That is +91/−54 lines, and the draft goes from 549 to 586 lines.
- **Untouched.** Items 1–3, the classification table, Security impact and the frontmatter,
  as the sign-off said: "Items 1–3 reviewed clean".
- **Docs only.** There is no code, `pyproject.toml`, `copier.yml` or workflow change, no ADR
  edit and no edit to 0009, and no threat-model file is created or edited.
- **No test.** The brief names none ("Test file: none"), and C4 exits 77 by design
  (INTEGRATION §4).

## Preconditions (Cases / Numbering / Facts that moved)

All are unchanged from v4 and re-checked on `8093bb7`:

- 0009 is at `docs/design/proposals/draft/0009-installable-package.md` (`status: draft`), and
  its index row is at `README.md:28`.
- 0010 is free, and 0008 (#1199) was not taken.
- No fact moved.
- **0009 sections this round leans on**, each present:
  - "Core decision": `0009:57-61`, "it never runs the installed package" and "an instance
    runs exactly one copy of the driver";
  - "Package identity": `0009:69-74`, one console script `pdca`;
  - "Instance surface" item 6: `0009:366`, "an opt-in step off the eject";
  - "Item 5" suite 2: `0009:205`, the wheel suite runs the driver's offline suite.

## Carry-forward: how each round-4 P1 is addressed

### 1. C5: the migration success guarantee (sign-off option (a))

**The cause.** v4's invariant (`v4 :264-275`) promised that migration "never reports success
while a command the instance runs names something the move takes away". It covered scripts,
workflows and hooks reached by "the package's host tooling or the instance's CI", and
conceded in one clause that run-time-assembled commands are "beyond what migration reads".
That is an unbounded promise over inputs migration cannot read.

**The decision** (`0010-…:264-285`). The invariant is now: "Migration reports success only
when no command it reads names something the move takes away, and it refuses before its
first write when one does." Three bullets state exactly where it reaches:

- **What it reads** (`:268-271`): each command `pdca.toml` holds that the driver runs from
  the instance root, as Check runs a gate row (`cwd=cfg.root`,
  `template/src/pdca_harness/gates.py:243`). It also reads the text, as the move leaves it,
  of each instance file such a command names by path, and in turn of each file named in
  that text.
- **What the move takes away** (`:272-278`): the removed D/S entries; the `Makefile`'s targets
  (`template/Makefile:24-25`, `:85-95`, checked); and the `cli_name` console script
  (`template/pyproject.toml.jinja:16-17`), unless that name is `pdca`.
- **Where it stops** (`:279-285`):
  - `host_ci` rows, which run from the target's patched tree (`gates.py:692-702`, `:716`);
  - commands nothing in `pdca.toml` leads to: the instance's own CI workflows, commit and
    toolchain hooks, and the operator's shell;
  - the text of programs reached through `PATH`;
  - names assembled at run time.

  Such a command "may still name a removed entry after migration reports success, and that
  shows only when it next runs."

**Scoping choices made while writing it:**

- **"runs from the instance root".** Without this clause a `host_ci` row such as the
  template's example `make docs-lint` (`template/pdca.toml.jinja:1256`) would be refused for
  naming `make`. That row runs in the target's tree, against the target's `Makefile`
  (`gates.py:694-696`).
- **"as the move leaves it".** A package-owned script a gate row names (`scripts/checks/…`,
  `template/pdca.toml.jinja:1136`) is read as the package's version, which migration writes.
  A removed D/S file is absent, which is exactly what gets refused. Today's
  `template/scripts/checks/test_exercises_production.py` names none of the removed entries
  (grep for `src/`, `tests/`, `Makefile`, `make `, `pyproject`, `.venv`, `cli_name`: empty).
  So the stock C5 row is not refused either way.
- **Transitive ("in turn").** This catches gate row → `run-x.sh` → `lib.sh` → `make check`. It
  is finite, since the instance has finitely many files.
- **The `cli_name` rule changed.** v4 had "wherever the instance has no command of that name
  for the installed package (OQ3)". That clause relied on a shim existing before the move,
  which is the T5 problem below. It is replaced by "unless that name is `pdca`", which is
  checkable as a comparison against the recorded answer.
- **Narrower than v4 on purpose.** I followed the sign-off's scope ("pdca.toml rows plus the
  text of scripts they run") and listed workflows and toolchain hooks as the residual.
  - I weighed adding `.github/workflows/` to the read set. It would invite the same finding
    class one level down: a `uses:` composite or reusable workflow from another repository
    cannot be read.
  - The stock workflow (`template/.github/workflows/check-gates.yml.jinja:30-32`: `pip install
    -e .`, `{{ cli_name }} gates`) is class P, and migration replaces it anyway.

**Why (a) and not (b), a post-move gate run.** Recorded as an alternative (`:367-370`):

- it runs after migration's writes, unlike every other migration check ("writes nothing into
  the instance before every check has passed", `:312-313`);
- a gate red for its own reasons (flaky, slow, needs Docker) would block the move;
- it still covers no command that a gate does not run.

**Follow-through:**

- Alternative "remove the rendered entries…" (`:363-366`): "whose gates it broke" becomes
  "whose gate rows name a removed entry". The old wording overclaimed under the narrowed
  scope.
- Graduation (`:396-402`): adds the transitive case and the `cli_name` case.
- Backward compatibility (`:470-473`): "a command it runs" becomes "a command migration
  reads".
- The Deferred reading item (`:573-577`) is now only the matching mechanism. That covers
  resolving a row's program and paths as `doctor` resolves `notes_cmd`
  (`template/src/pdca_harness/doctor.py:1126-1130`, checked), and `make` run from another
  directory.

### 2. T5: the two-driver interval (sign-off option (ii))

**The cause.** v4's way out (`v4 :285-288`) had the operator make a refused command run
"through `pdca`" and re-run migration. In a still-rendered instance that runs the installed
package, which breaks both "it never runs the installed package" and "exactly one copy of
the driver" (`0009:57-61`). v4 left the interval as a Deferred item (`v4 :526-528`).

**The decision** (`0010-…:300-310`, "A command the move would break (decided)"):

- The command comes out before the move: the operator takes out the row or script line and
  commits.
- Re-adding waits until the migration is committed, through `pdca` or the OQ3 `cli_name`
  command once it exists.
- A driver-test command such as `make check` is not re-added (0009 "Item 5", suite 2).
- "The way out never points it at the installed package while the instance is still
  rendered."
- The gap is stated as a limit: "From its removal to its re-adding the instance runs without
  that command, and where it is a gate row, a cycle run in between is checked without it."
- The Deferred interval item is deleted, because it is decided now.
- The migration command itself (`:287-289`) is "the step off the eject (0009, 'Instance
  surface', item 6), not a cycle: it starts no leaf and runs no gate". This pre-empts the
  obvious next question: migration itself is the installed package running in a rendered
  instance.

**Why (ii) and not (i), migration rewriting the references.** The cost is countable:

- (i) needs an explicit exception in five places that say migration leaves `pdca.toml` alone:
  - the migration invariant (`:243-246`);
  - "`pdca.toml` stays byte-identical" (`:261-262`);
  - the Item 2 alternative "which its invariant forbids" (`:351-353`);
  - the Graduation clause "every instance-owned file … byte-identical" (`:400-402`);
  - the Backward-compatibility clause "Its `pdca.toml` … stay as they were" (`:469`).

  That reopens the round-1 P1 area (`pdca.toml` conversion vs preservation).
- (i) still needs (ii) for `make check`, which has no rewrite. It also needs (ii) for
  host-tooling paths, since the `pdca` subcommand names are not decided in 0009 "Wheel
  contents" (`0009:317`). So (i) would be a hybrid with (ii) anyway.
- Recorded as an alternative (`:371-375`).

**The same class, found while deciding (each would have been the next round's P1):**

1. **Recovery** (v4 `:291-294`: "reverts that commit to become an ejected instance again").
   With re-adds in later commits, reverting only the migration commit leaves a row that runs
   `pdca` in an ejected instance. Now (`:312-317`): revert that commit and the re-adds after
   it, and remove the `cli_name` shim or alias. Reverting the take-out commit restores the
   command.
2. **The OQ3 (a) shim's lifetime.** v4's Deferred `cli_name` item asked "how a rendered
   instance gets one before it migrates". A shim named `cli_name` that runs the installed
   `pdca` is the same violation. Which `pdca-pdca` a gate gets would depend on `PATH`: the
   rendered `.venv` script or the shim, since gates run `shell=True`, `gates.py:1047-1048`.
   - OQ3 (a) (`:499-505`) now keeps the shim present only while the instance is a package
     instance: from `init` or the move's commit, until Recovery ejects it.
   - The Deferred item (`:581-586`) now asks how a migrated instance gets the shim after its
     commit, and how a revert removes it.
3. **OQ3 `:496-498`.** "Plain `pdca` works in every instance regardless" now says "every
   package instance". Unscoped, it read as endorsing the installed `pdca` in a rendered
   instance.
4. **The OQ3 leaning (`:510-515`).** v4's "keeps working only where the instance has a command
   of that name…, and migration otherwise refuses" contradicted the new rule. It is rewritten
   to "comes out before the move and goes back once it is committed".

**Considered and dropped.** I considered also refusing when a command already runs `pdca` in
an instance whose `cli_name` differs, that is, a row the operator pointed at the installed
package on their own. I dropped it:

- when migration runs, that interval has already happened, and a refusal cannot undo it;
- the refusal would force a pointless remove-and-re-add of a row that is correct after the
  move;
- the interval is operator-made, not design-made, so it is not part of the T5 finding.

### General rule: "add no new absolute guarantee"

Each new decided statement is either checkable as stated or carries its limit:

| Statement | Checkable / limit |
|---|---|
| Success invariant (`:264-266`) | Bounded by the read set; the limit is stated (`:279-285`) |
| "starts no leaf and runs no gate" (`:288-289`) | A property of migration's own code, by construction |
| "The way out never points it at the installed package…" (`:301-303`) | A property of the refusal text; Graduation asserts it ("re-adds no such row before the move is committed", `:400`) |
| The gap without the command (`:308-310`) | Stated as a limit, not hidden |
| Recovery (`:312-317`) | The operator's recovery path, not a guarantee; shim removal is a named operator step |
| OQ3 (a) shim lifetime (`:500-504`) | A constraint on an open option, kept by Recovery's removal step |

## Alternatives I ruled out, with their cost

| Alternative | Size | Why ruled out |
|---|---|---|
| C5 (b): run the gates once after the move | about 4 lines, plus a new post-write failure path | Runs after the writes, so it fails a different way from every other check. Blocks on unrelated red gates and covers no non-gate command. Recorded at `:367-370`. |
| C5: add `.github/workflows/` to the read set | +1 line in the decision | Widens the claim into unreadable `uses:` actions, which is the same finding class. The stock workflow is P and rewritten anyway. |
| T5 (i): migration rewrites the references | +1 exception paragraph and 5 dependent edits (`:243-246`, `:261-262`, `:351-353`, `:400-402`, `:469`) | Reopens round-1's preservation P1 and still needs (ii) for `make check` and host tooling. Recorded at `:371-375`. |
| T5: also refuse operator-made `pdca` rows | about 3 lines | Cannot undo an interval that already happened, and forces a no-op dance. Not design-made. |
| T5 minimal: change only the way-out sentence | about 3 lines | Leaves Recovery, the OQ3 (a) shim timing and the OQ3 leaning contradicting it (items 1–4 above). That would be the next round's P1. |

**The chosen fix is +37 net lines:**

| Part | Lines |
|---|---|
| Success invariant bullets | +10 |
| Operator paragraph | −1 |
| New command paragraph | +12 |
| Recovery | +2 |
| Alternatives (one reworded, two new) | +10 |
| Graduation | +2 |
| Backward compatibility | +1 |
| OQ3 | +2 |
| Deferred | −1 |

## Deviations to weigh at sign-off

- **Length: 586 lines, against "about 300–400"** (v4: 549). The +37 lines are the two P1
  fixes and their follow-through, and nothing else. The sign-off already ruled the document
  "not oversized" and to be kept whole. There is still no step-by-step procedure:
  - the command paragraph states what comes out, when it may come back and the stated gap;
  - the matching mechanism stays deferred (`:573-577`).
- **Behaviour change vs v4:**
  - every rendered instance whose `cli_name` is not `pdca` (pdca-pdca included) now takes its
    T4 row out before the move and re-adds it after the commit;
  - v4 let the operator point it at `pdca` beforehand, which was the T5 defect.

## Verification

C4 exits 77 by design. Criteria 1–4 and 6 are judged by reading, and criterion 5 is
mechanical. Everything below ran on the **final** bytes (draft sha256 `c123b2fc…`), base
`8093bb7` plus the patch:

- **The `T2-docs` row's command,** run from the instance root as the row runs:
  `PDCA_WORKTREE=… ./engine/scripts/run-docs-check.sh` printed `PDCA-EVIDENCE: docs lint clean,
  site render + link audit clean`, rc 0. The site rendered 78 pages with the link audit OK.
- **The gating `host-ci-docs` row's command,** run from the patched worktree:
  `…/engine/scripts/run-host-ci.sh` printed `PDCA-EVIDENCE: host CI parity on the patched
  tree — docs lint clean, site render + link audit clean`, rc 0.
- **The rest of `docs-check.yml` (`:48-84`).** Each checker ran from the base commit's copy
  (`git show HEAD:<checker> | python3 -I -`), with the new file intent-to-add:
  - `docs_links.py`: 737 relative links in 84 files, 0 broken;
  - `adr_index.py`: 16 ADRs, 0 problems;
  - `unittest discover -s .github/docs-check`: 6 tests OK;
  - `test_docs_permission_mode.py`: 6 tests OK.
- **The patch applies.** `git apply --cached --check` passes onto a scratch index read from
  `8093bb7`, and `git apply --check --reverse` passes against the worktree.
- **Every new or changed citation was checked at its line on `8093bb7`:**
  - `gates.py:243` (`cwd=cfg.root`), `:692-702`, `:716`, `:1047-1048`;
  - `template/Makefile:16`, `:24-25`, `:53-61`, `:85-95`;
  - `template/pyproject.toml.jinja:16-17`;
  - `template/pdca.toml.jinja:1228`, `:1236-1247`, `:1256`;
  - `docs/10-upgrading-an-instance.md:34`;
  - `doctor.py:1126-1130`, `config.py:1038-1046`, `cli.py:28-40`;
  - `template/.gitignore.jinja:5`;
  - `copier.yml:90-97`;
  - 0009 `:57-61`, `:69-74`, `:205`, `:317`, `:366`.

### Self-refutation (forced)

**(a) Genuine red? Yes.**

- **The deliverable is absent on the base.** `git cat-file -e HEAD:…/0010-…` fails on
  `8093bb7`, and the base README has 0 lines naming `0010`.
- **The brief's named fault turns every check red.** I changed the 0009 link (`0010-…:20`) to
  `0099-installable-package.md`:
  - host-CI runner: rc 1 (`render_site: 1 dangling output link(s), 1 unresolved source
    link(s)`, `site render + link audit FAILED (rc 1)`);
  - T2 runner: rc 1, the same way;
  - `docs_links.py`: rc 1 (`…/0010-installable-package-instance.md:20: broken link:
    0099-installable-package.md`).

  Restored with the inverse `sed`: `sha256sum -c` against the pre-injection hash printed OK,
  and host-CI was green again.
- **The index row is bound too.** With the draft untracked, `docs_links.py` exited 1 with
  `docs/design/proposals/README.md:29: broken link: draft/0010-installable-package-instance.md`
  (730 links in 83 files).
- **Limit:** the two P1 fixes are prose decisions. No mechanical check binds "the guarantee
  stops where migration stops reading" or "the way out never passes through two drivers", so
  those are judged by reading. I checked every new factual claim at its cited line (above).

**(b) Production path? Yes.** These are the target's own checkers:

- `lint_docs.py`, `render_site.py --check`, `docs_links.py`, `adr_index.py`, and the checkers'
  own tests;
- run through this instance's own `T2-docs` and `host-ci-docs` runners, and through the
  base-commit copies exactly as `docs-check.yml` runs them.

Nothing is re-implemented.

**(c) Does the fixture include the fault? Yes.** The render covered the new page: the
injected dangling link was reported in it. `docs_links` counted the new file: 84 files and
737 links with it, against 83 and 730 without.

## Commit hooks (target `.pre-commit-config.yaml`)

The target has no formatter hook. Its hooks are `forbid-machine-local-files` and two gitleaks
entries pinned at v8.30.1. On the final bytes, with both files staged by name and then
unstaged:

- `forbid-machine-local-files`: neither path matches its `files` regex;
- `gitleaks git --pre-commit --staged --redact --ignore-gitleaks-allow`: no leaks found;
- the `gitleaks-staged-blobs` entry, run verbatim: no leaks found for either file.

**Caveat, as in v4:**

- the local gitleaks is 8.21.2, and the hook pins 8.30.1;
- `pre-commit run` cannot build the pinned golang hook here, because it needs github.com,
  a Go toolchain and module downloads. v4 found the sandbox proxy refusing github.com, and I
  did not widen network access for two prose files.

The publish commit runs the real hook with network access. The slice's declared dependency,
`docs-render deps (.venv)`, was present, and every criterion-5 check ran. The hook that
cannot be initialised offline is not an unlisted dependency of the slice, so no NEEDS-HUMAN
external-dependency marker is raised.

## Worktree state left behind

- The two changes are in `$PDCA_WORKTREE` and unstaged: `README.md` is modified, and the 0010
  file is untracked. Every temporary staging and intent-to-add was reset. The scratch indexes
  live under `$TMPDIR`.
- HEAD is still `8093bb7`. Nothing was committed or pushed, and no PR was opened.
- The untracked `.claude/*` and `.mcp.json` entries are sandbox placeholders. They are not
  mine, and I left them untouched.
