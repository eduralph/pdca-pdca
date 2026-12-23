# Result — issue 1252 / dependency-marker-needs-a-dependency

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: `assemble._declared_external_deps` (`template/src/pdca_harness/assemble.py:1070-1091`) takes every build-notes line that starts with `NEEDS-HUMAN` and contains "external dependency" anywhere. A sentence that wraps just before those words ("…there is no" / "NEEDS-HUMAN external dependency.") becomes the open §6 item "external dependency.", and `NEEDS-HUMAN external dependency: none` becomes one too. `dependency_halt.declared_dependencies` (`dependency_halt.py:76-96`) reads the same parser, so the Do-exit adjudication sees the same false declarations. Fault 2 of #642. The same line match also misses a declared dependency when a bullet stands before bold (`- **NEEDS-HUMAN …`), or when the line starts with `+` or `__`; this brief fixes that too, as a second, intended change.
- Success criterion: In `template/tests/test_dependency_marker_prose.py`:
  - (a) For each line in the two "Not an item" lists under **Cases**, `assemble._declared_external_deps` returns `[]`, and so does `dependency_halt.declared_dependencies`.
  - (b) For each line in the "Still an item" list, `_declared_external_deps` returns exactly one item and `declared_dependencies` exactly one name, and both contain the dependency. For each line in the "Empty marker" list, `_declared_external_deps` returns exactly one item, whatever stands below the line. The test does not pin the exact text where today's carries stray markup (`** qemu`, `(protoc): no compiler`, the name `**` for the bold empty marker): that is a known defect, out of scope here, and its fix must not have to rewrite this test.
  - (c) Through `assemble.assemble_summary`, a build-notes file holding all the "Not an item" lines and one documented declaration puts exactly one dependency row in §6, the declared one.

  The `_declared_external_deps` half of (a), and (c), fail on the unpatched tree. (b) guards the fix: it passes there too, except for the three lines marked "new", which fail there.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: Which build-notes lines count as a declared external dependency, decided from that one line alone. This covers what follows the words and which characters may stand before `NEEDS-HUMAN`; the wider prefix (see **Cases**) is intended, not scope creep. Plus the parser's docstring, which describes today's match, and one sentence in `docs/04-do.md` (the paragraph at `:289-304`) saying that a marker line that only runs on in prose, or says `none` or `n/a`, declares nothing. Neither text may say that an empty marker is dropped. `dependency_halt.py` needs no change. / out of scope: **reading any line other than the marker line** (the value, a heading or another marker below it, a code fence or comment around it); the marker's wording in `template/agents/builder.md.jinja`; the text of an item that is still returned (stray `**` included); how `declared_dependencies` cuts the name out of an item; the plural "external dependencies", which is not read today; a marker behind anything other than the accepted prefix (`1.`, `>`, `###`, `- [ ]`, `- [x]`, `|`, a backtick, `•`), which is not read today and stays unread; everything about the deferred ledger; #606 and #607.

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

