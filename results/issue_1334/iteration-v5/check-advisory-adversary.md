# Adversarial review: claude publisher sandbox (issue_1334, iteration 5)

**Result:** one refutation that holds. Round-4 point 3 ("agree with git there, or refuse") is not fully met. There is also one guard with no test, and one open item only a human can close.

- NEEDS-HUMAN [impl] — **Git discovery still disagrees with git when a nested `.git/HEAD` is a symlink, and the main repository is then left writable.** `template/src/pdca_harness/leaf_confine.py:903` reads `HEAD` through `os.path.realpath(head)`, so a link to any file holding `ref: refs/…` counts as a usable git dir. Git 2.53 does not follow that link: it accepts a symlinked `HEAD` only if the link text itself starts with `refs/`, and otherwise goes on to the enclosing repository.
  - **Failing case:** the instance is `ops/instance` inside a linked worktree. `<instance>/.git/` holds `objects/`, `refs/` and `HEAD -> <file containing "ref: refs/heads/x">`. `git rev-parse --git-common-dir` gives `main/.git`. `_repositories` stops at the nested `.git` (`:884`).
  - **Seen through a real `leaves.run_publish` spawn:** the leaf starts, and `main/.git/config` is in neither `denyWrite` nor an `Edit` rule (`publisher_confine.py:854-855`). The result is the same with the nested `.git` one directory above the instance. With no `HEAD` there, the deny is present.
  - **Second effect:** `_operator_settings` (`leaf_confine.py:1010`) uses the same walk. In this case a `credentials.files` deny in the main checkout's `.claude/settings.local.json` is dropped without a word, which is the silent-drop class of rounds 2 to 4.
  - **Why the tests miss it:** `NESTED` (`template/tests/test_publisher_leaf_sandbox.py:718`) has a `HEAD` linked to nothing and one linked to `refs/heads/x`, but none linked to a readable file with valid content. So `docs/03-plan.md:642` ("the git directory that git uses") is not true here.
  - **Fix tried on a scratch copy:** `held = _link_state(head)`. All 112 cells stay green, both effects go away, and a 140-case comparison with real git goes from 1 mismatch to 0. Add the missing `NESTED` row. This layout is rare in practice.

- NEEDS-HUMAN [impl] — **A write-gap guard can be removed without any test failing.** `_leads_inside` (`template/src/pdca_harness/leaf_confine.py:1736`) checks each `Edit(…)` allow path in two ways: as the kernel follows it, and with `..` folded first. The shipped code is correct, but dropping either half leaves the new test file green. This is the "refusals without a cell" class sent back in rounds 2, 3 and 4.
  - **Kernel half removed:** tracked allow `Edit(away/../x)`, with `away` linked to a directory outside the instance, starts the leaf.
  - **Folded half removed:** `Edit(l/../../x)`, with `l` linked to `src/a/b` inside the instance, starts the leaf.
  - Add both to `rules_that_lead_out` (`template/tests/test_publisher_leaf_sandbox.py:243`).

- NEEDS-HUMAN [human] — **Nothing in this round's evidence shows that Claude Code enforces the policy.** `RealClaudePublisher` (`template/tests/test_publisher_leaf_sandbox.py:1708`) is skipped in the C4 green leg (`gate-logs/C4-verify.log`, `OK (skipped=1)`), and I could not run it here (no login). C4 and T3 show only that the policy is written and handed over. The live test and the one interactive publish the brief lists as owed are still owed.

## Attempted and not refuted

- **Red and green.** Reproduced on scratch copies: 112 tests OK (1 skipped) with the fix; 507 failures and no import error without it. That matches the C4 log. The cells spawn through `leaves.run_publish`, not a copy of it.
- **Existing tests.** The edits to `test_leaf_workspace_admission.py` and `test_publish_slice.py` are the fixture changes the brief allows. I found no weakened assertion.
- **Operator denies (round-4 points 1 and 2).** `filesystem.deny` / `ask` in string and object form, `access: "write"`, unknown and empty keys, and an `allowRead` overlapping through `..`, `//`, a relative path or a trailing slash were each carried or refused as the brief asks. `permissions.ask` is not carried, and docs 03 says so.
- **`--allowedTools` screening (round-4 point 4).** `Edit (~/x)`, a tab before the bracket, `--allowedTools=…` and a list with a second `Write(~/x)` are all refused.
- **Other layouts.** A dangling `.claude` is refused. A linked `.claude` and a linked bundle directory start, with the right paths denied.
- **Guard removal.** I removed or altered 82 single guards, one at a time. 61 broke a test and 21 did not. Of the survivors I followed up, only the one above lets a leaf start that should be refused. I did not follow up all 21, and most were run against the new test file only, so another suite may cover them.
- **Not verified:** the comment at `leaf_confine.py` on `_OPERATOR_OTHER_KEYS` that `filesystem.default` "does nothing any more". The installed CLI (2.1.358) still contains the name, and I could not tell from it what the key does.

<!-- pdca:leaf-complete -->
