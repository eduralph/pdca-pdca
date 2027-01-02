# Adversarial review: issue_1334

Verdict: **refuted on one point (operator denies)**. A second gap applies only to an instance in a linked worktree. The red→green evidence stands.

Paths are under `template/` unless they start with `docs/`. I ran everything on scratch copies of the target, through the real `leaves.run_publish` with the recording script. No real Claude Code ran. Where a finding depends on how the CLI behaves, I read the vendor's public docs and settings schema (code.claude.com, json.schemastore.org, fetched 2026-12-31).

- NEEDS-HUMAN [impl] — **Some of the operator's own denies are still dropped without a word, and the leaf starts** (`src/pdca_harness/leaf_confine.py:857-860`, `:923`, `:965`; called with `strict=True` at `src/pdca_harness/publisher_confine.py:1021`). This is the class the last sign-off gave as its main reason, and it breaks (d) and the fail-closed rule. Two failing cases:
  - `~/.claude/settings.json` holds `{"sandbox": {"credentials": {"files": [{"path": "~/.vault-token", "mode": "deny"}]}}}`. The leaf starts, the path is nowhere in the policy, and stderr says nothing. The same file under `sandbox.filesystem.denyRead` is carried. `sandbox.credentials.files` is a documented vendor key, valid in any settings file, but the harness reads only its sibling `envVars`. A malformed value (`"files": "~/.vault-token"`) also starts the leaf, because `_OPERATOR_DENY_KEYS` does not name the key. `.claude/settings.local.json` behaves the same.
  - `permissions.deny: ["Read"]` starts the leaf with the Read tool available. `Read(*)` and `Read(**)`, which mean the same, refuse it.
  - `docs/03-plan.md:614` says the policy denies "what your own two settings files above deny reading". That is untrue for both cases, and `~/.vault-token` is a file `docs/03-plan.md:823` tells operators is not covered.
  - Fix, for the publisher only: carry `credentials.files` (`mask` entries as denies) or refuse on it, refuse on a bare `Read`, and add a cell for each.

- NEEDS-HUMAN [impl] — **With the instance root in a linked git worktree, the git dir its git really uses is not denied for writing** (`src/pdca_harness/publisher_confine.py:856`, where `open_up` lists only the instance root, the bundle root and the bundle). There `.git` is a file, and the common dir lies in the main repository. A run with such an instance started, and `denyWrite` held no path under the main repository.
  - The vendor docs say that common `.git` stays writable to sandboxed commands in a linked worktree, and advise blocking it.
  - What it allows: I rewrote `<main>/.git/worktrees/<id>/commondir` to point at a planted git dir with `core.fsmonitor` set. The next `git status` in the instance ran the planted command with the caller's environment. That file exists at launch, so docs 03 item 9 ("new names") does not cover it, and (h) promises it cannot be rewritten.
  - The builder side already treats `commondir`, `config.worktree` and `gitdir` as code git runs (`src/pdca_harness/leaves.py:3777-3781`).
  - Not shown: the write itself from inside a real sandbox. That part rests on the vendor docs.
  - Fix: deny the resolved common dir when `.git` is a file, or refuse the leaf, with a cell.

- NEEDS-HUMAN [impl] — **Three refusals still have no cell**, the same class as point 4 of the last sign-off. I removed each in turn. The new test file stayed green, and the input shown then started a leaf that is refused today:
  - `commands and` at `src/pdca_harness/publisher_confine.py:975`: an operator `Read(//<above the instance>/**)` deny together with a `denyRead` / `allowRead` pair for the instance. An `allowRead` must not give back a `Read` rule, and only the opposite direction is tested.
  - the no-slash rule at `src/pdca_harness/publisher_confine.py:943-944`: an operator deny `Read(issue_1)`.
  - the case folding at `src/pdca_harness/publisher_confine.py:912-913`: an operator deny that names a directory above the instance in upper case.

- NEEDS-HUMAN [human] — **No gate shows that Claude Code enforces any of this** (`tests/test_publisher_leaf_sandbox.py:1262`, class `RealClaudePublisher`). The C4 pass covers only the policy the harness writes; its log reads `OK (skipped=1)`, and the skipped test is the live one. Still owed at sign-off, as the brief says: the live run with `PDCA_TEST_LIVE_SANDBOX=1`, and one interactive publish on this instance with its real number of bundles.

## Tried and could not refute

- **Red→green.** Reproduced: 89 tests with 308 failures on the base, and `OK (skipped=1)` with the patch. The failures are assertions, not import errors, and the cells go through the production `leaves.run_publish`.
- **The five carry-forward points.** Unreadable or malformed operator files, names that are not UTF-8, the shared project folder and the cells asked for in point 4 behave as asked, apart from the first finding. By reading, both legs of the live probe print only the dummy variable.
- **Path-scoped `Edit` / `Write` allow rules.** About 30 spellings, through the tracked settings and through `--allowedTools`. I found none that clearly leads outside the instance and still starts the leaf.
- **`additionalDirectories`.** `//abs`, a link to the root, `..`, an empty string, a glob and the bundle itself are each denied for writing or refused.
- **Other mutations.** Of 57, 25 survived. Three are reported above. I judged the rest equivalent, harmless or minor from reading them, and ran only two of those further.
- **Related suites.** `test_leaf_workspace_admission`, `test_publish_slice` and `test_publisher_confine_boundary` pass here except `test_publisher_gh_finds_no_login_in_the_os_keyring_either`. That one fails because this sandbox blocks sockets, as the brief predicts; T3 passed on the gate host.

<!-- pdca:leaf-complete -->
