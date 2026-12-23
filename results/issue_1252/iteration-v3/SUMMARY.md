# Result — issue 1252 / dependency-marker-needs-a-dependency

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: `assemble._declared_external_deps` (`template/src/pdca_harness/assemble.py:1070-1091`) takes every build-notes line that starts with `NEEDS-HUMAN` and contains "external dependency" anywhere. A sentence that wraps just before those words ("…there is no" / "NEEDS-HUMAN external dependency.") becomes the open §6 item "external dependency.", and `NEEDS-HUMAN external dependency: none` becomes one too. `dependency_halt.declared_dependencies` (`dependency_halt.py:76-96`) reads the same parser, so the Do-exit adjudication sees the same false declarations. Fault 2 of #642.
- Success criterion: In `template/tests/test_dependency_marker_prose.py`:
  - (a) `assemble._declared_external_deps` returns `[]` for each line in the "not an item" lists under **Cases**, and `dependency_halt.declared_dependencies` returns `[]` for it as well.
  - (b) For each entry in the "still an item" list, `_declared_external_deps` returns exactly one item and `declared_dependencies` exactly one name, and both contain the dependency. The two empty-separator entries return one item and no name. The test does not pin the exact text where today's carries stray markup (`** qemu`, `(protoc): no compiler`): that is a known defect, out of scope here, and its fix must not have to rewrite this test.
  - (c) Through `assemble.assemble_summary`, a build-notes file holding all the "not an item" lines and one documented declaration puts exactly one dependency row in §6, the declared one.

  The `_declared_external_deps` half of (a), and (c), fail on the unpatched tree; (b) guards the fix.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: Which build-notes lines count as a declared external dependency, plus one sentence in `docs/04-do.md` (the paragraph at `:289-300`) saying that a line which names no dependency, or says `none` or `n/a`, declares nothing, and the parser's docstring, which describes today's match. `dependency_halt.py` needs no change. / out of scope: the marker's wording in `template/agents/builder.md.jinja`; the text of an item that is still returned (stray `**` included); how `declared_dependencies` cuts the name out of an item; the plural "external dependencies", which is not read today; everything about the deferred ledger; #606 and #607.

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

