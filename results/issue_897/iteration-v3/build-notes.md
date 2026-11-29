# Build notes — issue 897 (child-1 of #853), iteration 3: the publisher leaf holds no host credential

Target: `eduralph/pdca-harness @ main`, built in the lane worktree
`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0` at `a36826c` (the bundle's
`stack-base-tip`). Every `path:line` below is on that tree with this patch applied.

This iteration starts from iteration 2's patch (`iteration-v2/patch.diff`, applied
unchanged) and answers the two findings the round-2 carry-forward sent back. Nothing else
in the design moved. The 10 deferred findings are left for the human (end of file).

## 1. The copy's `git diff` now shows the files a patch adds or renames

**The finding.** `_publisher_copy` ran a plain `git apply`, so a file the patch adds stayed
untracked. The leaf is told "`git diff` shows the change", but its `git diff --stat` listed
only the edited files. A publisher could write that the fix ships no test.

**The fix** — `template/src/pdca_harness/leaves.py:4765-4770`:

```python
git(dest, "apply", "--index", str(patch.resolve()))
git(dest, "reset", "-q", "--intent-to-add")
```

`--index` applies the patch to the index and the work tree. The mixed reset then puts the
index back to HEAD, but keeps every path the patch added as an intent-to-add entry. So the
whole patch is in the work tree, nothing is staged (`git diff --cached` is empty), nothing
is committed (HEAD is still the base), and `git diff` lists edits, new files, deletions and
both names of a rename.

**Why not the reviewer's one flag, `git apply -N`.** I tried it on git 2.53 in a scratch
repo first: `-N` marks a new file, but the new name of a renamed file stays untracked
(`?? y.txt`; `git diff --stat` shows only `x.txt | 1 -`). Then I put `-N` alone into the
production line and ran the module: the two rename subtests failed (2 failures) and the
add subtests passed. The two-command version passes both. The cost is one extra git call
on a local clone.

**Git versions.** `git reset -N` is in git 2.0 (`RelNotes/2.0.0.adoc`); `git diff` shows
intent-to-add paths as new files since 2.19 (`RelNotes/2.19.0.adoc`). The scrub already
needs 2.32 (`GIT_CONFIG_GLOBAL`), so this adds no new floor. I also checked a delete patch
and a mode-change patch by hand: both show in `git diff --stat`, nothing staged, HEAD
unchanged. A rename with similar contents shows as `R old -> new` in status and as
`old => new` in `--stat`; with dissimilar contents as ` D old` + ` A new`. Either way the
new name is visible.

**Text brought in line** (they now say new and renamed files show too): docstring
`leaves.py:4715-4718`, prompt `leaves.py:4824-4827`, role prompt
`template/agents/publisher.md.jinja:68-69`, docs `docs/03-plan.md:528`.

**Tests** (`template/tests/test_leaf_workspace_admission.py`):
- Fixtures `_ADD_PATCH` (the usual fix PR: the edit plus a new `tests/test_new.py`) and
  `_RENAME_PATCH` (`x.txt` → `y.txt`), `:103-122`.
- `test_publish_copy_diff_shows_the_files_a_patch_adds_or_renames` (`:508-529`), recording
  path: for each patch, the copy's status, its `git diff --name-only`, nothing staged, HEAD
  at the base, the log unchanged. `_inspect` reads status and names with `--no-renames`
  (`:323-330`), because whether git pairs a rename depends on how alike the two files are.
- `test_real_spawn_diff_stat_lists_the_files_a_patch_adds_or_renames` (`:1024-1040`), real
  spawn: the leaf's own `git -C "$PDCA_TARGET" diff --stat` must name `tests/test_new.py`
  (resp. `y.txt`) beside `x.txt`, and HEAD is the base. This is the reviewer's repro.

Against iteration 2's plain `git apply` (production line swapped back, test kept), the
module gave 4 failures, exactly these cells, e.g. `'tests/test_new.py' not found in 'x.txt
| 1 +\n 1 file changed, 1 insertion(+)'`.

## 2. T3 Runtime: real vendor CLI login, `/handoff`, and the driver's draft PR

**The finding.** "Confirm real vendor CLI login/handoff and GitHub draft-PR creation after
scrubbing": the publisher in the tests is a shell script, and the host's `gh pr create` is a
recording stand-in. I split it into what can be tested offline with the real programs, and
what cannot.

### Now tested offline, with the real programs, in a real scrubbed spawn

