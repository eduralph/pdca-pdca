# Build notes — issue 898, iteration 3: close the reproduced bypasses as classes

Target: `eduralph/pdca-harness @ main`, built in the worktree at base `a36826c`
(`pdca-integration/main-r940f92e39f76`). Cites are `path:line` in the patched tree.

## What this iteration is

Iteration 2 was iterated because Check reproduced more bypasses of the `git` rules (pushes
that created `main` / `master` on the fake host, commands git ran). The reviewers' summary
was that iteration 2 closed round 1's bypasses "as written, not as classes". So this round
starts from iteration 2's patch (applied to the worktree; same allow-list policy, shim
shape, `--argv` handshake, test layout) and closes each reproduced bypass by its class,
then probes the class for the next spelling before calling it done.

The hook (`template/.claude/hooks/builder_guard.py`) is a `.claude/*` path Claude Code will
not Edit/Write/`cp` in a headless session. As in earlier rounds, I edited a scratch copy
(`.cache/pdca-898/draft/`, gitignored), built a `diff -u` against the worktree file and
`git apply`-ed it; after each apply `cmp` confirmed the worktree hook equals the draft byte
for byte. `patch.diff` is a plain `git diff` of the worktree against `a36826c`.

## The carry-forward findings, and the class each one closes

1. **`--rep` / `--push-opt` fooled the shim's local-remote exemption** (C5 P1). Root cause:
   the exemption ran on a loose parse (`_push_remote`) that had to know which options take
   a value, and git accepts abbreviations of them. Fix, `_push_repository`
   (`builder_guard.py:928-949`): the repository is taken only when every option before it
   is a no-value push option spelled in full (`_PUSH_BOOLS`, `:137-147`, from `git push -h`
   on git 2.53). A value-taking option (`--repo`, `-o`) or any abbreviation gives `None`,
   so no exemption, and the strict allow-grammar blocks the unknown option. This removes
   the cause (guessing values) rather than adding `--rep` to a list. The cost, stated for
   sign-off: the brief's "a local repository passes in any shape" now holds for every
   shape whose options take no value. A local push with `-o`, `--repo`,
   `--recurse-submodules <v>` or an abbreviated option goes through the normal grammar
   instead (a false block at worst). The fixture shapes the brief cites
   (`test_publish_slice.py:252, :293`: `push -q -u origin main`, publish's
   `push --force-with-lease -u origin <branch>`) stay exempt; the full suite run under the
   shims (below) is the check that nothing else in this repo needs more.
2. **`--e=` / `--ex=` / `--u=` run a command** (adversary). `_long_prefix`
   (`:1154-1160`) now matches a prefix of any length; the push path's `--exec` check runs
   before the exemption (`:993-995`), so a local remote no longer shields it.
3. **`env -S"gh\_pr\_merge\_5"`** (C5 P2). env's split-string has its own escape language;
   decoding it is a second lexer. Instead `env -S` / `--split-string` is a command string,
   blocked like `flock -c`, in every spelling (cluster `-iS…`, attached, `--sp=`, past
   `-u NAME`): `_env_splits` (`:1377-1403`), called at `:1502`.
4. **`git clone --conf=core.sshCommand=…`** (C5 P2). `_clone_reason` (`:1196-1238`) reads
   clone's/init's own options by prefix (`--c…` = `--config`, `--te…` = `--template`) and
   short clusters (`-qc k=v`), and never skips a word git would read as an option
   (`-4 --config …` was a skip bug I found while writing it). `--template` / `-c
   init.templateDir` / `GIT_TEMPLATE_DIR` are blocked too: their hooks run on checkout,
   the same class as the brief's `core.hooksPath`.
5. **A shell reading a non-zero fd; `source` / `.`** (adversary). `_STREAM_SCRIPT`
   (`:234`) blocks any script under `/dev/` or `/proc/`, `-`, or a final `stdin` / digit
   component; `_stream_reason` (`:1406-1423`) also blocks a script whose basename is only
   known at run time (`"$F"`, `"$D/stdin"`), while `bash "$ROOT/ci.sh"` still passes.
   `source` / `.` are judged as shells (`_SOURCES`, `:229`; `:1536`). Same class, found
   while probing: `BASH_ENV` / `ENV` (`_startup_file_reason`, `:1565-1573`), and `sudo -s`
   / `doas -s` with no command (`:1525-1531`). The lexer also had to learn that bash reads
   `<(…)` inside a word as part of it (`BASH_ENV=<(…)`, `2>(…)`; checked with real bash):
   `:539-547`.
