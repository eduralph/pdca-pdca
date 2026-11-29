# Build notes — issue 935, round 4: every seeded sandbox policy denies credential reads and env

Target: `eduralph/pdca-harness` @ `main`. The worktree sits on
`pdca-integration/main-r940f92e39f76` (a36826c = main 43b112c + #864). The four files this
patch touches are byte-identical on `origin/main` and on that base (`git diff --stat
origin/main HEAD -- <the four files>` prints nothing), so `patch.diff` applies to `main`
unchanged and the line numbers below hold on both. Line numbers are post-patch unless marked
"base". `patch.diff` = `git diff` of the worktree (md5 `4235f060…`, checked with `cmp` after
every gate run and every experiment).

This round starts from round 3's patch (`iteration-v3/patch.diff`, applied unchanged) and
fixes the two findings in the round-3 carry-forward. Rounds 1–3's fixes are kept. Size of
this round's change against round 3: `leaves.py` +87 −38, `test_driver_slice.py` +106 −8,
`docs/05-check.md` +28 −7, `test_plan_advisory.py` unchanged. The deferred findings
(`deferred-findings.json`) are held for the human and were not worked on.

## Finding 1 (C5): a rule written for a sibling profile refused the leaf its own outputs

**The defect.** Round 3's `_read_rules_around` decided "does this rule cover a config dir?"
by comparing raw paths (`_at_or_under`). Claude Code does not compare raw paths: it matches
the rule as a pattern. With an active `CLAUDE_CONFIG_DIR=~/.claude/profiles/prod-us` and a
sibling `prod@us`, the sibling's name is written `prod?us` (brief (b): names read off disk
get `?` for each character outside `[A-Za-z0-9._-]`), so `Read(//…/profiles/prod?us/**)`
matched `prod-us` and refused the leaf its saved outputs. Reproduced on round 3's code by the
new test (below): `Lists differ: ['Read(//…/home-link/.claude/profiles/prod?us/**)'] != []`.

**Two more ways the same check was wrong** (read from the 2.1.322 binary,
`~/.local/share/claude/versions/2.1.322`; the same comparison, so fixed in the same place):

