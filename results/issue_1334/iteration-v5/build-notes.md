# Build notes: issue_1334, iteration 5

For the human at sign-off; the reviewer does not get this file. Paths are under `template/`
unless they start with `docs/` or `README.md`. "base" is `0c5b5d8`; other line numbers are in the
patched tree. This is iteration 4's patch with your five points fixed on top, and nothing else
reopened.

## Read this first

- **No logged-in Claude Code has ever run under this policy**, and the live class
  (`RealClaudePublisher`) has never run. Every offline cell shows what the harness hands over, not
  what Claude Code then enforces.
- **C4 on the whole patch is red in my sandbox**, for the one cell the brief names
  (`test_publisher_gh_finds_no_login_in_the_os_keyring_either`, sockets blocked). For the new test
  file alone the same script gives C4 PASS. The gate host has to give the real verdict.
- **The list of known keys comes from the installed CLI, 2.1.358.** I ran its own settings check
  logged out, with an empty home and no model call. `filesystem.deny` is in neither the vendor's
  public docs nor its schema, so the docs could not have given that list.

## The five points

| # | What changed | Where | Cells in `tests/test_publisher_leaf_sandbox.py` |
|---|---|---|---|
| 1 | `sandbox.filesystem.deny` is carried as `ask` is, without `"access": "write"`. A non-empty key the driver doesn't know under `sandbox.filesystem` or `sandbox.credentials` refuses the leaf and names file and key. Known keys that deny no reading still start | `src/pdca_harness/leaf_confine.py:927`, `:940`, `:991`, `:1122` | `:490`, `:518`, `:1184`, `:1200`, `:1248` |
| 2 | An `allowRead` that overlaps a `credentials.files`, `ask` or `deny` path refuses the leaf and names both entries, within one file or across the two | `leaf_confine.py:1046`, `:1068` | `:1130`, `:1149`; still starts: `:1100`, `:1166` |
| 3 | The git directory is looked for by git's own rules, so an incomplete nested `.git` no longer hides the one git uses | `leaf_confine.py:867-911`; `src/pdca_harness/publisher_confine.py:854` | `:750`, `:766`, `:776`; local settings `:552` |
| 4 | Cells for the two untested guards; `--allowedTools "Edit (~/bin/**)"` is refused | `leaf_confine.py:1400` | escape `:1071`; bundle root and bundle `:788`; blank `:970` |
| 5 | docs 03 and the `_own_settings` docstring say all this | `docs/03-plan.md:619-648`, `:650-656`, `:684-694`, `:699-702`; `leaf_confine.py:1083` | none |

Also `docs/10-upgrading-an-instance.md:205` and `docs/11-troubleshooting.md:470`. The Check leaves'
policy is unchanged; `:1286` holds that.

## Please decide or look at

- **An `allowRead` still wins over a `denyRead` or a `Read(…)` rule**, for the leaf's commands, as in
  your own sessions. You named the other three keys, so I left this alone. docs 03 says so.
- **The overlap check is broad on purpose.** It ignores letter case and compares a pattern by the
  part before its first wildcard, so a harmless pair such as `~/a/*.txt` and `~/a/*.key` refuses too.
- **Some things Claude Code's own check accepts are refused here**, with a line naming the file:
  `{"path": ["~/x"]}` in `deny` or `ask`, a bare string for `ask`, and a `credentials.preset` other
  than `standard` or `none`.
- **A key that a newer Claude Code adds stops publish** once you use it, until the driver learns it.
  That is what you asked for; it is a list to keep up.
- **A new refusal:** git uses a bare repository that itself holds the instance or the bundles.
  Denying that one would take the two texts too.
- **A `.git` directory that git goes past is denied as well**, and its `settings.local.json` is read,
  since another program may stop at the nearest one.
- **From earlier rounds, unchanged:** `Edit(docs/*..md)` in the tracked `allow` is refused though it
  stays inside; the claude builder still has the `Edit(~/**)` gap in its `--allowedTools`
  (follow-up); on native Windows doctor's `publisher sandbox` row reads `OK` while the `bwrap` /
  `socat` rows fail; path rules in an agent's `tools:` are not looked at;
  `blockReadsOutsideWorkingDirectories` may keep the leaf from a Python under your home.

## Owed at this sign-off