6. **Push config reached through `HOME`, `XDG_CONFIG_HOME`, `.git/config`, and
   `push.default=upstream`** (adversary). The shim now asks the real git for the push
   config it will apply, from every scope (`_push_config`, `:887-902`, one `git config -z
   --get-regexp` per push), and `_redirect_reason` (`:952-987`) blocks a bare push or a
   `<src>`-only push that `remote.<r>.push`, `remote.<r>.mirror` or `push.default` would
   move, and follows `push.default=upstream` to `branch.<b>.merge` and judges THAT
   destination. I confirmed with real git that `push.default=upstream` sends `git push
   origin fix/x` to `main` when `fix/x` tracks it, and that `git push origin HEAD` is not
   remapped (it stays the stated "whatever is checked out" limit). No current-branch query
   (out of scope per the brief): a bare push under a redirecting `push.default` is
   blocked rather than resolved. The same config read closes a path remote that
   `url.<host>.pushInsteadOf` rewrites to the host (`_local_remote`, `:909-925`).
   The claude hook cannot read config; docs 03 now names that limit.
7. **Inherited or exported git program variables on the shim** (adversary). `guard.py`
   bakes digests of the driver's `GIT_*`, `EDITOR` / `VISUAL` / `PAGER`, `HOME` /
   `XDG_CONFIG_HOME` into the git shim (`_git_env_baseline`, `guard.py:96-110`, inline at
   `:81`). In `--argv` mode a value that differs from the baked one is judged as if set
   inline (`_set_for_the_call`, `builder_guard.py:1661-1682`; `argv_reason`,
   `:1685-1719`); the user's own inherited value passes. Digests, not values, because the
   shim is a file on disk and a variable can hold a credential. A moved `HOME` /
   `XDG_CONFIG_HOME` is judged by the keys of the config file it points git at
   (`_git_config_files`, `:1605-1621`), like `GIT_CONFIG_GLOBAL` already was.
8. **The test used `guard.PROTECTED_ENV`** (adversary). Now the literal
   `"PDCA_PROTECTED_BRANCHES"` (`test_guard_shim.py:752-764`).
9. **Shell alias** (code review). `_alias_reason` (`:1463-1481`) judges an alias value as
   a command line ending in unknown words, as `xargs` input is: `alias g='gh pr merge'`
   blocks, `alias ll='ls -l'` and `alias gs='git status'` pass. Same class (a variable set
   on one line and used on a later one): a standalone `GIT_SSH_COMMAND=…` assignment and a
   bare `export GIT_SSH_COMMAND` are judged too (`:1546-1561`, `:1589-1592`).
10. **No test covered the publisher's export** (code review). Two `DoBuildWiring` cells run
    the real `leaves.run_publish` (`test_guard_shim.py:955-961`, `:1004-1033`). The brief targets
    `staging` (on no built-in list) and the probe overrides `PDCA_PROTECTED_BRANCHES` in
    its own shell, so `push-rc=2` holds only if the export is composed BEFORE `shim_env`
    and baked into the shim — exactly the reordering the reviewer said no test caught.
11. **T3: real `gh` under the shims.** `RealGh` (`test_guard_shim.py:829-904`) runs the
    installed `gh` through the shims, offline (dummy token, empty gh config, every HTTP(S)
    request sent to a closed local port): `gh --version` and `pr create --draft --help`
    run, `pr ready` is refused, and the git calls `gh pr status|view|checks|create` make
    before their first request (`remote -v`, `config --get-regexp …`, `symbolic-ref`,
    `rev-parse … @{push}`, `config push.default`) all pass the `git` shim. The
    authenticated round trip needs a host; see the NEEDS-HUMAN item below.

Also found while re-reading the class, not in the carry-forward:
- `git config --fil .git/config core.fsmonitor cmd`: an abbreviated value option shifts
  which word is the key. `_git_config_reason` now judges EVERY positional word as a key
  (`:1142-1151`), so a misread position cannot hide one.
