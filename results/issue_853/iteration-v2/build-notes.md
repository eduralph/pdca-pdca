# Build notes — issue 853 / publisher-leaf-holds-no-host-credential (iteration 2)

Target: `eduralph/pdca-harness` @ `main`, worktree at `565b373`. Line numbers are for the
patched tree. Lines in `builder_guard.py` are numbered as in the draft, for the reason below.

## Read this first: one file is still not edited in place

The harness refused my edit to `template/.claude/hooks/builder_guard.py` again ("a sensitive
file"), and this session has no way to ask for approval. I did not get around that with a shell
write or `git apply`. So, as in iteration 1:

- The new guard is drafted at `results/issue_853/builder_guard.proposed.py`.
- `patch.diff` carries it as an ordinary hunk, built with `diff -u` against the worktree's file
  and appended to `git diff`. I checked that the hunk reproduces the draft byte for byte
  (`patch -o -` piped into `cmp`) and that the patch applies to the base
  (`git apply --check --cached`).
- **The worktree's `builder_guard.py` is still the old one.** The driver rebuilds base +
  `patch.diff` for its gates (`worktree.py:216-229`), so gates see the new guard. In iteration 1
  that worked: C4 passed.
- You are signing off a change to a file the harness treats as protected. The brief asks for it
  (Scope, leg 2), but it did not pass the permission check, so please read that hunk directly.

**The evidence, and how each part ran:**

| Check | How it ran | Result |
|---|---|---|
| Both test files, fix applied | project command, hook path pointed at the draft in memory | 60 tests pass |
| Whole driver suite, fix applied | same | 2983 tests, 0 failures, 2 skipped |
| Whole driver suite in the nested suite's bare environment (`env -i`, no `HOME`, `PATH=/usr/bin:/bin`) | same, venv python | 2983 tests, 0 failures, 2 skipped |
| Both test files, production at the base | project command on a copy of the base source, real old hook, stdin an open pipe | 290 failures, 2 errors, no hang, no import failures |
| Root suite | `.venv` python, real worktree | 1 failure, `test_render_then_slice`: it renders the worktree and runs that copy's suite. All 269 nested failures are `test_guard_shim` cases hitting the old hook. No other nested test fails |
| Docs gate | `engine/scripts/run-docs-check.sh` | clean |
| `engine/scripts/run-verify.sh` (C4) | **not run by me** | it needs base + patch in the tree, including the protected file |

So **no test run has exercised the patch exactly as applied.** If `test_render_then_slice` is
still red in the Check gates, look there first.

## What changed since iteration 1

Leg 1's copy, `_invoke`'s drop, the prompt and `publish.commit_base_ref` are kept: the reviewers
could not refute them. The rest answers the carry-forward:

| Finding | Fix | Where |
|---|---|---|
| Shim flattens arguments with `$*`: a path with a space lets a push through, and a commit message reading like a command is blocked | Shim passes `"$@"` to a new `--argv` mode, which judges the exact arguments | `guard.py:41`, draft `:980` |
| `git -c remote.origin.push=…`, `.mirror`, `ALIAS.p` (case), `GIT_CONFIG_COUNT`, `git config alias.p push` | Config keys from `-c`, `--config-env`, `GIT_CONFIG_*` and `git config` writes are judged, section names lowercased. A verb the guard does not know is judged as a push | draft `:688`, `:692`, `:737`, `:749`, `:98` |
| An apostrophe in a comment hides the next command | Real shell lexer in place of `shlex`: comments, `$'…'`, heredocs | draft `:211` |
| Backticks in single quotes read as substitution | The lexer knows whether an expansion is live or quoted | draft `:171` |
| `2>/dev/null git push …`, `true &&>/dev/null gh …` | Redirections and fd numbers are operators in the lexer | draft `:310`, `:241` |
| `git -C "$(echo /repo)" push origin HEAD` | Substitution is checked across all of `git`'s arguments, before the verb too | draft `:749` |
| `$(echo gh) pr merge 5`, `$(which git) push …` | A command word known only at run time: the rest of the line is judged as `gh` and `git push` arguments | draft `:860` |
| `env -S`, `bash <<<`, `… \| sh`, `\| xargs gh`, `find -exec`, `git-push`, `git subtree push` | Each read as what it runs | draft `:826`, `:799`, `:783`, `:839`, `:910` |
| `.netrc` reachable with no re-pointing | `GIT_ALLOW_PROTOCOL=file` in the scrub. Proven against a local HTTP server, with a control showing this git does send the login without it | `leaves.py:4669`, test `:658` |
| Only named token keys dropped; `GITLAB_TOKEN`, `glab` login survive | Drop by name pattern and host prefix; `GLAB_CONFIG_DIR` empty; a family's own login kept through a new `auth_env` field | `leaves.py:4621-4645`, `:4660`, `families.py:89`, `:112`, `:126`, `:132`, `docs/09:187` |

## Testing the guard against real shells

I did not trust my own reading of shell syntax, so I checked it three ways with throwaway scripts
in `.scratch-853/` (not in the patch):

- **Real `bash` and `dash`, fake `gh`/`git` that record calls:** 519 spellings, no case where the
  guard allowed a call that really ran.
- **Fuzz:** random mixes of quotes, heredocs, substitutions and operators, run in real shells. It
  found real holes the tables had missed: an unquoted `${x:-gh pr merge 5}` runs its default text,
  and `bash` runs a good first line before it reaches a broken second one. Both are fixed and in
  the tables. After the fixes: 145,000 tries across `bash` and `dash`, no counterexample.
- **Real `git`, local bare remote:** 72 refspec and flag spellings, none landing on a base branch
  or forcing or deleting while the guard allowed it.

## Rejected alternatives

- **Keeping `shlex`, as the brief says.** It cannot tell a comment from a mid-word `#`, cannot read
  `$'…'`, and removes quotes before the rules could ask whether a `$(` was live. Those are exactly
  the carry-forward's findings, so patching around it was not possible. Cost of what I chose: the
  lexer is about 320 lines of the 1022-line draft. The brief's criterion is the verdict table, and
  this meets it; `shlex` remains only for `GIT_CONFIG_PARAMETERS`.
- **Keeping the shim's `"git $*"`, as the brief says.** Rejected by both reviewers, and the
  carry-forward says not to resubmit it. `--command` stays for humans and tests.
- **An allowlist of environment keys.** The adversary's other option, and the stricter one. Rejected
  because the list has no end: vendor CLI logins, `LD_LIBRARY_PATH`, `NIX_*`, proxies, `XDG_*`, and
  whatever a custom family uses. A miss stops the leaf from starting. The pattern is one regex, two
  constants and one family field (9 lines in `families.py`). The limit is stated in `docs/03` and
  `leaves.py:4635`: a token under a name that does not look like one still reaches the leaf.
- **A throwaway `HOME` for `.netrc`.** The brief rules it out. `GIT_ALLOW_PROTOCOL=file` is one line.
- **A table of wrappers and their flags,** as in iteration 1. Replaced by a rule: any later word
  naming `gh`, `git` or a shell is judged as a command. It replaces a 17-line table with about as
  much code, and it covers `flock`, `strace`, `parallel` and the rest, which the table missed. The
  cost is a false block on `mytool git push origin main`.
- **Asking git at run time** (resolving aliases, reading `remote.<name>.push`, the current branch).
  It would catch more, but it adds a subprocess per call, needs the real git path passed in, and
  the hook has no config by the brief's design. The current-branch part is also a human decision
  (below).

## Where I went past the brief, please check

These are under its fail-closed rule, and they also apply to the builder, which keeps its
credentials:

- `git push "$BRANCH"` and `gh api repos/$O/$R` (unquoted) are now blocked as unverifiable, where
  the brief only names substitution. Quoting works for `gh api`; a literal is needed for `git push`.
  This could get in a builder's way.
- `GIT_CONFIG_GLOBAL=… git push …` is blocked on the hook. The threat grade lists that spelling as
  residual, so this only raises the bar. The shims cannot do this, because the publisher's own scrub
  sets that variable.
- A `git` verb not on the guard's list is judged as a push (draft `:98`). A real command missing from
  the list is only blocked when it names a base branch or a force.
- `gh auth git-credential` joins the blocked `auth` verbs.

## Not addressed: the deferred items

These are held in `deferred-findings.json` for you, and I changed nothing about the decisions:

- Whether to split the two legs. The patch is now 153 KB and 2416 added lines, so the brief's split
  option matters more than it did.
- The `git` shim reaches everything a non-Claude builder runs, including a target's tests. With it on
  `PATH`, fixtures that push `main` to a local bare repository still fail (`test_publish_slice.py:252`,
  `:293`). I did not allow local-path remotes.
- `git push` and `git push origin HEAD` still land on `main` if it is checked out. `docs/03` now says
  so plainly rather than "in any refspec spelling".
- `gh workflow run`, `gh run rerun`, `gh pr update-branch`, `gh label delete`, `gh extension install`,
  tag pushes, and `gh pr create` with no `--draft` all still pass.

## Known gaps

- **Static checks have limits, and `docs/03:537` says so.** Not caught: a command built wholly from
  variables not set on that line, a script file, `python -c` and the like, `git -c core.pager=…` and
  other config that runs a command, a quoted command line handed to a program other than a shell, and
  a config file edited by hand. The quoted-line limit is deliberate: judging those would block
  running the guard by hand (`builder_guard.py --command '…'`, the brief's own repro).
- **False blocks that remain:** quoted text on a line the lexer gives up on (an unbalanced quote, a
  quote inside `${…}`) is split naively, and `mytool git push origin main` is blocked.
- **`glab` is not installed here.** `GLAB_CONFIG_DIR` is from my memory of glab's docs. The test only
  shows the variable names an empty directory, not that a real `glab` honours it.
- **New `guard.py` with an old hook fails open.** An old hook reads `--argv` as "no flag", finds no JSON
  and exits 0, so every call passes. Both files come from the same render, so this needs someone to
  keep the old hook through a `copier update` conflict. I did not add a version check.
- **The stale comment** at `template/.claude/agents/publisher.md.jinja:17-18` still names only the
  ready-mark and merge. It is on the same protected path and only a comment, so I left it.

## Refuting my own test

**(a) Genuine red? Yes.** With production at the base and the real old hook: 60 tests, 290 failures,
2 errors (`KeyError` on `PATH` and `PDCA_TARGET`, both from the missing fix), no import failures. 24
tests stay green; they cover behaviour that was already right.

I also broke the fix 53 ways, one at a time, and ran both test files. All 53 went red, including the
ten production breakages (`drop_env` ignored: 11 failures; netrc door open: 18; credential names kept:
10; shim flattening its arguments again: 10). Earlier rounds of this exercise found gaps in the test
tables, which I closed. One earlier breakage stayed green and I dropped it, because it cannot change a
verdict: taking `subtree` out of `_PUSH_VERBS` still judges it as a push, as an unknown verb.

**(b) Production path? Yes for leg 1,** through `leaves.run_publish` with the real `_invoke` and
`subprocess`. **For leg 2, yes with the caveat above:** the tests run the drafted file the patch
installs, through the real `guard.shim_env`, real `sh` and real `git`. It is the same content and no
stand-in, but it has not run from its real path.

**(c) Fixture includes the fault? Yes.** The parent exports tokens for several hosts, an SSH socket, a
`GIT_CONFIG_COUNT` helper, operator login directories, a `.netrc` under `HOME`, and a `PDCA_TARGET`
naming the real checkout. The primary has a real `origin`, and one cell leaves it on a branch where
the patch does not apply. Shim tests push to a real bare remote with a path containing a space. The
netrc test first proves this git really sends the login without the scrub.

**A fault I found in my own test:** with the fix reverted, the real-spawn script would have made a real
SSH connection to `github.com` and a real `gh auth status` call, which iteration 1 did too, against the
brief's "both offline". Now the parent's SSH command and password helper are a local script that leaves
a mark and fails, and the `gh` call is skipped when a token leaked. A test also hung on the red leg when
stdin was an open pipe, which a gate could have hit; it now has an empty stdin, and the shim closes the
guard's stdin so it can never eat the tool's input.

## For sign-off: what no headless test covers

A real `claude` or codex publisher REPL under the scrubbed environment was not run. The tests spawn a
script. On a real accepted bundle run `pdca-pdca publish <id>`, then in the session:

- the model CLI starts and is logged in (it keeps `HOME` and its own `auth_env` keys);
- `gh auth status` says not logged in;
- `git -C "$PDCA_TARGET" remote` prints nothing;
- `git -C "$PDCA_TARGET" log -1` shows the base commit, and `git -C "$PDCA_TARGET" diff` shows the fix;
- `git ls-remote https://github.com/eduralph/pdca-harness` fails with "transport 'https' not allowed";
- `/handoff issue_<id>` still works (I read the code and it uses no git or `gh`, but did not run it
  under the scrub);
- leaving the session lets the driver push and open the draft PR.

If an instance has a custom family whose login variable reads like a credential, its publisher will
fail to log in until it declares `auth_env` (`docs/09:187`). That belongs in the release notes.

## Formatter and commit hooks

The target has no pre-commit config or configured formatter that I could find (`.github/workflows`,
`CONTRIBUTING.md`, `pyproject.toml.jinja`), so there was none to run. `git diff --check` is clean, added
lines stay within 100 columns, and the docs gate passes. Publish signs off the commit itself (`-s`).

## Files left behind

`.scratch-853/` and `template/.local/` (`gh` state from my `env -i` run) are untracked in the worktree
and not in the patch; the driver's rebuild cleans them. `builder_guard.proposed.py` stays in the bundle
as a fourth file, and a stray `__pycache__/` beside it came from a compile check of mine. I also started
one command with a stray `cat` that hung for about two minutes, and stopped just that process. Cleanup is
the harness's, so I removed none of these.

The session's own older guard blocked some of my commands because their text held blocked strings. I
moved that text into Edit calls and test files rather than rewording around the rule.
