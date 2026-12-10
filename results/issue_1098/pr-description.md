## Summary
**User impact:** If you use Gemini CLI as the builder, it can run with no sandbox and
nothing tells you. This happens when the sandbox was never switched on, and also when you
did ask for it but a leftover environment variable or a `.env` file in or above the
working directory quietly switched it off again.

This PR makes the harness warn (`ran unconfined`) when a Gemini builder will run without
its sandbox, and, when you have asked for the sandbox, stops those two sources from
turning it off.

Reported in [#1098](https://github.com/eduralph/pdca-harness/issues/1098).

## What to look at
- **Behaviour change:** with `-s` / `--sandbox` in the builder's command, the sandbox is
  now held on. Without it, or with `--no-sandbox`, the run goes ahead as before but prints
  a warning. Nothing is blocked.
- **The warning errs on the side of caution.** It also prints when the harness cannot be
  sure how Gemini CLI will read the command: an unknown option, or anything in front of
  `gemini` such as `npx`, `timeout` or `env`.
- **Try it:** configure a Gemini builder with the command `gemini` and run a build: you
  should see the warning. Change it to `gemini -s`, export `SANDBOX=1`, and run again:
  no warning, and the sandbox still starts.
- **Where to spend review time:** the command-line reader. It mirrors how Gemini CLI
  parses its arguments twice, so that `gemini -s models` (sandboxed) is told apart from
  `gemini models -s` (runs a subcommand, no sandbox).
- **Limits:** the rules are those of Gemini CLI v0.73.0. Only `SANDBOX` and
  `GEMINI_SANDBOX` are held. `GEMINI_SANDBOX_IMAGE` (an empty value starts no container
  sandbox, with no warning), `SANDBOX_FLAGS`, `SANDBOX_MOUNTS` and `SEATBELT_PROFILE` can
  still affect confinement. Native Windows has not been tested.

## Root cause
The driver treated every Gemini builder as confined without reading its command line.
The builder also inherited the driver's whole environment: Gemini CLI skips its sandbox
when `SANDBOX` is non-empty, lets `GEMINI_SANDBOX` override the command line (v0.73.0
resets it to `true` itself under `-s`), and fills any variable *absent* from the
environment from a `.env` file (`settings.ts:789`).

## Fix
- `families.gemini_argv_unconfined` reads the exact command line that will be spawned,
  `[families.gemini]` overrides included, and returns why it would not be sandboxed.
- If there is a reason, the existing `ran unconfined` line prints and the environment is
  left unchanged.
- Otherwise the builder is launched with `SANDBOX` present but empty (removing it would
  let a `.env` file fill it) and `GEMINI_SANDBOX` set to an enabling value, keeping one
  such as `docker`. On Windows-like hosts, other-case spellings of both names are handled
  too.
- `docs/04-do.md` gains "Where the gemini builder runs", including what is not covered.

Reading what an operator's `--include-directories` opens up is left to #1099.

## Verification
- **Claim:** a command line that leaves the sandbox off, or cannot be read, produces the
  warning and an untouched environment.
  **Checked:** `template/src/pdca_harness/families.py:567-623` (verdict),
  `template/src/pdca_harness/leaves.py:5908-5931` (launch).
- **Claim:** the command line that is checked is the one that is spawned.
  **Checked:** `template/src/pdca_harness/leaves.py:5925-5930` composes it with the same
  function and profile the spawn uses; `leaves.py:6358-6369` passes the result on.
- **Claim:** with the sandbox requested, neither inherited values nor a `.env` file can
  switch it off through these two variables.
  **Checked:** `template/src/pdca_harness/leaves.py:5934-5980`.
- **Test:** `template/tests/test_builder_sandbox_gemini.py` (new, 19 tests) passes with
  the fix; with the production changes reverted it fails on assertions (52 failing
  subtests). It fakes the builder and models how Gemini CLI reads the environment. From
  `template/`: `PYTHONPATH=src python3 -m unittest tests.test_builder_sandbox_gemini`.
- **Against the real CLI (manual, v0.73.0, stand-in `docker`):** with a `.env` holding
  `SANDBOX=1` and `GEMINI_SANDBOX=false`, `gemini -s` under the held environment began
  its Docker sandbox launch; without the holds it ran unsandboxed.
- **Docs:** lint, site render and link audit are clean.
- **Broader suites:** one test,
  `test_publisher_git_check_asks_with_the_environment_the_leaf_gets`, fails both with and
  without this change on some hosts (#1066).

Two test follow-ups are known and not addressed here: a failing assertion can print the
whole environment into the test log, and the docs test would accept a section hidden in an
HTML comment.

Fixes #1098