- **`/handoff`** — `test_real_spawn_handoff_still_passes_under_the_scrub` (`:1107-1135`).
  The rendered `/handoff <id>` command runs `python3 .claude/hooks/handoff_guard.py --check
  <id>` from the project root (`template/.claude/commands/handoff.md.jinja`). The cell
  copies the real hook into the fixture root, links `src` to the production package, writes
  a minimal `pdca.toml`, and has the leaf write the two texts and run that very command
  inside the real spawn (with the suite's own interpreter). It asserts exit 0, `PASS`, the
  pass recorded in `$PDCA_HANDOFF_STATE` (the driver's session channel), and no complaint
  from the driver's reap. The hook needs no git, `gh` or network, only
  `PDCA_HANDOFF_ROLE` / `PDCA_HANDOFF_STATE`, which the overlay sets after the drop.
- **The Claude CLI's login** — `test_real_spawn_claude_still_logs_in_with_what_the_scrub_keeps`
  (`:1148-1191`). Runs the real `claude auth status --json` inside the leaf. I checked first
  that it answers from the environment and its config directory alone (0.12 s, no network):
  empty HOME → `loggedIn: false`; a fake `ANTHROPIC_API_KEY` → `api_key`; a fake
  `CLAUDE_CODE_OAUTH_TOKEN` → `oauth_token`. The cell uses a throwaway HOME and removes
  every operator `CLAUDE*` / `ANTHROPIC_*` variable, so the operator's own login plays no
  part. Cases: API key kept → same answer as outside the leaf; OAuth token kept → same;
  the API key with `[families.claude] auth_env = []` → the leaf does not log in with it.
  Each case first shows the login works without the scrub, else it skips.
- **The Codex CLI's stored login** — `test_real_spawn_codex_still_finds_its_stored_login`
  (`:1194-1232`). `codex login --with-api-key` stores a throwaway key under `CODEX_HOME` or
  `~/.codex` (no network); `codex login status` inside the leaf must show that key's last
  five characters. My first version only checked "Logged in", and a mutation showed why
  that is not enough: with HOME dropped, codex falls back to the account's real home and
  reports the operator's own login (`Logged in using ChatGPT`). The assertion never prints
  codex's output, since a login found elsewhere names an account.
- **The driver keeps its credential** — `_real_publish` now records which keys of the
  DRIVER's own environment the run changed (`:738-747`); the end-to-end cell asserts none
  (`:1095-1096`), beside its existing check that the driver's `gh pr create --draft` held
  the driver's token. Only `cli.py:435-437` (`rehearse`) writes `os.environ` in the
  package, so this is safe to assert.

The two CLI cells skip when the binary is not installed (as the `gh` cell does). On this
host both ran: Claude Code 2.1.321, codex-cli 0.163.0. Gemini is not installed here.

### One-off live check (not in the suite; it uses the network and my real login)

Scratch script `.cache/scratch-897/live_check.py` in the lane worktree. It calls the
PRODUCTION `leaves.run_publish` with a command-mode, claude-family, interactive publisher
whose argv is a shell script; the parent environment is this host's own, minus this Claude
Code session's variables (as a driver started from a terminal), plus a `GH_TOKEN`. The leaf
script ran the real CLIs. Result (only non-identifying fields printed):

```
leaf: claude auth status: {'loggedIn': True, 'authMethod': 'claude.ai', 'apiProvider': 'firstParty'}
leaf: claude -p exit: 0 | reply: OK
leaf: gh auth status exit: 1
leaf: holds GH_TOKEN: False | SSH_AUTH_SOCK: False | PDCA_TARGET: True
leaf: git remote in copy: ''
leaf: git diff --stat in copy: ['tests/test_new.py | 1 +', ' x.txt             | 1 +', ...]
leaf: git ls-remote https: fatal: transport 'https' not allowed
driver: still holds GH_TOKEN: True
copy removed: True
```

So on this host a real Claude publisher still logs in with the operator's stored
subscription login (it lives under HOME, which the scrub keeps) and completes a real model
turn (`claude -p … --model haiku --no-session-persistence`), while the same process has no
`gh` login, no token, no remote and no transport.

### What only the human can confirm (no honest offline test exists)

These need the vendor's servers, a cloud account, or GitHub itself, and opening a PR is not
the builder's to do:

1. **A real draft PR opened by the driver after a scrubbed leaf.** The driver's environment
   is untouched (asserted), and its `gh pr create` is the same call as before this patch,
   but GitHub was not contacted. Steps: in the patched instance run `./scripts/pdca publish
   <id>` for a real accepted bundle. In the publisher session check `gh auth status` (not
   logged in), `git -C "$PDCA_TARGET" remote` (prints nothing), `git -C "$PDCA_TARGET" diff
   --stat` (the whole patch, new files included), `git ls-remote
   https://github.com/eduralph/pdca-harness.git` (`transport 'https' not allowed`); run
   `/handoff issue_<id>` (PASS); exit. Then confirm the driver pushed the branch and opened
   the DRAFT PR.
2. **Other model-login routes.** Bedrock / Vertex: `claude auth status` reports Bedrock
   "logged in" with or without AWS keys, so it proves nothing there; only a real model turn
   on that route does. Codex and Gemini: a real turn with the operator's login. Steps: with
   the route configured, start the publisher (`./scripts/pdca publish <id>`) and see that
   the session answers.

## Mutation checks (do the new cells bind?)

Each run: one textual change to `leaves.py` (scratch `mutate.py`), the cells run, the
fixed file copied back and checked with `cmp`.

| Production change | Result |
|---|---|
| plain `git apply` (iteration 2) | 4 failures: both diff cells, both patches |
| `git apply --intent-to-add` alone | 2 failures: the rename subtests |
| handoff env not merged into the overlay | handoff cell fails |
| family `auth_env` ignored (`keep = ()`) | Claude cell: API-key and OAuth cases fail (`{'loggedIn': False, 'authMethod': 'none', …}`) |
| `HOME` and `CODEX_HOME` added to the drop list | Codex cell: both subtests fail (after the key-tail fix above) |

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes.** The C4 gate (`./engine/scripts/run-verify.sh`, run with
  `PDCA_BUNDLE` / `PDCA_WORKTREE` set under `timeout 1200`): green leg `Ran 48 tests … OK`;
  red leg (production hunks reverted, test kept) `Ran 48 tests … FAILED (failures=64)`, no
  `ERROR`, no `_FailedTest`; verdict `PDCA-EVIDENCE: C4 PASS — red without the fix, green
  with it`. 33 of 48 test methods fail on red. Every new cell is among them, failing on an
  assertion about the defect: the recording diff cell on `the spawn was grounded on no copy
  at all`; the real-spawn cells (diff, handoff, Claude, Codex, end-to-end) first on `GH_TOKEN
  reached the leaf (removed, not blanked)`. That red is the defect itself, so for the
  cells whose own subject is "still works", the mutation table above is the evidence that
  they can fail for their own reason. Against iteration 2's code, the diff cells fail on
  their own assertions (4 failures, section 1). The worktree was back at exactly
  `patch.diff` after C4 (`git diff | cmp - patch.diff`).
- **(b) Production path? Yes.** Every real-spawn cell restores the original `_invoke` and
  calls `leaves.run_publish` (or `publish.publish` for the end-to-end cell), so the real
  drop, scrub, copy (with the new `--index` / `reset -N`) and `subprocess.run` of the leaf
  all run. Inside that leaf run the real hook file (a byte copy of
  `template/.claude/hooks/handoff_guard.py`, importing the production package through a
  symlink), the real `claude` and `codex` binaries, and real git. The stand-ins are the
  leaf program itself (a shell script, the brief's "stub publisher leaf") and the host's
  `gh pr create` in the end-to-end cell.
- **(c) Fixture includes the fault? Yes.** The diff fixtures are the exact shapes that
  broke: a patch that adds a file and one that renames a file. The parent environment
  still exports every credential shape the brief names. Each Claude case first proves its
  login works without the scrub; the Codex cell identifies the fixture's own key, so the
  operator's real login (which the mutation showed is reachable) cannot pass for it. The
  handoff cell uses the real hook and a real session-state file.

## Verification runs (Python 3.14.4 via the instance venv, git 2.53.0, gh 2.103.3)

- Bundle test module from `template/` under `timeout 900`: `Ran 48 tests … OK`, nothing
  skipped (so the `gh`, `.netrc`, Claude and Codex cells all ran).
- C4 (`./engine/scripts/run-verify.sh`): PASS, as above.
- T3 (`./engine/scripts/run-suite.sh`, `timeout 2400`): root suite `Ran 52 tests … OK`,
  driver suite `Ran 2986 tests … OK (skipped=2)` (2,981 + this round's 5 new methods; the
  same 2 skips as iteration 2), `PDCA-EVIDENCE: root suite OK, driver suite OK`.
- T2 (`./engine/scripts/run-docs-check.sh`): `lint_docs: OK`, `render_site: wrote 70
  page(s) … link audit OK`.
- Leak scan of the C4 log: the only `sekret` line is the test's own fake `GIT_DIR` in a
  red-leg message; no `MESSAGING_TOKEN`, `DBUS_SESSION`, `XDG_RUNTIME`, `LS_COLORS` lines.

## Commit-readiness

The target has no formatter, no Python linter config and no active git hooks (no
`.pre-commit-config.yaml`, no `core.hooksPath`, only `*.sample` hooks). CI runs the docs
lint, the site render + link audit, the render check, docs-immutability (docs 03 and 09
are plain guides with no frontmatter, outside it) and DCO (`publish` signs off with
`commit -s`). `git diff --check` is clean and `py_compile` passes on both Python files.

## The whole patch, for reference (unchanged from iteration 2 apart from the above)

- `_invoke` gains `drop_env` (`leaves.py:602`); the spawn environment is
  `{**_inherited_env(drop_env), **(env or {})}` (`leaves.py:657`, helper `:583-586`). With
  neither argument the spawn inherits unchanged, so the other leaves are byte-identical.
- What the publisher may not inherit: names `:4627-4628`, never-kept prefixes `:4633-4634`,
  cloud prefixes `:4637`, name shape `_CREDENTIAL_NAME` `:4648-4650`, applied by
  `_publisher_drop_keys` `:4653-4672` with the keep list from `families.auth_prefixes`
  (`families.py:182-201`, on-values `_ON` `:179`).
- Scrub keys `_publisher_scrub_env` `:4675-4704`, including `GIT_ALLOW_PROTOCOL=none`
  (`:4703`). The brief's criterion says `file`; iteration 1's sign-off asked for no
  transport at all, because `file` let the leaf push into the real checkout by its path.
- The copy `_publisher_copy` `:4707-4778`: `publish.commit_base_ref` (`:4751`), no fetch,
  `mkdtemp(dir=primary.parent)` (`:4755`), `clone -q --no-checkout` (`:4757`), remotes
  removed (`:4758-4759`), detached (`:4760`), identity pinned (`:4761-4764`), patch applied
  as above (`:4769-4770`); fail closed with one stderr note.
- `run_publish` `:4781-4815`: shim composition kept; scrub, drop, copy (`:4798-4800`);
  `PDCA_TARGET` only with a copy (`:4804`); grant `_grant_argv([copy])` (`:4810`); copy
  removed in `finally` (`:4813`).
- One base-ref helper `publish.commit_base_ref` (`publish.py:752-773`), called by
  `publish.publish` (`publish.py:262`), `_publish_stacked` (`publish.py:483`) and the copy.
- `families.py`: `auth_env` field (`:94`), built-ins (`:118-119`, `:133`, `:139`).
- Docs: `docs/03-plan.md:496-548`, `docs/09-configuration-reference.md:187`.

Iteration 1's reasoning on rejected alternatives (`git archive`, `git worktree add`, a guard
instead of removal) still stands; see `iteration-v1/build-notes.md`.

## Not done, on purpose

- The 10 deferred findings in `deferred-findings.json` (the `gh auth token` keyring path,
  the Gemini and Azure-Codex login routes, the git-version floor of the config scrub, and
  the plan-level items) are human decisions; I did not act on them. One fact for the
  Gemini/route decision, unchanged from iteration 2: Claude Code knows more cloud switches
  than the two the brief names (`CLAUDE_CODE_USE_FOUNDRY`, `…_ANTHROPIC_AWS`,
  `…_ANTHROPIC_GOOGLE_CLOUD`, `…_MANTLE`); a publisher on those loses its cloud login and
  fails loudly.
- Iteration 2's code-review note that `publish.py:261` (`cut_from_tip`) repeats the
  wave-tip test `commit_base_ref` makes (`publish.py:768`). They agree today, and the note
  was not sent back. If wanted: `cut_from_tip = bool(wave_tip) and checkout_base ==
  wave_tip` (one line) ties the line-tip guard to the helper's choice.
- A reaper for `<repo>.pdca-publish-*` left behind by a SIGKILLed driver (code-review
  note, disk clutter only).
