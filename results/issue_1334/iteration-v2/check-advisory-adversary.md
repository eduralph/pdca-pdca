# Adversarial review: issue_1334

I could not refute the approach or the five carry-forward points. I found one fail-open input,
three tested-by-nothing refusals, and one thing that stays unproven here.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/publisher_confine.py:881` (`_globbed`), used at
  `:874`, with the path written at `:1023-1024`: **a name that is not valid UTF-8 is listed as
  denied but is not denied, and the leaf starts.** Criterion (h) wants every entry denied by name,
  and a path that can't be denied should refuse the leaf (f). `_globbed` only looks for glob
  characters.
  - Failing case: put a file named `caf\xe9.sh` (Latin-1) in the instance root, in `results/` or
    in the bundle. `run_publish` starts the leaf with no refusal line. The policy holds
    `…/caf\udce9.sh`, a lone surrogate. Python finds all three files under those strings.
    `node` reading the same JSON finds none, because it encodes the surrogate as `EF BF BD`.
  - The `Edit(...)` rule carries the same string, so the file-tool deny misses too.
  - Limit: shown with `node`, not with Claude Code itself, which could not run here.
  - Severity: low, since such names are rare. Fix: refuse in `_globbed` when a path holds a
    surrogate, on every platform, and add a cell.

- NEEDS-HUMAN [impl] — `template/tests/test_publisher_leaf_sandbox.py`: **three refusals have no
  cell**, the same class as sign-off point 4. I removed each in a copy. The whole file stayed
  green, and a publish that was refused before then started:
  - `publisher_confine.py:954` (`_as_applied`): an operator deny `Read(~/lnk/**)`, where `~/lnk`
    links to the instance root.
  - `leaf_confine.py:1408` (the `path.replace("\\", "")` spelling): a tracked allow rule
    `Edit(\~/bin/**)`.
  - `leaf_confine.py:1052` (the `i` flag of `_EDIT_RULE`): a tracked allow rule `edit(~/bin/**)`.
  - Also untested, in the other direction: `publisher_confine.py:960` (`given_back`). Without it, an
    operator `denyRead` above the instance with an `allowRead` for the instance is refused wrongly.
  - The shipped code handles all four correctly. Low severity: add the cells if there is another round.

- NEEDS-HUMAN [human] — `template/tests/test_publisher_leaf_sandbox.py:1149`
  (`RealClaudePublisher`): **that Claude Code enforces this policy is still unproven.** The green
  leg of C4 reports `OK (skipped=1)` (`gate-logs/C4-verify.log:76`), and a skip is no evidence.
  I could not run it: nested user namespaces are blocked in my sandbox and I have no login. So
  my verdict covers only the harness's half. The brief lists two things as owed at this sign-off:
  the live run (`PDCA_TEST_LIVE_SANDBOX=1`) and one interactive publish on this instance.

## Attempted, could not refute

- **Red→green.** I re-ran the new file on two copies of the target. Without the fix: 81 tests, 258
  failures, no errors. With it: 81 pass, 1 skipped. That matches the C4 log. The cells drive the real
  `leaves.run_publish` and read what a spawned script recorded.
- **Weak tests.** I made 29 mutations of the new code and 21 were caught. Four of the eight
  survivors are listed above. The other four are `leaf_confine.py` path-normalising or no-home
  details and an equivalent guard in `open_up`.
- **Sign-off point 1, `Edit(...)` rules** (`leaf_confine.py:1398`). I tried about 30 spellings:
  escapes, `..` after a glob, unclosed parentheses, `${HOME}`, comma and blank lists. The CLI's own
  schema text (2.1.358) says only `Edit(...)` allow rules merge into the write paths.
  `Edit(file_path:~/bin/**)` passes the screen, but the CLI's text describes that
  `Tool(param:value)` form for deny and ask rules only.
- **Sign-off points 2 to 5.** The `WebFetch(domain:…)` text is in docs 03. Removing the
  linked-text refusal, `CLAUDE_CONFIG_DIR`, `KUBECONFIG` or the credential-path names now breaks
  tests. The live `/proc` step needs an observed denial or a control that finds the value.
- **Hosts with no sandbox tools, such as a plain CI runner.** The gates ran on a host that has them. I ran
  the 65 affected test files with no `bwrap` or `socat` on `PATH`, before and after the fix. Both
  legs fail the same two cells, which the brief already names as sandbox artefacts. No regression.
- **Scale.** With about 390 bundles the policy has 401 write denies, is 63 KB, and publish takes 0.1 s.
  Whether the CLI accepts that many is part of the live check.
- **Headless and memory-capped launches.** Every variable the script received was either withheld
  or on the keep-list.
- **Moved code.** Every function, class and constant `leaves.py` defined before still resolves there.

<!-- pdca:leaf-complete -->
