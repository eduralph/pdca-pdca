# Adversarial review: issue 957 (the guard reads shell lines with bashwalker)

Advisory only. All cited lines are in `$PDCA_TARGET`: base `e9affbb` with the patch applied. I ran the patched hook under the instance's `.venv` interpreter, which has bashwalker 0.2.1. For base verdicts I ran `git show HEAD:template/.claude/hooks/builder_guard.py` under `python3 -I`. "base → patched" below means the exit codes of those two runs.

## Refutations

- NEEDS-HUMAN [human] — **New false allows: `gh pr ready|merge` inside a shell-runner script that has a separator.** `template/.claude/hooks/builder_guard.py:157-172` judges only the invocations bashwalker reports. bashwalker does not report a `bash -c` script or an `eval` argument as an invocation, and does not mark it untrusted, because it leaves "what a command may do" to the caller. Today's splitter cut such a script on `;`/`&&` and caught the second half. All of these walk with `untrusted=[]` and go from blocked to allowed (base → patched):
  - `timeout 60 bash -c 'git push && gh pr ready 5'`: 2 → 0
  - `bash -c 'cd ../target && gh pr merge 5'`: 2 → 0
  - `sh -c "git push origin feat; gh pr ready 5"`: 2 → 0
  - `eval 'x; gh pr merge 5'`: 2 → 0
  - `watch -n 5 'gh pr checks 5 && gh pr merge 5'`: 2 → 0
  - `ssh host 'cd r && gh pr merge 5'`: 2 → 0

  Each one runs `gh pr ready` or `gh pr merge` (the `ssh` one on the remote host). The brief's "unchanged" list, and `UNCHANGED` in `template/tests/test_guard_parser.py:83-84`, include only the form without a separator, `bash -c 'gh pr merge 5'`, which passes on both legs. So no test cell showed this class changing verdict. That makes the ADR's "Otherwise, what the guard blocks is unchanged" (`docs/design/adr/0024-pinned-shell-parser-for-the-stop-guard.md:81`) false for it. The brief puts "`sh -c` / `eval` look-through" in #898. But if this patch ships before #898, it opens a STOP-discipline gap that `main` does not have today. The human needs to choose one:
  - block a shell-runner invocation whose script text names `gh` now (pulls part of #898 forward and changes the `UNCHANGED` cell), or
  - make sure #957 is not released without #898.

  Either way, ADR line 81 should be corrected, and these cells recorded as known verdict changes.

- NEEDS-HUMAN [human] — **Over-blocks ordinary lines.** bashwalker 0.2.1 marks inert quoted text that holds `[` followed later by a backtick, `$(` or `${` as untrusted. The reason it gives is `quoted text holding a subscript with a substitution bash may evaluate` (its `_HIDDEN_SUBSCRIPT` rule). Criterion (3), as built at `builder_guard.py:140-145` and `:157`, then blocks the line whenever its raw text matches `\bgh\b`. Concrete cases (base → patched):
  - **Claude hook, the builder's own commit:** `git commit -m 'guard: read gh lines [#957], see `builder_guard.py`'` goes 0 → 2. The usual `git commit -m "$(cat <<'EOF' … - [x] `make test` green … EOF)"` form goes 0 → 2 as well when the message mentions gh.
  - **Claude hook:** `gh issue comment 5 --body '- [x] ran `make test`'` goes 0 → 2.
  - **Through the real `guard.shim_env` with a fake gh:** `gh pr create --draft --title t --body $'## Checklist\n- [x] tests pass\n\nRun `make test` to check.'` goes 0 → 2, and gh never runs. `gh issue create --title t --body 'See [the design](docs/x.md); run `make test`.'` goes 0 → 2.

  That last group is the "ordinary draft PR from a non-claude leaf" that criterion (6) was written to keep passing. A checkbox or link followed by inline code is the normal shape of a PR body. A seeded fuzz of 400 random `--body` values through the shim blocked 52, every one for this reason. The shim's test bodies (`test_guard_parser.py:400-409`) contain no `[`, so the suite cannot see the problem, and the brief's 0.2.1 recheck covered only its own cells. The rewrite hint in `_UNREADABLE_MSG` (`builder_guard.py:80-83`: no continuation, no `<<-`, the command name written literally) gives the model no rewrite that clears the block, so a build can stall on it. Fixing this needs a policy choice that is not the builder's to make:
  - ignore walker reasons that only concern quoted text,
  - decide "names gh" from the walker's words rather than the raw text,
  - bring #898's `--argv` forward for the shim, or
  - change the rule upstream in bashwalker.

- NEEDS-HUMAN [human] — **The shim now refuses any `gh` call whose quoted arguments add up to more than 8 KiB.** The shim rebuilds a shell line from its arguments (`template/src/pdca_harness/guard.py:46-58`), and bashwalker refuses input over 8 KiB before parsing it. Through the real shim:
  - `gh issue comment 5 --body "<9000 × x>"` exits 2 with `bashwalker refused it: input over 8 KiB`, and gh does not run.
  - `gh pr create --draft` with 1,500 `--label=a` arguments is refused the same way.

  Both run on base. The driver's own publish step uses `--body-file` (`template/src/pdca_harness/publish.py:374`), so only a leaf's own direct `gh` calls are affected. I'd rate this P3. It cannot be fixed inside `--command` mode because it needs #898's `--argv`, so it should be recorded as a known limit or tracked as a follow-up.

- NEEDS-HUMAN [human] — **The interpreter lookup only knows the POSIX venv layout.** `builder_guard.py:191,194` and `guard.py:114` look only for `.venv/bin/python3`, but `template/scripts/install.ps1:14` builds `.venv\Scripts\`. On a native-Windows instance whose `python3` lacks bashwalker, the hook can never find the parser. Every builder and publisher `gh` call is then blocked, and the message says "make install", which is not the Windows command. The docs already send the flow to WSL2 (`docs/11-troubleshooting.md:282-284`), so this is P3: the question is whether native Windows is still a target.

## What I tried and could not refute

- **Red→green evidence:**
  - `template/tests/test_guard_parser.py` re-run at the target: 20/20 green on 0.2.1.
  - The frozen red leg (`gate-logs/C4-verify.log`) fails 44 subtests on verdicts, stderr text and pins, not on import errors.
  - The 4 tests that pass on both legs are the ones you'd expect: `UNCHANGED`, ParserMissing's non-gh lines, the Python 3.8 `ast.parse` check, and the shim blocking `gh pr merge`.
  - The tests run the real hook file, the real `guard.shim_env` and the real `leaves._invoke`, not copies.
- **Only 0 or 2:** I tried non-object JSON, a command that is not a string, a parser that raises inside `walk`, a non-executable `PDCA_GUARD_PYTHON`, and a re-run interpreter that lacks the parser. Each exits 0 or 2. The re-run starts exactly once (the test now asserts `== 1`, so the iteration-1 finding is fixed). `os._exit` (`builder_guard.py:297`) keeps the verdict even if flushing stderr fails.
- **Reading forms, all blocked as they should be:** `"g"h`, `\gh`, `command -p gh`, `time -p gh`, `timeout "$T" gh` (non-literal word), `command "$o" gh`, a subshell, a brace group, a function body, `if`/`for` bodies, `! gh …`, `… &`, `tee >(gh pr merge 5)`, `GH_REPO=o/r gh pr merge 5`, `gh pr merge${IFS}5`, and `gh pr "${V:-$(echo merge)}" 5`.
- **`$'\x67h' pr merge 5`** is allowed, but on both legs. The walker marks the word non-literal, and the raw text never contains `gh`. Writing it takes deliberate obfuscation, which is outside the confused-model threat model, so it is not a regression.
- **`X=$(echo merge) gh pr $X 5`** goes 2 → 0, but this is not a false allow. Bash expands `$X` before the prefix assignment takes effect, so gh never receives `merge`.
- **Shim quoting:** across 400 fuzzed bodies containing `'`, `'\''`, `\`, `\⏎`, `$(`, `${`, backticks, CR, tabs, `<<-` and empty arguments, gh received exactly the argv it was given in every case the walker did not refuse.
- **Python 3.8:** there is no 3.8 interpreter in this sandbox, so I checked by reading only. `from __future__ import annotations` turns every annotation into a string, including the module-level `_line: str | None` (`:99`). I saw no runtime API newer than 3.8.
- **ADR number:** the new ADR is 0024, not the brief's 0022, because 0022 and 0023 already exist (`docs/design/adr/README.md:78-79`). The test finds the superseding ADR by its frontmatter, so this deviation is correct.

## Reviewer environment note

One of my probe commands had a heredoc whose delimiter appeared inside the probe text, so a few stray lines ran in the target checkout. One of them was `git commit -m "gh pr merge"`. It failed with "no changes added to commit": nothing was staged, HEAD is still `e9affbb`, and `git status` shows the same 18 entries as before.

<!-- pdca:leaf-complete -->
