# Load a pinned bashwalker for the STOP guard and fail it closed

## Summary
**User impact:** The guard that stops an automated builder from marking a pull request
ready or merging it can silently turn itself off. If the guard's script crashes, or is sent
input that is not a normal tool call, it exits in a way that the agent tool treats as "go
ahead", so the block does not happen. The guard also has no way to load the shell parser the
follow-up work (#898) needs. After this change the guard never fails open, and it needs the
parser installed, or it blocks every `gh` command of the builder and the publisher.

This PR adds `bashwalker==0.2.1` as the harness's one pinned runtime dependency (ADR-0024
supersedes ADR-0008), makes the guard find and require it, and makes the guard exit only 0
(allow) or 2 (block). What the guard blocks is unchanged.

**Do not release 0.61.0 without #898.** On its own, this change blocks every `gh` call on an
instance that has not re-run `make install`; #898 is what makes that cost worthwhile. If #898
slips past 0.61.0, this PR is reverted from the release branch or held unmerged.

Reported in [#957](https://github.com/eduralph/pdca-harness/issues/957).

## What to look at
- The guard hook, `template/.claude/hooks/builder_guard.py`: how it finds a Python that has
  the parser, and what it does when none does.
- The one-line dependency change in `template/pyproject.toml.jinja` and the new ADR-0024.
- The new test file `template/tests/test_guard_parser.py`, which runs the real hook.
- To try it: `printf '[]' | python3 template/.claude/hooks/builder_guard.py; echo $?` printed
  `1` before and prints `0` now. With no bashwalker reachable, `gh pr view 5` exits 2 with a
  message saying to run `make install`; `ls -la` still exits 0.

## Root cause
The hook imports only `json`, `re` and `sys`, so nothing ever required a parser, and its
`main` let a crash or an unexpected JSON shape exit 1, which Claude Code reads as allow. The
hook also runs under the system `python3`, and the copy seeded for the builder sits in a
directory with no `.venv`, so a third-party package would not be found there either.

## Fix
- `template/pyproject.toml.jinja:14` declares `bashwalker==0.2.1`. ADR-0024 records it as the
  single exception to the stdlib-only rule; ADR-0008 gets only the supersession stamp, and
  the ADR index and the other "stdlib only" statements are updated.
- The hook (`builder_guard.py`) reads the command first, then imports bashwalker. If the
  launching Python lacks it, the hook re-runs itself once, isolated (`-I`), under the first
  that exists of `$PDCA_GUARD_PYTHON`, the instance root's `.venv`, and the `.venv` under
  `$CLAUDE_PROJECT_DIR`, in POSIX and Windows layouts. The re-run's verdict counts only if it
  reports that it loaded the parser, within a 30 s bound. With no parser reachable, a line
  naming `gh` as a word is blocked with install instructions, and any other line is allowed.
- Today's block rules are untouched and still decide. Non-tool-call JSON now exits 0 instead
  of 1, and no failure exits other than 0 or 2.
- `template/src/pdca_harness/leaves.py` sets `PDCA_GUARD_PYTHON` to the driver's own Python
  for every spawned agent when `find_spec("bashwalker")` hits. The probe runs once per
  process under a lock, never imports the parser, and a `drop_env` naming the key wins.
- Test cells that need an allowed `gh` line skip, naming bashwalker, under a Python that
  lacks it; their assertions are unchanged. `render-check.yml` installs the same pin.
- Docs: `docs/04-do.md`, `docs/10-upgrading-an-instance.md` (run `make install` in the live
  checkout after the upgrade), `AGENTS.md`, `CONTRIBUTING.md`, and the READMEs.

## Verification
- **Claim:** The guard never exits other than 0 or 2, and non-tool-call JSON exits 0.
- **Checked:** `template/.claude/hooks/builder_guard.py:229-250` (`main`) and `:206-226`
  (`_command`) on this branch; `:253-261` (`_exit`) flushes and exits with 0 or 2 only.
- **Test:** `template/tests/test_guard_parser.py` (`ExitCodes`) — fails pre-fix (`[]`, `"x"`,
  `{"tool_input":{"command":5}}` exit 1), passes post-fix.
- **Claim:** The guard gives a verdict only from a Python that loaded the parser, and
  otherwise blocks `gh` lines.
- **Checked:** `builder_guard.py:142-151` (`_parser_problem`), `:169-203` (`_rerun`),
  `:131-139` (`_no_parser`).
- **Test:** `ParserMissing`, `InterpreterFound`, `InterpreterUnusable`, `GuardPythonValues`
  — pre-fix `gh pr view 5` exits 0 with no parser and a candidate is never started; post-fix
  it exits 2 and the first existing candidate is started exactly once.
- **Claim:** What is blocked is unchanged.
- **Checked:** the rules at `builder_guard.py:46-68` and `:91-114` are the same code.
- **Test:** `UnchangedVerdicts` and `SameCommandThroughTheReRun` — the same exit code and
  stderr as before for 16 commands, in both input modes, directly and through a re-run.
- **Claim:** Spawned agents carry the driver's Python; the driver never imports the parser.
- **Checked:** `template/src/pdca_harness/leaves.py:815-862` (`_guard_parser_found`,
  `_with_guard_python`, `_spawn_env`), used by `_invoke` at `:953`.
- **Test:** `DriverEnv` — each case in a fresh interpreter; includes two concurrent launches
  asking the probe once, and a probe that misses or raises adding nothing.
- **Claim:** The pin and the ADR are consistent.
- **Test:** `Pin` and `Adr0024` in `test_guard_parser.py`, and
  `tests/test_workflows.py:103-115` (workflow pin equals the template's pin).

Not covered by an automated run: a live, confined Claude builder receiving
`PDCA_GUARD_PYTHON` (the host denied the nested user namespace it needs). The hook-copy and
spawned-agent environment cases are the offline stand-ins; a manual check is left for the
reviewer with the steps below.

1. `PDCA_TEST_LIVE_SANDBOX=1` run of `tests.test_builder_sandbox_claude.RealClaudeSandbox`
   on a host where the sandbox starts.
2. In a real confined builder: `printenv PDCA_GUARD_PYTHON` shows the driver's `.venv` Python,
   `gh pr view 1` is not blocked, and `gh pr merge 1` is blocked.

Fixes #957
