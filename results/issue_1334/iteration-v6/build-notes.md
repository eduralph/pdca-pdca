# Build notes: issue_1334, iteration 6

For the human at sign-off; the reviewer does not get this file. Paths are under `template/`
unless they start with `docs/` or `README.md`. "base" is `0c5b5d8`; other line numbers are in the
patched tree. This is iteration 5's patch with your four points fixed on top. Nothing else changed.

## Read this first

- **Point 1 rested on something that turns out to be documented.** You had me refuse `Read(!…)`
  denies because it was not known whether Claude Code applies them across sources. Its docs say it
  does not: an exception in project settings or `--disallowedTools` "doesn't cancel" a deny from
  another settings file, and can't reach a rule that starts with `//`, as the harness's own all do
  (code.claude.com/docs/en/permissions, "Special characters and `!` negation", read 2027-01-01).
  I built the refusal as you asked: docs are not a test, and the brief fails closed. The cost is
  that an instance with a harmless `Read(!sample.env)` in its tracked `deny` can't publish until it
  is moved. docs 03 and the code comment say what the vendor's docs say. If that is enough for you,
  the refusal can go: `_exception_rule` and its two callers, about 25 lines, with their cells.
- **No logged-in Claude Code has ever run under this policy**, and `RealClaudePublisher` has never
  run. Every offline cell shows what the harness hands over, not what Claude Code then enforces.
- **C4 on the whole patch is red in my sandbox**, for the one cell the brief names
  (`test_publisher_gh_finds_no_login_in_the_os_keyring_either`, sockets blocked). For the new test
  file alone, with the whole production change, the same script gives C4 PASS. The gate host has to
  give the real verdict.

## The four points

| # | What changed | Where | Cells in `tests/test_publisher_leaf_sandbox.py` |
|---|---|---|---|
| 1 | A deny rule whose path starts with `!` refuses the publisher, from `permissions.deny` in the tracked settings and from `--disallowedTools` / `--disallowed-tools`. The line names the rule. Doctor says it too | `src/pdca_harness/leaf_confine.py:1402`, `:1765`, `:1806`; `src/pdca_harness/publisher_confine.py:750`; `docs/03-plan.md:666`, `docs/10-upgrading-an-instance.md:200`, `docs/11-troubleshooting.md:468` | argv `:1013`; tracked `:1529`; doctor `:1721`, `:1725`; still starts `:1025`, `:1537` |
| 2 | A `HEAD` that is a link is no longer followed, as you tried it | `leaf_confine.py:904` | `NESTED` row `:742`, in `:769` |
| 3 | No code change: both halves of `_leads_inside` now have a rule that needs them | `leaf_confine.py:1745` | `:253`, `:254` (my link is named `deep`, not `l`) |
| 4 | docs 03 says the shared folder is denied if it is there at launch, and what can be read if it is made later | `docs/03-plan.md:617` | none |

Point 1 covers every way I know to write such a rule: any letter case, a blank before or after the
bracket, `./!x`, and a tool named by a pattern (`*(!x)`), which a deny may have. `Bash(! …)` and
`PowerShell(! …)` are left alone, since there the `!` belongs to a command.

## Please decide or look at

- **`Read(./!x)` in your own settings is carried over as written.** `Read(!x)` there is left out,
  with a line on stderr (iteration 4). I don't know whether Claude Code reads `./!x` as an exception.
  If it does, it could take a path out of your other relative denies, but by the docs never out of
  the harness's own. It is outside the four points, so I left it.
- **`permissions.ask` in the tracked settings is not screened for `!`.** The docs describe exceptions
  within one list, and the policy has no `ask` rules.
