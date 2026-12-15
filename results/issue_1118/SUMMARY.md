# Result — issue 1118 / installable-package-proposal

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: decomposed instead of built as one cycle: the slice was judged to be more
  than one shippable outcome. The seams are set out in `split-proposal.md`; the
  original defect and scope are in `iteration-v4/brief.md`.
- Success criterion: the slice is decomposed, not built here — the child bundles
  issue_1200, issue_1201 each carry their own brief, and together they cover
  the goal of `iteration-v4/brief.md`. No patch lands in this bundle; each child is verified
  by its own cycle.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: decomposition only: no patch, test or gate run belongs to this bundle. / out
  of scope: building any part of the original slice here — the child bundles
  carry that work.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: split
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — N/A — close disposition (no patch to verify)
- C3 Change: none — patch.diff
- C4 Verification (red→green): none — N/A — close disposition (no patch to verify)
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — N/A — close disposition (no patch to verify)
- T2 Shape: none — N/A — close disposition (no patch to verify)
- T3 Runtime: none — N/A — close disposition (no patch to verify)
- T4 Contribution: none — N/A — close disposition (no patch to verify)
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

# Advisory review — SKIPPED (close disposition)

The reviewer leaf was skipped: this bundle's Plan concluded a close / no-fix disposition (split), so there is no patch to review.

- NEEDS-HUMAN — Confirm the close disposition 'split' (no patch was built). Override to a fix path (iterate-to-Do) if the close is wrong.


## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] Confirm the close disposition 'split' (no patch was built). Override to a fix path (iterate-to-Do) if the close is wrong.
- [x] C1 Spec — Confirm prior art by both affected paths before treating 0008 as new. The brief records merged and closed-PR searches for the index, but gives no result for the draft path, and the supplied checkout has only the base snapshot. `docs/design/proposals/README.md:28`
- [x] **The brief has no default rule for a fact that has drifted since Plan.** The brief pins its facts to `origin/main` (`3192c44`), and Do must "cite path:line on the target branch for every factual claim". Several of those facts can change before Do runs:
- [x] **The number 0008 may be taken by the time this lands.** The brief's evidence is "Numbers 0001–0007 are taken, so 0008 is the next free one" and "Open PRs: none". ADR-0018 says numbers are "never reused" (`docs/design/adr/0018-proposal-and-spec-process.md:31-32`), and the index ends at 0007 (`docs/design/proposals/README.md`, 0007 row). Criteria 1 and 4 hard-code `0008`. The ordering note lets this bundle "share any wave", so another bundle or PR could also claim 0008 before merge. The brief does not say whether Do renumbers to the next free number, which would change criteria 1 and 4, or holds. This is unlikely, but the brief should say which rule applies.
- [x] **The template's Security impact section points at a threat model that is not in the repo, and the brief's scope does not settle it.** Criterion 2 requires the Security impact section. The template tells the author: "Which untrusted inputs from `.oss-scanner/threat_model.md` does this touch? … Update the threat model in the same change if so" (`docs/design/templates/proposal.md`, Security impact section). No such file is in the repo: `git ls-files | grep -i threat` returns nothing. This proposal clearly adds new trusted or untrusted inputs: a PyPI-published package, a release workflow with OIDC trusted publishing, and package files that live outside the instance (item 4). Scope says "the draft proposal 0008 and its index row, and nothing else", but the out-of-scope list does not name the threat model. So Do has to pick one of three courses: create or update a threat model (scope creep), cite a missing path (it is a dotfile path, so it may slip past `render_site.py --check`), or just describe the inputs as the peers do (`0006-least-privilege-agent-identity.md:1245-1251` and `0005-disposable-job-vm.md:308-314` describe them in prose and do not cite the file). The brief should state the third course explicitly: "Security impact describes the new inputs in prose, as 0005 and 0006 do; no threat-model file is created or edited in this cycle."
- [x] **The brief says the item-2 list is complete, but it is not, so criterion 3 cannot be checked as written.** The Design section says the proposal "must classify every one" of the files the render writes, and it lists them from "`git ls-tree origin/main template/`". `template/` holds more than that list:
- [x] **The brief does not mention that the instance files are Jinja templates, and that collides with the ADR-0008 constraint it does cite.** The agents ship as `template/.claude/agents/*.md.jinja`. They use `{{ project_name }}` (9 times), `{{ cli_name }}`, `{% if ship_merge_guard %}` and `{% include "template/agents/…" %}`. `CLAUDE.md`, `AGENTS.md`, `pdca.toml` and `docs/INTEGRATION.md` are `.jinja` too. A stdlib-only package (ADR-0008, `dependencies = []`) cannot run Jinja for `pdca init`/`pdca sync`. So item 2 hides a design decision the brief never asks for: how the files are parameterized without Copier or Jinja. Options include `string.Template`, a re-templating pass, or a runtime config lookup instead of render-time values. The brief should add this to item 2 so the proposal makes the call or lists it as an open question.
- [x] **Item 7 misses two facts in the same file it cites.**
- [x] **The machine check in criterion 5 is named after a script the target does not have.** The Falsifiability and Test-file lines point to "T2 `engine/scripts/run-docs-check.sh`". The target has neither `engine/scripts/` nor any `run-docs-check` file; the only gate script is `template/engine/scripts/run-verify.sh`. The script is presumably a gate in the pdca-pdca instance, and "INTEGRATION §4" also lives in the instance, so neither can be checked from `$PDCA_TARGET`. The brief should say where the script lives, or name the target-native equivalent: `.github/workflows/docs-check.yml:41,44` (`lint_docs.py`, `render_site.py --check --out ./build`), plus the base-version checker runs at `:63-83`. Otherwise the one falsifiable criterion rests on something Check may not find.
- [x] **A small correction of the issue is not addressed.** The issue's Why bullet says "pdca-pdca is rendered from v0.59.0". The brief corrects that to v0.60.0, citing pdca-pdca `a216e6f`, which is not visible from the target. The brief also tells Do to cite path:line on the target for every factual claim. Either let Do cite the instance commit explicitly, or drop the version number from the Motivation. As written, the two instructions conflict.
- [x] C3 Change — Decide which draft keeps 0008 — both changes use that number and edit the same index, while 0008 is still free on `main`. `docs/design/proposals/README.md:28`, `docs/design/adr/0018-proposal-and-spec-process.md:32`. [Competing draft PR #1199](https://github.com/eduralph/pdca-harness/pull/1199/files)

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
- By / date: Eduard Ralph / 2026-12-15

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)
