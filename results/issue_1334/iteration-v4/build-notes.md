# Build notes: issue_1334, iteration 4

For the human at sign-off; the reviewer does not get this file. Paths are under `template/`
unless they start with `docs/` or `README.md`. "base" is `0c5b5d8`; other line numbers are in
the patched tree. This is iteration 3's patch with your five points fixed on top.

## Read this first

- **The policy has still never been run against a real Claude Code**, and nor has the live class
  (`RealClaudePublisher`). What I say here about how the CLI behaves comes from the vendor's
  public docs, fetched 2026-12-31 (code.claude.com: settings-reference, permissions, settings,
  sandbox-reference). I tested none of it.
- **C4 on the whole patch is red in my sandbox**, for the one cell the brief names
  (`test_publisher_gh_finds_no_login_in_the_os_keyring_either`, sockets blocked). For the new test
  file alone the same script gives C4 PASS. The gate host has to give the real verdict.
- **Point 1 grew.** It was the second round of the same class, so I went through the vendor's
  settings reference for every key that keeps something from being read. That found more than your
  two examples.

## The five points

| # | What changed | Where | Cells in `tests/test_publisher_leaf_sandbox.py` |
|---|---|---|---|
| 1 | Every read deny in your own settings files is carried, or the leaf is refused and the line names the file and the entry | `src/pdca_harness/leaf_confine.py:891-1113`, `:1203-1224` | `:400`, `:460` to `:546`, `:996`, `:1043`; Check leaf `:1078` |
| 2 | The git dir and the common git dir of the instance are denied for writing | `leaf_confine.py:856-888`; `src/pdca_harness/publisher_confine.py:860-863` | `:671`, `:680`, `:1027` |
| 3 | Cells for the three untested refusals | test only | `:987` (`commands and`), `:952` (no slash; case) |
| 4 | An empty tracked `CLAUDE_CODE_PROJECT_DIR_NAME` counts as not set | `publisher_confine.py:649`, `:1025` | `:623` |
| 5 | docs name `--allowedTools "WebFetch(domain:…)"` | `docs/03-plan.md:851` | none |

Other docs for 1 and 2: `docs/03-plan.md:612-640`, `:642-648`, `:671-684`, `:849`;
`docs/10-upgrading-an-instance.md:202`; `docs/11-troubleshooting.md:469`;
`docs/design/architecture/08-crosscutting-concepts.md:237` (publisher row).

### Point 1: what is carried and what is not

| In your settings | Now |
|---|---|
| `sandbox.credentials.files`, `deny` or `mask` | `denyRead` and a `Read` rule |
| `sandbox.credentials.envVars` with `mask` | withheld, like `deny` (was dropped) |
| `sandbox.filesystem.ask`, unless `access` is `write` | `denyRead`: Claude Code blocks it until you say yes |
| `permissions.blockReadsOutsideWorkingDirectories: true` | set in the policy |
| `Grep`, `Glob`, `LSP` rules in `permissions.deny` | carried as written |
| `read(…)`, `Read ( … )` | carried as `Read(…)` |
| `Read`, `Read(*)`, `Read()`, `*` | refused |
| no `mode` or an unknown one, no path or name, an empty path, `Read(~/x` with no closing bracket, a NUL or line break | refused |
| `Read(!x)` | left out, with a line on stderr. It denies nothing, and in one merged policy it could cancel a deny from your other file |
| `Bash(cat …)` and other tools' rules, `permissions.ask`, hooks | **not carried**, and docs 03 says so |

The Check leaves behave as before; `:1078` holds that for both of your examples.

### Where I went further

- **Where `settings.local.json` is.** Since 2.1.211 Claude Code keeps it at the root of the git
  repository, and for a linked worktree in the *main* checkout. With the instance in a worktree
  (your point 2), the denies in that file would have been dropped without a word. The driver now
  reads it there too, but not from a home that is itself a repository, as the CLI does not either.
- **Any `.git` file, not only a linked worktree's** (a submodule, a separate git dir), for the
  instance root, the bundle root and the bundle, also when the repository starts above them.
