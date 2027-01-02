# Plan cases: publisher-commands-hold-no-operator-secret

The default rule is stated ("Fail-closed rule for anything not listed", last line of Cases), so that is not a finding. The cells below either contradict that rule or sit in states where it does not give Do an answer.

Not checked:
- `notes.json` and `sources/` were not in this run's inputs, so nothing here is compared with the tracker thread.
- The v2 patch was not provided either. v2 may already settle some of these cells in code. The finding is that the brief does not say so.

Code refs are under `template/src/pdca_harness/` at `0c5b5d8`, unless they start with `docs/`.

- NEEDS-HUMAN — **An operator's own env deny that names a keep-list variable, or a non-identifier.** (d) carries "the operator's own denies (`_carry_operator_denies`)". That function also appends every name in the operator's `sandbox.credentials.envVars`, checking only that it is a non-empty string (`leaf_confine.py:891`, with the names collected in `_operator_denies`).
  - A name such as `GIT_CONFIG_GLOBAL`, `PATH` or `PDCA_HANDOFF_STATE` breaks (c), "the keep-list is never denied". The brief itself says denying `GIT_CONFIG_GLOBAL` sends git back to `~/.gitconfig`.
  - A non-identifier name makes the CLI reject the whole file, by (b)'s own account. The driver's read-back would still match what it wrote, so (f) would not catch it.
  - (b)'s formula for denied names leaves this source out, and Cases screens only the tracked `env` block and carried **read** denies. State whether such a name is dropped with a line or refuses the leaf, and add a cell for each kind.

- NEEDS-HUMAN — **Enterprise managed settings are never mentioned.** `docs/05-check.md:1726-1734` says Claude Code always loads `managed-settings.json` whatever `--setting-sources` says, and that its `sandbox.excludedCommands` widens the leaf. That gets round (a)'s "no `excludedCommands`".
  - Cases covers the tracked, local and user settings files, but not this one.
  - Read literally, the default rule ("cannot show it confined is not started") would refuse on every host that has a managed policy. The existing docs accept it as a stated residual instead.
  - Choose one: refuse, warn, or document it as remaining. Otherwise Do has to choose.

- NEEDS-HUMAN — **The saved-outputs exception in (d) covers only the default config dir.** It names "the folder under `~/.claude/projects` that the CLI names after this leaf's cwd". The target distinguishes two more states:
  - `$CLAUDE_CONFIG_DIR` exported by the operator, which adds a second config dir (`_claude_config_dirs`, `leaf_confine.py:499-505`). Cases mentions this variable only inside the tracked `env` block.
  - `CLAUDE_CODE_PROJECT_DIR_NAME`, which puts every session in one shared folder not named after the cwd (`leaf_confine.py:261-263`, `docs/05-check.md:1160-1164`). Today that folder is denied once it exists, and the leaf loses its own saved outputs.
  - Say whether the exception follows each of these, or whether today's deny stands and is documented.

- NEEDS-HUMAN — **(h) assumes the bundle root is a direct child of the instance root, and that no other entry links to it.** The rule is "every entry the instance root holds at launch, by name, except the bundle root".
  - **Nested bundle root.** `bundle_root` is a free path (`paths.get("bundle_root", "results")` in `config.py`; `copier.yml:165-168`). With `work/results`, the entry `work` is an ancestor of the texts, so the cells say it is not denied. Nothing then says that `work/`'s other entries are denied. With `.`, the bundle root is the instance root, and "except the bundle root" has no clear meaning.
  - **Alias links.** A launch-time entry such as `latest -> results/issue_N` (instance root or bundle root) is denied by name but resolves to this bundle. If the deny applies where the link resolves, the leaf starts and cannot write its texts. The builder's seed refuses when a path it must write lies inside a denied one, in either spelling (`_seed_claude_builder` in `leaves.py`, using `_inside`, `do_safety.py:1200`). Cases handles a linked `results/`, not a link that points into it.
  - State the rule for both: deny the siblings at each level down to the bundle, and either skip or refuse an entry that resolves onto a path the leaf must write.

- NEEDS-HUMAN — **(j) covers fewer refusals than (f).** (j) is headed "Doctor says it before publish does", but its required row fails only for the configured argv, the flow's environment or the tracked settings, plus the missing host tools. These refusals are unsaid for doctor:
  - native Windows, where `_sandbox_host_problem` returns `""` for any non-Linux platform (`leaves.py:3934`), so a doctor row built on it would pass while the driver refuses;
  - a carried read deny that covers the instance root or the bundles;
  - a glob character in an instance-root or bundle-root entry.
  - For each, say whether it fails the row or is found only at publish. A deny on one bundle or the target copy can reasonably be publish-only, but the brief should say so.

- NEEDS-HUMAN — **Two smaller cells have no stated outcome.**
  - **A glob character in a denied path on macOS.** (h) refuses only "on Linux". The brief does not say whether macOS passes the literal path or refuses, and Verification posture lists macOS as not shown anywhere.
  - **`[leaves.publisher] sandbox = false` on a codex, gemini or generic publisher.** (g) promises a line saying the leaf ran unconfined, and (i) promises "one stderr line" saying the harness does not confine it. Say which one prints, so the cell can assert an exact count.

Dimensions enumerated:

| Dimension | Result |
|---|---|
| Family, argv, leaf keys | covered |
| Flow environment | covered, except the config-dir variables above |
| Tracked settings file (missing, malformed, wrong type, linked, extra key) | covered |
| Local and user settings files | covered, except carried env-deny names |
| Managed settings | unsaid |
| Host platform and sandbox tools | covered at publish; doctor gaps above |
| Bundle root (outside, linked, nested, aliased) | first two covered |
| Target copy present or absent, old git, stub publisher | covered |
| Opt-out value | covered, except on an unconfined family |

<!-- pdca:leaf-complete -->
