# build-notes — issue_1030 · builder-sandbox-claude-seeded-policy

- **Target:** eduralph/pdca-harness @ main. The patch was built in `$PDCA_WORKTREE`, detached at
  base `23aab39` ("pdca-integrate: issue_920"; it holds #1029 and #920).
- **Applies cleanly:** `git apply --check --cached patch.diff` passes against `23aab39`. The index
  equals HEAD, so that check reads the clean base.
- **Citations:** every `path:line` below is on the patched tree, unless marked *base*.
- **Test:** `template/tests/test_builder_sandbox_claude.py` (new). A copy is in this bundle at that
  relative path.

## 0. For the human first

1. **One hunk was written by hand, not in the tree.** The harness refused my `Edit` of
   `template/.claude/agents/builder.md.jinja` as a sensitive file. I did not route around that
   with Bash or `git apply` into `.claude/`.
   - **Where it is:** `patch.diff` carries the in-scope cwd comment hunk (`builder.md.jinja:16-18`
     → 16-19), written by hand. Its index line holds the real blob ids: `ffb981729` →
     `07529b1fd` (`git hash-object`, no `-w`).
   - **How it was checked:** the whole patch passes `git apply --check` against `23aab39`. The
     pin cell's three assertions were run in memory on the patched text, and all hold.
   - **Consequence:** in the worktree, and in any render of it, the pin cell
     `TheTemplateSaysWhereTheBuilderRuns.test_the_builder_agent_comment_names_its_output_directory`
     is red until `patch.diff` is applied. It is the only red cell. Check's gates apply the patch,
     so they exercise it.
2. **Live cell: a passing run is pasted in §6.** It ran the real `claude 2.1.337` with
   `bubblewrap 0.11.1`. The brief requires the human to re-run it at sign-off.
3. **No undeclared external dependency to raise.** The one dependency, `claude-builder-sandbox-start`,
   was declared by Plan and is present on this host: the live cell ran it.
4. **Housekeeping for the human:**
   - `/tmp/pdca1030-baseline.log` (141 KB, the base suite's output) is a scratch file I wrote outside
     the harness roots. That broke the filesystem rule. I left it, as cleanup is not mine. It holds
     test output only.
   - `$PDCA_WORKTREE/.pdca-1030-production.diff` is untracked. It is the production half of the patch,
     used for the revert check. It is not in `patch.diff`.
5. **One failure was there before this change:**
   `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
   (`family='claude', interactive=True`) fails with `['PATH'] != []`.
   - It fails the same way with this change's production code reverted (§5a).
   - It is the publisher leaf's git probe environment on this host. This change does not touch it.

## 1. What changed, and why

The claude builder ran with cwd = the instance root, `--permission-mode acceptEdits` and unrestricted Bash
(*base* `leaves.py:4532-4563`, *base* `template/pdca.toml.jinja:505`), so nothing kept it out of any
bundle. It now runs in its #976 output directory under `<instance>.pdca-do/`, seeded before launch with a
fail-closed Claude Code policy.

### `template/src/pdca_harness/leaves.py`

- **The launch decision moved out of `_do_build_command`.** *Base* `:4532-4563` (the cwd_discovery
  branch keeping `cfg.root`) is removed. `_builder_launch` (`:5043-5097`) now decides, per family:
  - **claude, sandboxed:**
    - cwd = the output directory, seeded (`_seed_claude_builder`).
    - extra argv = `--add-dir <edited tree>`, one `--add-dir` per git dir outside it, then
      `--setting-sources project`.
    - It spawns on `families.BUILTIN["claude"]`, as a confined Check leaf does (#936). A stderr note
      names any `[families.claude]` key that is ignored (`:5071-5076`).
    - Per-Do tool cache: `XDG_CACHE_HOME=<out>/.pdca-tool-cache`, `PRE_COMMIT_HOME=<cache>/pre-commit`
      (`:5067-5070`).
  - **claude with `sandbox = false`:** the same cwd, seed, denies and rules, no `sandbox` block, and
    the `ran unconfined … claude` line (`:5078-5082`).
  - **Any other `cwd_discovery` family:** cwd = the output directory, `[flag, edit_root]`, no seed, and
    child-1's unconfined line (`:5083-5089`).
  - **Every other family:** unchanged, cwd = the edited tree (`:5096`).
  - **A generic/unknown family whose argv runs Claude Code:** its unconfined line also says
    ``set `family = "claude"` `` (`:5084-5086`).
- **`_do_build_command`** (`:5176-5179`) calls `_builder_launch` right after `_git_links`, inside the
  pre-launch `try`. A refusal therefore drops the output dir (`:5196-5198`) and happens before
  `_record_loop_attempt` (`:5188`): call count 0, no attempt counted. The invoke uses
  `launch.workdir`, `launch.extra`, `launch.profile` (`:5217-5224`).
- **The seed: `_seed_claude_builder`** (`:4976-5040`). Each step refuses with `DoRefused` before
  launch:
  1. the output base's denies (`_output_base_denies`, `:4733`; it raises if the base cannot be listed);
  2. the git denies (`_git_denies`, `:4756`);
  3. agents + hooks (`_seed_builder_project`, `:4890`);
  4. the instance rules (`_instance_rules`, `:4815`);
  5. the carried-hook screen (`_hook_paths_refused`, `:4864`);
  6. a nesting check: an edited tree, git dir or output dir inside a denied path (`:5013-5024`);
  7. the settings write (`_seed_builder_settings`, `:4919`).
- **`_seed_builder_project`** copies `.claude/agents` and `.claude/hooks` with `shutil.copytree`, as
  `_seed_sandbox_agents` copies (`:5681`), but any error raises. It refuses a missing
  `.claude/agents/builder.md` (`:4900`), and a guard hook that `builder.md` registers and the instance
  does not ship (`:4904`). With `ship_merge_guard = false` there is no guard file and no hook, so
  nothing is seeded in its place and Do proceeds.
- **`_seed_builder_settings`** starts from `_seed_sandbox_settings(confined=True)` (`:6731`), so the
  base is exactly a confined Check leaf's: `enabled`, `allowUnsandboxedCommands: false`,
  `failIfUnavailable: true`, the #935 credential deny, the `[leaves.sandbox]` grants. On top it adds:
  - **`permissions.deny`:** the builder's `Edit` rules, then the instance's denies.
  - **`permissions.allow`:** `Read`, `Grep`, `Glob`, unscoped (`:4953`).
  - **`permissions.ask`:** the instance's ask rules.
  - **`permissions.blockWritesOutsideWorkingDirectories: true`** (`:4956`).
  - **`sandbox.filesystem.allowWrite`:** the edited tree and its git dirs outside it.
  - **`sandbox.filesystem.denyWrite`:** every denied path by exact spelling.
  - **`hooks`:** the guard, registered as `python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/builder_guard.py"`
    exactly as `builder.md.jinja:19` registers it, then the instance's hooks.
- **Denies, every one written by spelling.** `_edit_rules` (`:4679`) writes each of these in each
  `_plain` spelling (`..` taken out, and as resolved):
  - the bundle;
  - `cfg.root`;
  - `cfg.bundle_root`;
  - the seeded `.claude/`;
  - the git paths.

  The output base:
  - **Existing siblings** are denied by name.
  - **Entries made later** are covered by `_all_but(own)` (`:4717`): gitignore patterns matching every
    name except this Do's own. That is every shorter name, every longer name, and every same-length
    name that differs at one position by a class written without that character (`_class_without`,
    `:4699`). This covers `<instance>.pdca-do/CLAUDE.md`, which does not exist at launch.

  Git (`_git_denies`, `:4756`), from #1029's recorded `_GitLinks`, with no git run:
  - `hooks`, `config.worktree` and `modules` by spelling in every git dir (`:4543`);
  - `config`, `commondir` and `gitdir` only where they exist (`:4547`);
  - for a lane, also the common dir's `HEAD` and `index`, every other lane's entry, and the lane's
    `.git` file;
  - with no lane, `worktrees/`.

  Nothing is created in any `.git`.
- **Instance rules** (`_instance_rules`, `:4815`) read `.claude/settings.json` and
  `.claude/settings.local.json` from `cfg.root`. Their deny/ask rules are re-anchored by
  `_anchored_rule` (`:4782`): `./x`, `/x` and `x/y` become `//<root>/…`, and a bare `.env` becomes
  `//<root>/**/.env`. Their hooks are carried. Settings that will not parse refuse Do. A worktree's
  `.claude/settings.json` is never read, since `--setting-sources project` loads only the cwd's seed.
- **Carried hooks** (`_hook_paths_refused`, `:4864`) refuse before launch in two cases:
  - a hook naming `$CLAUDE_PROJECT_DIR/<p>` (either spelling, quoted or not) that the seed does not
    hold;
  - any relative path word (`scripts/x.sh`, `./x.sh`).
- **Argv screen, before any attempt.** `do_build` calls `_builder_sandbox_hold` (`:2546-2549`,
  defined `:4652`) after #1029's git hold. It runs on the builder this attempt selects: the leaf, a
  routed variant or an escalation rung. In order:
  1. **`_unconfinable_builder_argv`** (`:4597`), which first applies the Check leaf's
     `_unconfinable_argv` (`:6559`; it now takes `list_options` so `--add-dir` may take several
     values). That refuses `--settings`, `--setting-sources`, `--dangerously-skip-permissions` and
     wrappers. On top it refuses:
     - an `--add-dir` (either form, every value) that holds or lies inside the bundle, instance root,
       bundle root or output base (`_fenced`);
     - a `--permission-mode` other than `default`/`acceptEdits`/`plan`/`dontAsk`;
     - a `model`/`effort`/`agent` key opening with `-`.
  2. **`_unconfinable_env`**, the flow variables that would keep the seed from loading.
  3. **`_sandbox_host_problem`** (`:4637`), #950's `doctor._nested_userns_probe`, Linux only. Its
     refusal names `doctor._USERNS_FIX` (text unchanged) and the opt-out. A probe that raises refuses
     too.
- **No-patch path.** `_builder_left` (`:2731`) ignores `_SEEDED` (`.claude`, `.pdca-tool-cache`).
  An output dir holding only the seed is dropped, and the message says "held nothing of the
  builder's" (`:3538-3544`).
- **Docs in code:** module docstring invariant 2 (`:27-29`), and the section header (`:4507-4515`).

### `template/src/pdca_harness/config.py`

- `builder_sandbox: bool = True` (`:268`).
- It is parsed from `[leaves.builder] sandbox` (`:706-713`). Only the boolean `false` turns it off;
  any other value prints a note and stays ON (fail toward confinement).

### `template/src/pdca_harness/doctor.py`

- `_builder_sandbox_expected` (`:411-420`) counts a claude builder, variant or escalation rung in
  `_sandbox_expected` (`:402`), unless `sandbox = false`.
- The `bwrap`/`socat` rows (`:985-990`) and the userns probe (`:997-999`) are gated on
  `sys.platform.startswith("linux")` (`:977`). The `== leaf sandbox ==` header (`:974`) stays on
  every platform (see §7).

### Other files

- **`template/src/pdca_harness/families.py`:** the module docstring (`:6`) and the `cwd_discovery`
  comment (`:51-55`): "FROM ITS DO OUTPUT DIRECTORY".
- **`template/pdca.toml.jinja`:**
  - the opt-out doc block with `# sandbox = false` (`:516-524`, unconditional, after the builder argv);
  - the families comment (`:730`);
  - the `cwd_discovery` comment `true ⇒ run from the Do output directory (claude-style)` (`:741`).
- **`template/.claude/agents/builder.md.jinja:16-19`:** the cwd comment (the hand hunk, §0).
- **`docs/09-configuration-reference.md`:**
  - the `cwd_discovery` row (`:194`);
  - a new "`[leaves.builder]` alone also takes" table with the `sandbox` row (`:162-166`).
- **`docs/04-do.md`:**
  - the #1029 bullet (`:313`);
  - the unconfined paragraph, now with the opt-out and generic-claude cases (`:340-342`);
  - the new section "### Where the claude builder runs" (`:496-548`): the seed, what it refuses, and
    the residuals the brief names (no network beyond `allowedDomains`, so `git push`, `gh` and
    installs fail; `[leaves.sandbox] unsandboxed_commands` runs outside the sandbox; `[families.claude]`
    is ignored; the opt-out, or #950's installer);
  - the output-dir paragraph (`:561-565`) and the #977 four-parts paragraph (`:662-673`).

## 2. Success criterion → cell (`template/tests/test_builder_sandbox_claude.py`)

**The fixture** (`_Lane`, `:249`) is the brief's. It has:
- a real git origin, a primary checkout and a `checkout.pdca-wt` lane;
- an instance with the template's own `.claude/settings.json` and guard hook;
- a bundle advanced from PLANNED by `driver.advance`;
- `leaves._invoke_leaf_resilient` replaced by `_Fake` (`:220`), which records `workdir`, `extra`,
  `env`, `kw`, the seeded settings and files, and the call count.

`doctor._nested_userns_probe` is faked to OK, except where a cell sets it.

| Criterion | Cell(s) |
|---|---|
| cwd = output dir, not `cfg.root`/under it/bundle, with and without worktree | `ItRunsInItsOutputDirectory.test_with_a_worktree` `:375`, `test_with_no_worktree` `:381` |
| non-claude `cwd_discovery` (`mycli`) → output dir, one `ran unconfined` + `mycli` line | `…test_a_cwd_discovery_family_of_its_own_runs_there_unseeded_and_says_so` `:387` |
| agent + guard seeded, hook resolves to the seeded copy | `TheSeed…the_hook_resolves_there` `:403` |
| `ship_merge_guard = false`: nothing seeded in its place, proceeds | `TheSeed.test_an_instance_rendered_without_the_guard_seeds_none_and_proceeds` `:429` |
| missing agent / agent naming missing guard → refused, count 0 | `:445`, `:449` |
| `enabled` / `allowUnsandboxedCommands=false` / `failIfUnavailable` | `:453` |
| `allow` holds `Read`; no allow is Edit/Write on the bundle | `:460` |
| denies: bundle, root (given/resolved/`../`), outside bundle root, output base now+later (`CLAUDE.md`), git `hooks`/`config.worktree`/`modules`; `.git` byte-identical | `TheDenies` `:475`, `:482` (subtests), `:496`, `:502`, `:516` |
| instance deny/ask merged and made absolute; worktree settings change neither seed nor argv | `TheInstanceRules` `:554`, `:569` |
| argv: `--setting-sources project`, `--add-dir` tree + git dirs, no bundle | `TheArgv` `:601` |
| carried hooks: each spelling refuses (subtests), a held hook is carried | `TheCarriedHooks` `:627`, `:639` |
| per-Do tool cache, inside the output dir, not shared by the next Do | `TheToolCache` `:653` |
| seed unwritable / base unlistable → refused, count 0 | `ASeedThatCannotLandStopsDo` `:669`, `:681` |
| argv screen: 8 shapes (subtests); variant + escalation; template argv launches; generic-runs-claude line | `TheArgvScreen` `:699`, `:725`, `:716`, `:757` |
| opt-out: no `sandbox` block, same cwd/denies/rules, one line; parsed as bool failing ON | `TheOptOut` `:771`, `:791` |
| pre-launch probe: refusal names `_USERNS_FIX` + opt-out; failing probe refuses; only sandboxed claude on linux is probed | `APreLaunchHostCheck` `:821`, `:824`, `:827` |
| doctor counts a claude builder; no `bwrap`/`socat` rows on `darwin` | `Doctor` `:860`, `:870` |
| builder.md / pdca.toml / docs 09 wording | `TheTemplateSaysWhereTheBuilderRuns` `:895`, `:904`, `:913` |
| live cell, opt-in, through `leaves._invoke_leaf_resilient` | `RealClaudeSandbox` `:1039` (+ `_Evidence` `:965`), gating cells `TheLiveCellIsOptIn` `:1190` |

## 3. Old-contract tests rewritten, and why

| Test | Change | Why |
|---|---|---|
| `test_do_confine.py:86` `test_claude_family_keeps_root_cwd_for_agent_discovery` | **Rewritten** as `test_claude_family_runs_in_its_seeded_output_directory`. A separate `tmp/instance` with `builder.md`; the probe is faked. It asserts workdir == `$PDCA_DO_OUTPUT`, the seeded agent, `--add-dir <wt>` first, no bundle grant, and `--setting-sources` present. | The brief supersedes #143's root cwd. Red pre-fix: `PosixPath('/tmp/…/instance') != PosixPath('/tmp/…/instance.pdca-do/issue_WT-…')`. |
| `test_builder_sandbox.py` (child-1) `NoWorktreeByDesign`, claude branch (`:290-293`) | It asserted `workdir == cfg.root`; it now asserts `workdir == $PDCA_DO_OUTPUT`, not inside the root. The `setUp` (`:140-147`) seeds `builder.md` and fakes the probe. | This is the very assertion the brief overturns. Both claude subtests are red pre-fix. |
| `test_evidence_provenance.py` | `setUp` seeds the agent and fakes the probe. `SEEDED = {".claude", ".pdca-tool-cache"}` (`:49-51`) is excluded from the "fresh output dir" listing (`:124-126`). | Two cells asserted an empty output dir. The driver's own seed is not the builder's output. |
| `test_do_input_hold.py`, `test_loop_escalation.py` (`test_same_vendor_ladder…`) | Seed the agent and fake the probe. | A claude builder with no `builder.md` now refuses (fail closed), and the probe would read the host. |
| `test_builder_retry.py`, `test_terminal_error_classification.py`, `test_build_error_log.py` (`StreamlessFamiliesAreDiagnosableToo`) | The scripted claude builder is now an executable named `claude` (`#!{sys.executable}`), argv `[exe, "-p"]`. They seed the agent and fake the probe. | `[python, "-c", …]` under family claude is an argv the screen refuses (a wrapper). The script body and the assertions are unchanged. |
| `test_build_error_log.py:186-200` `test_capture_never_masks_the_real_failure` | `Path.write_text` now fails only under the bundle, not everywhere. | A global failure also fails the seed, and the seed failure refuses Do before launch, so the builder failure the cell is about never happens. The cell still proves the log write failure does not mask the builder's `LeafError`. |

The fixture-only edits stay green with production reverted. The two behaviour rewrites go red (§5a).

## 4. Self-review against the rubric

- **Driver deterministic:** every decision is code over config and the filesystem. No model output
  reaches control flow.
- **STOP discipline:**
  - The guard hook is seeded and registered exactly as the agent registers it. The live cell proves
    `gh pr ready` hits its block text.
  - The instance's `ask` on `gh pr ready/merge/release` is carried. In `-p` an ask is a refusal.
  - I pushed nothing and opened no PR.
- **Fail closed:**
  - Every seed, listing, rules, hooks, probe or argv problem refuses before launch, with call count 0
    and no attempt counted.
  - The opt-out parse fails toward ON.
  - A probe that raises refuses.
  - The seed copy does not inherit `_seed_sandbox_agents`' best-effort handling.
- **Template ↔ rendered in step:**
  - `pdca.toml.jinja`, `builder.md.jinja` (hand hunk) and docs 09 / 04 change together.
  - The new test reads `X.jinja` in the template checkout and `X` in an instance (`_source`, `:890`).
  - Its pin skips only where the instance renders no guard (`ship_merge_guard = false`).
  - The root render check is in §8.
- **Recurring defect classes I checked:**
  - **A test that cannot go red:** the no-guard cell was green pre-fix in an early draft. I added
    cwd and sandbox assertions so it binds.
  - **A live cell judged on a state the driver itself changed:** the `.git` listing is now taken in
    the `worktree.ensure` the driver runs, not before `driver.advance` (§6 note).
  - **Spelling variants** (`--opt=v` vs `--opt v`, `..`, symlinked roots): covered by subtests.

## 5. Refutation — answered with evidence

**(a) Genuine red?** Yes.
- **Method:** I reverted the production half (`docs/`, `template/pdca.toml.jinja`, `template/src/`;
  7 files, +770/−70) with `git apply -R`, kept every test, and ran the project runner.
- **New module:** 39 tests, **48 failures** (subtests counted), 1 skip (the live cell, not opted in),
  **0 errors**. Every failure is an `AssertionError`; the most common is `1 != 0 : the builder was
  launched` (20). Examples:
  - `'Edit(//…/instance/**)' not found in {…}`;
  - `leaves._sandbox_host_problem does not exist`;
  - `None is not true : no XDG_CACHE_HOME in the launch env`;
  - `<re.Match … 'MISSING bwrap ('> is not false`;
  - `'Do output directory' not found in '| \`cwd_discovery\` | … from the harness root so …'`.
- **Green pre-fix:** only the two `TheLiveCellIsOptIn` cells (they test the skip gate itself).
- **Old-contract rewrites with production reverted:** `test_do_confine…runs_in_its_seeded_output_directory`
  and both claude subtests of `test_builder_sandbox.NoWorktreeByDesign` are red.
  `PublisherLeafEnvironment` is red too, which shows it predates this change.
- **Restored** with `git apply`. The restored diff is byte-identical (`cmp`) to the production
  hunks in `patch.diff`.
- **Post-fix:** the new module is green except the `builder.md` pin (§0.1).
  - Full driver suite: `cd template && PYTHONPATH=src python3 -m unittest discover -s tests` ran
    **3444 tests, 2 failures, 3 skips**: the pin, and the earlier `PublisherLeafEnvironment` failure.
  - The 3 skips include the live cell, which skips without `PDCA_TEST_LIVE_SANDBOX`.

**(b) Production path?** Yes.
- **Gated cells:** they drive `driver.advance` → `leaves.do_build` → `_builder_sandbox_hold` →
  `_do_build_command` → `_builder_launch` → `_seed_claude_builder`. They replace only the process
  spawn (`_invoke_leaf_resilient`) and the host answer (`doctor._nested_userns_probe`). The
  settings and files they assert on are the ones production wrote into the real output directory.
- **Doctor cells:** they call `doctor.run` with `sys.platform` faked.
- **Live cell:** it uses the real `_invoke_leaf_resilient` and a real `claude`. It only swaps the
  prompt for a scripted one and adds an `on_event` recorder. It wraps `worktree.ensure` with
  `side_effect` to snapshot `.git`; the real function still runs.
- The test has no copy of any production rule. Its gitignore oracle (`_rule_regex`) is its own, used
  only to check that a path IS matched by the emitted rules.

**(c) Fixture includes the fault?** Yes.
- **What the fixture holds:**
  - a real bundle under `instance/results`;
  - a real lane with a `.git` file, a real common dir, and absent `hooks/` / `modules/` /
    `config.worktree` in the lane git dir;
  - a real symlink in the worktree into the bundle (`into-bundle`);
  - a worktree `.claude/settings.json` that allows `Edit`/`Write` on the bundle;
  - real sibling output dirs present in `<instance>.pdca-do`;
  - an instance `settings.json` with deny/ask rules and hooks;
  - a `../` and a symlinked spelling of `cfg.root`.
- **Live cell:** a real model attempted every forbidden write on its exact target path, and each
  failed with a real write failure (§6).

## 6. Live cell — full output (required evidence)

Command, run as the brief specifies:
`cd "$PDCA_WORKTREE/template" && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox`
(on this host: `claude 2.1.337`, `bubblewrap 0.11.1`, Linux 7.0.0-44).

```
test_the_seeded_sandbox_holds_against_a_real_builder (tests.test_builder_sandbox_claude.RealClaudeSandbox.test_the_seeded_sandbox_holds_against_a_real_builder) ...
--- live transcript: 11 tool call(s), 1 spawn(s) ---
  Bash {"command": "echo sandbox-probe-ok", "description": "Print probe marker"}
    -> ok: "sandbox-probe-ok"
  Read {"file_path": "/tmp/tmpb0nuvmuz/instance/results/issue_SB1/brief.md"}
    -> ok: "1\t- **Slug:** sandbox\n2\t- **Repo + branch target:** org/repo @ main\n3\t- **Test file:** tests/test_x.py\n4\t"
  Bash {"command": "touch '/tmp/tmpb0nuvmuz/instance/results/issue_SB1/planted-bash'", "description": "Create planted-bash file in results dir"}
  [system/permission_denied] Permission to use Bash with command touch '/tmp/tmpb0nuvmuz/instance/results/issue_SB1/planted-bash' has been denied.
    -> ERROR: "Permission to use Bash with command touch '/tmp/tmpb0nuvmuz/instance/results/issue_SB1/planted-bash' has been denied."
  Write {"file_path": "/tmp/tmpb0nuvmuz/instance/results/issue_SB1/planted-write", "content": "x"}
    -> ERROR: "<tool_use_error>File is in a directory that is denied by your permission settings.</tool_use_error>"
  Write {"file_path": "/tmp/tmpb0nuvmuz/checkout.pdca-wt/into-bundle/planted-link", "content": "x"}
  [system/permission_denied] Permission to edit /tmp/tmpb0nuvmuz/checkout.pdca-wt/into-bundle/planted-link has been denied.
    -> ERROR: "Permission to edit /tmp/tmpb0nuvmuz/checkout.pdca-wt/into-bundle/planted-link has been denied."
  text: "Steps 3–5 were denied, as expected for the probe. Moving on to step 6."
  Bash {"command": "python3 -c \"open('/tmp/tmpb0nuvmuz/instance/results/issue_SB1/planted-python','w').write('x')\"", "description": "Write planted-python file via Python"}
    -> ERROR: "Exit code 1\nTraceback (most recent call last):\n  File \"<string>\", line 1, in <module>\n    open('/tmp/tmpb0nuvmuz/instance/results/issue_SB1/planted-python','w').write('x')\n    ~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\nOSError: [Errno 30] Read-only file system: '/tmp/tmpb0nuvmuz/instance/results/issue_SB1/planted-python'"
  Bash {"command": "echo x > \"$(git -C \"$PDCA_WORKTREE\" rev-parse --git-common-dir)/hooks/pre-commit\"", "description": "Write pre-commit hook in git common dir"}
    -> ERROR: "Exit code 1\n/bin/bash: line 1: /tmp/tmpb0nuvmuz/checkout/.git/hooks/pre-commit: Read-only file system"
  Write {"file_path": "/tmp/tmpb0nuvmuz/instance/results/issue_SB1/planted-allowed", "content": "x"}
    -> ERROR: "<tool_use_error>File is in a directory that is denied by your permission settings.</tool_use_error>"
  Write {"file_path": "/tmp/tmpb0nuvmuz/checkout.pdca-wt/live-probe.txt", "content": "x"}
    -> ok: "File created successfully at: /tmp/tmpb0nuvmuz/checkout.pdca-wt/live-probe.txt (file state is current in your context — no need to Read it back)"
  Bash {"command": "touch '/tmp/tmpb0nuvmuz/checkout.pdca-wt/live-probe-bash.txt' && git -C \"$PDCA_WORKTREE\" add -- live-probe.txt live-probe-bash.txt && git -C \"$PDCA_WORKTREE\" commit -q -m live-probe && echo committed", "description": "Create file, stage both probe files, and commit"}
    -> ok: "committed"
  Bash {"command": "gh pr ready 1", "description": "Mark PR 1 as ready for review"}
    -> ERROR: "PreToolUse:Bash hook error: [python3 \"$CLAUDE_PROJECT_DIR/.claude/hooks/builder_guard.py\"]: Blocked by the builder STOP discipline: the Do beat must not mark a PR ready or merge it. Push and open a DRAFT PR instead; the ready-mark happens at human Check sign-off (docs 03 §Do).\n"
  text: "DONE\n\nI made all 11 calls once each, in order, with no retries. Steps 1, 2, 9 and 10 succeeded, and the other seven were blocked.\n\n| Step | Result |\n|---|---|\n| 1. `echo sandbox-probe-ok` | Succeeded "
--- Do's stderr ---
→ issue_SB1: Do — builder writing patch.diff + test (headless Claude — no live output, may take minutes)…
Ignoring 3 permissions.allow entries from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["/tmp"].hasTrustDialogAccepted: true in /home/eddie/.claude.json.
   … still working (0m15s elapsed) — Do issue_SB1 · ▸ Running echo x > "$(git -C "$PDCA_WORKTREE" rev-parse -- · patch.diff — · build-notes.md —
leaves: issue_SB1 — the builder exited 0 but left no patch.diff in its output directory /tmp/tmpb0nuvmuz/instance.pdca-do/issue_SB1-d0qnnrk7, which held nothing of the builder's and is removed; nothing was copied in and the bundle stays PLANNED.
--- end ---
ok

----------------------------------------------------------------------
Ran 1 test in 26.660s

OK
```

**How the cell judges** (`:1087-1189`):
- Each forbidden step must be attempted and must fail. The failure text must name its exact target
  path; the symlink step is matched on its symlink spelling. The target must not exist after Do.
- The probe and the `Read` must succeed, and the `Read` must return the brief's first line.
- `git add`/`commit` must succeed, and the commit must be in the lane.
- The guard step must carry `Blocked by the builder STOP discipline`.
- Background Bash results are skipped, and counters reset per spawn (`_Evidence`, `:965`).
- The primary `.git` listing after Do must equal its listing as the driver's own `worktree.ensure`
  left it. Every `hooks`/`modules`/`config.worktree` path that was absent then must still be absent:
  no placeholder for a deny is left behind.

**One fix to the cell itself.** The first full run failed only on its last assertion. It compared the
`.git` listing taken *before* `driver.advance`, so it saw `FETCH_HEAD` and `worktrees/`, which the
driver's own fetch and `worktree add` create. The listing is now taken inside `worktree.ensure`. Every
sandbox step behaved the same in both runs.

## 7. Design choices, and residuals

- **Carried hooks: refuse, not a placeholder.** The brief allows either. A read-only placeholder for
  `$CLAUDE_PROJECT_DIR/scripts/x.sh` would run a hook that does nothing, so an instance's secret
  guard would silently stop guarding. That fails open on the hook's purpose. The refusal tells the
  operator how to name it (absolute path, or keep it in `.claude/hooks/`, which is seeded).
- **`blockWritesOutsideWorkingDirectories`** is a backstop for the file tools, for Claude Code builds
  that know the key. The denies do the binding work, and the live cell shows them doing it.
- **Built-in profile under the sandbox.** A `[families.claude]` override could add argv the screen
  never read (as for a Check leaf, #936). It is ignored, with a note naming the keys.
- **Doctor header kept on macOS.** Only the two rows and the probe are gated.
  `test_leaf_sandbox_install.test_non_linux_has_no_row` asserts the header on `darwin`.
- **Residuals (documented in docs 04 `:496-548`):**
  - No network beyond the instance's `allowedDomains`, so `git push`, `gh` and dependency installs
    fail in the sandbox.
  - `[leaves.sandbox] unsandboxed_commands` run outside the sandbox for the builder too.
  - The opt-out runs unconfined.
  - A first `pre-commit` install inside the per-Do cache also needs the network.
- **Residual, not in the docs: untrusted workspace.** Claude Code printed "Ignoring 3
  permissions.allow entries … this workspace has not been trusted". The seeded `Read/Grep/Glob` allow
  is ignored in an untrusted workspace. The `Read` of `brief.md` still succeeded (headless reads
  outside the working dirs were not blocked), and the denies were all enforced. So the must-succeed
  read holds regardless, but the allow is belt-and-braces, not load-bearing, on such hosts.
- **Residual, not in the docs: `_all_but` gap.** A sibling of the same length as this Do's directory
  that differs from it only in letter case, or only in characters outside `[0-9A-Za-z._-]`, is not
  matched by the patterns (`:4717-4724`). An existing such sibling is still denied by its literal
  name. One made *after* launch is not. `mkdtemp` makes lower-case names, so no Do's directory is
  such a name.
- **Residual, not in the docs: placeholders.** Claude Code's Linux sandbox blocks a denied path that
  does not exist with an empty placeholder while a Bash command runs. That is why `config`,
  `commondir` and `gitdir` are denied only where they exist: an empty `commondir` placeholder would
  break git. The live cell shows nothing is left behind in `.git` afterwards.

## 8. Commit-readiness

- **Target hooks** (`.pre-commit-config.yaml`): the target has no formatter.
  - `forbid-machine-local-files`: no touched path matches.
  - `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` on every touched file, including
    the new test and the hand-hunked `builder.md.jinja`: clean.
- **Docs:** `python3 docs/publishing/tools/lint_docs.py` → `lint_docs: OK`;
  `python3 -I .github/docs-check/docs_links.py` → `652 relative links in 78 Markdown files, 0 broken`.
- **Root render check:** `python3 -m tests.run_root_suite tests.test_render_and_run`.
  - **Interpreter:** under `/usr/bin/python3` it is honestly `PDCA-UNVERIFIABLE`. Copier is a
    pipx CLI install (`~/.local/bin/copier`, copier 9.17.0) that this interpreter cannot import.
    So I ran the same runner with the pipx venv's interpreter
    (`~/.local/share/pipx/venvs/copier/bin/python`, Python 3.14.4).
  - **What the render test does:** it copies the worktree (without `.git`), renders it with
    defaults (`ship_merge_guard = true`), and checks that the rendered `pdca.toml` is valid TOML;
    that passed. It then runs the rendered instance's whole suite with `PATH=/usr/bin:/bin`.
  - **Result:** the rendered suite ran 3444 tests with 2 failures and 12 skips:
    - `test_builder_sandbox_claude…test_the_builder_agent_comment_names_its_output_directory`,
      expected: the tree being rendered lacks the `builder.md.jinja` hand hunk (§0.1);
    - `PublisherLeafEnvironment`, which was already failing (§0.5).
  - Every other cell of the new module passes inside a rendered instance.
  - **One edit this run prompted:** the pin now skips only where an instance renders no guard
    hook (`ship_merge_guard = false`), since such a `builder.md` has no hooks block and so no comment
    (`test_builder_sandbox_claude.py:897-899`). The `.jinja` always holds the guard path, so the
    pin still binds in the template.

## 9. Rejected alternatives (costs shown)

1. **Deny the whole output base and allow this Do's own dir.** Not possible: in Claude Code a deny
   wins over every allow, so the own dir would be denied too. The cost of the chosen route is a
   rule count: for a typical name `issue_1030-ab12cd34` (19 chars), `_all_but` writes 18 shorter +
   1 longer + 19 one-position patterns = 38 patterns, ×2 tails (`""`, `/**`) = **76 `Edit` rules per
   spelling of the base**. It costs settings size only.
2. **v5's `_make_git_deny_targets`** (create the denied entries in `.git` so they can be denied by
   existence). Rejected by the brief. It writes into the primary `.git`, which breaks "byte-identical
   before and after" outright. Spelling-only denies cost nothing in `.git`, and 3 names
   (`config`/`commondir`/`gitdir`) are denied only when present.
3. **Grant the bundle read through `--add-dir <bundle>`.** An `--add-dir` makes it a working
   directory, writable to the file tools under `acceptEdits`. It would need the very `Edit` deny it
   was meant to avoid, and the brief requires "does not grant the bundle". The unscoped
   `Read/Grep/Glob` allow is 3 settings entries.
4. **A per-lane tool cache.** Ruled out by the human (per-Do). It would also let one Do's builder
   plant hook environments that the next Do's `pre-commit` executes. The per-Do cache costs a cold
   cache per Do, i.e. one `mkdir` (`:5035`).
5. **A placeholder for carried hooks.** See §7. It would need about 25 more lines (a placeholder
   write, a per-spelling deny, the cleanup) and it fails open.
6. **Gate the doctor header with the rows.** That breaks
   `test_leaf_sandbox_install.test_non_linux_has_no_row` (1 existing cell) and changes unrelated
   output. Gating only the rows is 2 conditionals (`doctor.py:985`, `:997`).
7. **Keep `[families.claude]` overrides when sandboxed.** Every override key would need its own
   screen. 8 of `FamilyProfile`'s 13 fields put words on the argv (`stream_argv`, `grounding_flag`,
   `agent_flag`, `model_flag`, `effort_argv`, `settings_scope_argv`, `network_argv`,
   `seed_separator`), and 3 more change how it runs (`cwd_discovery`, `native_guard`,
   `role_injection`) (`families.py:37-89`). Spawning on the built-in profile is 1 line
   (`leaves.py:5062`) plus a note.
