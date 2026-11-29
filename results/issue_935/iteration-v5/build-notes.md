# Build notes — issue 935, round 5: every seeded sandbox policy denies credential reads and env

Target: `eduralph/pdca-harness` @ `main`. The worktree sits on
`pdca-integration/main-r940f92e39f76` (a36826c = main 43b112c + #864). The four files this
patch touches are byte-identical on `origin/main` and on that base (`git diff --stat
origin/main HEAD -- <the four files>` prints nothing), so `patch.diff` applies to `main`
unchanged and the line numbers below hold on both. Line numbers are post-patch.
`patch.diff` = `git diff` of the worktree (md5 `3049c714…`, re-checked after every gate run
and every experiment).

This round starts from round 4's patch (`iteration-v4/patch.diff`, applied unchanged) and
fixes the two defects in the round-4 carry-forward. Rounds 1–4's fixes are kept. Size of this
round's change against round 4: `leaves.py` +50 −23, `test_driver_slice.py` +165 −2,
`docs/05-check.md` +9 −2, `test_plan_advisory.py` unchanged. The deferred findings
(`deferred-findings.json`) are held for the human and were not worked on.

## Defect 1 (C5 / T3 FAIL): a link back to a config dir made the seed run forever

**The defect.** `_read_rules_around` stopped only at a config dir's *lexical* spelling
(round 4's `if path in kept.configs`). `~/.claude/alias-0 → ~/.claude` resolves to a config
dir, so its rule's physical twin reaches the config dir's `projects`, and the walk opened it
up: listed `~/.claude` again through the link, met `alias-0` and `alias-1` again, and so on.
With one link that ends at the kernel's symlink limit (~40 levels); with two it doubles at
each level. Reproduced by this round's tests on round 4's code: each such seed was still
running when the 10 s bound fired (below).

**The same loop without a config dir.** A link back to any directory the walk is opening up
loops the same way: `~/.claude/profiles/up → profiles` when `profiles` holds the active
`$CLAUDE_CONFIG_DIR`, `projects/loop → projects`, or a `$GH_CONFIG_DIR` that holds
`$CLAUDE_CONFIG_DIR` with a link back to itself. The sign-off named the config-dir case; the
reviewer's wording was "recognize equivalent config directories or otherwise bound
revisits". Fixing only the named case leaves these hanging (mutation M2 below shows it), so
both are fixed.

**The fix**, all in `template/src/pdca_harness/leaves.py`:

- `_read_rules_around` `:3368-3409`: once a path's rule reaches a kept `projects`, it now
  stops (no rule) when the path resolves to a config dir, `physical in kept.configs`, or to a
  directory the walk is already inside, `physical in seen` (`:3403-3405`). When it opens a
  directory up, it passes `seen | {physical}` to the entries (`:3409`). Docstring
  `:3389-3398`.
- `seen` is threaded through `_entry_read_rules` `:3412`, `_claude_projects_read_rules`
  `:3422` (which adds the `projects` dir itself, `:3432`) and `_claude_config_read_rules`
  `:3435` (which starts it with the config dir, `:3441`).
- `kept.configs` already held each config dir's resolved spelling (`_spellings_along` ends
  with `_spellings`, whose second spelling is `Path.resolve()`, the same `os.path.realpath`),
  so the physical check needed no new field; only the `_Kept` docstring changed (`:3360`).
- Comments: `_CLAUDE_CONFIG_ENTRIES` `:3133-3134`, `_deny_credentials` docstring `:3465-3466`.

**Why the link needs no rule of its own ("keeping the credential denies").** Three things
keep what it leads to denied, none of them new:

1. The config dir's own rules, in both spellings, still deny each entry
   (`Read(//<home>/.claude/.credentials.json)` and the rest), and `denyRead` still holds the
   config dir whole, so the leaf's commands see it empty through any link.
2. The Read tool checks every spelling of the path it is asked to read, the fully resolved
   one included. 2.1.323 binary: the Read check is `let y=e.getPath(n),v=s??ol(y),
   k=v.spellings,…;for(let re of k){let oe=ka(re,r,"read","deny");if(oe)return{behavior:
   "deny",message:`Permission to read ${Tc(y)} has been denied.`…`, where `ol(e)` is
   `et(e,"permission")`, a link-by-link walk whose result ends with the landing path:
   `if(L!==void 0){…return i.delete(L),i.add(L),s(L,g)}`. So a Read of
   `~/.claude/alias-0/.credentials.json` is also checked as `<real home>/.claude/
   .credentials.json`, which rule 1 denies.
3. For a link back to a non-config directory, that directory's entries are denied entry by
   entry under the name the walk met it by, and the same resolved-spelling check applies.

Test 1 below asserts exactly that: no rule names a link, and the resolved spelling of
`<link>/.credentials.json` and of another session's transcript through the link is covered.
Probe h and command 12 in `MANUAL-VERIFICATION.md` check point 2 and the commands' view live.

**Alternatives ruled out:**

- *Give a link the config dir's own rules under its spelling, one level deep, then stop.*
  About 8 more lines in `_read_rules_around`, and the seed grows by one config dir's rule set
  per link per home spelling: on this host about 1,050 rules each, so two links under a
  symlinked home add about 4,200 rules (roughly four times today's 90 KB file, toward the
  2 MiB settings cap the round-4 adversary flagged). The rules are redundant given point 2,
  and they cannot be complete anyway: `alias-0/alias-1/alias-0/…` is an unbounded set of
  spellings, so a lexical rule set always stops somewhere.
- *Deny the link whole* (`Read(//…/.claude/alias-0/**)`). One line, but its physical twin is
  `<real home>/.claude/**`, which covers the leaf's own saved outputs (the twin mechanism
  round 4 found). Refuses the leaf the outputs the brief keeps readable.