- **Case.** The Read rules are matched by the bundled `ignore` package, created with no
  options: `Re=ln.default().add(Array.from(we.keys(),(oe)=>kr(oe,I)))`, and its constructor
  defaults to case-insensitive: `constructor({ignorecase:e=!0,ignoreCase:n=e,…}={})`. The
  binary has no `ignorecase:!1` anywhere. So a sibling `PROD-US` matched `prod-us` too.
  Reproduced on round 3's code: `['Read(//…/profiles/PROD-US/**)'] != []`.
- **The "physical twin".** Each rule is applied a second time with the part before its first
  wildcard resolved through symlinks: `function Qc(e,n){…let r=n.slice(1).split("/"),s=0;
  while(s<r.length&&r[s]!==""&&!bh.test(r[s]))s++;if(s===0)return null;let
  h=Me(e,...r.slice(0,s).map(Iqn)),y=wd(h);…S=Fn(_Ee(y,{escapeGlobs:!0})+(w.length>0?
  "/"+w.join("/"):""))…return S}`, with `wd` logging "Could not resolve the physical twin of
  ${e}", and the twins added to the matcher beside the rule (`for(let St of He){…
  patternMap.set(St,te)}`). This settles round 3's adversary note ("depends on vendor
  behaviour I could not confirm"): with `$HOME` a link and `CLAUDE_CONFIG_DIR` given by its
  real path, round 3 wrote `Read(//<link>/.claude/profiles/**)`, whose twin
  `/<real>/.claude/profiles/**` covers the active dir. Reproduced on round 3's code: the
  leaf's output in both spellings is covered, `['Read(//…/home-link/.claude/profiles/**)']
  != []`. That note was not among the deferred findings.

**The fix**, all in `template/src/pdca_harness/leaves.py`:

- `_reaches(written, path)` `:3222-3231`: does a rule for `written` name `path` or a
  directory above it, matched the way the Read tool matches: `?` is any one character but
  `/`, case is ignored (`casefold`). `?` is the only wildcard `_rule_path` / `_rule_name`
  write, so a component-by-component compare is exact.
- `_physical_twin(path, written)` `:3234-3245`: the twin as `Qc` builds it (cut at the first
  component holding `?`, `os.path.realpath` on the part before it, the rest as written).
  `realpath` in its default mode does not raise (`OSError` is swallowed), so it cannot break
  the seed.
- `_Kept` `:3347-3352`: two lists instead of round 3's one `keep`: `configs` (every
  spelling of every config dir, as before: such a path gets no rule, its own rules apply)
  and `projects` (every spelling of each config dir's `projects`, via `_spellings_along`).
- `_read_rules_around` `:3355-3385`: a path is denied whole unless its rule or its twin
  reaches one of `kept.projects` (`:3376-3379`); a config dir gets no rule (`:3380-3381`);
  anything else that reaches is opened up entry by entry (`:3385`); and one that cannot be
  opened up — unlistable, a file, or missing — is denied whole (`:3382-3384`).
- `_entry_read_rules` `:3388`, `_claude_projects_read_rules` `:3397`,
  `_claude_config_read_rules` `:3409`: `keep` → `kept`, no other change.
- `_deny_credentials` builds `kept` at `:3453-3458`; docstring `:3436-3439`; the
  `_CLAUDE_CONFIG_ENTRIES` comment `:3129-3133`.

**Why protect `projects`, not the config dir.** If the check only asked "does the rule reach
the config dir", the sibling `prod@us` would be opened up, but its own `projects` entry
(`prod?us/projects`, one level deeper than `prod-us`) would then be denied whole and cover
`prod-us/projects/**` again. Mutation M5 below shows it: testing against the config dirs
instead of their `projects` fails 4 subtests. What the leaf needs is only
`<config>/projects/<its new folder>/…`; a sibling rule that also matches `prod-us/.credentials.json`
or `prod-us/settings.json` is harmless, because the active dir's own rules deny those anyway.

**Why "missing → denied whole".** With the pattern check, a credential location that does not
exist can now count as reaching a config dir. Round 3 opened up such a path and, finding no
entries, wrote no Read rule at all. That breaks brief (b) ("a path that does not exist is
still listed"). Denying it whole fails closed. Realistic only with odd layouts (a
`$GH_CONFIG_DIR` holding `$CLAUDE_CONFIG_DIR`); the test uses exactly that, and it is red on
round 3's code.

**Alternatives ruled out:**

- *Skip the colliding sibling* (no rule at all): leaves `prod@us/.credentials.json`, another
  profile's login, open to the Read tool. The reviewer asked to keep sibling denies.
- *Escape instead of `?`* (`prod\@us`): brief (b) prescribes `?` for names read off disk, and
  escaping fixes neither the case nor the twin collision.
- *Predict the leaf's own folder name* from its temp cwd and keep only that clear: depends on
  the CLI's private naming (non-alphanumerics to `-`, long paths shortened with a hash), and
  the brief's design keeps "a folder made after the seed" readable, not a predicted name.
- *Compare both spellings of the path (`_spellings`) instead of the exact twin:* differs from
  the vendor when the component holding `?` is itself a link. The exact twin is 12 lines.

**Cost.** One `os.path.realpath` per path checked. Seed build on this host: 9.7 ms, against
1.9 ms in round 3. The output on this host is byte-identical to round 3's (same sha256 prefix
`5ed6b3212496c62a`, 1050 rules), because no config dir here sits inside another.

## Finding 2: docs promised "denied when it exists" also for paths written as patterns

**Fix.** `docs/05-check.md`:

- `:658-662`: the "does not exist yet is listed too … denies it to every command started
  after that" sentence now says a path written as a pattern has a gap there.
- `:800-810`: a new known-gap paragraph next to the `.gitconfig` / Maven / Gradle / Composer /
  Vault / HF gaps: a home or variable path holding `* ? [ ] { } \` is written as a pattern;
  the sandbox denies a pattern only as far as it matches when each command starts, hides a
  matched directory whole only when a file sits directly in it, otherwise denies the files
  it finds one by one, and skips a link that does not resolve. So a credential file that
  appears while a command runs is not denied to that command. The Read tool is not affected.
- `leaves.py:3152-3155`: the `_PATH_GLOB` comment names the gap and points to docs 05.

**Evidence for the wording** (2.1.322 binary). The glob branch, `function*zE(e,n,r,s={})`:
`S=new Set([...h.matches,...h.unlisted]);if(h.directoryMatches.length>0){let j=new
Set(h.matches.map((z)=>pI(y(z))));for(let z of h.directoryMatches)if(j.has(y(z))||
h.symlinks.has(z))S.add(z)}` (a matched directory is added only when it is the parent of a
matched file, or a link), and `` `[Sandbox Linux] denyRead glob "${e}": ${j} does not
resolve, skipping` ``. The literal branch: `` `[Sandbox Linux] Read deny path mounts nothing
this wrap can place (absent, or uninspectable, …)` ``, so a plain path missing when a command
starts is not denied to that command either; the existing "every command started after
that" wording is right for plain paths, and I kept it.

**Not done: narrowing the rewrite so `{ } \` stay literal.** Round 3's adversary noted that
only `* ? [ ]` send a `denyRead` entry to the glob branch (`hc`). Keeping braces raw when the
path has no other glob character would keep such a path out of the gap. Cost: `_PATH_GLOB`
and `_rule_path` (about 3 lines), both `_as_written` test helpers (2 lines each), the
pattern-character test's `gh{x}` case (about 4 lines), and two docs/comment character lists:
about 15 lines in 5 places. `\` would still need `?` (it escapes in the Read tool's gitignore
rules, and Read rules are merged into the sandbox's list). The carry-forward asked for the
docs gap; a brace in a home or variable path is a case I have never seen; and each change to
this character set so far has drawn a new finding. The docs name all seven characters.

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
  is off. Unchanged from rounds 1–3.
- A link inside a denied directory denies its target too (round 2); a config dir inside
  another is left to its own rules, the outer entry denied entry by entry (round 3); paths
  with a space, `@`, `+`, `~` or `,` are written as they are (round 3).
- New: any entry whose rule, as Claude Code matches it, would reach an active config dir's
  `projects` (a sibling profile differing only in case or in a character outside
  `[A-Za-z0-9._-]`; the outer dir reached through a symlinked `$HOME`) is denied entry by
  entry instead of whole. An entry made in it during the run is not denied to the Read tool
  (the leaf's commands see none of it).
- New: a path that would reach one but cannot be opened up (a file, unlistable, or missing)
  is denied whole. For a missing one, round 3 wrote no Read rule at all.

## Claude Code version the shape was checked against

**2.1.322** (`claude --version` → `2.1.322 (Claude Code)`). Settings shape, unchanged from
rounds 1–3: `denyRead:C(o()).optional().describe("Additional paths to deny reading within the
sandbox. Merged with paths from Read(...) deny permission rules.")` under
`sandbox.filesystem`, and `envVars` `{name, mode: "deny" | "mask"}` under
`sandbox.credentials`. This round's binary quotes are under each finding. Only leg (h) can
show the CLI enforces any of it.

## Tests

`template/tests/test_driver_slice.py`, class `AdvisoryReviewResilience`:

- New `test_seed_keeps_the_active_profile_clear_of_a_rule_written_for_a_sibling` `:1080`
  (finding 1, the reviewer's fixture): active `profiles/prod-us`, sibling `prod@us`, then
  `PROD-US`. No rule (or its twin) covers the leaf's output in either spelling; the sibling is
  never denied whole; its login and its session folder are denied, written `prod?us` /
  `PROD-US`, in both home spellings. The `PROD-US` leg skips itself on a case-blind
  filesystem, where it would be the same directory.
- New `test_seed_keeps_a_config_dir_clear_of_a_rule_applied_through_a_link` `:1114`
  (the twin): `$HOME` a link, `CLAUDE_CONFIG_DIR` the real path of `profiles/work`.
- New `test_seed_denies_whole_what_reaches_a_config_dir_but_cannot_be_opened_up` `:1139`:
  a file `prod@us` beside the active `prod-us` (a guard: green on round 3 too) and a missing
  `$GH_CONFIG_DIR` holding a missing `$CLAUDE_CONFIG_DIR` (red on round 3). The file leg needs
  no `chmod`, so `_read_rules_around`'s fail-closed branch is now tested under root as well
  (the round-3 code review noted the chmod-based test skips there).
- Changed `_rule_covers` `:724-738`: also case-blind, and also checks the rule's physical
  twin (computed test-side with `os.path.realpath`), so "no rule covers the leaf's output"
  holds under the vendor's matching. New `_covering` `:740`. The round-3 nested test uses it
  (`:1015`) and still passes on round 3's code with the stricter helper.
- Unchanged from rounds 1–3: `_fake_host` (env cleared with `mock.patch.dict(…,
  clear=True)`, `HOME` a symlink to a temp home, `pwd.getpwuid` patched, `CLAUDE_CONFIG_DIR` a
  temp dir with a `projects/` folder), every other `test_seed_*`, the (j) and (f) tests,
  `test_sandbox_seeds_project_sandbox_settings`, and `template/tests/test_plan_advisory.py`.

## Red → green (the project's runner)

All runs through the instance's own scripts (`engine/scripts/run-verify.sh`, `run-suite.sh`,
`run-docs-check.sh`, with `PDCA_BUNDLE` / `PDCA_WORKTREE` set and a `timeout`), or, for the
partial runs, the exact command `run-verify.sh` uses (`cd template && PYTHONPATH=src
.venv/bin/python3 -m unittest tests.<module>`) under `timeout`. Logs are in this bundle.

- **C4 gate on the final patch** (`build-c4-local-run.log`): green leg `test_driver_slice`
  Ran 100, OK; `test_plan_advisory` Ran 34, OK. Red leg (production hunks reverted): Ran 100,
  FAILED (failures=119; subtests count separately); Ran 34, FAILED (failures=1). No import
  failure. `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- **This round's tests against round 3's production code** (`build-c4-round3-code-run.log`;
  round 3's `leaves.py`, md5 `51a1bdce…`, with this round's tests): Ran 100, FAILED
  (failures=6), all in the new tests: the sibling test (`prod@us`, `PROD-US`), the twin test
  (3 subtests), and the missing leg. Every older test passes there. Then `leaves.py` was
  restored from `patch.diff` (md5 `a0185614…`).
- **Mutation checks** (`build-c4-mutation-run.log`), each applied to this round's `leaves.py`,
  `test_seed_*` run, then restored from `patch.diff` and md5-checked:
  M1 case told apart → the `PROD-US` leg fails; M2 no twin → the twin test fails (3);
  M3 `?` not a wildcard → the `prod@us` leg fails; M4 missing path opened up → the missing
  leg fails; M5 reach tested against the config dirs instead of their `projects` → 4 fail.
- **Full suites** (`build-suite-run.log`): root suite Ran 52, OK; driver suite Ran 2973, OK
  (skipped=2). `PDCA-EVIDENCE: root suite OK, driver suite OK`.
- **Docs** (`build-docs-check-run.log`): `lint_docs: OK`; `render_site: link audit OK`
  (70 pages).

## Refuting my own test

- **(a) Genuine red?** Yes. The C4 gate reverted the production hunks and both modules went
  red with assertion failures (119 + 1), no import error. Against round 3's production code
  the new tests fail with the exact rule shapes the reviewer reported (`prod?us/**`) plus the
  case and twin shapes (6 failures, quoted above). Each new piece of the fix is pinned by a
  mutation that turns a named test red (M1–M5).
- **(b) Production path?** Yes. The tests drive `leaves._run_review_sandboxed`; only the
  subprocess spawn (`leaves._invoke`) is replaced, by a capture that reads the
  `.claude/settings.json` the production seed wrote into the leaf's real temp cwd. No
  production helper is called by the tests. `_rule_covers` is a test-side model of how the
  vendor reads a rule (pattern, case, twin), written independently of `_reaches` /
  `_physical_twin`; it reads what the production code wrote, it does not stand in for it.
- **(c) Fixture includes the fault?** Yes. The fixture has the reviewer's exact layout
  (`profiles/prod-us` active, `profiles/prod@us` beside it), the case variant, the
  symlinked home with a real-path `CLAUDE_CONFIG_DIR` (the twin case), a colliding file and
  a missing location. What no offline fixture can include is the CLI itself matching the
  rules; that is leg (h), and probe g there checks the case-insensitive matching live.

## Leg (h) — BLOCKING, not run by me

Not run: it spends a live credentialed `claude -p` session against the operator's real home,
and the brief makes it the human's check. `MANUAL-VERIFICATION.md` in this bundle carries
round 3's procedure and boxes forward, with round 4 changes: the step-3 exemption is now a
command name no probe can match (`pdca-credential-probe-never-run`, as the round-3 reviewer
suggested), a report-only Read probe g (a canary in `GH CFG@CORP`, the `GH_CONFIG_DIR` name
in other case: refused means the vendor matches Read rules case-insensitively, as round 4
assumes), and step 5 now also names the round-4 layouts. On a host with no profile layout
round 4 writes the same seed as round 3, so the other boxes are unchanged. I checked the
step-3 snippet's API calls still work (`Config(...)`, `cfg.profile`, `_sandbox_argv(...,
seeded=True)` → `['--setting-sources', 'project']`) without writing a seed. This host meets
the prerequisite with only `/usr/local/lib/crpdca/bwrap` first on PATH; do not put
`/usr/local/lib/crpdca` itself first (it also holds an older `claude`, 2.1.316). The twin is
read from the binary only; no box isolates it, because every location in the seed is written
in both spellings.

## Seed size on this host

Counts only, built in memory, nothing written: 28 `denyRead` paths, 33 `envVars` entries,
1050 `permissions.deny` rules, 89 KB as written, built in 9.7 ms (best of 5); 0 rules written
with `?`. Byte-identical to round 3's seed on this host. `CLAUDE_CONFIG_DIR` is not set here.

## Commit-readiness

No formatter, linter or commit hook is configured in the target: no `.pre-commit-config.yaml`,
no ruff/black/flake8/pylint config, no active hook in `.git/hooks`, no `core.hooksPath`. CI
runs DCO, docs-check (= the T2 run above, clean), render-check, require-linked-issue and
docs-immutability (which guards only ADRs, proposals and specs, not `docs/05-check.md`).
Longest added Python line: 99 characters (the files keep to 99); the longest added line
overall is a docs table row from round 3 (docs lint passes). `git diff --check` is clean.

## Housekeeping

Written inside the worktree and this bundle, with two slips. (1) My mutation-run helper also
redirected one run's output to `/tmp/.m.out` (4.5 KB of test output, no secrets). It is
outside the roots I was given; I did not delete it (cleanup is the harness's). (2) A failed
attempt to rebuild round 3's files with GNU `patch -o -` (for the size count above) left its
rejects as an untracked `-.rej` in the worktree root. I moved it into this bundle as
`build-scratch-patch-rejects.rej` (not part of the patch; it can go), so the worktree holds
only the four patched files. Logs from this round: `build-c4-local-run.log`,
`build-c4-round3-code-run.log` (new), `build-c4-mutation-run.log`, `build-suite-run.log`,
`build-docs-check-run.log` (all overwritten). Older and superseded:
`build-c4-round1-code-run.log`, `build-c4-round2-code-run.log`,
`build-scratch-leaves-before-mutation.py.bak` (round 3's). The worktree was left at base +
`patch.diff`.
