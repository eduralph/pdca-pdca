# Build notes — #936 claude-check-leaf-always-runs-under-seeded-policy (iteration 4)

Build base: the wave base in the lane worktree, `f4df6fb` (`main` + accepted #934 + #935).
Every `path:line` below is on that tree with this patch applied. The brief's line numbers
are `main`'s, so they have shifted.

This round starts from iteration 3's patch (it applied cleanly to `f4df6fb`) and fixes only
the four defects in the round-3 sign-off carry-forward. Nothing else in the design changed.
Against iteration 3 the patch grows by about 72 lines of code (the rest is docstrings and
tests): about 13 for `CLAUDE_CODE_RESTRICTED`, 18 for the depth limit and the fail-closed
wrapper, 31 for `case` patterns, 10 for NUL entries (`git diff --numstat` against the
iteration-3 tree: `leaves.py` +127 −34, tests +85 −4, docs +30 −15).

## The four sign-off defects, one by one

### 1. `CLAUDE_CODE_RESTRICTED` was spawned as "confined"

What the CLI does (read out of the 2.1.332 binary): the settings loader runs
`if(Zv("--restricted")||w0e())m("")` with `w0e()=De(process.env.CLAUDE_CODE_RESTRICTED)`, and
`De` is true for `1`, `true`, `yes`, `on` after lower-casing and trimming. `m("")` empties the
setting sources, so the seeded project file is not loaded. `--help` says the same: restricted
mode "ignores user, project and local settings files".

Fix:
- `_launch` keeps the `NAME=value` words it used to skip (`env`, `sudo`, and the words an
  `env -S` string splits into) in a new `_Launch.assigned` field
  (`template/src/pdca_harness/leaves.py:4229`, `:4250`, `:4290`, returned at `:4260-4262`).
- `_claude_check_leaf` refuses when one of those sets `CLAUDE_CODE_RESTRICTED` to a non-empty
  value, or when the harness's own environment has it non-empty (`leaves.py:4380-4386`;
  constant `_RESTRICTED_ENV` at `:3851`). The leaf inherits that environment:
  `_invoke` spawns with `{**os.environ, **env}` (`leaves.py:644`).
- The log says which: "its command line sets `CLAUDE_CODE_RESTRICTED=1`: …" or "the harness
  runs with `CLAUDE_CODE_RESTRICTED` set, and the leaf inherits it: …".

Tests: refused rows `env CLAUDE_CODE_RESTRICTED=1` (family claude), `env -S
'CLAUDE_CODE_RESTRICTED=true claude -p'` and `sudo CLAUDE_CODE_RESTRICTED=yes` (no family)
(`template/tests/test_driver_slice.py:2248-2258`); the inherited case, refused for claude
and unchanged for codex (`:2380-2389`); a confined row for an empty
`CLAUDE_CODE_RESTRICTED=` (`:2306`), which pins "non-empty".

A shell `-c` line that sets it (`sh -c 'CLAUDE_CODE_RESTRICTED=1 claude -p'`) needed no new
code: any shell `-c` that runs Claude Code is already refused, because the appended flag
lands outside the shell's command line.

### 2. Unbounded recursion on nested `${…}`, and no catch at the sites

- Depth: `_ShellLine.deeper()` (`leaves.py:3970`) is the one depth check, now shared by
  `nested` (`:3983`, `$(…)`, backticks, subshells) and `${…}` in `dollar` (`:4137`). Past
  `_SHELL_DEPTH` (8) it raises `_ShellTooDeep`, which `_runs_claude` already turns into "runs
  Claude Code" (fail closed). `quoted` ↔ `dollar` was the only cycle without a check; every
  recursive path now passes through `deeper()`.
