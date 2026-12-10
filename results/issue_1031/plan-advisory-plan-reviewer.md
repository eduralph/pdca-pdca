Bash was unavailable in this run (`apply-seccomp: … Permission denied`); the review was done with Read/Grep/Glob only.

# Plan review — builder-sandbox-codex-argv-confinement

- NEEDS-HUMAN — **The target is already child-1's folded result, so the brief's "main @ cb3131b" framing and almost every `leaves.py` citation are stale.** The target checkout already has #1029: `_SANDBOX_FAMILIES` (`leaves.py:3218`), `_unconfined_why` (`leaves.py:3363-3369`) and the "ran unconfined" line in `_after_builder` (`leaves.py:4055-4064`). So the brief's split into a `main` half and a post-child-1 half (`Measured where`, `Reproduction`) describes a state `main` no longer has. The cited lines no longer point at the code the brief names:
  - "#230 grant `leaves.py:3229-3241`" — those lines are git-config constants (`_CONFIG_READ_MAX`, `_GIT_LINKED`). The grant is now at `leaves.py:4104` and `:4129`, inside `_do_build_command` at `:4067`, not `:3190`.
  - `_unconfinable_argv` is at `:5495`, not `:4578`.
  - `_check_leaf_confinement` is at `:5565`, not `:4648-4667`.
  - `_bring_in` is at `:3059`, not `:3048`.
  - `_drop_output_dir` is at `:2693`, not `:2682`.

  Do is told to "cite `path:line` on the target branch for every change" and the Check reviewer will compare against these citations, so they need re-pinning (only the `families.py` lines still match). Also note that #1054 (PLANNED) will move these lines again before this child builds.
- NEEDS-HUMAN — **The base named under Falsifiability contradicts the dependency edges.** Falsifiability says the gate runs on "`$PDCA_VERIFY_BASE`: #1029 and #1030". But the Ordering note says #1030 was split into #1052/#1053/#1054 and the edge now points at #1054, and `Depends on: 1029, 1054` agrees. `dependency-state.json` shows 1029 COMPLETE and 1054 PLANNED. The verify base should be stated as #1029 + #1052 + #1053 + #1054 (the chain this child is ordered after), not #1030. Otherwise the red→green base is a bundle that no longer exists. Also, 1054 is only PLANNED: it rewrites the same launch block and very likely `_unconfined_why` / the unconfined line. The brief's definition of "the unconfined line" (child-1's text, matched on `ran unconfined` + `codex`) may not survive #1054. The brief should either pin that text as a contract #1054 must keep, or say that the matcher follows whatever #1054 ships.
- NEEDS-HUMAN — **The brief doesn't say which argv is screened, and profile-injected argv is an unscreened widening channel.** The brief screens "its argv" / "builder-argv". The codex launch argv, though, also gets profile fields that `[families.codex]` can override:
  - `effort_argv` (`families.py:117`, applied at `leaves.py:186-189`);
  - `network_argv` (`families.py:121`, applied at `leaves.py:5637-5638`);
  - `stream_argv` (`leaves.py:803`);
  - the *new* temp-root fields this brief adds, and makes overridable on purpose.

  `effort_argv = ["-c", "sandbox_mode=danger-full-access"]`, or a temp-root override with `-s danger-full-access`, would turn the sandbox off without any word in `leaf.argv`. The criterion needs to say whether the confinement reading runs over the fully composed argv (configured argv + every profile-injected field), and needs a red cell for an override-injected off value. Otherwise "an off/widened sandbox launches silently" stays true through config.
- NEEDS-HUMAN — **"In every spelling" isn't checkable against the brief's own list, and the list has likely gaps.**
  - The off-list names only `--dangerously-bypass-approvals-and-sandbox`. Recent codex-cli also accepts an alias for it (`--yolo`), and the brief neither lists nor excludes it.
  - `-c sandbox_workspace_write.writable_roots=…` is covered, but the inline-table TOML form (`-c 'sandbox_workspace_write={writable_roots=["/"]}'`) and quoted TOML keys (`-c '"sandbox_mode"=…'`) are not. Yet the brief itself says `-c` values are parsed as TOML.

  The success criterion should either make the screened table *derived from* the pasted `codex exec --help` (every alias listed there gets a cell), or narrow the claim from "every spelling" to the enumerated list. As written, the Check reviewer is asked to compare a table with help output, but nothing fails red when an alias is missing.
- NEEDS-HUMAN — **The scope has at least three separable changes beyond "read codex confinement from argv":**
  1. Revoking the #230 bundle grant for codex.
  2. A new temp-root / `TMPDIR` lifecycle (a new `<out>/tmp` directory, its removal on every path before copy-in, and its interaction with `_drop_output_dir(only_if_empty=True)` at `leaves.py:4204`/`:4214`).
  3. New `families.resolve` validation, plus the docs/template comment edits.

  The brief justifies (2) by the human's v5 §9 ruling, but that ruling sits in an out-of-bundle file (`/home/eddie/.../SUMMARY.md`) and this bundle has no notes.json and no thread comments to check it against. The human should confirm (2) and (3) belong in this child rather than a follow-up. (2) in particular touches the #976 output-directory lifecycle on the failure paths. Its only cell is the success path ("reaches BUILT"), so a failed or interrupted builder that left `$TMPDIR/scratch` has no cell, and the "whatever the outcome" claim goes untested.
- NEEDS-HUMAN — **The bundle-revocation rests on an unverified vendor claim with no red cell.** The brief says that under `workspace-write`/`read-only`, "`<bundle>/brief.md` stays readable without the grant" and leaves this to a build-notes citation. Every gated test fakes the builder, so if that claim is wrong for some codex configuration (for example a config.toml restricting reads), every codex Do breaks with nothing red. The human should decide whether a doctor or live check is wanted, or whether accepting it as a documented assumption is enough.
- NEEDS-HUMAN — **The provenance can't be checked from the bundle.** There is no `notes.json` and no `sources/`, and the brief says #977's thread "has no comments". The human rulings it relies on (temp roots, the `-o`/`-p`/`--trust` holes, the `writable_roots` residual, the strict chain) are cited only by absolute paths in another checkout. I could not confirm that the problem statement matches the tracker record. The human should confirm at sign-off that these citations are accurate.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
