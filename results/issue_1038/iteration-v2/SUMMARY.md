# Result — issue 1038 / unconfined-builder-sibling-bundle-forgery

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: A Do builder that runs unconfined can write a forged set into ANOTHER bundle under the bundle root, or change the Plan/driver files there, and nothing notices. "Unconfined" means the Do prints the `ran unconfined` line: the `generic` family, `[leaves.builder] sandbox = false`, or any sandbox gap (`template/src/pdca_harness/leaves.py:6091`, main `7bd3061`). Re-verified at Plan on a clean `origin/main` snapshot with the #1029 fixture (generic family): a builder that writes `patch.diff`, a passing `check-gates.json` and an accepted `SUMMARY.md` into a sibling PLANNED bundle, and creates a new `issue_999/`, gets its own Do accepted (own bundle BUILT, no refusal). The sibling now reads **COMPLETE**, and no stderr line names it. Such a sibling is never rebuilt, so its own #976 checks never run. The same reach lets a builder append to a sibling's `plan-advisory-cleared.json` (hiding a §6 finding from C6), rewrite `notes.json` so an UNPLANNED sibling reads RESOLVED, or reset `auto-iterate.json`. #920 guards only the builder's OWN bundle, and #977's children close this only for a CONFINED builder. docs 04 names the residual (`docs/04-do.md:915-918`, "the unconfined cases are #1038's").
- Success criterion: In the new `template/tests/test_unconfined_sibling_bundles.py` (fixture as `test_builder_sandbox.py`'s `_Case`: generic family, so unconfined; builder faked via `leaves._invoke_leaf_resilient`; each Do one `driver.advance` from PLANNED):
  - (a) A builder that plants `patch.diff` + passing `check-gates.json` + accepted `SUMMARY.md` into a sibling PLANNED bundle gets this Do refused (`DoRefused`): this bundle reads PLANNED with no `patch.diff` copied in. Stderr names the sibling bundle, says its state must not be trusted, and says to run unconfined builders serially (`[driver].lanes = 1`), since a concurrent legitimate write refuses the same way. The `Do refused` line does NOT use the git-redirect wording ("what tells git where a repository and its settings are"); see Design §4. The sibling's files are left exactly as the builder left them: no undo, no driver write there.
  - (b) A builder that appends to a sibling's pre-existing `plan-advisory-cleared.json`, or deletes a sibling's `notes.json`, is refused and the sibling is named.
  - (c) A builder that creates a new bundle directory (`results/issue_N/` with a brief) or a new archived one (`results/completed/issue_N/`) is refused and the new directory is named.
  - (d) A builder that replaces a sibling bundle directory with a symlink, or moves a sibling away, is refused and named. The driver recreates nothing (`cleanup.py:595-601` shadowing).
  - (e) A builder that touches nothing outside its own bundle builds as today (BUILT, no extra line). So does a bundle root holding an unreadable sibling (mode 000) that the builder did not touch, so one unreadable sibling never blocks every Do.
  - (f) The check also runs before a retry is spawned: a first attempt that plants into a sibling and fails is refused with no second attempt.
  - (h) A builder whose ONLY attempt plants into a sibling and then fails still names the sibling on stderr. Two legs, using `test_evidence_provenance.py`'s `_Fake` shapes. In the first, the faked wrapper returns `leaves.LeafError(1, …, produced=True)` (`result=`, as at `test_evidence_provenance.py:280`). In the second, it raises (`raise_=RuntimeError(…)`). In both, the builder's own error still propagates as today (not replaced by `DoRefused`), this bundle reads PLANNED with no `patch.diff`, and the sibling line is on stderr. That line must therefore be printed INSIDE the check, where `_git_redirects`' `fix()` lines are printed, because these paths discard `_after_builder`'s return value (`leaves.py:6520-6529`, `:6555-6561`).
  - (g) The existing `test_builder_sandbox`, `test_evidence_provenance` and confined-family suites stay green.

  With the production change reverted, (a)–(d), (f) and (h) fail. (a) was verified at Plan: own BUILT, sibling COMPLETE, not named.
- Repo + branch target: eduralph/pdca-harness @ main   (main only for this cycle. The residual exists on `release/0.59` too, where every builder is effectively unconfined, but this builds on #920 / #1029 / #1089, which are not on 0.59. Any backport rides with those.)
- Scope (one logical fix) / out of scope: For a Do whose builder ran unconfined, detect any change made under the bundle root outside this Do's own bundle between launch and the builder's stop (and before each retry). Refuse that Do and name every changed bundle path. Never write into, undo or recreate anything in another bundle. Update docs 04's residual section to say what is now detected and what is not. / out of scope:
  - any undo or put-back in another bundle;
  - a hold marker or new state that makes a changed sibling read held (option B, ruled out at Plan);
  - refusing unconfined Do by default (option C, ruled out at Plan);
  - drive-claim semantics (`drive_claim.held`, which a builder can flock): under this ruling claims are irrelevant, because nothing is undone;
  - writes outside the bundle root (instance files, `process/`, the target checkout; #1029 / #977's);
  - the builder's own bundle (#920 / #976);
  - confined builders (no walk at all);
  - the sizer (#918).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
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
- T3 runtime: render/update-compat + offline driver suites: pass — root suite OK, driver suite OK
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review issue #1038’s fix for detecting changes an unconfined Do builder makes to sibling bundles and refusing that Do without undoing sibling changes.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Option A sets a falsifiable contract for normal completion, retries, and builder errors. Affected-path history and the closed work named in Plan did not turn up an equivalent sibling audit (`docs/04-do.md:984`). |
| C2 Reproduction (red pre-fix) | PASS | With the production hunk stashed, the primary regression failed because Do returned without `DoRefused`. The new module produced 20 assertion failures in 23 tests, not an import or setup failure (`template/tests/test_unconfined_sibling_bundles.py:321`). |
| C3 Change | NEEDS-HUMAN | Decide whether to narrow the guarantee to hosts with reliable metadata change times and builders with the driver’s access rights. The Windows install is documented, but its creation-time metadata does not establish that a sibling is unchanged, and the patch introduces an elevated-builder exception beyond the two Plan residuals (`template/README.md.jinja:21`, `template/src/pdca_harness/leaves.py:4636`, `docs/04-do.md:1006`). |
| C4 Verification (red→green) | PASS | Restoring the production hunk made all 23 new tests green on the same host. All 73 existing builder-sandbox tests passed locally after restoration, matching both-leg frozen evidence (`template/tests/test_unconfined_sibling_bundles.py:261`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:353`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the audit refuse when directory identity changes during a walk. Injecting a root-chain change while the scan ran yielded `[]` and no warning, so an observation no longer anchored to the launch tree can count as checked (`template/src/pdca_harness/leaves.py:6843`, `template/src/pdca_harness/leaves.py:6767`). |
| T1 Structure | PASS | The retry and copy-in decisions remain deterministic, the confined path skips the audit, and the added test drives the production driver rather than a copy. The production-import scanner confirmed that separately (`template/src/pdca_harness/leaves.py:7227`, `template/src/pdca_harness/leaves.py:7287`, `template/tests/test_unconfined_sibling_bundles.py:253`, `gate-logs/C5-prod-path.log:10`). |
| T2 Shape | PASS | Reran docs lint, the 76-page render and internal-link audit, and the host workflow’s checker tests and base checkers. All passed (`.github/workflows/docs-check.yml:41`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | The frozen run passed 52 root tests including release update compatibility and 3,882 offline driver tests with four skips. The local suite failure also occurs on the base and is a host setup issue (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:83`, `gate-logs/T3-suite.log:3870`). |
| T4 Contribution | N/A | The contribution artifacts are intentionally absent at Check. The gate ran, deferred the substantive audit, and reruns it at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether documentation is enough for users of parallel unconfined Do. Legitimate writes in other lanes can repeatedly refuse the whole wave until `max_passes`, and the CLI and environment can override the serialized config (`docs/04-do.md:1011`, `template/src/pdca_harness/config.py:750`, `template/src/pdca_harness/cli.py:188`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether reporting without changing sibling state is enough protection. A named sibling can still look `COMPLETE` until a human checks it, and there is no report for late writes or a driver killed before the check (`docs/04-do.md:1009`, `docs/04-do.md:1017`). |

Review evidence

- **Directory identity.** Fault injection changed the reported root and parent identities while the walk was in progress. The comparator only read the original identities, returned no changed paths, and printed nothing. Hold the traversal to the verified directory identities and treat drift as not checked. The shipped root-swap regression changes the root before the check starts, so it does not cover this case (`template/src/pdca_harness/leaves.py:6843`, `template/tests/test_unconfined_sibling_bundles.py:553`).
- **Host scope.** The same-size, same-mtime test passed on Linux. Native Windows was not exercised, and Python 3.12 reports creation time in this field on Windows. To check native parity, set `$env:PYTHONPATH = 'src'` in PowerShell, then run from `template` with `py -3.12 -m unittest discover -s tests -p test_unconfined_sibling_bundles.py -k test_a_rewrite_that_keeps_size_and_mtime_is_named`. It must refuse Do and name the sibling. An unsupported-host or fixture error is not evidence of parity (`template/tests/test_unconfined_sibling_bundles.py:370`). [Python 3.12 stat documentation](https://docs.python.org/3.12/library/os.html#os.stat_result.st_ctime_ns)
- **Prior art and stack.** Checked recent merged history on `main` and the frozen base by each of the four affected paths. Checked the changed-file lists for the closed-unmerged PRs identified in Plan (#1088, #967, #600, #599, #598). None was an equivalent sibling audit. The frozen base contains the #1089 implementation and the disposable target matched the patch, so the stack was exercised. The prerequisite is still open upstream, so preserve the agreed landing order. [Prerequisite PR #1123](https://github.com/eduralph/pdca-harness/pull/1123)
- **Local runtime caveat.** The 48 provenance tests passed, and the 142 family sandbox tests passed with two skips. The full local driver suite and the freshly rendered suite both reached the same failure in the optional real bubblewrap test. The sandbox reports both the installed copy and its directory as UID 65534, while the trust rule requires UID 0. I stashed the production hunk and reran that test on the base, where it failed the same way. The disposable checkout also has no release tags, so the local update fixture skipped. The frozen T3 log shows the update tests actually running and passing in the gate environment (`template/src/pdca_harness/leaves.py:673`, `template/tests/test_leaf_sandbox_install.py:1295`, `gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:3872`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue_1038 (unconfined builder, sibling-bundle forgery)

**Evidence: could not refute.** I reproduced red→green myself on a copy of `$PDCA_TARGET`. With the
`leaves.py` hunk reverted, 20 of the 23 cells in `template/tests/test_unconfined_sibling_bundles.py`
fail on assertions; the 3 "control" cells pass. With the hunk in place, all 23 pass. This matches
`gate-logs/C4-verify.log`. The cells go through the real `driver.advance`, and for (f) the real retry
wrapper with only `leaves._invoke` faked. Faults are injected only into `os.lstat` and `os.scandir`.
None of the assertions is a tautology. The ctime cell would fail without ctime, because a rewrite with
`O_TRUNC` leaves the directory's mtime alone. The gaps I found are inputs the cells don't try.

- NEEDS-HUMAN [human] — **A symlinked `completed/`, or a sibling bundle that is a symlink to a
  directory outside the root, is never walked, so a forgery through it goes unseen.**
  `template/src/pdca_harness/leaves.py:6779-6785` records a link by `lstat` and only goes into
  `S_ISDIR` entries. But the rest of the harness reads these links as bundles:
  - `template/src/pdca_harness/flow.py:5382` and `template/src/pdca_harness/cleanup.py:604-606` use
    `glob(...)` with `is_dir()`, which follows links.
  - `Config.find_bundle` (`template/src/pdca_harness/config.py:561`) resolves
    `bundle_root/completed/issue_N` through the link.
  - `template/src/pdca_harness/drive_claim.py:38-40` treats "a symlinked alias of a bundle" as a
    supported shape.

  I reproduced two cases with the module's own `_Case`. First, `results/completed -> <other disk>`,
  with the builder making `issue_998/` (brief + forged set) in the link target. Second,
  `results/issue_SIB1 -> <dir elsewhere>`, with the builder running `_forge` in the target. In both,
  the Do reads **BUILT**, the forged bundle reads **COMPLETE** through the bundle root, and stderr has
  no "must not be trusted" line.

  This breaks brief (c) ("a new archived one (`results/completed/issue_N/`) is refused") for that
  layout. It also contradicts `docs/04-do.md:988-993` ("the archived ones under `completed/` … at any
  depth"). The brief disagrees with itself here. Design §2 says "without following links", but the
  fail-closed rule says anything "the driver cannot show identical to launch counts as changed". A
  human has to choose one of three ways forward:
  1. Walk a directory link's target, with its own chain check.
  2. Refuse at launch, as the patch already does for a directory that can be searched but not listed.
  3. Accept the gap and document it in docs 04.
- NEEDS-HUMAN [impl] — **A configured `bundle_root` with `..` after a symlink makes the check
  silently walk a different directory, and the Do is accepted.**
  - `template/src/pdca_harness/leaves.py:6798` builds the root with `os.path.abspath`, which drops
    `..` as text before any symlink is resolved.
  - `template/src/pdca_harness/config.py:741-744` joins `bundle_root` (or `PDCA_BUNDLE_ROOT`) onto the
    instance root without resolving it.
  - If the walked path does not exist, `_sibling_walk` returns `None`
    (`template/src/pdca_harness/leaves.py:6749-6752`).
  - The record accepts that, because the gap check only fires `if ids is not None` (`:6806`).
  - The compare then sees `None == None` (`:6849`) and checks nothing.

  Reproduced case: the instance is reached through `alias -> real/inst`, with
  `bundle_root = alias/../results`. The kernel resolves this to `real/results`, while `abspath` gives
  `<tmp>/results`, which does not exist. The builder forges the sibling: own Do **BUILT**, sibling
  **COMPLETE**, no line.

  The Do's own bundle `d` existing under the root is the premise of the whole check. So the fix should:
  - not collapse `..` as text;
  - refuse at record time when the walked root does not stand, or when `own is None`, while `d` exists.

  Add a cell for this case.
- NEEDS-HUMAN [impl] — **Nothing pins "confined Do → no walk"**, the first row of the brief's Cases.
  This instance relies on it: it is a confined claude builder with `lanes = 2`, and the brief says it
  "never walks". I mutated `template/src/pdca_harness/leaves.py:7227` to
  `watch = _sibling_record(d, cfg)`, so every Do walks. The full offline driver suite still passed:
  3882 tests, and the only 2 failures were `test_settings_permissions` missing `.claude/settings.json`
  in my partial copy, which also fails without the mutation. A regression there would refuse every
  confined Do on parallel lanes, and no test would catch it. The rubric says "a test must be able to
  fail". Add a cell where a confined family (as in `test_builder_sandbox_claude.py`) changes a sibling
  during the Do, and assert BUILT with no "must not be trusted" line.
- I tried the following attacks and could not refute the fix:
  - **Same size and mtime after a rewrite:** ctime still catches it
    (`template/src/pdca_harness/leaves.py:4636`).
  - **Hard link, or a swap through the own bundle's path:** the link count, the rename and the
    sibling inode's ctime all move.
  - **FUSE mount over a sibling, or the root swapped for a link:** `st_dev` differs, and the chain
    check (`:6843`) catches the root swap.
  - **A closed sibling reopened, or closed again:** its ctime moves.
  - **Double naming between a retry check and the final check:** `watch=None if outside`
    (`:7347-7348`) prevents it.
  - **(h) paths:** the line is printed inside the check (`:6892-6896`).
  - **Driver writes outside `d` between record and spawn:** none. The output base, the lane record
    and the claims all live outside the root.
  - **`lanes = 1`:** truly serial (`template/src/pdca_harness/flow.py:1020-1042`), so the "run
    serially" advice holds.
  - **Root inside a user namespace changing a file under a `chmod 000` sibling unseen:** real, but
    already disclosed at `docs/04-do.md:1006-1008` and implied by brief (e), so I don't raise it.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue 1038 (unconfined builder, sibling bundles)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Citations point to the patched tree at `$PDCA_TARGET`.

**Verdict: no P1 or P2 correctness defect found.** I traced the comparison logic case by case:
- **Grouping by bundle and status wording** (`template/src/pdca_harness/leaves.py:6862-6897`): handled correctly for a removed `notes.json`, a sibling swapped for a link, a sibling moved into `completed/`, a newly created `completed/`, a directory closed to this user and one opened again.
- **Root chain check**: it uses `_dir_id` (`leaves.py:4645-4659`), which compares only device, inode and type. A new entry under the root is therefore named, not reported as "root not checked".
- **Retry path**: the de-duplication via `outside` / `watch=None if outside else watch` (`leaves.py:7287-7292`, `:7347-7348`) is correct.
- **Builder that failed or raised**: still named, because the line is printed inside `_siblings_changed`, which `_after_builder`'s `finally` reaches.
- **Gates**: C4 is red before the fix (20 of 23 cells fail; only the 3 control cells pass) and green after it, and the cells assert on bundle files, state and stderr text.
- **Driver writes**: no driver write between `_sibling_record` (`leaves.py:7227`) and the compare lands under the bundle root outside this bundle. The output directory sits beside the instance (`leaves.py:3384-3387`), claims live under `process_dir`, and the lane launch record sits beside the lane.

Findings (all low severity):

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:6760-6773` (P3). A harmless race at launch refuses the Do with misleading advice.
  - **What happens:** the walk lists a directory, then probes it (`_closed`, `scandir`). If the directory is removed or renamed between those two steps, `FileNotFoundError` becomes `_Unwalked`. `_sibling_record` (`:6808-6816`) then refuses the Do before launch with "could not be searched ([Errno 2] …)" and the advice "`chmod u+r`".
  - **Why it is wrong:** the docstring at `:6748` says "Only an entry gone between its listing and its `lstat` is taken as not there". The code honours that for the `lstat` (`:6780`) but not for the directory's own probe or listing.
  - **Fix:** on `FileNotFoundError` / `NotADirectoryError` for `here`, drop `ids[rel]` and `continue`. This is still fail-closed: the comparison afterwards reports the entry as gone, made or changed against launch.
  - **Impact:** only reachable when something else writes the bundle root during the launch walk (another lane archiving a bundle, a `pdca signoff`). The Do still refuses, but for the wrong reason and with wrong advice.

- NEEDS-HUMAN [impl] — `template/pdca.toml.jinja:550-551` and `:30-44` (P3, documentation in step). The `sandbox = false` opt-out comment and the `lanes` comment are what an operator reads when choosing these settings. Neither mentions the new behaviour:
  - An unconfined Do is refused when anything else writes the bundle root while it runs.
  - With `lanes > 1` (or `PDCA_LANES` / `--lanes`), a wave can be refused on every pass until `max_passes`.

  Only `docs/04-do.md` and the stderr line carry this. A single comment line at `sandbox = false` pointing to "run serially, `lanes = 1`" would close the gap. No config key changes, so the rubric's template-in-step rule is not strictly triggered, which is why this is advisory only.

- `template/tests/test_unconfined_sibling_bundles.py:460-500` (P3, test gap, optional). No cell pins the brief's first case: a confined Do does no walk and prints no new line. It rests on (g), the existing confined suites staying green. Those would stay green even if a regression started walking for confined builders, as long as nothing under the root changed. A cheap fix: in a confined-family cell, patch `leaves._sibling_record` (or assert no `UNTRUSTED` line when a sibling is touched concurrently). Not tagged NEEDS-HUMAN: it hardens coverage and the brief's acceptance does not depend on it.

Reuse and efficiency: nothing to raise.
- The `_lstat_id` extension (`leaves.py:4622-4636`) is backward compatible: the default `ctime=False, strict=False` leaves existing callers unchanged.
- No existing helper or constant covers `_ARCHIVE_DIR` (`"completed"` is a bare literal elsewhere), so the new constant is not duplication.
- The walk costs one `lstat` per entry plus one per directory (`..` in `_closed`), which matches the brief's cost budget. It runs only for unconfined Dos.

I did not re-raise the brief's own sign-off question: whether documenting the `lanes > 1` false positive is enough. It is already a NEEDS-HUMAN item from Plan.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C3 Change — Decide whether to narrow the guarantee to hosts with reliable metadata change times and builders with the driver’s access rights. The Windows install is documented, but its creation-time metadata does not establish that a sibling is unchanged, and the patch introduces an elevated-builder exception beyond the two Plan residuals (`template/README.md.jinja:21`, `template/src/pdca_harness/leaves.py:4636`, `docs/04-do.md:1006`).
- [ ] C5 Causal adequacy — Make the audit refuse when directory identity changes during a walk. Injecting a root-chain change while the scan ran yielded `[]` and no warning, so an observation no longer anchored to the launch tree can count as checked (`template/src/pdca_harness/leaves.py:6843`, `template/src/pdca_harness/leaves.py:6767`).
- [ ] T5 Judgment — Decide whether documentation is enough for users of parallel unconfined Do. Legitimate writes in other lanes can repeatedly refuse the whole wave until `max_passes`, and the CLI and environment can override the serialized config (`docs/04-do.md:1011`, `template/src/pdca_harness/config.py:750`, `template/src/pdca_harness/cli.py:188`).
- [ ] Validation — fitness-to-purpose — Decide whether reporting without changing sibling state is enough protection. A named sibling can still look `COMPLETE` until a human checks it, and there is no report for late writes or a driver killed before the check (`docs/04-do.md:1009`, `docs/04-do.md:1017`).
- [ ] **A symlinked `completed/`, or a sibling bundle that is a symlink to a directory outside the root, is never walked, so a forgery through it goes unseen.** `template/src/pdca_harness/leaves.py:6779-6785` records a link by `lstat` and only goes into `S_ISDIR` entries. But the rest of the harness reads these links as bundles:
- [ ] **A configured `bundle_root` with `..` after a symlink makes the check silently walk a different directory, and the Do is accepted.**
- [ ] **Nothing pins "confined Do → no walk"**, the first row of the brief's Cases. This instance relies on it: it is a confined claude builder with `lanes = 2`, and the brief says it "never walks". I mutated `template/src/pdca_harness/leaves.py:7227` to `watch = _sibling_record(d, cfg)`, so every Do walks. The full offline driver suite still passed: 3882 tests, and the only 2 failures were `test_settings_permissions` missing `.claude/settings.json` in my partial copy, which also fails without the mutation. A regression there would refuse every confined Do on parallel lanes, and no test would catch it. The rubric says "a test must be able to fail". Add a cell where a confined family (as in `test_builder_sandbox_claude.py`) changes a sibling during the Do, and assert BUILT with no "must not be trusted" line.
- [ ] `template/src/pdca_harness/leaves.py:6760-6773` (P3). A harmless race at launch refuses the Do with misleading advice.
- [ ] `template/pdca.toml.jinja:550-551` and `:30-44` (P3, documentation in step). The `sandbox = false` opt-out comment and the `lanes` comment are what an operator reads when choosing these settings. Neither mentions the new behaviour:
- [ ] **The goal and the Supersedes text claim more than the design detects.** The Goal says "no forged or tampered sibling goes unreported". The new docs bullet says "The forgery is now detected". The walk, however, only runs while the driver is alive, between launch and `_after_builder`. The residuals in the same docs section apply to siblings as well. `docs/04-do.md:919` says: "A process the builder leaves running can plant or change a file after the last check." `docs/04-do.md:920-923` covers a `kill -9` of the driver, after which no check runs. An unconfined builder can fork a background writer that forges a sibling after the final walk, and the Do then reads BUILT with no line printed. The brief's Scope says to "say what is now detected and what is not", but it never names these two gaps. The planner should narrow the Goal to "changes made before the builder's stop is observed" and require the rewritten docs bullet to keep the lingering-process and `kill -9` residuals for siblings explicitly.
- [ ] **With `[driver].lanes > 1`, the "accepted false positive" becomes a refusal every time.** `config.py:314-317` and `:745-751` make in-driver lanes a supported setting. With it, other lanes' Do and Check beats write into sibling bundles while this builder runs. The brief accepts this ("including parallel lanes in the same wave"; Impact) on the grounds that "a refused Do costs a rebuild". In a wave of N ≥ 2 unconfined bundles, though, each rebuild overlaps the other lanes again, so the wave can refuse every time until `max_passes` runs out. For generic-family instances with lanes > 1, that is effectively option C (refuse unconfined Do), which the ruling rejected because it "breaks generic-family instances". No success-criterion cell covers it. The human should decide whether the driver should force lanes = 1 when a wave holds an unconfined builder, exclude paths its own lanes are writing, or leave this as documented behaviour. Whichever is chosen, a criterion cell should pin it down.
- [ ] **Case 48 ("Builder failed, raised, or was interrupted → the check still runs") has no criterion cell, and the code paths don't refuse there.** At the final callsite, `redirects` from `_after_builder` (`leaves.py:6475`) is only used when `err is None` (`:6530-6540`, `refuse_with=why`). When the builder failed (`:6555-6561`) or raised (`:6520-6529`), the builder's own error is re-raised and `redirects` is thrown away. So "refuse this Do and name every changed bundle" can only be met there if the naming line is printed inside the check itself, not through the refusal. Criteria (a)–(d) only use builders that succeed, and (f) only covers the retry halt. A Do could pass (a)–(g) and still say nothing about a sibling forged by a builder whose final attempt failed or was interrupted. Add a cell: a single-attempt builder that plants into a sibling and then exits non-zero (and one that raises) must still name the sibling on stderr.
- [ ] **The plan is anchored on a dependency that is not built yet.** `dependency-state.json` shows 1089 as `"state": "PLANNED"`. The brief tells Do to compare "beside 1089's aliasing check" and to follow "1089's rule". It cites `_after_builder :6079`, `:6419` and `:6475` on main `7bd3061`, which 1089 is said to change too. The ordering is declared correctly, but if 1089 is reworked or rejected, the composition slice points at code that does not exist. Also, the brief's own design (an `lstat` walk that never follows links, Design §2) already avoids aliased chains without 1089, so the dependency seems to be about avoiding textual merge conflicts, not about correctness. The human should confirm whether 1089 is a real prerequisite or only an ordering preference. If it is only ordering, record it as `Conflicts with` / ordering, so a stalled 1089 does not block a sev:critical, P1 fix.
- [ ] **The refusal plumbing is not fixed, and the obvious route mislabels the finding.** `_after_builder` returns `(changed, linked)`, which both callsites turn into git-specific refusal text: "what tells git where a repository and its settings are … changed" (`leaves.py:6487-6489`, `:6535-6538`). The Design says to refuse "the way `_git_redirects`' findings refuse copy-in", but asks for its own wording ("its state must not be trusted", "check it by hand"). Criterion (a) asserts on stderr text, so if Do adds sibling paths to the `changed` list, the refusal will describe a sibling forgery as a git redirect. The brief should say that sibling findings travel on their own channel (a separate return value or a separate `why`) and keep their own refusal text, at both callsites and in the `_RetryHalt` `why` chain.
- [ ] T5 Judgment — Decide whether documenting `[driver].lanes = 1` is enough — two overlapping unconfined lanes both refused on legitimate driver writes in the review run, while both completed Do serially (docs/04-do.md:1003).
- [ ] `template/src/pdca_harness/leaves.py:6718` vs `template/src/pdca_harness/config.py:559-561` (reproduced): **a symlinked `completed/` is never walked, though the harness reads archives through it.**
- [ ] `template/src/pdca_harness/flow.py:1037-1039`: **the brief's own sign-off item, `lanes > 1`.**
- [ ] The brief asks for this decision at sign-off (Cases, `lanes > 1`). With `[driver].lanes > 1` and two or more unconfined bundles in one wave, each Do sees the others' legitimate writes, and the wave is refused on every pass until `max_passes`. The patch documents this, as the ruling decided. It does not enforce `lanes = 1` and does not exclude lane bundles. The docs are at `docs/04-do.md:1004-1008`, and every sibling line carries the advice through `_SIBLINGS_SERIAL` (`leaves.py:6676-6678`). Confirm that documenting it is enough for generic-family instances running at `lanes > 1`.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the audit refuse when directory identity changes during a walk. Injecting a root-chain change while the scan ran yielded `[]` and no warning, so an observation no longer anchored to the launch tree can count as checked (`template/src/pdca_harness/leaves.py:6843`, `template/src/pdca_harness/leaves.py:6767`).; **A configured `bundle_root` with `..` after a symlink makes the check silently walk a different directory, and the Do is accepted.**; **Nothing pins "confined Do → no walk"**, the first row of the brief's Cases. This instance relies on it: it is a confined claude builder with `lanes = 2`, and the brief says it "never walks". I mutated `template/src/pdca_harness/leaves.py:7227` to `watch = _sibling_record(d, cfg)`, so every Do walks. The full offline driver suite still passed: 3882 tests, and the only 2 failures were `test_settings_permissions` missing `.claude/settings.json` in my partial copy, which also fails without the mutation. A regression there would refuse every confined Do on parallel lanes, and no test would catch it. The rubric says "a test must be able to fail". Add a cell where a confined family (as in `test_builder_sandbox_claude.py`) changes a sibling during the Do, and assert BUILT with no "must not be trusted" line.; `template/src/pdca_harness/leaves.py:6760-6773` (P3). A harmless race at launch refuses the Do with misleading advice.; `template/pdca.toml.jinja:550-551` and `:30-44` (P3, documentation in step). The `sandbox = false` opt-out comment and the `lanes` comment are what an operator reads when choosing these settings. Neither mentions the new behaviour:. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
