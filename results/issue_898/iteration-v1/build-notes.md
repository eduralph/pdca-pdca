# Build notes — issue 898: STOP guard as allow-lists for `gh` and `git push`, plus a `git` shim

Target: `eduralph/pdca-harness @ main`, built in the worktree at base `a36826c`
(`pdca-integration/main-r940f92e39f76`). Cites are `path:line` in the patched tree unless
marked "(base)".

## What changed

| File | Change |
|---|---|
| `template/.claude/hooks/builder_guard.py` | Rules replaced wholesale (base `:26-74` → the allow-lists). `gh` allow-list `:75-102` and `_gh_reason` / `_gh_api_reason` / `_gh_pr_create_reason` `:675-770`. `git push` grammar `_push_reason` `:831-880`; protected list from `$PDCA_PROTECTED_BRANCHES` `_is_protected` `:782`, built-in `main,master,release/*` `:103`. Command-running config `_CONFIG_BLOCKED` `:141`, `GIT_*` variables `:155`, verb rules `_git_verb_reason` `:981`, globals and verb dispatch `_git_reason` `:1010`. Closed wrapper set with per-wrapper grammar `_WRAPPERS` `:192`, `_unwrap` `:1064`, `_run_reason` `:1140`. Shell rule `_shell_reason` `:1106`. v2's shell lexer reused as-is (`_Lexer` `:304`, `_commands` `:638`; source `sources/v2-builder_guard.proposed.py:211-556`). New `--argv` mode `argv_reason` `:1229`, `main` `:1252`; an allow prints exactly `pdca-guard: allow` (`ALLOW_LINE` `:68`). Local-remote exemption, shim only: `_local_remote` `:798`, `_push_remote` `:814`. |
| `template/src/pdca_harness/guard.py` | `gh` **and** `git` shims written by one loop (`shim_env` `:53`), same shape as base `_SHIM` / `shim_env` (base `:31-59`). Verdict from `--argv` on `"$@"` with stdin closed; `exec` only on exit 0 **and** the allow line (`:41-49`). The git shim exports `PDCA_GUARD_REAL_GIT` (`:67`). New `protected_branches()` `:80` and `PROTECTED_ENV` `:38`. Paths are now `shlex.quote`d. |
| `template/src/pdca_harness/leaves.py` | Exports `PDCA_PROTECTED_BRANCHES` for every builder, shimmed or not (`:2525`, beside the `shim_env` call at base `:2520-2523`), and for the publisher (`:4611-4612`, base `:4606-4607`). The value is `main,master,release/*` ∪ `cfg.default_branch` (`config.py:114`) ∪ `brief.base_branch()` (`brief.py:348`). |
| `template/tests/test_guard_shim.py` | The test (see below). |
| Docs | `docs/03-plan.md:496-515` (allow-lists and stated limits under §STOP discipline), `docs/04-do.md:34-40`, `docs/09-configuration-reference.md:186-197` (`native_guard` row, `$PDCA_PROTECTED_BRANCHES`, the `copier update` note on an old hook), `AGENTS.md:23-29`, `template/AGENTS.md.jinja:12-28`, `template/.claude/agents/publisher.md.jinja:17-20` (wrapper comment). |

### The `.claude/*` files went in as diff hunks (expected route)

Claude Code refuses Edit, Write **and** `cp` on `.claude/hooks/*` and `.claude/agents/*` in
this headless session ("sensitive file"). As the brief says v2 did, I wrote each new file
to a scratch path in the worktree (`.pdca-scratch/`), built a `diff -u` hunk against the
worktree file, and applied it with `git apply`. Checked: `patch.diff` applied with
`git apply --cached` onto `a36826c` in a scratch index gives a hook and a publisher wrapper
that `cmp` reports byte-identical to the drafts. A fresh clone at `a36826c` with
`git apply patch.diff` gives the same hook too.

## Readings of the brief (where I had to decide)

1. **`GIT_PAGER` blocked vs `GIT_PAGER=cat git log` allowed.** The brief lists both. I
   reconciled them with a safe-value rule. `GIT_EDITOR` / `GIT_SEQUENCE_EDITOR` /
   `GIT_PAGER` and `core.editor` / `core.pager` / `sequence.editor` / `pager.*` pass only
   when the value is one of `"" true false : cat less more`, optionally followed by
   `-flags` (`_SAFE_PROGRAM` `:154`). Any other value, or a variable, blocks. So
   `GIT_EDITOR=true git commit` passes, and `GIT_SEQUENCE_EDITOR="sed -i …" git rebase -i`
   is blocked.