1. With a logged-in CLI, from `template/`:
   `PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest tests.test_publisher_leaf_sandbox.RealClaudePublisher`
   It makes two model sessions, the probe and its control. A skip is no evidence.
2. One interactive publish on this instance with the patched harness (its publisher is headless
   today): login works, both texts written, a large saved output opens in the Read tool,
   `/handoff` passes, `gh pr ready` is still blocked.

Shown nowhere: macOS, a cloud login route, a secret the shell profile exports again, and that Claude
Code honours the deny on the main repository's `.git`.

## Results

- `engine/scripts/run-verify.sh`, new test file with the production change: 112 run, 0 failed, 1
  skipped (the live class). With the change reverted: 507 failures, no error, no failed import.
  **C4 PASS.** On the whole patch the green leg is red for the keyring cell alone, so the red leg
  does not run.
- Without the fix 107 of the 112 cells are red. The others are four that hold what must not change
  (`test_the_clis_own_process_keeps_every_key`,
  `test_a_check_leafs_policy_is_still_written_without_them`,
  `test_an_old_git_is_the_first_reason`, `test_a_stub_publisher_runs_and_writes_no_policy`) and the
  skipped live one.
- `engine/scripts/run-suite.sh`, on a clean clone of the base plus the patch: exits 1.
  - driver suite: 4894 run, 2 not passing, both named in the brief: the keyring cell and
    `test_real_installed_copy_nests`;
  - root suite: 62 run, 1 failed, `test_render_then_slice`, which runs a rendered instance's own
    suite. Those two fail in it, and `test_no_pdca_toml_is_clean_error_not_traceback`. Iteration 2
    saw the same three on the untouched base; I did not repeat that.
- `run-docs-check.sh`, `docs_links.py`, `adr_index.py`, their tests, `test_docs_permission_mode.py`
  and C5 (`run-prod-path.py`): clean. gitleaks finds nothing in the added lines; I ran it by itself,
  not through pre-commit. The repo configures no code formatter.
- The installed CLI, logged out, accepts a policy file the driver wrote with every kind of entry
  carried over. The same file with one bad key is rejected. This shows the form is valid, no more.
- The `.git` shapes in the cells were compared with what `git rev-parse --git-common-dir` (git 2.53)
  says for each.

### Each rule broken on its own

On the base nearly every cell is red for one reason, no `--settings` file. So I broke this round's
rules one at a time in a copy, 47 times, and ran the new test file. My first pass left 5 breaks
green. I added cells for those, and in the final state all 47 go red, none through an error.

| Broken | Times | Cells that went red |
|---|---|---|
| 3: where the search stops; what `HEAD`, `objects`, `refs` and the common dir must be; bare ones; those passed over | 11 | `:750`, `:766`, `:776` |
| 3, 4: not searched from the bundle root, from the bundle, or from either | 3 | `:788` |
| 3: local settings looked for at the nearest `.git` only | 1 | `:552` |
| 1: `deny` or `ask` dropped; write-only carried | 3 | `:490` and others |
| 1: entry types or `preset` values not checked, or `preset` not known | 3 | `:1248`, `:518` |
| 1: an unknown key let through, or checked in one object only | 2 | `:1184` |
| 1: an empty unknown key refused; each of the nine known keys forgotten | 10 | `:518` |
| 2: overlap let through; one file or one direction only; one of the three keys left out; pattern, spelling or `..` not handled; `denyRead` counted too | 12 | `:1130`, `:1149`, `:1166`, `:1100` |
| 4: blank before the bracket | 1 | `:970` |
| 4: backslash escape in `_covers` | 1 | `:1071` |

The cells the brief marks as new against v2 ((c) three times, (k)) and those it adds to (h) and (i)
are still in the file: green with the patch, red on the base. Their own table of breaks is in
`iteration-v1/build-notes.md`; I did not repeat those.

I took out half of one earlier cell, `:1110`: its setup, an `allowRead` under a `credentials.files`
path, now refuses the leaf before it gets that far. `:1130` and `:1149` cover that refusal.

## Refuting my own test

- **(a) Genuine red?** Yes. With the production change reverted, 507 assertions fail and nothing
  fails to import. The table shows it for each new rule.
- **(b) Production path?** Yes for the harness's half. The cells load a real `pdca.toml` and call
  `leaves.run_publish`, which starts a real process, or would have. That process is a script named
  `claude`, so no offline cell says anything about enforcement.
