# Build notes — issue 935, round 3: every seeded sandbox policy denies credential reads and env

Target: `eduralph/pdca-harness` @ `main`. The worktree sits on
`pdca-integration/main-r940f92e39f76` (a36826c = main 43b112c + #864). The four files this
patch touches are byte-identical on `origin/main` 43b112c and on that base
(`git diff --stat origin/main HEAD -- <the four files>` prints nothing), so `patch.diff`
applies to `main` unchanged and the line numbers below hold on both. Line numbers are
post-patch unless marked "base". `patch.diff` = `git diff` of the worktree (checked with
`cmp` after every experiment; md5 `cf570476…`).

This round starts from round 2's patch (`iteration-v2/patch.diff`, applied unchanged) and
fixes the two implementation findings in the round-2 carry-forward. Round 1's three fixes are
kept. The 10 deferred findings (`deferred-findings.json`) are held for the human and were not
worked on (one observation that bears on one of them is at the end).

## Finding 1: a config dir inside another refused the leaf its own saved outputs

Round 2 denied every existing entry of `~/.claude` whole to the Read tool. With
`CLAUDE_CONFIG_DIR=~/.claude/profiles/work`, `Read(//…/.claude/profiles/**)` covered
`work/projects/<leaf>/<session>/tool-results/…`, the path brief (b) says must stay readable.

**Fix: open up, not skip.** `template/src/pdca_harness/leaves.py`:

- `_read_rules_around(path, written, is_dir, keep)` `:3319-3339`. A path with no config dir
  spelling at or under it is denied whole, as before. A path that IS a config dir gets no rule
  here (its own entry-by-entry and `projects` rules apply). A path that HOLDS one is listed and
  each entry is denied the same way, recursively, so everything in it but the inner config dir
  stays denied. A path that holds one but cannot be listed is denied whole (fail closed: the
  inner dir's saved outputs are refused, nothing leaks).
- `_entry_read_rules` `:3342-3349`: the per-entry loop, shared by the config-dir entries, the
  `projects` folders and the opened-up recursion.
- `_entries` `:3287-3296`: one `scandir` helper (`{}` when absent, `None` when unlistable),
  now used by `_claude_config_entries` `:3299` and `_claude_project_entries` `:3310` too.
- `_claude_projects_read_rules` `:3352` and `_claude_config_read_rules` `:3364` take `keep`
  and a pre-written path.
- In `_deny_credentials`: `keep` `:3409`; the single `deny()` `:3413-3416` routes every Read
  rule through `_read_rules_around`, including linked-out targets (`:3428-3439`), so a
  `profiles` linked out to `/data/profiles` is opened up at its target too.

**Why open up, not skip** (the reviewer offered both). Skipping `profiles` leaves
`~/.claude/profiles/personal/.credentials.json`, another profile's login, readable to the Read
tool, which is a credential leak. Cost of opening up: the three helpers above, about 40 lines
including docstrings, against about 5 lines for a skip; at run time one directory listing per
level, only when a config dir is nested (never on this host).

**The spellings to keep clear: `_spellings_along` `:3192-3211`.** The inner dir must be clear
in every spelling Claude Code checks a Read under, not only the given and the resolved one.
In 2.1.322 `getPathsForPermissionCheck` calls a walk (`Wa` → `Ze`, "resolvedSpellingWalk")
that resolves the path link by link and collects more than one spelling (the requested path,
the final resolved path, a "collapsed landing", and composed spellings at symlink hops). I
could not pin from the minified code whether a half-resolved spelling is among them, so
`_spellings_along` lists the path as given, again after each symlink along it is resolved
(left to right), and fully resolved. Example from the test: with the home a symlink and
`~/.claude/profiles` linked out to `/data/profiles`, the inner dir is also
`<real home>/.claude/profiles/work`; without the walk the seed wrote
`Read(//…/home/.claude/profiles/**)`, which covers that spelling (mutation M2 below). Cost: one
`lstat` per path component, for at most three config dirs. Only the kept set uses the walk;
the deny spellings stay `_spellings` (given + resolved), because every check includes the
resolved path, which the resolved-spelling deny matches.

**Routing credential locations through the same `deny()`.** One deny function for every
location keeps the rule "no Read rule covers a config dir from outside it" in one place. On a
normal host no config dir sits under a credential location, so this lists nothing and the
output is unchanged (1033 rules on this host; round 2 wrote 1025, the difference being new
`projects` folders since then).

**Limits, documented** (`docs/05-check.md:765-771`, docstring `:3319-3331`): an entry created
inside an opened-up directory during the run is not denied to the Read tool (the commands see
none of it: `denyRead` holds every config dir whole); a link inside an opened-up directory is
not followed (the same one-level rule as round 2).

## Finding 2: the `?` rewrite turned ordinary paths into globs

Round 2 wrote every character outside `[A-Za-z0-9._/-]` as `?`, so `/home/jdoe@corp.example`
became `/home/jdoe?corp.example`, which the vendor treats as a glob.

**Fix:** `_PATH_GLOB = [][*?{}\\]` `:3154` for every path (`_rule_path` `:3162`): homes, `$VAR`
paths, both spellings, link targets. Names read off the disk keep the brief's stricter rule,
`_NAME_UNSAFE = [^A-Za-z0-9._-]` `:3159` (`_rule_name` `:3167`), as brief (b) says ("Names read
off disk get each character outside `[A-Za-z0-9._-]` replaced by `?`"); the reviewer allowed
this split. A rule for an entry is `_rule_path(dir) + "/" + _rule_name(name)`, which is why the
helpers now carry the written path beside the raw one (raw for listing and comparing, written
for the rule). `_read_rule` `:3172` takes a written path. Comment `:3142-3153`.

**What the 2.1.322 binary shows** (the evidence for the character set):

- `function hc(e){return e.includes("*")||e.includes("?")||e.includes("[")||e.includes("]")}`
  decides glob vs literal for a Linux sandbox deny entry, after `function I_(e){return
  e.replace(/\/\*\*$/,"")||"/"}` strips a trailing `/**` (both called in `yg`, which `L1` runs
  over `filesystem.denyRead`). The settings schema says Read deny rules are merged into that
  list; I did not find the merge code itself, so whether a merged `Read(//x/.ssh/**)` reaches
  `yg` as `/x/.ssh` is inferred, not traced.
- The Read tool's permission rules are matched with the bundled `ignore` package
  (`d4.default().add(R)` … `O.ignores(D)`), gitignore rules: `* ? [ ]` and `\` are special,
  braces are not.
- The glob branch (`zE`) adds a matched directory only if it is the parent of a matched file
  or a symlink, and skips a link that does not resolve ("`denyRead glob …: … does not resolve,
  skipping`").

**Braces.** `{ }` are literal on both sides unless the path is already a glob, where the
bundled glob matchers expand `{a,b}`. I kept them in the set as the reviewer proposed: the
rewrite never misses a path, and the only cost is that a path holding a brace (or `\`) and no
other glob character goes to the glob branch without needing to. Rejected alternative:
rewrite `{ }` only when the path already holds one of `* ? [ ] \` (2 more lines in `_rule_path`
plus a test for the brace-only case staying literal); not worth it for a brace in a home.

**Correction of a round-2 claim.** Round 2's docs said "A path that does not exist yet is
denied too", and my first draft of the new comment said the literal branch denies a missing
path. The binary says otherwise for BOTH branches: `[Sandbox Linux] Read deny path mounts
nothing this wrap can place (absent, or uninspectable, …)`, and the wrap is built per command.
So the docs bullet now says a missing location is listed, the Read tool refuses it once it
exists, and the sandbox denies it to every command started after it exists
(`docs/05-check.md:658-661`). The real difference between literal and glob is the glob
branch's own rules above, which (h) never exercises on a plain home.

## Behaviour changes sign-off should see

- **`gh` no longer authenticates inside a claude leaf's sandbox where the seed binds** (the
  exemption seed always; the network-only seed when the operator's own settings enable the
  sandbox). Its credential (`~/.config/gh`, `$GH_CONFIG_DIR`, `GH_TOKEN`, `GITHUB_TOKEN`) is
  denied by design, so the #277 opt-in no longer settles the closed-PR half of prior art for
  a claude reviewer; it stays NEEDS-HUMAN until #913. Accepted at #855's sign-off
  (`sources/parent-855-SUMMARY.md` §6) and written into #916's tracker body. Docs:
  `docs/05-check.md` "`gh` does not authenticate…" paragraph. Codex leaves are unaffected.
- The network-only seed carries `permissions.deny` `Read(...)` rules; the project scope still
  loads without `--setting-sources project`, so they bind the Read tool even where the sandbox
  is off. Unchanged from rounds 1-2.
- A link inside a denied directory denies its target too (round 2, unchanged).
- New: with a config dir inside another, the outer dir's entry that holds it is denied entry
  by entry instead of whole.
- New: paths with a space, `@`, `+`, `~` or `,` are written as they are.

## Claude Code version the shape was checked against

**2.1.322** (`~/.local/share/claude/versions/2.1.322`, the `claude` on PATH; `claude
--version` → `2.1.322 (Claude Code)`). Settings shape, unchanged from rounds 1-2:
`denyRead:C(o()).optional().describe("Additional paths to deny reading within the sandbox.
Merged with paths from Read(...) deny permission rules.")` under `sandbox.filesystem`, and
`envVars` `{name, mode: "deny" | "mask"}` under `sandbox.credentials`. This round's strings
are quoted under each finding above. Only leg (h) can show the CLI enforces any of it.

## Tests

`template/tests/test_driver_slice.py`, class `AdvisoryReviewResilience`:

- New: `test_seed_writes_an_ordinary_character_in_a_path_as_it_is` `:904` (finding 2:
  `HOME=…/jdoe@corp.example`, `GH_CONFIG_DIR=…/john smith/gh+1~,x`; each location is in
  `denyRead` and the Read rules exactly as it is, and nothing under those paths has a `?`).
- New: `test_seed_leaves_a_config_dir_inside_another_to_its_own_rules` `:983` (finding 1),
  three layouts on one fake host: `profiles` a plain dir; `profiles` moved to `…/data` and
  linked back; an inner dir inside a `projects` folder. For each, no Read rule covers the
  leaf's future output (`_LEAF_OUTPUT` `:968`) in any spelling (given, half-resolved,
  resolved), the sibling profile, the file beside it and the inner dir's own login and
  transcripts are still denied, and the outer dir is never denied whole. Fixture
  `_profiles` `:970`.
- New: `test_seed_denies_a_dir_holding_a_config_dir_whole_when_it_cannot_be_listed` `:1049`
  (the new fail-closed branch; `profiles` at mode 0311; skipped as root, which lists it
  anyway).
- New helper `_rule_covers` `:724`: whether a Read rule could match a path, read
  generously (`*` and `?` cross `/`, and a rule covers everything under what it names), so
  "no rule covers the leaf's output" holds under any stricter matcher, the vendor's included.
- Changed: `_as_written` `:716` is now the narrow rule (`[][*?{}\\]` → `?`); names read off
  the disk are spelled out in the tests that read one (`we?ir?d?name`). Same in
  `template/tests/test_plan_advisory.py:36`.
- Changed: `test_seed_writes_a_pattern_character_in_a_path_as_a_wildcard` `:865`: comment, and
  the "no pattern of its own" check is now "no `[ ] { } \` anywhere, no `*` in `denyRead`, `*`
  in a Read rule only in `/**` and the history patterns".
- From rounds 1-2, unchanged: `_fake_host` `:686` (env cleared with `mock.patch.dict(…,
  clear=True)`, `HOME` a symlink to a temp home, `pwd.getpwuid` patched, `CLAUDE_CONFIG_DIR` a
  temp dir with a `projects/` folder), and every other `test_seed_*`, the (j) and (f) tests,
  `test_sandbox_seeds_project_sandbox_settings` `:579`, and the plan-seed tests.

## Red → green (the project's runner)

All runs through the instance's own scripts (`engine/scripts/run-verify.sh`, `run-suite.sh`,
`run-docs-check.sh`) with `PDCA_BUNDLE` / `PDCA_WORKTREE` set and a `timeout`, or, for the
partial runs, the exact command `run-verify.sh` uses (`cd template && PYTHONPATH=src
.venv/bin/python3 -m unittest tests.<module>`). Logs are in this bundle.

- **C4 gate on the final patch** (`build-c4-local-run.log`): green leg `test_driver_slice`
  Ran 97, OK; `test_plan_advisory` Ran 34, OK. Red leg (production hunks reverted): Ran 97,
  FAILED (failures=112, subTests count separately); Ran 34, FAILED (failures=1). No import
  failure. `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- **This round's tests against round 2's production code** (`build-c4-round2-code-run.log`):
  round 2's `leaves.py` swapped in, these tests kept. Ran 97, FAILED (failures=13), all in the
  two new red tests. First messages: `Lists differ:
  ['Read(//tmp/…/host/home-link/.claude/profiles/**)'] != []` (the leaf's own output covered —
  the reviewer's repro) and `'/tmp/…/host/odd/jdoe@corp.example/.ssh' not found in
  ['/tmp/…/host/odd/jdoe?corp.example/.claude.json', …]` (the `@` written as `?`). The plan
  module passes there (34 OK), as expected: nothing in it pins round 3's behaviour beyond the
  helper. Production code restored and checked byte-identical to `patch.diff`.
- **Mutation checks** (`build-c4-mutation-run.log`), each restored and re-checked with `cmp`:
  - M1, the new fail-closed branch made to fail open (`return []`): the unlistable test fails
    (`'Read(//…/home-link/.claude/profiles/**)' not found`).
  - M2, kept spellings without the walk (`_spellings` for `_spellings_along`): the nested test
    fails on the half-resolved spelling (`['Read(//…/host/home/.claude/profiles/**)'] != []`).
  - M3, names read off disk written with the path rule instead of the brief's: the config-dir
    test fails (`we?ir?d name` vs `we?ir?d?name`).
- **Full suites** (`build-suite-run.log`): root suite Ran 52, OK; driver suite Ran 2970, OK
  (skipped=2). `PDCA-EVIDENCE: root suite OK, driver suite OK`.
- **Docs** (`build-docs-check-run.log`): `lint_docs: OK`; `render_site: link audit OK`
  (70 pages).
- **Order of runs.** After the suite and docs runs I changed one comment line in
  `test_driver_slice.py` (`:996`, "As given, and through the real home…") and nothing else.
  `patch.diff` was regenerated and the C4 gate re-run on the final bytes: same result (97 +
  34 OK green; 112 + 1 failures red; `C4 PASS`), in `build-c4-local-run.log`.

## Refuting my own test

- **(a) Genuine red?** Yes. The C4 gate reverted the production hunks and both modules went
  red with assertion failures (112 + 1), no import error. The two new red tests also fail
  against round 2's production code with the exact shapes the reviewers reported (13
  failures, quoted above). The fail-closed test is a guard for a new branch; M1 shows it goes
  red when that branch fails open.
- **(b) Production path?** Yes. The tests drive `leaves._run_review_sandboxed` (and
  `leaves.run_plan_advisory` in the plan module); only the subprocess spawn (`leaves._invoke`
  / `leaves._invoke_leaf_resilient`) is replaced, by a capture that reads the
  `.claude/settings.json` the production seed wrote into the leaf's real temp cwd. No builder
  helper is called directly; expected values are written out from the brief. `_rule_covers`
  is a test-side reading of the rules the production code wrote, not a stand-in for it.
- **(c) Fixture includes the fault?** Yes. The fixture has the exact layout the adversary
  reproduced (`CLAUDE_CONFIG_DIR` under the fake home's `.claude/profiles`), plus the same
  inner dir behind a linked-out `profiles` and inside a `projects` folder, a sibling profile
  with a login, an unlistable `profiles`, and homes and `$VAR` paths with `@`, a space, `+`,
  `~`, `,`, `[1]`, `{x}` and `*`. What no offline fixture can include is the CLI enforcing the
  file; that is leg (h).

## Leg (h) — BLOCKING, not run by me

Not run: it spends a live credentialed `claude -p` session against the operator's real home,
and the brief makes it the human's check. `MANUAL-VERIFICATION.md` in this bundle carries
round 2's procedure and boxes forward, with round 3 additions: the `GH_CONFIG_DIR` canary now
sits in a directory named `gh cfg@corp` (the seed must write it as it is, and box 5 then shows
the vendor denies it as a plain path), a Read-tool box `f` for it, and an optional step 5 for
a host that runs a profile layout (`CLAUDE_CONFIG_DIR` inside `~/.claude`): the outer entry is
not denied whole and the leaf opens its own saved output. Step 5 is optional because running
it on a host without that layout would mean creating one inside the operator's real
`~/.claude` (or a new config dir needing its own login); the offline nested test covers the
rules, and box d covers the CLI letting the leaf read an output no rule covers. I checked the
step-3 seeding snippet's API calls still work (`Config(...)`, `cfg.profile`,
`_sandbox_argv(..., seeded=True)` → `['--setting-sources', 'project']`) without writing a seed.
This host meets the prerequisite with only `/usr/local/lib/crpdca/bwrap` first on PATH; do not
put `/usr/local/lib/crpdca` itself first (it also holds an older `claude`, 2.1.316).

## Seed size on this host

Counts only, built in memory, nothing written: 28 `denyRead` paths, 33 `envVars` entries,
1033 `permissions.deny` rules, 88 KB as written, built in 1.9 ms; 0 entries written with `?`.
`CLAUDE_CONFIG_DIR` is not set here, so nothing is opened up.

## Commit-readiness

No formatter, linter or commit hook is configured in the target: no `.pre-commit-config.yaml`,
no ruff/black/flake8/pylint config or CI step, no active git hooks, no `core.hooksPath`. CI
runs DCO, docs-check (= the T2 run above, clean), render-check, require-linked-issue and
docs-immutability (which guards only `docs/design/adr`, proposals and specs, not
`docs/05-check.md`). Longest added Python line: 98 characters (the files keep to 99);
`git diff --check` is clean.

## Housekeeping

Written only inside the worktree and this bundle. During the M2 experiment I copied
`leaves.py` to the worktree root as a backup; I moved it out of the worktree into this bundle
as `build-scratch-leaves-before-mutation.py.bak` (not part of the patch; it can go). Logs from
this round: `build-c4-local-run.log` (overwritten), `build-c4-round2-code-run.log` (new),
`build-c4-mutation-run.log` (overwritten), `build-suite-run.log` (overwritten),
`build-docs-check-run.log` (new). `build-c4-round1-code-run.log` is round 2's and is
superseded. The worktree was left at base + `patch.diff`.

## A note for the deferred `/proc` finding (not acted on)

One deferred finding says `Read(//proc/**)` is merged into the sandbox's `denyRead`, against
the docs' "sandboxed commands are not [denied `/proc`]". This round's reading of the binary
bears on it only a little: `L1`/`yg` build the Linux deny list from `filesystem.denyRead`
and the credential paths, with `I_` stripping a trailing `/**`; the schema says Read deny
rules are merged into `denyRead`, but I did not find that merge or any `/proc` exclusion. I
changed nothing about it; it stays with the human as deferred.
