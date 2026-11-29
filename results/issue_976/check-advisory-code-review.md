# Advisory code review — issue #976 (iteration 4)

Lens: correctness bugs the patch introduces, plus reuse / simplification / efficiency.
All `path:line` refs are on the patched target at `$PDCA_TARGET`.

**Result: no correctness bug found on this lens, so there are no NEEDS-HUMAN items.** I
traced the hold (`_hold_before_do`), the pre-launch listing, `_audit_bundle`, the scrub,
`_bring_in` / `_copy_in` / undo, the read-back, the failed-builder and `BaseException`
clean-up paths, and the failure report. Each fix from the round-3 carry-forward is in the
code and has a test cell. Checked:

- The staging root is resolved before launch, and copy-in requires `realpath(src) == src`
  (`template/src/pdca_harness/leaves.py:2856`).
- Copy-in with no staged `patch.diff` brings nothing in (`leaves.py:2958-2962`).
- With `refused=True`, the report defers to the refusal line instead of saying "nothing
  was copied" (`leaves.py:3028-3029`).
- Output-dir clean-up never raises (`leaves.py:2554-2566`).
- The env overlay is safe: the no-worktree branch now passes `{PDCA_DO_OUTPUT: …}` instead
  of `None`, and `_invoke` merges it over `os.environ` (`leaves.py:645`), so PATH is kept.
- The C4 red leg is all assertion failures (62); the old setup crash from the `t -> .`
  cell is gone.

Low-priority notes. None of them gates the patch or needs a rebuild:

- **Stale shipped comment.** `template/pdca.toml.jinja:507-511` still says the codex
  builder "writes patch.diff / the test / build-notes.md in the bundle dir" and that the
  bundle grant exists "so those artifacts land despite the sandbox". This file is rendered
  into every instance's config, and the claim is now false: the builder writes to
  `$PDCA_DO_OUTPUT`, and the bundle grant stays only for reading `brief.md` until #977.
  The patch fixes the matching wording in `AGENTS.md.jinja` and `agents/builder.md.jinja`
  but misses this one. It is a one-line comment fix whenever the file is next touched.
- **Repeated full hashing (efficiency).** `_fingerprint` hashes the full content of every
  audited top-level entry, which includes every `iteration-v*` archive and `sources/`.
  On a successful Do this runs three times: the pre-launch listing
  (`leaves.py:2628`), the audit in `_bring_in` (`leaves.py:2934`), and the read-back
  (`leaves.py:2899`). The cost grows with the number of iterations, but at today's
  bundle sizes (a few MB) it is small. The content hash is what lets the audit catch an
  in-place rewrite, so a cheaper size/mtime check would weaken the guard. Leave as is
  unless bundles grow large.
- **Kept output directories pile up.** A failed or refused Do keeps its output directory
  under `<instance>.pdca-do/` whenever it is not empty (`leaves.py:3174`, `:3184`,
  `:3195`, `:3203`). Nothing ever removes these, and a builder that leaves
  `__pycache__/` or `.pytest_cache/` makes them non-empty. The brief intends this (the
  directory is kept for the post-mortem), but in a long unattended `pdca flow` sweep with
  repeated failures they will add up. This could be a follow-up for `pdca cleanup`; it is
  out of scope here.
- **Misleading advice when the rubric snapshot is deleted (wording nit).** A
  `rubric-snapshot.md` the builder deleted is sorted into `changed`
  (`leaves.py:2655`), not `planted`; only a snapshot that changed in place is moved to
  `planted` (`leaves.py:2653`). So the refusal line tells the operator to "put right by
  hand" a file the next Do re-creates by itself. Do still refuses, so the guard is
  intact; only the advice is off.

<!-- pdca:leaf-complete -->
