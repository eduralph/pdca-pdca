# Build notes — issue #936 (round 7: the allow-list)

Target: `eduralph/pdca-harness @ main`, built on the wave base `f4df6fb` (main + accepted
#934 + #935), in the worktree `/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l1`. Line numbers
below are `f4df6fb:<line>` for the base and plain `<line>` for the patched file.

## What changed, and why

The invariant: a claude Check reviewer or advisory never runs without the harness-seeded
deny policy, and when the harness cannot put that policy in place, or cannot show the leaf
will load it, the leaf does not run. On the base three things broke it: the seed was written
only when something was granted (`f4df6fb:leaves.py:3820-3821`), `--setting-sources project`
rode only on an exemption (`f4df6fb:leaves.py:3640`, `:3651-3653`), and a failed seed fell
back to the operator's ambient settings (`f4df6fb:leaves.py:3831-3852`). A
`[families.claude]` override or a wrapper argv opened it further.

The fix carries the invariant through every place the brief names, so no single module is
the whole answer:

1. **One reading of the leaf, an allow-list.** `_check_leaf_confinement`
   (`leaves.py:3921-3963`) decides, once per spawn, whether a Check leaf is confined. It
   reads the CONFIGURED argv word by word with `_unconfinable_argv` (`leaves.py:3831-3877`):
   S1 `claude` / a path with basename `claude`; S2 `node` + a path ending
   `@anthropic-ai/claude-code/cli.js`, nothing between; S3 a bare `env` + S1/S2, no `-` word
   and no word with `=`; then only the options in the brief, `--opt V` or `--opt=V`. The
   option sets are data (`leaves.py:3784-3792`). Nothing parses a shell; the only split is the
   advisory warning's `str.split()` (`_names_claude_code`, `leaves.py:3899-3904`).
   - family `claude`: not an allowed shape ⇒ `_LeafNotSpawned` naming the word and index
     (`_not_allowed`, `leaves.py:3820-3823`) or the option `missing its value`
     (`_missing_value`, `leaves.py:3826-3828`).
   - codex, gemini (`_NOT_CLAUDE_FAMILIES`, `leaves.py:3769`): never read, never confined.
   - every other family (none, `generic`, `other`, unknown): an allowed shape ⇒ confined
     exactly like claude; otherwise unchanged, plus one stderr warning when a piece names
     Claude Code (option A).
   - a confined leaf is still refused when `model` / `effort` / `agent` opens with `-`
     (`leaves.py:3955-3958`) or the flow environment has a non-empty
     `CLAUDE_CODE_RESTRICTED` or a loader in `NODE_OPTIONS` (`_unconfinable_env`,
     `leaves.py:3880-3896`; names the variable, never the value).
2. **Pinned profile.** A confined leaf gets `families.BUILTIN["claude"]` or
   `BUILTIN["generic"]` (`leaves.py:3963`) and the sites pass it to `_invoke` through the
   new `profile=` keyword (`leaves.py:597`, `:638-639`; was `f4df6fb:leaves.py:630`), so
   `_role_injection`, `_mapped_argv`, the stream flags and the seed separator all come from
   the built-in. An override table for the leaf is ignored with one stderr line naming the
   fields (`_note_ignored_overrides`, `leaves.py:3907-3918`).
3. **Literal flag, keyed on the verdict.** `_settings_scope_argv(..., confined=)` returns
   the literal `_CLAUDE_SCOPE_ARGV = ("--setting-sources", "project")` (`leaves.py:3764`,
   `:4030-4031`) for a confined leaf, whatever the profile says. `_sandbox_argv` passes the
   verdict through (`leaves.py:3966-4004`).
4. **Always seeded, refused instead of the fallback.** `_seed_sandbox_settings(...,
   confined=)` (`leaves.py:4037`) writes `enabled`, `allowUnsandboxedCommands: false`,
   `failIfUnavailable` for every confined leaf, plus `excludedCommands` when an exemption is
   set (`leaves.py:4179-4184`; was gated on `profile.settings_scope_argv` at
   `f4df6fb:leaves.py:3782-3797`). It adds the operator-deny carry-over
   (`leaves.py:4233-4234`). Any failure for a confined leaf raises `_LeafNotSpawned`: the
   write stage names the seed path and the OSError text, the build stage names the exception
   type and message (`leaves.py:4242-4251`). The ambient fallback stays only for leaves the
   harness does not confine (codex keeps it, as before).
5. **The not-spawned branch at both sites.** `_run_review_sandboxed` (`leaves.py:4382-4404`;
   was `f4df6fb:leaves.py:3932-3939`) and `_run_advisory_sandboxed` (`leaves.py:4820-4838`;
   was `f4df6fb:leaves.py:4349-4356`) wrap the verdict and the seed; `_refuse_unspawned`
   (`leaves.py:4334-4362`; it and `_LeafNotSpawned` are the round-6 refusal, kept as the
   brief allows, with a reworded log header and the stale memory log cleared) writes a
   SETTLED `*.error.log` and calls the site's own
   `unavailable` callback with `_FAIL_STARTUP`, the same callback a spawn `OSError` reaches
   through `_failure_class` (`f4df6fb:leaves.py:4020-4037`). The `unavailable` lambda that
   was inline at `f4df6fb:leaves.py:3975` / `:4379` is now one local function per site,
   shared by the refusal and `_LeafHarvest`. No new filing route; `review_never_ran`, the
   CHECKED-resume skip and the §6 "leaf did not run" label work unchanged.
6. **`_FAIL_STARTUP` prose** (`leaves.py:4467-4470`, `:4573-4580`; was
   `f4df6fb:leaves.py:4002`, `:4104-4109`) now names "the harness could not write the sandbox
   policy the leaf must run under, or the leaf's command is not one the harness can
   confine". The status table stays at four labels (`assemble.py` untouched).
7. **Operator denies.** `_operator_read_denies` / `_carry_operator_denies` and their helpers
   `_user_scope_paths`, `_user_scope_read_rules`, `_meets`, `_allow_spellings`
   (`leaves.py:3608-3754`), kept from round 6 as the brief allows, with one addition: a NUL
   in a `denyRead` path or a `Read(...)` rule is dropped too (not only in `allowRead`). Such
   a path names no file, and Node's `child_process` refuses an argument holding a NUL, so
   handing one to the sandbox could break every Bash call.
8. **`other` family** (`families.py:134-141`), kept from round 6: `BUILTIN["other"]` is the
   generic profile under that name, so no "unknown family" note and an instance's own
   `[families.other]` still applies; the template renders no such table.
9. **Docs**: docs 05 new section "The leaf sandbox" covering (i)–(v) and the trust
   boundary; the "Where it holds" table; the "(0) to (2)" paragraph; docs 09 `family` row
   (`f4df6fb:docs/09-configuration-reference.md:155`) and `[families.*]` intro; docs 11
   auth entry (`f4df6fb:docs/11-troubleshooting.md:155-158`) plus two new entries; the
   `[leaves.sandbox]` and family-profile comments and the claude reviewer argv comment in
   `template/pdca.toml.jinja`.

## Choices the brief left open (what I picked, and why)

- **gemini is taken at its word, like codex.** The brief's no-family class is "no family,
  `generic`, `other` or an unknown family"; gemini is a known built-in that is not Claude
  Code, so its argv is never read and a gemini leaf is never confined or warned about, even
  with a `claude` argv (a misconfiguration). Docs 05 says so. Moving gemini into the
  no-family class instead means deleting one word from `_NOT_CLAUDE_FAMILIES`
  (`leaves.py:3769`); I kept to the brief's list, which does not name gemini there.

- **S3 is the literal word `env`**, not `/usr/bin/env`. The brief says "`argv[0]` is
  `env`" for S3 but "or a path whose basename is" for S1/S2. I read the difference as
  deliberate; an allow-list should not widen what it lists. Reversible in one line.
- **Basename exactly `claude`** (no `claude.exe`): the sandbox only exists on Linux/macOS.
- **S2's script must end at a path boundary** (`…/@anthropic-ai/claude-code/cli.js` or that
  exact relative path), and may not open with `-`, so `--require=/x/@anthropic-ai/…/cli.js`
  is not taken as the script.
