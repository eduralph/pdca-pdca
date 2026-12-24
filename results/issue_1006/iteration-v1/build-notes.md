# Build notes — issue 1006 / operator-allow-read-checked-against-read-denies

Target: eduralph/pdca-harness @ main `3047b92`. Line numbers are on the patched tree unless
marked "base".

## The change

- `template/src/pdca_harness/leaf_confine.py:843-863` (new) `_read_rule_paths(rules)`: maps each
  `Read(...)` rule to the path it stands for, in rule form (`?` kept, so `_reaches` still
  matches it as a one-character wildcard, `:365`). The path is the rule's path up to its first
  component that holds a glob character other than `?`. So `Read(//abs/**)` and `Read(//abs)`
  are both `/abs`, and `Read(//abs/projects/*/*.jsonl)` is `/abs/projects`. `Edit(...)`,
  `Bash(...)` and other non-Read rules are skipped. A Read rule that is not absolute (`//`)
  stands for `/`, which `_meets` matches with every path. That is the brief's fail-closed rule
  ("cannot tell → not carried"), and the drop is named on stderr by the existing "NOT carried"
  line. The harness itself never writes such a rule, so today this changes nothing.
- `template/src/pdca_harness/leaf_confine.py:874-876` `_carry_operator_denies` now passes
  `_operator_denies` the harness's `denyRead` **plus** `_read_rule_paths(policy["permissions"]["deny"])`
  (base `:847` passed `filesystem["denyRead"]` alone). At this point `permissions.deny` holds
  only what the harness wrote: `_deny_credentials` (`:671` `_PROC_READ_DENY`, the config-dir
  rules, the credential rules), plus the plan seed's `Edit` rules, which are skipped. The
  operator's own rules are appended only after the comparison (`:884`), which keeps them out of
  scope as the brief requires.
- `:768-769`: the `_operator_denies` docstring says what `harness` now holds. The
  `_carry_operator_denies` docstring (`:867-871`) states the invariant.
- `docs/05-check.md:1103-1107`: the seed contract sentence now says "by its sandbox `denyRead`
  or by its own `Read(...)` rules" and adds `/proc/self` as an example.

The comparison itself, `_meets` (`:733`: at, under or above), the spellings
(`_allow_spellings`) and `_resolves` are unchanged. The only change is what the allow is
compared against, so the existing `..` and symlink handling applies to the new rules for free:
`/srv/ro/../../proc/1` and `~/p/self` with `~/p → /proc` are both caught.

## Why this shape, and what I ruled out

- **Adding `/proc` to `denyRead`.** Out of scope per the brief (the comment at `:227-232` leaves
  it open on purpose). It would also fix only (a) and fail (b).
