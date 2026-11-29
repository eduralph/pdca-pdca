# Build notes — issue 855 / reviewer-sandbox-denies-credential-reads (iteration 2)

Target: `eduralph/pdca-harness @ main`, built in the cycle worktree
(`pdca-harness-0.59.pdca-wt`, HEAD `a36826c` = `pdca-integration/main-r940f92e39f76` =
`origin/main` 43b112c + issue_864). None of the 14 touched files differs between that HEAD
and `origin/main` (`git diff --name-only HEAD origin/main -- <touched>` is empty), and
`patch.diff` applies cleanly to a fresh `git archive origin/main`, so every `path:line` below
holds on `main` + this patch.

I started from the iteration-1 patch (`iteration-v1/patch.diff`, which the carry-forward
points at) and changed what the five carry-forward findings name. The iteration-1 design
(always-seeded policy, posture record, doctor rows, §5/§6) is unchanged except where noted.

## The five findings, and what changed

**1. The masked `gh` token was injected at every allowed domain.**
`template/src/pdca_harness/leaves.py`:
- `_GH_HOSTS` `:3031` (`github.com`, `api.github.com`), plus `$GH_HOST` and `api.$GH_HOST`
  when set (`_gh_inject_hosts` `:3066`; GitHub Enterprise Server serves its API on the same
  host, GHE.com on `api.<tenant>`).
- `_reachable` `:3049` keeps a host only when an `allowedDomains` entry reaches it, by the
  vendor's own rule (read from the 2.1.319 binary, functions `bJe` / `KQt`): `*` matches all,
  `*.d` a strict subdomain of `d` (not `d`), anything else an exact case-insensitive match;
  a `:port` is ignored. It must never say yes where the vendor says no, because the vendor
  rejects an unreachable `injectHosts` entry ("injectHosts entry … is not reachable via
  network.allowedDomains").
- `_confine_credentials` `:3075` reads the policy's `network.allowedDomains` (`:3111`; the
  network grant is already in the policy when `_seed_sandbox_settings` calls it, `:3435`).
  Reachable GitHub hosts ⇒ every mask entry, file and env, carries `injectHosts` (`:3113-3117`).
  None reachable ⇒ the `hosts.yml` paths join the denied paths (`denyRead` + `Read(...)`) and
  `GH_TOKEN` / `GITHUB_TOKEN` / `GH_ENTERPRISE_TOKEN` become `deny` (`:3118-3120`).
- Why deny and not "mask with `injectHosts: []`" for the none-reachable case: the
  sandbox-runtime schema in the same binary adds an issue for exactly that shape ("injectHosts
  is explicitly empty — the credential would be masked but never injected", offset
  ~309666692), and Claude Code's own warning calls it "sentinel-only … tools needing these
  will fail to authenticate". Leaving `injectHosts` unset is the bug itself. Deny is valid,
  and with nothing reachable a mask buys nothing.
- Also added `onExtractNoMatch: "deny"` to each file mask (`:3115`). The reviewer noted it was
  absent. The vendor's default `warn` "leaves the file readable as-is inside the sandbox
  (fail-open)", so a `hosts.yml` whose token the regex misses would expose the real token.
  `deny` makes such a file unreadable. Cost: a keyring-backed `gh` (no `oauth_token:` line) gets
  an unreadable `hosts.yml` inside the sandbox. Its token lives in the keyring, which the
  sandboxed command most likely cannot reach anyway (the vendor applies a seccomp filter for
  unix sockets), so I expect no practical loss. Leg (4) would show it.
- Side effect, intended: the plan reviewer's seed has no network grant, and neither does the
  default Check seed, so in those cases `hosts.yml` is now denied for the model's Read tool too
  (`Read(...)` rules). Iteration 1 left it readable to the Read tool everywhere (deferred
  finding 3). That residual now remains only where `allowedDomains` reaches GitHub.