- **Two new refusals:** a `.git` or `commondir` file that does not say where it leads, and a git
  dir that holds the instance itself (a worktree inside a bare repository). Both show at publish
  only, not in doctor; docs 03 says so.

## Please decide or look at

- **`allowRead` can still give a `credentials.files` path back to the commands**, if your own
  settings say so. The vendor describes it that way, and the Read tool stays denied.
- **`blockReadsOutsideWorkingDirectories` may have a price.** If you set it and `.venv` leads to a
  Python under your home (pyenv, uv), the leaf's commands may not be able to start that Python,
  and `/handoff` needs it. I carry the setting rather than refuse. Not tried.
- **From earlier rounds, unchanged:** `Edit(docs/*..md)` in the tracked `allow` is refused though it
  stays inside; the claude builder still has the `Edit(~/**)` gap in its `--allowedTools`
  (follow-up); on native Windows doctor's `publisher sandbox` row reads `OK` while the `bwrap` /
  `socat` rows fail; path rules in an agent's `tools:` are not looked at.

## Owed at this sign-off

1. With a logged-in CLI, from `template/`:
   `PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest tests.test_publisher_leaf_sandbox.RealClaudePublisher`
   It makes two model sessions, the probe and its control. A skip is no evidence.
2. One interactive publish on this instance with the patched harness (its publisher is headless
   today): login works, both texts written, a large saved output opens in the Read tool,
   `/handoff` passes, `gh pr ready` is still blocked.

Shown nowhere: macOS, a cloud login route, a secret the shell profile exports again, and that
Claude Code honours the deny on the main repository's `.git`.

## Results

- `engine/scripts/run-verify.sh`, new test file with the production change: 103 run, 0 failed, 1
  skipped (the live class). With the change reverted: 402 failures, no error, no failed import.
  **C4 PASS.** On the whole patch the green leg is red for the keyring cell alone, so the red leg
  does not run.
- `engine/scripts/run-suite.sh`, on a clean clone of the base plus the patch: exits 1.
  - driver suite: 4885 run, 2 not passing, both named in the brief: the keyring cell and
    `test_real_installed_copy_nests`;
  - root suite: 62 run, 1 failed, `test_render_then_slice`, which runs a rendered instance's own
    suite. Those two fail in it, and `test_no_pdca_toml_is_clean_error_not_traceback`. Iteration 2
    saw the same three on the untouched base; I did not repeat that.
- `run-docs-check.sh`, `docs_links.py`, `adr_index.py`, their tests and
  `test_docs_permission_mode.py`: clean. gitleaks finds nothing in the added lines; I ran it by
  itself, not through pre-commit. The repo configures no code formatter.

### Each rule broken on its own

On the base nearly every cell is red for one reason, no `--settings` file. So I broke this round's
rules one at a time in a copy, 38 times, and ran the new test file. 37 went red at once. The case
folding of the path stayed green, so I added a cell for it (`Read(issue_a)` against `issue_A`),
and it goes red now too.

| Broken | Cell that went red |
|---|---|
| 1: `files` without the `Read` rule; without `denyRead`; `mask` not taken | `:460` and others |
| 1: mode, path, name, bracket or line break not checked; bare `Read` or `*` let through | `:996` |
| 1: `ask`, the block or `Grep` dropped; write-only `ask` carried; blanks not stripped | `:490` |
| 1: `Read(!x)` carried | `:514` |
| 1: a literal name, `..` or links not handled | `:475` |
| 1: types of `files`, `ask` and the block not checked | `:1043` |
| 1: the local file looked for in the instance only; not in the main checkout; in a home too | `:531`, `:546` |
| 2: no git dir denied; only one of the two; no walk upwards | `:671`, `:680` |
| 2: a bad `.git` file let through | `:1027` |
| 3: `commands and`; the no-slash rule; case of the rule; case of the path | `:987`, `:952` |
| 4: an empty value counts; the tracked value ignored | `:623` |

The cells the brief marks as new against v2 ((c) three times, (k)) and those it adds to (h) and (i)
are still in the file: green with the patch, red on the base. Their own table of breaks is in
`iteration-v1/build-notes.md`; I did not repeat those.

## Refuting my own test

- **(a) Genuine red?** Yes. With the production change reverted, 402 assertions fail and nothing
  fails to import. The table shows it for each new rule.