- Wrap: both sites now call `_read_check_leaf` (`leaves.py:4433`) inside the `try` they
  already had around the seed (`:4869-4871` reviewer, `:5296-5298` advisory). Any exception
  from reading the leaf becomes `_LeafNotSpawned`, so the site files it through the existing
  `_refuse_unspawned` → `_FAIL_STARTUP` placeholder and settled error log. The message names
  the exception ("the harness could not read the leaf's command line to tell whether it runs
  Claude Code, and how (RecursionError: …)").
- So that a reader error can never refuse a codex or gemini leaf (criterion (g)),
  `_claude_check_leaf` now returns for those families BEFORE reading the command
  (`leaves.py:4367-4369`). The decision is the same as before for every input (it used to
  read the command and then ignore it); it just never reads it now.

Tests: refused row `${` nested 600 deep (`test_driver_slice.py:2260`), which asserts the
`sh -c` refusal message, so it proves the depth limit and not merely the wrap; and
`test_a_check_leaf_the_harness_cannot_read_is_not_spawned` (`:2391`), which breaks
`_ShellLine.read` on purpose and checks both sites refuse a no-family leaf and still spawn a
codex one.

### 3. A `case` label named `claude` was refused

v3 read `(claude)` after `case … in` as a subshell (`leaves.py:4035` in v3), and `claude)` or
`claude|…)` after `;;` or a newline as a command. `_ShellLine.read` now reads `case`
patterns (`leaves.py:3986-4092`):
- an unquoted `case WORD in`, whose `case` leads its command (only unquoted reserved words
  before it, no redirection), starts pattern mode (`:4018-4020`); so does `;;`, `;&` or `;;&`
  (`:4086-4091`);
- in pattern mode an optional `(` is skipped (`:4084`), `|` separates patterns (`:4081`), and
  the `)` that ends them drops the pattern words (`:4037-4042`); an unquoted `esac` where a
  pattern would be ends the `case` (`:4013-4017`);
- substitutions inside a pattern are still read, since they run.

Tests: unchanged rows for `(claude)`, `claude|opus)` after `;;` on a line of its own, and a
`case` inside `$(…)` (`test_driver_slice.py:2347-2355`); refused near-misses where the shell
DOES run Claude Code: in the item's body, in a pattern's substitution, a subshell after
`esac`, after a quoted `"case"`, after a redirected `case` (`:2263-2272`).

Checked against the shells themselves, with a `claude` shell function that prints a marker:
- bash, dash and busybox sh all run the subshell in `"case" x in\n(claude -p)` and
  `>/dev/null case x in\n(claude -p)` (the `case` is a plain command there). That is why
  detection checks quoting, position and redirections.
- All three stop at a syntax error and run nothing after it. So a `;;` outside any `case`
  (which enters pattern mode here) cannot hide a later command, and no case counter is
  needed.
- Fuzz, bash and dash as the judge: 6,000 random token lines → 0 lines where a shell ran
  `claude` and the reader said no. 3,000 grammar-built `case` statements → 0 such misses;
  of the 865 valid ones that run no Claude Code, iteration 3 refused 145 and this round 0.
- bash's `for ((;;))` (a `;;` outside a `case`) and `;&` / `;;&`: no miss in 17 hand-made
  lines.
- Crash fuzz of `_claude_check_leaf` (4 minutes, about 14 million readings over shell
  punctuation, `${`, `case`, `;;`, launchers, plus 5,000-deep `${`, 3,000-deep nested `case`,
  2,000-deep `"${`): no exception.

### 4. A NUL in an operator `allowRead` refused every claude leaf

`Path.resolve()` raises `ValueError` for a NUL (and `UnicodeEncodeError`, a `ValueError`,
for a lone surrogate). Both reach `_spellings`, which catches only `OSError` /
`RuntimeError`. Fix in `_operator_read_denies`:
- an `allowRead` entry whose check raises `ValueError` is dropped into `dropped` and named on
  stderr (`leaves.py:3700-3711`; the stderr text now lists "no path a disk can hold",
  `:3718`);
- the same error on a `denyRead` path (it hit the same `_spellings` call when building the
  anchors) now skips that path as an anchor (`:3690-3695`). The deny itself is still carried
  as the operator wrote it.

Test: `test_the_operators_own_read_denies_ride_into_the_seed` gains a NUL `denyRead` and a NUL
`allowRead` (`test_driver_slice.py:2474-2486`): the seed is written, the NUL allow is
dropped and named, the ordinary allow is kept.

Docs: the refusal list and the shell-reading paragraph in docs 05 (`docs/05-check.md:862-877`,
`:922-931`), the trust-boundary sentence that told operators to leave the variable unset
(`:951-954`), the NUL drop (`:967`), the troubleshooting entry
(`docs/11-troubleshooting.md:162-168`) and the template comment (`template/pdca.toml.jinja:878`).

## Decisions a human should check

1. **Any non-empty `CLAUDE_CODE_RESTRICTED` is refused**, as the sign-off said, including
   `0` and `false`, which the CLI reads as off. Fails closed.
2. **An inherited value refuses every claude Check leaf, even one whose command clears it**
   (`env -u CLAUDE_CODE_RESTRICTED`, `env -i`). Tracking the environment a launcher builds
   was more than the sign-off asked; docs 05 says to unset it for the flow (`:951-954`).
3. **One more way the CLI drops the seed is not handled.** The same loader also empties the
   sources when `vD()` holds: `CLAUDE_CODE_REMOTE=true`, `CLAUDE_CODE_ENVIRONMENT_KIND=byoc`,
   `CLAUDE_CODE_REMOTE_ENVIRONMENT_TYPE=self_hosted` and
   `CLAUDE_CODE_REMOTE_SESSION_ORIGIN=review`, all four together. These look like the
   vendor's hosted-session internals, so I left them out; checking them would be about 3
   lines in the same place as the `CLAUDE_CODE_RESTRICTED` check if you want it.
   `--bare` and `--safe-mode` do not drop settings files (per `--help`), so they stay allowed.
4. **The wrap is one helper, not two copies.** `_read_check_leaf` wraps the
   `_claude_check_leaf` call, and both sites call it inside their existing `try`. Same
   effect as writing the try/except at each site.
5. **`case` patterns the reader still takes as commands** (false refusals, fail closed): a
   `case` after `time` or inside `function f { … }` (neither is in the reserved-word list),
   `case WORD` with a newline before `in`, and bash extglob patterns (`@(a|b)`).
6. **A NUL `denyRead` path is still carried into the seed**, as the operator's own deny. It
   names nothing on disk. What Claude Code does with a NUL inside a `denyRead` path when it
   builds the sandbox is untested here; the operator's own sessions get the same entry.
7. Carried from iteration 3 and unchanged: `_CLAUDE_NO_VALUE` vendor data; every `--` before
   the flag refused; every shell `-c` under `family = "claude"` refused; `su -c` and
   launchers the harness does not know are not read (the trust boundary in docs 05);
   `[families.claude] settings_scope_argv` overrides are forced to the built-in flag, not
   refused; no render-time test for `other`; the operator-deny carry-over is on the Check
   seed only; `doctor._sandbox_expected` still expects bwrap/socat only with an exemption
   (#917); `_carry_operator_denies` still recomputes `_credential_homes()`.

## Rejected alternatives (with the cost)

- **Discard the words before any unmatched `)`, and nothing else** (1 changed line, at the
  `)` branch). This fixes `;; claude)` and a `claude)` on its own line, but not `(claude)`,
  which is the shape the reviewer reported (`leaves.py:4035` in v3), nor `claude|opus)`
  after `;;`. Rejected: it does not fix the reported defect.
- **Detect `case WORD in` without the quoting, position and redirection checks** (saves the
  `lead` state, about 4 lines). It opens a real hole: the shells run the subshell in `"case"
  x in\n(claude -p)` and `>/dev/null case x in\n(claude -p)`, and that reading would drop it as
  a pattern. Mutations M1 and M3 below show the test rows catch exactly this.
- **Count open `case` statements so `;;` only counts inside one** (+4 lines). Not needed: a
  stray `;;` is a syntax error that stops bash, dash and busybox sh at that line.
- **Depth check written inline in `dollar`** (+6 lines, a copy of the 6 in `nested`) instead
  of the shared `deeper()` (+5 net). Chose one check for both.
- **The adversary's "refuse any no-family `sh -c` line that mentions `claude`"** would let
  `_ShellLine` go (about 200 lines), but it brings back the false refusals (`echo claude`)
  that round 2 rejected, and it is the opposite of sign-off item 3. It is a scope call, not
  build work, so I left it.

## Refuting my own test

- **(a) Genuine red?** Yes, against both the base and iteration 3.
  - The C4 runner (`engine/scripts/run-verify.sh`, run with `timeout`) reverts the
    production hunks to the base and re-runs `template/tests/test_driver_slice.py`. Green leg:
    `Ran 117 tests … OK`. Red leg: `Ran 117 tests … FAILED (failures=152, errors=1)`, no load
    failure. Result: `PDCA-EVIDENCE: C4 PASS` (log: `results/issue_936/.c4-local.log`).
  - The one error is the cannot-read test: `_ShellLine` does not exist on the base.
  - In the main refusal test, 132 sub-cases fail on the base: all 44 refused rows and all 21
    confined rows at both sites, plus the inherited `CLAUDE_CODE_RESTRICTED` row at both.
  - Against iteration 3's `leaves.py` (swapped in from a snapshot, then restored), the new
    rows fail 21 sub-cases: the 4 `CLAUDE_CODE_RESTRICTED` cases and the 3 `case`-label rows
    at both sites, the deep `${` row (RecursionError) at both, the cannot-read test's 4
    sub-cases (RuntimeError out of the site), and the NUL test.
  - Then I broke each new rule on purpose and re-ran the tests (file restored after each).
    All 15 mutations went red, each on the row written for it:
    - M1 a quoted `"case"` opens patterns → the quoted-`case` row;
    - M2 `esac` does not end them → the after-`esac` row;
    - M3 a redirection keeps `case` leading → the redirection row;
    - M4 `|` read as a pipe in a pattern → the `claude|opus` row;
    - M5 the `(` opener read as a subshell → the two `(claude)` rows;
    - M6 no pattern mode after `;;` → the `;;` row;
    - M7 pattern words kept as a command → all three `case`-label rows;
    - M8 an empty `CLAUDE_CODE_RESTRICTED=` refused → its confined row;
    - M9 launcher assignments not read → the three launcher rows;
    - M10 the inherited value not read → the inherited row;
    - M11 no depth on `${` → the deep row (message, not crash);
    - M12 no wrap → the cannot-read row;
    - M13 codex read before its family → the cannot-read codex row;
    - M14 and M15, the NUL catch removed on `allowRead` or on the `denyRead` anchors → the NUL
      test.
- **(b) Production path?** Yes. Every row goes through the real `_run_review_sandboxed` and
  `_run_advisory_sandboxed`, the real `_read_check_leaf` → `_claude_check_leaf` → `_launch` →
  `_ShellLine`, the real seed and the real `_invoke`. Only `progress.run_with_heartbeat` (the
  process start) is replaced (`_check_site`, `test_driver_slice.py:599-637`). The cannot-read
  test also breaks `_ShellLine.read` on purpose (`:2396-2399`). That is fault injection, like
  the existing seed-write test that breaks `write_text`; the code under test is the sites'
  real refusal path. The NUL test drives the real reviewer site and seed through
  `_capture_sandbox_settings`.
- **(c) Fixture includes the fault?** Yes.
  - The rows carry the exact failing shapes from the sign-off: `env`, `env -S` and `sudo`
    setting `CLAUDE_CODE_RESTRICTED`, and the variable really set in `os.environ` for the
    inherited row.
  - `${` nested 600 deep is the adversary's input (`"${"*600`).
  - The `case` rows are real statements that bash and dash run as stated.
  - The NUL entries are real `\u0000` characters in the operator's `settings.json`.

## Other runs

- T3 (`engine/scripts/run-suite.sh`, final tree): root suite `Ran 52 tests … OK` (render and
  `copier update` cases included), driver suite `Ran 2991 tests … OK (skipped=2)`
  (log: `results/issue_936/.t3-local.log`).
- T2 (`engine/scripts/run-docs-check.sh`): `lint_docs: OK`, 70 pages rendered, link audit OK.
- The target's own docs CI checks (`.github/docs-check/`): `docs_links: 632 relative links …
  0 broken`, `adr_index: 14 ADRs, 0 problems`, the checker tests `Ran 6 … OK`.
- Commit-readiness: `git diff --check` is clean and no added line is over 100 characters.
  The target has no git hooks, no pre-commit config and no Python formatter, and its CI runs
  no Python linter (`.github/workflows/`). ruff and pyflakes are not installed here; both
  files byte-compile.
- `results/issue_936/test_driver_slice.py` is the final test file, copied byte-for-byte
  from the tree.

## BLOCKING live check — still to do, for sign-off

The human deferred it until these fixes landed. It needs a live Claude Code session under
the vendor sandbox, which only a human runs. The steps are in
`results/issue_936/MANUAL-VERIFICATION.md` (Verdict left blank), updated for this round:
- step 1 now unsets `CLAUDE_CODE_RESTRICTED`;
- step 3 prints the advisory placeholder when the harness refuses the leaf.

Dry run at Do this round, with the model start replaced by a print: one `--setting-sources
project` at the end of `['claude', '-p', '--permission-mode', 'acceptEdits',
'--allowedTools', 'Read,Bash,Grep,Glob', '--setting-sources', 'project', '--output-format',
'stream-json', '--verbose']`, the seed `enabled: True`, `allowUnsandboxedCommands: False`,
`failIfUnavailable: True`, and no grant key.

Host facts, re-measured: `/usr/bin/bwrap` is first on PATH and fails the nested-userns
probe (rc 1); `/usr/local/lib/crpdca/bwrap` passes it (rc 0);
`kernel.apparmor_restrict_unprivileged_userns = 1`; Claude Code 2.1.332;
`CLAUDE_CODE_RESTRICTED` is unset in this session.

No `NEEDS-HUMAN external dependency:` marker: Plan named this host dependency in `External
dependencies`, and the working bwrap is present.

## Warning for THIS instance (pdca-pdca)

Root `pdca.toml` runs two claude Check advisories with no exemption, `adversary` and
`code-review` (`[[leaves.advisory]]`, family `claude`). `[leaves.sandbox]` holds only
`network_access = true` for codex. Once this lands, both advisories are always seeded with
`failIfUnavailable`. On this host they **refuse to start (a `sandbox-empty` placeholder and a
§6 item) unless the flow's PATH has a working bwrap first**, for example a symlink to
`/usr/local/lib/crpdca/bwrap` in a directory before `/usr/bin`.

They are also **refused before spawn if the flow runs with `CLAUDE_CODE_RESTRICTED` set**.
It is not set in this session.

The codex reviewer is unaffected. None of the new refusals applies to their command lines: I
ran both argv, models and efforts through `_read_check_leaf` and got `claude=True`, no
refusal. The confined row at `test_driver_slice.py:2308-2311` is the adversary's exact argv,
model and effort.
