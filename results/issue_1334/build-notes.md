# Build notes: issue_1334, iteration 8

For the human at sign-off; the reviewer does not get this file. Paths are under `template/`
unless they start with `docs/` or `README.md`. "base" is `0c5b5d8`; other line numbers are in the
patched tree. This is iteration 7's patch with your two points fixed on top. Nothing else changed.

## Read this first

- **No logged-in Claude Code has ever run under this policy**, and `RealClaudePublisher` has never
  run. Every offline cell shows what the harness hands over, not what Claude Code then enforces.
- **C4 on the whole patch is red in my sandbox**, for the one cell the brief names
  (`test_publisher_gh_finds_no_login_in_the_os_keyring_either`, sockets blocked). Without that one
  test file the same script gives C4 PASS. The gate host has to give the real verdict.

## The two points

| # | What changed | Where | Cells |
|---|---|---|---|
| 1 | In an operator's read deny, `.` and `..` are no longer taken for a name that matches at any depth. They stand for the instance root and the directory above it, so the leaf is refused | `src/pdca_harness/publisher_confine.py:948-949` (docstring `:936`) | `tests/test_publisher_leaf_sandbox.py:1140`, all six spellings in both settings files |
| 2 | The `WebFetch` tool is named as a way out that needs no open domain | `docs/03-plan.md:886` | none |

- **Point 1 is the condition the review tried**, `name not in (".", "..")`. `Read(issue_1/**)` and
  `Read(results/**)` still refuse, and the rules that still start (`:1160`) still start.
- **One row more than you asked for.** A version that took *every* name opening with a dot for no
  name passed all cells. So the cell at `:1150` now also has a bundle root `work/.results` with
  `Read(.results/**)`, which must refuse.
- **Point 2's wording** follows the vendor: "Claude's file and web tools, such as Read, Edit, Write,
  WebFetch, and WebSearch, run outside the sandbox and follow your permission rules"
  (code.claude.com/docs/en/sandbox-reference, "What runs outside the sandbox", read 2027-01-01). The
  text also says that a bare `WebFetch` allows every site and that the harness doesn't refuse such
  a rule.

**Did this rule lose anything else?** I compared it with iteration 7's and with the one before
iteration 6, on 14,640 relative rules (up to four parts out of `.`, `..`, `*`, `**`, the real
directory names, others, and empty). None that either of them refused starts the leaf now. 18 more
are refused than in iteration 7, all of them spellings of `.`, `..`, `./**` or `../**`.

## Please look at

- **Two odd spellings still start the leaf:** `Read(././issue_1/**)` and `Read(issue_1/**/**)`. The
  code review noted them with "no action needed". The deny reaches the policy unchanged, so at worst
  the leaf can't read its bundle.
- **From earlier rounds, unchanged:**
  - `Read(./!x)` is left out of the policy as an exception, and named on stderr. The vendor's page
    only speaks of a pattern that *starts* with `!`;
  - an `allowRead` still wins over a `denyRead` or a `Read(…)` rule for the leaf's commands;
  - the overlap check is broad: `~/a/*.txt` with `~/a/*.key` refuses;
  - a `sandbox.filesystem` / `sandbox.credentials` key that a newer Claude Code adds stops publish
    until the driver learns it;
  - `Edit(docs/*..md)` in the tracked `allow` is refused though it stays inside;
  - the claude builder still has the `Edit(~/**)` gap in its `--allowedTools` (follow-up);
  - on native Windows doctor's `publisher sandbox` row reads `OK` while the `bwrap` / `socat` rows
    fail;
  - an `additionalDirectories` entry that names one bundle passes doctor and is refused at publish,
    with a line that doesn't name that setting;
  - `permissions.ask` in the tracked settings is not screened for `!`.

## Owed at this sign-off

1. With a logged-in CLI, from `template/`:
   `PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest tests.test_publisher_leaf_sandbox.RealClaudePublisher`
   It makes two model sessions, the probe and its control. A skip is no evidence.
2. One interactive publish on this instance with the patched harness (its publisher is headless
   today): login works, both texts written, a large saved output opens in the Read tool,
   `/handoff` passes, `gh pr ready` is still blocked.

Shown nowhere: macOS, a cloud login route, a secret the shell profile exports again, and that Claude
Code matches the read denies as its page says. I found nothing on that page about `..` in a rule, so
the refusal there is the fail-closed reading.

## Results

- `engine/scripts/run-verify.sh` on the patch without `tests/test_leaf_workspace_admission.py`:
  green leg 292 run, 0 failed, 4 skipped. Red leg: 582 failures, all in the new test file, no error,
  no failed import. **C4 PASS.** On the whole patch the green leg is red for the keyring cell alone,
  so the red leg does not run.
- Without the fix 114 of the 119 cells in the new test file are red. The others are four that hold
  what must not change (`test_the_clis_own_process_keeps_every_key`,
  `test_a_check_leafs_policy_is_still_written_without_them`,
  `test_an_old_git_is_the_first_reason`, `test_a_stub_publisher_runs_and_writes_no_policy`) and the
  skipped live one.
- `engine/scripts/run-suite.sh`, on a clean clone of the base plus this patch: exits 1.
  - driver suite: 4902 run, 2 not passing, both named in the brief: the keyring cell and
    `test_real_installed_copy_nests` (hidden `bwrap`);
  - root suite: 62 run, 1 failed, `test_render_then_slice`, which runs a rendered instance's own
    suite. Those two fail in it, and `test_no_pdca_toml_is_clean_error_not_traceback`. I put that
    third one down to my sandbox: the render test passes no `TMPDIR` on
    (`tests/test_render_and_run.py:79` in the repo root) and `/tmp` isn't writable here, so Python
    takes the instance root as its temp directory, and there is a `pdca.toml` in it.