- **(b) Production path?** Yes for the harness's half. The cells load a real `pdca.toml` and call
  `leaves.run_publish`, which starts a real process, or would have. That process is a script named
  `claude`, so no offline cell says anything about enforcement.
- **(c) Fixture includes the fault?** Yes. The worktree cells use a real repository with a commit
  and `git worktree add`; the others hold the operator's file with the entry itself. The vendor
  ignoring the policy is only in the live class.

## Ruled out

- **Refusing on each of these keys instead of carrying it.** Shorter, but an operator with one
  `credentials.files` entry could then publish only with the opt-out.
- **Making the shared reader (`_operator_denies`) strict**, as iteration 3 did. It skips what it
  does not know, and each silent skip was a gap. The publisher's files are now read and checked
  first (`_own_settings`), then handed to that reader in the form it knows. For the Check leaves it
  does what it does on the base.
- **Asking git for its directories** (`git rev-parse`). It refuses a repository of "dubious
  ownership" and follows a `GIT_DIR` in the flow's environment. Two small files say the same.
- **Refusing every instance in a linked worktree.** You allowed it, but the deny is as short.

## Every change

New in this iteration: the table above. The whole patch, by file (where each change starts):

- `src/pdca_harness/publisher_confine.py`: `:2-59`, `:78`, `:120-182` (base `:101-131`), and the
  policy from `:581` to the end (base: after `:554`).
- `src/pdca_harness/leaf_confine.py`: `:33-54` (imports), `:283`, `:555`, `:647`, `:690-715`, `:759`
  (`_edit_rules` moved from base `leaves.py:4011`, `_settings_object` split out of base
  `leaves.py:4199`), `:856-1113`, `:1158`, `:1203-1223`, `:1258` (constants, base
  `leaves.py:3782-3797`), `:1536`, `:1581` (base `leaves.py:3846`; `_seed_undoing_argv` split out of
  base `leaves.py:3862`), `:1694`, `:1748`.
- `src/pdca_harness/leaves.py`: `:111-155`, `:3834-3852`, `:3958`, `:4144-4149`, `run_publish`
  `:8307-8412`.
- `src/pdca_harness/config.py:295`, `:774`, `:969`; `src/pdca_harness/doctor.py:14`, `:468`,
  `:499`, `:1255`; `src/pdca_harness/checkout_baseline.py:4` (docstring).
- `pdca.toml.jinja:808`; `README.md.jinja:33`; `PCDA/quality-cycle/03-cycle-automation.md:168`.
- `tests/test_leaf_workspace_admission.py:90`, `:212-312`, `:1002`, `:1063`, `:1784-1893`,
  `:2628-2742`; `tests/test_publish_slice.py:1072-1083`; the new test file.
- `README.md:203`; `docs/00-introduction.md:86`; `docs/01-render-and-integrate.md:251`, `:592`;
  `docs/03-plan.md:509`, `:587`, `:730`, `:792`, `:843`; `docs/04-do.md:1340`;
  `docs/05-check.md:1773`; `docs/08-command-reference.md:46`, `:484`, `:492`;
  `docs/09-configuration-reference.md:171`; `docs/10-upgrading-an-instance.md:184`;
  `docs/11-troubleshooting.md:465`; `docs/README.md:139`; `docs/design/adr/0020-bug-track.md:38`;
  `docs/design/adr/0021-bug-track-runner.md:29`, `:192`; `docs/design/architecture/`: `03`:51,
  `04`:41, `06`:69 and :76, `08`:236 and :252, `09`:75 and :140, `10`:50;
  `docs/design/proposals/draft/0008-per-role-os-users.md:358`;
  `docs/publishing/tools/test_docs_permission_mode.py:116`, `:238`.

## Left behind

In the session's temp directory: `issue_1334_work/` (scripts, logs, a clone, a mutated copy of
`template/`), `vendor/` (the fetched docs), `pyc/` and four `edit*.py` / `mutate.py` scripts. The
STOP guard refused my first attempt to write this file from a shell, because the text quotes a
`gh pr` command; I wrote it with the Write tool instead. No `gh` command was run.
