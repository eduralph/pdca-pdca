# Build notes: issue 1148 / template-integration-release-candidate-rule (Do, iteration 5)

Target: `eduralph/pdca-harness` @ `release/0.60`. The worktree base is `832a5cc`
(= `origin/release/0.60`). All `path:line` citations are on that commit unless they say
"post-patch" or name another ref.

## What ships

- `patch.diff`: two doc hunks, 9 lines added, 0 removed. Nothing else.
- **No test file.** The brief says `Test file: none: docs-only slice`, and the iteration-4
  sign-off says "Do not add any test to make C4 go red/green". C4 exits 77
  `PDCA-UNVERIFIABLE`, the change goes to §6, and it is judged by reading (INTEGRATION §4).

| File | Where, on `release/0.60` | Post-patch lines |
|---|---|---|
| `template/docs/INTEGRATION.md.jinja` | §2 is `:22-26`. Two prompts are inserted after `:26` (`- **Master-vs-maintenance rule:** TODO (cite the project's own statement)`), in the same shape. | `:27-29` `Release-candidate rule:`, `:30-33` `Live lines:` |
| `template/PCDA/quality-cycle/05-repository-integration.md` | §"2. Branch-target rules" is `:49-56` ("Integration MUST declare:" at `:51`). Two bullets are inserted after the master-vs-maintenance bullet at `:56`. | `:57` release-candidate rule, `:58` live lines |

Not touched:
- 05 §Maintenance, `:179-185`. Post-patch it is `:181-187`, byte-identical (shown below).
- `tests/` and `template/tests/`.
- Any `pdca.toml` / `template/pdca.toml.jinja` key.
- No link to the ADR.
- `docs/01-render-and-integrate.md:94`.

## Iteration-4 carry-forward: how this attempt addresses it

The sign-off said: "Drop the render test … Revert ALL changes under tests/ … Ship ONLY the
two doc hunks, keeping this round's wording as is … C4 exit 77 … is the accepted path."

- **No test changes.** This attempt starts from a clean worktree at `832a5cc` and never
  edits `tests/` (`tests/test_render_and_run.py`, `tests/copier_support.py`,
  `tests/test_update_compat.py`) or `template/tests/`. `git diff --quiet -- tests/
  template/tests/` exits 0. That means no parser, no `setUpClass` refactor, and no wording
  pins.
- **Round-4 wording kept byte for byte.** I compared my diff of the two files with the
  first two file sections of `iteration-v4/patch.diff` (everything before its first
  `diff --git a/tests/` line) using `diff`, and they are identical. That includes the blob
  ids: 05 `d045f03..ec0ef8d`, jinja `c59b415..2f1150e`. The base blobs on `832a5cc` are the
  same `d045f03` / `c59b415` round 4 was written against, so the hunks are not re-based
  guesses.
- **C4 at 77 is the accepted path, and I confirmed it on this exact patch** (C4 below).
- The iteration 1–3 carry-forwards (C4 red→green, C5 causal adequacy of the test,
  `setUpClass` cost, the `_section` docstring) were all about the render test. The
  iteration-4 sign-off dropped that test, which supersedes them, so I did not re-attempt
  any of them.

## Why this text meets the brief

**Criterion (a): two new prompts after `Master-vs-maintenance rule` in rendered §2.**

- `Release-candidate rule:` is `TODO / none`. It covers:
  - where a fix for a candidate goes while the candidate is tested,
  - where everything else goes meanwhile,
  - how fixes travel between the lines,
  - "cite the project's own statement".
- `Live lines:` is `TODO`. It covers:
  - the branches the map names that are live now,
  - the release steps that change them (a release or candidate branch is created, a
    release ships, a maintenance branch is retired),
  - "updated through Act, as an act-log entry recorded with that release step".

Both prompts use the section's `- **Label:** TODO …` shape, the one at
`INTEGRATION.md.jinja:26`. The continuation lines use a two-space indent, so CommonMark
keeps each wrapped prompt one list item. The added lines are at most 89 columns, in line
with the file's own wrapped prose (up to 84, `:1-12`).

**Criterion (b): 05 §2 lists the release-candidate rule beside the master-vs-maintenance
rule, and says live lines change at release steps, so the map is updated through Act at
each such step.**

- Post-patch `:57` is the release-candidate bullet, directly after the master-vs-maintenance
  bullet at `:56`. It is conditional ("if the project tests release candidates"), which
  matches the prompt's `TODO / none`.
