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
- C4 fix verified: bundle test red pre-fix, green post-fix: unverifiable — could not allocate a fresh bytecode cache for the C4 red leg (mktemp -d failed — is TMPDIR='' missing, unwritable or ful
- C5 added test exercises production, not a copy: pass — 1 added driver-suite test(s) import the production package 'pdca_harness'

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 shape: docs lint + site render link audit: fail — docs lint clean, site render + link audit FAILED (rc 1)
- T2 host CI parity: target docs-check.yml on the pushed tree: fail — host CI parity on the patched tree — docs lint clean, site render + link audit FAILED (rc 1)
- T3 runtime: render/update-compat + offline driver suites: pass — root suite OK, driver suite OK
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

# Advisory review — NOT COMPLETED

The reviewer did not produce a verdict table (reviewer produced no check-review.md).

<!-- pdca:leaf-status human-empty -->

Failure class: **substantive — needs a human.** The leaf ran but did not yield a usable verdict; do not assume an infra blip.

- NEEDS-HUMAN — re-run the Check reviewer; this bundle has no advisory review and must not be accepted until one exists.

### Advisory — code-review

# Advisory review — code-review — NOT COMPLETED

<!-- pdca:leaf-status startup-empty -->

Failure class: **startup infra — the leaf never ran.** Its configured command could not be launched at all (the binary is absent, or not executable), or the harness did not launch it: the harness could not write the sandbox policy the leaf must run under, or the leaf's command is not one the harness can confine (the error log names which). Either way nothing reviewed the diff — this is NOT an empty verdict. A plain re-run will fail the same way: fix the leaf's `argv` / PATH, or what the error log names, first (`pdca doctor` checks each command leaf's CLI), then re-run. See `check-advisory-code-review.error.log` in this bundle for the captured error.

- NEEDS-HUMAN — advisory leaf 'code-review' did not produce findings (the harness could not write the sandbox policy the leaf must run under to /tmp/pdca-advisory-szb2tfe_/.claude/settings.json (OSError: [Errno 28] No space left on device: '/tmp/pdca-advisory-szb2tfe_/.claude'); so the harness did NOT spawn the leaf: it would have re-run the bundle's code outside the sandbox policy that keeps your credentials from it); re-run it or adjudicate by hand.

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] leaf produced no usable verdict (needs a human) — re-run the Check reviewer; this bundle has no advisory review and must not be accepted until one exists.
- [ ] leaf did not run (its command could not be launched — fix the leaf's config, then re-run) — advisory leaf 'code-review' did not produce findings (the harness could not write the sandbox policy the leaf must run under to /tmp/pdca-advisory-szb2tfe_/.claude/settings.json (OSError: [Errno 28] No space left on device: '/tmp/pdca-advisory-szb2tfe_/.claude'); so the harness did NOT spawn the leaf: it would have re-run the bundle's code outside the sandbox policy that keeps your credentials from it); re-run it or adjudicate by hand.
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix unverifiable — could not allocate a fresh bytecode cache for the C4 red leg (mktemp -d failed — is TMPDIR='' missing, unwritable or ful
- [ ] T2 host CI parity: target docs-check.yml on the pushed tree FAILED (gating) — host CI parity on the patched tree — docs lint clean, site render + link audit FAILED (rc 1)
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
- [ ] T5 Judgment — Decide whether the brief's affected-path search is sufficient for sign-off. It records merged, closed and rejected work, while the local path query found only the synthetic base commit and the supplied copy has no remote (`brief.md:61`, `template/agents/reviewer.md.jinja:156`).

## 7. Proven / not proven
- Proven by which oracle: gates overall = fail (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 5): rebuilding for the implementation-level findings — T2 host CI parity: target docs-check.yml on the pushed tree FAILED (gating) — host CI parity on the patched tree — docs lint clean, site render + link audit FAILED (rc 1). Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-22

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
