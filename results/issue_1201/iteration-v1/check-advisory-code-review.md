# Advisory code review: issue #1201 (draft proposal 0010)

Lens: correctness defects the patch introduces, and reuse or simplification. The patch only touches docs: a new `docs/design/proposals/draft/0010-installable-package-instance.md` and one index row in `docs/design/proposals/README.md:29`, placed directly after the 0009 row as the brief requires. Both docs gates pass: `gate-logs/host-ci-docs.log` (gating) and `gate-logs/T2-docs.log` report lint clean and the link audit OK, so the relative link to `0009-installable-package.md` resolves. C4 exits 77 by design. I checked every cited `path:line` against `$PDCA_TARGET`. They all hold:

- `leaves.py:8066-8081`, `:150-157` and `:5447-5449`
- `families.py:9-15`
- `config.py:536-539`, `:975-976`, `:903`, `:630-690` and `:1038-1047`
- `guard.py:56`, `doctor.py:741-750` and `cli.py:28-40`
- `copier.yml:33-54` and `:90-93`
- `builder.md.jinja:4`, `:10-22`, `:21` and `:25`
- `agents/builder.md.jinja:38-41`
- `engine/README.md.jinja:8-11`
- `bootstrap-tools.sh:12` and `:257-261`
- `docs/10-upgrading-an-instance.md`, every cited range
- ADR-0007 `:26-30` and ADR-0016 `:34-36`

The 0009 section names the patch cites also exist on this base: "Core decision", "Package identity", "Wheel contents", "Item 4", "Item 5" with suites 2 and 3, "Fitness to purpose", "Constraints this design keeps", "Instance surface" items 1, 2, 3 and 6, and "Alternatives considered" (c). The classification table covers every top-level `template/` entry, including the dotfiles and the answers-file template, plus every entry under `.claude/`, `scripts/` and `docs/`.

Findings (severity follows the brief: only a P0 or P1 carries `[impl]`):

- NEEDS-HUMAN [impl] — P1 (two statements in the proposal contradict each other). The `templates/*.tpl` row says "a per-file overlay is item 1's" (`docs/design/proposals/draft/0010-installable-package-instance.md:156`). But item 1 decides that exactly "Two surfaces get one", role bodies and task prompts (`:66-72`), and templates are not one of them. The drift invariant (`:173-181`) then stops every model leaf on any edited P file. So an instance that has edited a template is pointed at an overlay that item 1 never defines. Fix either side in one line:
  - add artifact templates as a third overlay surface in item 1; or
  - say that the existing config extension point covers this: `paths.templates_dir` (`template/src/pdca_harness/config.py:903`, `template/pdca.toml.jinja:28`) already lets an instance read its own templates directory. That reuses an existing mechanism and is the simpler choice.
- P2 (deferred to implementation). `scripts/bootstrap-tools.sh` is class S, "read from the installed package" (`0010-…:151`). The script finds the instance by its own location: `ROOT="$(cd "$(dirname "$0")/.." && pwd)"` (`template/scripts/bootstrap-tools.sh:22`). It runs the instance-owned hooks and reads `pdca.toml` from that `ROOT` (`:260-261`). If the script runs from the package, `ROOT` is the install location, and the class-I `scripts/bootstrap-tools.d/` row (`0010-…:152`) stops being found without any error. The S classification can stand, but the subcommand has to resolve the instance root the way `size-calibrate` already does (`template/scripts/size-calibrate:592`, discovered from cwd). This could go in the "Deferred to implementation" list.
- P2 (deferred to implementation). The drift row fails on an "extra" package-owned file (`0010-…:176-177`). The sync invariant protects "a file the instance … added" (`:183-185`). Neither says whether a file the instance adds inside a P directory counts as "extra" and so stops all model leaves. Examples are a custom agent in `.claude/agents/`, a gate script in `scripts/checks/` or a `.tpl` in `templates/`. The two invariants do not contradict each other, but a reader could take them that way. One clause, "extra = a P path that sync would not write for these answers", would close it.
- P3. Item 1 says a hook in "the instance's own `.claude/settings.json`" refuses Do (`0010-…:90-92`, citing `template/src/pdca_harness/leaves.py:5447-5449`). The table makes `.claude/settings.json` package-owned (`0010-…:132`), so for a package instance only `settings.local.json` is the instance's. The claim about the code is accurate. Only the wording "instance's own" is stale against the document's own classification.

I found no correctness defect in the index row, the frontmatter or the internal links.
<!-- pdca:leaf-complete -->