- **From earlier rounds, unchanged:**
  - an `allowRead` still wins over a `denyRead` or a `Read(…)` rule for the leaf's commands;
  - the overlap check is broad: `~/a/*.txt` with `~/a/*.key` refuses;
  - a `sandbox.filesystem` / `sandbox.credentials` key that a newer Claude Code adds stops publish
    until the driver learns it;
  - `Edit(docs/*..md)` in the tracked `allow` is refused though it stays inside;
  - the claude builder still has the `Edit(~/**)` gap in its `--allowedTools` (follow-up);
  - on native Windows doctor's `publisher sandbox` row reads `OK` while the `bwrap` / `socat` rows
    fail;
  - an `additionalDirectories` entry that names one bundle passes doctor and is refused at publish,
    with a line that doesn't name that setting (iteration 5's code review: no action needed).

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

- `engine/scripts/run-verify.sh`, new test file with the production change: 116 run, 0 failed, 1
  skipped (the live class). With the change reverted: 548 failures, no error, no failed import.
  **C4 PASS.** On the whole patch the green leg is red for the keyring cell alone, so the red leg
  does not run.
- Without the fix 111 of the 116 cells are red. The others are four that hold what must not change
  (`test_the_clis_own_process_keeps_every_key`,
  `test_a_check_leafs_policy_is_still_written_without_them`,
  `test_an_old_git_is_the_first_reason`, `test_a_stub_publisher_runs_and_writes_no_policy`) and the
  skipped live one.
- This round's test file on **iteration 5's** code: 36 failures, all in the cells for points 1 and 2.
- `engine/scripts/run-suite.sh`, on a clean clone of the base plus the patch: exits 1. I changed one
  docstring and one docs 10 line after it started; C4 and the docs checks ran on the final text.
  - driver suite: 4898 run, 2 not passing, both named in the brief: the keyring cell and
    `test_real_installed_copy_nests`;
  - root suite: 62 run, 1 failed, `test_render_then_slice`, which runs a rendered instance's own
    suite. Those two fail in it, and `test_no_pdca_toml_is_clean_error_not_traceback`. That third one
    is my sandbox too: the test drops `TMPDIR` and `/tmp` is not writable here, so the temporary
    directory lands inside the instance. An instance rendered from the untouched base fails the same
    way, and passes with `TMPDIR` set.
- `run-docs-check.sh`, `docs_links.py`, `adr_index.py`, the `.github/docs-check` tests,
  `test_docs_permission_mode.py` and C5 (`run-prod-path.py`): clean. gitleaks finds nothing in the
  added lines; I ran it by itself, not through pre-commit. The repo configures no code formatter.

### Each rule broken on its own

On the base nearly every cell is red for one reason, no `--settings` file. So I broke this round's
rules one at a time in a copy and ran the new test file. All 16 go red, none through an error.

| Broken | Times | Cells that went red |
|---|---|---|
| 1: a source not screened, one of the two option names, only the first rule, the list not split | 6 | `:1013`, `:1529`, doctor |
| 1: only named tools; `./`, a blank before or after the bracket not seen through | 4 | `:1013`, `:1529` |
| 1: too broad: `Bash` or `PowerShell` rules, a `!` anywhere in the path | 3 | `:1025`, `:1537` |
| 2: the link followed again | 1 | `:769` |
| 3: either half of `_leads_inside` taken out | 2 | `:989`, `:1515` |

A seventeenth, minding letter case, broke nothing: the pattern takes any tool name, so the flag did
nothing. I removed the flag. Breaks of the earlier rounds' rules are in their own build notes
(`iteration-v1/` to `iteration-v5/`); I did not repeat those.

## Refuting my own test

- **(a) Genuine red?** Yes. With the production change reverted, 548 assertions fail and nothing
  fails to import. On iteration 5's code the cells for points 1 and 2 are red. Point 3's code was
  already right, so its two rules are red only when a half is taken out.
- **(b) Production path?** Yes for the harness's half. The cells load a real `pdca.toml` and call
  `leaves.run_publish`, which starts a real process, or would have. That process is a script named
  `claude`, so no offline cell says anything about enforcement.
