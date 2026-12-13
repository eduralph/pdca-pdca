# Advisory code review — issue 1148 / template-integration-release-candidate-rule

Lenses: correctness bugs the patch introduces; reuse, simplification and efficiency. The patch adds only prose: two bullets in each of two template files. I checked it against the target tree at `$PDCA_TARGET` (pre-fix base 6f498aa with the patch applied).

**Result: the diff is clean on both lenses. I found nothing that needs a human decision.**

What I checked:

- `template/docs/INTEGRATION.md.jinja:27-28`: neither new line contains Jinja syntax (`{{`, `{%`, `{#`), so rendering cannot break here. Both lines use the section's existing `- **Label:** TODO …` style from `:26`, and both sit right after the master-vs-maintenance prompt, as the brief requires. `Release-candidate rule` uses `TODO / none`, which matches the guidance's "if the project tests release candidates" condition at `05-repository-integration.md:57`. `Live lines` uses plain `TODO`, which matches the unconditional guidance bullet at `:58`. The gate logs show T3 passing (render + update-compat, `Ran 3928 tests … OK`) and T2 plus host-CI docs passing.
- `template/PCDA/quality-cycle/05-repository-integration.md:57-58`: the new bullets match the parenthetical "(cite the project's own statement of it)" wording at `:56`. The live-lines bullet sends the update through Act ("an act-log entry … never a mid-cycle edit"). That agrees with the §Maintenance text the patch leaves untouched at `:181-186` (act-log entries, A1 no Act mid-cycle). The wording stays neutral on when a release branch is created ("a release or candidate branch is created"), so it does not conflict with ADR-0020 §4. The cross-reference style `§Maintenance` matches the existing `§Precondition` at `:183`.
- Template and rendered output stay in step (rubric MUST): neither file has a mirrored or rendered copy anywhere else in the repo. `git ls-files` lists only these two paths, and `Master-vs-maintenance` appears only in the template. The patch adds no config key, so `template/pdca.toml.jinja` does not need to change.
- Reuse and simplification: nothing applies. The prose does not duplicate any existing bullet and adds no code.
- Rubric defect classes (partial state, persistence order, locks, Markdown parsing, workflow paths, tests CI does not run): the diff touches none of these surfaces. The patch ships no test, which is the brief's accepted path for a docs-only slice (C4 exited 77, unverifiable, and goes to §6 by design). I am not raising that as a finding.
<!-- pdca:leaf-complete -->
