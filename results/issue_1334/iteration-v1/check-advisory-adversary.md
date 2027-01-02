# Adversarial review: claude publisher sandbox (#929 / issue_1334)

One concrete hole in the write boundary (first bullet). The red→green evidence held up. Vendor
enforcement is unproven here. Line numbers are on the patched target.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/publisher_confine.py:630`: a path-scoped `Edit(...)` allow rule reopens writing outside the instance, and nothing refuses or denies it. `_TRACKED_SETTINGS` takes `permissions.allow` as any list of strings. Claude Code uses such rules as sandbox write roots: 2.1.358's own message lists "`sandbox.filesystem.allowRead` and `allowWrite`, `additionalDirectories`, and Edit allow rules as write roots, from .claude/settings.json".
  - **Failing case, run through `leaves.run_publish`:** with a tracked `{"permissions": {"allow": ["Edit(~/bin/**)"]}}` the leaf starts, and `~/bin/x` is in neither `denyWrite` nor any `Edit` deny. A command could then replace a script the operator later runs with their full environment.
  - **Same grant, other spellings:** `sandbox.filesystem.allowWrite: ["~/bin"]` is refused, and `additionalDirectories: ["~/bin"]` is denied for writing. Only this spelling passes.
  - **Same through the argv:** `--allowedTools Bash "Edit(~/**)"` also starts, because `_seed_undoing_argv` screens only `mcp__` tools there (`template/src/pdca_harness/leaf_confine.py:1376`).
  - **Doctor and docs agree with the wrong answer:** `pdca doctor` prints `OK … confined` for both, and `docs/03-plan.md:619` says that what is there at launch and later runs can't be written.
  - **Limits of this evidence:** `blockWritesOutsideWorkingDirectories` covers the file tools, not commands. I showed the driver's half by running it. The vendor's half rests on the CLI's text, because no sandbox could start here.
  - **Fix:** refuse a path-scoped `Edit`/`Write` allow that leads outside the instance root, or deny its path as `additionalDirectories` is denied. Bare `Edit` / `Write` in the stock file must still pass. Add a cell for each route.

- NEEDS-HUMAN [impl] — `docs/03-plan.md:811`: the list of what stays open names only `sandbox.network.allowedDomains` as the way a tracked setting lets commands send a file out. A tracked `permissions.allow: ["WebFetch(domain:example.com)"]` also passes the allow-list and the leaf starts. The CLI's own text groups "`sandbox.network.allowedDomains` / `WebFetch(domain:…)` allow entries from project/local settings" together. Name both, since an operator reads this line to judge the exfiltration route.

- NEEDS-HUMAN [impl] — `template/tests/test_publisher_leaf_sandbox.py:858`: the refusal of a tracked `env` name that the driver finds credential files by is mostly untested. I made two mutations in a scratch copy, and all 74 cells stayed green for each:
  - removing `CLAUDE_CONFIG_DIR` from `_TRACKED_ENV_REFUSED` (`template/src/pdca_harness/publisher_confine.py:639`);
  - removing every `_CREDENTIAL_ENV_PATHS` name from it (`:641`).

  The code is right today: `CLAUDE_CONFIG_DIR` and `AWS_SHARED_CREDENTIALS_FILE` are both refused. But the brief names this refusal, and losing it fails open: the CLI would use a config dir the policy never denied. The cell loops over `HOME`, `NODE_OPTIONS`, `CLAUDE_CODE_SIMPLE`, `KUBECONFIG` and `NOT-A-NAME` only. Add `CLAUDE_CONFIG_DIR` and the names in `_CREDENTIAL_ENV_PATHS`.

- NEEDS-HUMAN [human] — `template/tests/test_publisher_leaf_sandbox.py:1070`: that Claude Code enforces this policy is still unproven for this patch. The live cell was skipped in the gate run (`skipped=1` in `gate-logs/C4-verify.log`), and I could not run it because this sandbox refuses a nested user namespace. This is a limit of my toolchain, not a refutation. Both checks the brief owes at sign-off are still open. When doing them:
  - **Use an instance with its real number of bundles.** Each sibling bundle becomes its own `denyWrite` entry (`template/src/pdca_harness/publisher_confine.py:1007`). The live cell has two bundles, and the brief's evidence stops at 400.
  - **Why the count matters.** With 1,300 extra bundles I measured 1,311 entries, about 176 KB if each path is passed twice as a bind mount. Linux caps a single argument at 128 KiB. The CLI has an error for "filesystem deny paths" that exceed the exec limit, after which "sandboxed commands will keep failing".
  - **What it would look like.** It would fail closed, but every Bash call in the leaf, `/handoff` included, would fail, and doctor would not have warned. I did not confirm how the CLI passes the list on Linux.

- `template/src/pdca_harness/publisher_confine.py:804`: observation, no action asked. When the instance root is a linked git worktree, `.git` is a pointer file. The policy denies that file but not the git dir it leads to (`<main>/.git/worktrees/<name>`, `<main>/.git/refs`), which I confirmed on a real worktree. The CLI's messages suggest it lets commands update a session's own linked worktree. I could not check which files there it still protects.

## Attempted and not refuted

- **Red→green evidence.** Re-run on both trees with the new test file. With the fix: 74 cells, OK, 1 skipped. Without it: 177 assertion failures and no import errors. Three cells pass without the fix: criterion (e), which is green by design, the stub publisher and the old-git order. The cells go through `Config.load` and the real `leaves.run_publish`, and read what a spawned script recorded, so they exercise production code.
- **Test strength.** 17 single-line mutations of the fix: 14 were caught. One of the 3 survivors is the `_CREDENTIAL_ENV_PATHS` one above. The other two are the `allowRead` give-back in `_unreadable_to_leaf`, whose loss only refuses more, and the symlink check in `open_up`, which no criterion depends on directly. The `CLAUDE_CONFIG_DIR` mutation was an extra one.
- **Path tricks.** These were refused or correctly denied: `additionalDirectories` written as `//abs`, `~/..` or this bundle; an instance root that is itself a link; a root entry linking above the instance.
- **Spawn against policy.** The names withheld come from the same `_spawn_env` composition that `_invoke` uses, and I found no name the leaf gets that the policy misses.
- **Refusal order.** Every refusal I triggered happened before the leaf's script ran.

<!-- pdca:leaf-complete -->