- **(c) Fixture includes the fault?** Yes. The `HEAD` cell uses a real repository with
  `git worktree add`, puts the linked `HEAD` in place and asks git itself which directory it uses.
  The others hold the rule itself, with real links on disk. The vendor ignoring the policy is only in
  the live class.

## Ruled out

- **Writing down the vendor's statement instead of refusing.** About 25 lines of code less, but you
  asked for the refusal; it is yours to withdraw.
- **A list of the tools whose rules hold a path.** A deny may name its tool by a pattern, so `*(!x)`
  would pass it.
- **Screening the builder's `--disallowedTools` too.** The function is shared, but you said for the
  publisher only.

## Every change

New in this iteration: the table above, and the docstrings beside that code. The whole patch, by file
(where each change starts):

- `src/pdca_harness/publisher_confine.py`: `:2-40`, `:78`, `:120-156` (base `:101-131`), and the
  policy from `:581` to the end (base: after `:554`).
- `src/pdca_harness/leaf_confine.py`: `:33-54` (imports), `:283`, `:555`, `:647`, `:690-715`, `:759`
  (`_edit_rules` moved from base `leaves.py:4011`, `_settings_object` split out of base
  `leaves.py:4199`), `:856` to `_file_read_rules`, `:1206-1217`, `:1274`, `:1319-1339`, `:1374`
  (constants, base `leaves.py:3782-3797`), `:1661-1706` (base `leaves.py:3846`; `_seed_undoing_argv`
  split out of base `leaves.py:3862`), `:1833`, `:1887`.
- `src/pdca_harness/leaves.py`: `:111-150`, `:3786`, `:3834-3852`, `:3958`, `:4144-4149`,
  `run_publish` `:8307-8411`.
- `src/pdca_harness/config.py:295`, `:774`, `:969`; `src/pdca_harness/doctor.py:14`, `:468`, `:477`,
  `:499`, `:1255`; `src/pdca_harness/checkout_baseline.py:4` (docstring).
- `pdca.toml.jinja:808`; `README.md.jinja:33`; `PCDA/quality-cycle/03-cycle-automation.md:168`.
- `tests/test_leaf_workspace_admission.py:90`, `:212-312`, `:1002`, `:1063`, `:1784-1893`,
  `:2628-2742`; `tests/test_publish_slice.py:1072-1083`; the new test file.
- `README.md:203`; `docs/00-introduction.md:86`; `docs/01-render-and-integrate.md:251`, `:592`;
  `docs/03-plan.md:509`, `:587`, `:753`, `:815`, `:866`; `docs/04-do.md:1340`;
  `docs/05-check.md:1773`; `docs/08-command-reference.md:46`, `:484`, `:492`;
  `docs/09-configuration-reference.md:171`; `docs/10-upgrading-an-instance.md:184`;
  `docs/11-troubleshooting.md:465`; `docs/README.md:139`; `docs/design/adr/0020-bug-track.md:38`;
  `docs/design/adr/0021-bug-track-runner.md:29`, `:192`; `docs/design/architecture/`: `03`:51,
  `04`:41, `06`:69 and :76, `08`:236 and :252, `09`:75 and :140, `10`:50;
  `docs/design/proposals/draft/0008-per-role-os-users.md:358`;
  `docs/publishing/tools/test_docs_permission_mode.py:116`, `:126`, `:238`.

## Left behind

- In the worktree's ignored `.cache/issue_1334_r6/`: scripts, logs, a clone, two copies of
  `template/`, two rendered-instance directories. The driver's `git clean -ffdx` of the lane removes
  them.
- Some unreferenced objects in the repository's shared `.git/objects`, from building the patch with an
  index of my own. The real index is untouched.

Nothing was committed to the target, pushed or opened, and no `gh` command was run. The STOP hook
blocked one command of mine, because the text of these notes in it names a `gh pr` call.
