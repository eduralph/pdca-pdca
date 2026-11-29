# Build notes — issue 855 / reviewer-sandbox-denies-credential-reads

Target: `eduralph/pdca-harness @ main`, built in the cycle worktree
(`pdca-harness-0.59.pdca-wt`, HEAD `a36826c` = `pdca-integration/main-r940f92e39f76`, which
is `origin/main` 43b112c + issue_864; none of the five production files differ from
`origin/main`, so every `path:line` below holds on `main` + this patch).

## What changed (production)

**Seeding — `template/src/pdca_harness/leaves.py`**

- The named minimums, as data: `_CREDENTIAL_PATHS` `:3010`, `_CREDENTIAL_DIR_VARS` `:3016`,
  `_GH_HOSTS_EXTRACT` `:3021`, `_MASKED_ENV_VARS` `:3022`, `_DENIED_ENV_VARS` `:3026`.
- `_confine_credentials` `:3040` adds the three vendor blocks to a policy dict in place:
  `sandbox.filesystem.denyRead`, `sandbox.credentials.files` (`{path, mode: "mask",
  extract}`), `sandbox.credentials.envVars` (`{name, mode}`), plus `Read(//p)` and
  `Read(//p/**)` permission denies per denied path. Paths are absolute, given + resolved
  (`_spellings` `:3034`, the `Edit` rule's pattern from `_seed_plan_sandbox_settings`).
- `_seed_sandbox_settings` `:3208`: for a family with `settings_scope_argv` (claude) the
  three fail-closed keys are seeded **unconditionally** (`:3335`); `excludedCommands` only
  rides when configured (`:3350`); the credential blocks are added at `:3378-3379`. The codex
  refusal block is byte-identical to before. A family with no settings seed (codex) gets
  exactly what it got before (the network keys, or no file).
- `_settings_scope_argv` `:3189`/`:3205`: the confinement flag now rides on every landed seed,
  not only on an exemption. (`cfg` param kept, unused, so the caller `_sandbox_argv` is
  unchanged.)
- `_seed_plan_sandbox_settings` `:3401`/`:3446`: the same blocks; its failure fallback is
  unchanged (as the brief requires).
- `sandbox_posture` `:3085` + `POSTURE_CLEAN` `:3082`: the ONE posture reading, shared by the
  spawn record, `doctor`, and (through the record) §5/§6.
- `_admit_spawn` `:3115`: writes the record (`_replace_record`, atomic), and refuses the
  spawn — settled `_FAIL_SANDBOX` error log + the site's placeholder — when a confinable
  leaf's seed did not land, or when the record itself cannot be written.
- Called from `_run_review_sandboxed` `:3503` (where `PDCA_TARGET` is set) and
  `_run_advisory_sandboxed` `:3924`; `advisory_posture` `:3744` names the advisory record.
  A stale record is unlinked before each (re)spawn: `run_review` `:2904`,
  `run_advisory_leaves` `:3887` (after the `only_missing` skip, so a skipped leaf keeps its
  record).

**Config — `config.py`**: `leaf_posture_reason` `:258`; strict parse `:690-696` mirroring
`network_access` (not a non-empty string ⇒ a stderr line + absent).

**State — `state.py`**: `REVIEW_POSTURE` `:81`, in `DOWNSTREAM_OF_BRIEF` `:138`; the advisory
twin `check-advisory-*.posture.json` in `DOWNSTREAM_GLOBS` `:174` (else attempt 1's advisory
record would survive an iterate and be read by attempt 2's §6).

**Doctor — `doctor.py`**: `_sandbox_expected` `:187` now true for any command-mode
reviewer/advisory/plan-advisory leaf on a confinable family (`_sandboxed_leaves` `:219`); the
user-namespace row `:542` (`_USERNS_PROBE` `:180`); the posture rows `_posture_rows` `:226`,
section printed at `:553`.

**Assemble — `assemble.py`**: §6 items `:425` from `_posture_items` `:510` (HUMAN,
`no_verdict=True`); record reading `_posture_records` `:482` / `_weaker_posture` `:491`
(fail closed: unreadable or not positively all-four ⇒ a gap); the §5 line `_posture_line`
`:525`, applied at `:662` to the reviewer block and each advisory block.

**Docs**: docs 05 new section "What the reviewer's sandbox denies (issue #855)" (named
minimums, the three impacts, the posture table, the key), the grants table gains "reads" and
"env" columns, the "rides with the exemption" paragraph is superseded; docs 09 `[leaves.sandbox]`
row; docs 08 doctor rows; docs 01 one sentence; `pdca.toml.jinja` comment + commented key.

## Vendor schema — verified against the installed binary

The brief named Claude Code 2.1.316; the host now has **2.1.319**
(`~/.local/share/claude/versions/2.1.319`). I read the zod settings schema out of that binary
(no web access to the hosted reference from the Do sandbox):

- `sandbox.filesystem.denyRead: string[]` — "Additional paths to deny reading within the
  sandbox. Merged with paths from Read(...) deny permission rules."
- `sandbox.credentials.files: [{path, mode: "deny"|"mask", extract?, onExtractNoMatch?,
  decode?, maskClaims?, maskDuplicates?, injectHosts?}]` — `path`: "absolute, ~ expanded, or
  relative to the settings file root"; `mask` on a path ending in `/` is a schema error;
  `extract` group 1 is the credential; `injectHosts` defaults to `network.allowedDomains`.
- `sandbox.credentials.envVars: [{name, mode: "deny"|"mask", extract?, …}]` — "`deny` unsets
  the variable for sandboxed commands; `mask` substitutes a sentinel … and injects the real
  value at the proxy".
- `allowPlaintextInject` / `awsPairs` are "Only honored from user, managed/policy, or CLI
  settings — project settings … are ignored". I seed neither.

So the seeded shapes are the documented ones. Whether the CLI HONOURS them on a live host is
leg (4) — see below.

**Bash with `~/.claude` denied.** The obvious risk of denying `~/.claude` is the Bash tool's
shell snapshot (`~/.claude/shell-snapshots/…`), which every command sources first. In 2.1.319
the wrapper is ``source ${snapshot} 2>/dev/null || true`` (binary offset ~295226844), so a
denied read costs the operator's aliases/functions, not Bash. Still one of the by-hand checks.

## Decisions, and what I ruled out

- **Codex gets no seed.** The brief scopes the seed to "a family with a settings seed
  (claude)" and codex "unchanged in argv". Codex reads no `.claude/settings.json`, so seeding
  it there would only make the record lie ("seeded"). Its record and doctor row say "family
  has no read-deny" instead.
- **No `Read(...)` deny on the masked `hosts.yml`.** The schema merges `Read(...)` denies
  INTO `denyRead`, so a Read deny there would turn the mask into a deny and break the
  reviewer's own `gh pr list` (#277). Residual, stated plainly: the model's Read tool runs
  outside the sandbox and is NOT masked, so the reviewer model itself could Read the real
  `hosts.yml`. The brief's threat (code in the patch, run by Bash) is covered; a
  prompt-injected reviewer model reading the file with its Read tool is not. Closing that
  would need a vendor way to deny the Read tool without touching the sandbox, which the
  schema does not offer.
- **`onExtractNoMatch` left at the default `warn`.** A keyring-backed `gh` keeps no
  `oauth_token:` line in `hosts.yml`; `deny` would then make the file unreadable and break
  `gh` for no secret protected. `warn` leaves a token-free file readable.
- **Both `Read(//p)` and `Read(//p/**)`**: the list mixes files (`~/.claude.json`) and dirs;
  `//p/**` alone would not match a file.
- **Record-write failure refuses the spawn** (one step beyond the brief): §6 reads only the
  record, so a leaf whose record could not be written could never be reported — the brief's
  fail-closed rule ("a posture the harness cannot show … is NEEDS-HUMAN") applied to the
  record itself. Cost: 1 extra condition in `_admit_spawn`.
- **Doctor's bubblewrap rows are Linux-only** (`doctor.py:526`, one `and` on the existing
  condition). Before, the rows rode on an exemption; now they fire for every claude reviewer,
  so without the guard every macOS claude instance would get three required MISSING rows for
  Linux-only tools its (Seatbelt) sandbox never uses. The test helper pins `sys.platform` so
  the suite stays portable.
- **User-namespace probe** (`_USERNS_PROBE`): `unshare -Ur true` decides when `unshare`
  exists; only when it is absent do the kernel / AppArmor knobs answer. A literal "either
  passes ⇒ OK" would let a permissive knob mask a seccomp-denied `unshare` (a container) — a
  false OK on a required row.
- **§6: one item per non-clean record** (reviewer and each advisory), HUMAN + `no_verdict`:
  a rebuild cannot change the sandbox, and every Check rewrites the record, so auto-iterate
  must neither rebuild for it nor defer it (same treatment as the decorrelation note, #605).
  A "seed failed" record also yields an item beside the `_FAIL_SANDBOX` placeholder — the
  brief's leg (3) says "anything other than" the clean posture, so I kept it literal.
- **`posture_reason` is a plain dataclass field** set by `Config.load`; tests set it as an
  attribute (`cfg.leaf_posture_reason = …`) or via TOML, so the red leg imports cleanly.
- **Smaller-diff restructure**: the claude branch of `_seed_sandbox_settings` was first
  written as `if … elif …`, re-indenting the 20-line codex refusal; rewritten so that block
  is untouched.

## Tests

Appended (brief's list): `test_driver_slice.py` — 10 #855 tests (claude no keys, location
variables set, grants still carried, record written, record names widening + reason, codex
argv + record, advisory policy + record, plan seed blocks, and the seed-failure refusal
rewritten in place); `test_doctor.py` — 10 (OK / MISSING / WARN, codex with and without
`network_access`, advisories, claude + codex plan-advisory, strict parse ×4 values, userns);
`test_external_dependency_section6.py` — 8 (codex item + C6 + kind, widened claude item,
reason ⇒ §5 line and empty §6, clean ⇒ nothing, record-not-config, unreadable ⇒ item,
advisory record, stub ⇒ no record).

Rewritten because they pinned the removed behaviour. The brief listed `:620 :639 :708 :801
:934 :939 :945 :949` (driver slice) and `:349 :362 :406` (doctor). Also rewritten, same reason,
not in the brief's list:
- `test_driver_slice.py` `test_the_exemption_is_seeded_without_any_project_settings` and
  `test_an_exemption_alone_is_enough_to_seed` — exact-dict equality on the old seed; now
  assert the same keys plus no `network` / only `Read` denies.
- `test_driver_slice.py` `test_a_failed_seed_never_leaves_the_leaf_unsandboxed` — now the
  refusal (the brief's "seed-failure refusal").
- `test_driver_slice.py` `…_is_not_forced_to_fail` / `…_is_not_confined` /
  `…_is_not_silently_hardened` — same superseded rule as `:801`; they ran on the codex default
  so they stayed green, but their names/comments stated a rule now false for claude.
- `test_doctor.py` `test_present_deps_pass` — an exemption now widens the posture; it sets a
  reason. `test_a_codex_plan_advisory_leaf_needs_no_claude_deps` — the codex plan-advisory
  posture row (a brief Case).
- `test_plan_advisory.py` `test_the_seeded_policy_keeps_the_target_and_the_bundle_read_only`
  — exact-dict equality on the plan seed; now: the three keys unchanged and only
  `filesystem` + `credentials` added.

### Red → green (project runner)

`PDCA_BUNDLE=… PDCA_WORKTREE=… ./engine/scripts/run-verify.sh` (the instance's C4 gate):
`PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`, rc 0. Green leg: 34 + 92 + 35 +
32 tests OK. Red leg (production hunks reverted, tests kept): doctor 16 failures, driver slice
11 failures + 10 errors (`FileNotFoundError` on the absent posture record — assertions, not
imports), §6 8 failures, plan advisory 1 failure; no `unittest.loader._FailedTest`. Every one
of the 42 new/rewritten #855 tests is in the red-leg failure list. Whole offline suite: 2980
tests OK; root render/update suite: 52 OK; docs lint + site render + link audit clean.

### Refute my own test

- **(a) Genuine red?** Yes. `run-verify.sh` reverted the production hunks (`git apply -R
  --exclude=tests/* --exclude=template/tests/*`) and re-ran: all four modules red, each new
  test failing on an assertion (e.g. `seen["content"]` is None — no seed — for a claude
  reviewer with no keys; no `check-review.posture.json`; no posture row in doctor output; no
  §6 item). The worktree was restored to base + patch afterwards (diff compared byte-equal).
- **(b) Production path?** Yes. The seed tests drive `leaves._run_review_sandboxed` /
  `_run_advisory_sandboxed` / `_seed_plan_sandbox_settings` and read the file the production
  code wrote into the sandbox cwd; only the vendor CLI spawn (`leaves._invoke`) is replaced by
  a recorder, as in the peer test `:571`. The §6 tests produce the record through the same
  real spawn and run the real `assemble.assemble_summary` + `signoff` / `cli._signoff`. Doctor
  tests run `doctor.run` on a `Config.load`ed TOML; only `_have` (bwrap/socat), the `unshare`
  probe and `sys.platform` are pinned.
- **(c) Fixture includes the fault?** Yes for what is offline-testable: the fixtures are the
  failing shapes themselves — a claude reviewer with NO `[leaves.sandbox]` keys (the reported
  hole), a symlinked HOME (both spellings), the location variables set, a failing seed write,
  a codex reviewer with `network_access = true` (this instance). What NO offline fixture can
  include is a running vendor sandbox enforcing the policy — that is leg (4), below.

## Leg (4) — by hand, blocking

`MANUAL-VERIFICATION.md` in this bundle has the steps (seed with the harness's own function,
run `claude -p --setting-sources project` in that dir, probe `hosts.yml`, the env, `~/.ssh` /
`~/.claude`, `gh pr list`, and plain Bash). I could not run it: the Do sandbox itself denies
unprivileged user namespaces (`unshare -Ur true` → `write failed /proc/self/uid_map:
Operation not permitted`), so bubblewrap cannot start a nested sandbox here and a seeded leaf
would refuse (`failIfUnavailable`). Nothing in the bundle summary reads `MANUAL-VERIFICATION.md`
for a fix bundle, so I declare it with the marker so it lands in §6 and blocks accept:

NEEDS-HUMAN external dependency: a host where the Claude Code sandbox can start (bubblewrap + socat + unprivileged user namespaces) with a live claude CLI — the Do sandbox denies user namespaces, so leg (4) (the vendor honouring denyRead / credentials.files mask / credentials.envVars, `gh pr list` still authenticating through the proxy, Bash still running with ~/.claude denied) was not run; follow MANUAL-VERIFICATION.md in this bundle and record the verdict in §9.

```toml
[[doctor.checks]]
id    = "claude-sandbox-host"
cmd   = "command -v bwrap >/dev/null && command -v socat >/dev/null && unshare -Ur true"
hint  = "apt install bubblewrap socat; allow unprivileged user namespaces (Ubuntu: sudo sysctl kernel.apparmor_restrict_unprivileged_userns=0, or an AppArmor profile for bwrap)"
level = "WARN"        # the slice builds and its offline tests pass without it
```

(With this patch the harness's own doctor already prints the three rows for every claude
reviewer; the row above is only for a brief's `External dependencies` token.)

## Impact at sign-off

- **This instance** (`pdca-pdca`, codex reviewer, `network_access = true`): `pdca doctor` will
  print `MISSING reviewer sandbox posture (reviewer) family has no read-deny; widened:
  network_access` (rc 1), and every bundle gets one §6 item, until `[leaves.sandbox]
  posture_reason = "…"` is set or the reviewer moves to claude. The brief's Ordering note
  calls the key `widened_reason` in that one place; the key shipped is `posture_reason`
  (the brief's final name).
- **Claude-reviewer instances**: the three impacts in docs 05 — user-scope settings always
  dropped (auth must live in the environment), write/network confinement now always on, and
  `failIfUnavailable` always on (no bwrap/socat/userns ⇒ placeholder review on every bundle).

### Release-note draft (for the release step; no in-tree changelog exists)

> **Reviewer sandbox denies credential reads (#855).** Every Claude reviewer and advisory leaf
> now runs under a harness-seeded, fail-closed sandbox that denies reads of common credential
> locations, masks the `gh` token, and unsets credential environment variables for the
> commands it runs — with or without `[leaves.sandbox]` keys. Three behaviour changes: the
> reviewer never reads your user-scope Claude settings (move auth there to the environment);
> a reviewer that ran unsandboxed now gets write and network confinement too; and a host whose
> sandbox cannot start gets a placeholder review instead of an unconfined one. A Codex or
> Gemini reviewer (no read-deny) and either widening key are now reported: `pdca doctor`
> shows a required MISSING row and each bundle gets a §6 item, until the new
> `[leaves.sandbox] posture_reason` says why.

## Known limits (not fixed here)

- Managed policy (`managed-settings.json`) still loads and can widen the leaf (docs 05 already
  says so).
- A relative `$CLAUDE_CONFIG_DIR` etc. is made absolute against the harness's cwd, not the
  leaf's.
- What the vendor does with a `mask` entry for a file that does not exist (no
  `$GH_CONFIG_DIR/hosts.yml`, or no `hosts.yml` at all) is not stated by the schema — leg (4)
  on a host without one would show it.
