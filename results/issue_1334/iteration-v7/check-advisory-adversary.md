# Adversarial review: issue 1334, iteration 7

**Verdict: refuted on one point.** This round's fix for `Read(<name>/**)` lets `Read(../**)` through, a deny the code refused before the change. I tried to refute the red→green evidence and the other iteration 6 points and could not.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/publisher_confine.py:947`: an operator deny `Read(../**)` no longer stops the leaf. The new `.removesuffix("/**")` reduces `../**` to `..`. That has no slash, so it is read as "one name" and becomes `<root>/**/../**`, which matches nothing in `_covers` (`:910`).
  - **Failing case:** `{"permissions": {"deny": ["Read(../**)"]}}` in `~/.claude/settings.json` or in `.claude/settings.local.json`. I ran it through `leaves.run_publish` with the test file's own fixture. The leaf STARTS, and the rule is copied verbatim into its policy. `Read(./../**)` does the same.
  - **It is a regression:** with only that `removesuffix` taken out, both rules are REFUSED ("covers the instance root").
  - **It is inconsistent:** on the patched tree `Read(../*)`, `Read(../../**)` and `Read(../instance/**)` are still refused.
  - **Why it matters:** the brief's Cases want (f) for a carried read deny that covers the instance root. docs 03 says the same under "When it is not started". By the harness's own account a `Read(…)` deny also binds the leaf's commands. I did not check what Claude Code itself does with `../**`.
  - **Same cause, but older:** `Read(..)`, `Read(../)`, `Read(.)` and `Read(./.)` start the leaf too, with or without this round's change.
  - **Fix tried on a scratch copy:** do not treat `.` or `..` as a name (`name not in (".", "..")`). All of these are then refused and the 118 cells stay green. No cell holds such a rule today. They belong at `template/tests/test_publisher_leaf_sandbox.py:1116`, for both settings files.

- NEEDS-HUMAN [impl] — `docs/03-plan.md:877-884` (docs only, minor; take it along with the fix above, not worth a round alone): the text on how an unlisted credential file can be sent out covers only domains open to the leaf's *commands*. It does not name the `WebFetch` tool, which is not a sandboxed command. A bare `WebFetch` in the tracked `permissions.allow` or in `--allowedTools` passes the screen (I ran both: the leaf starts). The model could then put what it read with the Read tool into a URL, with no domain open to commands. That the tool runs outside the sandbox is from Claude Code's documented design; I did not test it here.

- NEEDS-HUMAN [human] — `template/tests/test_publisher_leaf_sandbox.py:1794`: there is still no evidence that Claude Code enforces this policy. `RealClaudePublisher` is the one skipped cell in the C4 green leg (`gate-logs/C4-verify.log:81`, `OK (skipped=1)`), and I could not run it (no login in this sandbox). C4's pass shows that the policy is written and handed over, no more. The brief already lists the live run and one interactive publish as owed at this sign-off.

## Attempted, could not refute

- **Red→green.** I re-ran the new test file on scratch copies. With the fix: 118 cells, OK, 1 skipped. On the base: 568 failures and no import error. This matches `gate-logs/C4-verify.log`. The cells drive the production `leaves.run_publish`, not a copy of it.
- **Iteration 6, point 1, as worded.** `Read(issue_1/**)` and `Read(results/**)` with a nested bundle root are refused. Removing the change fails 6 checks.
- **Iteration 6, point 2.** `Read(./!x)`, `Grep(!x)` and `Glob(./!x)` are left out and named. Moving the exception check back after the `tools.append(rule)` branch fails 4 checks.
- **Iteration 6, point 4.** Both guards now have a cell that fails without them: the `os.X_OK` check, and `if root is not None`, which keeps the exception screen off the Do builder.
- **Git directory discovery** (`template/src/pdca_harness/leaf_confine.py:867`). I compared it with the installed git on 17 odd nested `.git` layouts: SHA-256 and over-long `HEAD`s, links, an unreadable `HEAD`, and broken, relative and empty `commondir`s. There was no mismatch. Where git itself fails, the leaf is refused.
- **A second read-blocking key.** The installed Claude Code 2.1.358 also knows `permissions.blockFileToolReadsOutsideWorkingDirectories`. In an operator's file the driver drops it without a word. That is no miss: the CLI's own messages say it counts only in `--settings` at launch, and that a settings file should use `blockReadsOutsideWorkingDirectories`, which the patch carries.
- **Other guards.** I ran 37 mutations of the policy code, and 34 were caught. The three survivors are not worth a round:
  - the 255-byte cut of `HEAD`, which agrees with git in the comparison above;
  - the NFC normalisation of the project folder name;
  - the skip of an empty or NUL `allowRead`.

<!-- pdca:leaf-complete -->
