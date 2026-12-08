# Result — issue 1029 / builder-sandbox-base-no-root-and-git-audit

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: In the gated suite, with a faked builder (`leaves._invoke_leaf_resilient` monkeypatched to record `workdir`, `extra_argv`, `env`) and `driver.advance` from PLANNED:
  - **No worktree, by design** (`worktree.ensure` → None because `cfg.worktree` is off, or because `worktree._target` is None for a non-git target, `worktree.py:356-360`).
    - **Accepted edited tree.** The target checkout path (`publish._checkout_path`, `publish.py:642-650`) is accepted when it is an existing directory outside both `cfg.root` and the bundle, and does not CONTAIN the instance. This holds whether or not it is a git checkout, which preserves the non-git in-place fallback of `docs/04-do.md:300-301`. For a non-claude family it is the `workdir`, granted via the family's grounding flag. One cell for a git target with `cfg.worktree = false`, one for a non-git target directory.
    - **Refused.** Do raises before launch in each of these cases: a target under `cfg.root`; a target path that does not exist; a brief with no `Repo + branch target` (no `repo_spec`, `worktree.py:88-89`); a target that contains the instance (monorepo layout; human ruling: REFUSE). The fake's call count is 0, the bundle stays PLANNED, and the refusal line names the fix (add/fix `Repo + branch target`, clone the target, or move the instance out of it). One cell each. A target-less bundle that used to edit in place at `cfg.root` now refuses. That is intended, and docs 04 says so.
    - In this child, claude keeps its current cwd (`cfg.root`) when the target is accepted. Child-2 moves it.
  - **No worktree, by failure — fail closed.** With `cfg.worktree = true` and a worktree-capable git target (`worktree._target` not None), `worktree.ensure` returns None only when isolation failed: reset/clean failure (`worktree.py:379-382`), `worktree add` failure (`:386-389`), or an exception (`:394-397`). Do then raises before launch for every family. It never edits the primary checkout (#235, `worktree.py:351-354`). Cell: a `.git` target with `ensure` monkeypatched to return None → call count 0, bundle stays PLANNED, and the line names the worktree failure.
  - **Monorepo with a lane.** When the instance lies inside the lane's primary checkout, Do refuses before launch for every family (the v5 probe: `update-ref` on the primary rewrote the instance's `pdca.toml` via publish's `_stash_worktree`).
  - **Pre-Do hold.** Before `worktree.ensure` and before any lane git runs, Do refuses (call count 0) on any of these:
    - a `<common>/commondir`;
    - an existing `worktrees/*` entry whose `commondir` / `gitdir` is wrong, unreadable, or over the read cap;
    - a symlink in a redirect path;
    - a `worktrees/` directory that cannot be listed (fail closed: an injected listing error must NOT read as empty).
  - **Post-build audit.** After the builder stops and before copy-in, Do checks every `worktrees/*` entry's `commondir` / `gitdir` / `config.worktree`, without following links and with capped reads.
    - A new entry is accepted only with the exact bytes `git worktree add` writes (`../..\n`).
    - A wrong, symlinked or oversized redirect refuses copy-in. The symlink refusal names the link's path (JSON-quoted) and `re-create that worktree from its real path`.
    - A `config.worktree` recorded as unreadable or oversized (`"?"`) at launch must still read `"?"` afterwards; it is not skipped.
    - An existing entry whose `config.worktree` goes None → `b""` is accepted.
    - Another lane's legitimate change to its own existing entry (sparse-checkout `config.worktree`) is neither rolled back nor a refusal.
    - A `worktrees/` that cannot be listed after launch refuses copy-in.
  - **`<wt>/.git` restore.** It is recorded before launch and restored, or copy-in is refused, after the build, for every family. A faked builder that rewrites it is caught.
  - **Hooks / fsmonitor (`worktree._git` only).** The target's config sets `core.hooksPath=.husky/_` and `core.fsmonitor=.husky/fsmonitor`. A faked builder plants marker-writing `post-index-change`, `post-checkout`, `reference-transaction` and `fsmonitor` scripts in the lane. The next Do's `worktree.ensure` leaves no marker, because every `worktree._git` call runs with hooks and fsmonitor neutralised.
    - **This is intended for every `worktree._git` caller, the primary checkout included** (`fetch` / `worktree add` at `worktree.py:364-366,386`, and the pinned/overflow worktrees in `leaves.py:5791-5842`). The lane shares the primary's common dir and config, so a primary-only exemption would reopen the channel. Cell: a marker-writing `post-checkout` in the primary's `.git/hooks/` does not run on a fresh `worktree add`.
    - Git LFS content still arrives, because its smudge runs through `filter.lfs.*`, which is not a hook. Only LFS's `post-checkout` lockable-file read-only bit is lost in a driver-made worktree. docs 04 states this.
  - **Unconfined line.** A `generic`-family builder (no sandbox mechanism) prints exactly one stderr line per Do that contains the substring `ran unconfined` and names its family. Child-2/3/4 reuse this line and match on that substring and the family name only.
  - **Old tests.** #976's `test_evidence_provenance.py` and the existing `test_do_confine.py` cells still pass.
- Repo + branch target: eduralph/pdca-harness @ main (main only). Correction at plan review: #976 *was* backported to `release/0.59` (PR #1015, `a381630`), but #950 (PR #1022) is on `main` only, and child-2 (#1030) needs it. Backporting just this base child would ship a split in half, so the whole split stays main-only. A `release/0.59` backport of all four children, if wanted, is a separate decision for the human to confirm at sign-off.
- Scope (one logical fix) / out of scope: 

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: Fixed
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — 1 added driver-suite test(s) import the production package 'pdca_harness'

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 shape: docs lint + site render link audit: pass — docs lint clean, site render + link audit clean
- T2 host CI parity: target docs-check.yml on the pushed tree: pass — host CI parity on the patched tree — docs lint clean, site render + link audit clean
- T3 runtime: render/update-compat + offline driver suites: fail — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review #1029’s change to keep non-Claude builders out of the instance root when Do has no worktree, refuse failed isolation, and protect the driver’s lane Git operations.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior art by affected path before landing. The path-scoped Git search returned only the synthetic base commit, and the frozen evidence contains no merged upstream history or search of closed and rejected work for those paths. |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the focused tests produced 18 assertion failures across 12 tests, including a builder launch after isolation failed and use of the instance as the in-place cwd (`template/tests/test_builder_sandbox.py:289`, `template/tests/test_builder_sandbox.py:362`, `gate-logs/C4-verify.log:969`). |
| C3 Change | FAIL | The brief requires the target cwd and its grounding flag for non-Claude families that have one. Fake Codex and Gemini launches used the target cwd and omitted its grounding grant (`template/src/pdca_harness/leaves.py:4128`, `template/src/pdca_harness/leaves.py:4129`). |
| C4 Verification (red→green) | PASS | All 12 focused tests passed after restoring the patch. The frozen run passed all 56 new tests on the patched tree and recorded 59 base assertion failures in that file (`gate-logs/C4-verify.log:67`, `gate-logs/C4-verify.log:969`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Enforce both boundaries for supported configurations. A configured non-Claude family with cwd discovery still built from the instance root, and removing an existing non-sparse setting from the primary worktree config silently reached BUILT (`template/src/pdca_harness/leaves.py:4106`, `template/src/pdca_harness/leaves.py:3658`, `template/src/pdca_harness/leaves.py:4000`). |
| T1 Structure | PASS | The in-lock hold and post-build audit bracket lane use and copy-in, and sweep shares the hardened Git helper (`template/src/pdca_harness/leaves.py:2567`, `template/src/pdca_harness/leaves.py:4086`, `template/src/pdca_harness/leaves.py:4196`, `template/src/pdca_harness/sweep.py:54`). |
| T2 Shape | PASS | Docs lint and the internal-link audit passed for all 72 locally rendered pages, matching both frozen docs runs (`.github/workflows/docs-check.yml:41`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | NEEDS-HUMAN | Decide whether to require a clean-host suite rerun and native Windows coverage before sign-off. Both frozen T3 failures trace to the same interactive Claude publisher PATH mismatch, the isolated assertion passed on both local trees, and Windows coverage simulated missing POSIX APIs (`gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`, `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_builder_sandbox.py:1033`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The contribution gate runs the substantive audit at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Keep valid linked checkout targets usable. Real Git reported the linked target’s own root with an explicit, valid main-checkout `core.worktree`. Do refused before launching a builder and left the bundle PLANNED (`template/src/pdca_harness/leaves.py:3521`, `template/src/pdca_harness/leaves.py:3813`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that #1029 can land on main ahead of #1030–#1032 with the documented exposure from concurrent builders and shared Git settings. Confirm whether any `release/0.59` backport should be a separate decision for the four-part change (`docs/04-do.md:443`, `docs/04-do.md:570`). |

## Evidence

- The local red→green rerun exercised the edited-tree, refusal, lane launch, and unconfined-diagnostic cases. The frozen C4 log supplies the full two-leg evidence for the metadata and Git hook cases. The older compatibility tests also reported base errors in the frozen run, so the reproduction verdict rests on assertions from the new suite (`gate-logs/C4-verify.log:80`, `gate-logs/C4-verify.log:117`, `gate-logs/C4-verify.log:971`).
- On the patched target, 187 existing regression tests passed, including the provenance and Do confinement suites. Eleven additional focused tests passed, including ordinary concurrent Git worktree operations and fail-closed listing errors. The new suite imports the production package and drives `driver.advance` (`template/tests/test_builder_sandbox.py:52`, `template/tests/test_builder_sandbox.py:186`, `gate-logs/C5-prod-path.log:10`).
- A real Git LFS 3.7.1 check against a local bare remote hydrated the tracked object through the driver’s Git helper. The lockable file was owner-writable in the driver-created lane and read-only in the ordinary Git control (`template/src/pdca_harness/worktree.py:101`, `docs/04-do.md:430`).
- The path-scoped history check used all 12 changed paths from `patch.diff`. `git log --all` yielded only the provided synthetic base, `5ee99cd`. The disposable checkout has only its local main ref and no remote.
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue_1029 (builder-sandbox-base-no-root-and-git-audit)

I could not refute the core fix. The red→green evidence holds, and every hold, audit and hook cell I attacked held up against real git 2.53. Two narrow implementation findings follow; neither blocks the gates.

## Findings

- NEEDS-HUMAN [impl] — **With a lane, a target checkout inside the instance root is accepted, but docs 04 says it is refused.**
  - **Why.** `_target_checkout` runs the "lies inside" check (`_in_place_target`) only when no lane is expected (`template/src/pdca_harness/leaves.py:3332-3333`). `_builder_edit_root` checks one direction only: that the instance is not inside the worktree. It never checks that the worktree is not inside the instance (`template/src/pdca_harness/leaves.py:3347-3352`).
  - **Failing case** (run on the patched tree with the suite's own `_Case` fixture):
    - Set `repo_checkouts = {"org/repo": "vendor/repo"}`. The path is relative, so `publish._checkout_path` resolves it under `cfg.root` (`template/src/pdca_harness/publish.py:646-649`). Put a git clone there and keep `worktree = true`.
    - Result: Do launches the generic builder with `workdir = <root>/vendor/repo.pdca-wt`, which is inside the instance root, and the bundle reaches BUILT.
  - **The docs say otherwise.** `docs/04-do.md:321-326` lists "a target checkout … that lies inside the instance (clone it outside)" under "Refused before launch, for every family", with no worktree qualifier. The next bullet does say "with a worktree or without".
  - **Same gap elsewhere.** The one-way check also lets a mapping under `cfg.bundle_root`, or under a bundle, put the lane (and so a codex cwd) inside it.
  - **Fix.** Either have `_builder_edit_root` also refuse `_inside(wt, protected)` and add a cell for it, or scope the doc bullet to "with no worktree".
  - **Severity.** The brief's criterion only demands the no-worktree case, so P2 or P3 is the human's call. The mismatch between docs and code is real either way.

- NEEDS-HUMAN [impl] — (P3) **A link file that git is in the middle of writing reads as tampering, though a missing one reads as git's own state.**
  - **Why it happens.** Git's `write_file` opens with `O_TRUNC`, then writes. So another lane's `git worktree add`, `move` or `repair` leaves `gitdir`, `commondir` or `<wt>/.git` empty (`b""`) for an instant.
  - **What the production helpers return** (probed on a real worktree):

    | Call | Empty file (`b""`) | Missing file (`None`) |
    |---|---|---|
    | `_backlink(entry, …)` | `"astray"` | `"gone"` |
    | `_commondir_ok(…, missing_ok=True)` | `False` | `True` |
    | `_gitdir_change(new entry, …, None, mine=False)` | `"name"` | `"keep"` |

    The cited lines are `template/src/pdca_harness/leaves.py:3538` (with `_walk` returning None for an empty path at `:3456`), `:3680` and `:3909`.
  - **Effects inside that window:**
    - The pre-Do hold refuses Do (`template/src/pdca_harness/leaves.py:3720-3723`).
    - Copy-in is refused, and `../..` is written into the other lane's half-made git dir (`template/src/pdca_harness/leaves.py:3992`, `:4021`).
    - For another worktree's *recorded* `gitdir` caught mid-`git worktree move`, `_gitdir_change` says "put back". `_put_back`'s rename then replaces git's file with the old path, while git's new path goes to the unlinked inode. That is iteration 1's "the audit undoes a `worktree move` and the sweep orphans it", now possible only inside the race window.
  - **Fix.** In an entry that is not this Do's own, treat an empty link file like a missing one.
  - **Severity.** P3: the window is microseconds wide.

## Attempted, could not refute

- **The red→green evidence.**
  - On the reverted tree, `test_builder_sandbox` fails 59 times (56 tests plus subtests), every one an `AssertionError` and none an `ImportError` (`gate-logs/C4-verify.log:157-971`).
  - I re-ran the module on the patched tree: 56 OK.
  - The cells run `driver.advance` against real git fixtures, with only `_invoke_leaf_resilient` faked (`template/tests/test_builder_sandbox.py:133-158`, `:177-189`). So they exercise production, not a copy.
  - The 3 red-leg errors in edited existing tests (the `edit_root=` TypeError in `test_builder_retry`, the probe file `test_guard_shim` could not find) come from fixtures adapted to the new target rule. No assertion was weakened.
- **An `[include] path=` in `<common>/config.worktree`** pointing at a file that sets `core.worktree` does get past `_moves_work_tree` (`template/src/pdca_harness/leaves.py:3662`). But git 2.53 does not use an included `core.worktree` to find the work tree: `rev-parse --show-toplevel` stays on the checkout, while a literal one moves it. No hole.
- **Relative-path worktrees** (`git worktree add --relative-paths`, `extensions.relativeWorktrees`): `_backlink` returns "back", `_lane_git` finds the lane's own entry, and `_scan_git` passes. No false hold.
- **Hooks that `core.hooksPath=/dev/null` would miss.**
  - Git 2.53 has no config-defined hooks (`git hook` offers only `run`). So `_NO_HOOKS` (`template/src/pdca_harness/worktree.py:87`) covers hooks and fsmonitor.
  - `-c` reaches `worktree add`'s child processes through `GIT_CONFIG_PARAMETERS`, and the primary `post-checkout` cell goes red→green.
- **A late audit across retries.** `_invoke_leaf_resilient` runs no git between attempts (`template/src/pdca_harness/leaves.py:837-950`). Running the audit once, after the last attempt, is therefore not too late.
- **`--work-tree os.path.abspath(repo)`** (`template/src/pdca_harness/worktree.py:101`). Every `_git` caller passes the top of a checkout: `_target` requires `<primary>/.git`, and the lanes are worktree tops. So the primary's `fetch`, `worktree add` and `prune` name the tree they already run in. Using `abspath` also keeps a relative `repo` from being re-read after `-C`.
- **T3 is red.** Its only underlying failure is the publisher `PATH` mismatch in `test_leaf_workspace_admission` (claude, interactive). It also shows up inside `test_render_then_slice` (`gate-logs/T3-suite.log:1466`, `:3495`). The human ruled it a host problem at iteration 2, and this diff does not touch it.

## Not raised (already ruled, or a documented residual)

- **Commands set in `<common>/config` or `config.worktree`** (`filter.*.smudge`, `core.sshCommand`). `docs/04-do.md:439-454` lists them as residuals.
- **A flagged setting left in place.** The audit names a setting in the main checkout's `config.worktree` that is not `core.worktree`, leaves it there, and does not hold the next Do on it. `<common>/config` is not checked at all, so holding on this one file alone would add no protection.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_1029 (builder-sandbox-base-no-root-and-git-audit)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. I ground every citation on `$PDCA_TARGET` (the patched tree). I do not repeat the adequacy questions that belong to the reviewer leaf.

**Verdict: no correctness bug found on either lens. No NEEDS-HUMAN items.** What I checked, and the minor non-blocking notes:

## Verified (no finding)

- **`--work-tree` on every `worktree._git` call** (`template/src/pdca_harness/worktree.py:101`). I ran `git -c core.hooksPath=/dev/null -c core.fsmonitor= -C <repo> --work-tree <abs repo> …` with git 2.53 in a scratch repo. `worktree add --force`, lane `clean -ffdxq`, `reset --hard`, `worktree remove --force`, `prune` and a status from a subdirectory all exit 0. The `.git` and `gitdir` they write are the same as without the flag. Every caller passes a checkout top:
  - the primary, gated by `(primary / ".git").exists()` at `worktree.py:121` and `leaves.py:6703`;
  - a lane, overflow or pinned tree.

  So the flag cannot move a caller's work tree.
- **`sweep._git` now goes through `worktree._git`** (`template/src/pdca_harness/sweep.py:48-54`). The lane `clean` and `reset --hard` stay behind `_registered_worktree` and the lane lock (`sweep.py:333-368`). If a lane's `.git` was redirected, `--work-tree` confines the reset and clean to the lane directory. The bare call let a discovered or redirected repository reach its own work tree. So the change narrows what can go wrong.
- **Refusal ordering and partial state:**
  - The pre-lock checks (`_target_checkout`, `_git_hold_before_do(lane=False)`, `leaves.py:2542-2543`) run before the error log is cleared. A refusal there writes nothing, as the #976 hold does.
  - The in-lock hold, `_builder_edit_root` and `_git_links` all run before `_record_loop_attempt` (`leaves.py:4161`) and before the pre-launch listing. The output directory is dropped on any raise. An isolation failure therefore counts no attempt, and the test cell checks this.
- **`_after_builder` runs in a `finally` around `_invoke_leaf_resilient`** (`leaves.py:4196`) and never raises. The original exception still propagates. The audit verdict reaches `_bring_in(refuse_with=…)` only when `err is None`. The refusal runs after the planted-file take-out and before the `no_patch` branch, so a redirect plus no patch still refuses.
- **The new test file creates real commits** in a real clone with an `origin` (the rubric's "needs real Git history" rule). It imports only `main` symbols. C4 shows it red without the fix and green with it, and C5 shows it runs the production package.
- **T3 (non-gating, red)** has one underlying failure: `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (claude, interactive), a `PATH` mismatch. It appears twice: in the driver suite (`gate-logs/T3-suite.log:1466`, `:3495`) and inside the root suite's rendered run (`test_render_then_slice`, `:83`). The iteration-2 human ruling already classed it as a host problem that fails the same way before the patch. The patch does not touch that test or the publisher env path, so I file nothing.

## Minor, non-blocking (P3 or nit — no NEEDS-HUMAN)

- `template/src/pdca_harness/leaves.py:3349` — a lane worktree is checked only for *holding* a fenced path (`_inside(protected, wt)`), never for *lying inside* one. A target that is under `cfg.root` and gets a lane is accepted. The lane is then `<root>/…/<name>.pdca-wt`, inside the instance (`worktree._wt_dir`, `worktree.py:137-142`), and that becomes a codex or generic builder's cwd. The no-worktree path refuses that layout at `leaves.py:3283-3300`. The brief asks for the refusal only in the no-worktree case. The practical impact is small: codex's writable root is the lane, not the bundles, and generic is unconfined anyway. If anything is done, it should be a follow-up issue, not an in-PR change.
- `template/src/pdca_harness/leaves.py:4061` — the "ran unconfined" line is printed only after the builder stops. That meets "one line per Do". An operator watching a long unconfined build sees nothing until it ends, and a driver killed mid-build never prints it. Printing at launch would tell them sooner. This is a suggestion, not a defect.
- `template/src/pdca_harness/sweep.py:48-54` — `sweep._git` is now a pure pass-through to `worktree._git`. It is fine to keep it as a seam for mocks, but the docstring could just say "see `worktree._git`" rather than restate the hardening.
- `template/src/pdca_harness/leaves.py:3294-3295` — `_inside(target, protected)` is computed twice per fenced label: once in the condition, once for `where`. Each call does two `realpath`s per side, four labels, once per Do. The cost is negligible; this is cosmetic only.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Confirm prior art by affected path before landing. The path-scoped Git search returned only the synthetic base commit, and the frozen evidence contains no merged upstream history or search of closed and rejected work for those paths.
- [x] C5 Causal adequacy — Enforce both boundaries for supported configurations. A configured non-Claude family with cwd discovery still built from the instance root, and removing an existing non-sparse setting from the primary worktree config silently reached BUILT (`template/src/pdca_harness/leaves.py:4106`, `template/src/pdca_harness/leaves.py:3658`, `template/src/pdca_harness/leaves.py:4000`).
- [x] T3 Runtime — Decide whether to require a clean-host suite rerun and native Windows coverage before sign-off. Both frozen T3 failures trace to the same interactive Claude publisher PATH mismatch, the isolated assertion passed on both local trees, and Windows coverage simulated missing POSIX APIs (`gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`, `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_builder_sandbox.py:1033`).
- [x] T5 Judgment — Keep valid linked checkout targets usable. Real Git reported the linked target’s own root with an explicit, valid main-checkout `core.worktree`. Do refused before launching a builder and left the bundle PLANNED (`template/src/pdca_harness/leaves.py:3521`, `template/src/pdca_harness/leaves.py:3813`).
- [x] Validation — fitness-to-purpose — Confirm that #1029 can land on main ahead of #1030–#1032 with the documented exposure from concurrent builders and shared Git settings. Confirm whether any `release/0.59` backport should be a separate decision for the four-part change (`docs/04-do.md:443`, `docs/04-do.md:570`).
- [x] **With a lane, a target checkout inside the instance root is accepted, but docs 04 says it is refused.**
- [x] (P3) **A link file that git is in the middle of writing reads as tampering, though a missing one reads as git's own state.**
- [x] **"No worktree" covers two different cases, and the brief's accept rule turns one of them into a never-mutate violation.** `worktree.ensure` returns None in two kinds of case:
- [x] **"Unresolved target → refuse" is undefined against the code's own notion of "resolved".** `publish._checkout_path` (`publish.py:642-650`) always returns a path, defaulting to the sibling `<root>/../<name>`. `worktree._target` returns None for a *non-git* directory (`worktree.py:91`), which the docs call a supported fallback ("a target that isn't a worktree-capable git checkout falls back to editing in place", `docs/04-do.md:300-301`). The brief does not say whether a non-git target outside `cfg.root` is "resolved/accepted" or "unresolved/refused". It also does not say whether a bundle whose brief has no `Repo + branch target` (no `repo_spec`, `:88-89`) now hard-fails Do. That would regress every target-less instance. Pin both cases in the criterion with one cell each, and update the `docs/04-do.md:300-301` sentence, which the docs bullet does not list.
- [x] **The hooks/fsmonitor goal claims more than the fix covers.** The goal says a lane's metadata cannot become "a code path the driver executes". The fix and its cell only cover `worktree._git` during the next `worktree.ensure`. Other driver git calls run against the same checkouts through raw `subprocess`, not `worktree._git`, and would still run a planted `core.fsmonitor` / hook:
- [x] **Hidden second change: the hooks/fsmonitor fix also changes the shared `worktree._git` for its non-lane callers.** `worktree._git` is also used for the primary checkout's `fetch` / `worktree add` (`worktree.py:364-366,386`) and for the pinned/overflow worktrees in `leaves.py:5791-5842`. Neutralising hooks and fsmonitor for all of them is a behaviour change for operators whose primary repo relies on hooks such as `post-checkout` LFS (`git lfs install` sets hooks that `worktree add` triggers). The "Old tests" bullet does not cover this. Add a cell or a stated decision that primary-checkout hooks being skipped is intended (e.g. LFS smudge still works via filters, not hooks).
- [x] **The Reuse source cannot be found from where Do runs.** The Reuse bullet points Do at `results/issue_977/iteration-v5/patch.diff`. No `results/issue_977/` exists in the target checkout (a Glob for `results/*977*` and `results/issue_977/**` finds nothing). If that file lives only in the harness instance, it sits outside the edited tree that this very change confines the builder to. The brief should give an absolute instance path, or quote the needed symbols. Otherwise the builder must re-derive them, or reach outside its sandbox to read them.
- [x] **The success criterion needs too many cells to pass one review.** The brief claims "one logical fix" but covers six things:
- [x] **No thread record to check the brief against.** `notes.json` and `sources/` are absent from this bundle, and there is no `dependency-state.json`. So the "human ruling: REFUSE" for monorepo, the "v5 probe" evidence, and the claim that #976/#950 are on `main` only (which drives "no `release/0.59` backport") cannot be checked here. A human should confirm the monorepo ruling and the no-backport call at sign-off.
- [x] size backstop — this slice is behaving oversized: patch is 157 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C3 Change — Decide whether to retain the documented custom-family `cwd_discovery=true` behavior in Do. It permits a non-Claude builder to run at the instance root without a worktree, contrary to the brief’s stated boundary (`template/pdca.toml.jinja:719`, `template/src/pdca_harness/leaves.py:3864`, `brief.md:5`).
- [x] T5 Judgment — Complete the prior-art search for the affected paths before sign-off. The path-scoped Git query returned only the synthetic base and the supplied evidence includes no closed or rejected work for those paths (`template/docs/INTEGRATION.md.jinja:83`).
- [x] **The brief's goal that "`worktree._git` cannot be turned into a code path the driver executes" holds for hooks and fsmonitor only, not for commands set in config.**
- [x] **The documented residual "the common dir's own `config` is not checked" (`docs/04-do.md:384-386`) leaves `worktree._git` able to run a builder's command.**

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-11-30

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up issue (from #1029 sign-off, T5): a target that is itself a linked worktree with a valid main-checkout `core.worktree` is falsely refused by the pre-Do hold (`leaves.py:3521`, `:3813`); accept it.
- Follow-up issue (from #1029 sign-off, adversary): with a lane, a target checkout under `cfg.root` (or bundle root) is accepted, contrary to docs/04-do.md:321-326; make `_builder_edit_root` also refuse `_inside(wt, protected)` + cell, or scope the doc.
- Follow-up issue (from #1029 sign-off, adversary P3): an empty (`b""`) link file mid-git-write reads as tampering; treat empty like missing for entries that are not this Do's own (`leaves.py:3538`, `:3680`, `:3909`).