**2. The user-namespace doctor row probed `unshare`, not bwrap.**
`template/src/pdca_harness/doctor.py`:
- `_USERNS_PROBE` `:186` is now
  `bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true`:
  bubblewrap's own namespace (as the vendor starts it: `--unshare-user --unshare-pid
  --unshare-net`, `--proc /proc`) and the NESTED namespace the vendor's seccomp helper creates
  inside it, which is the step #526 saw fail (`apply-seccomp: write /proc/self/setgroups …`).
- The row only probes when bwrap is on PATH (`:545`); without it the row says "not checked"
  (MISSING, required) instead of guessing.
- Checked on this host (`kernel.apparmor_restrict_unprivileged_userns=1`):
  `unshare -Ur true` → rc 1; `/usr/bin/bwrap … --proc /proc true` → rc 0 (stock
  `bwrap-userns-restrict` lets bwrap in); `/usr/bin/bwrap … unshare -Ur true` → rc 1 (the
  stock profile strips bwrap's children, the #526 failure); `/usr/local/lib/crpdca/bwrap …
  unshare -Ur true` → rc 0 (that copy has an `unconfined` + `userns` profile). So the new probe
  is MISSING exactly where the vendor sandbox fails, and OK after the AppArmor fix the row
  suggests.
- Ruled out: the reviewer's second suggestion, `bwrap --unshare-user --ro-bind / / true` (also
  the vendor's own startup trial, `I4` in the binary). It skips the nested namespace, so on
  this host it says OK while the sandbox fails. Without `--proc /proc`, `unshare` inside a
  `--ro-bind / /` fails on a read-only `/proc` ("cannot open /proc/self/uid_map: Read-only file
  system"), which would make the row MISSING everywhere.
- The hint now says which AppArmor fix works: a profile that allows `userns` for the programs
  bwrap runs (the stock `bwrap-userns-restrict` does not), or the sysctl.

**3. `$XDG_CONFIG_HOME/git/credentials` was not denied.**
`_confine_credentials` `:3101-3103`: when `$XDG_CONFIG_HOME` is set, every `.config/…` entry of
`_CREDENTIAL_PATHS` is denied under it too (today that is `git/credentials`; `gh/hosts.yml` was
already handled). This matches the brief's Case ("set → both the default and the named
location"). Not done: other relocating variables (`CARGO_HOME`, `DOCKER_CONFIG`, `KUBECONFIG`,
`AWS_SHARED_CREDENTIALS_FILE`, `NETRC`, `GIT_CONFIG_GLOBAL`). The patch does not read any of
them, the carry-forward did not ask for them, and the breadth of the list is deferred
finding 2, held for the human.

**4. macOS: docs promised a mask the vendor turns into a deny.**
`docs/05-check.md:662-674`: on macOS and Windows a file `mask` becomes a `deny` (vendor schema:
"On macOS and Windows `mask` currently degrades to `deny`"), so `hosts.yml` is unreadable in the
sandbox and `gh` loses the token it reads from that file.

**5. A refused spawn produced a false second §6 item (or a false "accepted" §5 line).**
- `leaves.py` `_admit_spawn` `:3182-3192`: the record now carries `"spawned"` (false when the
  leaf is refused). It still says `seeded: false` / `posture: "seed failed"`, as the brief's
  Case requires.
- `template/src/pdca_harness/assemble.py` `_weaker_posture` `:505`: a record with
  `spawned: false` is not a weaker posture, so neither `_posture_items` (§6) nor `_posture_line`
  (§5) reports it. The `_FAIL_SANDBOX` placeholder stays the one item. Any other value
  (missing key, true) is still judged, so fail-closed reading is unchanged.
- `docs/05-check.md:676-679` says so; `:704-707` drops "a seed that failed" from the list of
  reported postures.

## Something the brief did not know: the mask cannot inject from project settings (2.1.319)

The brief's leg (1)(b) says the `gh` mask lets "the reviewer's own prior-art `gh pr list
--state closed` still authenticate through the vendor proxy". On Claude Code 2.1.319 it will
not, with the policy the harness can seed:

- Claude Code's own mask check (function `zue`, offset ~288709662): mask entries with
  `network.tlsTerminate` unset and no `allowPlaintextInject` get "are configured but TLS
  termination is unavailable — sandboxed commands see only a sentinel value and the proxy
  cannot substitute the real credential on egress, so tools needing these will fail to
  authenticate".
- `sandbox.network.tlsTerminate` and `sandbox.credentials.allowPlaintextInject` are both
  "Only honored from user, managed/policy, or CLI (`--settings`) settings — project settings
  (.claude/settings.json and .claude/settings.local.json) are ignored" (schema text,
  offset ~282523303). The harness seeds project settings and drops user settings
  (`--setting-sources project`).
- `credentials.files` / `credentials.envVars` themselves are NOT restricted to trusted tiers
  (only `allowPlaintextInject`, `awsPairs` and `sigv4` carry that note), so the deny / mask /
  scrub this patch seeds does take effect from project settings.

So inside the leaf: a test sees the placeholder (the security goal holds), but `gh` also sends
the placeholder and GitHub refuses it, unless the operator's managed settings turn TLS
termination on. The prior-art check then defers to the human, as before #277. I wrote this
into docs 05 (`:662-674`, and the #277 section `:787-790`) instead of the iteration-1 claim
that `gh` "still works". `injectHosts` still matters: wherever managed settings DO enable
termination, it is what keeps the token from being injected at crates.io.

What I did not do, and why: enable termination through the CLI tier for the leaf (flag
settings load whatever `--setting-sources` says; its help text lists only "user, project,
local"). Sketch, roughly 10 production lines plus tests:

```python
# leaves._settings_scope_argv, when the seed masks a gh credential:
return [*profile.settings_scope_argv,
        "--settings", json.dumps({"sandbox": {"network": {"tlsTerminate": {}}}})]
