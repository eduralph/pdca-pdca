# Adversarial review — issue #935 (credential deny in every seeded sandbox policy)

I tried to refute the fix. The red→green evidence holds. Two input cases break parts of the
fix, and the one proof that the vendor enforces the deny (the by-hand leg (h)) is not in
front of me.

## Evidence: re-run, not refuted

- `gate-logs/C4-verify.log`: the red leg fails 132 cases in `test_driver_slice` and 1 in
  `test_plan_advisory` with the production change reverted (empty `denyRead`, no `Read(...)`
  rules). The green leg passes. I re-ran both files on the patched tree at `$PDCA_TARGET`:
  138 tests, OK.
- C5 passed vacuously ("patch adds no new test file — nothing to assert", `check-gates.json`
  row C5), so I checked by hand. The new tests drive the real `_run_review_sandboxed` →
  `_seed_sandbox_settings` path and replace only `leaves._invoke`
  (`template/tests/test_driver_slice.py:563-587`). The expected lists are written out by
  hand (`test_driver_slice.py:961-1006`), not copied from `leaves`. So they are not a
  tautology.

## Refutation attempts that landed

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:3311` (with `_spellings`,
  `:3193-3199`): a credential variable whose value holds a literal `~` or `$VAR` is denied at
  the wrong path. The code treats the value as a path relative to the harness's cwd. But
  botocore (the AWS SDK for Python) runs `os.path.expandvars` and then `os.path.expanduser`
  on its config and credentials file paths (`/usr/lib/python3/dist-packages/awscli/botocore/configloader.py:142-143`
  on this host), and npm's path type expands a leading `~/`. I reproduced this against the
  patched code with `HOME=/…/home`, `AWS_SHARED_CREDENTIALS_FILE='~/work/aws-creds'` and
  `GOOGLE_APPLICATION_CREDENTIALS='$HOME/keys/sa.json'`. The seed wrote
  `<harness cwd>/~/work/aws-creds` and `<harness cwd>/$HOME/keys/sa.json`, and did not deny
  `/…/home/work/aws-creds`. `AWS_SHARED_CREDENTIALS_FILE` is not in the scrubbed-variable
  list, so it stays set inside the sandbox. `aws` or boto3 in the re-run then reads the real
  credentials file. A literal `~` is common in values from systemd `Environment=`,
  `docker --env-file` and quoted `.env` exports. Fix: for each `$VAR` value, also deny the
  `os.path.expanduser(os.path.expandvars(value))` spelling, through `_spellings`. Add a test
  with a `~/…` value and a `$HOME/…` value.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:3235` (`_reaches`) and
  `:3247-3258` (`_physical_twin`): a rule for `/` is never seen as reaching anything, because
  `"/".split("/")` is `["", ""]`. The code promises that no outside rule reaches the leaf's
  `projects`, and this breaks that promise in two cases, both reproduced against the patched
  code. (1) `~/.ssh/r -> /`: `_linked_out` (`:3261`, used at `:3499`) puts `/` into
  `denyRead` and adds `Read(///**)`, so every sandboxed command sees an empty root and the
  Read tool is refused every file, including the leaf's own inputs and saved outputs.
  (2) `~/.claude/r -> /`: the code writes `Read(//…/.claude/r/**)`. `_physical_twin` returns
  `/` for it, `_reaches("/", …/projects)` returns False, and the rule is kept. Under the
  patch's own model of the CLI (the rule is applied again with its plain part resolved), that
  rule is `/**`. Both cases fail closed, so nothing leaks, but the leaf is dead. These layouts
  are rare, so this is low priority. Fix: special-case the root in `_reaches` and
  `_physical_twin`, and do not deny a `_linked_out` target that is `/` (warn instead).

## For the human

- NEEDS-HUMAN [human] — the BLOCKING by-hand leg (h) is the only proof that Claude Code
  enforces any of this. The project-scope `sandbox.filesystem.denyRead`,
  `credentials.envVars` `mode: "deny"` and the `Read(...)` rules are all checked offline
  only as JSON. My inputs show no `MANUAL-VERIFICATION.md` item, and the gates'
  `"overall": "pass"` does not cover (h). Confirm the item exists and is ticked before
  accepting. Three things to watch for when running it. (a) The host CLI is now 2.1.323,
  while the comments cite 2.1.322 shapes. Run (h) on the installed version. The 2.1.323
  schema text does mention `credentials.envVars` deny/mask, so the shape looks valid.
  (b) The patch contradicts itself. `leaves.py:3146` says a Read rule is "merged into"
  the `denyRead` list. If that were true, `Read(//proc/**)` (`:3109`) would also hide
  `/proc` from sandboxed commands, the opposite of `:3107-3108` and of
  `docs/05-check.md` ("sandboxed commands are not, because they need it"). The
  `cargo --version`, `python3 --version` and `git status` steps in (h) will show which is
  true. (c) Run (h) on a host with a realistic `~/.claude/projects` (hundreds to thousands
  of folders). My probe got 3049 Read rules and a 297 KB settings file from 3000 folders. If
  the CLI turns Read rules into one sandbox mount each, sandbox start-up is what to watch.
  My verdict on vendor enforcement is provisional until (h) is run.

## Tried and could not refute

- Alias loops under the config dir: there is a regression that runs the real seed under
  SIGALRM (`test_driver_slice.py:1187-1230`).
- Many project folders: 3000 folders seed in 0.04 s.
- Non-`OSError` exceptions escaping `_deny_credentials` and skipping the fail-closed
  `except OSError` at `leaves.py:3758` and `:3830`: every scan, resolve and realpath call
  catches its errors. I found no input that raises anything else.
- Grants widening: `_grants` pins the seed to deny-only keys, and the Edit denies are kept.
- Exempted commands reading credentials: the docs posture table says the named command can
  still read them and inherits the variables. That is honest, so it is not an overclaim.

<!-- pdca:leaf-complete -->
