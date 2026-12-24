# Result — issue 1006 / operator-allow-read-checked-against-read-denies

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: A confined claude Check leaf's seed carries an operator `allowRead` that reaches into a location the harness denies. `_carry_operator_denies` (`template/src/pdca_harness/leaf_confine.py:842-856`) hands `_operator_denies` only the harness's sandbox list, `filesystem["denyRead"]` (`:847`), and that is all the allow is compared with (`:814-815`). The harness's Read-tool denies in `permissions.deny` are never consulted. One of them, `_PROC_READ_DENY = "Read(//proc/**)"` (`:233`, added at `:671`), is deliberately not in `denyRead` (`:227-232`). So an operator whose own `~/.claude/settings.json` has `denyRead: ["/proc"]` and `allowRead: ["/proc/self"]` gets that allow in the seed. Reproduced at Plan on `3047b92`: `/proc`, `/proc/self`, `/proc/1` (written `/srv/ro/../../proc/1`) and a home link to `/proc` were all carried.
- Success criterion: In the new test file, on a fake home with an operator `settings.json`, the seed a confined claude leaf gets satisfies all of these, at both spawn sites (reviewer and advisory):
  - (a) None of these `allowRead` entries is carried, each tested alone with the operator `denyRead` named here (an allow outside the operator's own deny is dropped today for another reason, and would prove nothing): `/proc`, `/proc/self` and `/srv/ro/../../proc/1`, each under `denyRead: ["/proc"]`; and `~/p/self`, where `~/p` is a symlink to `/proc`, under `denyRead: ["~"]`. Each dropped entry is named on stderr in the existing "NOT carried" line.
  - (b) The rule is general, not a `/proc` special case. The cell wraps `leaf_confine._deny_credentials` so that, after the real one, `permissions.deny` holds one more harness rule that is NOT `_PROC_READ_DENY` and is not in `denyRead`. With `Read(//srv/harness-only/**)` added and the operator's `denyRead: ["/srv"]`, the allows `/srv/harness-only` and `/srv/harness-only/x` are dropped. With the file rule `Read(//srv/harness-only)` instead, the allow `/srv` (above it) is dropped. A fix that reads only the `/proc` constant fails here.
  - (c) An allow that reaches nothing the harness denies (`/srv/ro/pub` under the operator's own `/srv/ro` deny) is still carried, in a seed that holds the config dir's wildcard rules (every seed does).
  - (d) In that same seed, every harness `Read(...)` rule with a `*` before its closing `/**` lies under a harness `denyRead` entry. This is why (c) and the wildcard case below can both hold; a later change that breaks it must turn a test red.

  Every cell of (a) and (b) fails on the unpatched tree, each on its own; (c) and (d) pass on both and guard against over-dropping and under-dropping.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: The comparison that decides whether an operator `allowRead` is carried, so that it covers the whole of the harness's own read-deny policy, plus the sentence in docs 05. / out of scope: adding `/proc` to `denyRead` (the comment at `leaf_confine.py:227-232` leaves that open on purpose: it may break toolchains); which operator denies are carried; comparing an allow with the operator's OWN `Read(...)` rules; codex and gemini leaves (#981, #982). The claude builder's seed goes through the same function (`leaves.py:4422`), so it gets the stricter carry too. That is accepted and nothing new is asserted for it, but its existing tests stay green; the denies the builder adds AFTER the carry (`leaves.py:4426-4427`) are still not compared, as today. The plan review's seed (`leaf_confine.py:1320`) carries no operator entry and is unaffected.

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

Review #1006: prevent confined Claude Check leaves from inheriting operator `allowRead` exceptions that overlap either channel of the harness’s read-deny policy.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines the seed-level boundary for both Check spawn sites, including what must be dropped, what must still be carried, and what must appear on stderr (`brief.md:9`, `docs/05-check.md:1101`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the production seed carried the forbidden exceptions in all 52 relevant subtests, 26 per spawn site. The safe-allow and wildcard-coverage controls passed (`template/tests/test_operator_allow_read_carry.py:115`, `review-red.log:1002`). |
| C3 Change | PASS | The change stays within the shared Claude seed’s operator-exception decision, its regression coverage, and the user-facing policy description (`template/src/pdca_harness/leaf_confine.py:880`, `docs/05-check.md:1101`). |
| C4 Verification (red→green) | PASS | After restoring the patch, all seven new tests and the existing operator-deny regression passed locally. The frozen gate also records seven executed tests on each leg and 52 pre-fix assertion failures (`template/tests/test_driver_slice.py:2446`, `review-green.log:11`, `gate-logs/C4-verify.log:955`). |
| C5 Causal adequacy | PASS | The shared comparison covers the missing deny channel. The production-seed tests distinguish a general policy fix from a one-path fix and cover line breaks, resolved rule paths, and an allow clear of both channels (`template/src/pdca_harness/leaf_confine.py:861`, `template/tests/test_operator_allow_read_carry.py:125`, `gate-logs/C5-prod-path.log:10`). |
| T1 Structure | PASS | The policy decision lives with the existing confinement code, and the new regression is discovered by the repository’s offline test suite with its production imports resolving from the target source tree (`template/src/pdca_harness/leaf_confine.py:843`, `template/tests/test_operator_allow_read_carry.py:27`). |
| T2 Shape | PASS | Local docs lint, the 80-page render and internal-link audit, and the base workflow’s relative-link and ADR checks passed. Both frozen docs gates agree on lint and rendering (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | The local targeted run reported OK for 116 tests with six skips. The frozen gate records 62 root tests, including update compatibility, and 4,190 offline driver tests with five skips (`gate-logs/T3-suite.log:74`, `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3894`). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check. The gate deferred by design and runs the substantive audit at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the affected-path prior-art search is complete before sign-off — Plan records a merged and closed-PR search for the policy code, but the supplied single-commit target and bundle cannot establish full merged and rejected-PR coverage for the changed paths (`brief.md:37`, `docs/05-check.md:1218`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the observed seed behavior is sufficient for sign-off — both real spawn paths produced the expected policy in the offline test, which observes the JSON at CLI launch without exercising live vendor enforcement (`template/tests/test_operator_allow_read_carry.py:74`, `docs/05-check.md:1101`). |

The disposable target matched the supplied patch and was restored after the red leg. Full render/update-compatibility results come from the frozen runtime log because the target lacks the release tags required by that suite (`tests/test_update_compat.py:243`). The targeted local run skipped cases requiring `bashwalker` and opt-in live Claude cases.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1006 (correctness + reuse/simplification)

Grounded on `$PDCA_TARGET` (patched tree). Gate evidence: `gate-logs/C4-verify.log` shows the new file at 7/7 green with the fix and 52 sub-test failures with it reverted. Every test method except the two guard cells, (c) and (d), goes red: (a) 8, (b) 12, no-absolute-path 6, any-character 24, resolves-to 2. `gate-logs/T3-suite.log` shows the driver suite OK, so the builder's shared carry path and `test_driver_slice.py:2446` stay green.

**Verdict: no correctness bugs found in this diff.** I traced each point below and found it sound:

- **Slicing:** `template/src/pdca_harness/leaf_confine.py:870-873` slices the rule instead of matching it with a regex. That closes the line-break gap from round 1. Edge cases give `/` rather than `//` or an empty string: `Read(//)`, `Read(//**)` and `Read(//a/**/b)`.
- **Filtering:** the `denyRead` filter at `leaf_confine.py:876-877` is sound. If the rule path P is at or under a `denyRead` entry D, any allow that meets P also meets D, whether it is under P, at P or above it. Both P and D are in rule form (`_rule_path`), so the literal prefix test compares like with like. The physical twin is filtered on its own, so a twin that leaves `denyRead` (the `profiles/other` → `disk/other` case) is still compared.
- **Fail-closed:** any `Read` rule not shaped `Read(//…)` becomes `/` (`leaf_confine.py:866-868`). `Edit(...)` and `Bash(...)` rules are skipped (`:864`). This matches the brief's Cases.
- **Error handling:** `_harness_read_denies` runs outside `_operator_denies`' best-effort `try`. A raise there would fail the seed, which is fail-closed and correct for a guard. Non-strict `os.path.realpath` does not raise for loops or missing paths, and harness rule paths never contain a NUL.

Notes (advisory, none blocking):

- `template/src/pdca_harness/leaf_confine.py:875` (efficiency, P3-grade): `_physical_twin` runs `os.path.realpath` once per `Read` rule, before the dedup at `:876`. That includes the three `_CLAUDE_PROJECT_DENIES` rules per spelling, which all cut to the same `projects` path, and one rule per past-session folder. The docstring at `:859` says some hosts have thousands of these. Deduping the cut paths before resolving them (for example, resolving over `dict.fromkeys(paths)`) gives the same result and skips the repeated realpath walks. This is cheap either way and needs no human.
- `template/src/pdca_harness/leaf_confine.py:850-855` and `docs/05-check.md:1107-1108` (scope note, informational): also comparing each rule's **physical twin** goes a little beyond the brief's "What is compared" line. Through it, an operator allow is now dropped when it lies under the place a harness-denied config-dir entry links to. This follows the brief's invariant ("reaches nothing the harness denies by ANY channel") and its fail-closed rule, it matches how Claude Code applies a rule (`_physical_twin`, `:379-392`), and it is pinned by `template/tests/test_operator_allow_read_carry.py:150-163`. I'm not raising it as a defect. The human may want to know at sign-off that the drop set is a little wider than the brief's bullet list.
- `template/src/pdca_harness/leaves.py:120` (no action): the new `_harness_read_denies` is re-imported into `leaves`, though nothing there calls it. That follows the stated convention at `leaves.py:107-109`, which imports every name `leaf_confine` defines. Not a finding.

Tests: the new cells use the production package through the real reviewer and advisory spawn sites (`test_operator_allow_read_carry.py:83-87`). They can fail, as the C4 red leg shows. They cover the brief's cells (a) to (d), plus three cells beyond the brief: a line break or other character in the path, the physical twin, and a `Read` rule with no absolute path. `enterContext` (`:52`, `:56`) needs Python 3.11 or later, which `requires-python = ">=3.11"` (`template/pyproject.toml.jinja:10`) already guarantees. No rubric defect class applies: there are no bundle, branch or tracker writes, no Markdown parsing, no workflow, and no template/rendered doc pair for `docs/05-check.md`.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T5 Judgment — Confirm the affected-path prior-art search is complete before sign-off — Plan records a merged and closed-PR search for the policy code, but the supplied single-commit target and bundle cannot establish full merged and rejected-PR coverage for the changed paths (`brief.md:37`, `docs/05-check.md:1218`).
- [x] Validation — fitness-to-purpose — Decide whether the observed seed behavior is sufficient for sign-off — both real spawn paths produced the expected policy in the offline test, which observes the JSON at CLI launch without exercising live vendor enforcement (`template/tests/test_operator_allow_read_carry.py:74`, `docs/05-check.md:1101`).
- [x] **The fail-closed rule meets the harness's own wildcard Read rules, and the brief does not say which wins.**
- [x] **The brief does not say which entries of `permissions.deny` count as "the harness's Read-tool denies".**
- [x] **The seed's consumers: the brief says "both spawn sites (reviewer and advisory)" and "out of scope: the builder's seed", but the code has one shared path.**
- [x] **The host OS cell is half said.**
- [x] **Criterion (b) cannot tell a general fix from a `/proc`-only special case, although the brief says it does.** The brief says (b) shows "the rule is general, not a `/proc` special case" by patching `leaf_confine._PROC_READ_DENY`. That constant is the very value a special-case fix would read. Take an implementation that strips `_PROC_READ_DENY` to a path and appends it to the `harness` list at `:847`. It never looks at `policy["permissions"]["deny"]`, yet it passes (b), because `:671` reads the patched global at call time. The invariant the brief restores is "by ANY channel it writes … Read-tool rule". To test that, (b) must add a harness Read rule that is *not* `_PROC_READ_DENY` and is not covered by `denyRead`. One way: put an extra `Read(//srv/harness-only/**)` into `policy["permissions"]["deny"]` before calling `_carry_operator_denies`. Another: have the cell assert that the comparison uses the seeded `permissions.deny`. As written, (b) gives a false sense of generality.
- [x] **Some (a)/(b) cells can be green on the unpatched tree unless each cell states the operator `denyRead` it depends on.** An allow is carried only if it lies under the operator's own `denyRead` with `..` folded, in its *as-written* spelling (`_at_or_under(folded, anchors)`, `:812-813`). The anchors are spellings of the operator's deny paths (`:803-806`), not of the allow's link targets.
- [x] **The wildcard case rests on an assumption that nothing checks.** The brief's Cases say every wildcard harness Read rule (`:607`, `_CLAUDE_PROJECT_DENIES`) "lies inside a config dir already in `denyRead`", so the allow is "dropped by that entry already". That matches `:682-683`, which adds every config-dir spelling to `deny_read`. But `_reaches` (`:~`, docstring "``?``, the one wildcard") treats `*` literally. So a fix that feeds those rules to `_meets` unchanged is correct only because of that coverage. Since the brief says "Do not weaken this", it should either require a cell (or an assertion in the code) that every harness Read rule containing `*` lies under a harness `denyRead` entry, or tell Do to strip from `**`/`*` onward before comparing. Otherwise, a later change to how config dirs are denied silently reopens this bug class, and nothing in (a)–(c) catches it.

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
- By / date: Eduard Ralph / 2026-12-22

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (sign-off): decide whether to backport this fix to `release/0.60`, which has the same defect.
- Follow-up (sign-off): the denies the claude builder adds after the operator carry (`leaves.py:4426-4427`) are still not compared with carried `allowRead` entries.
