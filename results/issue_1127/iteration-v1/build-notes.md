# Build notes — issue 1127 / flow-hold-publish-of-do-named-sibling

Target: eduralph/pdca-harness @ main, worktree at bb9d9ec (`origin/main`). All `path:line`
below are in the patched worktree unless marked "base".

## What changed and why

The invariant: a flow run publishes, drafts, folds and merges nothing a Do of that same run
reported as changed (or not checked) outside its own bundle (#1038). Holding it needs two
pieces: the names have to reach the run from every way a Do ends (`leaves.py`), and the run
has to act on them at every boundary (`flow.py`). Either piece alone leaves the criterion red.
The mutation runs below show this.

### 1. A run-scoped channel: `cfg.do_named` (config.py:362-370)

This is a runtime-only `Config` field with `init=False, repr=False, compare=False`, defaulting
to `None`. It copies the existing `defer_settled_rows` precedent at config.py:355-361 (base
config.py:355-361): a flag the wave driver sets around the build band with try/finally, read
deeper in the call chain. It is not a `pdca.toml` key, so `template/pdca.toml.jinja` needs no
change. The rubric's "new config key" rule does not apply, as with `defer_settled_rows`. I
added `from collections.abc import Callable` at config.py:14.

### 2. leaves.py: hand the names over where they are found

- `_hand_named` (leaves.py:7099-7107) calls `cfg.do_named(d, strayed)` when there are names
  and a run listens. Otherwise it does nothing.
- leaves.py:7494 is in `prompt_for`, right after the pre-retry `_after_builder`. This is the
  `_RetryHalt` path, cell (b). Once `outside` is set there, the `finally` calls
  `_after_builder(watch=None)` (base leaves.py:7541-7542), so that path never sees the names
  again. The hand-off has to sit here.
- leaves.py:7557 is in the `finally` right after `redirects = _after_builder(...)`. Every
  other ending goes through it: copy-in refusal (base :7605-7625), a returned builder
  failure (base `raise err` :7642), a raised builder error and an interrupt (base
  `except BaseException` :7590-7600). This is the plumbing cell (c) needs. A filter in
  `flow.py` alone cannot see these names, because the builder's own error carries nothing.

### 3. flow.py: act on the names at every boundary

- `_DoNamed` (flow.py:4510-4549) is the collector. It is lock-guarded because lane threads
  call it (`_run_beat_round_pooled`, flow.py:1016). `covering(d)` says whether bundle `d` is a
  named path or lies under one. It compares both paths as written (`absolute()`) and as
  resolved, and any match counts. If a path cannot be resolved, the bundle counts as covered:
  the brief's rule is "never publish when unclear".
- `_hold_named` (flow.py:4552-4593) holds each bundle of the live drive set that is not yet in
  `published` and is covered by a name. It records the bundle in `held_named` before printing
  its one stderr line. The line says the bundle is not published this run, which Do named it
  and that its state must not be trusted. It says what to do: check it by hand, then
  `pdca publish <id>`. It also says the hold lasts for this run only and that a later
  `pdca flow` or `pdca publish` will publish it (wording at flow.py:4580-4593). In the root
  case the line names the bundle root "as not checked" (flow.py:4578-4580).
- Wave loop (`_drive_and_act`):
  - flow.py:4750-4751 creates the per-run `do_named` and `held_named`.
  - flow.py:5026-5031 sets `cfg.do_named` around `_drive_wave` only, with try/finally,
    restoring the previous value. This is the only place in a flow run where a Do runs
    (`_build_all`, flow.py:4235, base :4192).
  - flow.py:5044: `_hold_named` runs after `_drive_wave` and after split adoption, so an
    adopted child under a named root is held too. It runs before `complete` is computed.
  - flow.py:5046 drops held bundles from `complete`. That one filter keeps them out of the
    draft-texts pre-pass, `publish.publish`, `accepted` (so the stack fold and
    `integrate.unpublished`), merge mode's `attempt`, `wave_of`, the end-of-run no-PR check
    and the late-rewrite check. In none mode the no-PR report therefore never masks the
    hold. Its own line and `holds` entry stand.
  - flow.py:4899 drops held bundles from later waves before `_base_plans` and `_runnable`.
    A named bundle is never built, not just never published. See "Choices" below.
  - flow.py:4919-4923 passes `untrusted=held_named` to `_runnable` and adds `held_named` to
    the condition that builds the conflict map.
  - flow.py:5234 records `holds[id] = "untrusted"` (`UNTRUSTED_HOLD`, flow.py:3219-3223).
    It goes after "base" and "unmerged" (fail closed: a PLANNED held bundle is not an
    unbuilt hold, so it exits 1) and before late rewrites, which outrank every hold, as
    before. Without this entry, a run whose forging Do later rebuilt cleanly would exit 0
    over a held bundle.
- `_runnable` (flow.py:1147, 1276-1282, 1302-1320, 1576-1593):
  - A declared prerequisite in `untrusted`, from any field and in any wave mode (none mode
    included, before `_none_prereqs`), is taken out of `deps` and holds the dependent. The
    dependent gets its own line: "flow: issue_3 held — prerequisite(s) issue_2 named by a Do
    of this run …".
  - A `Conflicts with` partner in `untrusted` holds the bundle too, with its own line.
  - Neither hold is gated on `not dry` or `hold_unmerged`, so it applies under the stub
    publisher and with `--no-publish`, as cell (f) requires.
- docs/04-do.md:1048-1059 amends the #1038 limits (base :1045-1047). It says the run holds
  such bundles for that run only, that a later `pdca flow` or `pdca publish` will publish
  them, and that they must be checked first. It also gives the exit code and the out-of-scope
  cases.

## Choices worth a reviewer's eye

- **A named bundle in a later wave is not built either.** The brief's cell (e) says B "is
  held when its wave reaches publish". I hold it earlier: when the Do names it, it leaves
  every later wave (flow.py:4899). Its line is printed once, then. Reasons:
  - Its brief and files "must not be trusted", so building on them (Do, Check, then asking a
    human to sign off forged work) is the wrong default.
  - The brief's root case asks for every bundle "held for the rest of the run".
  - `held_base` (#738) uses "held" to mean "not driven".

  The mutation run below shows the publish-time filter (flow.py:5046) alone still holds
  cell (e). The early filter is what keeps a root-case later-wave bundle from being built
  (cell d).
- **Same-wave bundles, `lanes > 1`.** A bundle built in the same wave as the forging Do
  finishes its own Do, Check and sign-off in that wave, since `_drive_wave` is not
  interrupted. It is then held from publish. This is the fail-closed behaviour the brief
  accepts.
- **Out-of-batch bundles.** A named path outside the drive set holds nothing in this run,
  because the run never publishes it (brief: out of scope). A dependent's prerequisite
  outside the batch that a Do named is not held by `_runnable`, which keys on the in-run
  `held_named`. In stack or merge mode when not dry, such a prerequisite already waits for a
  merge (#647/#839). In a dry run its dependent may build. This could be a follow-up if
  wanted. I did not widen it because the brief scopes dependents and partners to "in this
  run".

## Alternatives ruled out, with cost

- **Carry the names on `DoRefused`, read them in `flow`.** This does not cover cell (c): the
  builder's own `LeafError` or `RuntimeError` goes on (base leaves.py:7600, :7642), so the
  attribute would have to go on arbitrary exceptions. It also has no channel to the wave
  loop. `_isolate` (flow.py:54-74) swallows the exception inside `_advance_one`
  (flow.py:946-953), under `_beat_sweep_serial` or `_run_beat_round_pooled` (threads), under
  `_build_all` and then `_drive_wave`. Threading a return value up would change 6 function
  signatures and their returns, plus the thread pool's shared state. Roughly 40-60 changed
  lines across flow.py, against 2 lines (`was_named` set/restore) plus the collector here.
- **A module-level registry in leaves.py.** It would need its own run scoping (begin and end
  hooks) to keep names from leaking between runs in one process, such as tests or library
  callers. That is the same try/finally as the cfg field, plus a global. The cfg field
  scopes itself to the `Config` the run was handed.
- **Guarding `publish.publish` for the bundle.** The brief's self-test rules this out: it
  misses the draft-texts pre-pass (flow.py:5061-5073, base :4892-4903), the fold and merge (`accepted`,
  merge mode's `attempt`) and the dependent and partner holds. Mutation 3 below shows the
  `complete` filter alone binds 8 of the 12 cells.
- **Persisting the hold (a marker outside the bundle).** Out of scope per the brief. The
  line and the docs say plainly that a later run will publish the bundle.
  **Human to decide at sign-off whether to file the follow-up** (the brief flags the P1 /
  sev:critical exposure on unattended re-runs).

## Test: template/tests/test_flow_forged_sibling_publish.py (12 cells)

The test drives `flow.flow_ids` offline over a temp instance beside a local git clone
target. The fixture is the same as in `test_unconfined_sibling_bundles.py`. The setup:

- The `generic` family builder, unconfined. The real Do (`driver.advance` →
  `leaves.do_build`) and the real wave loop run.
- The stub publisher, so it is a dry run.
- Only the builder is faked: `leaves._invoke_leaf_resilient`, or for cell (b) only
  `leaves._invoke` so the real retry wrapper runs.
- `publish.draft_texts`, `publish.publish`, `flow._fold_lines` and `merge.merge_wave` are
  replaced by recorders, so the test sees what the run hands each one.
- Imports only `flow, leaves, publish, state, Config, LeafConfig`, which all exist on
  `main`. No new symbol is imported, so the red leg loads.

The cells:

- (a) `RefusedAtCopyIn`: same wave, refused at copy-in. Plus a `--no-publish` cell: the line
  still names B.
- (b) `RefusedBeforeARetry`: the first attempt plants, then a transient failure; refused
  before attempt 2.
- (c) `TheBuilderFailedAfterPlanting`: one sub-cell raises, one returns a failure.
- (d) `TheRootNotChecked`: the root is moved and a link put in its place (the first fixture
  of `WhatCannotBeCheckedAfterwards`), with B forged through the moved path. B and C are
  held, and C, the next wave, is never built.
- (e) `InALaterWave`: B `Conflicts with` A.
- (f) `ADependentOfIt`: C `Depends on` B, in stack, merge and none modes. Plus a cell for a
  `Conflicts with` partner of B.
- (g) `Control`: the same `_forge` bytes are planted into B' after `flow_ids` takes its
  drive set and before the waves start, by a wrapper around `_drive_and_act`. A
  pre-run COMPLETE bundle is skipped as terminal by `flow_ids` (flow.py:5544, base
  :5374), so it would never be published, before or after the fix. A's unconfined builder
  stays inside its bundle and succeeds (real Check, stub sign-off accepts). B' is drafted and
  published, with no hold line and no "must not be trusted" line.

Each held cell checks, through the recorders, that B is not drafted, published, folded or
merged. It also checks one `flow: issue_2 held` line containing: "Do of issue_1", "must not
be trusted", "NOT published this run", "by hand", "`pdca publish 2`", "this run only" and
"a later `pdca flow` or `pdca publish`". And it checks that `holds` names B.

## Refuting my own test (forced)

- **(a) Genuine red? Yes.** I ran `engine/scripts/run-verify.sh` (the C4 gate) on the final
  `patch.diff`, with `PDCA_BUNDLE=$PDCA_DO_OUTPUT` and `PDCA_WORKTREE` set. Green leg:
  `Ran 12 tests … OK`. Red leg, with production hunks reverted: `Ran 12 tests`, 11
  failures. That gave `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Ten red
  cells, the partner cell included, failed on "'2' unexpectedly found in ['2'] : issue_2 was
  published". So `publish.publish(cfg, "2", dry_run=True, …)` was actually reached on the
  red leg, as the brief asked me to confirm. The `--no-publish` cell failed on "want one
  hold line for issue_2". Control (g) was green on both legs. Afterwards the worktree was
  exactly base + `patch.diff` (`git apply --check -R` clean).
- **(b) Production path? Yes.** Real `flow.flow_ids` → `_drive_and_act` → `_drive_wave` →
  `driver.advance` → `leaves.do_build` → `_do_build_launch`. That path runs the real
  `_sibling_record` / `_siblings_changed` and the real `_hand_named`, and the real
  `_hold_named` / `_runnable` decide. Only the model CLI spawn and the publish, fold and
  merge sinks are replaced, and only to record what they are handed.
- **(c) Fixture includes the fault? Yes.** The forged set is really written into
  `results/issue_2/` by A's builder while it runs, after A's launch record. #1038 really
  names it: each cell asserts the `leaves: issue_1 … must not be trusted` line naming B's
  path. The root case really moves the root and puts a link in its place, and the real
  check names it "not checked". The control's B' holds the same bytes.

Mutation runs (`PYTHONPATH=src python3 -m unittest`, from template/, under `timeout`). I ran
them on the 11-cell module, before adding the partner cell. Each removes one piece of the
fix, so each piece has a cell bound to it:

| Removed | Cells red |
|---|---|
| leaves.py:7494 (pre-retry hand-off) | only (b) |
| leaves.py:7557 (`finally` hand-off) | 9 of 11: all but (b) and the control |
| `untrusted=held_named` to `_runnable` | (f) ×3 (dependent built) |
| the later-wave filter, flow.py:4899 | (d) (the root case's next-wave bundle built) |
| the `complete` filter, flow.py:5046 | 8 |

## Gates I ran

- C4 (`engine/scripts/run-verify.sh`): PASS, as above.
- T3 (`engine/scripts/run-suite.sh`, both roots). Driver suite: `Ran 3981 tests`, 1
  failure, 1 error, 19 skipped. Root suite: `Ran 56`, 3 errors. All 5 come from my sandbox,
  not the patch:
  - Root suite, `test_render_then_slice`, `test_render_cli_name` and `test_update_compat`
    setUpClass: `shutil.copytree` of the worktree hits the sandbox's unreadable placeholders
    (`.mcp.json`, `.claude/*`: `PermissionError`).
  - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`:
    socket creation fails with `EPERM`.
  - `test_leaf_sandbox_install…test_real_installed_copy_nests`: the host's bwrap copy is
    not trusted inside my sandbox.

  The last two fail identically on an untouched `git archive HEAD` export of base. Every
  other suite that imports or mocks `flow`, `leaves` or `config` passes, including
  `test_unconfined_sibling_bundles`, `test_flow_*` and `test_builder_sandbox*`. Check's
  own T3 runs outside my sandbox.
- T2 (`engine/scripts/run-docs-check.sh`): docs lint is clean. The site render and link audit
  fail only because my sandbox denies `cdn.jsdelivr.net:443` (a mermaid fetch,
  `URLError: Tunnel connection failed: 403`). That is environmental and unrelated to the
  one-bullet docs addition. Check's own T2 and `host-ci-docs` rows run with network.
- Commit hooks: the target's `.pre-commit-config.yaml` has only the secret guard (gitleaks,
  forbid machine-local files) and no formatter. The patch adds no credentials or local
  files. Every added line is ≤ 100 columns, as in the surrounding code.

## Housekeeping

- `patch.diff.tmp` (empty) in my output directory is a stray from an earlier command. I
  truncated it; it is not one of the three outputs and the driver does not copy it.
