# Adversarial review: publisher sandbox (issue #1334, round 6)

The main claim stands: I could not refute the four round-5 fixes or the red→green evidence. Three
points are left. One is a missed deny shape, one is a docs sentence that is not true, and one is
the live evidence that is still owed.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/publisher_confine.py:946`: an operator deny of the
  form `Read(<name>/**)` that covers the bundle does not stop the leaf. `_read_patterns` adds the
  any-depth `**/` only when the rule has no slash. Claude Code's permissions page ("How deep a
  pattern matches") says a deny with one directory before `/**` also matches at any depth under the
  cwd.
  **Failing cases**, run through `leaves.run_publish` with the test file's own fixtures:
  `Read(issue_1/**)` in `~/.claude/settings.json` or in `.claude/settings.local.json` starts the
  leaf, while `Read(issue_1)` and `Read(**/issue_1/**)` are refused. With
  `bundle_root = "work/results"`, `Read(results/**)` starts it too, while `Read(results)` is refused.
  The rule is carried into the policy, so by that documentation the Read tool cannot open the
  bundle. The brief's Cases line wants (f) here, naming the path and the rule. The effect is a
  wasted session with no reason given, not a leak. Treat `<one name>/**` like a bare name, and add
  both rows to the cell at `template/tests/test_publisher_leaf_sandbox.py:1107`.

- NEEDS-HUMAN [impl] — `docs/03-plan.md:874`: "Three things do that" is not a complete list of how
  the leaf's commands can reach a domain. `--permission-mode auto` is a fourth. The driver accepts
  it for this leaf (`template/src/pdca_harness/leaf_confine.py:1389`), and I confirmed the leaf
  starts with it and with no `network` key in its policy. Claude Code's permission-modes page says
  that under `auto` Claude can name hosts on a sandboxed command, and that a list the classifier
  approves opens those hosts for that command. So with no domain allowed anywhere, a command could
  still send out a file the named list misses, such as `~/.vault-token`, if the classifier agrees.
  Name `auto` in that item. The same pages say `sandbox.network.strictAllowlist: true`, given by
  `--settings`, refuses such a host list. Setting it would be a policy choice outside this brief;
  the defect here is the sentence.

- NEEDS-HUMAN [human] — `template/tests/test_publisher_leaf_sandbox.py:1761`: nothing in this round
  shows that Claude Code enforces the policy. `RealClaudePublisher` is the one skipped cell in
  `gate-logs/C4-verify.log` (116 run, 1 skipped), and I did not run it: it needs a login and makes
  model calls. The C4 pass shows only that the policy is written and handed over. The live run
  (`PDCA_TEST_LIVE_SANDBOX=1`) and one interactive publish on this instance are still owed at
  sign-off, as the brief says.

## Minor, no action asked

- `template/src/pdca_harness/leaf_confine.py:912`: replacing the `os.X_OK` test with "exists" breaks
  no cell. A `NESTED` row (`template/tests/test_publisher_leaf_sandbox.py:734`) where `objects` is a
  plain file would catch it. The code itself is right.
- `template/src/pdca_harness/leaf_confine.py:1806`: dropping `if root is not None`, which keeps the
  new exception screen off the Do builder, breaks no cell in the publisher or the builder test file.

## Tried, and could not refute

- **Red→green.** On a scratch copy of the base, 112 of the 116 new tests do not pass: 111 fail on
  assertions with no import error, and the live one is skipped. The 4 that pass are green before the
  fix for a stated or evident reason (the CLI keeps its keys, the Check-leaf policy, the old-git
  refusal, the stub). On the target, 115 pass and 1 is skipped. The tests drive the production
  `leaves.run_publish`, not a copy, and the target tree matches `patch.diff`.
- **Exception rules** (round 5, point 1). Both option spellings, `--opt=V`, comma and blank lists,
  odd blanks, `./!` and tool-name patterns are all refused, and doctor gives the same reason.
  `Read(.//!x)` passes, but it does not open with `!` once the `./` is gone. The docs' account of
  Claude Code's own `!` rule matches the vendor page.
- **Git directory discovery** (round 5, point 2). In 1,500 generated `.git` layouts inside a linked
  worktree (`HEAD`, `HEAD` links, `commondir`, `.git` files), compared with real git 2.53.0, git
  never used a directory that the harness missed.
- **Guards without a cell** (round 5, point 3). Removing either half of the check in `_leads_inside`
  now fails a cell. So does undoing the `HEAD` link fix, or removing the tracked-settings exception
  check.
- **Scale and odd names.** About 400 bundles, 3,000 project folders and 500 root files build a
  policy in 0.24 s. Looping and dangling links, a FIFO, a directory without permissions, and
  parentheses or a line break in a name caused no crash and no refusal.

<!-- pdca:leaf-complete -->
