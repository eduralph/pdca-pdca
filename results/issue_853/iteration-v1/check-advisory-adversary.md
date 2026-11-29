# Adversarial review: issue 853

The red→green proof holds, but the fix does not fully hold. I ran each case below on the patched tree at `$PDCA_TARGET`. "Through the shim" means the real `guard.shim_env` output first on `PATH`, pushing to a local bare repository.

## Refutations

- NEEDS-HUMAN [impl] — `template/.claude/hooks/builder_guard.py:292-302`: `git push` lands on `main` when the destination comes from config rather than a refspec, and this gets past both the hook and the shim. `_git_reason` skips the values of `-c`, and only checks them for a lowercase `alias.` prefix (`:297`). Each of these exited 0 and created or changed refs on the bare remote:
  - `git -c remote.origin.push=HEAD:main push origin` created `refs/heads/main`.
  - `git -c remote.origin.mirror=true push origin` ran a mirror push (branches `fix/x` and `side` both arrived), although `--mirror` is on the block list.
  - `git -c ALIAS.p=push p origin HEAD:main` created `main`, because git config section names ignore case.
  - `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.p GIT_CONFIG_VALUE_0=push git p origin HEAD:main` created `main`.
  - `git config alias.p push; git p origin HEAD:main` created `main`.
  The brief names `git -c k=v push` as a form to cover, and its fail-closed rule says a spelling that can land work on a base is blocked. `test_guard_shim.py:53` pins only the lowercase inline alias.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/guard.py:36`: the shim flattens its arguments with `"{tool} $*"`, so the guard re-parses a line whose quoting is gone. That breaks the guard in both directions:
  - **Missed block:** `gh api -H "a'b" -X PUT -H "c'd" repos/o/r/pulls/5/merge` exited 0 and reached the (fake) real `gh` with `-X PUT`. The two apostrophes merge everything between them into one word. For a non-Claude leaf the shim is the only guard, so an injected model can write through `gh api` here.
  - **False block:** `git commit -m "Block bypasses\n\ngit push origin main is now refused"` and `git commit -m "refuse; gh secret set too"` both exit 2, though neither pushes or runs `gh`. The hook allows the same quoted text (`test_guard_shim.py` `_MUST_ALLOW`), so the "one rule set" claim does not hold for the new `git` shim.
  - **Why the tests miss it:** the must-block and must-allow tables (`test_guard_shim.py:214`) and the same-verdict test (`:231`) only use `--command` or the JSON hook, with quoting intact. None of them goes through `$*` with a quoted argument.
  - **Possible fix:** pass the argument list to the guard and judge it directly.

- NEEDS-HUMAN [impl] — `template/.claude/hooks/builder_guard.py:117-130`: this is a regression from the old hook. `shlex` treats an apostrophe in a comment as opening a quote, so a command between two such comments disappears into one word. `# don't do this\ngh pr merge 5\n# isn't it` exits 2 on the old hook and 0 on the new one. The same happens with `git push origin HEAD:main` in that position, and with `echo $'it\'s' ; gh pr merge 5 #'` (old 2, new 0). A comment in a multi-line Bash call is ordinary model output, so this can hit a confused model, not just an adversary. Only an unbalanced quote reaches the naive fallback; a balanced but misread one does not.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:4633-4646`: git can still reach a stored credential with no re-pointing, because the scrub misses `~/.netrc`. The brief says "git cannot reach a credential by default", and its stated residual is only deliberate re-pointing.
  - **Proof:** with the exact scrub values and `HOME` kept, `git ls-remote http://127.0.0.1:<port>/o/r.git` sent `Authorization: Basic` with `operator:sekret-from-netrc` to a local test server. Git's HTTP layer reads `$HOME/.netrc` itself. For an operator with a `github.com` entry there, `git push https://github.com/o/r HEAD:refs/heads/x` would authenticate the same way, since that request takes the same path. I did not run it against GitHub.
  - **Possible fix:** adding `GIT_ALLOW_PROTOCOL=file` to the scrub gave `fatal: transport 'http' not allowed`, and the server saw no request. The copy only needs local git.
  - **Tests:** none of them plant a `.netrc`.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:4623`: `_PUBLISHER_DROP_ENV` removes named keys only, so any token it doesn't name stays. The brief's rule is that a key the leaf does not provably need is not in its reach. The list does not name `GITLAB_TOKEN` or `GITHUB_PERSONAL_ACCESS_TOKEN`, so both would survive (read from the code, not run). The harness supports GitLab trackers through `glab` (`sources.py:235-236`), and `glab`'s own login is not redirected either. Those would work with no re-pointing. Either keep only the keys the leaf needs, or widen the list and state the limit under Threat grade.

- NEEDS-HUMAN [impl] — `template/.claude/hooks/builder_guard.py:155-172, 317-337`: these spellings exit 0 on the hook, which is the only guard a Claude leaf has. The first two contradict the brief or the docstring directly:
  - `$(echo gh) pr merge 5` and `$(which git) push origin HEAD:main`. The brief says substitution anywhere in a `gh` or `git push` command is blocked, but a substituted command word is missed.
  - `env --split-string='gh pr merge 5'` and `env -S'gh pr merge 5'`. The code comment at `:328` covers only `env -S '…'` with a separate word.
  - `bash <<< 'gh pr merge 5'` and `echo 'gh pr merge 5' | sh`, despite the docstring's claim about shell strings.
  - `printf 'pr merge 5' | xargs gh` (`xargs` is in the wrapper table, but its stdin isn't judged) and `find . -exec gh pr merge 5 ;`.
  - `/usr/lib/git-core/git-push origin HEAD:main` (the name isn't `git`) and `git subtree push --prefix=x origin main`.
  - `true &&>/dev/null gh pr merge 5`. `_segments` (`:141`) reads `&&>` as a redirection, so the command is never split.

- NEEDS-HUMAN [human] — `template/src/pdca_harness/leaves.py:2535` and `guard.py:40`: the `git` shim is inherited by everything a non-Claude builder runs, including the target's test suite, and it can't tell a fixture from a real remote. With the shim first on `PATH`, `tests.test_publish_slice` goes from OK to `FAILED (errors=2)`: `test_publish_succeeds_with_dirty_target_tree` (`:252`) and `test_republish_force_updates_existing_pr_branch` (`:293`). Both set up with a `push -u origin main` to a local bare repository. The failing call is `git … push -q -u origin main`, which exits 2 from the guard. So a Codex builder on this repo, or on any target with such fixtures, sees failures that the T3 gate won't reproduce, because gates run without the shim. Each `git` call also starts Python: 10 calls took 0.20s against 0.007s. The brief puts the shim on the builder but doesn't address this. Decide whether the shim should apply to the builder's child processes, or allow pushes to local-path remotes.

- NEEDS-HUMAN [human] — `docs/03-plan.md:513` and the brief's must-allow list: the plainest way to push to a base still passes. `git push` and `git checkout main && git push origin HEAD` both exit 0, and so does `git config remote.origin.push HEAD:main && git push origin`. The builder keeps its credentials, so for any builder these can really land work on `main`. The docs' "in any refspec spelling" is accurate but reads wider than it is. The brief requires `git push origin HEAD` to pass, so this needs a scope decision, for example having the shim check the current branch.

- NEEDS-HUMAN [human] — `template/.claude/hooks/builder_guard.py:62`: the patch blocks `gh workflow enable|disable` but not `gh workflow run release.yml`. These also exit 0: `gh run rerun 5`, `gh pr update-branch 5`, `gh label delete x`, `gh extension install o/r`, `gh auth git-credential get`, `git push origin v1.0` and `git push origin --tags`. A tag push or a workflow run can start a release. Decide where the fail-closed rule's "change the repository's governance" stops.

## The verdict and the gates

- `check-gates.json` row C5 reports `pass` with "patch adds no new test file — nothing to assert", so the gate checked nothing. This does no harm here, because the real-spawn tests do go through production `leaves.run_publish`, but it should not count as evidence.
- `check-gates.json` `overall: pass` covers none of the above. C4 and T3 only run the patch's own tables and the suite without the shim, and those tables never exercise the failures listed here.

## Tried and could not refute

- **Red→green:** the pre-fix tree with the patch's two test files gave `FAILED (failures=123, errors=2)`. The patched tree gave 48 tests, OK. The failures come from assertions on real behaviour (for example `GH_TOKEN` in a real spawn's dump), not import errors from a new symbol. The two errors are `KeyError`s on `PATH` and `PDCA_TARGET`, which also come from the missing fix.
- **Leg 1 on a real spawn:** the tests read the leaf's actual environment, so the removal of named keys is proven. The copy has no remote, sits at the base with the patch uncommitted, and fails closed. Nothing admits the real checkout.
- **`publish.commit_base_ref`:** it matches the logic it replaced in `publish.publish` for the wave, stacked and plain cases. `publish.py:176` reads the patch as UTF-8 before the leaf runs, so a non-UTF-8 patch fails there first, not silently in `_publisher_copy`.
- **Direct refspec spellings:** `HEAD:heads/main`, `+` refspecs, empty sources, abbreviated long options and short-flag clusters were all blocked or correctly handled.
- **Deep nesting:** 600 nested `$(` did not crash the hook into allowing the command.

<!-- pdca:leaf-complete -->
