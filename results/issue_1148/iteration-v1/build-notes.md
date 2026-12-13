# Build notes — issue 1148 / template-integration-release-candidate-rule

Target: `eduralph/pdca-harness @ release/0.60`. The worktree HEAD is `832a5cc` and equals
`origin/release/0.60`. All line numbers below are on that branch.

## Change

1. `template/docs/INTEGRATION.md.jinja:26`: the `Master-vs-maintenance rule` prompt stays as
   it is. Two prompts follow it at **:27–28**, written in the same `- **Label:** TODO …`
   style as `:23-26`:
   - `- **Release-candidate rule:** TODO / none (…where a fix for a release candidate goes while it is tested, where everything else goes meanwhile, how fixes travel between the lines; cite the project's own statement)`
   - `- **Live lines:** TODO (…the branches the map names that are live now, and the release steps that change them: a release or candidate branch is created, a release ships, a maintenance branch is retired; updated through Act, as an act-log entry recorded with that release step)`
2. `template/PCDA/quality-cycle/05-repository-integration.md:56`: the master-vs-maintenance
   bullet stays as it is. Two bullets follow it at **:57–58** under §"2. Branch-target rules"
   (`:49-56`):
   - **The release-candidate rule**: conditional ("if the project tests release candidates"),
     with the same three questions and "cite the project's own statement of it".
   - **The live lines**: they change at release steps (the same model-neutral list as the
     prompt), so the branch map is updated at each step, not only at integration. "Per
     §Maintenance, that update goes through Act: an act-log entry recorded with the release
     step, never a mid-cycle edit." This matches §Maintenance as it stands on the target
     (`05-repository-integration.md:179-185` before the patch, `:181-187` after: "Updates land
     as act-log entries (A6 append-only). A1 (no Act mid-cycle) applies"). §Maintenance is not
     edited.

Model neutrality, per the brief's invariant: neither file says *when* a release branch is
created. Both use the neutral phrase "a release or candidate branch is created", so neither
follows ADR-0020 §4 ("created when that release ships") or the `main` README. The README's
candidate model (`origin/main:README.md:237-241`: the first candidate cuts `release/X.Y`,
candidate fixes land there, `main` moves on) is the motivating case. The template does not
cite it or the ADR, and the brief says not to link the ADR. The patch adds no `pdca.toml`
key, so the "new config key → `template/pdca.toml.jinja`" rule does not apply. `Live lines:`
is informational only and leaves ADR-0020's [OPEN] supported-release list alone.

## What I ruled out

- **A new render test asserting the §2 labels.** The brief puts it out of scope: no existing
  test checks §2 fields, so the issue's conditional item 3 does not apply. Test file: none,
  as the brief says.
- **Editing §Maintenance, or the summary at `docs/01-render-and-integrate.md:94`.** Both are
  out of scope.
- **Putting the live-lines text in the release-candidate bullet.** Live lines apply to every
  release model, not only to projects with candidates (a maintenance branch retiring is a
  live-line change too), so each topic gets its own bullet and prompt.

## Evidence (docs-only; C4 is expected to be 77 PDCA-UNVERIFIABLE → §6)

- **Before/after render of criterion (a)** (the brief's stated red/green). I made two
  throwaway git copies of the tree, one `git archive HEAD` and one `git archive HEAD` with
  the patch applied. Each was committed and tagged `v0test`, as
  `tests/test_render_and_run.py:43-47` does, then rendered with the instance venv's
  `copier copy --defaults --trust`:
  - before: `grep -E "Release-candidate rule:|Live lines:" docs/INTEGRATION.md` matches
    nothing (red).
  - after: both match, at rendered `docs/INTEGRATION.md:27-28`, right after
    `Master-vs-maintenance rule` (green). The rendered
    `PCDA/quality-cycle/05-repository-integration.md` contains both new bullets.
- **T2 `./engine/scripts/run-docs-check.sh`:** "docs lint clean". The site render and link
  audit leg failed only because the sandbox proxy denied `cdn.jsdelivr.net:443`. That is an
  environment limit, not a patch defect. The patch adds no links.
- **T3 `./engine/scripts/run-suite.sh` on the worktree:** the root render/update tests errored
  in `shutil.copytree` with `Permission denied` on the sandbox's placeholder files
  (`.mcp.json`, `.claude/*`). Those files are untracked and exist only while my sandbox runs.
  In the driver suite, the failures were `test_leaf_workspace_admission` (AF_UNIX socket
  denied) and `test_leaf_sandbox_install` (nested bwrap). None of these involve the patched
  files.
- **The same root suites run from the clean archive copies** (`tests.test_render_and_run`,
  `tests.test_render_cli_name`, `tests.test_update_compat`): **identical results before and
  after the patch**. The same 4 sandbox-bound tests fail in the rendered instance's suite in
  both runs: the keyring socket test, the bwrap nest test, the `test_flow_slice` no-toml CWD
  test, and the wrapping `test_render_then_slice`. In both runs 1 test is skipped
  (update-compat needs a prior release tag, which the archive copy lacks). The patch
  introduces no regression. The real T3 run at Check, outside my sandbox, is authoritative.
- **Commit hooks** (`.pre-commit-config.yaml`): the machine-local-files rule matches neither
  file. `gitleaks stdin` over the diff: "no leaks found".

## Self-refutation (a)/(b)/(c)

- **(a) Genuine red?** Yes, at the level the brief defines for a docs-only slice. The
  pre-patch render has neither label and the post-patch render has both. No unit test exists
  by design (brief: "Test file: none"). C4 will honestly report PDCA-UNVERIFIABLE, and the
  wording is judged by reading at §6 (INTEGRATION §4).
- **(b) Production path?** Yes. The red/green came from rendering the real template with real
  copier, not from reading the `.jinja` source.
- **(c) Fixture includes the fault?** Yes. The "before" render is the unmodified
  `release/0.60` tree that has the gap.

## For the human at sign-off

Read the two new 05 bullets against §Maintenance (`:181-187` post-patch) and against
ADR-0020 §4 (`docs/design/adr/0020-bug-track.md:130-131`). The wording is meant to be neutral
on when a release branch is created.