- `run-docs-check.sh`, `docs_links.py`, `adr_index.py`, the `.github/docs-check` tests,
  `test_docs_permission_mode.py` and C5 (`run-prod-path.py`): clean. gitleaks finds nothing, in the
  added lines or in the changed files; I ran it by itself, not through pre-commit. The repo
  configures no code formatter.

### This round's rule, broken on its own

On the base nearly every cell is red for one reason, no `--settings` file. So I broke the rule in a
copy, one way at a time. Each goes red, none through an error:

| Broken | Cells that went red |
|---|---|
| iteration 7's rule | `:1140`, all 12 rows |
| only `..` is no name | `:1140`, the four rows for `.` and `./.` |
| only `.` is no name | `:1140`, the eight rows with `..` |
| every name that opens with a dot is none | `:1150`, the two `.results` rows |
| no name matches at any depth; or only a bare one does | `:1116`, `:1150` |

Breaks of the earlier rounds' rules are in their own build notes (`iteration-v1/` to
`iteration-v7/`); I did not repeat those.

## Refuting my own test

- **(a) Genuine red?** Yes. With the production change reverted, 582 assertions fail and nothing
  fails to import. With only this round's condition taken out, the new cell fails in all 12 rows.
- **(b) Production path?** Yes for the harness's half. The cells load a real `pdca.toml` and call
  `leaves.run_publish`, which starts a real process, or would have. That process is a script named
  `claude`, so no offline cell says anything about enforcement.
- **(c) Fixture includes the fault?** Yes. The six rules stand in real settings files of both kinds,
  and the nested bundle roots are on disk. The vendor ignoring the policy is only in the live class.

## Ruled out

- **Normalising the path first** (`os.path.normpath`) instead of the condition: it would also fold a
  `..` after a link, where `_as_applied` (`publisher_confine.py:955`) has to follow the link.
- **Refusing a bare `WebFetch`**: you ruled it out.

## Every change

New in this iteration: the table above. The whole patch, by file (where each change starts):

- `src/pdca_harness/publisher_confine.py`: `:2-40`, `:78`, `:120-156` (base `:101-131`), and the
  policy from `:581` to the end (base: after `:554`).
- `src/pdca_harness/leaf_confine.py`: `:33-54` (imports), `:283`, `:555`, `:647`, `:690-715`, `:759`
  (`_edit_rules` moved from base `leaves.py:4011`, `_settings_object` split out of base
  `leaves.py:4199`), `:856` to `_file_read_rules`, `:1208-1219`, `:1276`, `:1321-1341`, `:1376`
  (constants, base `leaves.py:3782-3797`), `:1665-1710` (base `leaves.py:3846`; `_seed_undoing_argv`
  split out of base `leaves.py:3862`), `:1837`, `:1891`.
- `src/pdca_harness/leaves.py`: `:111-150`, `:3786`, `:3834-3852`, `:3958`, `:4144-4149`,
  `run_publish` `:8307-8411`.
- `src/pdca_harness/config.py:295`, `:774`, `:969`; `src/pdca_harness/doctor.py:14`, `:468`, `:477`,
  `:499`, `:1255`; `src/pdca_harness/checkout_baseline.py:4` (docstring).
- `pdca.toml.jinja:808`; `README.md.jinja:33`; `PCDA/quality-cycle/03-cycle-automation.md:168`.
- `tests/test_builder_sandbox_claude.py:1738`; `tests/test_leaf_workspace_admission.py:90`,
  `:212-312`, `:1002`, `:1063`, `:1784-1893`, `:2628-2742`; `tests/test_publish_slice.py:1072-1083`;
  the new test file.
- `README.md:203`; `docs/00-introduction.md:86`; `docs/01-render-and-integrate.md:251`, `:592`;
  `docs/03-plan.md:509`, `:587`, `:756`, `:818`, `:869`; `docs/04-do.md:1340`;
  `docs/05-check.md:1773`; `docs/08-command-reference.md:46`, `:484`, `:492`;
  `docs/09-configuration-reference.md:171`; `docs/10-upgrading-an-instance.md:184`;
  `docs/11-troubleshooting.md:465`; `docs/README.md:139`; `docs/design/adr/0020-bug-track.md:38`;
  `docs/design/adr/0021-bug-track-runner.md:29`, `:192`; `docs/design/architecture/`: `03`:51,
  `04`:41, `06`:69 and :76, `08`:236 and :252, `09`:75 and :140, `10`:50;
  `docs/design/proposals/draft/0008-per-role-os-users.md:358`;
  `docs/publishing/tools/test_docs_permission_mode.py:116`, `:126`, `:238`.

## Left behind

In the worktree's ignored `.cache/issue_1334_r8/`: scripts, logs, the vendor's pages, a clone and a
copy of `template/`. The driver's `git clean -ffdx` of the lane removes them. The patch was built with
an index and an object store of my own there, so the repository's are untouched.

The STOP guard hook blocked one call of mine: a shell heredoc writing this file, because its text
names a `gh pr` command. I wrote the file with the Write tool instead.

Nothing was committed to the target, pushed or opened, and no `gh` command was run.