- **Special-casing `_PROC_READ_DENY`.** One line, but cell (b) exists to fail exactly that.
- **Wildcard handling.** I cut at the first non-`?` glob character, not only at `*`. That is a
  superset of the brief's "first component that holds a `*`": a shorter prefix can only drop
  more, never carry more, so it is the fail-closed reading. The harness writes no `[ ] { } \`
  in its rules (`_rule_path` turns them into `?`), so in practice this is the same as cutting at `*`.
  By (d), every such cut lands under a harness `denyRead` entry, so it drops nothing new.
- The claude builder's seed goes through the same function (`leaves.py:4422`), so it gets the
  stricter carry as the brief accepts. Its existing tests stay green (full suite below).

## Test — `template/tests/test_operator_allow_read_carry.py` (new)

The fixture copies the shape of `test_driver_slice.py:2446-2509` (its `_fake_host` / `_spawn`,
cut down to what is needed): the environment is cleared, `HOME` is a link to the real fake home,
`CLAUDE_CONFIG_DIR` is a second config dir, `pwd.getpwuid` is patched, and only the vendor CLI
(`leaves.progress.run_with_heartbeat`) and the sandbox temp dir are stood in. Each cell drives
`leaves._run_review_sandboxed` AND `leaves._run_advisory_sandboxed` and asserts on the seed
JSON written into the leaf's sandbox.

- (a) `/proc`, `/proc/self`, `/srv/ro/../../proc/1` under `denyRead: ["/proc"]`; `~/p/self`
  (`~/p` → `/proc`) under `denyRead: ["~"]`. Each is tested alone (settings rewritten per allow).
  Each asserts that no `allowRead` is carried and that its `repr` appears on the "NOT carried"
  line. Skipped off Linux.
- (b) `leaf_confine._deny_credentials` is wrapped: the real one runs, then one rule is appended.
  The wrapper asserts the rule is not `_PROC_READ_DENY` and that `/srv`, `/srv/harness-only` are
  not in `denyRead`. Cells: `Read(//srv/harness-only/**)` with allows `/srv/harness-only` and
  `/srv/harness-only/x`; `Read(//srv/harness-only)` with allow `/srv`. Operator
  `denyRead: ["/srv"]`.
- (c) `/srv/ro/pub` under `/srv/ro` is carried, in a seed that is asserted to hold wildcard Read
  rules.
- (d) In that seed, every `Read(...)` rule with a `*` before its closing `/**` has its
  pre-wildcard head at or under a harness `denyRead` entry (the operator's `/srv/ro` excluded).
  This uses an independent plain-prefix check, not the production helper.

### Red → green (project runner `engine/scripts/run-verify.sh`, `PDCA_BUNDLE` = my output dir)

```
== C4 green leg: … Ran 5 tests … OK
== C4 red leg:   … Ran 5 tests … FAILED (failures=14)
PDCA-EVIDENCE: C4 PASS — red without the fix, green with it
```

The 14 red subtests are every (a) and (b) cell × both sites: 3 `/proc` allows, `~/p/self`,
2 (b) under-allows, 1 (b) above-allow → 7 × 2. (c) and (d) pass on both trees, as the brief
says they should.

### Refuting my own test

- **(a) Genuine red? — yes.** I reverted the production hunk (`git apply -R` of the
  `leaf_confine.py` diff) and re-ran: 14 failures, one for each (a)/(b) cell at each site.
  The C4 gate did the same revert independently and got the same 14. Each cell is its own
  subTest with its own settings file, so each is red on its own.
- **(b) Production path? — yes.** The test calls the real `_run_review_sandboxed` /
  `_run_advisory_sandboxed` → `_seed_sandbox_settings` → real `_deny_credentials` →
  `_carry_operator_denies` → `_operator_denies`, and reads the seed file it wrote. Only the
  vendor CLI subprocess and the temp-dir factory are stood in. In (b), the real
  `_deny_credentials` runs in full and one rule is appended, as the brief specifies.
- **(c) Fixture includes the fault? — yes.** The operator `settings.json` really holds the
  offending `allowRead` inside the operator's own `denyRead`. That is required, because an allow
  outside it is dropped for a different reason; this is why the red is a real carry and not an
  unrelated drop. `~/p` is a real symlink to the host's `/proc`, and `/proc/self` resolves on
  the runner, so `_resolves` passes and only the new comparison can drop it. (c) proves the
  fixture does not drop everything.

## Other suites

- Full `template/tests` (from `template/`, `PYTHONPATH=src`, 4188 tests): everything green,
  including `test_driver_slice.py:2446`
  `test_a_confined_leaf_carries_the_operators_own_read_denies` (unchanged) and the
  `test_leaf_confine_boundary.py` seam tests. There are two exceptions, and both fail identically
  on the unpatched base in this sandbox, so they are environmental and unrelated:
  `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`
  (the sandbox denies AF_UNIX `socket()`) and
  `test_leaf_sandbox_install…test_real_installed_copy_nests` (the host's installed bwrap copy).
- No root `tests/` suite references `leaf_confine` or `docs/05-check.md`.
- `docs/publishing/tools/lint_docs.py`: OK.
- Commit hooks (`.pre-commit-config.yaml`): gitleaks plus the machine-local-file filter. No
  formatter is configured. The patch adds no secrets or forbidden files, and the new lines are
  ≤ 99 columns. No `template/` mirror of `docs/05-check.md` exists, and no config key was added.

## Out of scope / for the human

- Backport to `release/0.60` (`leaves.py:8748` there): a separate decision, per the brief.
- The builder's post-carry denies (`leaves.py:4426-4427`) are still not compared, as the
  brief states.
