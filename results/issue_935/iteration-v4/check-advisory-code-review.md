# Advisory code review — #935 seeded sandbox policy denies credential reads and env

Lens: bugs the patch introduces, plus reuse / simplification / efficiency. Grounded on the
patched tree at `$PDCA_TARGET`. Advisory only.

I found no correctness bug that needs a human, and nothing for the builder to iterate on.
The round-3 carry-forward items are handled. The sibling-name collision check now works on
the rule as the CLI matches it (`_reaches` / `_physical_twin`, `template/src/pdca_harness/leaves.py:3222-3245`).
The glob-path gap is now named in docs 05 and in the `_PATH_GLOB` comment (`leaves.py:3143-3156`).
The fail-closed `projects` branch has a test (`template/tests/test_driver_slice.py`, `test_seed_denies_all_of_projects_when_it_cannot_be_listed`).
The gate logs show C4 red→green and the T3 suites green.

Non-blocking notes (no action required):

- `template/src/pdca_harness/leaves.py:3727` and `:3798`: `_deny_credentials` runs inside the
  existing `try … except OSError`. A filesystem error while building the deny therefore takes
  the same fail-closed fallback as a failed write, which is correct. Any other exception type
  escapes and stops the leaf, which is loud, not open. I traced the helpers (`_spellings`,
  `_spellings_along`, `_entries`, `_linked_out`, `pwd.getpwuid`). Each one catches its own
  `OSError` / `RuntimeError` / `KeyError`, so I found no reachable path that escapes. No change
  needed.
- `template/src/pdca_harness/leaves.py:3392-3394` / `:3406` (efficiency / size): every folder
  under each `projects/` becomes its own `Read(...)` rule in each spelling. On this review host
  (986 folders in `~/.claude/projects`, one plain home), `_deny_credentials({})` built
  1,052 `permissions.deny` rules and about 82 KB of JSON in about 11 ms. Building the seed is
  cheap. The brief requires the per-folder rules, so this is not a defect. Nobody has measured
  how Claude Code's Read tool performs when it checks every call against about 1k rules. Leg (h)
  is a chance to watch for that on a heavy-use host.
- `template/src/pdca_harness/leaves.py:3161` / `:3171` (unverified, low likelihood): `_rule_name`
  writes one `?` per Python code point. If the CLI's gitignore matcher runs on JavaScript
  UTF-16 strings without the `u` flag, then `?` matches one code unit. A name read off disk
  that holds a character outside the BMP (an emoji, for example) would then need two `?` to
  match, and that one entry would not be denied to the Read tool. The leaf's commands are not
  affected, because `denyRead` covers each config dir whole. The CLI names `projects` folders
  using only `[A-Za-z0-9-]`, so in practice this could only hit a user-made entry in a config
  dir. I have not checked this against the vendor's matcher, so it is a note, not a finding.
- `template/tests/test_plan_advisory.py:366-370` and the older Check-seed tests that do not use
  `_fake_host`: these now run `_deny_credentials` against the real host, listing its
  `~/.claude` and `projects/`. They assert nothing about that output, so they stay
  deterministic. They do read the CI host incidentally, which the brief's "tests must not read
  the CI host" wording targets for the new tests. Harmless. If you want them fully hermetic,
  point them at the same fake-host fixture.

Reuse / simplification: none to suggest. The patch shares one deny builder (`_deny_credentials`,
`leaves.py:3420`) between both seeds, as the brief asks. The small helpers (`_entries`,
`_read_rule`, `_spellings`) are reused rather than repeated. `_seed_plan_sandbox_settings` keeps
its own `Edit(...)` spelling logic (`leaves.py:3793-3794`), which could call `_spellings`. That
code predates this patch, so it is out of scope here.

<!-- pdca:leaf-complete -->