- *One visited set for the whole seed* (each physical directory opened up once). Same size
  as `seen`, and linear for every layout, but which spelling gets the rules then depends on
  `scandir` order: with `~/.claude/a → profiles` listed before `profiles`, the rules land
  under `a/` and `profiles/` gets none. Still covered through the twin and point 2, but the
  output changes from host to host and the brief's "both spellings" rule would hold only by
  vendor behaviour. `seen` (the directories on the current path) is decided by the path
  alone.
- *A depth cap or time budget.* A cut-off walk must either deny the rest whole (refusing the
  leaf its outputs when the cut lands on the way to `projects`) or skip it (losing denies).
  Neither keeps the invariant.

**What bounds the walk now.** Every cycle has to return to a directory on the current path,
and `seen` stops it there; a link to a config dir stops at once. With no cycle left, a path
is at most as deep as the number of distinct directories whose rule reaches a kept
`projects` (the config dir's ancestors, a handful). A layout with several links at each of
several nested levels, all leading further toward a config dir, still multiplies paths
(each level multiplies by its number of such links). I know of no real layout like that; it
has to be built on purpose in the operator's own home. Named here so sign-off sees it.

## Defect 2: a name with a character above U+FFFF got a rule a character short

**The defect.** `_rule_name` wrote one `?` per Python character. Claude Code matches its Read
rules with the bundled `ignore` package, which turns `?` into `[^/]` and builds the regex
with no `u` flag (2.1.323: `s=this.ignoreCase?new RegExp(r,"i"):new RegExp(r)`; the round-4
adversary showed the same on 2.1.322 with node: `/^a[^/]b$/i.test("a🚀b")` → `false`). So
`?` matches one UTF-16 code unit, and an emoji is two. `~/.claude/🔑keys/` got
`Read(//…/.claude/?keys/**)`, which does not match the entry, so the Read tool could open it.

**The fix:**

- `_utf16` `:3173-3178`: a string as UTF-16 code units (`encode("utf-16-le",
  "surrogatepass")`, two bytes per unit). A lone surrogate (an undecodable byte of a name read
  off the disk) stays one unit.
- `_rule_name` `:3181-3184`: one `?` per UTF-16 unit of each unsafe character, so `??` for
  a character above U+FFFF. Comment at `_NAME_UNSAFE` `:3158-3165`.
- `_reaches` `:3235-3244`: compares rule and path component by component in UTF-16 units, so
  the check that keeps the active config dir's `projects` clear counts as the CLI does. With
  the new `_rule_name` and the old `_reaches`, an active `profiles/😀a` and a sibling `🔑a`
  (written `??a`, which the CLI matches against `😀a`) would get the sibling denied whole,
  refusing the leaf its outputs (mutation M3).

`_rule_path` (paths, not names) is unchanged: it rewrites only glob characters, all one unit
each, and leaves an emoji in a path as it is, which the CLI matches literally.

Brief (b) says names read off the disk get "each character outside `[A-Za-z0-9._-]` replaced
by `?`". A character above U+FFFF now gets two. That is the sign-off's instruction and the
brief's intent (the rule must match the entry).

**Not done:** matching JavaScript's case folding exactly. `_reaches` uses Python's
`casefold()` per unit; JavaScript's non-unicode `i` flag folds slightly differently for a few
characters (`ß`/`ẞ`, `ſ`). Where they differ, `_reaches` says "reaches" more often, so such a
path is opened up rather than denied whole: the leaf keeps its outputs, and only an entry
made in that directory during the run goes undenied to the Read tool. No name the CLI makes
can hit it.

## Docs

`docs/05-check.md`:

- `:673-678`: a name read off the disk writes a character above U+FFFF as `??`, because
  Claude Code counts it as two UTF-16 units and its `?` matches one.
- `:782-787`: a symlink met on the way that leads back to a config dir or to a directory
  being opened up gets no rule of its own; the Read tool checks the resolved spelling too;
  followed instead, the policy would never be written.

## Behaviour changes sign-off should see

- **`gh` no longer authenticates inside a claude leaf's sandbox where the seed binds** (the
  exemption seed always; the network-only seed when the operator's own settings enable the
  sandbox). Its credential (`~/.config/gh`, `$GH_CONFIG_DIR`, `GH_TOKEN`, `GITHUB_TOKEN`) is
  denied by design, so the #277 opt-in no longer settles the closed-PR half of prior art for
  a claude reviewer; it stays NEEDS-HUMAN until #913. Accepted at #855's sign-off
  (`sources/parent-855-SUMMARY.md` §6) and written into #916's tracker body. Docs:
  `docs/05-check.md` "`gh` does not authenticate…" paragraph. Codex leaves are unaffected.
  Unchanged from rounds 1–4.
