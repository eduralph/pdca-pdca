# Adversarial review — issue 977 (confine-do-builder-to-staging-sandbox)

Scope: `patch.diff` as applied on the target (`b943c1e` = base `0eb5675` + working-tree patch), `brief.md`, `check-gates.json`, `gate-logs/`. All probes ran on a scratch copy of the patched `template/` with the repo's own `_Lane` / `_Fake` fixtures (`template/tests/test_builder_sandbox.py:175-293`), with `TMPDIR` set inside this sandbox. No real Claude calls.

## Refutations that landed

- NEEDS-HUMAN [impl] — **A `../` bundle root drops out of the guard set, so another bundle can be granted by argv and no unconfined line is printed** (P2; violates brief (a) "the whole bundle root when it is configured outside `cfg.root`" and (c) "`--add-dir` covering … a bundle … counts as not confined"). `config.py:721` / `:724` builds `root / "../bundles"` without normalising it. `_inside` (`template/src/pdca_harness/leaves.py:3236`) compares the unnormalised `Path.absolute()` spelling with `is_relative_to`, which is purely lexical, so `/x/instance/../bundles` reads as inside `/x/instance`. `_guarded` (`leaves.py:3246`) then omits the "bundle root" entry, and so does `_builder_fence` (`leaves.py:4009`). I reproduced three effects with `bundle_root = root / "../bundles"`:
  1. The seeded policy has no `Edit(//…/bundles/**)` rule and no `denyWrite` entry for the bundle root. Only this bundle is denied.
  2. A claude builder with argv `claude -p --add-dir <bundle_root>/issue_OTHER` is **launched**. With an absolute bundle root it is refused (`DoRefused`).
  3. A codex builder `codex exec --sandbox workspace-write --add-dir <bundle_root>/issue_OTHER` launches with **no "ran unconfined" line**. With an absolute bundle root it prints one.

  The existing cell `test_a_relocated_bundle_root_is_denied_whole` (`tests/test_builder_sandbox.py:461-469`) only uses an absolute `self.tmp / "bundles"`, so it passes without exercising this spelling. Fix: normalise both sides in `_inside` (`os.path.abspath` / `resolve`), or resolve `bundle_root` in `config.py`. Add a cell for the `../` spelling.

- NEEDS-HUMAN [impl] — **For claude only, a target checkout that contains the instance is granted whole, so Bash can write `<instance>.pdca-do/` and another Do's output directory** (P2/P3). This contradicts `docs/04-do.md:608-609`, which says such a directory is unreachable: "its Bash cannot write there (the sandbox lets Bash write only what it grants)".
  - `_builder_edit_root` refuses a tree that *contains* a guarded path only for non-cwd-discovery families (`leaves.py:3277`). Codex is refused here; claude is not.
  - With `worktree = false`, or when `worktree.ensure` falls back to None, and the instance at `<checkout>/pdca-instance`, the claude builder launches with `--add-dir <checkout>` and `allowWrite` containing `<checkout>` (`leaves.py:4134`, `:4148`). That grant covers the output base `<checkout>/pdca-instance.pdca-do`.
  - Reproduced: an output directory made there after launch (another lane's Do) is in no `denyWrite` entry and no `Edit` deny. `_output_siblings` only lists entries that exist at launch. It is also inside a working directory, so under `acceptEdits` the Edit/Write tools get it as well. A builder could therefore plant `patch.diff` in another lane's staging directory, and that lane's copy-in would bring it in.

  The brief's own (h)2 screen refuses a builder-argv `--add-dir` that covers `cfg.root`, yet the driver issues one itself in this layout. `WithNoWorktree` (`tests/test_builder_sandbox.py:647-675`) covers a target outside the instance and one under it, never one that contains it. Fix: refuse when the edit root contains `_output_base(cfg)` / `cfg.root` for claude too, or deny the output base apart from this Do's own entries.

- NEEDS-HUMAN [impl] — **Pre-launch refusals added by this patch come after Do's first bundle write and after the lane reset** (P3; rubric "Partial state on failure: validate … before the first write"). The ordering in `_do_build_command` is:
  1. `_record_loop_attempt` (`leaves.py:4248`)
  2. `_git_hold_before_do` (`:4253`)
  3. `worktree.ensure` (`:4258`)
  4. the host-probe refusal (`:4114`)

  Reproduced: three runs on a host whose #950 probe fails (`NO_USERNS`) each raise `DoRefused` with no launch. Each still runs `worktree.ensure` once, and together they leave `loop-telemetry.json` with `attempts: 3, iterations_to_pass: 3`, which is the go/no-go metric. A stuck `commondir` hold inflates it in the same way. The patch already applies the right principle to `_builder_argv_hold` ("refused before the lane is reset or an attempt counted", `leaves.py:2542-2544`). The host probe depends only on host and config and can be hoisted next to it, and `_git_hold_before_do` can move above `_record_loop_attempt`. A follow-up issue number would settle this under the rubric's P3 rule.

## Needs a human

- NEEDS-HUMAN [human] — **The only proof that the real sandbox stops a write is the live cell, and no gate ran it.** In the C4 green leg, `test_builder_sandbox` reports `OK (skipped=1)` (`gate-logs/C4-verify.log:25-27`); the skipped test is `RealClaudeSandbox`. Every gated cell asserts the *shape* of the seeded JSON (`allowWrite` / `denyWrite` / `Edit` rules), not that bwrap or Claude Code enforces it. build-notes are withheld from me, so I cannot see whether Do pasted a passing run as brief (g) requires. The sign-off re-run (`cd template && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox.RealClaudeSandbox`) is the deciding evidence. It also does not cover the two holes above: its steps target only this Do's own bundle, with an in-instance bundle root and a sibling target. I did not run it myself because it makes real Claude calls; the verdict on real enforcement stays provisional.

## Attempted and could not refute

- **Red→green.** The C4 red leg fails 83 assertions in the new file (`gate-logs/C4-verify.log:115-607`). They are AssertionErrors, not ImportErrors, as the brief requires. The only new cells that do not go red are the skipped live cell and the two `TheLiveCellIsOptIn` cells, which test the file's own opt-in gate. They drive production through `leaves.do_build` with only `_invoke_leaf_resilient` faked, not through a copy.
- **T3 red is not this diff's.** On a clean export of the unpatched base (`git archive HEAD`), `tests.test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` fails identically (`['PATH'] != []`). The root-suite `test_render_then_slice` failure is the same test inside the rendered copy (`gate-logs/T3-suite.log:1460-1489`). It is a pre-existing, host-dependent red (PATH differs on this host), not a regression.
- **Bypass paths.** The builder has a single launch path (`do_build` → `_do_build_command`), so nothing reaches the builder around `_builder_launch`. Every git call in `worktree.py` goes through `_git` with `_NO_HOOKS` (`worktree.py:79-82`; calls at `:259-587`).
- **Codex argv tricks.** All of these read as unconfined: `-c sandbox_mode="danger-full-access"` beside `--full-auto`, `--sandbox=danger-full-access`, and `-C` / `--cd` / `--add-dir` covering the instance (`families.py` `own_sandbox_on` / `argv_widening`).
- **Claude argv tricks.** `--settings`, `--setting-sources`, `--permission-mode bypassPermissions`, `--mcp-config`, wrappers, `npx`, and covering `--add-dir` (including `=` and multi-value forms) are all refused before launch with an absolute bundle root.
- **Other paths.** `[publisher.checkouts]` paths are `.resolve()`d (`publish.py:649-650`), so the `..` lexical bug above does not reach target or worktree paths.
<!-- pdca:leaf-complete -->