```

It is not a cost problem. `tlsTerminate` is marked "[EXPERIMENTAL]", and with no
`excludeDomains` the proxy terminates TLS for EVERY host the re-run reaches (`AK()` returns
true for all hosts unless excluded), using an ephemeral CA that each tool must trust. That
changes how every package fetch in a red→green behaves, which is beyond this brief's Scope and
not something I can verify without a live sandbox. It is a sign-off decision: accept the
regression of #277's mechanical prior-art check for claude reviewers, or open a follow-up
for the `--settings` grant (perhaps with `excludeDomains` for every non-GitHub allowed
domain). It is in the leg-(4) §6 item below so it is not missed.

## Vendor schema — what I read, and where

Claude Code 2.1.319 (`~/.local/share/claude/versions/2.1.319`; the brief named 2.1.316, this
host has moved on). No web access to the hosted reference from the Do sandbox, so everything
is read from the binary's zod schema and code:

- `credentials.files[]`: `{path, mode: deny|mask, extract?, onExtractNoMatch?: warn|deny|error,
  decode?, maskClaims?, maskDuplicates?, injectHosts?}`. `injectHosts`: "If unset, defaults to
  `network.allowedDomains` — the credential is injected at every reachable host. Each entry
  must be reachable via `network.allowedDomains` (sandbox-runtime validates this)."
- `credentials.envVars[]`: `{name, mode, extract?, onExtractNoMatch?, decode?, maskClaims?,
  injectHosts?}`, same `injectHosts` text.
- An invalid credentials entry is "degraded to mode `deny`" (fail closed), so a shape mistake
  here would deny, not expose.
- `filesystem.denyRead`: "Merged with paths from Read(...) deny permission rules", which is
  why a masked `hosts.yml` gets no `Read(...)` rule.

The seeded shapes match these. Whether the CLI HONOURS them on a live host is leg (4).

**Bash with `~/.claude` denied.** 2.1.319 sources its shell snapshot from
`~/.claude/shell-snapshots` as ``source … 2>/dev/null || true``, so a denied read should cost
the operator's aliases/functions, not Bash. One of the by-hand checks.

## Tests

Changed or added in this iteration (all in the brief's named files):

- `template/tests/test_driver_slice.py`
  - `_assert_credential_policy` `:1083` takes `masked_at`: masked ⇒ checks `injectHosts` on every
    mask entry first, then `onExtractNoMatch: deny`, `extract`, no `Read` rule; none ⇒ checks
    `hosts.yml` in `denyRead` + `Read(...)`, `GH_*` = `deny`, no `injectHosts` anywhere.
  - `test_the_masked_gh_credential_is_injected_only_at_github` `:1190`: the reviewer's
    failing case (`allowedDomains` with `index.crates.io` / `static.crates.io`).
  - `test_the_inject_hosts_follow_the_vendors_reach_rule` `:1206`: `*.github.com`,
    `GitHub.com:443`, `*`, `$GH_HOST`.
  - `test_with_no_github_host_reachable_the_gh_credential_is_denied` `:1227`.
  - `test_the_directories_the_location_variables_name_are_covered_too` `:1146`: asserts
    `$XDG_CONFIG_HOME/git/credentials` first, then both shapes (denied, then masked).
  - `test_a_failed_seed_never_leaves_the_leaf_unsandboxed` `:790` and
    `test_the_posture_record_is_written_beside_the_review` `:1241`: the `spawned` field.
  - `test_the_check_grants_are_still_carried_beside_the_credential_policy` `:1177`: masked
    at the granted GitHub hosts.
- `template/tests/test_external_dependency_section6.py`
  `test_a_refused_spawn_is_reported_by_its_placeholder_not_by_its_posture` `:410`: real
  `_run_review_sandboxed` with the seed write failing (ENOSPC), with and without
  `posture_reason`; exactly one §6 item (the placeholder), no posture item, no §5 line.
- `template/tests/test_doctor.py` `_fake_host` `:589` puts fake `bwrap` / `unshare` / `socat` on
  PATH and runs the REAL probe through a real shell:
  `test_the_user_namespace_row_asks_bwrap_not_a_bare_unshare` `:605` (bwrap profile allows
  userns, bare `unshare` denied ⇒ OK; stock-profile shape ⇒ MISSING),
  `test_a_bare_unshare_that_works_does_not_vouch_for_bwrap` `:624`,
  `test_without_bwrap_the_user_namespace_row_is_not_guessed` `:635`.

The iteration-1 tests the brief listed as rewritten are unchanged from iteration 1.

### Red → green (project runner)

`PDCA_BUNDLE=… PDCA_WORKTREE=… ./engine/scripts/run-verify.sh` (the instance's C4 gate), on the
final `patch.diff`: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`, rc 0. Green:
37 + 95 + 36 + 32 tests OK. Red (production hunks reverted to base): doctor 19 failures, driver
slice 11 failures + 16 errors (`FileNotFoundError` on the absent record, `KeyError` on absent
keys: assertions, not imports), §6 8 failures + 2 errors, plan advisory 1 failure; no
`unittest.loader._FailedTest`. Afterwards `git diff` equals `patch.diff` byte for byte.

