# Adversarial review: issue 957 (the STOP guard reads shell lines with bashwalker)

Method: I re-ran the bundle test at `$PDCA_TARGET`. The patched hook and the base hook (`git show HEAD:template/.claude/hooks/builder_guard.py`) both ran under the instance `.venv`, which has bashwalker 0.2.1, tree-sitter 0.27.0 and tree-sitter-bash 0.25.1. I fed both hooks about 90 bash forms in `--command` and JSON mode, and I fed realistic arguments through the real `guard.shim_env` shim. Each verdict below is base → patched, as observed.

- NEEDS-HUMAN [human] — **The patch now allows lines that run `gh pr merge` or `gh pr ready` and that the base hook blocked.** Observed exit codes, base → patched, the same in JSON (PreToolUse) mode:
  - `bash <<'EOF'⏎gh pr merge 5⏎EOF`: 2 → 0.
  - `sh -s <<EOF⏎gh pr ready 5⏎EOF`: 2 → 0.
  - `sh -c "gh pr $(echo merge) 5"`: 2 → 0.
  - `bash -c "gh pr merge $(echo 5)"`: 2 → 0.

  In each one, bash really runs `gh pr merge` or `gh pr ready`. The third is the exact `gh pr $(echo ready)` case that the substitution rule exists for (`template/.claude/hooks/builder_guard.py:52-53`), only wrapped in `sh -c "…"`.

  There are two causes. First, `_substituted_gh_pr` (`builder_guard.py:132-137`) needs `gh` and `pr` as two adjacent words. Inside a single `-c` word they are not, although the base hook's `\bgh\s+pr\b` matched them in the segment text. Second, a here-doc fed to a shell is judged nowhere, although the walker reports it as `Stdin(kind='literal', value='gh pr merge 5\n')`.

  Claude builders and publishers get no `gh` shim (`template/src/pdca_harness/leaves.py:5523`, `:7933`), so for them this hook is the only local layer. This breaks three claims:
  - `docs/design/adr/0024-pinned-shell-parser-for-the-stop-guard.md:81`: "Otherwise, what the guard blocks is unchanged".
  - The brief's "no new policy".
  - The test's `UNCHANGED` table (`template/tests/test_guard_parser.py:81-91`), which pins none of these four lines, so the gate cannot see the loosening.

  The human must choose one of two options. Either accept this until #898, then correct ADR line 81 and add these four lines with their new verdict 0 to `UNCHANGED`. Or fail closed now on lines that name `gh` (for example: `gh pr` plus a substitution inside any one word's text, or a shell whose literal stdin names `gh`). The second option is new policy that the brief assigns to #898.

- NEEDS-HUMAN [human] — **The shim now refuses any `gh` call whose arguments total more than 8 KiB.** I ran `gh issue comment 5 --body "<9000 × x>"` through the real `guard.shim_env` with a fake `gh`. Result: rc 2, the fake `gh` never ran, and stderr says "bashwalker refused it: input over 8 KiB". On the base, the same call runs.

  The shim quotes every argument (`template/src/pdca_harness/guard.py:44-58`), and each `'` becomes four bytes, so the real limit is below 8 KiB of raw text. Criterion (6) introduced the quoting so that an ordinary call from a non-claude leaf is not refused, but no quoting can fix size. A real fix needs the `--argv` mode (#898) or a shim path that does not depend on size. That is a scope call.

  Also, the advice in `_UNREADABLE_MSG` (`builder_guard.py:80-85`: "no line continuation, no `<<-` here-doc…") is wrong for this cause.

- NEEDS-HUMAN [human] — **On a Windows instance, every `gh` call of a claude builder or publisher is blocked.** Interpreter discovery only knows `.venv/bin/python3`: see `guard.py:114` and `builder_guard.py:185` and `:188`. The documented Windows install (`template/scripts/install.ps1:13-14`, `template/README.md.jinja:25`) creates `.venv\Scripts\python.exe`. A hook started by a system `python3` without bashwalker therefore finds no interpreter and blocks every `gh` line. Its message then says to run `make install`, which these users do not use.

  This fails closed, so it is not a safety problem. Whether Windows leaves are in scope is a human decision: `docs/03-plan.md:622` says no native Windows run is tested.

- NEEDS-HUMAN [human] — P3 (a follow-up issue is enough). **The "names `gh`" check looks only at the raw text** (`builder_guard.py:140-143`). For `g\⏎h pr merge 5`, the walker reports the command word with text `gh`, not literal, and untrusted `backslash-newline`. The hook records "not literal", skips `_forbidden` (`:157-160`), finds no `\bgh\b` in the raw text, and exits 0. Bash runs `gh pr merge 5`.

  The base hook also exits 0, so this is not a regression. But it contradicts the brief's invariant that "anything the guard cannot read with certainty is blocked when it may be `gh`". A model that is only confused is unlikely to write it. Also counting a walker word whose text is `gh` would close it. That would be stricter than the brief's literal rule, which is why I tag it `[human]`.

- P3, not escalated. `docs/10-upgrading-an-instance.md:92-95` says "Step 4's `make install` is required". Step 4 runs in the upgrade worktree (`:68`, `:79`), and that worktree's `.venv` is not the live checkout's. Followed word for word, the procedure leaves the live `.venv` without bashwalker, so every `gh` call is blocked until someone runs `make install` in the live checkout. The hook's own message points there, but the doc does not.

- P3, not escalated. The `bashwalker==0.2.1` pin is copied by hand into `.github/workflows/render-check.yml:44`. If only `template/pyproject.toml.jinja` is bumped, CI tests the generated slice with a different bashwalker than the one instances install, and no check notices.

- **I tried to refute the evidence and could not:**
  - **Red→green:** I re-ran the bundle test on the patched tree: 19 tests OK. `gate-logs/C4-verify.log` shows the red leg with 36 subtest failures. They cover the quoted-merge cell, the `\⏎` and over-8-KiB lines, the missing parser, interpreter discovery, `[]` and non-string stdin, and the shim cells.
  - **Production path:** the test drives the real hook file as a subprocess, plus the real `shim_env` and `leaves._invoke` (`test_guard_parser.py:101`, `:256`, `:343`). It does not test a copy.
  - **Exit codes:** I tried `[]`, `{"command":5}`, a parser that raises, non-UTF-8 argv through the shim, a `PDCA_GUARD_PYTHON` that is not executable, and an interpreter without the parser. The hook always exited 0 or 2.
  - **Bash forms that are now blocked and were not:** `case`, `if`, `for`, `until`, `select`, functions, `( )`, `{ }`, `!`, `coproc`, `<(…)`, `time -p`, `command`/`builtin`, `FOO=1`, `PATH=…` prefixes, and quoted verbs (`'merge'`, `$'merge'`).
  - **Two weak assertions, not blocking:**
    - `:298`, `assertLessEqual(len(starts), 1)`, also passes with zero starts. Other cells prove the re-run happens.
    - `:388` compares the fake `gh`'s argv, which `exec "{gh}" "$@"` delivers whatever line the hook read. So it proves the call was allowed, not that the hook read the same words. The `gh pr merge 5` → 2 cell covers the direction that matters for safety.
<!-- pdca:leaf-complete -->
