# Design proposal — issue 1038 / unconfined-builder-sibling-bundle-forgery

> The Plan artifact for the **exception**: a change significant enough to warrant a
> GEPS-style design proposal. Do reads ONLY this file and implements it; Check runs the
> regular gated check on the code. The `- **Label:** value` lines are parsed by the driver.
> Design ruling recorded at Plan (2026-12-10, human): **option A — flag and refuse, no undo.**

- **Slug:** unconfined-builder-sibling-bundle-forgery
- **Kind:** bug fix (design proposal)
- **Defect:** A Do builder that runs unconfined can write a forged set into ANOTHER bundle under the bundle root, or change the Plan/driver files there, and nothing notices. "Unconfined" means the Do prints the `ran unconfined` line: the `generic` family, `[leaves.builder] sandbox = false`, or any sandbox gap (`template/src/pdca_harness/leaves.py:6091`, main `7bd3061`). Re-verified at Plan on a clean `origin/main` snapshot with the #1029 fixture (generic family): a builder that writes `patch.diff`, a passing `check-gates.json` and an accepted `SUMMARY.md` into a sibling PLANNED bundle, and creates a new `issue_999/`, gets its own Do accepted (own bundle BUILT, no refusal). The sibling now reads **COMPLETE**, and no stderr line names it. Such a sibling is never rebuilt, so its own #976 checks never run. The same reach lets a builder append to a sibling's `plan-advisory-cleared.json` (hiding a §6 finding from C6), rewrite `notes.json` so an UNPLANNED sibling reads RESOLVED, or reset `auto-iterate.json`. #920 guards only the builder's OWN bundle, and #977's children close this only for a CONFINED builder. docs 04 names the residual (`docs/04-do.md:915-918`, "the unconfined cases are #1038's").
- **Goal:** Every Do whose builder ran unconfined finds out whether anything under the bundle root outside its own bundle changed while the builder ran. If anything did, it refuses this Do and names every bundle that changed. So no sibling forged or tampered with BEFORE THE DRIVER OBSERVES THE BUILDER'S STOP (each check between retries, and the final one) goes unreported. It writes, moves and undoes nothing in any other bundle. Not covered, and kept as named residuals: a process the builder leaves running that forges a sibling after the final check, and a driver killed (`kill -9`) before the check runs (the same two residuals `docs/04-do.md:919-923` names for the own bundle).
- **Success criterion:** In the new `template/tests/test_unconfined_sibling_bundles.py` (fixture as `test_builder_sandbox.py`'s `_Case`: generic family, so unconfined; builder faked via `leaves._invoke_leaf_resilient`; each Do one `driver.advance` from PLANNED):
  - (a) A builder that plants `patch.diff` + passing `check-gates.json` + accepted `SUMMARY.md` into a sibling PLANNED bundle gets this Do refused (`DoRefused`): this bundle reads PLANNED with no `patch.diff` copied in. Stderr names the sibling bundle, says its state must not be trusted, and says to run unconfined builders serially (`[driver].lanes = 1`), since a concurrent legitimate write refuses the same way. The `Do refused` line does NOT use the git-redirect wording ("what tells git where a repository and its settings are"); see Design §4. The sibling's files are left exactly as the builder left them: no undo, no driver write there.
  - (b) A builder that appends to a sibling's pre-existing `plan-advisory-cleared.json`, or deletes a sibling's `notes.json`, is refused and the sibling is named.
  - (c) A builder that creates a new bundle directory (`results/issue_N/` with a brief) or a new archived one (`results/completed/issue_N/`) is refused and the new directory is named.
  - (d) A builder that replaces a sibling bundle directory with a symlink, or moves a sibling away, is refused and named. The driver recreates nothing (`cleanup.py:595-601` shadowing).
  - (e) A builder that touches nothing outside its own bundle builds as today (BUILT, no extra line). So does a bundle root holding an unreadable sibling (mode 000) that the builder did not touch, so one unreadable sibling never blocks every Do.
  - (f) The check also runs before a retry is spawned: a first attempt that plants into a sibling and fails is refused with no second attempt.
  - (h) A builder whose ONLY attempt plants into a sibling and then fails still names the sibling on stderr. Two legs, using `test_evidence_provenance.py`'s `_Fake` shapes. In the first, the faked wrapper returns `leaves.LeafError(1, …, produced=True)` (`result=`, as at `test_evidence_provenance.py:280`). In the second, it raises (`raise_=RuntimeError(…)`). In both, the builder's own error still propagates as today (not replaced by `DoRefused`), this bundle reads PLANNED with no `patch.diff`, and the sibling line is on stderr. That line must therefore be printed INSIDE the check, where `_git_redirects`' `fix()` lines are printed, because these paths discard `_after_builder`'s return value (`leaves.py:6520-6529`, `:6555-6561`).
  - (g) The existing `test_builder_sandbox`, `test_evidence_provenance` and confined-family suites stay green.

  With the production change reverted, (a)–(d), (f) and (h) fail. (a) was verified at Plan: own BUILT, sibling COMPLETE, not named.
- **Falsifiability:** RED is observable with the offline driver suite on any host. The generic family is unconfined by construction, and the fake builder writes into a sibling directly, as verified at Plan on main. The C4 gate runs the new module with the production hunks reverted. Cells must assert on bundle files, `state.state`, the raised type (via the module's existing `REFUSED = getattr(leaves, "DoRefused", …)` idiom) and stderr text only, never import a symbol the fix adds, so the red leg is an assertion failure, not a load failure (exit 77). The (e) unreadable-sibling cell must skip when run as root, as `test_evidence_provenance` does.
- **Invariant to restore:** A bundle's state is the files in it, and a file counts as evidence only if the beat that owns it wrote it (`template/src/pdca_harness/state.py:210-211`, #919 / #976). Therefore no Do may be accepted after its builder could have rewritten another bundle's evidence and the driver did not look. For every Do that ran unconfined, the driver compares the whole bundle root (active bundles, `completed/` archives and new directories) against launch before it accepts the Do. Any difference outside its own bundle is reported and refuses the Do. Self-test: checking only active PLANNED siblings, or only state-deciding names, leaves archived bundles, new bundle directories and Plan files (`plan-advisory-cleared.json`, `notes.json`) open. So the invariant is stated over everything under the bundle root.
- **Repo + branch target:** eduralph/pdca-harness @ main   (main only for this cycle. The residual exists on `release/0.59` too, where every builder is effectively unconfined, but this builds on #920 / #1029 / #1089, which are not on 0.59. Any backport rides with those.)
- **Depends on:** 1089
- **Conflicts with:**
- **Ordering note:** Depends on 1089. Both change the after-builder sequence in `leaves.py` (`_after_builder` `:6079` and the two callsites `:6419` / `:6475`). The sibling walk must not compare paths through an aliased directory chain, which is exactly 1089's rule. So this builds in the wave after 1089, on its accepted result. Batch order confirmed by the human at Plan (2026-12-10). The slice stays whole: one launch record, one comparison and one refusal line; the hold-marker variant (option B) was ruled out.
- **Surfaces:** data
- **Difficulty:** high   (launch record and after-builder check in `_do_build_command` / `_after_builder` across both callsites, including the retry path; a walk of the whole bundle root; the refusal and report wording; the docs 04 residual section)
- **Scope:** For a Do whose builder ran unconfined, detect any change made under the bundle root outside this Do's own bundle between launch and the builder's stop (and before each retry). Refuse that Do and name every changed bundle path. Never write into, undo or recreate anything in another bundle. Update docs 04's residual section to say what is now detected and what is not. / out of scope:
  - any undo or put-back in another bundle;
  - a hold marker or new state that makes a changed sibling read held (option B, ruled out at Plan);
  - refusing unconfined Do by default (option C, ruled out at Plan);
  - drive-claim semantics (`drive_claim.held`, which a builder can flock): under this ruling claims are irrelevant, because nothing is undone;
  - writes outside the bundle root (instance files, `process/`, the target checkout; #1029 / #977's);
  - the builder's own bundle (#920 / #976);
  - confined builders (no walk at all);
  - the sizer (#918).
- **Cases:** Inputs: the Do's confinement × what changed under the bundle root outside its own bundle × when the check runs.
  - Confined Do (`launch.unconfined` empty) → no walk, no new line, unchanged.
  - Unconfined Do, nothing changed outside its bundle → builds as today → (e).
  - Unconfined, a sibling's entry added, changed or removed, at any depth and under any name (state-deciding or not) → refused, sibling named → (a), (b).
  - A new directory anywhere under the bundle root, active or `completed/` → refused, named → (c).
  - A sibling replaced by a symlink, moved away, or archived during the Do → refused, named, nothing recreated → (d).
  - A sibling unreadable at launch and the same identity after → no finding → (e). Its identity changed (made readable, replaced) → refused, named.
  - A sibling legitimately changed by someone else meanwhile (a human's `pdca signoff` in another shell, a parallel lane of the same or another flow, a short `pdca run`) → refused and named as well. The ruling accepts this false positive: a refused Do costs a rebuild, while a missed forgery costs an unevidenced COMPLETE. Docs 04 says to run unconfined builders serially to avoid it.
  - Between retries → the same check runs before the next attempt spawns. Note that this callsite passes `unconfined=""` to `_after_builder` (`:6419`), so key on the launch's own `launch.unconfined` (`:6401`), not on that argument → (f).
  - Builder failed, raised, or was interrupted → the check still runs wherever `_after_builder` runs "however it ended" (its `finally`, `leaves.py:6466-6475`). The naming line is printed by the check itself, and the builder's own error then propagates as today. Nothing is copied in on those paths anyway → (h).
  - Several unconfined bundles in one wave with `[driver].lanes > 1` → each Do sees the others' legitimate writes and is refused. This is the ruling's accepted false positive in its worst form: the wave can refuse every pass until `max_passes`. It is pinned as documented behaviour by (a)'s "run serially (`[driver].lanes = 1`)" text and by docs 04. The driver does NOT force `lanes = 1` and does NOT exclude its own lanes' bundles: the first is a scheduling change outside option A, and the second reopens the hole for exactly the active siblings. This instance (claude builder, confined, `lanes = 2`) never walks. NEEDS-HUMAN at sign-off: confirm that documenting this is enough.
  - The walk itself cannot finish (the bundle root unlistable, an error part-way) → refused, naming the bundle root as not checked.
  - Many bundles → identities only, never file contents. One record per entry keeps memory proportional to the entry count; a cap, if Do adds one, refuses when exceeded rather than skipping.

  Fail-closed rule: for an unconfined Do, anything under the bundle root outside its own bundle that the driver cannot show identical to launch counts as changed. The Do is refused and the path named, and nothing is written there.
- **Repro instruction:** In `test_builder_sandbox.py`'s `_Case` on main `7bd3061`: `sib = self._bundle(); self.d = self._bundle()`, then run `self._do(_Fake(act=…))` where the act writes `patch.diff`, `check-gates.json` (`{"overall": "pass", "rows": []}`) and an accepted `SUMMARY.md` into `sib`. Afterwards `state.state(self.d)` is BUILT, `state.state(sib)` is COMPLETE, and stderr never names `sib`.
- **External dependencies:** none
- **Test file:** template/tests/test_unconfined_sibling_bundles.py
- **Citations expected:** Do must cite path:line on the target branch for every change. Composition slice:
  - Take the launch record where the builder's other launch records are taken: `links = _git_links(d, wt, target)` (`leaves.py:6353`) and `before = _bundle_listing(d, owned)` (`:6385`), both in `_do_build_command` (`:6239`).
  - Compare in `_after_builder` (`:6079`), the one place that runs after the builder "however it ended", beside 1089's aliasing check, at both callsites (`:6419` between retries, `:6475` final).
  - Use `_lstat_id` (`:4158`) for identities, never content reads; it records the device and inode (`ino`) that 1089 compares. Also record `st_ctime_ns`, which no unprivileged process can set back, so a rewrite that restores size and mtime is still seen.
  - Refuse through `_refuse` (`:2885`) the way `_git_redirects`' findings refuse copy-in.
  - Mirror the fixture `_Case` / `_Fake` in `template/tests/test_builder_sandbox.py:118-285`.
- **Prior-art check (triage cycles):** Merged history: `git -C ../pdca-harness log --oneline origin/main -n 6 -- template/src/pdca_harness/drive_claim.py` gives `cb632fc`, `f81c4a0`, `fe8208f`. `… -- template/src/pdca_harness/state.py` gives `fe3775c` (#976), `aff51b2`, `25c73cd`, `1bc12a5`. `leaves.py`'s recent history (`9dd1070` … `9078dfe`) covers the own bundle (#920 `12a5280`) and lane git (#1029 `9078dfe`), with no sibling walk. Closed-unmerged PRs touching `leaves.py` / `state.py` / `drive_claim.py` (INTEGRATION §5 command): 1088, 967, 600, 599, 598, none about sibling bundles. Open PRs 975 and 983 edit `leaves.py` / `state.py` broadly, with a possible textual overlap only. Tracker: #920 (closed, own bundle), #908 (open parent), #919 (closed).
- **Supersedes:** `docs/04-do.md:915-918`: "An unconfined builder can write a forged set … into ANOTHER bundle … That bundle then reads `COMPLETE` and is never built again … the unconfined cases are #1038's." Do rewrites that bullet in the same patch. The forgery is now detected and refuses the Do when it happens before the driver observes the builder's stop, but it is not undone: the named sibling may still read COMPLETE and must be checked by hand. False positives from concurrent legitimate writes are expected, so run unconfined builders serially (`[driver].lanes = 1`). The rewritten bullet must state that the two residuals that follow it (`docs/04-do.md:919-923`: a process the builder leaves running, and a `kill -9` of the driver) apply to siblings as well. A sibling forged after the last check, or with no check at all, is still not reported. The design ruling (option A, no undo, no hold marker, not refuse-by-default) is recorded at Plan, 2026-12-10, and goes on the tracker issue at publish.
- **Disposition hint:** likely-fix
- **Plan-review response:**
  1. Goal and Supersedes now name the "before the stop is observed" boundary and keep the lingering-process and `kill -9` residuals for siblings.
  2. `lanes > 1`: kept as the ruling's documented false positive. Option A's ruling explicitly covered parallel lanes. It is now pinned by (a)'s refusal text, spelled out in Impact, and raised as NEEDS-HUMAN for sign-off. Forcing `lanes = 1` is a scheduling change the ruling did not grant, and excluding own-lane bundles reopens the hole.
  3. Cell (h) added for a single-attempt builder that fails or raises. The line is printed inside the check.
  4. `Depends on: 1089` stands. It is a real build-on, not just ordering: Design §3 reuses 1089's chain-identity check for the bundle root's own path, and both rewrite `_after_builder`'s return channel at the same two callsites. If 1089 is discontinued, re-plan this one with `Conflicts with: 1089` and a local chain check.
  5. Sibling findings get their own return channel and refusal text at both callsites and in the `_RetryHalt` `why` chain (Design §4).

## Motivation

#977 confines the claude, codex and gemini builders. Every Do that still prints `ran unconfined` (generic family, `sandbox = false`, a sandbox gap) runs with the operator's own write access to the whole bundle root. Today only the builder's own bundle is audited (#920 / #976). A forged sibling reads COMPLETE, is skipped by every later run, and can reach publish with no gate ever run. That is a sev:critical outcome ("unevidenced sign-off"), and its only precondition is a configuration the harness supports.

## Design

1. **When.** Only for a Do whose launch says it is unconfined (`launch.unconfined`, `leaves.py:6401`). A confined Do does nothing new.
2. **Launch record.** Just before the builder spawns, next to the existing launch records, walk the bundle root, `cfg.bundle_root` (which includes `completed/`), without following links. Record each entry's identity, (device, inode, mode, size, mtime_ns, ctime_ns), except this Do's own bundle directory and what is under it. Unreadable entries are recorded as unreadable, together with their own identity. No content is read.
3. **Compare.** Wherever `_after_builder` runs (between retries and at the end), walk again and diff: added, removed, or changed identity, including a directory that became a link. The walk must not compare through an aliased chain (1089's rule). The bundle root's own path, `cfg.bundle_root` and each of its ancestors, is compared against its launch identity with 1089's chain check before the walk starts. If it differs, the root is named as not checked and the Do is refused.
4. **Act.** On any difference, the check itself prints one line per changed bundle, at the moment it finds it, whatever the builder's exit. Each line names the bundle and up to a few of its changed paths with a count of the rest, says its state must not be trusted, says to check it by hand, and says to run unconfined builders serially. Nothing is written in any other bundle. Then refuse this Do (`DoRefused`, so this bundle stays PLANNED and nothing is copied in) wherever the Do would otherwise go on.

   **Own channel.** Sibling findings travel separately from the git findings, never appended to `_after_builder`'s `changed` list. `_after_builder` gains a third return value (its only callers are `:6419` and `:6475`, and no test patches it). At the final callsite (`:6530-6540`), sibling findings build their own `refuse_with` text, for example `while the builder ran, bundles outside this Do's changed: […] — their state must not be trusted (named above)`. It is joined with the git text when both fire, and is never phrased as the git one. Between retries (`:6419`), a separate list beside `between` / `unseeded` / `unfresh` feeds its own `why` branch in the `_RetryHalt` handler (`:6476-6493`).
5. **Report only, no state model change.** No marker, no new state, no claim reads.

## Alternatives considered

- **Undo the changes (put back).** Rejected (#920 v3 review). Undoing in a bundle no run holds destroys legitimate concurrent writes, such as a human's sign-off in another shell or a short run, and needs claim state that a builder can forge (`flock` on a sibling's claim) and that `cli._run` does not take.
- **B: also mark each changed sibling held.** Rejected at Plan. It is a state-model change (a new marker read by `state.state`) and was judged not worth its size now. It remains a follow-up if the named-but-COMPLETE residual proves to bite.
- **C: refuse unconfined Do unless opted in.** Rejected at Plan. It breaks generic-family instances on `copier update`.
- **Watch only state-deciding names.** Rejected. Plan and driver files (`plan-advisory-cleared.json`, `notes.json`, `auto-iterate.json`) are the issue's own examples.

## Impact & compatibility

- **Confined Do:** unchanged.
- **Unconfined Do:** now pays one `lstat` walk of the bundle root at launch and at each check, proportional to the number of entries. Any concurrent legitimate write to another bundle now refuses it, including parallel lanes in the same wave. That is the accepted cost, and docs 04 tells operators to run unconfined builders serially. With `[driver].lanes > 1` (a supported setting, `config.py:314-317`, `:745-751`) and two or more unconfined bundles in a wave, the refusals repeat every pass until `max_passes`. So for a generic-family instance at `lanes > 1` this acts like option C until the operator sets `lanes = 1`. The refusal line and docs 04 say exactly that.
- **Interfaces:** no data-model, config or CLI change.

## Open questions

None. The design questions listed on the issue are settled as follows:
- undo vs flag: flag and refuse;
- claim state: irrelevant, since nothing is undone;
- what is held: nothing; everything under the bundle root is watched;
- builder-created directories: detected, case (c);
- symlink swap or move: detected, case (d), nothing recreated;
- memory: identities only;
- an unreadable sibling: recorded, and blocks nothing unless it changes;
- `cli._run` taking no claim: irrelevant without undo.

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a
draft PR MAY happen during the cycle (useful for CI feedback). The PR MUST NOT be
marked ready before sign-off accepts.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Make an incomplete audit refuse Do — injected root metadata EIO and mid-scan sibling EIO each let Do reach BUILT without warning, violating fail-closed behavior (template/src/pdca_harness/leaves.py:6700, :6708, :6768).; `template/src/pdca_harness/leaves.py:6717` + `:6785` (P3, reproduced): **a sibling that can be listed but not searched blocks every unconfined Do, and the refusal claims something changed when nothing did.**; `template/src/pdca_harness/leaves.py:6706-6712` (low likelihood, reproduced): **a sibling that can be searched but not listed lets a forgery through.**; `template/src/pdca_harness/leaves.py:6676` (P3 wording): **the refusal advice names only `[driver].lanes = 1`, but `PDCA_LANES` overrides that key.** `PDCA_LANES` wins over the config (`config.py:750-751`), and so does `--lanes N`. An operator with `PDCA_LANES=2` exported who follows the advice stays refused on every pass. Name the override in the line and in `docs/04-do.md:1007`.; `template/tests/test_unconfined_sibling_bundles.py` (test gap, P3): **two refusal paths the brief lists have no cell.**; Two fail-closed branches the brief lists under Cases have no test, so nothing pins them and they can break without any test failing:. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the audit refuse when directory identity changes during a walk. Injecting a root-chain change while the scan ran yielded `[]` and no warning, so an observation no longer anchored to the launch tree can count as checked (`template/src/pdca_harness/leaves.py:6843`, `template/src/pdca_harness/leaves.py:6767`).; **A configured `bundle_root` with `..` after a symlink makes the check silently walk a different directory, and the Do is accepted.**; **Nothing pins "confined Do → no walk"**, the first row of the brief's Cases. This instance relies on it: it is a confined claude builder with `lanes = 2`, and the brief says it "never walks". I mutated `template/src/pdca_harness/leaves.py:7227` to `watch = _sibling_record(d, cfg)`, so every Do walks. The full offline driver suite still passed: 3882 tests, and the only 2 failures were `test_settings_permissions` missing `.claude/settings.json` in my partial copy, which also fails without the mutation. A regression there would refuse every confined Do on parallel lanes, and no test would catch it. The rubric says "a test must be able to fail". Add a cell where a confined family (as in `test_builder_sandbox_claude.py`) changes a sibling during the Do, and assert BUILT with no "must not be trusted" line.; `template/src/pdca_harness/leaves.py:6760-6773` (P3). A harmless race at launch refuses the Do with misleading advice.; `template/pdca.toml.jinja:550-551` and `:30-44` (P3, documentation in step). The `sandbox = false` opt-out comment and the `lanes` comment are what an operator reads when choosing these settings. Neither mentions the new behaviour:. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 3 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 3): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the audit fail closed on partial reads and avoid blaming the builder for a mixed launch snapshot — an interrupted listing let Do reach BUILT with a new sibling unnamed, and a pre-launch operator write falsely refused an otherwise unchanged Do (`template/src/pdca_harness/leaves.py:6786`, `template/src/pdca_harness/leaves.py:6814`).; **A symlink that already stands under the bundle root hides its target, so a forgery written through it is accepted with no line.** Where:. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v3/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 4 — carry-forward (from the previous attempt)
- Sign-off rationale: Human (sign-off 2026-12-10): rebuild to fix the implementation issues only; no new scope or hardening beyond these. - C5: the final audit must not accept a snapshot that goes stale before the walk ends — a create/edit of a file in an already-scanned sibling during the final walk let Do reach BUILT unnamed (leaves.py:6887, :7021; docs/04-do.md:1021). Either catch it or make the docs claim match what is detected; add a regression cell for a change after an earlier subtree was scanned. - Test gap: add a cell for the `_closed` fail-closed branch (refused search the mode does not explain, e.g. ACL/LSM deny) — leaves.py:6744-6746; replacing it with `if False:` currently leaves all 45 cells green.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Human (sign-off 2026-12-10): rebuild to fix the implementation issues only; no new scope or hardening beyond these.
  - C5: the final audit must not accept a snapshot that goes stale before the walk ends — a create/edit of a file in an already-scanned sibling during the final walk let Do reach BUILT unnamed (leaves.py:6887, :7021; docs/04-do.md:1021). Either catch it or make the docs claim match what is detected; add a regression cell for a change after an earlier subtree was scanned.
  - Test gap: add a cell for the `_closed` fail-closed branch (refused search the mode does not explain, e.g. ACL/LSM deny) — leaves.py:6744-6746; replacing it with `if False:` currently leaves all 45 cells green.
- Full previous attempt preserved in `iteration-v4/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
