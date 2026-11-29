# Build notes — issue #936 (round 11: the round-10 sign-off's findings)

Target: `eduralph/pdca-harness @ main`, built on the wave base `f4df6fb` (main + accepted
#934 + #935) in the worktree `/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l1`. Base lines are
written `f4df6fb:<file>:<line>`; plain `<file>:<line>` is the patched file.

## Starting point

The round-10 sign-off kept the core ("always seed, allow-list over the configured argv,
pinned built-in profile, refusal via _FAIL_STARTUP is sound; keep it") and asked for a rebuild
that fixes the listed findings. So this round starts from `iteration-v10/patch.diff` (it
applied cleanly to `f4df6fb`) and changes only what the items name, plus the trimming they ask
for. No denylist or shell parser came back: none of `_LAUNCHERS`, `_ShellLine`, `_launch`,
`_claude_check_leaf`, `_session_moves`, `_NODE_*` is in the patch.

Size: **121,151 bytes** (round 10: 126,416), under the 125,000-byte line the carry-forward
sets. The cuts are wording, not checks (see "Trimmed").

## The round-10 items

### 1. Operator env-var credential denies are carried

- `_operator_denies` (`leaves.py:3652`, round 10's `_operator_read_denies`, renamed because it
  now reads more than reads) also reads `sandbox.credentials.envVars` from each config dir's
  `settings.json` (`leaves.py:3672-3678`) and keeps the entries with `mode == "deny"` and a
  non-empty string `name` (`leaves.py:3721-3724`). Other modes (`mask`, …) are not carried.
- `_carry_operator_denies` (`leaves.py:3734-3748`) appends them to the seed's
  `sandbox.credentials.envVars` as `{"name": …, "mode": "deny"}`, after the harness's own and
  never twice (`:3743-3745`).
- Test row: the operator's settings in `test_a_confined_leaf_carries_the_operators_own_read_denies`
  now hold `PROD_DB_URL` (deny), `GH_TOKEN` (deny, already the harness's) and `MASKED_VAR`
  (mask) (`test_driver_slice.py:2452-2454`); the seed must deny each of the first two exactly
  once and not mention the third (`:2485-2487`). Red on round 10 (no `PROD_DB_URL`).
- The fault hook "building the carry-over raises" patches the renamed function
  (`test_driver_slice.py:2143`).

### 2. A custom family with `settings_scope_argv`

- `_Confinement.deny_always` (`leaves.py:3788`) replaces round 10's `blocks_only`, which had
  two meanings tied together ("always write the deny" and "no network grant"). They are now
  split: every unconfined leaf of a family other than codex/gemini has `deny_always`
  (`leaves.py:3910`), and the network grant is skipped only when that family's profile has no
  `settings_scope_argv` (`leaves.py:4063`).
- `_seed_sandbox_settings` writes the seed when nothing is granted if `deny_always`
  (`leaves.py:4157`, was `f4df6fb:leaves.py:3820-3821`). So a custom family with a scope flag
  and nothing granted now gets the deny-only seed instead of no seed. With an exemption it
  still takes the base's branch untouched (`leaves.py:4119` onward, base `f4df6fb:leaves.py:3782-3797`):
  `enabled`, `excludedCommands`, `allowUnsandboxedCommands: false`, `failIfUnavailable`, and
  its own scope flag through `_settings_scope_argv` (base rule, `leaves.py:3978-3979`).
- Test rows in `test_what_a_check_leaf_the_harness_does_not_confine_is_seeded`
  (`test_driver_slice.py:2401-2433`): `mine` + `settings_scope_argv` with nothing granted →
  seed with the deny alone, configured argv, no flag (new, `:2413`); and the existing `mine`
  row with an exemption → the base's fail-closed seed and flag. Red on round 10 and on the base
  for the first.

### 3. docs/11-troubleshooting.md:169 (reviewer T2 FAIL)

The "not confined" paragraph now says what the code does: an unlisted wrapper under `generic`,
`other` or a custom family runs as before, seeded the credential deny with no grant and no
`--setting-sources`, unless its `[families.<name>]` table sets a `settings_scope_argv`, which
keeps the grants and flag it had before (`docs/11-troubleshooting.md:170-178`). Docs 05 says
the same (`docs/05-check.md:904-914`) and its "Where it holds" table row (`:703`).

### 4. docs/05: gemini out of the "unless" clause

`docs/05-check.md:862-868`: codex and gemini are taken at their word, their `argv` not read;
only antigravity, `generic` and custom families are confined in an allowed shape.

### 5. Deny-only seed write failure has its own message

`alone = not granted` is taken before the policy is built (`leaves.py:4159`), because
`_deny_credentials` fills the same dict (`policy["sandbox"]` is `granted`), so a later
`not granted` is never true. When such a seed cannot be written, stderr says
"…; the credential deny did NOT take effect" (`leaves.py:4187-4191`) and the leaf runs as
before. The base's "the exemption did NOT take effect …" text is restored for every other
seed (`leaves.py:4205`, unchanged from `f4df6fb:leaves.py:3848`; round 10 had changed it).
Test: the unwritable `other` row at the end of the seed test (`test_driver_slice.py:2429-2433`).
Red on the base and on round 10 (both print the exemption / "seeded policy" text).

### 6. T5: a familyless leaf in an allowed shape is a claude one everywhere

- Selection: `_select_advisory` counts a spec with no family whose argv passes the allow-list
  as `claude` (`leaves.py:4692-4699`, was `f4df6fb:leaves.py:4296`). A familyless spec in no
  allowed shape stays an unknown vendor, as before (#200): the harness refuses it anyway, so
  picking it would buy a placeholder, not a review. Plan-advisory selection is a separate
  function (`_select_plan_advisory`) and is untouched: the rule is for Check leaves only.
  Test: `test_vendor_complement_counts_a_familyless_claude_leaf_as_claude`
  (`test_driver_slice.py:2389-2399`). Red on the base and on round 10 (they pick codex and
  write the decorrelation note).
- Note: `_check_leaf_confinement` reads a missing family as `claude`
  (`leaves.py:3899`), so `_note_ignored_overrides` gets `[families.claude]` for a familyless
  leaf as for an explicit one (`leaves.py:3918`). The confined row
  "no family, generic and claude tables streaming --settings" (`test_driver_slice.py:2202-2204`,
  round 10's generic-table row with a claude table added) asserts the note names
  `stream_argv` and the built-in claude profile, at both sites. Red on round 10 (no note).

### 7. Size, and the shared helper

- `_confine_and_seed` (`leaves.py:4272-4303`) is the one block both Check sites call
  (`leaves.py:4334`, `:4762`): confinement, seed, sandbox flags, or the refusal. It absorbs
  round 10's `_refuse_unspawned`, so the refusal is filed exactly as before (settled error log,
  memory log cleared, `unavailable(reason, _FAIL_STARTUP)`), before `_invoke`.
- `_note_ignored_overrides` uses `vars(pinned)` (FamilyProfile is a frozen dataclass without
  slots), so `import dataclasses` is gone.

## Trimmed (to get under the line)

- Docstrings and comments in the #936 block of `leaves.py`; the `_invoke` profile change is one
  line (`profile = profile or families.resolve(...)`, `leaves.py:634`); the `_FAIL_STARTUP`
  comment is one line (`leaves.py:4398`); the `_sandbox_argv` docstring line and the "cost"
  docstring change in `_settings_scope_argv` are dropped (the base sentence is still true: the
  leaf reads no user settings; the harness copies some into the project seed).
- `template/pdca.toml.jinja`: the reviewer-argv comment is dropped (the `[leaves.sandbox]`
  paragraph says the same); the "cost of (2)" paragraph is back to the base text, and the new
  paragraph says every claude Check leaf pays it (`template/pdca.toml.jinja:827-831`).
- docs 05: the "cost of (2)" quote is back to the base text; the leaf-sandbox section and
  docs 09 / 11 are tighter, with the same rules.
- Test comments in the rewritten old tests. No assertion was dropped.

## Choices left open (what I picked, and why)

- **The carry-over only runs for a confined leaf.** A custom family with its own
  `settings_scope_argv` and an exemption gets that flag too, which also drops the operator's
  user settings, but it takes the base's path, where nothing was carried either. Not asked
  for; noted for the human.
- **Operator env-var names are carried as written** (any non-empty string). Their own
  settings already hold them, so Claude Code takes them as it does there.
- **`_select_advisory` checks the allow-list, not just "no family".** The carry-forward names
  "a familyless leaf the allow-list resolves as claude"; a familyless leaf outside the
  allow-list is refused at spawn, so it is not offered as the complement.

## Tests (red → green)

Test file: `template/tests/test_driver_slice.py` (copy in this bundle), plus the stand-ins in
`template/tests/test_attempt_harvest.py` and `template/tests/test_reviewer_target_git.py`
(unchanged from round 10). The legs drive the REAL `_run_review_sandboxed` /
`_run_advisory_sandboxed` (and the dispatchers, and `_select_advisory`) through the real
`_invoke`; the only stand-in is the vendor CLI, `progress.run_with_heartbeat`, which receives
the final argv.

Evidence, all run on this host through the project's scripts:

- **C4 gate**, `engine/scripts/run-verify.sh` with this bundle and the worktree: green leg
  `test_attempt_harvest` 24 OK, `test_driver_slice` 118 OK, `test_reviewer_target_git` 3 OK;
  red leg (production hunks reverted) `test_driver_slice` **146 failures**, no load error (no
  `_FailedTest`), the other two OK; `PDCA-EVIDENCE: C4 PASS — red without the fix, green with
  it`. The worktree diff is byte-identical to `patch.diff` afterwards.
- **Against round 10's production code**: the same script, pointed at a scratch bundle in the
  worktree's `.cache/x10/` whose patch is the round-10 → round-11 diff, so its red leg runs
  these tests on round 10's `leaves.py`: **10 failures**, this round's changes: the no-family
  note row (2), the operator env-var denies (2), the vendor-complement selection (1), the
  `mine` nothing-granted row (2), the deny-only write message (1), and "building the
  carry-over raises" (2). The last pair fails there only because the hook patches the renamed
  `_operator_denies`, which round 10 never calls; it is not a behaviour change. Worktree
  byte-identical to `patch.diff` after.
- **T3** (`engine/scripts/run-suite.sh`): see "T3 result" below.
- **T2** (`engine/scripts/run-docs-check.sh`): lint clean, 70 pages rendered, link audit clean.

### T3 result

On the final tree: root suite (render + update-compat) **52 OK**; offline driver suite
(`template/tests`) **2992 OK, 2 skipped** (round 10: 2991; one test added, the vendor-complement
one); `PDCA-EVIDENCE: root suite OK, driver suite OK`. The four modules this patch touches or
affects (`test_driver_slice`, `test_attempt_harvest`, `test_reviewer_target_git`,
`test_advisory_vendor_complement`) also pass, 152 OK, with `NODE_OPTIONS` and
`CLAUDE_CODE_RESTRICTED` exported, so a host that sets them does not turn the suite red.

### Refuting my own test

- **(a) Genuine red?** Yes. With the production hunks reverted (the C4 gate's own red leg),
  146 assertion failures and no import or load error. Against round 10's code, the checks this
  round adds fail, each for the reason it exists (above). The `unchanged` rows, the codex row
  and the `mine` row with an exemption pass on the base by design: they guard against false
  refusals and regressions.
- **(b) Production path?** Yes. The legs call `_run_review_sandboxed`,
  `_run_advisory_sandboxed`, `run_review`, `run_advisory_leaves` and `_select_advisory`; the
  family reading, profile pinning, role and stream flags, scope flag, seed write, carry-over,
  refusal and placeholder are all production. Only the vendor CLI is replaced, after the final
  argv exists.
- **(c) Fixture includes the fault?** Yes. The custom family's scope flag is a real
  `[families.mine]` table with nothing granted; the operator's env-var denies are real entries
  in a real user `settings.json` under the fake home, with a non-deny entry beside them; the
  unwritable deny-only seed is a real read-only `.claude` (as root, a directory at the seed
  path); the familyless advisory is a real spec dict beside a codex one, with a real
  `loop-telemetry.json` naming a codex builder.

## Warnings for sign-off

- **A Check reviewer or advisory with NO `family` is refused unless its argv is an allowed
  shape** (round-9 decision). An instance whose reviewer is a custom script with no family will
  see "leaf did not run". The refusal text does not say "set a family", on purpose: the brief
  forbids pointing at a bypass.
- **THIS instance**: `pdca.toml` `[[leaves.advisory]]` `adversary` and `code-review` (family
  claude, `pdca.toml:892-925`). I read both through the round-11 `_check_leaf_confinement` via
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
  (and no-family) Check leaf, not only one with an exemption (docs 05, 09, 11 and the template
  say so).
- **Doctor is behind**: `doctor._seeds_sandbox` (`f4df6fb:doctor.py:203-211`) counts a Check
  leaf as needing bwrap/socat only with an exemption. Out of scope (#917).
- **Known gaps inside the operator's trust boundary** (adversary, rounds 8 and 10, not
  scored): an absolute path that leads back into the cwd, such as
  `/proc/self/cwd/target/…/claude`, passes the "bare name or absolute path" rule; and
  `--permission-mode` takes any value, `bypassPermissions` included. Both need the operator to
  write them in `pdca.toml`.
- **The 8 deferred findings** (`deferred-findings.json`) are left for the human; the round-9
  carry-forward says the plan-time notes are cleared, and round 10 did not reopen them.

## Live check (BLOCKING)

`MANUAL-VERIFICATION.md` in this bundle holds the by-hand leg: steps 1-4 seed the harness's
ACTUAL file through the patched code with no `[leaves.sandbox]` key, run the real CLI with
the exact flag the harness adds, and include the `/usr/bin/bwrap` negative control. Step 2
now calls `_confine_and_seed`, the helper both Check sites call. I ran step 2 offline against
the round-11 code (temp dirs under the worktree's `.cache/tmp/`): it printed
`no family: True claude`, `profile: claude`, the three keys `True` / `False` / `True`, and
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
pre-commit, ruff, flake8, setup.cfg, tox or pyproject config at the root, `core.hooksPath`
unset, only `*.sample` files in the hooks dir). Its CI (`.github/workflows/`) runs DCO,
docs-check (run locally as T2 above), docs-immutability (only `docs/design/*`, untouched here),
render-check and require-linked-issue. `git diff --check` is clean and no added Python line is
over 100 characters. For publish: the commit needs a DCO `Signed-off-by` trailer
(`CONTRIBUTING.md:7-17`), and the PR body must link the issue ("Closes #936") for
`require-linked-issue.yml`.

Files I wrote outside the bundle: only under the worktree's gitignored `.cache/` (`b11/`: the
spliced block, gate logs, a base copy of `leaves.py`; `x10/`: the round-10 cross-check bundle
and its two temporary git indexes; `tmp/`: the step-2 temp dirs). The cross-check wrote two
unreferenced tree objects into the repo's object store (`6e6b2a7`, base + round-10 patch;
`acde0ee`, base + this patch); nothing references them.
