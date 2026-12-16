# Advisory code review: issue_1200 (proposal 0009, installable package)

Lens: correctness defects the patch introduces, plus reuse and simplification. The patch changes docs only: one new draft and one index row. I classified severity by the brief's P0–P3 definitions, so only a P0 or P1 finding carries `[impl]`.

**Grounding.** I re-read every `path:line` the draft cites about today's harness on `$PDCA_TARGET`. All of them hold:
- `leaves.py:668-678`, `:693-718`, `:6288-6301` and `:4532-4537`;
- `copier.yml:13` and `:90-97`;
- `pyproject.toml.jinja:1-17`;
- `Makefile:16`, `:53-61` and `:77-78`;
- `install.ps1:1-14`;
- `bootstrap-tools.sh:79-88`;
- `install-leaf-sandbox.sh:36`;
- `render-check.yml:21-22`, `:26` and `:49-61`;
- `test_workflows.py:79-83`;
- `test_update_compat.py:55-69`;
- the ADR-0007, 0008, 0016, 0018 and 0019 lines;
- `10-upgrading-an-instance.md:18`, `:87-101`;
- the triage, welcome, scorecard and triage-priority permission lines. Only those last two request `id-token: write`.

`leaves.py` is 11,797 lines on this base. The index row sits directly after 0007. Both docs gates (`host-ci-docs`, `T2-docs`) pass. The two P1 contradictions carried forward from iteration 1, eject vs confinement and macOS vs release CI, are resolved at `docs/design/proposals/draft/0009-installable-package.md:110-120` and `:143-161`.

## Findings

- NEEDS-HUMAN [impl] — **P1: two decisions contradict each other (item 4's invariant vs the item 1 constraint).**
  - `docs/design/proposals/draft/0009-installable-package.md:97-101` decides that for a package instance, "the code the driver runs is out of the leaves' reach". The same invariant says no directory on the import path may be writable by the leaf user.
  - `:300-303` lowers that bar for extension points: "instance code it makes the driver load is kept from the leaves at least as well as an ejected instance's source is".
  - An ejected instance's source is protected only by the seed denial of the instance root. An unconfined leaf can still write it (`:116-120`, and alternative (d) at `:327-329`).
  - So under the item 1 constraint, a package instance could load instance code that an unconfined leaf can rewrite. Item 4's invariant forbids exactly that. Whether it sits on `sys.path` or is loaded by file, `doctor` would have to either fail it or not check it.
  - Fix: pick one bar and state it in both places. Either:
    - the item 1 constraint requires that loaded instance code meet item 4's package invariant; or
    - item 4 explicitly carves out instance extension code, judges it by the eject rule, and lists that as an accepted residual in Security impact (`:388-393`).

- P2 (deferred to implementation): **the Python floor vs the release matrix.**
  - `:157-159` supports the package "on each Python minor version that suites 2 and 3 run on, from the floor 3.11 to the newest in the release CI".
  - The wheel declares `requires-python = ">=3.11"` (`:275-276`).
  - Today's only CI interpreter is 3.12 (`.github/workflows/render-check.yml:38`).
  - So the decision quietly commits the release matrix to include 3.11. Any interpreter newer than the newest one tested installs the package, but `:163-164` says it is not supported. Consider listing "which minor versions suites 2 and 3 run on" in the Deferred list, so the floor claim isn't read as already true.

- P3 (simplification): the third version-mapping row, "a maintenance tag `vX.Y.Z` cut from `release/X.Y`" (`:221`), has the same tag pattern and output as the first row (`:219`). It is a clarifying note, not a separate mapping, and could be a sentence under the table. The draft is also 464 lines, against the brief's aim of about 300–400.

I found nothing else on either lens: no dangling link, no wrong citation, and no duplicated logic. The Deferred list already carries the `_root_owned_unwritable` reuse (`:446-447`).

<!-- pdca:leaf-complete -->