2. **The shim's local-remote exemption covers any push shape**, not only a protected
   `<dst>`. The brief says the shim "allows a push whose `<remote>` is a filesystem path …
   a local repository is never the host". I first built it narrow (protected list only).
   Running the driver suites under the real shims then showed the narrow form breaks the
   driver's own code under test: `integrate.py:737` does `git push --force origin <branch>`
   to fixture bare repos. `--receive-pack` / `--exec` stay blocked even for a local remote,
   because they run a command (test cell at `test_guard_shim.py:476-502`). The text hook
   has no real git, so it never exempts.
3. **`git push <remote>` with no refspec is blocked.** That follows the grammar's letter
   (`<remote> [<src>:]<dst>`); bare `git push` is allowed as the brief says. The message
   tells the model to write `git push <remote> HEAD`. This is a judgment call: it adds no
   safety over bare `git push`, which the brief allows. Loosening it is one line in
   `_push_reason` (`:856-858`).
4. **A variable in `-C` / `--git-dir` / `--work-tree` passes**, e.g.
   `git -C "$PDCA_WORKTREE" push origin fix/x`. The brief says "a `$VAR` anywhere" in a
   push is blocked. These options only pick the repository. The text hook never resolves
   a remote, so the verdict is the same for any value. Claude builders write
   `$PDCA_WORKTREE` a lot. Everything after the `push` verb must still be literal.
5. **A dynamic command word** is judged by its basename when the basename is static
   (`"$PDCA_WORKTREE/run.sh"` → `run.sh`, not judged). It is blocked when the basename
   itself is dynamic or a glob (`$(which git)`, `$GIT`, `g?t`), per `_unknown_name` `:1135`.
   Cost: `"$PY" -m unittest` is blocked.
6. **The same rule class, completed.** Extra command-running config keys (`pager.*`,
   `core.gitProxy`, `gpg.program`, `gpg.*.program`, `diff.*.textconv`, `difftool.*.cmd`,
   `mergetool.*.cmd`, `core.alternateRefsCommand`, `uploadpack.packObjectsHook`) and verb
   flags (`difftool -x/--extcmd`, `grep -O`, `clone -u`). For the claude leaf there is no
   shim to catch a nested `git push`/`gh` inside these, so leaving them open would mirror
   the `core.fsmonitor` miss that refuted v2. `export` of a guarded `GIT_*` variable is
   judged too (`_run_reason` `:1192-1197`).