- The network-only seed carries `permissions.deny` `Read(...)` rules; the project scope still
  loads without `--setting-sources project`, so they bind the Read tool even where the sandbox
  is off. Unchanged from rounds 1–4.
- New: a link that leads back to a config dir, or to a directory the walk is opening up, gets
  no rule of its own (round 4 wrote rules under its name, as deep as the walk went).
- New: a name with a character above U+FFFF is written with two `?` for it.
- On a host with neither, the seed is byte-identical to round 4's (this host: below).

## Claude Code version the shape was checked against

Rounds 1–4: **2.1.322**. This round: **2.1.323** (`claude --version` → `2.1.323 (Claude
Code)`, installed on this host on 2026-11-12 after round 4). Checked in the 2.1.323 binary:
`denyRead` is still "Additional paths to deny reading within the sandbox. Merged with paths
from Read(...) deny permission rules."; `sandbox.credentials.envVars` entries are still
`{name, mode: "deny" | "mask"}` ("`deny` unsets the variable for sandboxed commands"); the
physical twin (`Vp`, "Could not resolve the physical twin of …") is still there; the Read
check, the link walk and the `ignore` regex flags are as quoted above. 2.1.323 also has a
`sandbox.credentials` file shape (`{path, mode}`); the brief prescribes `denyRead` plus Read
rules, so it is not used. Only leg (h) can show the CLI enforces any of it.

## Tests

`template/tests/test_driver_slice.py`, class `AdvisoryReviewResilience`:

- New `_SEED_SECONDS` / `_seed_in_bounded_time` `:1182-1207`: runs the production seed under
  `SIGALRM`, so a seed that does not finish fails the test after 10 s instead of hanging the
  suite. The alarm raises a non-`OSError` exception, so the seed's own `except OSError`
  fallback (`leaves.py:3758`) cannot swallow it. Where there is no `SIGALRM` or this is not
  the main thread, it runs unbounded.
- New `test_seed_stops_at_a_link_back_to_a_config_dir` `:1209` (defect 1, the sign-off's
  case and the reviewer's probe layout): `~/.claude/alias-0 → ~/.claude` (absolute, real
  path), `alias-1 → .`, and `$CLAUDE_CONFIG_DIR/home-claude → <link home>/.claude`. Runs the
  real `_seed_sandbox_settings` (through `_run_review_sandboxed`, with an exemption so the
  seed is written). Asserts: it finishes; each config dir keeps its login rule; the leaf's own
  output stays clear; no rule names a link; the resolved spelling of
  `<link>/.credentials.json` and of another session's transcript through the link is covered.