Whole suite via `./engine/scripts/run-suite.sh`: root 52 OK, driver 2987 OK (2 skipped).
Docs via `./engine/scripts/run-docs-check.sh`: lint clean, render + link audit clean; the CI's
`.github/docs-check/docs_links.py`: 0 broken. The target has no formatter or pre-commit hook
(no `.pre-commit-config.yaml`, no active `.git/hooks`, no `core.hooksPath`); CI adds DCO, which
the publish commit's `-s` covers. New lines stay within the files' 100-column style.

### Refute my own test

- **(a) Genuine red?** Yes, against two baselines. Against base, the C4 red leg above: all four
  modules red on assertions. Against the iteration-1 production code (`template/src` swapped to
  `iteration-v1/patch.diff`'s hunks, tests kept, then restored from `patch.diff` and checked
  byte-equal), each new test fails on its own finding: `None != ['github.com',
  'api.github.com']` (no `injectHosts`); `'…/xdg/git/credentials' not found in [denyRead]`; the
  row `unprivileged user namespaces` OK where it must be MISSING and the reverse; a §6 item
  "reviewer sandbox posture (reviewer) … seed failed" and a §5 line "seed failed — accepted by
  posture_reason" for a leaf that never ran; `KeyError: 'spawned'`. 18 red in total.
- **(b) Production path?** Yes. Seeds come from `leaves._run_review_sandboxed` /
  `_run_advisory_sandboxed` / `_seed_plan_sandbox_settings`, read back from the sandbox cwd;
  only the vendor spawn (`leaves._invoke`) is a recorder, as in the peer test `:574`. The §6
  test runs the real spawn, `assemble.assemble_summary` and `signoff.open_needs_human`. The
  doctor tests run `doctor.run` and the real `doctor.probe` through `/bin/sh`; only the three
  binaries on PATH are fakes standing in for the kernel / AppArmor answer.
- **(c) Fixture includes the fault?** Yes for everything offline: a package registry in
  `allowedDomains` (the injection target), `XDG_CONFIG_HOME` set, a host where bwrap is allowed
  and bare `unshare` is not (and the reverse), a seed write that fails, with and without a
  reason. No offline fixture contains a running vendor sandbox enforcing the policy; that is
  leg (4), below.

## Leg (4) — by hand, blocking