Fix external-dependency markers in build notes so §6 and Do exit ignore prose and explicit absence while retaining named dependencies and empty separator markers.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines an offline, falsifiable line-level contract for both readers, including the accepted prefix expansion and the deliberate cost of keeping empty markers (`brief.md:18`, `brief.md:26`, `brief.md:56`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the added suite produced 48 assertion failures, including the wrapped prose and explicit absence cases and the extra §6 rows (`template/tests/test_dependency_marker_prose.py:184`, `template/tests/test_dependency_marker_prose.py:244`). |
| C3 Change | PASS | The change stays within the approved one-line classification, documentation and tests. Both consumers still share the parser, so the two decisions have one source (`template/src/pdca_harness/assemble.py:1122`, `template/src/pdca_harness/dependency_halt.py:87`, `docs/04-do.md:300`). |
| C4 Verification (red→green) | PASS | After restoring the patch, all 8 regression tests and all 96 tests across the four focused suites passed locally. The frozen C4 log records the same 48 pre-fix assertion failures and an 8-test pass with the fix (`template/tests/test_dependency_marker_prose.py:175`, `gate-logs/C4-verify.log:14`, `gate-logs/C4-verify.log:792`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve the full literal name before checking for explicit absence — a valid code span with an internal run of two backticks returned one item in both readers on the base and zero after the patch, hiding a declared dependency from §6 and Do exit. Add coverage for the reproduced cases below (`template/src/pdca_harness/assemble.py:1077`, `template/src/pdca_harness/assemble.py:1079`, `template/src/pdca_harness/assemble.py:1085`, `template/tests/test_dependency_marker_prose.py:111`). |
| T1 Structure | PASS | The regression is discoverable in the shipped driver suite and exercises the production readers and §6 assembly. The production-import scanner also passed locally (`template/tests/test_dependency_marker_prose.py:18`, `template/tests/test_dependency_marker_prose.py:257`, `tests/test_render_and_run.py:81`). |
| T2 Shape | PASS | Local docs lint, the 80-page render and internal-link audit, the checker tests, and the base-version relative-link and ADR checks passed. Both frozen docs logs also show clean render and link audits (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:15`, `gate-logs/host-ci-docs.log:14`). |
| T3 Runtime | PASS | The frozen run completed 62 root tests and 4,198 driver tests with five driver skips. The local focused rerun passed all 96 tests, and the review copy has no release tags for the full update-compat run (`gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3895`, `tests/test_update_compat.py:248`). |
| T4 Contribution | N/A | The gate ran before the contribution artifacts were drafted. The substantive audit of the PR description and commit message is due at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the recorded prior-art pass still covers the reviewed base — the brief records a path-based search of merged and closed/rejected work at `3047b92`, while the review copy exposes a single synthetic commit based on `463654a` with no remote, so the intervening history and closed corpus could not be independently checked (`brief.md:61`, `docs/05-check.md:1218`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the one-line rule's agreed tradeoff fits sign-off — empty separator markers can still cost a manual tick, and malformed prose-shaped names can be missed. The acceptance decision concerns those deliberate limits after the named-dependency regression is addressed (`brief.md:54`, `brief.md:55`, `template/src/pdca_harness/assemble.py:1114`). |

### C5 reproduction

Run the following from the target's `template/` directory. I ran it with the patch stashed and again with the patch restored. Each line produced one item in each reader on the base and zero on the patched tree. I also ran the first line through `assemble_summary` and observed one open §6 row on the base and zero after restoring the patch.

```sh
PYTHONPATH=src python3 -B - <<'PY'
from pdca_harness import assemble, dependency_halt

for line in (
    "NEEDS-HUMAN external dependency `none`` tool`",
    "NEEDS-HUMAN external dependency: `none`` — helper`",
    "NEEDS-HUMAN external dependency: none..",
):
    print(repr(line))
    print(assemble._declared_external_deps(line))
    print(dependency_halt.declared_dependencies(line))
PY
```

In the first two lines, the two-backtick run is literal text inside the single-backtick delimiters. The patched matcher ends the candidate early, and the absence check accepts the extra backtick. The third line has two periods, which the absence check accepts even though the brief allows one optional final period. Keep these declarations visible in both readers while preserving the rejection of a code span containing only `none` or `n/a` (`brief.md:19`, `brief.md:20`, `template/src/pdca_harness/assemble.py:1075`, `template/src/pdca_harness/assemble.py:1085`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue #1252 (dependency marker needs a dependency)

Lenses: correctness bugs the patch introduces, and reuse, simplification or efficiency. Every citation is on the target at `$PDCA_TARGET`.

**Verdict: I found no correctness defect in this diff. I found no NEEDS-HUMAN item.**

## What I checked

- **The rule gives each brief line its listed verdict.** I ran both readers (`assemble._declared_external_deps` and `dependency_halt.declared_dependencies`) on extra edge cases. Bulleted and `[impl]`-tagged markers, tab indents, `n/a — …`, `(none) (protoc)` and a non-breaking space before the dash all behave as the brief's rule and its fail-closed clause say. The readers still share one parser (`template/src/pdca_harness/dependency_halt.py:87`). `dependency_halt.py` is unchanged, as the brief asks.
- **Item text is cut from the original line, not the rewritten one.** `_UNDERSCORE_PAIR_RE` rewrites `_x_` to `*x*` only on a local copy in `_names_external_dep` (`template/src/pdca_harness/assemble.py:1094-1095`). The item is still cut from the original `line` (`assemble.py:1123-1125`), so the text of an item that is still returned keeps today's form, as Scope requires.
- **The rewrite loop always ends.** Each pass that finds a match replaces at least one `_…_` pair, so the number of underscores goes down every time (`assemble.py:1094-1095`).
- **The wider prefix still reads every prefix read today.** `[-*+_\s]*needs-human` (`assemble.py:1073`) covers the old `strip().lstrip("-*").strip()` prefixes. It does not read the block-structure prefixes the brief keeps unread. The test checks those in `UNREAD`.
- **The tests can fail, and they exercise production code.** The C4 log (`gate-logs/C4-verify.log`) shows 48 failures on the unpatched tree. They are exactly the PROSE and NONE lines the old prefix already read, the Section6 test, and the four lines behind the new prefix. No old NAMED line regressed, which matches the brief's "(b) passes there too, except …". C5 confirms that the test imports `pdca_harness`. T3 passes: 4198 tests OK, including the three existing suites the brief requires to stay green unchanged.
- **Docs and template are in step.** `docs/04-do.md` has no rendered copy under `template/`. The new sentence (`docs/04-do.md:300-301`) does not say that an empty marker is dropped, as the brief requires.

## Minor notes (P3, no action needed)

- **The rewrite loop scans twice per pass.** `template/src/pdca_harness/assemble.py:1094-1095` calls `search` and then `sub` on every pass. A `subn` loop (`line, n = RE.subn(...)` until `n == 0`) gives the same result with half the scans. This is cosmetic: the loop runs only on marker lines.
- **Separator values can be slow on absurd lines.** The lazy `.*?` value with its spaced-dash lookahead (`assemble.py:1077`, the `_SPACED_DASH` alternation) is quadratic in line length. My probe took about 1.3 s for a 20,000-space line after `external dependency:` and under 0.5 s at 5,000. A real build-notes line is far shorter, so this has no practical effect.
- **Two edge cases land on the brief's accepted-cost side.** `…: none..` (two periods) is treated as none, and `` …: `` `` (an empty code span after the separator) is an item that the halt reports with no name, like any empty marker today. Neither is a case the brief lists, and neither changes a listed verdict.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Preserve the full literal name before checking for explicit absence — a valid code span with an internal run of two backticks returned one item in both readers on the base and zero after the patch, hiding a declared dependency from §6 and Do exit. Add coverage for the reproduced cases below (`template/src/pdca_harness/assemble.py:1077`, `template/src/pdca_harness/assemble.py:1079`, `template/src/pdca_harness/assemble.py:1085`, `template/tests/test_dependency_marker_prose.py:111`).
- [ ] T5 Judgment — Confirm the recorded prior-art pass still covers the reviewed base — the brief records a path-based search of merged and closed/rejected work at `3047b92`, while the review copy exposes a single synthetic commit based on `463654a` with no remote, so the intervening history and closed corpus could not be independently checked (`brief.md:61`, `docs/05-check.md:1218`).
- [ ] Validation — fitness-to-purpose — Decide whether the one-line rule's agreed tradeoff fits sign-off — empty separator markers can still cost a manual tick, and malformed prose-shaped names can be missed. The acceptance decision concerns those deliberate limits after the named-dependency regression is addressed (`brief.md:54`, `brief.md:55`, `template/src/pdca_harness/assemble.py:1114`).
- [ ] **What may come before `NEEDS-HUMAN`: the default rule gives two answers here, and the cases list only part of what today accepts.**
- [ ] **A second change is hidden in the scope: the brief widens what the parser recognises, as well as narrowing it.** The issue is about lines that are wrongly counted (precision): prose and `none`. The #1252 body only says "Matching stays bullet- and case-insensitive." The brief adds three cases marked "new" (brief:44): `- **NEEDS-HUMAN …`, `+ NEEDS-HUMAN …`, `__NEEDS-HUMAN …:__`. Today these are missed because `line.strip().lstrip("-*").strip()` (`assemble.py:1085`) stops at the space after `-` and does not handle `+` or `_`. Catching them is a separate fix for missed declarations (recall), and it changes the marker-prefix match, not "which lines … count, decided from that one line." The same brief puts the sibling prefixes `1.`, `>`, `###`, `- [ ]` out of scope as "not read today" (brief:18), so it draws its own line in the middle of the same defect class. Either split the prefix widening out, or name it in the Defect/Scope as a second, intended change so that Check does not score it as scope creep.
- [ ] **Rule form 4 can be read two ways, and the fail-closed clause then contradicts the main repro.** Form 4 (brief:24) is "ONE bare word that does not end in a colon, followed by the end of the line…". Unlike form 3 ("a space, then a code span"), it does not require a space before the word. Read literally, the `.` in `NEEDS-HUMAN external dependency.` is a one-token "word" followed by end-of-line, so the line names a dependency. The fail-closed rule (brief:55) says "Where the rule can still be read two ways, the line is an item," and "The rule decides every line; the lists are its examples." That makes the headline case (brief:32, and the Repro at :56) an item, which is the exact opposite of criterion (a). The same applies to `external dependency** here.` → `here.`. Say "a space, then one bare word containing at least one letter or digit". Otherwise the Do and Check readers can each cite the brief for opposite verdicts.
- [ ] **The brief relies on an artifact this review cannot check.** Citations (brief:59) let Do reuse `iteration-v4/patch.diff` ("`_names_external_dep` without its `value_below` parameter … the test's `PROSE`, `NONE`, `NAMED` and `Section6` parts") and says "The review found no bug in that rule." Neither the diff nor `iteration-v4/SUMMARY.md` §9 (the empty-marker ruling cited at brief:61) is among the plan-review inputs. The claim that the prototype "gives the listed result for every case" (brief:11) therefore cannot be checked here. Attempt 4's rule had already been changed (the lookahead was removed), so the human should confirm that removing `value_below` does not change any listed case. In particular, the three "Empty marker" lines must stay items when nothing below them is read.
- [ ] **A step the brief requires before publish is still open.** The brief reverses two rulings in the published #1252 body (brief:61). The separator-only lines move from "Not an item" to "still an item", and a parenthesis, code span or bare word now names a dependency on its own. It says "A comment on #1252 must record both before publish." `notes.json` shows `"comments":[]`. Until that comment exists, anyone reviewing against the issue body (or Check grounding on it) will read the empty-marker rows as a regression. Track it as a sign-off precondition.
- [ ] **The Conflicts-with IDs were not resolved.** `Conflicts with: 1253, 710` (brief:14). There is no `dependency-state.json` in the inputs, and `gh` is not authenticated in this sandbox, so neither ID could be confirmed. Both are conflicts, not `Depends on`, so a wrong ID would not leave the bundle stuck. The issue body's own value was `child-2`, a placeholder, so the human should confirm that 1253 is the real published ID of the other half of the split.
- [ ] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] T5 Judgment — Confirm merged and closed or rejected work by path for `docs/04-do.md` and the new test — Plan records both checks for `assemble.py`, and the one-commit target cannot corroborate the remaining paths (`brief.md:57`).
- [ ] `template/src/pdca_harness/assemble.py:1077`: the separator regex accepts an unspaced `-` right after the words. A hyphenated compound in a wrapped sentence therefore counts as a declaration. `NEEDS-HUMAN external dependency-free build, nothing missing.` becomes a §6 item, and the halt reads `free build, nothing missing.` as its name. The brief lists a bare `-` as a separator and says an ambiguous line stays an item, so this follows the rule as written. Even so, it is the kind of prose false row #1252 was meant to remove, and the brief's list of accepted costs does not name it. A human should decide whether `-` (unlike `:`) needs a space after it, or whether this joins the accepted false rows. The cost is limited: the halt name does not resolve, so the full Check runs.
- [ ] **The name comes straight after the words, with no separator.** The general rule ("What follows the words is neither a separator (`:`, `—`, `–`, `--`, `-`) nor a parenthesis that a separator follows") classifies these lines as **Not an item**:
- [ ] **A declaration that wraps after the separator.** The parser reads one line at a time (`assemble.py:1084` `splitlines()`). The brief makes `NEEDS-HUMAN external dependency:` and `… —` with no value **Not an item**. It does not say what happens when the value is on the next line, for example:
- [ ] **The words appear more than once in a line, and it is unclear what "listed" covers.** The "not an item" example ``NEEDS-HUMAN item by design. No external dependency was missing: …`` shows that the words need not follow the marker directly. The brief never says which occurrence the separator test reads. Take `NEEDS-HUMAN external dependency. A real external dependency: protoc — missing`:
- [ ] **The general "prose" rule drops real declarations, which goes against the brief's own invariant and its fail-closed rule.** The brief defines "Not an item" as any line where "What follows the words is neither a separator (`:`, `—`, `–`, `--`, `-`) nor a parenthesis that a separator follows". It also says that backticks around the words are emphasis. Two lines it never lists fall under that rule:
- [ ] **Criterion (b) freezes known-bad names as the expected output.** "both functions return exactly what they return today: the same item text and the same dependency name". I measured what they return today. `**NEEDS-HUMAN external dependency:** qemu — no image to boot` gives the name `'** qemu'`, and `NEEDS-HUMAN external dependency (protoc): no compiler` gives the name `'(protoc): no compiler'`. Neither can match a `[[doctor.checks]]` id, so the halt will never confirm them. Cutting the name out is out of scope, and that's fine. But writing these strings into a new test as "correct" means the next fix has to rewrite this test. (b) should check that a non-empty item and name come back for these lines and leave the exact name alone. Otherwise the brief should state outright that it is pinning a defect.
- [ ] **The tracker record is missing from the inputs.** The bundle holds only `brief.md`. There is no `notes.json`, no `sources/` and no `dependency-state.json`, and `gh` is not authenticated on this host. So I could not check the problem statement against the #642 thread ("Fault 2 of #642", the four unpublished attempts, the sign-off rejection of attempt 4). I also could not resolve the `Conflicts with: 1253, 710` ids. In the target source, #250 and #341 match what the brief says (`assemble.py:1071`, `dependency_halt.py:79-82`). The thread-dependent claims are unchecked, and the human should confirm them at sign-off.
- [ ] **The scope is one fix plus a docs sentence, but the parser docstring change is put under the wrong label.** "Supersedes: none. The parser's docstring describes today's match and is updated with it" is in-scope work, but it is filed under Supersedes. Also, the comment at `dependency_halt.py:66-69` ("The marker's remainder after `assemble._declared_external_deps` strips `NEEDS-HUMAN`") describes the item shape. It needs no change unless the item text changes, which the brief rules out. Minor; noted so Do doesn't touch `dependency_halt.py` because of it.
- [ ] T5 Judgment — Confirm prior-art coverage for the changed Do guide and new test path — Plan records a path-based merged and closed/rejected review for the parser and halt, while the supplied one-commit snapshot cannot establish coverage of the other files (`brief.md:57`).
- [ ] T5 Judgment — Decide whether the brief's affected-path search is sufficient for sign-off. It records merged, closed and rejected work, while the local path query found only the synthetic base commit and the supplied copy has no remote (`brief.md:61`, `template/agents/reviewer.md.jinja:156`).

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
- Iteration delta (if iterating): Keep the current patch (preserved in the latest iteration-vN/patch.diff) and change only what C5 needs. Do not redesign the rule. - Defect: _DEP_NONE_RE in assemble.py accepts stray backticks and a second period, so these lines are dropped by both readers. They must be items: NEEDS-HUMAN external dependency `none`` tool` NEEDS-HUMAN external dependency: `none`` — helper` NEEDS-HUMAN external dependency: none.. - Direction, tried at sign-off: when the name opens with a run of backticks, the closing run must have the same length and no further backtick after it; without an opening run, allow at most one final period. This passed the four related suites. - Add the three lines to NAMED in the test. Every line already in the test keeps its verdict.
- By / date: Eduard Ralph / 2026-12-23

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
