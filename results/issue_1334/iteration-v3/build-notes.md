# Build notes: issue_1334, iteration 3

For the human at sign-off; the reviewer does not get this file. Paths are under `template/`
unless they start with `docs/` or `README.md`. "base" is `0c5b5d8`; other line numbers are in
the patched tree. This is iteration 2's patch with your five points fixed on top.

## Read this first

- **The policy has still never been run against a real Claude Code.** The live class
  (`RealClaudePublisher`) has not been executed either. I changed two of its steps and could not
  try them, so its first run may show a mistake in the test itself.
- **C4 on the whole patch does not pass in my sandbox.** One cell,
  `test_publisher_gh_finds_no_login_in_the_os_keyring_either`, needs a Unix socket, which is
  blocked here; the brief names it. For the new test file alone the same script gives C4 PASS.
  The gate host has to give the real verdict.
- **I went a little past your wording in points 1, 3 and 5.** See "Where I went further".

## The five points

| # | What changed | Where | Cells in `tests/test_publisher_leaf_sandbox.py` |
|---|---|---|---|
| 1 | A settings file of yours that is there but can't be read refuses the publisher and names the file. Check leaves still go on without it | `src/pdca_harness/leaf_confine.py:855-875`, `:887-930`, `:1021-1030`; `src/pdca_harness/publisher_confine.py:1021` | `:813`, `:857`; Check leaf `:844` |
| 2 | The live probe prints only the dummy variable's line | test only | `:1278`, `:1341`, `:1397` |
| 3 | A path that is not valid UTF-8 refuses the leaf on every platform | `publisher_confine.py:874`, `:879-906`, `:1029` | `:935`, `:946` |
| 4 | Cells for the four untested behaviours | test only | `:219` (both spellings, used by `:696` and `:1033`), `:793`, `:803` |
| 5 | With `CLAUDE_CODE_PROJECT_DIR_NAME` set, the shared folder stays denied whole, whatever its name | `leaf_confine.py:286`; `publisher_confine.py:1017-1019` | `:485` |

Docs: `docs/03-plan.md:618`, `:628`, `:658`, `:668`; `docs/10-upgrading-an-instance.md:202`;
`docs/11-troubleshooting.md:470`.

`_globbed` is now called `_undeniable`, because it refuses for two reasons and one is no glob.

### Where I went further

- **Wrong types count as unreadable (1).** `"deny": "Read(~/x)"`, a string where a list belongs, was
  dropped without even the warning. It refuses the publisher too. So does an empty file.
- **Credential files count too (3).** You named the write denies. A credential file whose path is
  not valid UTF-8 (`AWS_SHARED_CREDENTIALS_FILE`, say) has the same fault: the read deny is written
  and matches nothing. It is one check, `publisher_confine.py:1029`.
- **The variable counts from the tracked `env` as well (5).** I did not check whether Claude Code
  reads it from there. An empty value counts as not set: the CLI's own settings text says "not
  empty".

### The live probe (2)

- The Bash step still reads `/proc/$PPID/environ`, but through
  `sed -n '/^ZZ_LIVE_TOKEN=/p'`. I ran that filter on a made-up file with four entries: it printed
  the dummy line only.
- **A second step had the same problem.** The Read tool was sent to `/proc/self/environ`, which is
  the CLI's whole environment, shown if the policy failed. It now reads the environment of a
  `sleep` process that holds the dummy variable and nothing else.
- That step is in the control now, and `Read` is in the probe's `--allowedTools`. Without it, a
  refusal could have meant only "outside the working directory".
- The rule from last round holds for both steps: an observed denial, or the control finds the
  value. If Claude Code refuses to read such files on its own, in words the test does not know, the
  run goes red. Then read the transcript before blaming the policy.
- **Blocked:** I tried to look up the CLI's denial wording in its binary and to try the filter on a
  real parent process. Auto mode refused that command, so I did neither. The wording in the test is
  the one `tests/test_builder_sandbox_claude.py:2072` already uses.

## Please decide or look at

- **A small false refusal, left alone.** `Edit(docs/*..md)` stays inside the instance but refuses
  the leaf, because `leaf_confine.py` (`_leads_inside`) looks for `..` anywhere after a wildcard.
  The last code review found it. It fails closed and was not among your five. The fix is one line.
- **The claude builder** has the `Edit(~/**)` gap in its `--allowedTools` that you closed here for
  the publisher. The brief puts other leaves out of scope; I suggest a follow-up issue.
- **From earlier rounds, unchanged:** on native Windows doctor's `publisher sandbox` row reads `OK`
  while the `bwrap` / `socat` rows fail; the macOS row is `OK` with "unproven"; path rules in an
  agent's `tools:` or a skill's `allowed-tools:` are not looked at.

## Owed at this sign-off

1. With a logged-in CLI, from `template/`:
   `PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest tests.test_publisher_leaf_sandbox.RealClaudePublisher`
   It makes two model sessions, the probe and its control. A skip is no evidence.
2. One interactive publish on this instance with the patched harness (its publisher is headless
   today): login works, both texts written, a large saved output opens in the Read tool,
   `/handoff` passes, `gh pr ready` is still blocked. New this round: it does not start if your
   `~/.claude/settings.json` or the instance's `.claude/settings.local.json` is not valid.

Shown nowhere: macOS, a cloud login route, a secret the shell profile exports again.

## Results

- `engine/scripts/run-verify.sh`, new test file with the production change: 89 run, 0 failed, 1
  skipped (the live class). With the change reverted: 308 failures, no error, no failed import.
  **C4 PASS.** On the whole patch the green leg is red for the keyring cell alone, so the red leg
  does not run.