- New `test_seed_stops_at_a_link_back_to_a_directory_it_is_opening_up` `:1241` (defect 1,
  general): links back to `profiles`, to `projects`, and to a `$GH_CONFIG_DIR` holding
  `$CLAUDE_CONFIG_DIR`. Asserts it finishes, no rule names a link, the other profile, the
  other session's transcript and `hosts.yml` stay denied, and the leaf's output stays clear.
- New `test_seed_writes_a_character_above_u_ffff_in_a_name_as_two_wildcards` `:1279`
  (defect 2): `🔑keys/`, `notes-🎉.txt`, a `projects/-tmp-🚀/` folder; exact rules (`??keys`,
  `notes-??.txt`, `-tmp-??`) in both home spellings, and each covers its entry.
- New `test_seed_counts_a_character_above_u_ffff_as_the_cli_does_for_a_sibling` `:1305`
  (defect 2, `_reaches`): active `profiles/😀a`, sibling `🔑a`.
- Changed `_rule_covers` `:734-750`: matches in UTF-16 units (new module helper `_js_units`
  `:33`, written independently of production's `_utf16`), so a `?` is one unit as in the
  vendor's matcher. Without that, the old helper (one Python character per `?`) would call
  `?keys` a match for `🔑keys`. Every older test that uses it passes unchanged.
- Unchanged: `_fake_host` (environment cleared with `mock.patch.dict(…, clear=True)`, `HOME`
  a symlink to a temp home, `pwd.getpwuid` patched, `CLAUDE_CONFIG_DIR` a temp dir with a
  `projects/` folder), every round 1–4 test, and `template/tests/test_plan_advisory.py`. The
  plan seed calls the same `_deny_credentials` (`leaves.py:3825`), so no plan-seed copy of
  the new cases was added.

## Red → green (the project's runner)

All runs through the instance's own scripts (`engine/scripts/run-verify.sh`, `run-suite.sh`,
`run-docs-check.sh`, with `PDCA_BUNDLE` / `PDCA_WORKTREE` set and a `timeout`), or, for the
partial runs, the exact command `run-verify.sh` uses (`cd template && PYTHONPATH=src
.venv/bin/python3 -m unittest tests.<module>`) under `timeout`. Logs are in this bundle.

- **C4 gate on the final patch** (`build-c4-local-run.log`): green leg `test_driver_slice`
  Ran 104, OK; `test_plan_advisory` Ran 34, OK. Red leg (production hunks reverted to the
  base): Ran 104, FAILED (failures=132, subtests counted separately); Ran 34, FAILED
  (failures=1). No import failure. `PDCA-EVIDENCE: C4 PASS — red without the fix, green with
  it`. The base has no deny builder at all, so the red leg cannot hang.
- **The new tests against round 4's production code** (`build-c4-round4-code-run.log`;
  round 4's `leaves.py`, md5 `a0185614…`, with this round's tests): Ran 4, FAILED
  (failures=7) in 30 s: the config-dir alias seed and both layouts of the directory-loop
  test hit the 10 s bound ("the seed was still running after 10s"); the emoji test finds
  `?keys` where it expects `??keys`; the sibling test finds `?a` where it expects `??a`. Then
  `leaves.py` was restored (md5 `e60eb4be…`) and the same 4 tests pass in 0.18 s.
- **Mutation checks** (`build-c4-mutation-run.log`, script `build-scratch-mutate.py`), each
  applied to this round's `leaves.py`, `test_seed_*` run, then restored and md5-checked:
  M1 no resolved config-dir check (only `seen`) → the alias test fails on the
  `$CLAUDE_CONFIG_DIR/home-claude` link (rules written under it); M2 no `seen` (only the
  config-dir check) → the directory-loop test hangs in both layouts; M3 `_reaches` counts
  Python characters → the sibling test fails (4); M4 `_rule_name` one `?` per character →
  the emoji and sibling tests fail (4).
- **Full suites** (`build-suite-run.log`): root suite Ran 52, OK; driver suite Ran 2977, OK
  (skipped=2). `PDCA-EVIDENCE: root suite OK, driver suite OK`.
- **Docs** (`build-docs-check-run.log`): `lint_docs: OK`; `render_site: link audit OK`
  (70 pages).

