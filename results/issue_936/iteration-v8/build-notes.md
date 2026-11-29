# Build notes — issue #936 (round 8: the allow-list, with the round-7 sign-off fixes)

Target: `eduralph/pdca-harness @ main`, built on the wave base `f4df6fb` (main + accepted
#934 + #935) in the worktree `/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l1`. Base lines are
written `f4df6fb:<file>:<line>`; plain `<file>:<line>` is the patched file.

## Starting point

The round-7 sign-off kept the approach ("The round-7 allow-list approach is right; keep it")
and listed nine fixes. So this round starts from `iteration-v7/patch.diff` (it applied cleanly
to `f4df6fb`), makes the nine fixes, and trims comments to get the patch under the 125 KB
backstop: **121,489 bytes** (round 7: 132,814). No denylist or shell parser came back: none
of `_LAUNCHERS`, `_ShellLine`, `_launch`, `_claude_check_leaf`, `_session_moves`, `_NODE_*`
is in the patch, and round 7's `_NODE_LOADERS` list is gone too (fix 5).

## What the patch does (unchanged from round 7, re-cited)

The invariant: a claude Check reviewer or advisory never runs without the harness-seeded
deny policy; when the harness cannot put it in place, or cannot show the leaf will load it,
the leaf does not run. On the base it broke in three places: the seed was written only when
something was granted (`f4df6fb:leaves.py:3820-3821`), `--setting-sources project` rode only
on an exemption (`f4df6fb:leaves.py:3640`, `:3651-3653`), and a failed seed fell back to the
operator's ambient settings (`f4df6fb:leaves.py:3831-3852`).

1. **One reading of the leaf.** `_check_leaf_confinement` (`leaves.py:3899-3939`) decides
   once per spawn: confined, unconfined-as-before, or refused (`_LeafNotSpawned`,
   `leaves.py:3791`). The allow-list is `_unconfinable_argv` (`leaves.py:3826-3865`), word by
   word over the CONFIGURED argv; the shapes and option sets are data
   (`leaves.py:3762-3781`).
2. **Pinned profile.** A confined leaf spawns with `families.BUILTIN["claude"]` or
   `BUILTIN["generic"]` (`leaves.py:3937`), passed to `_invoke` through the new `profile=`
   keyword (`leaves.py:597`, `:636-637`; was `f4df6fb:leaves.py:630`).
3. **Literal flag, keyed on the verdict.** `_settings_scope_argv(..., confined=)` returns
   `_CLAUDE_SCOPE_ARGV` (`leaves.py:3758`, `:3999-4000`) whatever the profile says.
4. **Always seeded, refused instead of the fallback.** `_seed_sandbox_settings(...,
   confined=)` writes `enabled` / `allowUnsandboxedCommands: false` / `failIfUnavailable`
   for every confined leaf (`leaves.py:4136-4141`; was gated on `profile.settings_scope_argv`
   at `f4df6fb:leaves.py:3782-3797`), carries the operator's read denies (`leaves.py:4189-4190`),
   and on any failure raises `_LeafNotSpawned` (`leaves.py:4200-4208`). The ambient fallback
   stays for codex/gemini.
5. **Not-spawned branch at both sites.** `_run_review_sandboxed` (`leaves.py:4331-4351`; was
   `f4df6fb:leaves.py:3932-3939`) and `_run_advisory_sandboxed` (`leaves.py:4766-4784`; was
   `f4df6fb:leaves.py:4349-4356`). `_refuse_unspawned` (`leaves.py:4289-4311`) writes a
   SETTLED error log and calls the site's own `unavailable` with `_FAIL_STARTUP`: the same
   callback a spawn `OSError` reaches through `_failure_class` (`f4df6fb:leaves.py:4020-4037`)
   into `_review_unavailable` / `_advisory_unavailable` (`f4df6fb:leaves.py:4041`, `:4402`).
   The inline lambdas (`f4df6fb:leaves.py:3975`, `:4379`) became one local function per site,
   shared by the refusal and `_LeafHarvest`. No new filing route.
6. **`_FAIL_STARTUP` prose** (`leaves.py:4413-4416`, `:4519-4526`; was `f4df6fb:leaves.py:4002`,
   `:4104-4109`) names "the harness could not write the sandbox policy the leaf must run
   under, or the leaf's command is not one the harness can confine". Four labels still.
7. **Operator denies** (`_operator_read_denies` / `_carry_operator_denies`,
   `leaves.py:3661-3752`), kept from rounds 6-7 as the brief allows.
8. **`other` family** (`families.py:132`): `BUILTIN["other"]`, the generic profile under
   that name, so it resolves without the "unknown family" note; the template renders no
   `[families.other]`, so an instance's own table still loads after `copier update`.
9. **Docs**: docs 05 "The leaf sandbox" plus the "Where it holds" table and the "(0) to (2)"
   paragraph; docs 09 `family` row (`f4df6fb:docs/09-configuration-reference.md:155`) and
   `[families.*]` intro; docs 11 auth entry (`f4df6fb:docs/11-troubleshooting.md:155-158`) and
   three new entries; the `[leaves.sandbox]`, family-profile and claude-reviewer comments in
   `template/pdca.toml.jinja`.

## The nine round-7 sign-off fixes

| # | Carry-forward point | What I did | Pinned by |
|---|---|---|---|
| C1 | no-family leaf, argv not an allowed shape, must get NO seed | `_Confinement.seeds` (`leaves.py:3801`) is False for it (`leaves.py:3929`); the sites skip the seed with `confine.seeds and …` (`leaves.py:4346`, `:4779`), so no file and no flag. codex/gemini keep the seed they always got ((g)). | `test_a_check_leaf_the_harness_does_not_confine_gets_no_seed_at_all` (`test_driver_slice.py:2406`) |
| C5 | drop an allowRead that fails to resolve (a loop) | `_resolves` (`leaves.py:3648-3658`): `os.path.realpath(strict=True)`; `FileNotFoundError` counts as resolved (nothing past a missing part can be a link), any other `OSError` (ELOOP, EACCES) or `ValueError` drops the entry (`leaves.py:3715`). | the `~/loop/pub` entry in `test_a_confined_leaf_carries_the_operators_own_read_denies` (`:2420`) |
| 3 | codex/gemini leaf whose argv names claude: same warning | `_check_leaf_confinement` prints the `_names_claude_code` warning on the not-confined path for every family, codex and gemini included (`leaves.py:3925-3928`). Run unchanged. | unchanged rows `family codex, claude -p`, `family gemini, claude -p` + the warning test (`:2389`) |
| 4 | S1/S2: bare name or absolute path only | a word holding `/` that does not start with `/` is refused (`leaves.py:3838-3839`); the `cli.js` word must start with `/` (`leaves.py:3843`), and round 7's bare `@anthropic-ai/claude-code/cli.js` is no longer accepted. | refused rows `target/node_modules/.bin/claude -p`, `node target/…/cli.js -p` |
| 5 | refuse any non-empty `NODE_OPTIONS` | `_REFUSED_ENV` (`leaves.py:3783-3788`) + `_unconfinable_env` (`leaves.py:3868-3874`): either variable non-empty refuses; only the name is reported. The loader list and Node-quoting code are deleted. | refused rows `NODE_OPTIONS=--require=…` and `NODE_OPTIONS=--openssl-config=…` (the round-7 adversary's miss), value must not leak |
| 6 | `--allowedTools=Read Write` | Documented, not changed: the `=` form holds exactly one value (docs 05, "The shapes the harness confines"). Commander, Claude Code's option parser, does not keep a variadic option open after `--opt=V` (its `--foo=bar` branch never sets `activeVariadicOption`), so `Write` would reach Claude Code as the prompt. Accepting it would confine a leaf that runs a different prompt. An empty `=` value (and an empty value word) is now "missing its value" (`_value`, `leaves.py:3822-3823`). | refused rows `claude -p --allowedTools=Read Write` (names `argv[3] "Write"`) and `claude -p --model=` |
| 7 | serialise before stage "write" | `text = json.dumps(…)` then `stage = "write"` (`leaves.py:4191-4192`). | not a separate row (see below) |
| 8 | docs: native Windows; unlisted wrapper not detected | docs 05 "A host where the sandbox cannot start" and "Without `family = "claude"`… **not detected**"; docs 11 "A Check leaf runs Claude Code but gets no seeded policy" and the Windows sentence in the placeholder entry. | T2 docs gate |
| 9 | custom family (`claude-fast`) on generic: the note must say so | `_note_ignored_overrides(resolved, pinned)` (`leaves.py:3885-3896`) now compares the profile `families.resolve` built with the pinned one and names the differing fields and the profile: "runs on the built-in generic profile, with no Claude Code flags of its own (set `family = "claude"` …)". This also answers round 7's code-review tidy-up: it no longer re-derives the field list `families.resolve` uses. | confined row `family claude-fast, its own table streaming --settings` (replaces round 7's `family generic` row, so the table did not grow) + a profile-name assertion on every note |

Fix 7 has no test row: forcing `json.dumps` to fail means patching `leaves.json.dumps`, which
`_quoted` and the error-log writer also call, so the row would test the mock. The change is a
two-line reorder; the build-stage message itself is pinned by the "building the deny raises"
row.

New table rows this round: 6 refused (`--model=`, `--allowedTools=Read Write`, two relative
paths, two `NODE_OPTIONS`; round 7's six loader rows removed), 2 unchanged (mislabelled
codex/gemini), 1 confined replaced (generic → claude-fast), plus the `~/loop/pub` entry and
the C1 test. Nothing else was added.

## Choices left open (what I picked, and why)

- **C1 keeps codex/gemini seeding as today.** "(g) a codex reviewer's argv and seeding are
  as today." The no-seed rule applies to the judged-by-argv families only.
- **C1 drops the "NOT granted" exemption message for an unmatched no-family leaf**, since
  `_seed_sandbox_settings` is no longer called for it. The exemption was refused for it on
  the base too (generic has no `settings_scope_argv`); only the message is gone. Keeping it
  would mean a third seeding mode inside `_seed_sandbox_settings` (about +8 lines) for a
  message about a grant that never happens.
- **`agent` starting with `-` is refused**, beside `model` / `effort`: it is the third leaf key
  the harness appends as its own argv word (`_role_injection`). No row (not a Cases cell).
- **S3 is the literal word `env`**, not `/usr/bin/env`: an allow-list should not widen what it
  lists. One-line change if wanted.
- **The ignored-override note now names only fields that differ from the built-in** (round 7
  listed every known key present). A key set to the built-in value is not ignored in effect.
- **A whitespace-only `NODE_OPTIONS` is refused too**: "non-empty" as a string.

## Ruled out

- **Accepting `--allowedTools=Read Write`**: wrong for the CLI (fix 6). Cost of the other
  route, documenting: 3 lines in docs 05.
- **Keeping a list of safe `NODE_OPTIONS`**: the human asked for any non-empty value to be
  refused; a safe list is the denylist shape inverted.
- **`Path.resolve()` for C5**: on Python 3.13+ non-strict resolution returns the looping path
  without raising (checked on this host, Python 3.14.4: `realpath(strict=True)` raises
  `OSError` errno 40, non-strict returns the path), so it cannot see the loop.
- **A shebang `#!{sys.executable}` stand-in** (round 7): breaks on a long or spaced
  interpreter path (round-7 code review). The stand-ins are now `#!/bin/sh` + `exec` with
  `shlex.quote` (`test_driver_slice.py:43-51`, `test_attempt_harvest.py:190-198`), and the
  #934 class's `_FAKE_CLAUDE` is back to the base text (it reads `sys.argv[1]` again).

## Tests (red → green)

Test file: `template/tests/test_driver_slice.py` (copy in this bundle), plus the stand-in
change in `template/tests/test_attempt_harvest.py`. The new legs drive the REAL
`_run_review_sandboxed` / `_run_advisory_sandboxed` (and the dispatchers) through the real
`_invoke`; the only stand-in is the vendor CLI, `progress.run_with_heartbeat`, which receives
the final argv. `tempfile.TemporaryDirectory` is swapped for one that keeps the sandbox, so
"nothing seeded" is checked on refused rows too.

- `test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned` (`:2300`): confined (15
  rows), refused (38 rows), unchanged (7 rows + stub mode), each at both sites.
- `test_a_check_leaf_that_names_claude_code_but_is_not_confined_is_warned_about` (`:2389`),
  `test_the_dispatchers_reach_the_same_refusal` (`:2375`),
  `test_a_check_leaf_the_harness_does_not_confine_gets_no_seed_at_all` (`:2406`, new),
  `test_a_confined_leaf_carries_the_operators_own_read_denies` (`:2420`),
  `test_the_template_other_family_is_known_and_keeps_its_own_table` (`:2468`). No
  `tests/test_render_other_family.py`: the template renders nothing new, so a render test
  would be green on both sides; the root suite's `copier update` cases ran green.
- Rewritten, not weakened, as in round 7: `test_nothing_granted_still_seeds_nothing` →
  `…_seeds_the_deny_policy_and_none_of_the_grant` (`f4df6fb:test_driver_slice.py:1680` →
  `:1738`); `test_a_leaf_with_no_exemption_gets_no_sandbox_it_never_asked_for` →
  `…_gets_the_deny_policy_and_none_of_the_grant` (`f4df6fb:…:1795` → `:1883`), and the other
  "no exemption ⇒ no seed / no flag" tests.

Evidence (all run on this host):
- **C4 gate itself**, `engine/scripts/run-verify.sh` with this bundle and worktree:
  green leg 24 + 118 OK; red leg (production hunks reverted) `test_driver_slice` **138
  failures**, `test_attempt_harvest` 24 OK (its stand-in only changed shape);
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. The worktree diff is
  byte-identical to `patch.diff` afterwards.
- **Against round 7's production code** (v7 `template/src` hunks applied, these tests kept):
  28 failures, exactly the round-8 checks: the codex/gemini warning (4), C1 (2), the
  profile name in the override note (12), `--model=` (2), any `NODE_OPTIONS` (2), the two
  relative paths (4), the loop entry (2). So each fix is pinned, not just present.
- Whole offline suite (`cd template && PYTHONPATH=src python3 -m unittest discover -s tests`):
  2992 OK, 2 skipped. T3 script (`engine/scripts/run-suite.sh`): root suite 52 OK, driver
  suite OK. T2 script (`engine/scripts/run-docs-check.sh`): lint clean, 70 pages rendered,
  link audit clean.

### Refuting my own test

- **(a) Genuine red?** Yes. With the production hunks reverted (the C4 gate's own red leg),
  138 assertion failures and no import or load error: every confined and refused row at both
  sites, and the rewritten tests. The unchanged rows pass on both sides, as the brief wants.
  Against round 7's code, the 28 round-8 checks fail.
- **(b) Production path?** Yes. The legs call `_run_review_sandboxed`,
  `_run_advisory_sandboxed`, `run_review`, `run_advisory_leaves`; profile resolution, role
  and model flags, the scope flag, stream flags, the seed write, the refusal and the
  placeholder are all production. Only the vendor CLI is replaced, after the final argv
  exists.
- **(c) Fixture includes the fault?** Yes. The unwritable seed is a real read-only `.claude`
  (as root, a directory at the seed path) and the log must carry the OS's own `strerror`;
  the deny-build fault raises inside the real `_deny_credentials` walk; the loop is a real
  symlink pair under the fake home; each refused argv and environment is the literal value,
  with a canary value that must not leak.

## Warnings for sign-off

- **THIS instance**: `pdca.toml` `[[leaves.advisory]]` `adversary` and `code-review` (family
  claude, `pdca.toml:892-925`) are allowed shapes. I ran both through the patched
  `_check_leaf_confinement`: confined, `--setting-sources project`, not refused. So after
  this lands they are ALWAYS seeded with `failIfUnavailable`. On this host `/usr/bin/bwrap`
  is first on PATH and cannot start nested user namespaces, so both will come back as
  `sandbox-empty` placeholders (§6 items) unless the flow's PATH has a working bwrap FIRST.
  Do not put `/usr/local/lib/crpdca` itself on PATH (it also holds a `claude`); use a
  directory with only a `bwrap` link to `/usr/local/lib/crpdca/bwrap` (MANUAL-VERIFICATION.md
  step 1). The codex reviewer is unchanged.
- **Any non-empty `NODE_OPTIONS` in the flow's environment now refuses every confined claude
  Check leaf** (fix 5). It is unset on this host today. A host that sets it for memory
  (`--max-old-space-size`) will see "leaf did not run" until it is unset for the flow.
- **Auth in user settings** (`apiKeyHelper`, `env.ANTHROPIC_API_KEY`) now breaks every claude
  Check leaf, not only one with an exemption (docs 05, 09, 11 and the template say so).
- **Doctor is now behind**: `doctor._seeds_sandbox` (`f4df6fb:doctor.py:203-211`) counts a
  Check leaf as needing bwrap/socat only with an exemption. Out of scope (#917).
- **Allowed by the brief's list, not verified offline**: `--permission-mode` takes any value,
  `bypassPermissions` included. Enterprise managed settings still load beside the seed
  (docs 05 already says so).
- **A stray file outside my roots**: I sent one run's console output to `/tmp/.unused` by
  mistake (the T3 script's log, nothing secret). I did not delete it, per the harness rules.

## Live check (BLOCKING)

`MANUAL-VERIFICATION.md` in this bundle holds the by-hand leg: steps 1-4 seed the harness's
ACTUAL file through the patched code with no `[leaves.sandbox]` key, run the real CLI with
the exact flag the harness adds, and include the `/usr/bin/bwrap` negative control. I ran
step 2 offline against the round-8 code (in a self-removing temp dir in the worktree): it
printed `confined: True`, the three keys `True` / `False` / `True`, and
`flags: --setting-sources project`. Steps 3-4 need a model call and the working bwrap first
on PATH, and the brief gives them to the human after the gates pass. Plan named this as a
no-check host property; the line below lifts it into §6 so accept stays blocked until it is
done.

NEEDS-HUMAN external dependency: bwrap-userns (a bwrap first on the flow's PATH that can start nested user namespaces; on the build host a link to /usr/local/lib/crpdca/bwrap) — the brief's BLOCKING live check: re-run #935's live check (h) against the harness's actual seeded file with no [leaves.sandbox] key set (MANUAL-VERIFICATION.md steps 1-4); the offline tests mock the vendor CLI and cannot show the sandbox starting

Proposed doctor row (#917 may own the final form). It must test NESTED user namespaces: a
single-level `bwrap … true` passes for both `/usr/bin/bwrap` and the crpdca copy on this
host, while the nested form below fails for `/usr/bin/bwrap` and passes for the copy
(checked by hand in round 7).

```toml
[[doctor.checks]]
id    = "bwrap-userns"
cmd   = "bwrap --ro-bind / / --unshare-user --unshare-pid --dev /dev --proc /proc bwrap --ro-bind / / --unshare-user --unshare-pid --dev /dev --proc /proc true"
hint  = "put a bwrap that may create nested user namespaces first on the flow's PATH, prepending it (Ubuntu 24.04+: an AppArmor profile granting userns to a bwrap copy; the stock /usr/bin/bwrap is denied)"
level = "WARN"
```

## Commit-readiness

The target repo configures no formatter, linter or git hook: no pre-commit config, no
installed hooks, no `core.hooksPath`; CI runs docs lint + render, DCO, docs-immutability
(only `docs/design/*`, untouched here) and render-check. No added Python line is over 100
characters. The publish commit needs a DCO `Signed-off-by` trailer (`CONTRIBUTING.md:7-17`).