- Post-patch `:58`: "They change at release steps (…), so the branch map is updated at each
  such step, not only once at integration. Per §Maintenance below, that update goes through
  Act: an act-log entry (A6 append-only) recorded with that release step, never a mid-cycle
  edit."
- This agrees with §Maintenance (`:179-185`) as it stands:
  - §Maintenance says the integration is "maintained by Act". The bullet says the update
    "goes through Act".
  - §Maintenance says "Updates land as act-log entries (A6 append-only)". The bullet says
    "an act-log entry (A6 append-only)".
  - §Maintenance says "A1 (no Act mid-cycle) applies … not an in-place integration edit".
    The bullet says "never a mid-cycle edit".

**Invariant to restore.** The candidate line and how current the branch map is each now
have their own prompt in the template's integration doc (the two jinja prompts) and their
own line in the §2 guidance (05 `:57`, `:58`).

**Neutral on the release model.**
- Neither text says *when* a release branch is created. Both say only "a release or
  candidate branch is created". ADR-0020 §4 (`docs/design/adr/0020-bug-track.md:130-131`)
  says "created when that release ships". The `main` README
  (`origin/main:README.md:237-241`, not on `release/0.60`, whose README is 226 lines and has
  no "candidate") says the first candidate cuts `release/X.Y`. The guidance follows
  neither, so it contradicts neither.
- Both texts ask the instance to cite its own statement.
- `Live lines:` is informational only. It leaves ADR-0020's [OPEN] item on where the
  supported-release list lives (`docs/design/adr/0020-bug-track.md:382-383`) alone and adds
  no `pdca.toml` key.
- Neither file links the ADR.

## Evidence

### Red→green on a fresh `copier copy`: criteria (a) and (b), on the rendered files

These are two real renders, using the copier CLI 9.17.0 from the instance venv. The
arguments mirror `tests/test_render_and_run.py`: a tagged throwaway git repo,
`-d project_name="Render Test" -d tracker_url=https://x/issues`, `--defaults --trust`.
- **pre** = `git archive 832a5cc` (pristine `release/0.60`).
- **post** = the same export with the shipped `patch.diff` applied by `git apply`. This
  also shows `patch.diff` applies to the base.

Both renders exit 0 with 282 files and no leftover `.jinja`.

| Check | pre (no fix) | post (fix) |
|---|---|---|
| `grep -E '^- \*\*(Release-candidate rule\|Live lines):\*\*' docs/INTEGRATION.md` | **no match (rc 1): RED** | **`:27` and `:30`: GREEN** |
| Rendered §2 of `docs/INTEGRATION.md` | 4 prompts, ending at `Master-vs-maintenance rule` | the same 4, then `Release-candidate rule:` and `Live lines:` in the same list, before `## 3.` |
| Rendered `PCDA/quality-cycle/05-repository-integration.md` | §2 ends at the master-vs-maintenance bullet | `diff` = `56a57,58`: exactly the two bullets, in §2's list |
| Rendered 05 §Maintenance | — | byte-identical to pre |
| `diff -rq pre/out post/out` | — | only `docs/INTEGRATION.md`, `PCDA/quality-cycle/05-repository-integration.md`, and `.copier-answers.yml` (its `_src_path` line only: the two source directories differ) |

`patch.diff` also passes `git apply --cached --check` against `origin/main`. Both files
are byte-identical on `release/0.60` and `main` (`git diff --stat` between the two refs is
empty), so the forward merge is clean, as the brief expects.

### C4 `./engine/scripts/run-verify.sh`: exit 77, as accepted

I ran it with `PDCA_BUNDLE` set to this output directory, which holds this `patch.diff`.
Output: `PDCA-UNVERIFIABLE: patch ships no test (changed:
template/PCDA/quality-cycle/05-repository-integration.md template/docs/INTEGRATION.md.jinja)`.
That is the `rc=77` exit. These cite the instance script, not the target: the script
classifies both paths as non-behavioural (`*.md|*.md.jinja`, `engine/scripts/run-verify.sh:137`)
and exits at `:143`. Before that exit it only reads the patch (`git apply --numstat`,
`:131`), and the worktree stayed unchanged.

### T2 `./engine/scripts/run-docs-check.sh`: clean

- `lint_docs: OK`
- `render_site: wrote 76 page(s)`
- `link audit OK`
- `PDCA-EVIDENCE: docs lint clean, site render + link audit clean`

