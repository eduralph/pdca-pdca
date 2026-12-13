## Summary
**User impact:** If you set up a project from this template and your project tests release candidates, nothing asks you where a fix for a candidate should go. Nothing tells you to keep the list of active branches current either, so after the next release that list can be out of date and a fix can be sent to the wrong branch.

This PR adds those two questions to the setup document and to the guidance behind it. It changes text only.

Reported in [#1148](https://github.com/eduralph/pdca-harness/issues/1148).

This PR targets `release/0.60`, so merging it does not close the issue. The issue closes when the change is merged forward (not cherry-picked) into `main`.

## What to look at
Two documents a generated project receives:

- the integration document, section 2 (branch rules), which gains two items to fill in: **Release-candidate rule** and **Live lines**;
- the guidance for that section, which gains the matching two points.

The thing to judge is whether a maintainer could use these to decide where a fix goes while a candidate is being tested, and to know when to update the list of active branches.

To try it, generate a fresh project with `copier copy` from this branch and open section 2 of `docs/INTEGRATION.md`.

## Root cause
The template's branch rules asked for a branch map, an override convention, cherry-pick rules and a master-vs-maintenance rule, with no prompt for a release-candidate line. Neither the prompts nor the guidance said that the branches in the map change at release steps.

## Fix
- `template/docs/INTEGRATION.md.jinja` §2: two prompts after `Master-vs-maintenance rule`. `Release-candidate rule:` may be answered "none". `Live lines:` asks which mapped branches are live and names the release steps that change them.
- `template/PCDA/quality-cycle/05-repository-integration.md` §2: the two matching bullets. The live-lines update goes through Act, as an act-log entry recorded with the release step, which agrees with the unchanged §Maintenance section.

`Live lines` is informational. It adds no `pdca.toml` key and does not settle the open question in ADR-0020 about where the list of supported releases lives. The wording also leaves open when a release branch is created.

## Verification
- **Claim:** a newly generated project is asked for both rules.
- **Checked:** `template/docs/INTEGRATION.md.jinja:27-33` on `release/0.60` with this change. Fresh renders showed neither prompt before it and both after it, directly after `Master-vs-maintenance rule` (`:26`).
- **Claim:** the guidance covers candidate routing and keeping the branch map current.
- **Checked:** `template/PCDA/quality-cycle/05-repository-integration.md:57-58`.
- **Claim:** the new text does not contradict the maintenance policy.
- **Checked:** the same file, `:181-187` (§Maintenance, not edited): updates are Act entries and are not made mid-cycle.
- **Claim:** the template and docs still build.
- **Checked:** docs lint, site render and link audit are clean; the render, update-compatibility and offline driver suites pass.
- **Test:** no regression test is added, because the change is prose only. To reproduce the check, render the template and run `grep -nE '^- \*\*(Release-candidate rule|Live lines):\*\*' docs/INTEGRATION.md` in the generated project. It matches nothing without this change and two lines with it.

Fixes #1148
