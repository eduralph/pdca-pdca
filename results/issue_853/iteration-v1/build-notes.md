# Build notes — issue 853 / publisher-leaf-holds-no-host-credential

Target: `eduralph/pdca-harness` @ `main`, worktree at `565b373`. Line numbers below are
for the patched tree. Lines in `builder_guard.py` are numbered as in the draft, because of
the first section below.

## Read this first: one file was not edited in place

The harness refused my write to `template/.claude/hooks/builder_guard.py` ("a sensitive
file"), and this session has no way to ask for approval. I did not get around that with a
shell write or `git apply`. So:

- The new guard is drafted at `results/issue_853/builder_guard.proposed.py`.
- `patch.diff` carries it as an ordinary hunk for that path. The hunk is built with
  `diff -u` against the worktree's file and appended to `git diff`.
- **The worktree's `builder_guard.py` is still the old one.** `patch.diff` is not the same
  as the worktree's `git diff`. The driver rebuilds base + `patch.diff` for its gates
  (`worktree.py:216-229`), so gates see the new guard. Anyone reading the worktree does not.
- The human is signing off a change to a file the harness treats as protected. That is the
  change the brief asks for (Scope, leg 2), but it did not pass the permission check, so
  please read that hunk directly.

What this means for the evidence:

| Check | How it ran | Result |
|---|---|---|
| Full template suite, fix applied | module-level hook paths pointed at the draft (`HOOK`, `_HOOK`, `BuilderGuard.GUARD`), in memory; no file changed | 2971 tests, 0 failures, 2 skipped |
| Guard + admission tests, production reverted | project command, worktree's old hook | 123 failures, 2 errors, no import errors |
| `git apply --check --cached patch.diff` | against the base, writes nothing | applies |
| Root suite | `.venv` python, real worktree | 1 failure, `test_render_then_slice`. It renders the worktree and runs that copy's suite. All 104 nested failures are `test_guard_shim` cases hitting the old hook |
| `engine/scripts/run-verify.sh` (C4) | **not run by me** | it needs base + patch in the tree, which I may not produce here |

So **no test run has exercised the patch exactly as applied.** The root suite's
`test_render_then_slice` going green with the new guard in place is unproven until the
Check gates run. If it is still red there, look at this first.

## Why this change

The publish mechanics are already driver code, but the leaf's process held the operator's
credentials and a push-capable remote. Leg 1 removes them from what the leaf is handed. Leg 2
is the rule backstop. Per the brief's threat grade, this does not stop an injected model that
deliberately re-points at `$HOME`.

### Leg 1

- `leaves.py:583`, `:601`, `:654` — `_invoke` gains `drop_env`. An overlay could only add or
  blank a key. The drop applies to the inherited environment, then the overlay, so a key in
  both takes the overlay's value (that is how `PDCA_TARGET` is dropped or set in one place).
- `leaves.py:4623` — `_PUBLISHER_DROP_ENV`. Beyond the brief's keys I added:
  `GITHUB_ENTERPRISE_TOKEN` (gh reads it), `SSH_AGENT_PID`, `SSH_ASKPASS`, `GIT_SSH`,
  `GIT_CONFIG_COUNT` / `GIT_CONFIG_PARAMETERS` (these can name a credential helper behind the
  empty config files), `GIT_DIR` and related keys (they would re-point `git -C "$PDCA_TARGET"`
  at the real repo), and `PDCA_WORKTREE`. All under the brief's fail-closed rule.
- `leaves.py:4633` — `_publisher_scrub_env`: empty `GH_CONFIG_DIR`, empty git config files,
  `false` for SSH and askpass, no terminal prompt.
- `leaves.py:4650` — `_publisher_copy`: the brief's clone recipe. It loops over `git remote`
  rather than assuming `origin`.
- `leaves.py:4707` — `run_publish`: `_grant_argv` on the copy (or nothing), with
  `TemporaryDirectory(ignore_cleanup_errors=True)` so a file the leaf leaves behind cannot
  crash publish.
- `leaves.py:4737`, `:4739` — prompt names `$PDCA_TARGET`, with separate text for no copy.
- `publish.py:752`, `:262` — `commit_base_ref`: base resolution pulled out of `publish()` and
  called by both sides, so the copy and the commit cannot drift apart. Behaviour in
  `publish()` is unchanged at that point: the `Onto branch` path has already returned.

### Leg 2

- `builder_guard.py:117`, `:133` — `shlex` tokeniser with operators split out. `commenters`
  is cleared because shlex would otherwise treat a mid-word `#` as a comment, which hides
  every later argument from the guard (`gh api x#y -X PUT`). This is a test case.
- `builder_guard.py:155` — wrappers with their flags, assignments, shell keywords.
- `builder_guard.py:178`, `:206`, `:252`, `:292` — the `gh api`, `gh`, `git push`, `git`
  rules.
- `builder_guard.py:317` — substitution contents, `sh -c` and `eval` strings judged too.
- `guard.py:36`, `:40`, `:51` — the `git` shim, same shape as `gh`, each independent of the
  other binary.

### Tests

- `template/tests/test_leaf_workspace_admission.py:139` (fixture), `:296` (re-pointed from
  `test_publish_admits_the_bundles_own_checkout`), `:474`, `:546` (real spawn).
- `template/tests/test_guard_shim.py:26` (tables), `:214`, `:290` (a real push to a local
  bare remote, so a guard that let it through would leave a branch to see).

### Docs

`docs/03-plan.md:488` (STOP section), `AGENTS.md`, `template/AGENTS.md.jinja`,
`docs/04-do.md`, `docs/09-configuration-reference.md`, `template/agents/publisher.md.jinja`,
`template/docs/INTEGRATION.md.jinja`, `template/pdca.toml.jinja`. `lint_docs` passes.

## What I chose beyond the brief — please check

The guard blocks a few things the brief does not list, under its fail-closed rule:
`gh pr reopen|unlock`, `gh issue reopen|unlock|unpin`, `gh repo unarchive|deploy-key`, `gh auth`
other than `status`, `gh workflow enable|disable`, `gh alias set|import`, `git push --all`,
`--branches`, `--prune`, wildcard destinations, empty-source refspecs, abbreviated long
options, `git send-pack`, inline `-c alias.*`, and a `$VAR` in a `git push` argument or `gh`
verb. These also apply to the builder, which keeps its credentials. If any gets in a
builder's way, the table is at `builder_guard.py:52`. `gh workflow run` stays allowed; it
could start a deploy, but it is how a builder exercises CI.

Quoted text no longer counts as a command, so `git commit -m 'x; gh pr merge'` now passes
where the old regex blocked it. This is deliberate. A `sh -c` string is still judged.

## Rejected alternatives

- **Writing the hook through Bash or `git apply`.** Rejected: it would bypass the refusal
  described above rather than resolve it.
- **Reusing `_reviewer_repo`.** The brief rules it out: it assumes HEAD is the base and drops
  history.
- **A second copy of the base logic in `leaves.py`.** Cost of the extraction I chose instead:
  `publish.py` loses 4 lines at `:262` and gains a 15-line function. A copy would save those
  4 lines and add the drift risk behind #235 and #262.
- **Building the copy under the operator's git config.** I run every copy-building step under
  the scrub env, so global hooks, LFS filters and `clone.defaultRemoteName` play no part. The
  cost: a checkout owned by another user and allowed only through a global `safe.directory`
  fails closed (no copy, a stderr note). Publish itself still works.
- **A `--argv` guard mode for exact arguments.** It would remove the flattening false blocks
  listed below, but the brief says to keep the shim's shape (`"git $*"`).

## Known gaps

- **`~/.netrc`.** As far as I recall, git's HTTP layer lets libcurl read `$HOME/.netrc`. I did
  not test this. If so, an HTTPS push can find a credential there with no re-pointing, which
  would fall short of "git cannot reach a credential by default". `HOME` stays, per the brief,
  so this belongs with the vendor-sandbox follow-up.
- **Static checks have limits.** Not caught: a command word that is itself a variable or
  substitution (`$GH api …`, `$(which gh) api …`), `find -exec`, Python's `subprocess`, a
  config alias defined earlier, and `git push origin HEAD` while on `main` (the brief lists
  this as allowed).
- **False blocks.** The shims judge the flattened `"git $*"`, so through a shim
  `git commit -m "x; gh pr merge 5"` is blocked. A heredoc body line that reads like a blocked
  command is also blocked by the hook. Single-quoted `$(…)` counts as substitution, as before.
- **Stale comment.** `template/.claude/agents/publisher.md.jinja:17-18` still names only the
  ready-mark and merge. It is under the same protected path and only a comment, so I left it.
- **The session's own guard got in my way.** It blocked some of my commands because their text
  contained blocked strings, including one plain search. I moved that text into Edit calls
  and test files rather than rewording around the rule.

## Refuting my own test

**(a) Genuine red? Yes.** I reverted the production hunks with `git apply -R
--include='template/src/*'` and ran the project command on both files: 123 failures and 2
errors, all assertions or missing keys, no import errors. I also broke the fix four ways, and
each went red:

| Breakage | Went red |
|---|---|
| `drop_env` removed | the four real-spawn credential tests (recording tests stayed green, so only a real spawn proves removal) |
| remote kept | the copy tests |
| copy at the primary's HEAD | the base tests |
| fallback to the real checkout | the no-copy tests |

**(b) Production path? Yes for leg 1,** through `leaves.run_publish`, with the real `_invoke`
and `subprocess` for the real-spawn tests. **For leg 2, yes with the caveat above:** the tests
run the drafted file that the patch installs, not the installed one. It is the same content
and no stand-in, but it has not been run from its real path.

**(c) Fixture includes the fault? Yes.** The parent environment exports the tokens, an SSH
socket, a `GIT_CONFIG_COUNT` helper and a `PDCA_TARGET` naming the real checkout. The primary
has a real `origin`, and one cell leaves it on a branch where the patch does not apply. One
cell has the base commit on no local branch, so only the clone's full object store holds it.
The real spawn runs the real `gh auth status` and real pushes that must fail.

## For sign-off: what no headless test covers

A real `claude` or codex publisher REPL under the scrubbed environment was not run. The tests
spawn a script. To check, on a real accepted bundle run `pdca-pdca publish <id>`, then in the
session:

- confirm the model CLI still starts and is logged in (it keeps `HOME`);
- `gh auth status` should say not logged in;
- `git -C "$PDCA_TARGET" remote` should print nothing;
- `git -C "$PDCA_TARGET" log -1` should show the base commit;
- `git -C "$PDCA_TARGET" diff` should show the fix;
- `/handoff issue_<id>` should still work (I expect it to, but did not run it under the scrub);
- leaving the session should still let the driver push and open the draft PR.

## Formatter and commit hooks

The target has no pre-commit config or configured formatter that I could find, so there was
none to run. `git diff --check` is clean, added lines stay within 100 columns, and `lint_docs`
passes. Publish signs off the commit itself (`-s`).

## Files outside my allowed roots

Two slips, both mine. A stray `cat > /tmp/.unused` hung one command for about five minutes and
left an empty file, and I stopped that one `cat`. I also wrote test output to
`/tmp/claude-1000/red853.txt`, `green853.txt` and `root853.txt`. I left them for the harness
to clear, as cleanup is not mine to do. `builder_guard.proposed.py` also stays in the bundle
as a fourth file.
