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

Review of #1038, which aims to detect and report sibling-bundle changes made while an unconfined Do builder runs.

| Item | Verdict | Basis |
| ---- | ------- | ----- |
| C1 Spec | PASS | The brief makes refusal, naming, and no sibling writes independently falsifiable, including on retry or builder failure, and separates the #1089 prerequisite from the change (`brief.md:12`, `brief.md:26`). |
| C2 Reproduction (red pre-fix) | PASS | With production stashed, the sibling-forgery regression reached the refusal assertion without a `DoRefused`. The new module ran 51 tests with 45 assertion failures and no import errors (`template/tests/test_unconfined_sibling_bundles.py:390`, `gate-logs/C4-verify.log:180`). |
| C3 Change | NEEDS-HUMAN | Decide whether an unchanged directory symlink should bar every unconfined Do — the brief’s unchanged case normally builds, but a linked `completed/` now refuses before spawn even when nobody writes it (`brief.md:42`, `template/src/pdca_harness/leaves.py:6937`, `template/tests/test_unconfined_sibling_bundles.py:1068`). |
| C4 Verification (red→green) | PASS | Stash rerun reproduced 45 assertion failures on the base, and 136 selected tests passed after restore. The frozen C4 log independently shows the red sibling case and green modules (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:751`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Fix or narrow the end-of-walk guarantee — entries can change between their final read and walk completion, so Do can proceed on a stale observation. The passing race tests introduce the change during the first traversal (`template/src/pdca_harness/leaves.py:6899`, `template/tests/test_unconfined_sibling_bundles.py:786`, `docs/04-do.md:1028`). |
| T1 Structure | PASS | The production-path test drives `driver.advance` and asserts refusal before copy-in, so this is evidence about the deterministic driver rather than a copy of the audit (`template/tests/test_unconfined_sibling_bundles.py:309`, `template/tests/test_unconfined_sibling_bundles.py:327`, `gate-logs/C5-prod-path.log:10`). |
| T2 Shape | PASS | Local docs lint, the 76-page render and internal-link audit, six checker tests, and both base checkers passed. The frozen wrappers corroborate lint and render (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | Frozen evidence shows the prior-release update tests and driver suite ran green (52 root, 3,910 driver with 4 skips). Locally, release tags were absent and the installed `bwrap` trust check failed identically on base and patch, a host caveat (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:3868`, `template/tests/test_leaf_sandbox_install.py:1295`). |
| T4 Contribution | N/A | The PR description is absent by design at Check. The contribution gate owes its substantive verdict at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Clear prior art across the affected paths — Plan records path-specific merged history and closed PRs for `leaves.py` and related code, but the one-commit review snapshot has no remote or closed-PR corpus to settle the full check (`brief.md:64`, `docs/05-check.md:1062`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm warning plus manual review and serial operation is sufficient — a named sibling may still read `COMPLETE`, and concurrent unconfined lanes can exhaust `max_passes` even on legitimate writes (`docs/04-do.md:1042`, `docs/04-do.md:1045`). |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_1038 (iteration 5)

Scope: `patch.diff` against `brief.md` (including the Iteration 4 carry-forward), `check-gates.json` and `gate-logs/`. Every `path:line` below is on the patched tree at `$PDCA_TARGET`.

## What I tried to refute and could not

- **The red→green evidence holds.**
  - `gate-logs/C4-verify.log:30-754` shows 45 of 51 cells in the new module going red with the production change reverted. Each red cell fails on an assertion, not on a load error. The 6 that stay green are the cells marked "control", which is what the brief intends.
  - I re-ran `tests.test_unconfined_sibling_bundles` on the patched tree: 51/51 OK, as uid 1000, so none of the cells that skip as root were skipped.
  - The cells go through `driver.advance`, and faults are injected only at the `os.lstat` / `os.scandir` layer. They exercise the production path, not a copy of it.
- **Both Iteration 4 items are fixed, and their cells can fail.** I mutated a copy of the tree in my sandbox:
  - Dropping the re-read pass at `template/src/pdca_harness/leaves.py:6899-6905` turns 5 cells red: the 4 `AChangeOnceTheWalkReadIt` cells and the matching launch-race cell.
  - Dropping only the root re-read at `:6900` turns 1 red. Dropping only the link re-read at `:6904` turns 1 red.
  - Changing the `_closed` guard at `leaves.py:6744` to `if False:` turns `test_a_sibling_whose_search_is_refused_though_its_mode_allows_it_refuses_before_launch` red. In round 4 that same mutation left every cell green.
- **I found no way to get a forged sibling accepted through the check itself**, by an unprivileged builder, before the final check:
  - chmod 755, then forge, then chmod back to 000 is refused and named, because ctime changes.
  - A rewrite with `utime` putting the mtime back is refused (ctime again).
  - Swapping inodes or reusing an inode is caught (inode and ctime).
  - A write through a link to a file is caught by `_led_to`. A link to a directory is refused before launch.
  - Archiving or making `completed/issue_<own id>` is named as "made".
  - A retry after a sibling change is never spawned (`leaves.py:7477-7482`). A builder that failed or raised still has the sibling named (`:7537-7538`).
- **The arity change reaches no other caller.** `_after_builder` is called only at `leaves.py:7477` and `:7537`, plus the two updated calls in `test_builder_sandbox.py:1335`/`:1341`. T3 ran 3910 driver tests and they passed (`gate-logs/T3-suite.log:3868-3870`).

## Findings

- NEEDS-HUMAN [human] — **An unattended `flow` refuses the forging Do and then publishes the sibling it named, in the same run.**
  - The failing case: `pdca flow 1 2` with publish on, `lanes = 1` and a generic (unconfined) builder, both bundles in one wave.
    1. Bundle 1's builder plants a forged set in bundle 2.
    2. Do 1 is refused and bundle 2 is named on stderr, as designed.
    3. `_isolate` (`template/src/pdca_harness/flow.py:54-73`) turns the `DoRefused` into "skipping this bundle", and the run goes on.
    4. Bundle 2 now reads COMPLETE, so it is never driven. The end-of-wave step collects every bundle that reads COMPLETE (`flow.py:4830-4834`) and hands each to `_publish_bundle`.
    5. `publish.publish` checks only `state == COMPLETE` (`publish.py:160`), so a draft PR is cut from the forged `patch.diff` in that same run.
  - The refusal also clears itself. On the next pass, the new launch record (`leaves.py:7417`) takes the forged bundle 2 as its starting point, so Do 1 builds and nothing names bundle 2 again. The only trace is one stderr line from an earlier pass.
  - `docs/04-do.md:1042-1044` says to check a named bundle by hand "before you trust it or re-run". It does not say the same flow run may already have published it.
  - The brief's Motivation calls "can reach publish with no gate ever run" the sev:critical outcome. Under option A that outcome is still reached unattended. STOP discipline means the PR stays a draft until a human marks it ready, which is the only remaining guard.
  - I traced this through the code; I did not run it end-to-end.
  - The decision for you, outside the Plan ruling: accept it and say so in docs 04, or have the run skip publishing any bundle a Do named during that run. That skip lives only in the run's memory: it writes nothing in the sibling and adds no state, so it is not option B. It is new scope, so I have not tagged it `[impl]`.
- `docs/04-do.md:1036-1041` and `template/src/pdca_harness/leaves.py:6727-6729` (P3, low likelihood, reproduced). **"No one running as this user reaches anything in a closed directory without a chmod first" does not hold when a hard link to a file in it already exists outside the bundle root.**
  - Reproduced with the module's own `_Case` fixture: `os.link(sib/SUMMARY.md, <tmp>/outside/S.md)`, then `chmod 000` on the sibling. The builder writes the accepted SUMMARY through `outside/S.md`.
  - Result: this Do reaches BUILT and no line names the sibling. After `chmod 755` the sibling reads COMPLETE.
  - Criterion (e) requires a closed sibling to block nothing, so the code cannot close this. The fix is one sentence in the residuals naming a hard link (or a bind mount) that already stands. Per the rubric, a P3 gets a follow-up issue rather than a rebuild, and you said no new hardening this round.
- I found no claim in `check-gates.json` that I think is unwarranted:
  - C4's PASS reproduces.
  - C5's "imports the production package" is thin as an oracle, but the cells do drive production.
  - T4 is deferred to publish, which is correct at this stage.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1038 (unconfined builder, sibling bundles)

Lenses: bugs the patch introduces, and reuse / simplification / efficiency. All lines are on the patched tree at `$PDCA_TARGET`. This review is advisory and does not gate.

On correctness I found no blocking bug. I traced these paths:

- **Retry path:** `prompt_for` sets `outside`, raises `_RetryHalt`, and the `finally` block skips a second walk, so the sibling is named once. See `leaves.py:7477-7482` and `:7537-7538`.
- **Failed or raised builder:** the sibling lines are printed inside `_siblings_changed` (`leaves.py:7008`). They still appear when the caller drops the return value.
- **Grouping:** `_bundle_under` and the `parents` skip handle a new `completed/issue_N`, a sibling moved away and a sibling replaced by a link.
- **Fail-closed branches:** each branch in `_sibling_walk` and `_sibling_record` either refuses or names the root. None of them returns "unchanged".
- **Confined Do:** no walk (`leaves.py:7417`). `AConfinedDoWalksNothing` covers this.

Gates: C4 is red before the fix and green after it (`gate-logs/C4-verify.log`, 45 of 51 tests fail on the reverted tree). T3 and host-ci-docs pass.

Findings (all P3, cleanup only):

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:7537-7538` (P3, efficiency, and refusal text): **the bundle root is walked twice when a retry is not spawned for a non-sibling reason.**
  - `_RetryHalt` is always raised from `prompt_for` before the next attempt spawns.
  - When the check before a retry walked the root and found nothing (`:7477-7479`), `outside` stays empty. The halt can then come from `between`, `hold.before_retry` (`:7483`), the seed (`:7488`) or TMPDIR (`:7494`). In each of these cases the `finally` block passes `watch` again and does a second full walk of the bundle root.
  - No builder ran between the two walks, so the second one can only pick up a concurrent write.
  - The `_RetryHalt` handler builds `why` from `outside` only (`:7551-7555`), so whatever the second walk finds is printed but left out of the refusal text.
  - Possible fix: record in `prompt_for` that the check ran for this halt and pass `watch=None` in the `finally` in that case. The same `outside` test covers it.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:6761-6762` and `:6817` (P3, reuse): **the 6-field identity tuple is written out by hand twice.** `(st_dev, st_ino, st_mode, st_size, st_mtime_ns, st_ctime_ns)` is built in `_led_to` and in `_sibling_walk.read`, while `_lstat_id(..., ctime=True)` builds the same tuple at `:4635-4636`.
  - The walk depends on all three staying the same length and order. The final pass slices `got[:len(top)]` (`leaves.py:6903`), and `_leads_to_dir` reads `got[2]` and `got[-1][2]`.
  - If someone later adds a field to `_lstat_id` and misses one of the copies, every link or root read would compare unequal. That would show up as false "raced" or "changed" refusals, not as a missed forgery.
  - Possible fix: one helper such as `_st_id(st, ctime=True)`, used by `_lstat_id` and by both call sites.
- `template/src/pdca_harness/leaves.py:6972-6981` (P3, minor efficiency, refusal path only): `_sibling_take` walks the whole bundle root, including this Do's own bundle because `own` is `None`, before it refuses for "this bundle does not lie under the root". Checking `own is None` before the walk is cheaper and says the same thing. No human decision needed.

The `[driver].lanes > 1` false positive is already listed in the brief as NEEDS-HUMAN for sign-off, so I have not raised it again here.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C3 Change — Decide whether an unchanged directory symlink should bar every unconfined Do — the brief’s unchanged case normally builds, but a linked `completed/` now refuses before spawn even when nobody writes it (`brief.md:42`, `template/src/pdca_harness/leaves.py:6937`, `template/tests/test_unconfined_sibling_bundles.py:1068`).
- [x] C5 Causal adequacy — Fix or narrow the end-of-walk guarantee — entries can change between their final read and walk completion, so Do can proceed on a stale observation. The passing race tests introduce the change during the first traversal (`template/src/pdca_harness/leaves.py:6899`, `template/tests/test_unconfined_sibling_bundles.py:786`, `docs/04-do.md:1028`).
- [x] T5 Judgment — Clear prior art across the affected paths — Plan records path-specific merged history and closed PRs for `leaves.py` and related code, but the one-commit review snapshot has no remote or closed-PR corpus to settle the full check (`brief.md:64`, `docs/05-check.md:1062`).
- [x] Validation — fitness-to-purpose — Confirm warning plus manual review and serial operation is sufficient — a named sibling may still read `COMPLETE`, and concurrent unconfined lanes can exhaust `max_passes` even on legitimate writes (`docs/04-do.md:1042`, `docs/04-do.md:1045`).
- [x] **An unattended `flow` refuses the forging Do and then publishes the sibling it named, in the same run.**
- [x] `template/src/pdca_harness/leaves.py:7537-7538` (P3, efficiency, and refusal text): **the bundle root is walked twice when a retry is not spawned for a non-sibling reason.**
- [x] `template/src/pdca_harness/leaves.py:6761-6762` and `:6817` (P3, reuse): **the 6-field identity tuple is written out by hand twice.** `(st_dev, st_ino, st_mode, st_size, st_mtime_ns, st_ctime_ns)` is built in `_led_to` and in `_sibling_walk.read`, while `_lstat_id(..., ctime=True)` builds the same tuple at `:4635-4636`.
- [x] **The goal and the Supersedes text claim more than the design detects.** The Goal says "no forged or tampered sibling goes unreported". The new docs bullet says "The forgery is now detected". The walk, however, only runs while the driver is alive, between launch and `_after_builder`. The residuals in the same docs section apply to siblings as well. `docs/04-do.md:919` says: "A process the builder leaves running can plant or change a file after the last check." `docs/04-do.md:920-923` covers a `kill -9` of the driver, after which no check runs. An unconfined builder can fork a background writer that forges a sibling after the final walk, and the Do then reads BUILT with no line printed. The brief's Scope says to "say what is now detected and what is not", but it never names these two gaps. The planner should narrow the Goal to "changes made before the builder's stop is observed" and require the rewritten docs bullet to keep the lingering-process and `kill -9` residuals for siblings explicitly.
- [x] **With `[driver].lanes > 1`, the "accepted false positive" becomes a refusal every time.** `config.py:314-317` and `:745-751` make in-driver lanes a supported setting. With it, other lanes' Do and Check beats write into sibling bundles while this builder runs. The brief accepts this ("including parallel lanes in the same wave"; Impact) on the grounds that "a refused Do costs a rebuild". In a wave of N ≥ 2 unconfined bundles, though, each rebuild overlaps the other lanes again, so the wave can refuse every time until `max_passes` runs out. For generic-family instances with lanes > 1, that is effectively option C (refuse unconfined Do), which the ruling rejected because it "breaks generic-family instances". No success-criterion cell covers it. The human should decide whether the driver should force lanes = 1 when a wave holds an unconfined builder, exclude paths its own lanes are writing, or leave this as documented behaviour. Whichever is chosen, a criterion cell should pin it down.
- [x] **Case 48 ("Builder failed, raised, or was interrupted → the check still runs") has no criterion cell, and the code paths don't refuse there.** At the final callsite, `redirects` from `_after_builder` (`leaves.py:6475`) is only used when `err is None` (`:6530-6540`, `refuse_with=why`). When the builder failed (`:6555-6561`) or raised (`:6520-6529`), the builder's own error is re-raised and `redirects` is thrown away. So "refuse this Do and name every changed bundle" can only be met there if the naming line is printed inside the check itself, not through the refusal. Criteria (a)–(d) only use builders that succeed, and (f) only covers the retry halt. A Do could pass (a)–(g) and still say nothing about a sibling forged by a builder whose final attempt failed or was interrupted. Add a cell: a single-attempt builder that plants into a sibling and then exits non-zero (and one that raises) must still name the sibling on stderr.
- [x] **The plan is anchored on a dependency that is not built yet.** `dependency-state.json` shows 1089 as `"state": "PLANNED"`. The brief tells Do to compare "beside 1089's aliasing check" and to follow "1089's rule". It cites `_after_builder :6079`, `:6419` and `:6475` on main `7bd3061`, which 1089 is said to change too. The ordering is declared correctly, but if 1089 is reworked or rejected, the composition slice points at code that does not exist. Also, the brief's own design (an `lstat` walk that never follows links, Design §2) already avoids aliased chains without 1089, so the dependency seems to be about avoiding textual merge conflicts, not about correctness. The human should confirm whether 1089 is a real prerequisite or only an ordering preference. If it is only ordering, record it as `Conflicts with` / ordering, so a stalled 1089 does not block a sev:critical, P1 fix.
- [x] **The refusal plumbing is not fixed, and the obvious route mislabels the finding.** `_after_builder` returns `(changed, linked)`, which both callsites turn into git-specific refusal text: "what tells git where a repository and its settings are … changed" (`leaves.py:6487-6489`, `:6535-6538`). The Design says to refuse "the way `_git_redirects`' findings refuse copy-in", but asks for its own wording ("its state must not be trusted", "check it by hand"). Criterion (a) asserts on stderr text, so if Do adds sibling paths to the `changed` list, the refusal will describe a sibling forgery as a git redirect. The brief should say that sibling findings travel on their own channel (a separate return value or a separate `why`) and keep their own refusal text, at both callsites and in the `_RetryHalt` `why` chain.
- [x] size backstop — this slice is behaving oversized: 4 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] T5 Judgment — Decide whether documenting `[driver].lanes = 1` is enough — two overlapping unconfined lanes both refused on legitimate driver writes in the review run, while both completed Do serially (docs/04-do.md:1003).
- [x] `template/src/pdca_harness/leaves.py:6718` vs `template/src/pdca_harness/config.py:559-561` (reproduced): **a symlinked `completed/` is never walked, though the harness reads archives through it.**
- [x] `template/src/pdca_harness/flow.py:1037-1039`: **the brief's own sign-off item, `lanes > 1`.**
- [x] The brief asks for this decision at sign-off (Cases, `lanes > 1`). With `[driver].lanes > 1` and two or more unconfined bundles in one wave, each Do sees the others' legitimate writes, and the wave is refused on every pass until `max_passes`. The patch documents this, as the ruling decided. It does not enforce `lanes = 1` and does not exclude lane bundles. The docs are at `docs/04-do.md:1004-1008`, and every sibling line carries the advice through `_SIBLINGS_SERIAL` (`leaves.py:6676-6678`). Confirm that documenting it is enough for generic-family instances running at `lanes > 1`.
- [x] C3 Change — Decide whether to narrow the guarantee to hosts with reliable metadata change times and builders with the driver’s access rights. The Windows install is documented, but its creation-time metadata does not establish that a sibling is unchanged, and the patch introduces an elevated-builder exception beyond the two Plan residuals (`template/README.md.jinja:21`, `template/src/pdca_harness/leaves.py:4636`, `docs/04-do.md:1006`).
- [x] T5 Judgment — Decide whether documentation is enough for users of parallel unconfined Do. Legitimate writes in other lanes can repeatedly refuse the whole wave until `max_passes`, and the CLI and environment can override the serialized config (`docs/04-do.md:1011`, `template/src/pdca_harness/config.py:750`, `template/src/pdca_harness/cli.py:188`).
- [x] **A symlinked `completed/`, or a sibling bundle that is a symlink to a directory outside the root, is never walked, so a forgery through it goes unseen.** `template/src/pdca_harness/leaves.py:6779-6785` records a link by `lstat` and only goes into `S_ISDIR` entries. But the rest of the harness reads these links as bundles:
- [x] T5 Judgment — Confirm prior-art coverage for the remaining changed paths — Plan records merged and closed-unmerged searches for `leaves.py` and two untouched files, but the one-commit snapshot has no upstream history or PR refs to settle coverage for the docs, template, or tests (`brief.md:64`, `template/pdca.toml.jinja:44`).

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
- By / date: Eduard Ralph / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (issue_1038 sign-off): `pdca flow` should skip publishing any bundle a Do named as changed in the same run — today a refused forging Do is followed by publish of the forged sibling (flow.py:4830-4834, publish.py:160).