`MANUAL-VERIFICATION.md` in this bundle has the steps, updated for this iteration
(`injectHosts` with a non-GitHub echo host, the no-GitHub deny case, and the expected `gh`
failure). I did not run a live claude session: it would spend the operator's model quota and
credentials from inside the build, and the stock `/usr/bin/bwrap` on this host fails the nested
namespace probe anyway (a claude reviewer here refuses to start). For a fix bundle nothing in
the summary reads `MANUAL-VERIFICATION.md`, so the marker below is what puts it in §6.

NEEDS-HUMAN external dependency: a host where the Claude Code sandbox can start (bubblewrap + socat + a nested unprivileged user namespace) with a live claude CLI — leg (4) was not run (the vendor honouring denyRead / the credentials.files mask with injectHosts / credentials.envVars, and Bash still running with ~/.claude denied); expect the leaf's `gh pr list` to FAIL to authenticate on Claude Code 2.1.319 unless managed settings enable sandbox.network.tlsTerminate (project settings cannot, see build-notes) — decide at sign-off whether that loss of #277's mechanical prior-art check is accepted; follow MANUAL-VERIFICATION.md in this bundle and record the verdict in §9.

```toml
[[doctor.checks]]
id    = "claude-sandbox-host"
cmd   = "command -v socat >/dev/null && bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true"
hint  = "apt install bubblewrap socat; let the sandbox nest a user namespace (Ubuntu: sudo sysctl kernel.apparmor_restrict_unprivileged_userns=0, or a bwrap AppArmor profile that allows userns for the programs it runs)"
level = "WARN"        # the slice builds and its offline tests pass without it
```

(With this patch the harness's own doctor prints the same three rows for every claude reviewer;
the row above is only for a brief's `External dependencies` token.)

## Impact at sign-off

- **This instance** (codex reviewer, `network_access = true`): `pdca doctor` prints `MISSING
  reviewer sandbox posture (reviewer) family has no read-deny; widened: network_access` (rc 1),
  and every bundle gets one §6 item, until `[leaves.sandbox] posture_reason = "…"` is set or the
  reviewer moves to claude. The brief's Ordering note calls the key `widened_reason` once; the
  shipped key is `posture_reason`, the brief's final name.
- **Claude-reviewer instances**: the three impacts in docs 05 (user-scope settings always
  dropped, write/network confinement always on, `failIfUnavailable` always on), plus the `gh`
  point above: on 2.1.319 the prior-art check cannot authenticate from the leaf without managed
  TLS termination, and on macOS/Windows `hosts.yml` is denied outright.

### Release-note draft (for the release step; no in-tree changelog exists)

> **Reviewer sandbox denies credential reads (#855).** Every Claude reviewer and advisory leaf
> now runs under a harness-seeded, fail-closed sandbox that denies reads of common credential
> locations and unsets credential environment variables for the commands it runs — with or
> without `[leaves.sandbox]` keys. The `gh` token is masked where the leaf may reach GitHub
> (and injected only at GitHub hosts), denied otherwise. Behaviour changes: the reviewer never
> reads your user-scope Claude settings (move auth there to the environment); a reviewer that
> ran unsandboxed now gets write and network confinement too; a host whose sandbox cannot start
> gets a placeholder review instead of an unconfined one; and on Claude Code 2.1.319 the
> reviewer's own `gh pr list` cannot authenticate unless managed settings enable TLS
> termination, so the prior-art check defers to you. A Codex or Gemini reviewer (no read-deny)
> and either widening key are reported: `pdca doctor` shows a required MISSING row and each
> bundle gets a §6 item, until the new `[leaves.sandbox] posture_reason` says why.

## Known limits (not fixed here)

- Managed policy (`managed-settings.json`) still loads and can widen the leaf.
- `injectHosts` is computed against the SEEDED `allowedDomains`. Domains managed policy adds
  are not considered: GitHub allowed only there ⇒ the `gh` credential is denied (fail closed).
- A relative `$CLAUDE_CONFIG_DIR` / `$XDG_CONFIG_HOME` etc. is made absolute against the
  harness's cwd, not the leaf's.
- What the vendor does with a mask entry for a file that does not exist (no
  `$GH_CONFIG_DIR/hosts.yml`) is not stated by the schema; leg (4) on such a host would show it.
- Deferred findings (18, `deferred-findings.json`) are untouched: they are held for the human.
