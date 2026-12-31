# Adversarial review: issue 929, iteration 2

Two findings and one open proof. The red→green evidence holds, and I could not break the core of the policy.

## Findings

- NEEDS-HUMAN [human] — **The leaf can still forge a whole accepted bundle, and publish pushes it.** `template/src/pdca_harness/bundle_watch.py:117` compares only the leaf's own bundle and the way to it. A new name in the bundle root is neither denied nor noticed.
  - Failing case, run through `publish.publish` with the new test file's fixtures: the session for issue 1 writes its two texts, then copies its bundle to `results/issue_7` and changes `patch.diff` there. `publish 1` returns 0 with no warning. `publish 7` then also returns 0 and pushes `fix/7-slug-1` with the forged patch, because the copied `SUMMARY.md` carries the sign-off.
  - By reading only: `pdca flow 7` would treat that bundle as finished and report its accepted patch as being on no PR (`template/src/pdca_harness/flow.py:5928-5936`), so an operator is steered towards publishing it.
  - The result matches the planted `stack-base` that iteration 1 was sent back for: unreviewed code is pushed. It does need someone to name issue 7 later.
  - The brief accepts new names as a documented limit, but `docs/03-plan.md:813` names only a `json.py` as the risk. Decide whether to report new `issue_*` entries after the session, or keep the limit and have the docs say that a forged sign-off is possible.

- NEEDS-HUMAN [impl] — **A tracked `env` can undo the git scrub for the leaf's commands.** `template/src/pdca_harness/publisher_confine.py:977` adds every name in the tracked settings' `env` to the withheld list, including names on the keep-list and names `_publisher_scrub_env` sets.
  - Failing case, seen in the recorded policy: `.claude/settings.json` with `"env": {"PATH": "/usr/bin", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_ALLOW_PROTOCOL": ""}` starts the leaf with all three names set to `mode: "deny"`.
  - With `GIT_CONFIG_GLOBAL` unset, git falls back to `~/.gitconfig`, which is deliberately not denied (`template/src/pdca_harness/leaf_confine.py:137`). That is the exposure for which the driver refuses a git older than 2.32. Losing `GIT_ALLOW_PROTOCOL` also lifts the block on git transports.
  - The sandbox still limits the damage, and I did not reach a credential this way. But criterion (c) says these names are not denied, while (b) says every `env` name is, and the code settles that conflict silently.
  - Suggested fix: refuse the scrub keys and `PATH` in the tracked `env`, as `_TRACKED_ENV_REFUSED` (`publisher_confine.py:627`) already does for `HOME`, and add a test cell.

- NEEDS-HUMAN [human] — **Enforcement by the real CLI is still unproven for this patch (toolchain limit, not a refutation).** C4 uses a recording script and a patched host check (`template/tests/test_publisher_leaf_sandbox.py:131`), so it shows only that the policy is written and handed over.
  - I ran the installed Claude Code 2.1.358 with a dummy key against a local stub API. It started normally with a policy the production code had built.
  - Its command sandbox could not start inside mine (`listen EPERM` on its socket), so I saw no denied variable or refused write. The hands-on check the brief asks for at sign-off is still owed.

## Attempted, could not refute

- **Red→green.** I re-ran `tests.test_publisher_leaf_sandbox` on the patched tree: 73 tests, all passing. I did not re-run the red leg. In the frozen `gate-logs/C4-verify.log` it has no import errors, and its failures are about missing behaviour (no `--settings`, leaf started when it should be refused, planted `stack-base` pushed). The tests go through `leaves.run_publish` and `publish.publish`.
- **Code outside the sandbox through the target copy.** The launch combines `--setting-sources project` with `--add-dir <copy>` (`template/src/pdca_harness/leaves.py:8420`), so agents and skills in the target or the patch do load; I saw both listed.
  - A planted agent's hook ran with the dummy secret in its environment only when the copy itself was marked as trusted. The real copy has a fresh random path, so the CLI skipped the hook. It also ignored plugin settings and settings hooks in the copy, and refused a skill with hooks in headless mode.
  - The instance's own `publisher` agent won over a planted one of the same name. The stock agent has no Agent or Skill tool.
  - So this rests on the CLI's trust check, not on the harness, and `docs/03-plan.md:599` does not mention it.
- **Carry-forward items 1 to 5.** The planted file, the moved bundle and the swapped root are caught, also after a killed driver. Write denies are literal paths. `_covers` handles `/*`. Object values in `env` are refused. For a path over 200 characters, `_claude_project_folders` found the folder the CLI really made.
- **`--add-dir` in the configured argv.** The publisher does not use the builder's separate check for it, but the shared screen refuses it, and a test covers that.

<!-- pdca:leaf-complete -->