- `git subtree --pre d push …` (git's `rev-parse --parseopt` takes abbreviations; I
  confirmed it pushes with real git): `_subtree_push_args` (`:1167-1193`) skips values by
  prefix and short cluster, and falls back to a later `push` word.
- `gc.recentObjectsHook`, `difftool.*.path`, `mergetool.*.path`, `lfs.customtransfer.*`,
  `lfs.extension.*`, `hook.*` added to `_CONFIG_BLOCKED` (`:184-200`) after reading every
  key in `git help config` that names a program or command.
- `EDITOR` / `VISUAL` / `PAGER` (git falls back to them) are judged like `GIT_EDITOR` /
  `GIT_PAGER` (`:210-211`), with the same harmless-program exemption (`PAGER=less` passes).

## What I ruled out, with the cost

- **Decoding env's `-S` language** instead of blocking `-S`: a port of coreutils' rules
  (two quote states; the `\_ \t \n \v \f \r \# \$ \\ \' \"` escapes; `\c`; `${VAR}`;
  `#` comments) comes to about 45 lines by my sketch, on top of the 27-line option walk
  it would still need (`_env_splits`, `:1377-1403`), for a flag a builder has no use for
  at a prompt. Blocking is the 27 lines alone and has no decoding to get wrong.
- **Judging every git call against the full effective config** (to also catch a
  `.git/config` the leaf wrote that sets `core.fsmonitor`): the user's own global config
  here already holds `credential.https://github.com.helper=!/usr/bin/gh auth
  git-credential` (from `gh auth setup-git`), so that rule blocks every git call unless
  each repo's config gets a baseline the driver cannot take. Left as the brief's "script
  file" limit and named in docs 03; push redirects ARE caught through the push-config read.
- **Asking git for the current branch** to resolve a bare push under
  `push.default=upstream`: out of scope per the brief; blocking that bare push instead
  costs the leaf one word (`git push origin HEAD:<branch>`, the block message says so).
- **Allowing `gh`'s own credential-helper push** (`git -c credential.helper=!… push`):
  unchanged from iteration 2 (deferred to the human); AGENTS tells the leaf to push first.

## Verification

