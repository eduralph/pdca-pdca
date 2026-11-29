# Advisory code review — issue 897 (publisher spawn holds no host credential)

Lens: bugs the patch introduces, plus reuse / simplification / efficiency. Grounded on the
patched tree at `$PDCA_TARGET`. Gates: C4 red→green (56 tests, 0 skips), T3 suite OK,
docs and host-CI docs clean, T4 deferred to publish.

**Verdict: no correctness bug found, and nothing needs a human decision.** The notes below
are small and optional.

What I checked and found sound:

- `_invoke` drop-then-overlay (`template/src/pdca_harness/leaves.py:657`): both the
  interactive spawn (`:671`) and the headless spawn (`:696`) use `run_env`, so the drop
  covers both. Every other leaf passes no `drop_env`, so its env is unchanged (`None` when
  `env` is empty, as before).
- `publish._checkout_base` (`template/src/pdca_harness/publish.py:766-775`) gives the same
  result as the inline rule it replaces. `wave_stacked` is `wave_mode != "merge" and
  bool(wave_base)` (`publish.py:251`, still used at `:280`), and `cfg.base_remote` is the
  same value as the local `base_remote`. `cut_base` builds `stack_branch` the same way
  `publish()` does at `:246`.
- `_publisher_copy` cleanup: `built` is set only just before `return dest`, so the
  `finally` removes the holder directory on every failure path and on KeyboardInterrupt
  (Ctrl-C). It fails closed (returns None, no fallback to the real checkout).
- Memory-cap wrapper under the scrub: the `systemd-run --user --scope` probe runs with the
  parent's env, while the real publisher spawn gets the fake `DBUS_SESSION_BUS_ADDRESS`. I
  tested it on this host: `DBUS_SESSION_BUS_ADDRESS=unix:path=<missing> systemd-run --user
  --scope --quiet --collect -- true` exits 0. systemd-run uses its private socket, so a
  memory-bounded publisher still starts.
- `docs/03-plan.md` lists exactly the names and prefixes in `_PUBLISHER_DROP_NAMES` /
  `_PUBLISHER_DROP_PREFIXES`.

Notes (advisory, none blocking):

- `template/src/pdca_harness/leaves.py:4786` — `git clone <local path>` hardlinks the
  object files, so the copy's `.git/objects` share inodes with the real checkout's. A leaf
  that runs `chmod u+w` and rewrites a loose object or pack in `$PDCA_TARGET` changes the
  real checkout's object store, which publish then commits on top of. This adds no new
  reach: the leaf keeps Bash and can write the real checkout by path anyway (brief
  residual 3, docs 03 item 3). But the comments ("not even a local path into the real
  checkout") read as if the copy shields the primary's objects. If that matters later
  (for example once the vendor-sandbox follow-up limits the leaf's writes to the copy),
  `--no-hardlinks` or `--shared`-free copying would be the fix. For now it is
  informational only.
- `template/src/pdca_harness/leaves.py:4872` / `:4883` — `drop` is a snapshot of key
  *names* taken before `handoff.session`, `_publisher_copy` and the spawn. `_invoke`
  re-reads `os.environ` at spawn time (`:657` via `_inherited_env`), so a `GIT_*` / `GH_*`
  key the driver sets on itself in between would get through. Nothing on this path does
  that today. A predicate checked at spawn time would remove the gap, but this is a
  hardening nit, not a bug.
- `template/src/pdca_harness/sweep.py:41` — `sweep` now imports all of `leaves` (a module
  of about 5,000 lines with many imports) just for the two constants `PUBLISH_COPY_INFIX` /
  `PUBLISH_COPY_MARKER`. There is no import cycle (`leaves` does not import `sweep`), so
  it works. Moving the two constants to `worktree.py`, which both modules already import,
  would keep `sweep` light. Optional.
- `template/src/pdca_harness/sweep.py:285` / `:292` — the "remove N orphaned publisher
  copy tree(s)" line is printed before `shutil.rmtree(..., ignore_errors=True)`, and a
  failed removal is not reported. This follows the existing overflow-tree pattern
  (`worktree.py:442`), so it is not new debt this diff should fix. I mention it only
  because a copy is a full clone, not a worktree.

No NEEDS-HUMAN items from this lens.
<!-- pdca:leaf-complete -->
