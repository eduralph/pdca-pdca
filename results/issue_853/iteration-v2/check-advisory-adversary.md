# Adversarial review: issue 853

**Result: leg 2 of the fix is refuted. The test evidence holds, and I could not break leg 1's scrub on a default path.** The guard passes commands that land work on `main` or call `gh pr merge`. The brief says these must be blocked (its fail-closed rule at `brief.md:35`). Reproduced with real `gh` 2.103.3 and real git 2.53.0, using a local bare remote and localhost.

## Refutations

- NEEDS-HUMAN [impl] — `template/.claude/hooks/builder_guard.py:598-609`: a flag with a value placed before the `gh` verb hides the verb, so `gh -X PUT api repos/o/r/pulls/5/merge` passes. `_gh_positionals` only knows that `-R` / `--repo` take a value, so it reads `PUT` as the verb. Real `gh` skips any such flag and still runs the command. These all exit 0 on `--command`; the first and fifth were also run on `--argv` (the shim's mode) and exit 0, and the rest use the same function:
  - `gh -X PUT api …` and `gh --method PUT api …`: real `gh` sent `Put "https://127.0.0.1/api/v3/repos/o/r/pulls/5/merge"` (refused only because nothing listens there).
  - `gh --body x pr merge 5`, `gh pr --body x merge 5` and `gh pr -b x merge 5`: real `gh` sent the GraphQL POST.
  - `gh --org o secret set X`: real `gh` resolved `secret set` (shown with `--help`).
  - `gh --title x release create v1`, `gh --title t pr edit 5 --base main` and `gh --body x pr review 5 --approve`: guard verdict only, not run on real `gh`.

  The test table only has `-R` / `--repo` before a verb (`template/tests/test_guard_shim.py:122,125`), so the gates could not catch this. The simplest fix is to refuse any flag before the verb other than `-R` / `--repo`, at both the verb and the sub-verb position.
- NEEDS-HUMAN [impl] — `template/.claude/hooks/builder_guard.py:767-768,939-941`: `git` itself can run a nested `git push`, and the guard stops reading at a known verb. Each case below gave hook exit 0 and shim exit 0, and moved `main` on the bare remote (a control command left it alone):
  - `git rebase -x 'git push origin fix:main' HEAD~1`
  - `git bisect start HEAD HEAD~2 && git bisect run git push origin fix:main`
  - `git filter-branch -f --tree-filter 'git push origin fix:main' HEAD~1..HEAD`

  `git ls-remote --upload-pack='git push origin fix:main;' .` and `git archive --exec=… --remote=. HEAD` also moved it, though the command itself exited 128. The shim cannot see these because the inner `git` is a separate call that never goes through it; the shim's exit code only reports the outer command. The docstring at `:35-36` says "Any later word that names `gh`, `git` or a shell is judged as a command too". That is false for this case, and the residual list at `:42-45` does not name it. `git submodule foreach` has the same guard verdict (exit 0); I did not run it.
- NEEDS-HUMAN [impl] — `template/.claude/hooks/builder_guard.py:114-115,717`: config or environment that runs a command is not blocked, though `alias.*` is blocked and has the same power. Hook exit 0, and `main` moved on the bare remote, for:
  - `git -c core.fsmonitor='git push origin fix:main;' status`
  - `git -c diff.external='…' diff HEAD~1`
  - `git -c core.editor='…' commit --allow-empty --amend`
  - `GIT_EXTERNAL_DIFF='…' git diff HEAD~1`
  - `GIT_EDITOR='…' git commit --allow-empty --amend`
  - `GIT_SEQUENCE_EDITOR='…' git rebase -i HEAD~1`

  `git config core.fsmonitor '…'` also exits 0, which would make this last across later commands (guard verdict only, not run). None of this is in the docstring's residual list.
- NEEDS-HUMAN [impl] — `template/.claude/hooks/builder_guard.py:73,631`: `gh pr create --title x` and `gh pr create --draft=false --title x` both exit 0, so a leaf can open a PR that is ready from the start. That has the same effect as the `gh pr ready` this guard blocks. The guard's own message says a leaf may open "a DRAFT PR" (`:150`), and the brief only allows draft creation (`brief.md:33,35`). Fix: require `--draft` on `gh pr create`.
- NEEDS-HUMAN [impl] — `template/.claude/hooks/builder_guard.py:69-82,132`: the rules are a list of known bad verbs, so the brief's fail-closed rule (`brief.md:35`) has gaps. All exit 0:
  - `gh workflow run docs.yml`, which starts a run on the host; this repo has `workflow_dispatch` workflows (`.github/workflows/docs.yml:16`).
  - `gh ssh-key add k.pub`, which adds a lasting credential to the account.
  - `gh extension install o/gh-x`, which adds code that `gh` will run.
  - `git push origin --tags`, while `gh release` is blocked.
  - `ash -c '…'`, `fish -c '…'` and `tcsh -c '…'`, because `_SHELLS` lists only five shells.

  `flock /tmp/l -c 'git push origin HEAD:main'` also exits 0, although the docstring names `flock` as a wrapper it cannot be hidden behind (`:36-37`). Whether the list should become an allow-list is a design choice; adding these entries is not.
- NEEDS-HUMAN [human] — `brief.md:11`, `template/src/pdca_harness/leaves.py:4730-4755`: the threat grade understates what is left. It says an injected model "must now deliberately re-point at the operator's absolute paths". Two routes need no path at all:
  - **Undoing the scrub:** `unset GH_CONFIG_DIR; gh pr create --draft --title x` and `unset GIT_ALLOW_PROTOCOL GIT_SSH_COMMAND; git push https://github.com/o/r HEAD:fix` both pass the guard. I only checked the guard's verdict on these. From how `gh` finds its config, the first would fall back to the operator's normal login, which on this machine is a keyring login with `repo` and `workflow` scopes.
  - **Reading the parent's environment:** the harness process still holds an exported `GH_TOKEN`, and `/proc/$PPID/environ` is readable by the same user. A small stand-in parent and child showed `own env: absent` next to `GH_TOKEN=fake-sentinel`. This was not run through `run_publish`.

  This fits the brief's "vendor sandbox follow-up", so it does not break the slice as scoped. The human accepting that grade should know the bar is one `unset`, not knowledge of the operator's paths.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:4766`, `template/agents/publisher.md.jinja:67`, `template/src/pdca_harness/publish.py:757`: the prompt tells the leaf its copy's HEAD "is the base the driver will commit onto". That is false when the primary's `origin/main` is stale, because the copy uses the ref with no fetch, as the brief asks, and `publish` fetches first (`publish.py:298`) and then checks out the newer commit. The leaf can then cite line numbers from an older base. Say "the base as last fetched" instead.

## The evidence and the verdict

- `check-gates.json:44-53`: C5 shows `pass`, but its log says "patch adds no new test file — nothing to assert". It checked nothing, so it should not count as support. Looking directly, the tests do use production code: `HOOK` is the real hook file (`test_guard_shim.py:23`), and the real-spawn tests go through `run_publish` and the real `_invoke`.
- `check-gates.json:3`: `overall: pass` is correct for the gates, but they only test the spellings the builder listed. None of the bypasses above appear in `test_guard_shim.py`. Green means the listed spellings work, not that leg 2's fail-closed rule holds.

## Attempted and could not refute

- **Red to green:** I rebuilt the base tree with only the two test files patched and got 60 tests, 290 failures and 2 errors, matching the C4 log's failure count (264 + 26). With the fix, all 60 pass. Failures are mostly real assertions such as `0 != 2` and `'GH_TOKEN' unexpectedly found`. I re-ran only these two test files, not T2 or T3.
- **Tautology:** the `.netrc` test uses a real local HTTP server and first proves the fixture can log in, so it would fail if the scrub broke.
- **Leg 1 by reading the code:** `_invoke` drops the keys on both the interactive and headless paths, and the memory cap uses `systemd-run --scope`, which keeps the caller's environment. No other code spawns the publisher. `commit_base_ref` gives the same ref as the code it replaced, and matches `_publish_stacked` for `Onto branch`. A list-valued `auth_env` in `pdca.toml` becomes a tuple in `families.resolve`, so it does not crash. Python 3.11 is the minimum, so `ignore_cleanup_errors` is safe.
- **Guard parsing:** about 50 more spellings were blocked correctly, including assignments, wrappers, quoting tricks, brace and glob forms, `$'…'`, subshells, functions, `sh -c`, `eval`, `env -S`, piped and heredoc shells, and `xargs`. The carry-forward cases I retried are fixed: the apostrophe in a comment, a literal backtick in a commit message, and spaces in paths.

## Problem during this review

- NEEDS-HUMAN [human] — I made a mistake: real `gh` and `git` commands ran with the operator's login, by accident. A line reading `EOF` in my test table ended a shell heredoc early, so table entries meant only for the guard's text check were executed. What happened:
  - **Reached GitHub:** 13 requests went to `api.github.com`, and all returned 404. They were `gh api` calls to the nonsense path `x` (most of them PUT) and GETs of `repos/o/r`, which does not exist. Two of them carried a fake token rather than the real login.
  - **Failed before any request:** `gh pr merge 5`, `gh secret set X`, `gh pr comment` and every `git push` failed with "not a git repository". The one `gh pr create --draft --title x` that ran stopped with a usage error, so it opened no PR. `gh --repo o/r -- pr merge 5` failed with "unknown flag".
  - **Never ran:** the script hung on `git stripspace`. I confirmed the shell was mine and stopped it, so the lines after that never ran, including `docker run img …` and the `gh pr create` lines that followed. No `img` image or container exists.
  - **Checked afterwards:** the account's event list shows nothing new since 18:45 UTC, about 25 minutes before this happened. `patch.diff` still reverses cleanly on `$PDCA_TARGET`, so the target is unchanged. I used the login on purpose only for read-only checks: `gh auth status`, the event list and `repos/o/r`.
  - **Left behind:** a few `pdca-guard-*` shim directories in `/tmp`, outside the sandbox, from running `guard.shim_env` and the tests before I pointed `TMPDIR` at the sandbox. Later runs used the sandbox. I did not delete them, and the code leaves them to the OS cleaner.

  This does not affect the findings. No action is needed unless you want to look through your GitHub audit log for those 404s.

<!-- pdca:leaf-complete -->
