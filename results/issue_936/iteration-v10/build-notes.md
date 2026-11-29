# Build notes — issue #936 (round 10: the round-9 sign-off's four changes)

Target: `eduralph/pdca-harness @ main`, built on the wave base `f4df6fb` (main + accepted
#934 + #935) in the worktree `/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l1`. Base lines are
written `f4df6fb:<file>:<line>`; plain `<file>:<line>` is the patched file.

## Starting point

The round-9 carry-forward is a set of human decisions on an approach the sign-off kept
("Keep the round-7 allow-list approach"), and it says they win where they conflict with the
brief. So this round starts from `iteration-v9/patch.diff` (it applied cleanly to `f4df6fb`)
and changes only what the four items name, plus what they force. No denylist or shell parser
came back: none of `_LAUNCHERS`, `_ShellLine`, `_launch`, `_claude_check_leaf`,
`_session_moves`, `_NODE_*` is in the patch.

Size: **126,416 bytes** (round 9: 124,191). The backstop is `patch_kb = 125`
(`pdca-pdca/pdca.toml:404`), compared as `patch_bytes / 1024`
(`src/pdca_harness/size_signal.py:490-491`), so the line is 128,000 bytes: this patch is
123.5 KB, 1.6 KB under it. To get there I trimmed wording, not checks (see "Trimmed").

## The four changes

### 1. No family = claude (Check reviewers and advisories only)

- `_check_leaf_confinement` (`leaves.py:3899-3946`): `claude = key in ("", "claude")`
  (`:3923`). A no-family leaf whose configured argv is outside the allow-list raises
  `_LeafNotSpawned` naming the word (`:3927-3928`), the same path as `family = "claude"`. One
  inside it is pinned to `families.BUILTIN["claude"]` (`:3944`; round 9 pinned it to
  `"generic"`, its patch.diff:744). So `_invoke` adds claude's stream flags
  (`leaves.py:678-681`) and passes the role as `--agent` (`leaves.py:141-143`), and #934's
  `_BashSandboxProbe` gets the stream it reads.
- Check leaves only: `_check_leaf_confinement` is called from the two Check sites alone
  (`leaves.py:4355`, `:4788`). The plan reviewer, builder, sign-off, publisher and Act paths
  never reach it.
- Knock-on: `_note_ignored_overrides` (`leaves.py:3886-3897`) now names only the fields the
  leaf's own `[families.<name>]` table sets. Round 9's second clause ("or a field where the
  resolved profile differs from the pinned one") would now fire for EVERY no-family leaf:
  resolved is generic, pinned is claude, so it would name nine fields of a
  `[families.generic]` table that does not exist. Round 9's own notes say that clause covered
  nothing a table field does not today.
- Tests: the three no-family rows that ran unconfined with a warning
  (`my-reviewer --flag`, `codex exec -C ~/src/claude`, `bash -lc "claude -p"`) are now
  refused rows, each naming `argv[0]` (`test_driver_slice.py:2278-2281`). The confined loop
  now asserts, for every row, which profile drove the spawn (`:2316-2320`): claude or no
  family → `stream-json` in the argv and exactly one `--agent`; any other family → neither.
  That makes the existing rows `no family, claude -p` (`:2220`) and
  `no family, [families.generic] stream_argv …` (`:2212`) the row the human asked for: a
  no-family `claude -p` leaf gets claude's stream flags AND its role through `--agent
  reviewer` (the `_leaf` helper sets `agent="reviewer"`). Both fail on round 9's code.
- `test_reviewer_target_git.py:48-50`, `:204`: that suite's reviewer and advisory had no
  family and an empty argv, so they are now refused. I set `family="codex"`: taken at its
  word, it is exactly the base path (nothing granted, no seed). `generic` would now write a
  deny-only seed and walk the real `$HOME`, which that suite (no fake host) never did.
- Docs: 05 (`docs/05-check.md:701`, `:862-868`, `:897-902`, `:916-917`), 09
  (`docs/09-configuration-reference.md:155`, `:179-182`), 11
  (`docs/11-troubleshooting.md:161-167`, `:169-174`), the template comment
  (`template/pdca.toml.jinja:833-834`).

### 2. Deny-only ("blocks-only") seed

- `_Confinement.blocks_only` (`leaves.py:3802`) replaces round 9's `seeds` field. It is set
  for a leaf of a family that is neither claude/none nor codex/gemini, whose argv is no
  allowed shape, and whose profile has no `settings_scope_argv` (`leaves.py:3935-3936`).
- `_seed_sandbox_settings(..., blocks_only=)` (`leaves.py:4013-4014`) then skips the
  project's network grant (`:4096`, was `f4df6fb:leaves.py:3734`) and writes the seed even
  when nothing is granted (`:4191`, was `f4df6fb:leaves.py:3820-3821`). Nothing else moves:
  the exemption branch is the base's, so with `unsandboxed_commands` set it prints the base's
  "NOT granted" line and grants nothing (`f4df6fb:leaves.py:3782-3818`); `enabled` and
  `failIfUnavailable` are never set; `_sandbox_argv` adds no scope flag (the profile has
  none). A failed write takes the base fallback (warn, run as before): the leaf is not
  confined, so there is nothing to refuse.
- Both sites now always call the seed writer (`leaves.py:4355-4358`, `:4788-4791`; round 9
  had `confine.seeds and …`, its patch.diff:735-736).
- Test: in `test_what_a_check_leaf_the_harness_does_not_confine_is_seeded`
  (`test_driver_slice.py:2398-2421`) the no-family row (now refused) became the
  `family = "other"` row (`:2409`). With a project network grant AND an exemption set, its
  seed holds the deny only (`_grants(seed) == {"sandbox": {}}`, plus `Read(//proc/**)`), and
  its argv is the configured one, no flag. Red on the base (which seeded it the network
  grant) and on round 9 (no seed). The old `family other, my-reviewer --flag` unchanged row
  moved here, because the unchanged table's contract is "no seed".
- The base fallback message said "the exemption did NOT take effect"; a deny-only seed has no
  exemption (nor did the base's codex network-only seed). It now says "the seeded policy did
  NOT take effect" (`leaves.py:4233`, was `f4df6fb:leaves.py:3848`). Tests assert only "did
  NOT take effect".
- Docs 05: the "Where it holds" row (`:703`) and the generic/custom paragraph (`:904-914`).

### 3. Operator filesystem rules kept literal

- `_operator_read_denies` (`leaves.py:3694-3711`) hands each `denyRead` / `allowRead` entry to
  `_user_scope_paths` as written; round 9 passed `entry.strip()` (its `leaves.py:3702`,
  `:3712`). Only a non-string or empty entry is skipped (round 9 also skipped a
  whitespace-only one).
- Test row: `denyRead` `"/srv/example "` and `allowRead` `"/srv/operator-secret/example "` in
  `test_a_confined_leaf_carries_the_operators_own_read_denies`
  (`test_driver_slice.py:2440`, `:2443`, `:2458-2459`, `:2468`). On round 9's code the seed holds
  `/srv/example` instead (seen in the cross-check below).
- Docs 05 "Your own settings" bullet says entries are read as written, spaces included.

### 4. `_spawn` clears the refused variables

`test_driver_slice.py:2167-2168`, exactly as specified. One honest note: `_fake_host`
(`test_driver_slice.py:771-773`) already clears the environment for every #936 leg, so on
its own this changes no outcome. To check the goal ("the suite passes on hosts that export
them") I ran the whole T3 suite on the final tree with `NODE_OPTIONS=--max-old-space-size=4096
CLAUDE_CODE_RESTRICTED=1` exported: root suite 52 OK, driver suite 2991 OK (2 skipped).

## Trimmed (to stay under the backstop)

- `test_a_check_leaf_that_names_claude_code_but_is_not_confined_is_warned_about` is folded into
  the main test's `unchanged` loop (`test_driver_slice.py:2370-2373`): the same count of the
  `set \`family = "claude"\`` line per row, both sites. No assertion dropped.
- Shorter: the `_operator_read_denies` docstring and its stderr line (`leaves.py:3733-3736`),
  the `_refuse_unspawned` docstring, the `_FAIL_STARTUP` comment (`leaves.py:4424-4426`),
  several test comments, and three docs 05 paragraphs (same rules, fewer words).

## Choices left open (what I picked, and why)

- **A custom family WITH its own `settings_scope_argv` and nothing granted** still gets no
  seed, exactly as on the base (round 8's fix: "take the base path exactly"). Item 2 names only
  families with no scope flag. Giving that case the deny too would need the "always write the
  deny" and "no network grant" halves of `blocks_only` split into two flags; I did not.
- **Whitespace-only entries** are now carried as written (an operator `denyRead: [" "]` is a
  path named ` ` under their config dir); only the empty string is skipped.
- **A deny-only seed is written for any unconfined family other than codex/gemini**, a
  non-Claude CLI included. Such a CLI never reads `.claude/settings.json`, so it is inert there.

## Ruled out

- Keeping `_note_ignored_overrides`'s second clause with a no-family special case (+2 lines):
  the clause catches nothing a table field does not.
- A new, separate confined row for "no family gets claude's flags": the carry-forward says not
  to grow the tables beyond the named rows, and the loop assertion pins it on every row.
- `family="generic"` in `test_reviewer_target_git.py`: see item 1.

## Tests (red → green)

Test file: `template/tests/test_driver_slice.py` (copy in this bundle), plus the stand-in
change in `template/tests/test_attempt_harvest.py` (unchanged from round 9) and the family
fix in `template/tests/test_reviewer_target_git.py`. The legs drive the REAL
`_run_review_sandboxed` / `_run_advisory_sandboxed` (and the dispatchers) through the real
`_invoke`; the only stand-in is the vendor CLI, `progress.run_with_heartbeat`, which receives
the final argv.

Rows: confined 16, refused 41 (round 9: 38, plus the 3 no-family rows), unchanged 3 + stub
mode (the 3 no-family rows went to refused, the `other` row to the seed test), each at both
sites.

Evidence, all run on this host through the project's scripts:

- **C4 gate**, `engine/scripts/run-verify.sh` with this bundle and the worktree: green leg
  `test_attempt_harvest` 24 OK, `test_driver_slice` 117 OK, `test_reviewer_target_git` 3 OK;
  red leg (production hunks reverted) `test_driver_slice` **142 failures**, no load error
  (no `_FailedTest`), the other two OK; `PDCA-EVIDENCE: C4 PASS — red without the fix, green
  with it`. The worktree diff is byte-identical to `patch.diff` afterwards.
- **Against round 9's production code**: the same script, pointed at a scratch bundle in the
  worktree's `.cache/x9/` whose patch is the round-9 → round-10 diff, so its red leg runs these
  tests on round 9's `leaves.py`: **14 failures, exactly this round's changes**: the two
  no-family confined rows (4: no stream flags, no `--agent`), the three no-family refused rows
  (6: spawned), the `other` deny-only row (2: `seed is None`), the operator-deny test (2:
  `/srv/example ` carried as `/srv/example`). Worktree byte-identical to `patch.diff` after.
- **T3** (`engine/scripts/run-suite.sh`): see "T3 result" below; also green with the two
  refused variables exported (item 4).
- **T2** (`engine/scripts/run-docs-check.sh`): lint clean, 70 pages rendered, link audit clean.

### T3 result

On the final tree: root suite (render + update-compat) **52 OK**; offline driver suite
(`template/tests`) **2991 OK, 2 skipped** (round 9: 2992; one test fewer because the warning
test was folded into the main one); `PDCA-EVIDENCE: root suite OK, driver suite OK`.

### Refuting my own test

- **(a) Genuine red?** Yes. With the production hunks reverted (the C4 gate's own red leg),
  142 assertion failures and no import or load error. Against round 9's code, the 14 checks
  this round adds fail, each for the reason it exists. The unchanged rows and the `mine` row
  pass on the base by design.
- **(b) Production path?** Yes. The legs call `_run_review_sandboxed`,
  `_run_advisory_sandboxed`, `run_review`, `run_advisory_leaves`; the family reading, profile
  pinning, role and stream flags, scope flag, seed write, carry-over, refusal and placeholder
  are all production. Only the vendor CLI is replaced, after the final argv exists.
- **(c) Fixture includes the fault?** Yes. The no-family leaves are real `LeafConfig`s with
  `family=""`, read by the real `_check_leaf_confinement`; the deny-only row runs with a real
  project network grant and a real exemption set (the two things that must NOT reach its
  seed); the whitespace entries are literal strings in a real user `settings.json` under the
  fake home; the unwritable seed is a real read-only `.claude` (as root, a directory at the
  seed path), and each refused argv and environment is the literal value.

## Warnings for sign-off

- **New this round: a Check reviewer or advisory with NO `family` is now refused unless its
  argv is an allowed shape** (was: ran unconfined, with a warning if it named Claude Code).
  An instance whose reviewer is a custom script with no family will see "leaf did not run".
  It must set a family (`generic`, the vendor's) or use an allowed shape. The refusal text
  does not say "set a family", on purpose: the brief forbids pointing at a bypass.
- **THIS instance**: `pdca.toml` `[[leaves.advisory]]` `adversary` and `code-review` (family
  claude, `pdca.toml:892-925`). I ran both through the patched `_check_leaf_confinement` via
  the real `_advisory_leaf`: confined, claude profile, not refused. The reviewer (codex,
  `pdca.toml:744-750`) is taken at its word, unchanged. So the two advisories are ALWAYS seeded
  with `failIfUnavailable`; on this host `/usr/bin/bwrap` is first on PATH and cannot start
  nested user namespaces, so both come back as `sandbox-empty` placeholders (§6 items) unless
  the flow's PATH has a working bwrap FIRST. Do not put `/usr/local/lib/crpdca` itself on PATH
  (it also holds a `claude`); use a directory holding only a `bwrap` link
  (MANUAL-VERIFICATION.md step 1).
- **Any non-empty `NODE_OPTIONS` in the flow's environment refuses every confined claude
  Check leaf.** Neither it nor `CLAUDE_CODE_RESTRICTED` is set on this host today.
- **Auth in user settings** (`apiKeyHelper`, `env.ANTHROPIC_API_KEY`) now breaks every claude
  (and no-family) Check leaf, not only one with an exemption (docs 05, 09, 11 and the
  template say so).
- **Doctor is behind**: `doctor._seeds_sandbox` (`f4df6fb:doctor.py:203-211`) counts a Check
  leaf as needing bwrap/socat only with an exemption. Out of scope (#917).
- **Known gaps inside the operator's trust boundary** (adversary, round 8, not scored): an
  absolute path that leads back into the cwd, such as `/proc/self/cwd/target/…/claude`, passes
  the "bare name or absolute path" rule; and `--permission-mode` takes any value,
  `bypassPermissions` included. Both need the operator to write them in `pdca.toml`.
- **The 8 deferred findings** (`deferred-findings.json`) are left for the human, as the round-8
  carry-forward says; the round-9 carry-forward says the plan-time notes are cleared.

## Live check (BLOCKING)

`MANUAL-VERIFICATION.md` in this bundle holds the by-hand leg: steps 1-4 seed the harness's
ACTUAL file through the patched code with no `[leaves.sandbox]` key, run the real CLI with
the exact flag the harness adds, and include the `/usr/bin/bwrap` negative control. Step 2
now also reads a no-family `claude -p` leaf. I ran step 2 offline against the round-10 code
(temp dirs under the worktree's `.cache/tmp/`): it printed `no family: True claude`,
`confined: True`, the three keys `True` / `False` / `True`, and
`flags: --setting-sources project`. Steps 3-4 need a model call and the working bwrap first on
PATH, and the brief gives them to the human after the gates pass. Plan named this as a
no-check host property; the line below lifts it into §6 so accept stays blocked until it is
done.

NEEDS-HUMAN external dependency: bwrap-userns (a bwrap first on the flow's PATH that can start nested user namespaces; on the build host a link to /usr/local/lib/crpdca/bwrap) — the brief's BLOCKING live check: re-run #935's live check (h) against the harness's actual seeded file with no [leaves.sandbox] key set (MANUAL-VERIFICATION.md steps 1-4); the offline tests mock the vendor CLI and cannot show the sandbox starting

Proposed doctor row (#917 may own the final form). It must test NESTED user namespaces: a
single-level `bwrap … true` passes for both `/usr/bin/bwrap` and the crpdca copy on this host,
while the nested form below fails for `/usr/bin/bwrap` and passes for the copy (checked by
hand in round 7).

```toml
[[doctor.checks]]
id    = "bwrap-userns"
cmd   = "bwrap --ro-bind / / --unshare-user --unshare-pid --dev /dev --proc /proc bwrap --ro-bind / / --unshare-user --unshare-pid --dev /dev --proc /proc true"
hint  = "put a bwrap that may create nested user namespaces first on the flow's PATH, prepending it (Ubuntu 24.04+: an AppArmor profile granting userns to a bwrap copy; the stock /usr/bin/bwrap is denied)"
level = "WARN"
```

## Commit-readiness

Checked again this round: the target configures no formatter, linter or git hook (no
pre-commit or linter config at the root, `core.hooksPath` unset, only `*.sample` files in the
hooks dir). Its CI (`.github/workflows/`) runs DCO, docs-check (run locally as T2 above),
docs-immutability (only `docs/design/*`, untouched here), render-check and
require-linked-issue. `git diff --check` is clean and no added Python line is over 100
characters. For publish: the commit needs a DCO `Signed-off-by` trailer
(`CONTRIBUTING.md:7-17`), and the PR body must link the issue ("Closes #936") for
`require-linked-issue.yml`.

Files I wrote outside the bundle: only under the worktree's gitignored `.cache/` (gate logs,
the round-9 cross-check bundle `x9/` and its temporary git index, the step-2 temp dirs under
`tmp/`). The cross-check wrote one unreferenced tree object into the repo's object store
(`8b37bd6`, base + round-9 patch); nothing references it.
