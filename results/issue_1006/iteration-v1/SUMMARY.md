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

Review #1006 to ensure confined Claude Check leaves carry operator read exceptions only when they are clear of both harness deny channels.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The promised outcome is observable in the seed at both Check spawn sites, with explicit controls for valid operator exceptions and wildcard deny coverage (`brief.md:7`, `brief.md:24`). |
| C2 Reproduction (red pre-fix) | PASS | With the fix stashed, all seven forbidden cases carried the exception at each spawn site. The safe exception and wildcard check passed (`template/tests/test_operator_allow_read_carry.py:122`, `gate-logs/C4-verify.log:16`). |
| C3 Change | PASS | The change stays within seed comparison and its documentation. The shared builder seed receives the stricter comparison within the approved scope (`template/src/pdca_harness/leaves.py:4422`, `docs/05-check.md:1102`). |
| C4 Verification (red→green) | PASS | The independent run produced 14 assertion failures across the two sites before the fix and five passing tests after restoring it, matching the frozen gate (`template/tests/test_operator_allow_read_carry.py:127`, `gate-logs/C4-verify.log:274`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the comparison account for generated Read rules containing a line break. The harness formatter preserves the line break and the new parser returns no comparison path for that rule, leaving its coverage out of the allow decision (`template/src/pdca_harness/leaf_confine.py:293`, `template/src/pdca_harness/leaf_confine.py:312`, `template/src/pdca_harness/leaf_confine.py:853`). |
| T1 Structure | PASS | The shared seed applies the comparison before serialization, so reviewer and advisory decisions use the same policy with the existing fail-closed seed boundary (`template/src/pdca_harness/leaf_confine.py:1303`, `template/src/pdca_harness/leaf_confine.py:1315`). |
| T2 Shape | PASS | Independent docs lint, the 80-page render and link audit, and the remaining docs workflow checks passed on the patched tree (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:11`). |
| T3 Runtime | PASS | The existing operator-deny test and 15 other targeted regressions passed locally. The frozen gate records 62 passing root tests and 4,188 offline driver tests with five skips (`template/tests/test_driver_slice.py:2446`, `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3881`). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check. The substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | PASS | The affected-path history and closed-unmerged file lists support proceeding with this scope. The prior confinement work explicitly left this comparison for a follow-up (`brief.md:37`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the resulting seed policy meets the intended operator trust boundary and whether to commission a separate release/0.60 backport for operators on that release (`docs/05-check.md:1098`, `brief.md:20`). |

- **Prior art by path.** GitHub reported that main matched the reviewed base. The production file's merged history starts at the #1196 move, docs 05 has earlier changes, and the new test has no merged history. Among 14 closed-unmerged PRs, #598, #599, and #600 touched docs 05, while #967, #975, #983, and #1088 touched the predecessor module. Their changes address gate or lane behavior. The merged #996 records the missing Read-rule comparison as follow-up work. [Base comparison](https://github.com/eduralph/pdca-harness/compare/3047b92051ba5b622479c9be3356e99cbf175829...main), [Confinement move](https://github.com/eduralph/pdca-harness/pull/1196), [Predecessor PR](https://github.com/eduralph/pdca-harness/pull/996).
- **Verification scope.** The red→green rerun exercised policy JSON and stderr at the real reviewer and advisory entry points with the vendor executable stubbed, as specified in the brief. The complete T3 result comes from the frozen suite run at `gate-logs/T3-suite.log:95` and `gate-logs/T3-suite.log:3881`. The local checkout held one base commit and lacked an importable Copier.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1006 (operator allowRead checked against the harness's Read denies)

Lenses: correctness bugs the patch introduces, and reuse, simplification or efficiency. Every citation is to `$PDCA_TARGET` with the patch applied.

**Verdict: clean on both lenses.** I found nothing that needs a human or another build round. The notes below are advisory only. None is tagged NEEDS-HUMAN.

## Correctness — checked, no defect found

- `template/src/pdca_harness/leaf_confine.py:843-863`: `_read_rule_paths` handles every shape the harness writes correctly.
  - `Read(//abs/**)` maps to `/abs` and `Read(//abs)` maps to `/abs` (`_read_rule`, `:315`).
  - `Read(//cfg/projects/*/*.jsonl)` maps to `/cfg/projects` (`:607`, `:268`).
  - `Read(//proc/**)` maps to `/proc` (`:233`).
  - Components holding `?` (from `_rule_path` or `_rule_name`) are kept, and `_meets`/`_reaches` treat `?` as a wildcard (`:365-376`, `:733-737`).
  - A rule like `Read(//*)` collapses to `/`, which fails closed. The `or "/"` at `:862` covers it.
  - `Edit(...)` and `Bash(...)` rules are skipped (`:853`).
- `leaf_confine.py:874-876`: the extra paths are only used in the comparison, so nothing extra is written to `denyRead`. Line `:877` still merges only `filesystem["denyRead"] + paths`. The seed's deny policy is unchanged and only the allow decision gets stricter, as the Scope asks.
- `leaf_confine.py:1303-1305`: at both Check spawn sites, `permissions.deny` holds only `_deny_credentials` output when the carry runs. So the operator's own `Read(...)` rules (appended at `:884`, after the comparison) are correctly not compared, as the brief keeps out of scope.
- The builder's extra denies are added after the carry (`leaves.py:4422-4427`), which matches the stated scope.
- The tests can fail. `gate-logs/C4-verify.log` shows 14 subtest failures on the unpatched tree, each an allow being carried, for example `'~/p/self' was carried`, and green with the patch. This also shows that the `_deny_credentials` wrapper in cell (b) (`template/tests/test_operator_allow_read_carry.py:144-155`) takes effect. If it did not, the (b) cells could not go green after the fix, because nothing would deny `/srv/harness-only`.

## Advisory notes (no action required)

- `template/src/pdca_harness/leaf_confine.py:856-858`: no test covers the fail-closed branch for a Read rule that is not absolute (anything other than `//`, which becomes `/` and drops every allow). No harness code path writes such a rule before the carry today (see `:1303-1305` above), so this is defensive code, and it fails closed as the rubric's "a guard fails closed" asks. A one-line unit cell calling `_read_rule_paths(["Read(~/x)", "Edit(//y)"]) == ["/"]` would pin it, but that is optional (P3 at most).
- `template/tests/test_operator_allow_read_carry.py:177-183`: cell (d) works out where each wildcard rule's path stops with its own `"*" in part` cut instead of calling `_read_rule_paths`. This looks deliberate, so the guard does not depend on the code it checks, and I don't count it as a reuse defect. It only recognises `*`, but the harness writes no other glob character in Read rules (`_rule_path` and `_rule_name` turn them into `?`, `:293-309`), so it is adequate.
- Efficiency, `leaf_confine.py:874-876` / `:815-816`: the comparison list now also holds one path per config-dir entry and per `projects` folder. On a host with many session folders, that is a few hundred extra `_meets` calls per operator allow. This runs once per leaf spawn and is negligible. Many of those paths already lie under a `denyRead` entry and could be pruned, but that adds code and saves nothing measurable. I don't recommend it.
- `docs/05-check.md:1101-1109`: the sentence now matches the code. No rendered or template copy of this text exists (only `docs/05-check.md` holds it), so the rule that template and rendered output stay in step is not affected.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Make the comparison account for generated Read rules containing a line break. The harness formatter preserves the line break and the new parser returns no comparison path for that rule, leaving its coverage out of the allow decision (`template/src/pdca_harness/leaf_confine.py:293`, `template/src/pdca_harness/leaf_confine.py:312`, `template/src/pdca_harness/leaf_confine.py:853`).
- [ ] Validation — fitness-to-purpose — Decide whether the resulting seed policy meets the intended operator trust boundary and whether to commission a separate release/0.60 backport for operators on that release (`docs/05-check.md:1098`, `brief.md:20`).
- [ ] **The fail-closed rule meets the harness's own wildcard Read rules, and the brief does not say which wins.**
- [ ] **The brief does not say which entries of `permissions.deny` count as "the harness's Read-tool denies".**
- [ ] **The seed's consumers: the brief says "both spawn sites (reviewer and advisory)" and "out of scope: the builder's seed", but the code has one shared path.**
- [ ] **The host OS cell is half said.**
- [ ] **Criterion (b) cannot tell a general fix from a `/proc`-only special case, although the brief says it does.** The brief says (b) shows "the rule is general, not a `/proc` special case" by patching `leaf_confine._PROC_READ_DENY`. That constant is the very value a special-case fix would read. Take an implementation that strips `_PROC_READ_DENY` to a path and appends it to the `harness` list at `:847`. It never looks at `policy["permissions"]["deny"]`, yet it passes (b), because `:671` reads the patched global at call time. The invariant the brief restores is "by ANY channel it writes … Read-tool rule". To test that, (b) must add a harness Read rule that is *not* `_PROC_READ_DENY` and is not covered by `denyRead`. One way: put an extra `Read(//srv/harness-only/**)` into `policy["permissions"]["deny"]` before calling `_carry_operator_denies`. Another: have the cell assert that the comparison uses the seeded `permissions.deny`. As written, (b) gives a false sense of generality.
- [ ] **Some (a)/(b) cells can be green on the unpatched tree unless each cell states the operator `denyRead` it depends on.** An allow is carried only if it lies under the operator's own `denyRead` with `..` folded, in its *as-written* spelling (`_at_or_under(folded, anchors)`, `:812-813`). The anchors are spellings of the operator's deny paths (`:803-806`), not of the allow's link targets.
- [ ] **The wildcard case rests on an assumption that nothing checks.** The brief's Cases say every wildcard harness Read rule (`:607`, `_CLAUDE_PROJECT_DENIES`) "lies inside a config dir already in `denyRead`", so the allow is "dropped by that entry already". That matches `:682-683`, which adds every config-dir spelling to `deny_read`. But `_reaches` (`:~`, docstring "``?``, the one wildcard") treats `*` literally. So a fix that feeds those rules to `_meets` unchanged is correct only because of that coverage. Since the brief says "Do not weaken this", it should either require a cell (or an assertion in the code) that every harness Read rule containing `*` lies under a harness `denyRead` entry, or tell Do to strip from `**`/`*` onward before comparing. Otherwise, a later change to how config dirs are denied silently reopens this bug class, and nothing in (a)–(c) catches it.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the comparison account for generated Read rules containing a line break. The harness formatter preserves the line break and the new parser returns no comparison path for that rule, leaving its coverage out of the allow decision (`template/src/pdca_harness/leaf_confine.py:293`, `template/src/pdca_harness/leaf_confine.py:312`, `template/src/pdca_harness/leaf_confine.py:853`).. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-22

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
