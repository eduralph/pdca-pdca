# Build notes — issue #936 (round 9: the allow-list, with the round-8 findings fixed)

Target: `eduralph/pdca-harness @ main`, built on the wave base `f4df6fb` (main + accepted
#934 + #935) in the worktree `/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l1`. Base lines are
written `f4df6fb:<file>:<line>`; plain `<file>:<line>` is the patched file.

## Starting point

The round-8 carry-forward is an auto-iterate for four implementation findings on an approach
the sign-off already kept ("The round-7 allow-list approach is right; keep it"). So this round
starts from `iteration-v8/patch.diff` (it applied cleanly to `f4df6fb`) and changes only what
the findings name. No denylist or shell parser came back: none of `_LAUNCHERS`, `_ShellLine`,
`_launch`, `_claude_check_leaf`, `_session_moves`, `_NODE_*` is in the patch.

Size: **124,191 bytes** (round 8: 121,489; round 7: 132,814). The backstop is
`patch_kb = 125` (`pdca-pdca/pdca.toml:404`), compared as `patch_bytes / 1024`
(`src/pdca_harness/size_signal.py:490-491`), so the line is 128,000 bytes: 3.8 KB of room.

## What the patch does (unchanged from round 8, re-cited)

The invariant: a claude Check reviewer or advisory never runs without the harness-seeded
deny policy; when the harness cannot put it in place, or cannot show the leaf will load it,
the leaf does not run. On the base it broke in three places: the seed was written only when
something was granted (`f4df6fb:leaves.py:3820-3821`), `--setting-sources project` rode only
on an exemption (`f4df6fb:leaves.py:3640`, `:3651-3653`), and a failed seed fell back to the
operator's ambient settings (`f4df6fb:leaves.py:3831-3852`).

1. **One reading of the leaf.** `_check_leaf_confinement` (`leaves.py:3902-3947`) decides once
   per spawn: confined, unconfined-as-before, or refused (`_LeafNotSpawned`, `leaves.py:3793`).
   The allow-list is `_unconfinable_argv` (`leaves.py:3828-3867`), word by word over the
   CONFIGURED argv; the shapes and option sets are data (`leaves.py:3764-3790`).
2. **Pinned profile.** A confined leaf spawns with `families.BUILTIN["claude"]` or
   `BUILTIN["generic"]` (`leaves.py:3945`), passed to `_invoke` through the `profile=` keyword
   (`leaves.py:597`, `:636-637`; was `f4df6fb:leaves.py:630`), at both sites (`:4408`, `:4824`).
3. **Literal flag, keyed on the verdict.** `_settings_scope_argv(..., confined=)` returns
   `_CLAUDE_SCOPE_ARGV` (`leaves.py:3760`, `:4007-4008`) whatever the profile says.
4. **Always seeded, refused instead of the fallback.** `_seed_sandbox_settings(...,
   confined=)` writes `enabled` / `allowUnsandboxedCommands: false` / `failIfUnavailable` for
   every confined leaf (`leaves.py:4144-4149`; was gated on `profile.settings_scope_argv` at
   `f4df6fb:leaves.py:3782-3783`), carries the operator's read denies (`leaves.py:4197-4198`),
   serialises before the write stage (`:4199-4200`), and on any failure raises
   `_LeafNotSpawned` (`leaves.py:4208-4216`). The ambient fallback stays for the leaves that
   are not confined.
5. **Not-spawned branch at both sites** (`leaves.py:4352-4358`, was `f4df6fb:leaves.py:3932-3939`;
   `leaves.py:4785-4791`, was `f4df6fb:leaves.py:4349-4356`). `_refuse_unspawned`
   (`leaves.py:4297-4319`) writes a SETTLED error log and calls the site's own `unavailable`
   with `_FAIL_STARTUP`: the callback a spawn `OSError` reaches through `_failure_class`
   (`f4df6fb:leaves.py:4020-4037`) into `_review_unavailable` / `_advisory_unavailable`
   (`f4df6fb:leaves.py:4041`, `:4402`). No new filing route.
6. **`_FAIL_STARTUP` prose** (`leaves.py:4421-4424`, `:4527-4534`; was `f4df6fb:leaves.py:4002`,
   `:4104-4109`). Four status labels still.
7. **Operator denies** (`_operator_read_denies` / `_carry_operator_denies`,
   `leaves.py:3661-3753`), kept from rounds 6-8 as the brief allows.
8. **`other` family** (`families.py:132`): `BUILTIN["other"]`, the generic profile under that
   name; the template renders no `[families.other]`, so an instance's own table still loads.
9. **Docs**: docs 05 "The leaf sandbox" (`docs/05-check.md:849-987`) and the "Where it holds"
   table (`:696-708`); docs 09 `family` row and `[families.*]` intro; docs 11 auth entry and
   three new entries; the template comments.

## The round-8 findings, and what I did

| Finding | What I did | Pinned by |
|---|---|---|
| **C5**: the supplied `allowRead` spelling was checked, the folded one written to the seed was not (a symlink then `..`) | `_operator_read_denies` now computes `_allow_spellings(given)` once and requires `_resolves` on EVERY spelling (`leaves.py:3714-3719`). That list starts with the spelling as given and the folded one (`leaves.py:3643-3645`), so the spelling carried (`allows.append(folded)`, `:3723`) is always checked. The harness-deny check uses the same list. | new entry `~/up/../loop/pub` in `test_a_confined_leaf_carries_the_operators_own_read_denies` (`test_driver_slice.py:2436`), with `~/up` → `~/work/deep`: as written it resolves (`~/work/loop` does not exist), folded it is `~/loop/pub`, the loop |
| **T5**: an override equal to the built-in gave no note | `_note_ignored_overrides` takes the leaf's own `[families.*]` table and names every profile field it sets, equal to the built-in or not, plus any field where the resolved profile differs from the pinned one (`leaves.py:3887-3899`). The table is looked up with the key `families.resolve` uses (`leaves.py:3922`, `:3946`; config keys are lowercased at `config.py:892-893`). | new confined row `settings_scope_argv set to the built-in's value` (`test_driver_slice.py:2197-2200`) |
| **Custom-family fail-open** (adversary, `[impl]`): `family = "mine"` with its own `settings_scope_argv`, an exemption and an argv outside the list lost the base's fail-closed seed and flag | the adversary's suggested fix: `seeds=at_its_word or bool(resolved.settings_scope_argv)` (`leaves.py:3936-3937`). Such a leaf now takes the base path exactly: `_seed_sandbox_settings(..., confined=False)` gates the keys on its profile's flag (`leaves.py:4150-4165`, was `f4df6fb:leaves.py:3782-3797`) and `_settings_scope_argv` adds its own flag on an exemption (`leaves.py:4009-4010`, was `f4df6fb:leaves.py:3651-3652`). A no-family / `generic` / `other` leaf (no flag) still gets no seed at all (round-7 C1). | new `mine` row in `test_what_a_check_leaf_the_harness_does_not_confine_is_seeded` (`test_driver_slice.py:2410-2434`): argv `[npx, @anthropic-ai/claude-code, -p, --setting-sources, project]` and the seed `enabled` / `excludedCommands` / `allowUnsandboxedCommands: false` / `failIfUnavailable` + the network grant, at both sites |
| **Test gap**: no row for a custom family with an unallowed argv | the `mine` row above. It is green on the base and on this round by design (it guards against a downgrade) and red on round 8's code. | same |

Knock-on changes the fixes forced:

- **The not-confined warning** said the leaf "runs WITHOUT the harness's seeded sandbox
  policy". With the custom-family fix that is false for a `mine`-style leaf with an exemption,
  which IS seeded. A warning that misstates the posture is worse than none (the codebase's own
  rule, `leaves.py:4167-4171`), so it now says the harness does not confine the leaf "(it is
  not held to the seeded sandbox policy, nor refused without it): set `family = "claude"`"
  (`leaves.py:3929-3933`). The phrase the test counts is unchanged.
- **Docs 05**: "it runs exactly as before, with no seed" (`docs/05-check.md:907`) now names
  the one exception (`:907-910`); the "Where it holds" row says "none, bar one case" (`:703`);
  the pinned-profile paragraph says the note names each field set, even one equal to the
  built-in (`:919-921`); the allowRead bullet says a loop is caught "as written or with `..`
  folded" (`:951-953`).
- The C1 test was renamed from `…_gets_no_seed_at_all` to
  `test_what_a_check_leaf_the_harness_does_not_confine_is_seeded`: two of its three rows are
  seeded, so the old name was wrong (it already was for the codex row in round 8). It now
  also sets an exemption, so the codex and no-family rows run with one too (codex: seeded,
  exemption refused as on the base; no family: no seed, red on the base as before).

## Choices left open (what I picked, and why)

- **The custom-family fix is the adversary's option, not the code-review's alternative.** The
  code-review advisory (deferred, `[human]`) offered two routes: keep the seed for a family
  with its own scope flag, or accept the downgrade and document it. I took the first: the
  brief says such a leaf "runs exactly as today", the base's own rule is "Degrade the FEATURE,
  never the BOUNDARY" (`f4df6fb:leaves.py:3845-3846`), and the carry-forward lists it among
  the implementation findings to rebuild for. The human can reverse it at sign-off: one line
  (`seeds=at_its_word`, `leaves.py:3937`), drop the `mine` row's `seeded=True`, and say in docs
  05:907 that such a leaf now loses its seed.
- **The note names table fields AND differing fields.** Today the two sets are the same
  (every non-codex/gemini built-in other than claude equals generic, and the generic table
  never applies to a no-family leaf, `families.py:145-149`), so the second clause costs one
  `or` and only matters if a future built-in family is judged by argv.
- **Unchanged from round 8**: codex/gemini seeding as today ((g)); no "NOT granted" message
  for an unmatched no-family leaf (it is never seeded); `agent` starting with `-` refused
  beside `model` / `effort`; S3 is the literal word `env`; a whitespace-only `NODE_OPTIONS`
  refuses; `--allowedTools=Read Write` is documented as one value, not accepted (Claude Code's
  option parser does not keep a variadic open after `--opt=V`).

## Ruled out

- **Adding only `and _resolves(folded)` for C5** (0 extra lines; mine is +1): it would catch
  this fixture, but the seed is applied under every spelling Claude Code walks
  (`_spellings_along`, `leaves.py:3227-3247`), and the harness-deny check already uses all
  of them, so one list for both checks leaves no spelling unchecked. It also computes
  `_allow_spellings` once per entry; round 8 re-ran it inside the `any()` once per harness
  deny.
- **Refusing a leaf whose table sets any field** instead of noting it: the brief's pinning
  rule is "ignore, with a note" (round-7 plan review, a planner call the human can reverse).
- **A separate `unchanged` table column for the expected seed** (to put the `mine` row in
  `_unchanged_rows`): that table's contract is "no seed"; widening it touches its two
  consumers (`test_driver_slice.py:2361-2368`, `:2402-2408`) for one row. The C1 test is
  where the code-review finding said the row was missing.

## Tests (red → green)

Test file: `template/tests/test_driver_slice.py` (copy in this bundle), plus the stand-in
change in `template/tests/test_attempt_harvest.py` (unchanged from round 8). The legs drive
the REAL `_run_review_sandboxed` / `_run_advisory_sandboxed` (and the dispatchers) through the
real `_invoke`; the only stand-in is the vendor CLI, `progress.run_with_heartbeat`, which
receives the final argv. `tempfile.TemporaryDirectory` is swapped for one that keeps the
sandbox, so "nothing seeded" is checked on refused rows too.

- `test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned` (`:2304`): confined (16
  rows), refused (38), unchanged (7 + stub mode), each at both sites.
- `test_what_a_check_leaf_the_harness_does_not_confine_is_seeded` (`:2410`), the warning test
  (`:2393`), the dispatcher test (`:2379`), the operator-deny test (`:2436`), the `other`
  family test (`:2488`).
- Rewritten, not weakened (as in rounds 7-8): `test_nothing_granted_still_seeds_nothing` →
  `…_seeds_the_deny_policy_and_none_of_the_grant` (`f4df6fb:test_driver_slice.py:1680` →
  `:1738`); `test_a_leaf_with_no_exemption_gets_no_sandbox_it_never_asked_for` →
  `…_gets_the_deny_policy_and_none_of_the_grant` (`f4df6fb:…:1795` → `:1883`), and the other
  "no exemption ⇒ no seed / no flag" tests.

New this round: 1 confined row (T5), 1 row in the C1 test (custom family), 1 allowRead entry
(C5). Nothing else was added.

Evidence (all run on this host, through the project's scripts):

- **C4 gate**, `engine/scripts/run-verify.sh` with this bundle and the worktree: green leg
  `test_attempt_harvest` 24 OK + `test_driver_slice` 118 OK; red leg (production hunks
  reverted) `test_driver_slice` **140 failures**, `test_attempt_harvest` 24 OK (its stand-in
  only changed shape); `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. The
  worktree diff is byte-identical to `patch.diff` afterwards.
- **Against round 8's production code**: the same script, pointed at a scratch bundle in the
  worktree's `.cache/` whose patch is the round-8 → round-9 diff, so its red leg runs these
  tests on round 8's `leaves.py`: **6 failures, exactly the round-8 checks**: the T5 row (2),
  the operator-deny test (2, the folded `home-link/loop/pub` and `home/loop/pub` carried into
  `allowRead`), the `mine` row (2, `seed is None`). So each fix is pinned, not just present.
- **T3** (`engine/scripts/run-suite.sh`): see "T3 result" below.
- **T2** (`engine/scripts/run-docs-check.sh`): lint clean, 70 pages rendered, link audit clean
  (re-run after the last docs edit).

### T3 result

On the final tree: root suite (render + update-compat) **52 OK**; offline driver suite
(`template/tests`) **2992 OK, 2 skipped**; `PDCA-EVIDENCE: root suite OK, driver suite OK`.

### Refuting my own test

- **(a) Genuine red?** Yes. With the production hunks reverted (the C4 gate's own red leg),
  140 assertion failures and no import or load error: every confined and refused row at both
  sites and the rewritten tests. Against round 8's code, the 6 round-8 checks fail. The
  unchanged rows and the `mine` row pass on the base by design.
- **(b) Production path?** Yes. The legs call `_run_review_sandboxed`,
  `_run_advisory_sandboxed`, `run_review`, `run_advisory_leaves`; profile resolution, role
  and model flags, the scope flag, stream flags, the seed write, the carry-over, the refusal
  and the placeholder are all production. Only the vendor CLI is replaced, after the final
  argv exists.
- **(c) Fixture includes the fault?** Yes. The loop is a real symlink pair under the fake
  home, reached only through a real `..` after a real link; the custom family is a real
  `[families.mine]` table resolved by `families.resolve`; the unwritable seed is a real
  read-only `.claude` (as root, a directory at the seed path) and the log must carry the OS's
  own `strerror`; the deny-build fault raises inside the real `_deny_credentials` walk; each
  refused argv and environment is the literal value, with a canary that must not leak.

## Warnings for sign-off

- **THIS instance**: `pdca.toml` `[[leaves.advisory]]` `adversary` and `code-review` (family
  claude, `pdca.toml:892-925`) are allowed shapes. I ran both through the patched
  `_check_leaf_confinement`: confined, claude profile, not refused. So after this lands they
  are ALWAYS seeded with `failIfUnavailable`. On this host `/usr/bin/bwrap` is first on PATH
  and cannot start nested user namespaces, so both will come back as `sandbox-empty`
  placeholders (§6 items) unless the flow's PATH has a working bwrap FIRST. Do not put
  `/usr/local/lib/crpdca` itself on PATH (it also holds a `claude`); use a directory with only
  a `bwrap` link to `/usr/local/lib/crpdca/bwrap` (MANUAL-VERIFICATION.md step 1). The codex
  reviewer is unchanged.
- **Any non-empty `NODE_OPTIONS` in the flow's environment refuses every confined claude
  Check leaf.** Neither it nor `CLAUDE_CODE_RESTRICTED` is set on this host today.
- **Auth in user settings** (`apiKeyHelper`, `env.ANTHROPIC_API_KEY`) now breaks every claude
  Check leaf, not only one with an exemption (docs 05, 09, 11 and the template say so).
- **Doctor is behind**: `doctor._seeds_sandbox` (`f4df6fb:doctor.py:203-211`) counts a Check
  leaf as needing bwrap/socat only with an exemption. Out of scope (#917).
- **Known gaps inside the operator's trust boundary** (adversary, round 8, not scored): an
  absolute path that leads back into the cwd, such as `/proc/self/cwd/target/…/claude`, passes
  the "bare name or absolute path" rule; and `--permission-mode` takes any value,
  `bypassPermissions` included. Both need the operator to write them in `pdca.toml`.
- **The 8 deferred findings** (`deferred-findings.json`) are left for the human, as the
  carry-forward says. Most name round-6 code that is gone (`_LAUNCHERS`, the `NAME=value`
  prefix list); the custom-family one is the finding fixed above, and its "which wins" choice
  is reversible as described under "Choices left open".

## Live check (BLOCKING)

`MANUAL-VERIFICATION.md` in this bundle holds the by-hand leg: steps 1-4 seed the harness's
ACTUAL file through the patched code with no `[leaves.sandbox]` key, run the real CLI with
the exact flag the harness adds, and include the `/usr/bin/bwrap` negative control. I ran
step 2 offline against the round-9 code (temp dirs under the worktree's `.cache/`): it printed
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

Checked this round: the target configures no formatter, linter or git hook (no pre-commit
or linter config at the root, `core.hooksPath` unset, only `*.sample` files in the hooks
dir). Its CI (`.github/workflows/`) runs docs lint + render (`docs-check.yml`, run locally
as T2 above), DCO, docs-immutability (only `docs/design/*`, untouched here), render-check
and require-linked-issue. `git diff --check` is clean and no added Python line is over 100
characters. For publish: the commit needs a DCO `Signed-off-by` trailer
(`CONTRIBUTING.md:7-17`), and the PR body must link the issue ("Closes #936") for
`require-linked-issue.yml`.

Files I wrote outside the bundle: only under the worktree's gitignored `.cache/` (gate logs,
the round-8 cross-check bundle and its temporary git index, the step-2 temp dirs). The
cross-check wrote one unreferenced tree object into the repo's object store
(`94a20fc`, base + round-8 patch); nothing references it.