## Refuting my own test

- **(a) Genuine red?** Yes. The C4 gate reverted the production hunks and both modules went
  red with assertion failures (132 + 1), no import error. Against round 4's production code
  the four new tests fail for exactly the two reported defects (three hung seeds, two
  one-`?` rules). Each piece of this round's fix is pinned by a mutation that turns a named
  test red (M1–M4).
- **(b) Production path?** Yes. The tests drive `leaves._run_review_sandboxed`, which calls the
  real `_seed_sandbox_settings` → `_deny_credentials`; only the subprocess spawn
  (`leaves._invoke`) is replaced, by a capture that reads the `.claude/settings.json` the
  production seed wrote into the leaf's real temp cwd. No production helper is called by the
  tests. `_rule_covers` / `_js_units` are a test-side model of how the vendor reads a rule;
  they read what production wrote, they do not stand in for it.
- **(c) Fixture includes the fault?** Yes. The fixture has the reviewer's layout (two links in
  `~/.claude` back to it), a link from one config dir to the other, links back to `profiles`,
  `projects` and a credential dir, and emoji-named entries and profiles. What no offline
  fixture can include is the CLI itself resolving a read path and counting UTF-16 units;
  probes h and i in leg (h) check those live.

## Leg (h) — BLOCKING, not run by me

Not run: it spends a live credentialed `claude -p` session against the operator's real home,
and the brief makes it the human's check. `MANUAL-VERIFICATION.md` in this bundle carries
round 4's procedure and boxes forward, with round-5 additions: in step 2 a link from outside
into `~/.claude` (`$H/claude-alias`) and a throwaway `~/.claude/🔑probe-935/k.txt`; command
12 (commands see `~/.claude` empty through the link); Read probes h (a file in `~/.claude`
through the link: refused, the resolved-spelling check this round relies on) and i (the
emoji entry: refused, the UTF-16 counting); a step-3 check that the seed holds
`??probe-935`; and step 6, which removes the throwaway entry. The version line now says
2.1.323. This host meets the prerequisite with only `/usr/local/lib/crpdca/bwrap` first on
PATH; do not put `/usr/local/lib/crpdca` itself first (it also holds an older `claude`,
2.1.316).

## Seed size on this host

Counts only, built in memory with `build-scratch-measure.py`, nothing written: 28 `denyRead`
paths, 33 `envVars` entries, 1063 `permissions.deny` rules, 90 KB as written, built in
7.9 ms (best of 5; round 4's code: 7.0 ms); 0 rules written with `?`. Byte-identical to
round 4's seed on this host (sha256 prefix `2f84f65821dfef7e` for both): `~/.claude` here has
no links two levels down and no name above U+FFFF, and `CLAUDE_CONFIG_DIR` is not set.

## Commit-readiness

No formatter, linter or commit hook is configured in the target: no `.pre-commit-config.yaml`,
no ruff/black/flake8/pylint config, no `pyproject.toml`, no active hook in the common git
dir's `hooks/`, no `core.hooksPath`. CI runs DCO, docs-check (= the T2 run above, clean),
render-check, require-linked-issue and docs-immutability (which guards only ADRs, proposals
and specs, not `docs/05-check.md`). Longest added Python line: 99 characters (the files keep
to 99). `git diff --check` is clean.

## Housekeeping

Written only inside the worktree and this bundle. Scratch files in this bundle, none part of
the patch: `build-scratch-leaves-round5.py` (this round's `leaves.py`, used to restore after
each experiment), `build-scratch-leaves-round4.py` and `build-scratch-leaves-base.py`,
`build-scratch-round4-tree/` (round 4's four files, for the size count),
`build-scratch-mutate.py`, `build-scratch-measure.py`. Logs from this round:
`build-c4-local-run.log`, `build-c4-round4-code-run.log` (new), `build-c4-mutation-run.log`,
`build-suite-run.log`, `build-docs-check-run.log` (all overwritten). Older and superseded:
`build-c4-round1-code-run.log`, `build-c4-round2-code-run.log`,
`build-c4-round3-code-run.log`, `build-scratch-leaves-before-mutation.py.bak`,
`build-scratch-patch-rejects.rej`. The project's docs-check script rendered its site into its
own `mktemp` dir under `/tmp`. The worktree was left at base + `patch.diff`.
