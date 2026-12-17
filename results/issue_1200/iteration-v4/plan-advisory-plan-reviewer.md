# Plan advisory — plan-reviewer (brief: installable-package-proposal-core, proposal 0009)

I checked the brief against the target at `3192c44`. Most of its facts hold:
- `template/pyproject.toml.jinja:6,7,9,17`, `copier.yml:13` and `copier.yml:94-97` say what the brief says.
- `template/Makefile:77` is `sandbox-install`, and `template/scripts/install.ps1` exists.
- `_root_owned_unwritable` is at `template/src/pdca_harness/leaves.py:668`, and `leaves.py` has 11,797 lines.
- `doctor.py` exists. ADR-0016:27 says "Instances are not pinned". ADR-0007, ADR-0019 and the proposal template exist.
- The proposal template's sections match criterion 2.
- The index ends at the 0007 row (`docs/design/proposals/README.md:27`), and 0008 is free.
- `docs-check.yml:41,44` runs `lint_docs.py` and `render_site.py --check`.
- `docs-immutability.yml:13` allows new documents and index edits.
- The tags `v0.60.0-rc1`/`-rc2` and the branches `release/0.59` and `release/0.60` exist, which supports the versioning mapping.

The findings:

- NEEDS-HUMAN — **I could not check the brief against the tracker thread.** The bundle has no `notes.json` and no `sources/`; only `brief.md` is in the sandbox. So these claims rest on the brief alone, and no reviewer can check them against the thread:
  - the framing of the problem;
  - #1118's item numbering (4, 5 and 7 for the package side; 1, 2, 3 and 6 for the instance side);
  - the quoted "only in `template/Makefile:77`" claim that the brief corrects;
  - the existence of PR #1199 and of companion issue #1201;
  - the human decisions on design depth and severity dated "Plan 2026-12-15".

  If the item numbering is off, criterion 3 assigns the wrong items to 0009 and 0010. The human should confirm the item map against #1118 before Do starts.

- NEEDS-HUMAN — **Criterion 3 lets the core decision itself become an open question.** It says each subsection, the core decision included, "states a decision and the invariant … *or* names the point as an open question with options". The Goal says the proposal "makes the core decision", and the P1 list says "an in-scope item has no decision and no Open-question entry". Together these mean a draft that defers package-vs-eject, confinement or the RC rule to Open questions passes criteria 1–6 and avoids P1. Only the three bullets under "Decision-level points the proposal MUST settle" are hardened, and one of them (source of the version) again allows "or list it as an open question". Suggested revision: exclude the core decision, the confinement invariant and the RC-never-selected invariant from the open-question escape in criterion 3.

- NEEDS-HUMAN — **There is a decision-level gap: nothing says what would build the PyPI wheel.** The repo root has no `pyproject.toml`; the only one is the Copier template `template/pyproject.toml.jinja`. It contains unrendered `{{ project_slug }}`, `{{ cli_name }}` and `{{ project_license }}` (`:6,9,17`), and the package source lives under `template/src/pdca_harness/`. Item 7's "sdist + wheel from the tag" cannot run on the tree as it is today. The brief lists the names that are baked in, but its MUST-settle list does not include the build root and project metadata the release builds from: a static root `pyproject.toml`, or rendering at release time. Without that, "the core decision cannot work as stated" (P0) is hard to judge. Suggested revision: add "the build source of the published distribution" to the MUST-settle list, or to Open questions with options.

- NEEDS-HUMAN — **Two parts of the brief overlap on scope.** "Package name and entry point" asks 0009 to "decide … the console script name". But "how a namespaced `cli_name` is provided on the instance side is 0010's concern". `copier.yml:94-97` makes `cli_name` a per-instance answer because instances collide on one global command. So fixing a single wheel-wide script name in 0009 also settles most of 0010's item, and if 0010 later picks per-instance shims, the two drafts can contradict each other (a P1 by the brief's own rule). Suggested revision: state whether 0009 fixes the name (and 0010 must live with it) or only sets the constraint.

- NEEDS-HUMAN — **One success-criterion detail is easy to break.** Criterion 3's "Instance surface" subsection must refer to "the companion draft 0010". If Do writes that as a relative link to a file that does not exist yet, `lint_docs.py`/`render_site.py --check` fail on a dangling link (criterion 5). And under the Numbering rule, 0009 itself may shift, which can make the reserved "0010" number wrong. Suggested revision: say explicitly that 0010 is referred to by issue (#1201) only, never by a file link.

- NEEDS-HUMAN (minor) — **Two facts cannot be checked from the target.** The brief's Motivation cites "#1059, now split into #1195–#1197", and the Design cites "#1079". Neither can be resolved from the target. These are only issue references and do not block Do, but under the brief's own P1 rule ("factual claim … wrong") they should be cited as issue numbers, not as facts about code.

I found no hidden code change. The scope (one draft plus one index row) holds, and the target and branch (`eduralph/pdca-harness @ main`, `3192c44`) resolve. No `dependency-state.json` is present, and the brief declares no `Depends on`/`Stacks on` ids.

<!-- pdca:leaf-complete -->