T2 does cover the 05 edit. `docs/publishing/tools/lint_docs.py:33,80-82` and
`docs/publishing/tools/render_site.py:73,312` scan `template/PCDA/quality-cycle/*.md`. The
`.jinja` file is outside T2's scope; it is covered by the renders above and by T3's render
suites.

### T3 `./engine/scripts/run-suite.sh`: no outcome changed by the patch (base == patched)

I ran T3 three times through the project's runner, each bounded by `timeout 3600`
(= `[gates].default_timeout_secs`).

1. **In the worktree (`$PDCA_WORKTREE`).**
   - Root suite: 3 errors, all `EACCES` in `shutil.copytree(REPO, …)`
     (`tests/test_render_and_run.py:43`, `tests/test_render_cli_name.py:63`,
     `tests/test_update_compat.py:103`). The cause: while any command runs, this Do
     session's bwrap sandbox puts unreadable placeholder entries (`.mcp.json`,
     `.claude/commands`, `.claude/hooks`, …) at the worktree root. The suites copy the
     whole root and fail before reading any template file. This is environmental and has
     nothing to do with the patch.
   - Driver suite: 3928 tests, `failures=1, errors=1, skipped=19`. Both are
     sandbox-bound:
     - `template/tests/test_leaf_workspace_admission.py:776` (called from `:1205`) is
       denied `socket(AF_UNIX)` with `EPERM`.
     - `template/tests/test_leaf_sandbox_install.py:1299` checks that the installed
       `bwrap` nests, which fails inside this bwrap sandbox.
2. **In two `git clone --shared` checkouts of `832a5cc` under this output directory.**
   These have no placeholders and keep the `vX.Y.Z` tags `test_update_compat` needs
   (`:56-69`; newest reachable is `v0.59.0`). One is **base** (unpatched), the other is
   **patched** (shipped `patch.diff` applied). The `FAIL:`/`ERROR:` lines, the `Ran N` /
   `FAILED (…)` counts and the `PDCA-EVIDENCE` line are **identical** between them
   (compared with `diff`), and the `ok` count is 60 in both.
   - Root suite: 61 tests. The 5 `UpdateCompat` cases pass (`copier update` from `v0.59.0`
     onto the patched tree included), and so does
     `RenderCliName.test_namespaced_cli_name_reaches_every_rendered_command`.
   - The only root failure is `test_render_then_slice`. It fails at its last assertion,
     `tests/test_render_and_run.py:87`, where the rendered instance's own shipped suite
     exits 1. Every render assertion before `:87` passed: pdca.toml exists, placeholders
     are substituted, no `.jinja` is left, the TOML is valid, and the answers file has
     `_commit: v0test`.
   - The nested suite fails on the same two sandbox-bound tests, plus
     `test_flow_slice.CliSurface.test_no_pdca_toml_is_clean_error_not_traceback` (rc 0 != 2).
     **All of this happens identically on the unpatched base.** I did not investigate
     further: it is pre-existing in this environment and outside the slice.

T3 is advisory, and Check re-runs it in the driver's environment, which has none of these
sandbox restrictions. Locally, the patch changes no T3 outcome, and the template renders
cleanly before and after.

### Commit-readiness under the target's own hooks (`.pre-commit-config.yaml`)

The target has no formatter or linter hook. Its hooks are a secret guard only:
- `forbid-machine-local-files` (`:17-22`),
- `gitleaks` (`:24-27`, pinned `v8.30.1`, `args: [--ignore-gitleaks-allow]`),
- `gitleaks-staged-blobs` (`:33-38`).

Steps and results:
- I staged only the two files by name and ran `pre-commit run --files <the two>`.
  pre-commit could not build the pinned gitleaks hook: it needs `git fetch` from
  `github.com/gitleaks/gitleaks`, which the sandbox proxy refuses. So I ran each hook's
  logic directly against the staged index instead:
  - `forbid-machine-local-files`: its filename regex matches neither path → pass.
  - `gitleaks git --pre-commit --redact --staged --verbose --ignore-gitleaks-allow` →
    `no leaks found`, rc 0.
  - `gitleaks-staged-blobs`: the hook's `entry` (`:36`), run verbatim over the two
    filenames → `no leaks found` twice, rc 0.
- Then I unstaged the two files (`git reset -q -- <the two>`). The working-tree edits are
  intact and the index is clean.
- **Gap:** these runs used the locally installed gitleaks **8.21.2**, not the pinned
  8.30.1. The added text is English prose with no token-, key- or URL-like strings, so a
  newer rule set flagging it is not a realistic risk. The publish commit runs the real
  pinned hooks anyway.