7. **Fail-closed details.** A git verb git doesn't ship is blocked, since it may be an
   alias (`_GIT_VERBS` `:124`). I dropped `credential` from v2's verb list. A `<dst>` under
   `refs/` other than `refs/heads/`, or `tags/…`, is blocked; `heads/x` is read as `x`
   (git can match `heads/main` to `refs/heads/main`). A lease to `HEAD`/`@` is blocked
   (the branch isn't known). `--force-if-includes` is blocked even with a lease, since
   it's not on the grammar. A `gh pr create` flag the guard doesn't know is blocked,
   because it could take `--draft` as its value (`gh pr create --title --draft` is
   correctly blocked). A shell with no script file is blocked: bare `bash`, `bash < f`,
   a pipe. A wrapper flag outside its grammar falls back to a token scan
   (`_scan_reason` `:1096`): blocked only if a later token names `gh`, `git`, a shell,
   `eval` or `busybox`. So `env -S 'gh pr merge 5'` is blocked and
   `timeout --preserve-status 60 cargo test` passes.
8. **`--argv` judges only the git config the environment sets** (`GIT_CONFIG_PARAMETERS`,
   `GIT_CONFIG_KEY_n`/`VALUE_n`), not `GIT_SSH_COMMAND` & co. In argv mode the
   environment can't be told apart from the operator's own (a custom
   `GIT_SSH_COMMAND`, a test's `GIT_CONFIG_GLOBAL=/dev/null` at
   `test_waves_quoted_paths.py:29`). Judging those would block every git call. Nested
   `git` / `gh` that a leaf's shell runs still go through the shims on `PATH`.

## Costs and known false blocks (for the human to weigh)

- **Speed under the shims.** Every `gh`/`git` call a non-claude leaf makes now starts
  Python. Measured on five git-heavy driver test modules (178 tests): **15 s without the
  shims, 147 s with them** (215 s before I trimmed the hook's start-up). Per call: 33 ms →
  20 ms, from `python3 -I -S` in the shim (which also keeps a leaf's `PYTHONPATH` out of the
  hook), lazy `json`/`subprocess`/`shlex` imports, and no `typing`/`fnmatch`. About 9 ms
  more is the hook compiling on every run. Importing it as a module would let Python cache
  the `.pyc`, but that changes the shim shape the brief specifies. I didn't do it; it's a
  possible follow-up.
- **One driver test fails under a codex builder's shims**:
  `test_merge_third_remote.py:220` writes `git config remote.other.fetch …`, which the
  brief blocks for every verb. That was 1 failure out of 178 in the run above. It only
  matters when a codex builder runs that suite. The claude builder has no shims.
- **Claude's usual commit/PR shapes are blocked** by the brief's own rule ("command
  substitution anywhere in a `gh` or `git` command"): `git commit -m "$(cat <<'EOF' …)"`,
  `gh pr create --draft --body "$(…)"`, `git diff $(git merge-base …)`. The block message
  points at `-F <file>` / `--body-file`.
- **`gh` pushing a branch for you is blocked through the shim.** `gh` runs
  `git -c credential.helper= -c credential.helper=!"<gh>" auth git-credential push …`;
  `strings /usr/bin/gh` (2.103.3) shows `credential.helper=` and
  `!%q auth git-credential`. `credential.*` is on the brief's list, so the
  `template/AGENTS.md.jinja` text tells the leaf to push first, then
  `gh pr create --draft`. Not verified: whether `gh pr create` also writes
  `branch.<b>.gh-merge-base` config (would be blocked as `branch.*`). That would need a
  live `gh pr create`, which this offline cycle can't run.
- **Stated limits I did not close** (outside the brief's closed wrapper set, "a program
  the leaf runs"): `find … -exec git push …`, `setsid`, `watch`, `parallel`, `script -c`,
  `ssh host …`, `python -c`. For a codex leaf the shims still catch a nested `git`/`gh`
  that is looked up on `PATH`. For the claude leaf they pass. `gh api -H
  'X-HTTP-Method-Override: PUT'` passes; GitHub's REST API isn't known to honour that
  header.

## The test (`template/tests/test_guard_shim.py`)

All cells drive the REAL hook file (`HOOK` `:21`) as a subprocess, the REAL
`guard.shim_env`, and the REAL `leaves.do_build`. They assert exit codes, stdout, the
bare repo's refs and the leaf's env, never a new Python symbol. So the red leg runs the
old hook and fails on verdicts, not on import.

- `CommandMode` `:195-265`: the brief's must-block (`MUST_BLOCK` `:50`, 84 cells) and
  must-allow (`MUST_ALLOW` `:137`, 36 cells) tables through `--command`. The ⁺ cells go
  through `--argv` with the handshake (`ARGV_BLOCK` / `ARGV_ALLOW` `:177-192`). Plus a
  quoted-argument cell and the `$PDCA_PROTECTED_BRANCHES` cells (`develop,main` →
  `HEAD:develop` blocked, `HEAD:trunk` allowed; unset → built-in). `_clean_env` (`:39`)
  strips an outer `PDCA_PROTECTED_BRANCHES` / `GIT_CONFIG_*` so the verdicts can't drift
  when a leaf runs the suite.
- `ShimEnv` `:373-565`: a bare repo with a space in its path stands in for the host. The
  work repo's `origin` is an scp-style URL (`pdca-test.invalid:<bare>`) served by a fake
  `core.sshCommand` that runs `git-receive-pack` on the bare repo and leaves a mark. A push
  the shim lets through really lands, and nothing leaves the machine. Cells: a protected
  push is blocked before git runs (no ref, no mark), with a positive control that a
  feature-branch push does land; any push to a local `origin` / a literal path passes
  through the shim while `--command` blocks it; `--receive-pack` stays blocked;
  `git status` runs the real git; the caller's stdin reaches the real git; the `gh` shim
  judges `"$@"`; no real git → no git shim; the **old hook** (embedded verbatim from
  `a36826c`, `_OLD_HOOK` `:268`) under the new shim with an open stdin pipe returns 2
  promptly and the real git never runs.
- `DoBuildWiring` `:568-650`: a generic builder sees `gh` and `git` both resolve into the
  first `PATH` entry (`pdca-guard-*`), its `git push origin HEAD:main` exits 2 (cfg.root is
  no repo, so only the shim can answer 2), and `PDCA_PROTECTED_BRANCHES` holds
  `main,master,release/*,release/0.59` for a brief targeting `release/0.59`. A claude
  builder gets the variable and no shim.

The old hook is embedded rather than read with `git show a36826c:…` at test time,
because CI's shallow checkout wouldn't have that commit. Embedding was scripted from
`git show` and checked equal (`.pdca-scratch/embed_old_hook.py`).

## Verification run

- **C4 gate, the project's own runner** (`engine/scripts/run-verify.sh` with
  `PDCA_BUNDLE` / `PDCA_WORKTREE`): `PDCA-EVIDENCE: C4 PASS — red without the fix, green
  with it`. Green: `Ran 21 tests … OK`. Red: `Ran 21 tests … FAILED (failures=102)`, with
  failing tests in all three classes (12 test methods, every new one). The tree was
  restored byte-equal to `patch.diff` afterwards.
- Offline driver suite (`cd template && PYTHONPATH=src python3 -m unittest discover -s
  tests`): `Ran 2970 tests … OK (skipped=2)`, including the regression guard
  `test_driver_slice.BuilderGuard`, which is unedited. `test_publish_slice.PublisherGuard`
  passes too: the claude publisher env has no `PATH`, the codex one is shimmed.
- Root suites (render + `copier update` compat, copier 9.19.1): `Ran 52 tests … OK` on a
  clean clone at `a36826c` + `patch.diff`. In the worktree itself, `UpdateCompat`
  `setUpClass` errored once: my scratch probe repo (`.pdca-scratch/probe/w`) was picked up
  as an embedded submodule. That's a scratch artifact, not the patch; the gates rebuild
  with `git clean -ffdxq` (`worktree.py:260`), which removes it.
- Docs: `lint_docs: OK`; `docs_links: 631 relative links … 0 broken`;
  `render_site --check: link audit OK`.
- Commit-readiness: the target has no formatter or pre-commit config (no
  `.pre-commit-config.yaml`, no ruff/black settings). `git diff --check` is clean and all
  changed `.py` files compile. Line lengths are within the repo's existing range (it
  already has lines of 104–110). DCO sign-off is added by publish (`commit -s`).

## Refute the test (forced)

- **(a) Genuine red? Yes.** `run-verify.sh` reverted every production hunk (hook,
  `guard.py`, `leaves.py`, docs) and kept the test: 102 subtest failures across
  `CommandMode` (the tables, `--argv`, protected list), `ShimEnv` (git shim, old-hook,
  `gh` "$@", local exemption) and `DoBuildWiring` (both cells). On the old code the
  `git push origin HEAD:main` cell really pushed into the bare repo through the fake ssh,
  so the ref existed and the assertion failed. No network.
- **(b) Production path? Yes.** Every cell runs `template/.claude/hooks/builder_guard.py`
  as a subprocess, `pdca_harness.guard.shim_env`'s written shims, and
  `pdca_harness.leaves.do_build`. Nothing is copied or mocked. The fake `gh` and fake ssh
  stand in for the network ends only, and the real `git` binary runs in every git cell.
- **(c) Fixture includes the fault? Yes.** The protected push targets a remote that
  really accepts it (the positive control in the same test proves a push the shim allows
  does land). The old-hook cell installs the actual base hook, not a stub. The
  claude-builder cell spawns through the real `claude` family profile (native guard,
  stream flags).

No external dependency was missing (`gh` 2.103.3 and git 2.53.0 are installed; the test
uses a fake `gh` on `PATH`), so there is no NEEDS-HUMAN dependency item.

## Ruled out

- **A shell fast path in the shim** (pass `status|log|diff…` without Python). It would
  cut the cost above, but it puts a second rule source in shell, which the brief rules out
  ("one rule source for the hook and both shims").
- **Exempting `gh`'s exact `credential.helper` form.** It would keep `gh pr create`'s
  self-push working, but the brief lists `credential.*` with no exception. Left for the
  human.
- **Keeping v2's "judge every later word" scan.** The plan review replaced it with the
  closed wrapper set. The scan survives only as the fallback for a wrapper flag the guard
  can't read.
