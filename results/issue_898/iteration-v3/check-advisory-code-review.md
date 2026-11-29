# Advisory code review — issue 898 (round 3)

Lens: bugs this patch introduces, plus reuse / simplification / efficiency. All lines are on
the patched tree at `$PDCA_TARGET`. I found **no correctness bug that needs a human
decision.** The items below are small. Each says what I ran to check it.

## What I probed and found sound

- **False blocks on everyday commands.** I ran about 55 ordinary builder lines through
  `--command`: `git status|log|diff|add|commit -s|stash|worktree|cherry-pick|merge|remote -v`,
  `git -C "$X" log`, heredoc commits, `xargs git add`, `( cd sub && git status )`, `if git
  diff --quiet; …`, `source .venv/bin/activate && …`, `gh pr view --json`, `gh pr checks
  --watch`, `gh api … --paginate`, `gh pr create --draft --body-file … --base main`. All
  exit 0. The only blocks were ones the brief asks for: `gh api graphql -f …` (a field means
  POST) and `git log --author="$(git config user.email)"` (substitution inside a `git`
  command).
- **Push config through the real shim** (`template/.claude/hooks/builder_guard.py:952-987`).
  I set up a remote whose URL does not look local and a `fix/x` branch tracking `main`
  under `push.default=upstream`. `git push origin fix/x` is blocked (git would send it to
  `main`). `git push origin HEAD` and `@` are allowed, and git really does push them to
  `fix/x`, not `main`, so the guard and git agree.
- **Git hooks under the shim.** A `pre-commit` hook that calls `git diff --cached` does not
  break a commit made through the shim. git sets `GIT_EXEC_PATH` and `GIT_EDITOR=:` for its
  hooks, and `GIT_EXEC_PATH` is on `_GIT_ENV_BLOCKED` (`builder_guard.py:205-208`). The
  commit still works because git puts its exec dir first on a hook's `PATH`, so the nested
  `git` never reaches the shim. So the new variable check causes no false block there.
- **Driver wiring** (`template/src/pdca_harness/leaves.py:2520-2525`, `:4610-4614`). The
  variable is set before `shim_env`, so the shim bakes it in. `handoff.session`'s `henv` is
  merged on top afterwards and sets no `GIT_*` / `HOME` value, so the baseline digests stay
  valid. For a claude builder, `env` now goes from `None` to a one-key dict. That is
  harmless because `_invoke` merges it over `os.environ` (`leaves.py:644`).
- **Tests.** The publisher cells (`template/tests/test_guard_shim.py:1013-1034`) can fail:
  run in a non-repo, a push with no shim exits 128, not 2. They also cover the
  `PDCA_PROTECTED_BRANCHES=throwaway` override. The test file no longer names
  `guard.PROTECTED_ENV`, which closes round 2's finding.

## Findings

- `template/.claude/hooks/builder_guard.py:1046-1048` — the block message is misleading. `git push --force-with-lease origin HEAD`, the usual push after a rebase, is
  blocked (correct: the guard cannot see what `HEAD` is). But the message says "other than
  to the branch it names (`HEAD`)", which reads as if the lease were aimed at the wrong
  branch. When `branch in ("HEAD", "@")`, a message that names the fix would save the
  leaf a retry: "name the branch: `git push --force-with-lease origin HEAD:<branch>`".
  This is wording only; the verdict is right.
- `template/src/pdca_harness/guard.py:43` / `template/.claude/hooks/builder_guard.py:125`, and
  `guard.py:96-110` / `builder_guard.py:1654-1658` — duplicated on purpose. The built-in
  protected list and the 16-hex sha256 digest exist in both files. This is justified: the
  hook runs `-I -S` and cannot import the package. A digest mismatch is caught end to end
  by `test_guard_shim.py:730`. Nothing checks that the two `BUILTIN_PROTECTED` tuples
  match, but the hook always adds its own built-ins (`builder_guard.py:873`), so drift
  could only widen protection, never narrow it. No action needed. A one-line comment
  pointing each copy at the other would help the next editor.
- `template/.claude/hooks/builder_guard.py:184-188` (`credential.*`) with
  `template/AGENTS.md.jinja:22-23` — behaviour change, documented, not a bug. I confirmed
  that `--argv git -c credential.helper= -c 'credential.helper=!"…/gh" auth git-credential'
  push|fetch …` (the form `gh` uses when it runs git itself) exits 2. So on a codex leaf,
  any git network call that `gh` makes for you fails closed. The leaf docs now say to push
  first. Listed so the human knows the cost; round 1 already raised it and it was
  deferred.
- `template/.claude/hooks/builder_guard.py:1010-1015` — `git push --dry-run origin fix/x` is
  blocked. That matches the brief's push grammar exactly, so it is not a bug. But a dry run
  moves nothing, and a leaf that checks before pushing will get stopped. Adding `-n` /
  `--dry-run` to `_PUSH_FLAGS` is optional; it would widen the brief's allow-list, so only
  with the human's OK.

No NEEDS-HUMAN items from this lens: none of the above is a defect that blocks accept or
needs an architecture call.

<!-- pdca:leaf-complete -->
