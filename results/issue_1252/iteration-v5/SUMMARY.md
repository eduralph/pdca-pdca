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

Fix false external-dependency rows in §6 and false declarations at Do exit while preserving named dependencies and intentional empty markers.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines which single-line declarations count, sets the expected results for both readers and §6, and explicitly preserves empty markers (`brief.md:5`, `brief.md:19`, `brief.md:27`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the new test reproduced false rows for prose and `none`, including at the §6 entry point, with 25 assertion failures (`template/tests/test_dependency_marker_prose.py:147`, `template/tests/test_dependency_marker_prose.py:202`, `gate-logs/C4-verify.log:479`). |
| C3 Change | PASS | The change stays within the approved single-line scope, including the widened prefix, and leaves Do-exit name extraction in its existing caller (`template/src/pdca_harness/assemble.py:1129`, `template/src/pdca_harness/dependency_halt.py:87`). |
| C4 Verification (red→green) | PASS | On the supplied target, stashing the production change yielded 25 assertion failures and restoring it passed all seven tests, matching the frozen C4 run (`template/tests/test_dependency_marker_prose.py:202`, `gate-logs/C4-verify.log:480`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve literal names in the code-span form. I ran both readers with `` NEEDS-HUMAN external dependency `external dependency scanner CLI` `` and both returned `[]`, hiding a valid declaration from §6 and Do exit (`brief.md:23`, `template/src/pdca_harness/assemble.py:1092`, `template/src/pdca_harness/dependency_halt.py:87`). |
| T1 Structure | PASS | Both consumers still share one deterministic classification, with no neighboring-line lookup or runtime capability guard (`template/src/pdca_harness/assemble.py:441`, `template/src/pdca_harness/assemble.py:1129`, `template/src/pdca_harness/dependency_halt.py:87`). |
| T2 Shape | PASS | The Do guide explains the prose and placeholder rule. Local lint, the 80-page render and internal-link audit, and the remaining docs CI checkers passed, consistent with both frozen docs logs (`docs/04-do.md:300`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | The production import scan and all 95 focused tests passed locally. The frozen T3 log shows 62 root tests passed, including prior-release updates, and 4,190 driver tests ran with five skips. The target copy has no release tags for an equivalent local T3 run (`template/tests/test_dependency_marker_prose.py:21`, `gate-logs/C5-prod-path.log:10`, `gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:3894`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate deferred the audit and runs it at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether the brief's affected-path search is sufficient for sign-off. It records merged, closed and rejected work, while the local path query found only the synthetic base commit and the supplied copy has no remote (`brief.md:61`, `template/agents/reviewer.md.jinja:156`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether operators can accept the remaining §6 review cost of retaining empty and ambiguous markers to make omissions less likely (`brief.md:27`, `brief.md:54`, `brief.md:56`). |

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #1252 (dependency marker needs a dependency)

Lenses: (1) correctness bugs the patch introduces, and (2) reuse, simplification and efficiency. I read the patch against the target tree at `$PDCA_TARGET`. I also ran about 35 edge-case lines through both readers (`assemble._declared_external_deps` and `dependency_halt.declared_dependencies`), with `PYTHONPATH=src`.

**Verdict: no P1 or P2 findings on either lens, and no NEEDS-HUMAN items.** The rule works on one line at a time, as the brief requires (`template/src/pdca_harness/assemble.py:1097-1104`). It does not bring back `_BLOCK_RE`, `_heading_lines` or any look at neighbouring lines. `dependency_halt.py` is unchanged and still delegates to the one parser (`template/src/pdca_harness/dependency_halt.py:85-87`).

What I verified:

- **The prefix is the one the brief names.** `template/src/pdca_harness/assemble.py:1072` (`[-*+_\s]*needs-human`, case-insensitive) accepts every prefix read today, plus `+`, `_` and whitespace. All nine excluded prefixes in the test (`1.`, `>`, `###`, `- [ ]`, `- [x]`, `|`, a backtick, `•`, `No `) still return `[]`.
- **The loop terminates.** At `template/src/pdca_harness/assemble.py:1101-1102`, each `sub` removes at least one pair of `_`, so the line gets strictly shorter on every pass.
- **Edge cases fail closed.** I tried `:protoc` with no space, `—protoc`, `: — blocks` (an empty value before a spaced dash), a non-breaking space before `none`, `none.`, `N/A.`, `(none).`, `__none__` and ``` ``none`` ```. Every one gets its list's verdict, or becomes an item where the brief accepts the cost: `: (none)`, `: none (all present)`, `: none; all present` and `` external dependency ` `` with a lone backtick stay items.
- **The tests can fail and they run.** `gate-logs/C4-verify.log` shows 25 failures with the fix reverted, including the three new-prefix lines, and a pass with the fix applied. `gate-logs/T3-suite.log` shows the driver suite (`template/tests`, 4190 tests, OK), which includes the new file and the three files the brief says must stay green unchanged. `gate-logs/C5-prod-path.log` confirms the new test imports the production package. The §6 test (`template/tests/test_dependency_marker_prose.py:202-218`) goes through `assemble_summary` and pins exactly one open row, as brief (c) asks.
- **Docs and template stay in step.** `docs/04-do.md` has no copy under `template/`, so the docs edit needs no template change. Neither the new sentence nor the docstring says an empty marker is dropped (`template/src/pdca_harness/assemble.py:1116-1125`).

Optional notes. They are P3 at most and need no action in this PR:

- `template/src/pdca_harness/assemble.py:1073`: `_SPACED_DASH` (`\s+[—–-]+(?=\s|$)`) does nearly the same job as `dependency_halt._BLOCKS_SPLIT_RE` (`template/src/pdca_harness/dependency_halt.py:71`, `\s+(?:—|–|--|-)\s+`). The two differ in small ways: `_SPACED_DASH` also accepts `---` and `—-`, and also a dash at the end of the line. These differences are on purpose and harmless, because the deciding regex needs the end-of-line form for `: none —`. How the name is cut out of an item is out of scope for this brief. So this is only a pointer in case someone later unifies "the spaced dash" in one place. It is not a defect.
- `template/src/pdca_harness/assemble.py:1101-1102`: `while _UNDERSCORES_RE.search(line): line = _UNDERSCORES_RE.sub(...)` scans the line twice on each pass. A `subn` loop that stops when the count is 0 would scan it once. The emphasis regex is roughly quadratic on adversarial input. In my timing, a 3,000-character line of repeated `_a ` took about 14 ms and a 60,000-character one took about 3.5 s. Real build-notes lines are far shorter, so this is cosmetic.

I did not raise the following, because the brief puts them out of scope:

- Stray markup in the item or the name (e.g. `*NEEDS-HUMAN external dependency*: protoc` gives the name `*: protoc`, and `__…:__ qemu` gives `__ qemu`).
- The readers disagreeing on an empty marker or a lone backtick (`_declared_external_deps` returns one item, `declared_dependencies` returns no name). The brief only asks that the empty marker stays an item in `_declared_external_deps`, and the name was already dropped this way before the patch.
- `NEEDS-HUMANS …` being read as a marker. This was already true before the patch and the patch did not touch it.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Preserve literal names in the code-span form. I ran both readers with `` NEEDS-HUMAN external dependency `external dependency scanner CLI` `` and both returned `[]`, hiding a valid declaration from §6 and Do exit (`brief.md:23`, `template/src/pdca_harness/assemble.py:1092`, `template/src/pdca_harness/dependency_halt.py:87`).
- [ ] T5 Judgment — Decide whether the brief's affected-path search is sufficient for sign-off. It records merged, closed and rejected work, while the local path query found only the synthetic base commit and the supplied copy has no remote (`brief.md:61`, `template/agents/reviewer.md.jinja:156`).
- [ ] Validation — fitness-to-purpose — Decide whether operators can accept the remaining §6 review cost of retaining empty and ambiguous markers to make omissions less likely (`brief.md:27`, `brief.md:54`, `brief.md:56`).
- [ ] **What may come before `NEEDS-HUMAN`: the default rule gives two answers here, and the cases list only part of what today accepts.**
- [ ] **A second change is hidden in the scope: the brief widens what the parser recognises, as well as narrowing it.** The issue is about lines that are wrongly counted (precision): prose and `none`. The #1252 body only says "Matching stays bullet- and case-insensitive." The brief adds three cases marked "new" (brief:44): `- **NEEDS-HUMAN …`, `+ NEEDS-HUMAN …`, `__NEEDS-HUMAN …:__`. Today these are missed because `line.strip().lstrip("-*").strip()` (`assemble.py:1085`) stops at the space after `-` and does not handle `+` or `_`. Catching them is a separate fix for missed declarations (recall), and it changes the marker-prefix match, not "which lines … count, decided from that one line." The same brief puts the sibling prefixes `1.`, `>`, `###`, `- [ ]` out of scope as "not read today" (brief:18), so it draws its own line in the middle of the same defect class. Either split the prefix widening out, or name it in the Defect/Scope as a second, intended change so that Check does not score it as scope creep.
- [ ] **Rule form 4 can be read two ways, and the fail-closed clause then contradicts the main repro.** Form 4 (brief:24) is "ONE bare word that does not end in a colon, followed by the end of the line…". Unlike form 3 ("a space, then a code span"), it does not require a space before the word. Read literally, the `.` in `NEEDS-HUMAN external dependency.` is a one-token "word" followed by end-of-line, so the line names a dependency. The fail-closed rule (brief:55) says "Where the rule can still be read two ways, the line is an item," and "The rule decides every line; the lists are its examples." That makes the headline case (brief:32, and the Repro at :56) an item, which is the exact opposite of criterion (a). The same applies to `external dependency** here.` → `here.`. Say "a space, then one bare word containing at least one letter or digit". Otherwise the Do and Check readers can each cite the brief for opposite verdicts.
- [ ] **The brief relies on an artifact this review cannot check.** Citations (brief:59) let Do reuse `iteration-v4/patch.diff` ("`_names_external_dep` without its `value_below` parameter … the test's `PROSE`, `NONE`, `NAMED` and `Section6` parts") and says "The review found no bug in that rule." Neither the diff nor `iteration-v4/SUMMARY.md` §9 (the empty-marker ruling cited at brief:61) is among the plan-review inputs. The claim that the prototype "gives the listed result for every case" (brief:11) therefore cannot be checked here. Attempt 4's rule had already been changed (the lookahead was removed), so the human should confirm that removing `value_below` does not change any listed case. In particular, the three "Empty marker" lines must stay items when nothing below them is read.
- [ ] **A step the brief requires before publish is still open.** The brief reverses two rulings in the published #1252 body (brief:61). The separator-only lines move from "Not an item" to "still an item", and a parenthesis, code span or bare word now names a dependency on its own. It says "A comment on #1252 must record both before publish." `notes.json` shows `"comments":[]`. Until that comment exists, anyone reviewing against the issue body (or Check grounding on it) will read the empty-marker rows as a regression. Track it as a sign-off precondition.
- [ ] **The Conflicts-with IDs were not resolved.** `Conflicts with: 1253, 710` (brief:14). There is no `dependency-state.json` in the inputs, and `gh` is not authenticated in this sandbox, so neither ID could be confirmed. Both are conflicts, not `Depends on`, so a wrong ID would not leave the bundle stuck. The issue body's own value was `child-2`, a placeholder, so the human should confirm that 1253 is the real published ID of the other half of the split.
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
- Iteration delta (if iterating): Auto-iterate (round 4): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve literal names in the code-span form. I ran both readers with `` NEEDS-HUMAN external dependency `external dependency scanner CLI` `` and both returned `[]`, hiding a valid declaration from §6 and Do exit (`brief.md:23`, `template/src/pdca_harness/assemble.py:1092`, `template/src/pdca_harness/dependency_halt.py:87`).. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-22

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