- `git diff --check` is clean: no trailing whitespace and no conflict markers.

## Refute-your-own-test (forced): (a) / (b) / (c)

No test ships (brief: `Test file: none`; iteration-4 sign-off: no test). The answers below
are for the red→green evidence that stands in for a test, the two-render grep above.

- **(a) Genuine red?** Yes. The **pre** render is the fix-absent state: a `git archive` of
  the pristine base `832a5cc`, which is exactly "fix reverted". The grep for the two
  labels returns no match (rc 1), and 05 §2 ends at the master-vs-maintenance bullet. With
  the shipped `patch.diff` applied, both labels appear at `:27`/`:30`, and the rendered 05
  gains exactly the two bullets.
- **(b) Production path?** Yes. These are real `copier copy` renders of the actual
  template tree, with the same data and flags as the repo's own render suite. What was
  grepped is the `docs/INTEGRATION.md` and `PCDA/quality-cycle/05-repository-integration.md`
  a new instance receives. Nothing is copied, mocked or re-implemented.
- **(c) Fixture includes the fault?** Yes. The pre fixture is the target base exactly as
  it ships today, the defect state the brief describes (repro: four §2 prompts, no
  "candidate" in either file). Nothing was curated out.
- **Honest limit:** this evidence is one-shot. No regression test guards the prompts going
  forward. That is by the human's iteration-4 decision and the brief's scope ("a new render
  test" is out of scope), so C4 stays 77 → §6, and the change is judged by reading.

## Rubric self-review (against the target's review rubric)

- **Deterministic driver / STOP discipline / fail-open:** no code is touched.
- **Template and rendered output stay in step:**
  - The change is made in `template/` itself.
  - `git ls-files` shows no other tracked copy of either file in the target, and nothing
    else carries the §2 prompt text (`git grep 'Master-vs-maintenance rule'` hits only the
    two edited files).
  - No new config key, so no `template/pdca.toml.jinja` change is needed.
  - The self-hosting instance's own `docs/INTEGRATION.md` is out of scope (brief).
- **Workflows, partial state, persistence order, stale state, locks:** not touched.
- **Hand-written Markdown parsing:** no parser ships (round 4's test parser is dropped).
- **Workflow path handling:** not touched.
- **Tests CI does not run:** no test changes. The suites that read the changed files are
  T2's `lint_docs.py`/`render_site.py` (05) and T3's render suites (both files). I ran
  both; results are above.

## Ruled out

- **Re-adding a render test or any wording pin:** excluded by the iteration-4 sign-off
  and the brief's scope. Rounds 2–4 went to hardening exactly that.
- **Rewording the prose:** the human judged round 4's prose fit for purpose and asked for
  it as is. Any change would reopen that judgement.
- **Editing 05 §Maintenance, adding a `pdca.toml` key for the supported-release list,
  linking ADR-0020, or touching `docs/01-render-and-integrate.md:94`:** all out of scope
  per the brief.

## Manual validation for the human at sign-off (§6: docs-only and `template/PCDA/quality-cycle/`)

1. Read the two hunks in `patch.diff` against `template/docs/INTEGRATION.md.jinja:22-26`
   and `template/PCDA/quality-cycle/05-repository-integration.md:49-56` and `:179-185` on
   `release/0.60`.
2. Optional re-render, from an instance venv with copier. Run
   `copier copy --defaults --trust -d project_name="Render Test" -d tracker_url=https://x/issues <tagged copy of release/0.60 + patch> <out>`,
   then `grep -n -E '^- \*\*(Release-candidate rule|Live lines):\*\*' <out>/docs/INTEGRATION.md`.
   Expect `:27` and `:30`, directly after `Master-vs-maintenance rule`. On the unpatched
   base, expect no match.
3. Confirm T3 in Check's `check-gates.json`, which runs in the driver environment without
   this Do sandbox's placeholders, socket and userns limits.

## Scratch (not artifacts)

These are under this output directory; the driver copies only `patch.diff` and
`build-notes.md`:
- `.do-render/` (pre/post renders)
- `.do-clone/` (base/patched clones)
- `.do-logs/` (`T2-docs.log`, `T3-suite.log`, `T3-suite.{base,patched}-clone.log`)
- `.do-scratch-index` (the throwaway index for `git apply --cached --check`)

The worktree carries only the two modified files, plus git-ignored `__pycache__/` from the
suite runs.