- **`--allowedTools=V` takes exactly one value.** Claude Code uses commander, whose
  `--opt=value` branch does not keep a variadic option open, so a word after it is a
  positional, which the brief refuses. The space form keeps eating non-option words.
- **`agent` starting with `-` is refused too**, beside `model` / `effort`: it is the third
  leaf key the harness appends as its own argv word (`_role_injection`). One added test row
  would make it a cell; I did not add one, since the Cases list has no such cell. Say so at
  sign-off if you want it dropped.
- **NODE_OPTIONS is read the way Node splits it** (spaces; `"` dropped, `\` escapes inside
  quotes; `_` equals `-` in option names), so `"--require"`, `--re"qui"re` and
  `--env_file` are all caught. Any word starting `-r` (not `--`) is refused. Only the listed
  loaders are refused; `--experimental-config-file` (which can name loaders) is not, because
  the brief puts the rest of the flow environment inside the trust boundary.
- **The ignored-override note** lists every known profile field present in the table, even
  one equal to the built-in value. Simpler, and true either way.
- **Which table is "the leaf's"** follows `families.resolve`: a leaf with NO family gets no
  table at all, `[families.generic]` included. So the brief's row "no family + `[families.
  generic] stream_argv`" has no `--settings` even on the base; it is red there only for the
  seed and flag. I added the row "family `generic` + `[families.generic]` streaming
  `--settings`" (with `stream_format` set, the only way generic streams), where the
  override really reaches the argv on the base, to pin the ignore for the generic profile.

## Ruled out

- **A denylist or shell parser** of any kind: the brief forbids it, and nothing from rounds
  1–6's detection code (`_LAUNCHERS`, `_ShellLine`, `_launch`, `_claude_check_leaf`,
  `_session_moves`, `_NODE_*`) is in this patch.
- **Pinning by passing `cfg=None` to `_invoke`**: drops role injection and the per-run memory
  bound (`_role_injection` returns nothing without a cfg, `leaves.py:138-139`), so a confined
  leaf would lose `--agent`. **Pinning by passing a copy of `cfg` with `families={}`**: works,
  but hands `_invoke` a doctored Config, and for an unknown family name re-prints the
  "unknown family" note per spawn. The explicit `profile=` keyword is 3 lines in `_invoke` and
  1 per site.
- **Refusing a leaf that has any override table** (instead of ignoring it): the planner's
  call, recorded in the brief; it would break instances with a harmless `model_flag`.
- **Checking `leaf.mode` inside the sites**: production reaches the sites only in command
  mode (`run_review`, `f4df6fb:leaves.py:2909-2912`; `run_advisory_leaves`,
  `f4df6fb:leaves.py:4334-4337`). A stub-mode test row drives the dispatchers to pin it.

## Tests (red → green)

Test file: `template/tests/test_driver_slice.py` (appended; copy in this bundle). Every new
leg drives the REAL entry points `_run_review_sandboxed` and `_run_advisory_sandboxed` (and
the dispatchers in front of them) through the real `_invoke`; the one stand-in is the vendor
CLI, `progress.run_with_heartbeat`, which receives the FINAL argv. The site's
`tempfile.TemporaryDirectory` is swapped for one that keeps the sandbox, so "nothing seeded"
is checked on the refused rows too. Only API on the build base is imported; the carry-over
fault uses `mock.patch.object(..., create=True)`.

- `test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned` (`:2306`): three tables,
  both sites. confined (15 rows), refused (38 rows), unchanged (5 rows + stub mode). Each
  refused row also asserts the new `_FAIL_STARTUP` sentence in the placeholder.
- `test_a_check_leaf_that_names_claude_code_but_is_not_confined_is_warned_about` (`:2395`):
  the advisory warning, kept out of the unchanged table so those rows stay green on the base.
- `test_the_dispatchers_reach_the_same_refusal` (`:2381`).
- `test_a_confined_leaf_carries_the_operators_own_read_denies` (`:2411`): `..` allowRead,
  symlink-only allowRead (`~/keys` → `~/.ssh`, operator denies `~`), NUL in allowRead, in
  denyRead and in a Read rule; their `excludedCommands`, `allow` and `Edit` rules not carried.
- `test_the_template_other_family_is_known_and_keeps_its_own_table` (`:2456`). No render-time
  test (`tests/test_render_other_family.py`): the fix renders nothing new — the template
  still emits no `[families.other]` table — so a render test would be green on both sides.
  The existing root suite (render + `copier update` from the previous release) ran green.
- Rewritten, not weakened (each now asserts "seeds the deny policy and none of the grant"
  for claude, and keeps the old codex assertion where it still holds):
  `test_nothing_granted_still_seeds_nothing` → `…_seeds_the_deny_policy_and_none_of_the_grant`
  (`f4df6fb:test_driver_slice.py:1680` → `:1730`);
  `test_a_leaf_with_no_exemption_gets_no_sandbox_it_never_asked_for` →
  `…_gets_the_deny_policy_and_none_of_the_grant` (`f4df6fb:…:1795` → `:1878`); the other
  "no exemption ⇒ no seed / no flag" tests (`…_is_not_forced_to_fail`, `…_is_not_confined`,
  `…_is_not_silently_hardened`, `test_network_only_seed_carries_the_same_deny`, the tail of
  `test_grants_still_merge_beside_the_deny`, the seven "seeds nothing" value-filter tests,
  `test_never_seeds_excluded_commands_or_the_whole_sandbox_block`); the two failed-seed tests
  now assert "not spawned" for claude and keep the fallback leg for codex.
- **Blast radius in other tests, same cause**: claude-family stand-ins whose argv was
  `python -c …` are not an allowed shape and are now refused, which is the point. The #934
  class (`CheckLeafSandboxRefusal._run_site`, `:2826`) and `test_attempt_harvest.py`
  (`_leaf`, `:191`) now install the same script as an executable named `claude` with a
  `#!sys.executable` line and run `[<path>/claude, "-p"]`. The #934 class also gets an empty
  fake home, since every claude seed now walks the home. Their assertions are unchanged.

Evidence, run through the project's documented runner (`cd template && PYTHONPATH=src
python3 -m unittest …`):
- green, patched: `tests.test_driver_slice` 117 OK; with `tests.test_attempt_harvest` 141 OK;
  whole offline suite 2991 OK (2 skipped), 168 s; root suite (`tests/`, instance venv with
  copier: render + generated slice + `copier update` from the previous release) 52 OK, none
  skipped.
- red, production hunks reverted (`git apply -R` of the `template/src` diff, as the C4 gate
  does): `tests.test_driver_slice` 117 run, **132 failures, 0 errors** — all assertion
  failures, the module imports fine. Split: confined 30, refused 76 (every row × 2 sites),
  unchanged 0; plus the warning (4), dispatcher (2), operator-deny (2), `other` (1) and the
  17 rewritten tests. `tests.test_attempt_harvest` stays green on the base (its stand-in only
  changed shape).
- the configured C4 gate itself (`engine/scripts/run-verify.sh` with this bundle and
  worktree): `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`; the worktree is
  back to base + `patch.diff` afterwards (byte-compared). C5 (`run-prod-path.py`): "patch adds
  no new test file". T2's two commands (`lint_docs.py`, `render_site.py --check`): clean.

### Refuting my own test

- **(a) Genuine red?** Yes. Reverted the production diff and re-ran: 132 assertion failures
  (above), each on the assertion that names the gap (no seed, no `--setting-sources`, spawned
  when it must not be, no warning, the `other` note printed). The unchanged rows pass on both
  sides, as the brief requires.
- **(b) Production path?** Yes. The legs call `_run_review_sandboxed` /
  `_run_advisory_sandboxed` / `run_review` / `run_advisory_leaves`; profile resolution, role
  and model flags, the scope flag, the stream flags, the seed write, the refusal and the
  placeholder are all production. Only the vendor CLI is replaced, after the final argv
  exists. `_invoke` is no longer mocked in the new legs.
- **(c) Fixture includes the fault?** Yes. The unwritable seed is a real unwritable
  directory (`.claude` at 0500; as root, a directory at the seed path, since root ignores
  0500), and the test asserts the OS's own `strerror` text. The deny-build fault raises inside
  the real `_deny_credentials` walk (`_entries`); the carry-over fault raises inside the real
  `_carry_operator_denies` call. Each refused argv is the brief's literal argv; each refused
  environment sets the real variable with a canary value that must not leak.

## Warnings for sign-off

- **THIS instance**: `pdca.toml` `[[leaves.advisory]]` `adversary` and `code-review`
  (family claude, `pdca.toml:892-925`) use allowed shapes, so after this lands they are
  ALWAYS seeded with `failIfUnavailable`. On this host `/usr/bin/bwrap` is first on PATH and
  cannot start nested user namespaces, so both come back as `sandbox-empty` placeholders
  (§6 items) unless the flow's PATH has a working bwrap FIRST. Do not put
  `/usr/local/lib/crpdca` itself on PATH: it also holds a `claude` binary. Use a directory
  with only a `bwrap` link to `/usr/local/lib/crpdca/bwrap` (see MANUAL-VERIFICATION.md).
  The codex reviewer is unchanged.
- **Auth in user settings** (`apiKeyHelper`, `env.ANTHROPIC_API_KEY`) now breaks every claude
  Check leaf, not only one with an exemption. Docs 05, 09, 11 and the template say so.
- **Doctor is now behind**: `doctor._seeds_sandbox` (`f4df6fb:doctor.py:203-211`) counts a
  Check reviewer/advisory as needing bwrap/socat only with an exemption. After this patch
  every claude Check leaf needs them. Out of scope here (#917 owns doctor rows).
- **Allowed by the brief's list, not verified offline**: `--permission-mode` takes any value,
  `bypassPermissions` included. Bash stays inside the sandbox either way; whether the seeded
  `Read(...)` denies still bind the Read tool in that mode is not settled by these tests.
  Enterprise managed settings still load beside the seed (docs 05 already says so).

## Live check (BLOCKING)

The by-hand leg is in `MANUAL-VERIFICATION.md` in this bundle: steps 1–4 seed the harness's
ACTUAL file through the patched code with no `[leaves.sandbox]` key, run the real CLI with
the exact flag the harness adds, and include the `/usr/bin/bwrap` negative control. I did not
run it: it needs a model call and the host's working bwrap first on PATH, and the brief gives
it to the human after the gates pass. The line below lifts it into §6 so accept stays
blocked until it is done.

NEEDS-HUMAN external dependency: bwrap-userns (a bwrap first on the flow's PATH that can start nested user namespaces; on the build host a link to /usr/local/lib/crpdca/bwrap) — the brief's BLOCKING live check: re-run #935's live check (h) against the harness's actual seeded file with no [leaves.sandbox] key set (MANUAL-VERIFICATION.md steps 1–4); the offline tests mock the vendor CLI and cannot show the sandbox starting

Proposed doctor row (#917 may own the final form). It must test NESTED user namespaces: on
this host a single-level `bwrap … true` passes for both `/usr/bin/bwrap` and
`/usr/local/lib/crpdca/bwrap`, while the nested form below fails for `/usr/bin/bwrap` ("No
permissions to create a new namespace", rc 1) and passes for the crpdca copy (rc 0). Both
checked by hand on the build host.

```toml
[[doctor.checks]]
id    = "bwrap-userns"
cmd   = "bwrap --ro-bind / / --unshare-user --unshare-pid --dev /dev --proc /proc bwrap --ro-bind / / --unshare-user --unshare-pid --dev /dev --proc /proc true"
hint  = "put a bwrap that may create nested user namespaces first on the flow's PATH, prepending it (Ubuntu 24.04+: an AppArmor profile granting userns to a bwrap copy; the stock /usr/bin/bwrap is denied)"
level = "WARN"
```

## Commit-readiness

The target repo configures no formatter, linter or git hook (no pre-commit config, no
installed hooks; CI runs docs lint + render + DCO). No added line is longer than 100
characters (the files already run to 110 / 121). The publish commit needs a DCO
`Signed-off-by` trailer (`CONTRIBUTING.md`). Docs lint and the site render + link audit
(the T2 gate's commands) pass.
