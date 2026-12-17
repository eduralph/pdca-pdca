# Build notes: issue_1201, iteration 6 (Do)

Target: eduralph/pdca-harness. Built on the wave's folded integration line, worktree `HEAD`
`8093bb7` ("pdca-integrate: issue_1200"), which is the bundle's `stack-base-tip`. It carries
#1200's draft 0009 at `docs/design/proposals/draft/0009-installable-package.md`. All
`path:line` references below are on that base plus this patch.

## What this iteration changes: one clause

The Iteration 5 sign-off carry-forward asks for a one-line fix: the `cli_name` exemption in
"Migration success (decided invariant)" → "What the move takes away". It says to change nothing
else in the draft or the index row.

- `docs/design/proposals/draft/0010-installable-package-instance.md:276-279` (v5 `:276-278`):
  - **Before:** "…, unless that name is `pdca`, the installed package's one console script
    after the move (0009, "Package identity")."
  - **After:** "…, unless that name is `pdca` and resolves, on migration's `PATH`, to the
    installed package's one console script (0009, "Package identity")."
  - The next sentence ("The stock gating T4 row names it, as it runs
    `{{ cli_name }} contribcheck` (`template/pdca.toml.jinja:1228`).") is unchanged word for
    word. It is only reflowed at the draft's 92-column prose wrap, so the hunk grows from 3
    lines to 4.
- **Everything else is v5's patch, byte for byte.** `diff iteration-v5/patch.diff patch.diff`
  shows only these differences:
  - the clause's lines (3 in v5, 4 here);
  - the new blob id;
  - the hunk header, `+1,586` → `+1,587`.

  The index row (`docs/design/proposals/README.md:29`) is byte-identical to v5's hunk.

**Starting point.** "Change nothing else" means the v5 draft is the base for this edit. I
applied `iteration-v5/patch.diff` (`git apply --check` was clean on `8093bb7`) and edited
only that clause. From the previous iteration I read only three files:

- `patch.diff`, the starting text;
- `check-review.md`, for the exact C5 finding and the reviewer's reproduction;
- `session-carry-forward`.

## Why this wording

**The defect** (iteration-v5 C5, P1). v5 exempted the name `pdca` unconditionally, as "the
installed package's one console script after the move". On today's harness that claim does
not hold:

- The rendered install is editable: `template/scripts/bootstrap-tools.sh:88` runs
  `pip install -q -e "$ROOT"`.
- Its launcher lives in the instance's `.venv`. That directory is gitignored
  (`template/.gitignore.jinja:5`) and is no entry of `template/`, so it is nothing migration
  removes.
- `bootstrap-tools.sh` also links the launcher onto `PATH` as `~/.local/bin/<cli>` (comment
  at `:92-96`, `venv_bin` at `:128`, `ln -s` at `:161`).
- So after `src/` is removed, that launcher still exists. When it comes first on `PATH` it is
  still what bare `pdca` resolves to, and it fails on import.
- The stock gating T4 row runs it by bare name (`template/pdca.toml.jinja:1228`) through
  `shell=True` (`template/src/pdca_harness/gates.py:1048`).
- The v5 reviewer reproduced exactly this: `ModuleNotFoundError: No module named
  'pdca_harness'` after moving `src/` aside.

**What the fix does.** The exemption now depends on what the name resolves to. When bare
`pdca` resolves to the rendered launcher, in `.venv` or through the bootstrap link, the
exemption does not apply. That script then counts as "something the move takes away", and the
T4 row names it. The decided invariant (`:264-266`) therefore makes migration refuse before
its first write and list the row. The way out is the already decided "comes out before the
move, re-added once it is committed" (`:301-311`). The human said not to rework that, and
this change does not touch it.

**Why ", on migration's `PATH`," was added to the sign-off's example wording** ("unless that
name is `pdca` and resolves to the installed package"):

1. **Checkable as stated.** Iteration 4's general rule is "Every decided invariant must be
   checkable as stated, or state its limit." A bare "resolves" leaves open *where*: at Check
   time, in the driver's environment, which migration cannot observe, or at migration time.
   Naming migration's own `PATH` makes the condition something migration can check. It also
   shows the limit: a gate run later under a different `PATH` may resolve the name
   differently, and the clause does not claim to cover that.
2. **Consistent with "Where it stops"** (`:280-286`; the PATH item is at `:284`). That bullet
   excludes the *text* of a program reached through `PATH`. The qualification asks only
   *which* program `PATH` yields for the one name `pdca`, not what that program contains. The
   two do not overlap, and naming `PATH` in both places makes the split visible.
3. **No new mechanism and no new open question.** The draft already defers "How migration
   matches what a command it reads names … resolved as `doctor` resolves the `notes_cmd`
   tool" (`:574-578`). That is `_have(tool)`, a `PATH` lookup in the running process, or a
   repo-relative script (`template/src/pdca_harness/doctor.py:1126-1130`, `:1128`). "On
   migration's `PATH`" names that deferred lookup.
4. **The package can check it.** 0009's core invariant says `pdca doctor` reports which copy
   of the driver runs "and where it was loaded from"
   (`docs/design/proposals/draft/0009-installable-package.md:59-61`). So the package knows
   its own location and can compare a resolved `pdca` against it. How it compares
   (resolving the link, the entry-point path) is mechanism. The existing Deferred `cli_name`
   bullet (`:582-587`) and the matching bullet (`:574-578`) already hold it.

**Kept and dropped.**

- Kept "(0009, "Package identity")": 0009 fixes "one console script, `pdca`"
  (`0009-installable-package.md:69-74`), and the brief requires citing 0009 by section for
  each decision taken from it.
- Dropped "after the move". That was the false part: a command is not the installed
  package's script merely because it is named `pdca`.

## Consistency checks, and what I deliberately left alone

- **Deferred `cli_name` bullet** (`:582-587`). It still says the rendered install's script
  "stays in the instance's `.venv` … and stops working once `src/` is removed". That agrees
  with the fix. The decided part: the script counts as taken away while `pdca` resolves to
  it. The deferred part: what happens to the script, and where the shim lives.
- **"Where it stops", PATH item** (`:284`): consistent, as explained in point 2 above.
- **Graduation criteria** (`:398-403`). This list names fixtures migration must refuse on:
  a `make check` row, and a `cli_name` other than `pdca`. It never says that `pdca` passes,
  so it does not contradict the qualified exemption. The natural new fixture would be "stock
  `pdca` resolving to the rendered launcher". I did not add it, because the instruction was
  "Change nothing else … Add no new guarantee, section or open question". It is a candidate
  P2 (a fixture, which is mechanism level) for the implementation slice.
- **The re-add "through `pdca`"** (`:306`). After a committed move, if `pdca` still resolves
  to the rendered launcher, a re-added row fails the next time it runs. That happens after
  migration reports success, so it is outside the guarantee. The human accepted the
  remove-before, re-add-after rework as it stands. Not touched.
- **Open question 3, "Plain `pdca` works in every package instance regardless"**
  (`:497-499`). This is about the installed `pdca` finding its instance by walking up to
  `pdca.toml` (`config.py:1038-1046`), not about a name shadowed on `PATH`. Not touched.
- **No other unconditional claim remains.** Searching the draft for "console script" and
  "after the move" finds only:
  - `:274` and `:277`: this bullet;
  - `:493`: Open question 3's "0009 fixes one console script, `pdca`", which is true of 0009
    (`0009-installable-package.md:74`, `:361`);
  - `:368-371`: the rejected alternative, "run the instance's gates once after the move".
- **Rubric, "template and rendered output stay in step":** does not apply. Proposals are not
  mirrored under `template/`. `template/docs/` holds only `INTEGRATION.md.jinja`,
  `fork-discipline.md.jinja` and `principles.md.jinja`, and `git ls-files template/` has no
  `design/proposals` path.

## Verification

There is no test file. The brief says: "Test file: none: a docs-only deliverable. C4 exits 77
by design (INTEGRATION §4)." The machine checks for criterion 5 all ran on `8093bb7` plus this
patch, using the target's checkers by path and the instance's own gate scripts:

- **T2-docs.** The instance's `engine/scripts/run-docs-check.sh`, run from the instance root
  with `PDCA_WORKTREE` set: `lint_docs: OK`, `render_site: wrote 78 page(s)`,
  `link audit OK`, exit 0.
- **host-ci-docs.** The instance's `engine/scripts/run-host-ci.sh`, run from the patched
  worktree: the same three results, exit 0.
- **The rest of the target's `.github/workflows/docs-check.yml`:**
  - `docs_links.py`: "737 relative links in 84 Markdown files, 0 broken", exit 0;
  - `adr_index.py`: "16 ADRs, 0 problems", exit 0.

  Both ran with `python3 -I` under a temporary `GIT_INDEX_FILE` in `$TMPDIR` with the two
  files staged. `docs_links.py` scans `git ls-files` (`.github/docs-check/docs_links.py:291`),
  so it cannot see the untracked 0010 file, while host CI sees it committed. The worktree's
  real index was not touched; `git diff --cached` is empty.
- **Red control.** In a scratch export under `$TMPDIR` (`git archive HEAD` plus the two
  patched files), I broke 0010's Motivation link to 0009 (`:20`). `render_site.py --check`
  then exited 1 with "dangling link in output:
  design/proposals/draft/0010-installable-package-instance.html ->
  0009-installable-package-BROKEN.md". With the link restored it exited 0 with "link audit
  OK". The scratch render used the worktree's cached `.cache/mermaid-11.4.1.min.js` through
  `MERMAID_JS` (`docs/publishing/tools/render_site.py:509-516`). The default would have
  fetched it from cdn.jsdelivr.net, which the sandbox blocks.
- **The target's commit hooks** (`.pre-commit-config.yaml`); there is no formatter hook:
  - `gitleaks stdin --redact --ignore-gitleaks-allow` over both files: "no leaks found";
  - the `forbid-machine-local-files` pattern matches neither path;
  - no trailing whitespace or tabs, and the file ends with a newline.
- **The patch applies.** `git apply --cached --check` against a copy of the index at `HEAD`
  `8093bb7` is clean.

## Refute-your-own-test (forced)

- **(a) Genuine red?**
  - *For the criterion-5 docs checks:* yes. Breaking the 0009 link turned
    `render_site.py --check` red (exit 1, the dangling-link line above), and restoring it
    turned it green.
  - *For this iteration's actual change:* there is no mechanical red→green. The qualified
    exemption is a design statement that is judged by reading. The brief says "Criteria 1–4
    and 6 are checked by reading", and C4 exits 77. A search for the new words would fail on
    v5 and pass on v6, but that is a proxy next to the criterion, not evidence that it
    holds, so I do not claim it.
  - *Honest status:* the C5 P1 is addressed by text whose adequacy the reviewer and the human
    judge.
- **(b) Production path?** Yes. Every check ran the target's own unmodified checkers by path
  (`docs/publishing/tools/lint_docs.py`, `render_site.py`, `.github/docs-check/docs_links.py`,
  `adr_index.py`) and the instance's own unmodified gate scripts. No copies and no stand-ins.
- **(c) Fixture includes the fault?**
  - For criterion 5: yes. The red control put the fault the brief names, a broken relative
    link to 0009, into the real deliverable file.
  - For the C5 scenario, the rendered editable launcher shadowing the installed package
    through the bootstrap `PATH` link: I did not re-run the reviewer's reproduction. It needs
    a rendered instance plus a separately built and installed package. The iteration-v5
    evidence already shows the launcher surviving the removal of `src/` and failing with
    `ModuleNotFoundError`.
  - The proposal's migration command does not exist yet, so there is no production code path
    to drive for the invariant itself. The reworded clause is written against exactly that
    scenario.

## External dependencies

The brief names `docs-render deps (.venv)`, and they were present: the instance `.venv` Python
rendered the site. Nothing unlisted was needed, so there is no NEEDS-HUMAN external dependency.

## For the human at sign-off

- **Wording.** This patch adds ", on migration's `PATH`," to your example wording, for the
  reasons in points 1–4 above. If you prefer the bare example, the clause would read "unless
  that name is `pdca` and resolves to the installed package's one console script (0009,
  "Package identity")". That gives up naming where the lookup happens, which is the
  "checkable as stated" point from iteration 4.
- **Graduation fixture gap.** See the Graduation item under Consistency checks: a candidate
  P2 for the implementation slice. It was left out on purpose, per "change nothing else".
