# Result — issue 932 / publisher-grounded-on-no-remote-copy

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: On a REAL spawn through `leaves.run_publish`, a command-mode publisher script runs `git -C "$PDCA_TARGET" remote`, `log --oneline -3`, `diff --stat` and records the results. Each of these holds in its own test cell:
  (a) **The copy.** `PDCA_TARGET` names a disposable LOCAL CLONE of the primary. It is built in a fresh `mkdtemp` directory BESIDE the primary (`dir=primary.parent`, never `/tmp`), named `<primary>.pdca-publish-<pid>-*`, with a marker file written before the clone. It is the leaf's only grant: the real checkout is not admitted. `git remote` prints nothing. HEAD is detached at the commit `publish.cut_base(cfg, d)`'s ref resolves to in the primary, WITHOUT a fetch (the base as last fetched. Commit equality with what publish later builds on is NOT promised: publish fetches again at `publish.py:301` / `:497`). `log` shows that commit with its history, as deep as the primary holds it. `patch.diff` is applied UNCOMMITTED, with every path it ADDS visible in `git diff --stat` (intent-to-add). Identity is pinned as `_reviewer_repo` pins it (`leaves.py:2878-2880`). The holder directory is gone after the leaf returns, including on `KeyboardInterrupt` raised during the clone.
  (b) **Base ref, one cell each:** plain → `<base_remote>/<base>`. Recorded `stack-base` + tip outside merge mode → the tip commit. Stack branch / `Stacks on` → `origin/<branch>`. `Onto branch` → `<remote>/<branch>`. The primary checked out on an unrelated branch where the patch does not apply still gets a copy at the resolved base. Asserted on the copy's HEAD commit, not by calling `publish.cut_base` (absent on `main`).
  (c) **Shallow primary.** With a `git clone --depth 1` primary whose `origin/main` has moved past its local branch, the copy is still built at the resolved commit. (a)'s history clause is relaxed: `log` shows the resolved commit, and the copy may be grafted at it. No deepening is required.
  (d) **Fail closed, never fall back to the real checkout.** `cut_base` returns None, or the ref does not resolve, or the patch does not apply → no grant, `PDCA_TARGET` unset, one stderr note naming the ref. Partial-clone primary (`--filter=blob:none`, `origin/main` moved past the checked-out commit) → either a complete, readable copy at the resolved commit or no copy plus the stderr note. NEVER a copy whose blobs are missing (v6 handed one over: `leaves.py:4794` in the post-image of `results/issue_897/iteration-v6/patch.diff`, not a line on `43b112c`). The fixture must first prove the forbidden state is reachable: the same clone recipe WITHOUT the completeness check yields a copy where `git -C <copy> cat-file -e <blob>` fails for a blob of the resolved commit. Only then does the cell accept either outcome. Target checkout not on disk, or empty `patch.diff` with a real target seeded → no copy, no grant, `PDCA_TARGET` unset.
  (e) **Sweep.** `pdca sweep` removes a marked `.pdca-publish-*` holder whose creator pid is dead, and an empty holder with a dead pid. It leaves a live-pid holder (and counts it), an unmarked non-empty one ("not ours"), and a symlink (never followed).
  (f) **Admission contract, re-pointed.** `test_publish_admits_the_bundles_own_checkout` (`tests/test_leaf_workspace_admission.py:203-211`) asserts the copy, not the checkout. `test_no_spawn_admits_a_directory_nobody_named` (`:387-401`) lets the publisher admit "nothing, or one `<primary>.pdca-publish-*` copy". The other five keep `{target, other}`. `test_no_spawn_admits_a_lane_worktree` (`:370-384`) also calls `_admitted(i)` (`:163-164`, asserts `extra_argv` is not None) on the publisher spawn: it stays green only because the `_bundle` fixture change below gives every bundle a patch that applies to its target, so the publisher gets a copy; a copy path must not contain `worktree.WT_SUFFIX`. Do checks every other test that calls `_admitted` / `_admits_nothing` on a publisher spawn the same way. The six-spawn count (`_drive_all_six`, `:178-190`) stays green. Module docstring (i) (`:26-27`) is rewritten for the publisher.
  (g) **The driver still publishes.** `publish.publish` (now through #915's `_checkout_base`) still commits, pushes and opens the draft PR exactly as today. Every `tests/test_publish_slice.py` path stays green. Child-1's scrub cells stay green.
  Demonstrable by C4-verify on the patch alone.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: 

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — patch adds no new test file — nothing to assert

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 shape: docs lint + site render link audit: pass — docs lint clean, site render + link audit clean
- T2 host CI parity: target docs-check.yml on the pushed tree: pass — host CI parity on the patched tree — docs lint clean, site render + link audit clean
- T3 runtime: render/update-compat + offline driver suites: pass — root suite OK, driver suite OK
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review the publisher’s disposable, remote-free Git copy and the driver’s continued ownership of publishing.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior-art coverage for the sweep CLI help and both sweep docs. The brief records a path-based merged and closed-work search for the core change, and the one-commit review copy has no history to settle those three paths (brief.md:31, template/src/pdca_harness/cli.py:373, docs/07-crosscutting.md:1273, docs/08-command-reference.md:448). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the admission test caught the primary checkout grant and real spawns across all three families had no copy (template/tests/test_leaf_workspace_admission.py:301, template/tests/test_leaf_workspace_admission.py:1887, gate-logs/C4-verify.log:35). |
| C3 Change | PASS | The no-remote grant stays within the publisher grounding and sweep scope. The shared base selector was already in the pre-fix tree, so the driver still uses the same branch-cut rule (template/src/pdca_harness/leaves.py:6923, template/src/pdca_harness/sweep.py:287, template/src/pdca_harness/publish.py:262). |
| C4 Verification (red→green) | PASS | The stashed red leg yielded five expected assertion failures across three selected tests. After restoration, all 129 admission and publish tests passed, consistent with the frozen bundle gate (template/tests/test_leaf_workspace_admission.py:1887, gate-logs/C4-verify.log:13, gate-logs/C4-verify.log:497). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve added paths in the publisher’s diff before relying on it for PR text. A real spawn for a tracked directory replaced by a submodule omitted the added gitlink from plain `git diff --stat` and left the old file’s deletion staged (template/src/pdca_harness/leaves.py:6744, template/src/pdca_harness/leaves.py:6754, template/agents/publisher.md.jinja:69). |
| T1 Structure | PASS | The driver still owns the publish boundary and fixes the leaf’s admission before spawn. The sweep’s marker and liveness checks protect active copies and unrelated sibling directories (template/src/pdca_harness/leaves.py:6929, template/src/pdca_harness/sweep.py:124, template/tests/test_leaf_workspace_admission.py:1553). |
| T2 Shape | PASS | Docs lint, the 72-page site link audit, six checker tests, and the base-revision relative-link and ADR scanners passed independently (.github/workflows/docs-check.yml:40, gate-logs/T2-docs.log:15, gate-logs/host-ci-docs.log:14). |
| T3 Runtime | PASS | The offline suite passed locally with 3,225 tests and two skips. Focused Copier render and publisher tests passed locally, and the frozen gate records five passing prior-release update cases that require tags absent from this checkout (gate-logs/T3-suite.log:67, gate-logs/T3-suite.log:2079). |
| T4 Contribution | N/A | Contribution texts are drafted after Check and the substantive audit reruns at publish (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Decide whether to require native Windows evidence before release. The Windows `git.exe` spawn and cleanup of read-only Git objects have only POSIX and simulated evidence (docs/03-plan.md:623, template/src/pdca_harness/leaves.py:6915). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether removing the checkout grant meets the threat boundary while Bash can still reach the primary, and whether the real local push plus the recording `gh` stand-in suffice for sign-off on the draft request. A live forge was outside the exercised environment (docs/03-plan.md:609, template/tests/test_leaf_workspace_admission.py:1511). |

A real Git-generated patch removed the tracked file `component/source` and added a submodule at `component`. The publisher copy’s plain `git diff --stat` listed only `.gitmodules`. Its `git diff --cached --name-only` listed `component/source`, and `git diff HEAD` showed the old file deletion while omitting the new gitlink. The existing real-spawn test covers fresh submodule adds and commit bumps. The production-path scanner’s frozen output covers newly created test files, and this patch extends an existing one (template/tests/test_leaf_workspace_admission.py:1956, gate-logs/C5-prod-path.log:10).

The partial-clone cell also passed with the negative fixture using production’s `--no-hardlinks` clone option. Real Git proved the copy could lack the resolved commit’s blob, then the production run satisfied the complete-copy-or-no-copy assertion (template/tests/test_leaf_workspace_admission.py:2315, template/src/pdca_harness/leaves.py:6705). The review target matched the supplied patch. Its synthetic base contained `cut_base` and lacked upstream history and release tags. The generated-suite wrapper drops `TMPDIR`; I stopped that invocation and reran the rendered publisher and admission suites with scratch paths inside the review root.

To check Windows, use native Python and Git for Windows in a disposable rendered instance with an accepted bundle and a working patch. Set the command-mode publisher to record `PDCA_TARGET` and run `git -C "$PDCA_TARGET" remote`, `git -C "$PDCA_TARGET" log -1 --oneline`, and `git -C "$PDCA_TARGET" diff --stat` during `pdca publish <accepted-id>`. Have the recorder exit without drafting texts so publishing stops after the leaf. Verify the remote list is empty, the expected ref and patch are readable, and the holder disappears after exit (template/src/pdca_harness/leaves.py:6902, template/src/pdca_harness/leaves.py:6933).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 932, iteration 3 (publisher grounded on a no-remote copy)

**Verdict:** I tried to refute the fix and could not break the core invariant. No input I tried hands the publisher the real checkout or a push-capable remote. Two latent P3 issues remain, and neither needs a rebuild.

**Evidence re-run at `$PDCA_TARGET`** (git 2.53.0, Python 3.14.4):

- The bundle file runs 62 tests: all OK, none skipped. This matches the C4 green leg in `gate-logs/C4-verify.log`, whose red leg fails 39 of them.
- I ran 16 mutations of the production code on a scratch copy. Every guard has a cell that goes red without it:
  - completeness check (`template/src/pdca_harness/leaves.py:6719`): partial-clone cell
  - `--no-hardlinks` (`:6705`), the hard-link guard (`:6514`) and the make-writable fallback: read-only/modes cell
  - marker removed last (`:6566`): partial-removal cell
  - shallow fetch (`:6713`): shallow cell
  - intent-to-add reset, and the submodule stand-in: diff-stat and submodule cells
  - cleanup on Ctrl-C: Ctrl-C cell
  - sweep pid check and sweep marker check (`template/src/pdca_harness/sweep.py:129`): sweep cell
  - falling back to granting the real checkout: 7 cells
  - running git from the copy's directory: version-check cell
- One mutant survived: a bare `"git"` in place of `git_exe` (`leaves.py:6657`). On POSIX it behaves the same, because every step already runs from `workdir` (`:6658`) and Python looks the name up on that PATH from that directory. So no test is weak; the absolute path only matters on Windows.
- The C5 row in `check-gates.json` passes without checking anything ("patch adds no new test file — nothing to assert"). Its claim still holds: `PublisherLeafCopy` never replaces `_invoke` and drives the real `leaves.run_publish`.

**Edge inputs that held** (real `run_publish` spawns, probes in this sandbox):

- A primary that is a linked `git worktree` on another branch: the copy is at `origin/main`, with no remote.
- A patch that force-adds a gitignored path and deletes a submodule and its `.gitmodules`: all four paths show in `git diff --stat`, with the right A/D status.
- A patch that replaces a tracked file with a gitlink: the copy shows `T vendor`, and `git diff` exits 0.
- No import cycle from `sweep` importing `leaves`. `PDCA_TARGET` is set only through the overlay, which is applied after the drop (`leaves.py:597`).

**Findings**

- NEEDS-HUMAN [human] — **P3, latent: on Git 3.0 the submodule stand-in breaks.** Git's 2.51 release notes (`/usr/share/doc/git/RelNotes/2.51.0.adoc:43`) say Git 3.0 makes reftable the default ref format for new repositories.
  - The stand-in is created with no `--ref-format` (`template/src/pdca_harness/leaves.py:6750`). Its HEAD is then set by writing `.git/HEAD` directly (`:6752`), and a reftable repository does not read that file.
  - Tested on git 2.53 with `--ref-format=reftable`: a **bumped** stand-in disappears from `git diff` and `git status`; the `files` one beside it shows `+Subproject commit 1111…`.
  - For an **added** submodule, `git add -N -f` (`:6754`) exits 0, but the leaf's plain `git diff --stat` then fails: `error: 'add-reftable' does not have a commit checked out` / `fatal: cannot hash add-reftable`.
  - So on Git 3.0 the publisher gets a copy whose `git diff` fails or leaves out the bump. `_publisher_copy` never runs `git diff` itself, so nothing catches it. This is the iteration-1 C5 defect coming back.
  - It cannot happen on today's git: the scrub drops `GIT_DEFAULT_REF_FORMAT` (`GIT_` prefix, `leaves.py:6409`) and empties `init.defaultRefFormat`, and a clone of a reftable primary still creates `files` repositories.
  - Fix: add `--ref-format=files` to that `init`, and retry without the flag on a git older than 2.45, which does not know it. A test cell can force the failure with a `git` wrapper that adds `--ref-format=reftable` to `init`.
  - Tagged [human] because the rubric settles a P3 with a follow-up issue.

- NEEDS-HUMAN [human] — **P3, cost: every publish copies the checkout's whole object store.** This came in as the fix for the iteration-2 finding about shared file modes.
  - `--no-hardlinks` (`template/src/pdca_harness/leaves.py:6705`) copies every object file.
  - Measured: a primary with a 200 MiB `.git` gave a 401 MiB copy directory beside the checkout (201 MiB `.git` plus 200 MiB work tree).
  - `git clone --no-checkout --shared` of the same primary gave a 0 MiB `.git`. Its objects are read through an alternates path, not shared files, so neither a chmod by the leaf nor the removal's walk (`:6504`) can reach the checkout's object files. It meets the iteration-2 invariant without the copy.
  - A sparse-checkout primary also gets a full work tree.
  - The repo's own sweep docs cite disk-quota false-reds. On a full disk the copy fails closed (a stderr note, no grounding), so this costs disk, not safety.
  - This is a design trade-off for the human, not a defect.

**Not raised**

- The sweep's pid-reuse and pid-namespace limits: they match the existing overflow-tree sweep, and `_pid_alive` treats anything it cannot classify as alive.
- A race between `lstat` and `chmod` against a background process the leaf leaves running: the threat grade already concedes the leaf can reach the real checkout by path, so a race gains it nothing.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_932 (publisher grounded on a no-remote copy)

Lenses: correctness bugs the patch introduces; reuse, simplification and efficiency. Every line cited is on the patched target at `$PDCA_TARGET`.

**Correctness: no defects found.** I checked these paths and found them sound:
- **Order of steps in `run_publish`.** The old-git refusal runs before anything is built (`template/src/pdca_harness/leaves.py:6904`, the copy is built at `:6923`). The build git is taken from the same `_publisher_gits` lookup that the check asked.
- **Interrupt handling.** `_publisher_copy`'s `finally` with `built=False` removes a half-built copy. `KeyboardInterrupt` passes through, because `except Exception` does not catch it.
- **Removal order.** `_remove_publisher_copy` deletes the marker last (`leaves.py:6551-6576`). `_writable` skips symlinks and files with `st_nlink > 1`, so a file the leaf hardlinks in never gets its mode changed on the checkout's side.
- **Submodule parsing.** The `diff-index -z` output is read in `(meta, path)` pairs. Plumbing does not detect renames, so each record has exactly one path.
- **Sweep.** In `sweep._publisher_copies` (`template/src/pdca_harness/sweep.py:98-139`), the regex accepts only a name with a pid and a suffix. Symlinks and unmarked non-empty directories are left alone. A live pid is counted and kept.
- **Tests.** Every new cell first proves its fixture can reach the forbidden state: the hardlink mode leak, a plain `rmtree` on a read-only tree, the submodule dropping out of `git diff`. C4 is red without the fix (39 failures) and green with it (62 tests, none skipped).

**Reuse / efficiency:**
- NEEDS-HUMAN [human] — `template/src/pdca_harness/leaves.py:6705`: `git clone --no-hardlinks` copies the checkout's whole object store, every pack, into a new directory beside the checkout on every publish. That costs disk and time that grow with the repo's size, for a leaf that only reads one commit and the patch. The hardlink leak it closes (iteration 2's finding) would also be closed by `--shared`, which reads the checkout's objects through `objects/info/alternates` and copies nothing. The copy would share no inodes, so neither a leaf's `chmod` nor `_rmtree_writable`'s `_writable` could reach the checkout's files. The cost of `--shared` is threat-model wording. The copy's config would name the checkout's object directory, which the leaf can already reach by path (as the docs say). A `gc` on the checkout during the session could prune objects the copy depends on. The `rev-list --missing=print` completeness check would still work. The size cost is P3 at most, but switching changes the docs' sentence "copied, not hardlinked" (`docs/03-plan.md:537`) and the claim in `test_a_copy_the_leaf_made_read_only_is_still_removed`, so a human should decide.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/sweep.py:42`: `sweep` now imports all of `leaves` at module load just to read two string constants (`PUBLISH_COPY_INFIX`, `PUBLISH_COPY_MARKER`). `doctor.py` imports `sweep` lazily so that it "stays import-light" (`doctor.py:75`, `:98`, `:702`). It now pulls in the whole `leaves` module and its imports. This is not a cycle, because `leaves` does not import `sweep`. Fix: put the two constants (and maybe `_remove_publisher_copy`) in `sweep` or a small shared module, and have `leaves` import them. Or import `leaves` inside `_publisher_copies` and the cleanup loop. Severity P3.

No other findings.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Confirm prior-art coverage for the sweep CLI help and both sweep docs. The brief records a path-based merged and closed-work search for the core change, and the one-commit review copy has no history to settle those three paths (brief.md:31, template/src/pdca_harness/cli.py:373, docs/07-crosscutting.md:1273, docs/08-command-reference.md:448).
- [x] C5 Causal adequacy — Preserve added paths in the publisher’s diff before relying on it for PR text. A real spawn for a tracked directory replaced by a submodule omitted the added gitlink from plain `git diff --stat` and left the old file’s deletion staged (template/src/pdca_harness/leaves.py:6744, template/src/pdca_harness/leaves.py:6754, template/agents/publisher.md.jinja:69).
- [x] T5 Judgment — Decide whether to require native Windows evidence before release. The Windows `git.exe` spawn and cleanup of read-only Git objects have only POSIX and simulated evidence (docs/03-plan.md:623, template/src/pdca_harness/leaves.py:6915).
- [x] Validation — fitness-to-purpose — Decide whether removing the checkout grant meets the threat boundary while Bash can still reach the primary, and whether the real local push plus the recording `gh` stand-in suffice for sign-off on the draft request. A live forge was outside the exercised environment (docs/03-plan.md:609, template/tests/test_leaf_workspace_admission.py:1511).
- [x] **P3, latent: on Git 3.0 the submodule stand-in breaks.** Git's 2.51 release notes (`/usr/share/doc/git/RelNotes/2.51.0.adoc:43`) say Git 3.0 makes reftable the default ref format for new repositories.
- [x] **P3, cost: every publish copies the checkout's whole object store.** This came in as the fix for the iteration-2 finding about shared file modes.
- [x] `template/src/pdca_harness/leaves.py:6705`: `git clone --no-hardlinks` copies the checkout's whole object store, every pack, into a new directory beside the checkout on every publish. That costs disk and time that grow with the repo's size, for a leaf that only reads one commit and the patch. The hardlink leak it closes (iteration 2's finding) would also be closed by `--shared`, which reads the checkout's objects through `objects/info/alternates` and copies nothing. The copy would share no inodes, so neither a leaf's `chmod` nor `_rmtree_writable`'s `_writable` could reach the checkout's files. The cost of `--shared` is threat-model wording. The copy's config would name the checkout's object directory, which the leaf can already reach by path (as the docs say). A `gc` on the checkout during the session could prune objects the copy depends on. The `rev-list --missing=print` completeness check would still work. The size cost is P3 at most, but switching changes the docs' sentence "copied, not hardlinked" (`docs/03-plan.md:537`) and the claim in `test_a_copy_the_leaf_made_read_only_is_still_removed`, so a human should decide.
- [x] `template/src/pdca_harness/sweep.py:42`: `sweep` now imports all of `leaves` at module load just to read two string constants (`PUBLISH_COPY_INFIX`, `PUBLISH_COPY_MARKER`). `doctor.py` imports `sweep` lazily so that it "stays import-light" (`doctor.py:75`, `:98`, `:702`). It now pulls in the whole `leaves` module and its imports. This is not a cycle, because `leaves` does not import `sweep`. Fix: put the two constants (and maybe `_remove_publisher_copy`) in `sweep` or a small shared module, and have `leaves` import them. Or import `leaves` inside `_publisher_copies` and the cleanup loop. Severity P3.
- [x] **The prerequisite is not done, but the brief treats it as if it were.** `dependency-state.json` gives `"931": {"exists": true, "state": "PLANNED"}`. The brief says "Child-1 **has already** removed the forge/git credentials and transports from the leaf's environment" and "this child sets `PDCA_TARGET` through 931's `drop_env` + overlay". `drop_env` does not appear anywhere under `template/src/pdca_harness/` on the target. The brief also contradicts itself on the base. The **Repo + branch target** is `eduralph/pdca-harness @ main`, but **Citations expected** says to cite on "child-1's accepted result on top of `43b112c`", which does not exist yet. If this runs before 931 is accepted and merged (or stacked through a `Stacks on`), the bundle gets stranded. Do would have to build on a `main` that has no overlay to set `PDCA_TARGET` through. Choose one before sign-off: hold this bundle until 931 lands on `main`, or declare the stack explicitly.
- [x] **I could not check the thread or the human decisions the brief relies on.** This review's inputs contain only `brief.md` and `dependency-state.json`. There is no `notes.json` and no `sources/` directory. So I could not check any of these against a tracker quote: #853's "Done when" line, the "human decision 2026-11-11" to copy #915's hunks byte for byte, the accepted cost of the stale `integrate.same_wave_clash` / #782 references, the v1–v6 history, or `results/issue_897/sources/pr915-publish-hunks.diff`. Before sign-off the human should confirm that the bundle's record actually holds these decisions and that they are not just the planner's summary of them.
- [x] **`leaves.py:4794` does not resolve on the target.** Criterion (d) says "v6 handed one over, `leaves.py:4794`". On the target, `template/src/pdca_harness/leaves.py` has 4707 lines, so `:4794` must be a line in the v6 patch's post-image. Everywhere else the brief cites target lines. Either label this one as `results/issue_897/iteration-v6/patch.diff` or remove it, so Do and the reviewers don't hunt for it in the target.
- [x] **A third admission test will break, and (f) does not list it.** `test_no_spawn_admits_a_lane_worktree` (`tests/test_leaf_workspace_admission.py:370-384`) calls `self._admitted(i)` for **every** spawn, including the publisher. `_admitted` asserts `extra_argv` is not None (`:163-164`). Criterion (d) makes "no copy → no grant" the required result in several cases, including an empty or missing `patch.diff`. In today's fixtures, `_drive_all_six` publishes bundle `16` (`:189`), which `_bundle` (`:127-134`) creates with **no** `patch.diff`. That test only stays green if the planned `_bundle` change ("needs a non-empty patch that applies") gives every bundle a patch that applies to every `_checkout` repo. That change also affects sign-off and Act fixtures. Note that `_frozen` (`:144`) overwrites the patch with the non-applying `--- a/x\n+++ b/x\n`. (f) says "the other five keep `{target, other}`" but names only two tests to re-point. Name `:370-384` too (and `_admits_nothing`/`_admitted` behaviour for the publisher), or state that the `_bundle` patch is what keeps it green.
- [x] **The #915 import also changes the driver's publish path.** The leaf fix only needs a base-ref resolver for `_publisher_copy`. The scope also has `publish.publish` call #915's `_checkout_base` "as in that hunk". That rewires the base selection the driver pushes from, currently inline at `publish.py:261-265`. The only safeguard is (g)'s "stays green", with no new cell. The target already has a near-equivalent resolver: `drift._resolve_base` (`drift.py:49-70`) covers Onto branch → stack branch → `<base_remote>/<base>`, but not the `stack-base-tip` case. The human already accepted the byte-for-byte copy, but should also explicitly accept that publish's push behaviour moves in this bundle, which is a second logical change. The alternative is to import only `cut_base` and leave `publish.publish` alone until #915 merges.
- [x] **One criterion accepts either of two outcomes.** (d)'s partial-clone cell is satisfied by "either a complete, readable copy at the resolved commit or no copy plus the stderr note". A gate can check that, but it cannot tell whether the scoped behaviour ("refuse an incomplete partial-clone copy") is implemented or whether the copy simply failed for some unrelated reason. Require the cell to also assert that the forbidden state can actually occur: a copy with missing blobs must be producible without the refusal, as the brief's own **Falsifiability** line asks for ("Every cell first proves its fixture can produce the forbidden outcome").
- [x] size backstop — this slice is behaving oversized: patch is 131 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] T5 Judgment — Decide whether sign-off requires confirmation against a live forge — the push reached a real local origin, and draft PR creation was exercised through a recording `gh` stand-in (`template/tests/test_leaf_workspace_admission.py:1503`).
- [x] **The sweep deletes the copy of a publisher leaf that is still running, if its driver was SIGKILLed.** Ownership is the driver's pid only (`sweep.py:133`). The leaf is started with plain `subprocess.run` (`leaves.py:686`) or `progress.run_with_heartbeat` (`leaves.py:708`), with no death signal and no process-group kill, so it outlives a SIGKILLed driver. **Concrete case (probe2.py):** a headless (`interactive=False`) publisher, driver `SIGKILL`ed. The leaf process is still alive, and `sweep.sweep(cfg, [d])` reports `remove 1 orphaned publisher copy tree(s)`. The leaf's next `git -C "$PDCA_TARGET" log` fails with `fatal: cannot change to …` (rc 128), and the leaf keeps drafting texts. `_ensure_texts` (`publish.py:56-60`) later reuses those texts without redrafting them. The test fixture hides this case: its leaf exits as soon as its parent dies (`template/tests/test_leaf_workspace_admission.py:2193`). This matches the brief's (e) rule, "creator pid is dead". The rubric's lock rule says never sweep a tree "another run … still owns". A human should decide whether the driver's pid is enough, or whether the leaf must die with the driver or have its pid recorded in the marker. Impact is low: it needs a SIGKILLed driver plus a sweep while the leaf is still running.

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
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (accepted as known limitation): publisher copy's `git diff --stat` omits the gitlink when a tracked directory is replaced by a submodule (§6 C5).
- Follow-up: pass `--ref-format=files` to the submodule stand-in's `git init` (fallback for git < 2.45) so it survives Git 3.0's reftable default.
- Follow-up: publisher copy duplicates the whole object store per publish (`--no-hardlinks`); weigh `--shared` vs the "copied, not hardlinked" wording.
- Follow-up: `sweep` imports all of `leaves` for two constants; move `PUBLISH_COPY_*` to a light shared spot or import lazily.
- Follow-up: sweep can delete a still-running publisher's copy after a SIGKILLed driver; tie copy ownership to the leaf (pid in marker or die-with-driver).
- Follow-up: native Windows evidence for the publisher copy (git.exe spawn + read-only object cleanup) before release.