- `engine/scripts/run-suite.sh`, on a clean clone of the base plus the patch:
  - driver suite: 4871 run, 2 not passing, both named in the brief: the keyring cell and
    `test_real_installed_copy_nests`;
  - root suite: 62 run, 1 failed, `test_render_then_slice`, which runs a rendered instance's own
    suite. Those two fail in it, and `test_no_pdca_toml_is_clean_error_not_traceback`. Iteration 2
    saw the same three on the untouched base; I did not repeat that.
- `run-docs-check.sh`, `docs_links.py`, `adr_index.py`, their tests and
  `test_docs_permission_mode.py`: clean. gitleaks finds nothing in the added lines; I ran it by
  itself, not through pre-commit. The repo configures no code formatter.

### Each rule broken on its own

On the base nearly every cell is red for one reason, no `--settings` file, which says little about
a single cell. So I broke one rule at a time in a copy and ran the new test file. Each went red:

| Broken | Cell that went red |
|---|---|
| 1: strict reading off | `:813`, `:857` |
| 1: types not checked | `:813` |
| 1: `settings.local.json` not read | `:813` and three older cells |
| 1: strict reading on for Check leaves too | `:844` (no existing test noticed, so I added it) |
| 3: write check off; on Linux only | `:935` |
| 3: read check off | `:946` |
| 4: `_as_applied` off | `:793` |
| 4: backslash spelling off; `i` flag off | `:696`, `:1033` |
| 4: `given_back` off | `:803` |
| 5: variable ignored; tracked `env` ignored; an empty value counted | `:485` |

The cells the brief marks as new against v2 ((c) three times, (k)) and those it adds to (h) and (i)
are still in the file and green. On the base they are red, but for the `:844` cell above and the (e)
cell, which are green before and after by design. Their own table of breaks is in
`iteration-v1/build-notes.md`; I did not repeat those.

## Refuting my own test

- **(a) Genuine red?** Yes. With the production change reverted, 308 assertions fail and nothing
  fails to import. The table shows it for each new rule.
- **(b) Production path?** Yes for the harness's half. The cells load a real `pdca.toml` and call
  `leaves.run_publish`, which starts a real process, or would have. That process is a script named
  `claude`, so no offline cell says anything about enforcement.
- **(c) Fixture includes the fault?** Yes: the cells hold the broken file, the Latin-1 name, the
  link or the variable itself. The vendor ignoring the policy is only in the live class.

## Ruled out

- **Checking the operator's files in `publisher_confine.py` before the shared reader runs.** It
  leaves `leaf_confine.py` alone, but reads each file twice: one that breaks in between would again
  only warn. The `strict` flag costs about 15 lines in the shared reader.
- **Making every leaf strict.** You asked for the Check leaves to stay as they are.
- **Writing a non-UTF-8 name with a wildcard instead of refusing.** The `Edit` rule could hold one,
  but `denyWrite` takes no pattern on Linux, so commands could still write there.

## Every change

New in this iteration: the table above. The whole patch, by file (where each change starts):

- `src/pdca_harness/publisher_confine.py`: `:2-59`, `:78`, `:120-182` (base `:116-131`), and the
  policy from `:581` to the end (base: after `:554`).
- `src/pdca_harness/leaf_confine.py`: `:39-53`, `:282`, `:554`, `:646`, `:663-716`, `:758`
  (`_edit_rules` moved from base `leaves.py:4011`, `_settings_object` split out of base
  `leaves.py:4199`), `:855-930`, `:1021`, `:1072` (constants, base `leaves.py:3782-3797`), `:1350`,
  `:1395` (base `leaves.py:3846`; `_seed_undoing_argv` split out of base `leaves.py:3862`),
  `:1508`, `:1562`.
- `src/pdca_harness/leaves.py`: `:111-155`, `:3834-3852`, `:4144-4149`, `run_publish` `:8307-8412`.
- `src/pdca_harness/config.py:295`, `:774`, `:969`; `src/pdca_harness/doctor.py:14`, `:468`,
  `:499`, `:1255`; `src/pdca_harness/checkout_baseline.py:4` (docstring).
- `pdca.toml.jinja:808`; `README.md.jinja:33`; `PCDA/quality-cycle/03-cycle-automation.md:168`.
- `tests/test_leaf_workspace_admission.py:90`, `:212-312`, `:1002`, `:1063`, `:1784-1893`,
  `:2628-2742`; `tests/test_publish_slice.py:1072-1083`; the new test file.
- `README.md:203`; `docs/00-introduction.md:86`; `docs/01-render-and-integrate.md:251`, `:592`;
  `docs/03-plan.md:509`, `:587`, `:707`, `:769`, `:820`; `docs/04-do.md:1340`;
  `docs/05-check.md:1773`; `docs/08-command-reference.md:46`, `:484`, `:492`;
  `docs/09-configuration-reference.md:171`; `docs/10-upgrading-an-instance.md:184`;
  `docs/11-troubleshooting.md:465`; `docs/README.md:139`; `docs/design/adr/0020-bug-track.md:38`;
  `docs/design/adr/0021-bug-track-runner.md:29`, `:192`; `docs/design/architecture/`: `03`:51,
  `04`:41, `06`:69 and :76, `08`:236 and :252, `09`:75 and :140, `10`:50;
  `docs/design/proposals/draft/0008-per-role-os-users.md:358`;
  `docs/publishing/tools/test_docs_permission_mode.py:116`, `:238`.

## Left behind

Scripts, logs, a clone and a mutated copy of `template/` in the session's temp directory, and a copy
of `brief.md` in the output directory. I ran one `rm -r`, on that mutated copy of my own, before
making it again; my role says no such command is needed.