- **(c) Fixture includes the fault?** Yes. The worktree cells use a real repository and
  `git worktree add`, with the incomplete `.git` in place; the others hold the operator's file with
  the entry itself. The vendor ignoring the policy is only in the live class.

## Ruled out

- **Carrying on past an unknown key with a warning.** That is the silent drop again, one line louder.
- **Dropping the overlapping `allowRead`** instead of refusing. You asked for a refusal, and it would
  change what you set without your say.
- **Asking git for its directory** (`git rev-parse`). It refuses a repository of "dubious ownership"
  and follows a `GIT_DIR` in the flow's environment. Git's rules take 45 lines here
  (`leaf_confine.py:867-911`).
- **Denying every `.git` up to `/`.** It would read an outer repository's local settings, and refuse a
  complete repository that sits inside a worktree of a bare one.

## Every change

New in this iteration: the table above. The whole patch, by file (where each change starts):

- `src/pdca_harness/publisher_confine.py`: `:2-40`, `:78`, `:120-156` (base `:101-131`), and the
  policy from `:581` to the end (base: after `:554`).
- `src/pdca_harness/leaf_confine.py`: `:33-54` (imports), `:283`, `:555`, `:647`, `:690-715`, `:759`
  (`_edit_rules` moved from base `leaves.py:4011`, `_settings_object` split out of base
  `leaves.py:4199`), `:856` to `_file_read_rules`, `:1205-1216`, `:1273`, `:1318-1338`, `:1373`
  (constants, base `leaves.py:3782-3797`), `:1652-1697` (base `leaves.py:3846`; `_seed_undoing_argv`
  split out of base `leaves.py:3862`), `:1810`, `:1864`.
- `src/pdca_harness/leaves.py`: `:111-150`, `:3786`, `:3834-3852`, `:3958`, `:4144-4149`,
  `run_publish` `:8307-8411`.
- `src/pdca_harness/config.py:295`, `:774`, `:969`; `src/pdca_harness/doctor.py:14`, `:468`, `:477`,
  `:499`, `:1255`; `src/pdca_harness/checkout_baseline.py:4` (docstring).
- `pdca.toml.jinja:808`; `README.md.jinja:33`; `PCDA/quality-cycle/03-cycle-automation.md:168`.
- `tests/test_leaf_workspace_admission.py:90`, `:212-312`, `:1002`, `:1063`, `:1784-1893`,
  `:2628-2742`; `tests/test_publish_slice.py:1072-1083`; the new test file.
- `README.md:203`; `docs/00-introduction.md:86`; `docs/01-render-and-integrate.md:251`, `:592`;
  `docs/03-plan.md:509`, `:587`, `:747`, `:809`, `:860`; `docs/04-do.md:1340`;
  `docs/05-check.md:1773`; `docs/08-command-reference.md:46`, `:484`, `:492`;
  `docs/09-configuration-reference.md:171`; `docs/10-upgrading-an-instance.md:184`;
  `docs/11-troubleshooting.md:465`; `docs/README.md:139`; `docs/design/adr/0020-bug-track.md:38`;
  `docs/design/adr/0021-bug-track-runner.md:29`, `:192`; `docs/design/architecture/`: `03`:51,
  `04`:41, `06`:69 and :76, `08`:236 and :252, `09`:75 and :140, `10`:50;
  `docs/design/proposals/draft/0008-per-role-os-users.md:358`;
  `docs/publishing/tools/test_docs_permission_mode.py:116`, `:126`, `:238`.

## Left behind

- **Outside my roots: `/tmp/claude-1000/issue_1334_it5/`.** My role allows working files only in the
  worktree, and I used this scratch directory for the first part of the work before I noticed. It
  holds scripts, logs, the fetched vendor docs, git experiments, a mutated copy of `template/` and the
  empty home for the CLI check. I did not delete it; it is safe to remove.
- **In the worktree's ignored `.cache/`: `issue_1334_*`** (scripts, logs, a clone, two mutated
  copies). The driver's `git clean -ffdx` of the lane removes them. `.cache/mermaid-11.4.1.min.js`
  was there before.
- Some unreferenced objects in the repository's shared `.git/objects`, from building the patch with an
  index of my own. The real index is untouched.

Nothing was committed, pushed or opened, and no `gh` command was run.