Review the fix that keeps prose, empty markers, and `none` placeholders out of §6 and Do-exit while preserving real dependency declarations.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines red and green outcomes for both readers and §6, and explicitly accepts the ambiguous prose shapes that can still cost a sign-off tick (`brief.md:5`, `brief.md:19`, `brief.md:50`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the nine regression tests reported 57 assertion failures, including bogus prose and `none` rows in the assembled §6 (`template/tests/test_dependency_marker_prose.py:238`, `gate-logs/C4-verify.log:990`). |
| C3 Change | PASS | The patch addresses classification at the common entry point for §6 and Do-exit, within the brief's parser, documentation, and regression-test scope (`template/src/pdca_harness/assemble.py:441`, `template/src/pdca_harness/dependency_halt.py:87`, `docs/04-do.md:300`). |
| C4 Verification (red→green) | PASS | After restoring the patch, all 97 focused and adjacent tests passed, including the §6 integration assertion, and the nine new tests passed in a rendered instance (`template/tests/test_dependency_marker_prose.py:237`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:1082`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve literal names inside code spans so Do-exit and §6 retain real dependencies, and recognize linked Setext headings and ATX headings after commented fences so empty markers stop creating false §6 items (`template/src/pdca_harness/assemble.py:1077`, `template/src/pdca_harness/assemble.py:1108`, `template/src/pdca_harness/assemble.py:1134`, `template/src/pdca_harness/assemble.py:1177`). |
| T1 Structure | PASS | A single production parser serves both readers, and CI's rendered-suite discovery reaches the new regression file (`template/src/pdca_harness/dependency_halt.py:87`, `template/tests/test_dependency_marker_prose.py:22`, `tests/test_render_and_run.py:81`). |
| T2 Shape | PASS | The documentation passed local lint, an 80-page render and internal-link audit, and the workflow's relative-link and ADR checks (`docs/04-do.md:300`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | Local driver discovery passed with 4,192 tests and 35 skips. The frozen run passed the 62-test root suite and the 4,192-test driver suite with five skips. Release-update compatibility relies on the frozen run because the scratch target has no release tags (`gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3895`). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check and the substantive audit re-runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | PASS | Affected-path history and PR checks showed no competing parser fix, and upstream `main` matched the verified base (`brief.md:57`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm at sign-off that the four declaration forms cover real build notes and that the accepted ambiguous prose rows are worth the cost of retaining legitimate declarations (`brief.md:20`, `brief.md:50`, `brief.md:52`). |

### Production probes

- A single-backtick code span containing `_none_` or `none``tool` produced one item and one name on the base. Both readers returned `[]` on the patch. Markdown renders each entire name as literal code (`template/src/pdca_harness/assemble.py:1077`, `template/src/pdca_harness/assemble.py:1134`).
- `NEEDS-HUMAN external dependency:\n\n[Setup](https://example.com)\n-----` produced `- [ ] external dependency:` in the real summary. The link text is a valid Setext heading. An HTML comment containing a fence opener before the empty marker also caused a false row when the marker was followed by `# Next section` (`template/src/pdca_harness/assemble.py:1089`, `template/src/pdca_harness/assemble.py:1103`, `template/src/pdca_harness/assemble.py:1177`, `template/src/pdca_harness/split.py:78`).
- The added test imports the production package, and its control declaration produced exactly one §6 row and one Do-exit name in the independent probe (`template/tests/test_dependency_marker_prose.py:22`, `gate-logs/C5-prod-path.log:10`).

### Prior art

I checked merged history by affected path and inspected the changed files of closed-unmerged PRs #983, #975, #967, #600, #599, and #598 and open PRs #1254 and #1256. None of those patches changed the dependency parser. The archived rejection of the stricter dash rule is recorded in the brief, and the current tests retain a dash-only declaration (`brief.md:57`, `template/tests/test_dependency_marker_prose.py:97`). [Original parser](https://github.com/eduralph/pdca-harness/pull/254), [Do-exit integration](https://github.com/eduralph/pdca-harness/commit/6f32bd59f4739cfa4310739f26d7a50eeeca8453).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue #1252 (correctness + reuse/simplification)

Inputs: patch.diff, brief.md, check-gates.json, gate-logs/. Every line cited below is in the patched target at `$PDCA_TARGET`. I probed the patched parser directly (`assemble._declared_external_deps` and `dependency_halt.declared_dependencies`) with about 20 edge-case lines beyond the test lists, and timed it on long lines.

**Result: no correctness bug introduced by this diff, and no NEEDS-HUMAN item.** Every brief case behaves as specified. The two readers still share one parser. The new test can fail: C4 shows 57 subtest failures on the unpatched tree. The suites the brief says must stay unchanged pass under T3. What follows is for information only. Each item matches the brief's rule or its accepted costs.

- `template/src/pdca_harness/assemble.py:1073`: the separator class `[:—–-]+` also matches a hyphen with no space before it. So `NEEDS-HUMAN external dependency-free build is fine.` becomes the item `external dependency-free build is fine.`, and the halt reads the name `free build is fine.`. The brief lists `-` as a separator, and its precedence clause says a line that reads two ways counts as an item. That makes this the "false row stays" cost the brief accepted, not a defect. I note it only so a future reader of #1252 knows the case was seen.
- `template/src/pdca_harness/assemble.py:1093-1113`: `NEEDS-HUMAN external dependency:` followed by a blank line, `protoc`, then `---` returns `[]`. In CommonMark that is a Setext heading `protoc`, so under the brief's rule ("next non-blank line is a heading ⇒ not an item") this is correct. The same case without the blank line stays an item, and the tests pin that ("a bare name above a rule"). No action.
- `template/src/pdca_harness/assemble.py:1178-1180`: reuse is sound. The lookahead reuses `split._unfenced`, and `split` imports only `state`, so there is no import cycle. Fenced marker lines are still read as markers, as they were before; only the lookahead uses the fence flag, and a test depends on that. `lines[i + 1:]` copies the rest of the file once per `NEEDS-HUMAN` line. That cost is negligible for build-notes, so no change is needed.
- `template/src/pdca_harness/assemble.py:1084`: `_EMPHASIS_RE` is rewritten in a loop. I checked it for runaway cost: about 0.03 s on an 8 KB line full of emphasis pairs, and about 0.45 s on a 33 KB line. Not a hot path, so no concern.
- `docs/04-do.md:300-301`: the new sentence ("A line that names no dependency … declares nothing") leaves out one exception. A marker that ends in its separator, with its value on the next line, still opens an item. The docstring at `assemble.py` (`_declared_external_deps`) does state that exception, so this is a wording nit and not worth a round.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Preserve literal names inside code spans so Do-exit and §6 retain real dependencies, and recognize linked Setext headings and ATX headings after commented fences so empty markers stop creating false §6 items (`template/src/pdca_harness/assemble.py:1077`, `template/src/pdca_harness/assemble.py:1108`, `template/src/pdca_harness/assemble.py:1134`, `template/src/pdca_harness/assemble.py:1177`).
- [ ] Validation — fitness-to-purpose — Confirm at sign-off that the four declaration forms cover real build notes and that the accepted ambiguous prose rows are worth the cost of retaining legitimate declarations (`brief.md:20`, `brief.md:50`, `brief.md:52`).
- [ ] **The name comes straight after the words, with no separator.** The general rule ("What follows the words is neither a separator (`:`, `—`, `–`, `--`, `-`) nor a parenthesis that a separator follows") classifies these lines as **Not an item**:
- [ ] **A declaration that wraps after the separator.** The parser reads one line at a time (`assemble.py:1084` `splitlines()`). The brief makes `NEEDS-HUMAN external dependency:` and `… —` with no value **Not an item**. It does not say what happens when the value is on the next line, for example:
- [ ] **The words appear more than once in a line, and it is unclear what "listed" covers.** The "not an item" example ``NEEDS-HUMAN item by design. No external dependency was missing: …`` shows that the words need not follow the marker directly. The brief never says which occurrence the separator test reads. Take `NEEDS-HUMAN external dependency. A real external dependency: protoc — missing`:
- [ ] **The general "prose" rule drops real declarations, which goes against the brief's own invariant and its fail-closed rule.** The brief defines "Not an item" as any line where "What follows the words is neither a separator (`:`, `—`, `–`, `--`, `-`) nor a parenthesis that a separator follows". It also says that backticks around the words are emphasis. Two lines it never lists fall under that rule:
- [ ] **Criterion (b) freezes known-bad names as the expected output.** "both functions return exactly what they return today: the same item text and the same dependency name". I measured what they return today. `**NEEDS-HUMAN external dependency:** qemu — no image to boot` gives the name `'** qemu'`, and `NEEDS-HUMAN external dependency (protoc): no compiler` gives the name `'(protoc): no compiler'`. Neither can match a `[[doctor.checks]]` id, so the halt will never confirm them. Cutting the name out is out of scope, and that's fine. But writing these strings into a new test as "correct" means the next fix has to rewrite this test. (b) should check that a non-empty item and name come back for these lines and leave the exact name alone. Otherwise the brief should state outright that it is pinning a defect.
- [ ] **The tracker record is missing from the inputs.** The bundle holds only `brief.md`. There is no `notes.json`, no `sources/` and no `dependency-state.json`, and `gh` is not authenticated on this host. So I could not check the problem statement against the #642 thread ("Fault 2 of #642", the four unpublished attempts, the sign-off rejection of attempt 4). I also could not resolve the `Conflicts with: 1253, 710` ids. In the target source, #250 and #341 match what the brief says (`assemble.py:1071`, `dependency_halt.py:79-82`). The thread-dependent claims are unchecked, and the human should confirm them at sign-off.
- [ ] **The scope is one fix plus a docs sentence, but the parser docstring change is put under the wrong label.** "Supersedes: none. The parser's docstring describes today's match and is updated with it" is in-scope work, but it is filed under Supersedes. Also, the comment at `dependency_halt.py:66-69` ("The marker's remainder after `assemble._declared_external_deps` strips `NEEDS-HUMAN`") describes the item shape. It needs no change unless the item text changes, which the brief rules out. Minor; noted so Do doesn't touch `dependency_halt.py` because of it.
- [ ] T5 Judgment — Confirm merged and closed or rejected work by path for `docs/04-do.md` and the new test — Plan records both checks for `assemble.py`, and the one-commit target cannot corroborate the remaining paths (`brief.md:57`).
- [ ] `template/src/pdca_harness/assemble.py:1077`: the separator regex accepts an unspaced `-` right after the words. A hyphenated compound in a wrapped sentence therefore counts as a declaration. `NEEDS-HUMAN external dependency-free build, nothing missing.` becomes a §6 item, and the halt reads `free build, nothing missing.` as its name. The brief lists a bare `-` as a separator and says an ambiguous line stays an item, so this follows the rule as written. Even so, it is the kind of prose false row #1252 was meant to remove, and the brief's list of accepted costs does not name it. A human should decide whether `-` (unlike `:`) needs a space after it, or whether this joins the accepted false rows. The cost is limited: the halt name does not resolve, so the full Check runs.
- [ ] T5 Judgment — Confirm prior-art coverage for the changed Do guide and new test path — Plan records a path-based merged and closed/rejected review for the parser and halt, while the supplied one-commit snapshot cannot establish coverage of the other files (`brief.md:57`).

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
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve literal names inside code spans so Do-exit and §6 retain real dependencies, and recognize linked Setext headings and ATX headings after commented fences so empty markers stop creating false §6 items (`template/src/pdca_harness/assemble.py:1077`, `template/src/pdca_harness/assemble.py:1108`, `template/src/pdca_harness/assemble.py:1134`, `template/src/pdca_harness/assemble.py:1177`).. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-22

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
