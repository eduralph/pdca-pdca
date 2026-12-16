# Advisory code review: proposal 0009 (docs only)

Scope: `docs/design/proposals/README.md` gets one index row, and
`docs/design/proposals/draft/0009-installable-package.md` is new. The patch changes no
code, so there are no runtime correctness or efficiency findings. The docs gates pass:
`host-ci-docs` and `T2-docs` are green, and `gate-logs/T2-docs.log` reports "link audit
OK". The index row (README.md:28) follows the 0006 row's shape and comes straight after
0007. I checked the cited facts against the target: `pyproject.toml.jinja:6/7/9/10/14/17`,
`copier.yml:13`, `:90-97`, `act.md.jinja:37-41`, `leaves.py:6288-6301`, `:668-677` and
`:694-715`, `install-leaf-sandbox.sh:36`, `install.ps1:1-14`, `render-check.yml:21-22`,
`:26`, `:49-61`, the workflow list, ADR-0016 `:27` and `:34-36`, ADR-0018 `:4`, and §10
Q7–Q10. All of them hold. I followed the brief's severity rule: `[impl]` only for P0 or
P1.

- NEEDS-HUMAN [impl] — **P1, two decisions contradict each other (the eject vs the
  confinement verdict).** `docs/design/proposals/draft/0009-installable-package.md:138-140`
  decides that a user-writable install, which includes "an editable checkout", fails
  `doctor`'s confinement row, and that "the driver starts no model leaf from it". :113
  has the driver apply that verdict before every model leaf. Today's ejected or rendered
  instance is exactly that install. `make install` and `install.ps1` run `pip install -e .`
  into a user-owned `.venv` (`template/Makefile:16`, `:53-61`;
  `template/scripts/install.ps1:12-14`). That contradicts :147-148 ("keeps today's
  confinement"), :358 ("Nothing changes for an ejected instance") and :363 ("Existing
  rendered instances keep working unchanged"), and it would leave Windows, which is
  eject-only per :141-146, unable to run model leaves. The deferred bullet at :406-407
  ("before applying any 'rendered' exemption") assumes an eject exemption that the Design
  never decides. Fix: state in item 4 that the verdict covers the installed-package
  shape only, and that an ejected instance is judged by today's seed denial of the
  instance root. The detection mechanism can stay deferred.
- NEEDS-HUMAN [impl] — **P1, two decisions contradict each other (macOS support vs the
  release-CI invariant).** :136 and :154 decide that the package default is *supported* on
  Linux and macOS. :159 decides that "No release ships a path that its release CI did not
  exercise". But :175-178 says every suite runs on Linux only, the only runner today
  (`.github/workflows/render-check.yml:26`), and defers macOS coverage. As written, every
  release would ship a supported macOS path that CI never ran. Fix: either (a) make macOS
  unsupported or best-effort until a macOS runner joins the item-5 matrix, or (b) add
  macOS to the decided matrix and defer only the fixture shapes. Also note that
  root-ownership on macOS (`/usr/local` is often user-owned under Homebrew) is the same
  kind of platform question as Windows, Open question 2.
- P3 (advisory, no rebuild): :405 cites `leaves.py:4530-4536` for the builder's fence.
  `_fenced` starts at `template/src/pdca_harness/leaves.py:4532`, and :4530-4531 are the
  tail of `_inside`. Use `:4532-4536`.
- P3 (advisory): :134 cites `template/Makefile:77-80` for `make sandbox-install`. The
  target is :77-78, and :80 is `sandbox-uninstall`.
- P3 (advisory): :207 says "today's `v0.60.0-rc2`". The target checkout here has no tags,
  so I could not verify this. Dropping "today's" keeps it as an example and avoids
  putting a dated fact in a frozen document.

Reuse and simplification: nothing to raise. The proposal reuses `_root_owned_unwritable`
and the existing `/usr/local/lib/pdca-harness` prefix rather than inventing new ones.
<!-- pdca:leaf-complete -->
