## Summary
**User impact:** When the harness re-runs a contribution's code on your machine to check
it, that code could read your saved logins (GitHub CLI, SSH keys, Claude login, cloud and
package-registry tokens) and see tokens in its environment, even when the harness had set
up a sandbox for it. Untrusted code under review could then send those secrets to any
site the sandbox lets it reach.

This PR makes every sandbox policy the harness writes hide those credential files and
unset those credential variables.

Reported in [#935](https://github.com/eduralph/pdca-harness/issues/935).

## What to look at
- One shared deny builder, called from the two places that already write a sandbox
  policy (the Check reviewer's and the plan reviewer's). It does not change *when* a
  policy is written; that is #936.
- The list of credential locations and variables, and the handling of the Claude config
  dir: other sessions' transcripts and the login are hidden, but a leaf can still read
  its own saved oversized output.
- **Behaviour change you should know about:** where the policy applies, `gh` no longer
  authenticates inside a claude leaf's sandbox, because its credential is now denied. The
  opt-in prior-art check from #277 can therefore not list closed PRs there; the docs say
  so and point to #913.
- To try it: from `template/`, run
  `PYTHONPATH=src python3 -m unittest tests.test_driver_slice tests.test_plan_advisory`.
  The tests build a fake home, config dir and environment and read the policy file the
  real seed writes.

## Root cause
The seeded policy was built to grant what a Check needs (an exemption, loopback, allowed
domains) and only ever restricted writes. Nothing in it denied reads of credential files
or scrubbed credential variables, so a sandboxed command could read them and, with a
network grant, send them out.

## Fix
- `_deny_credentials` (`template/src/pdca_harness/leaves.py:3507`) adds to a policy:
  - `sandbox.filesystem.denyRead` and `permissions.deny` `Read(...)` rules for every
    location in `_CREDENTIAL_HOME_PATHS` (`:3019`), the paths named by the variables in
    `_CREDENTIAL_ENV_PATHS` (`:3054`) and each `$KUBECONFIG` entry (`:3085`), and the
    fixed container auth paths (`:3092`). Each is written in its given and its
    symlink-resolved spelling (`_spellings`, `:3199`). A variable's value is also denied
    with `~` and `$VAR` expanded (`_as_named`, `:3339`). A path that does not exist yet is
    still listed.
  - The Claude config dir (`~/.claude`, and `$CLAUDE_CONFIG_DIR` when set) whole in
    `denyRead`, and to the Read tool entry by entry, including the CLI's own entry names
    (`_CLAUDE_CONFIG_ENTRIES`, `:3141`). Under `projects/`, existing folders are denied by
    name plus the patterns in `:3149`, so the leaf's own new session folder stays readable.
  - When `$HOME` is unusable or differs from the password database's home, both homes are
    covered (`_credential_homes`, `:3317`).
  - Links inside a denied directory are denied where they point (`_linked_out`, `:3276`),
    except a link to `/` or to a directory holding a home, which is skipped with a warning
    rather than denying the leaf everything.
  - `sandbox.credentials.envVars` with a `mode: "deny"` entry for each name in
    `_DENIED_ENV_VARS` (`:3098`, written at `:3584-3585`). No `mask` mode, no
    `tlsTerminate`.
  - `Read(//proc/**)` in `permissions.deny` (`:3114`).
- Path characters that the CLI's matcher treats as patterns are written as `?`
  (`_PATH_GLOB`, `:3163`; names read off disk via `_rule_name`, `:3187`, one `?` per
  UTF-16 unit to match the CLI's counting).
- `_seed_sandbox_settings` (`:3649`) calls it at `:3820`, only where it already writes a
  policy; its docstring now says the seed carries deny-only `permissions` rules, which
  narrow and never widen. `_seed_plan_sandbox_settings` (`:3848`) calls it at `:3896` and
  keeps its `Edit(...)` denies. Both treat any failure while building the deny as a
  failed seed and take the existing fallback (`:3824`, `:3901`), instead of letting it
  abort the review.
- `docs/05-check.md`: new section "The seeded policy denies credential reads" (`:643`),
  the known gaps (`:804`: `~/.gitconfig`, Maven, Gradle, Composer, Vault, the HF token
  file, and paths holding pattern characters), the `gh` behaviour change in the prior-art
  section (`:876`), and "reads" / "env" columns in the posture table (`:1030`).

**Known limits.** The network-only Check policy carries the same deny, but on this change
alone it does not turn the sandbox on, so it is enforced only if your own settings enable
the sandbox; #936 closes that. A link inside a denied directory to some other broad
directory (for example `~/.ssh/u -> /usr`) is still denied whole where it points. That
fails closed (nothing leaks, but the leaf may lose its toolchain or checkout) and is left
for a follow-up.

## Verification
- **Claim:** the Check policy (when written) and the plan policy list every named
  credential location in `denyRead` and as `Read(...)` rules, in both spellings.
  - **Checked:** `template/src/pdca_harness/leaves.py:3507-3590` on `main` + this patch.
  - **Test:** `template/tests/test_driver_slice.py:767`, `:790`, `:812`, `:856`, `:888`,
    `:1471`; plan side `template/tests/test_plan_advisory.py:436`. Fail on `main`, pass
    with the patch.
- **Claim:** the listed credential variables are unset, and nothing is masked.
  - **Checked:** `leaves.py:3098`, `:3584-3585`.
  - **Test:** `test_driver_slice.py:1490`.
- **Claim:** the network-only policy carries the same deny.
  - **Test:** `test_driver_slice.py:1517`.
- **Claim:** grants and the plan seed's `Edit` denies still merge beside the deny; a
  failure while building the deny takes the existing fallback.
  - **Checked:** `leaves.py:3820-3843`, `:3896-3904`.
  - **Test:** `test_driver_slice.py:589` (updated to expect the deny beside the grants),
    `:1537`, `:1755`; `test_plan_advisory.py:488`.
- **Claim:** edge layouts do not leak and do not lock the leaf out of its own files
  (symlinked config entries, nested or sibling `CLAUDE_CONFIG_DIR`, unreadable
  `projects/`, links to `/` or to the home, names with pattern characters or emoji).
  - **Test:** `test_driver_slice.py:943`, `:981`, `:1050`, `:1099`, `:1185`, `:1303`,
    `:1373`, `:1418`.
- **Red/green:** with only the production change in `leaves.py` reverted, the two test
  modules fail (109 + 35 tests, assertion failures only, no import errors); with it, both
  pass. Full driver suite: 2983 tests OK (2 skipped); root suite: 52 OK. Docs lint and the
  site render link audit pass.
- **Checked against:** Claude Code 2.1.325. In that version the `denyRead` setting is
  "merged with paths from Read(...) deny permission rules", and `credentials.envVars`
  entries are `{name, mode}`, where `deny` unsets the variable for sandboxed commands. The
  unit tests prove what the policy file contains. Only a live sandboxed `claude -p` run
  can show the CLI enforces it.

Fixes #935