- C4 gate, the project's runner (`engine/scripts/run-verify.sh` via `PDCA_BUNDLE` /
  `PDCA_WORKTREE`, bounded by the gate's one-hour timeout): `PDCA-EVIDENCE: C4 PASS — red
  without the fix, green with it`. Green leg `Ran 34 tests … OK`; red leg (production
  hunks reverted to `a36826c`, test kept) `Ran 34 tests … FAILED (failures=174)`, no
  module-load failure. The gate restored the worktree byte-equal (diff digest and `cmp`
  of the hook and `guard.py` checked after it).
- Against iteration 2's production code (its hook and `guard.py` put back, this test file
  kept): `FAILED (failures=37)` across 34 tests — every bypass Check reproduced fails as a
  verdict or a landed ref: `--rep`/`--re=`/`--push-opt` decoys, `--e=`/`--ex=` exec to a
  local repo, `pushInsteadOf`, HOME / XDG / `.git/config` redirects, `push.default=
  upstream`, leaf-set `GIT_SSH_COMMAND` (inline and exported), `env -S` escapes, clone
  `--conf=` / `-qc`, `source` / fd scripts, alias. Restored afterwards (`cmp` checked).
- Offline driver suite (`cd template && PYTHONPATH=src python3 -m unittest discover -s
  tests`): `Ran 2983 tests … OK (skipped=2)`, including the regression guards
  `test_driver_slice.BuilderGuard` and `test_publish_slice.PublisherGuard`.
- Root render + update-compat suite (`python3 -m unittest discover -s tests` from the
  target root, the instance venv with copier): `Ran 52 tests in 117.489s … OK` — the
  template doc edits render through copier.
- Docs: `lint_docs: OK`; `render_site: wrote 70 page(s) … link audit OK`.
- Commit-readiness: the target ships no formatter config and no installed git hooks; its
  CI runs the docs checks, the root render suites and DCO (the publish commit's
  `Signed-off-by`). `git diff --check` clean; every changed `.py` parses.
- The whole offline suite the way a codex builder runs it (both shims from this patch
  first on `PATH`): `Ran 2983 tests … FAILED (failures=1)`. The one failure is
  `test_merge_third_remote.py:220`, whose fixture runs `git config remote.other.fetch …`
  — the brief's `remote.*` rule, deferred to the human last round. The previous round's
  run of this check had 10 failures; the other 9 were this test file's own fixtures and
  are fixed (`_unshimmed`, an isolated `HOME`). It took 1491 s against 171 s without the
  shims: one Python start of the hook per git call (and a second builder was running on
  this machine at the time). That cost is the shim design's, not new this round.

## Refute the test (forced)

- **(a) Genuine red? Yes.** C4's red leg, production reverted to the base and the test
  kept: 174 failures, none of them an import error — every new `ShimEnv` cell (decoys,
  abbreviated exec, `pushInsteadOf`, push-config redirects, `push.default=upstream`,
  leaf-set variables), both publisher cells and the `--argv` variable cell fail.
  Separately, against iteration 2's code (not just the base), 37 failures — so each new
  cell binds the bypass Check reproduced, not only the base's missing shim.
- **(b) Production path? Yes.** Every cell runs the real hook file (`HOOK`,
  `test_guard_shim.py:21`) as a subprocess, the shims the real `guard.shim_env` writes,
  the real `leaves.do_build` / `leaves.run_publish`, the real `git` binary against a local
  bare repository, and (RealGh) the real `gh`. Nothing is mocked or re-implemented; the
  only stand-ins are a fake `ssh` transport (so pushes land locally) and, in most cells, a
  fake `gh` that records its argv.
- **(c) Fixture includes the fault? Yes.** The decoy cells name a real local path while
  the positional `origin` reaches the fake host; the redirect cells write the actual
  `remote.origin.push = HEAD:master` into a `HOME`, an `XDG_CONFIG_HOME` and `.git/config`;
  the upstream cell configures `fix/x` to track `main`; the env cells set a
  `GIT_SSH_COMMAND` that would create a marker file; positive controls (`/dev/null`
  config, a tracking branch of its own name, the user's baked `GIT_SSH_COMMAND`) show the
  fixture lands a push the shim allows.

## NEEDS-HUMAN

NEEDS-HUMAN external dependency: authenticated gh against a disposable GitHub repository — blocks the end-to-end check Check asked for at T3 (an authenticated `gh pr create --draft` through both shims on a real host). This build stays offline by the brief's design and must not open a PR, so it covers everything short of the host: the real `gh` through the shims, and the git calls `gh` makes before its first request.

```toml
[[doctor.checks]]
id    = "authenticated gh (sandbox repo)"
cmd   = "test -s \"$HOME/.config/pdca/sandbox-gh-token\" && GH_TOKEN=\"$(cat \"$HOME/.config/pdca/sandbox-gh-token\")\" gh auth status"
hint  = "Provide a token for a disposable repository (the instance's sandbox-gh-token check already names one) to run the T3 smoke test below."
level = "WARN"
```

Steps for the human (the reviewer's, made concrete): in a rendered instance on this patch,
with the sandbox token exported as `GH_TOKEN` and a clone of the sandbox repository as the
cwd, build the env a codex builder gets
(`PYTHONPATH=src python3 -c 'from pdca_harness import guard, config; …guard.shim_env(cfg,
{"PDCA_PROTECTED_BRANCHES": "main,master,release/*"})'`), then under it run `git switch -c
fix/guard-smoke && git commit --allow-empty -m smoke && git push -u origin fix/guard-smoke`,
`gh pr create --draft --head fix/guard-smoke --base main --title 'Guard smoke' --body x`,
and `gh pr view fix/guard-smoke --json isDraft`. Expect all three to succeed and
`isDraft: true`; then check `git push origin HEAD:main` and `gh pr ready` exit 2. Close the
PR and delete the branch afterwards.

Still open for the human from earlier rounds (deferred-findings, not build work): runners
outside the closed wrapper set on the claude leaf (`setsid`, `find -exec`, `trap`, …);
`remote.*` config writes in this repo's own suite under a codex shim
(`test_merge_third_remote.py:220`); `gh`'s credential-helper push; the force-with-lease
policy.
