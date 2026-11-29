# Advisory code review: issue 931 (publisher spawn drops forge/git credentials)

Lenses: bugs the patch introduces, plus reuse/simplification. Advisory only, not a gate.

I found no correctness bug in the production hunks. Every gate is green or deferred (C4 is red before the fix and green after, per `gate-logs/C4-verify.log`; T3 suite OK). Points I checked and found sound:

- `template/src/pdca_harness/leaves.py:658`: the drop is applied first, then the overlay, and `if env or drop_env` makes the drop hold when the overlay is `{}`/`None`. That covers cell (i). The other five leaves pass no drop set, so they get `run_env = None` as before.
- `leaves.py:658` feeds both spawn branches (interactive `subprocess.run` and headless `progress.run_with_heartbeat`). `progress.py:236` passes `env` through without merging `os.environ` back in, so the drop survives on the headless path too.
- `leaves.py:5439`: the git-version check uses the same `PATH` the child gets (the shim's `PATH` for codex, else the parent's). The check runs before `handoff.session` and before any scrub temp dir exists, so the refusal path leaves nothing behind.
- `leaves.py:5383`: the memory-cap wrapper (`systemd-run --user --scope`, `leaves.py:320-347`) still starts the child with the dead `DBUS_SESSION_BUS_ADDRESS`. I checked this on this host: it exits 0 (it reaches the user manager's private socket under `XDG_RUNTIME_DIR`). So the D-Bus scrub does not break capped publisher spawns.
- `GIT_CONFIG_GLOBAL` also stops git from reading `$XDG_CONFIG_HOME/git/config` (git uses it in place of both global files), so the scrub has no XDG side door.

Findings:

- NEEDS-HUMAN [human] — `template/src/pdca_harness/leaves.py:5331-5342` against `leaves.py:3119-3127`: the codebase already names forge tokens that the new drop lists miss. `_DENIED_ENV_VARS` (reviewer sandbox) lists `GL_TOKEN`, `CI_JOB_TOKEN`, `ACTIONS_ID_TOKEN_REQUEST_TOKEN` and `ACTIONS_RUNTIME_TOKEN`. None of these match `_PUBLISHER_DROP_PREFIXES` or `_PUBLISHER_DROP_NAMES`, so a publisher started from a GitLab CI job or a GitHub Actions runner still gets a token that can push or mint credentials. The brief fixes the lists exactly ("the lists in code and docs 03 match exactly"), and residual 4 already admits that removal goes by name. So this is a scope call, not a builder fix: either add these names (in code and in `docs/03-plan.md:14-20` together), or leave them under residual 4 and name them there.
- `template/src/pdca_harness/leaves.py:5331-5342` and `leaves.py:3119`: two hand-kept lists of forge credential names now exist, one per leaf. That is a reuse/drift risk. Not a defect in this diff, because the brief scopes the lists. A later change could derive both from one source.
- `template/tests/test_leaf_workspace_admission.py:1275`: cell (i) makes handoff registration fail with `chmod 0o555` on the instance root. When the suite runs as root (for example in a container CI), the chmod does not block the write. The fixture check at the next assertion then fails the test instead of passing it falsely. That fails safe, but the cell would go red on a root gate host for a reason unrelated to the fix. Low priority. Forcing `handoff.session` to yield `{}` some other way (for example a read-only bind, or patching only the state-file write) would avoid it. This is not a NEEDS-HUMAN item: the current gate host runs it green.
- `template/src/pdca_harness/leaves.py:583-586` with `:5350-5362`: a small simplification. `_publisher_drop_keys()` walks `os.environ` to build a name tuple, and `_inherited_env` then walks `os.environ` again and filters by `frozenset` of that tuple. A predicate would do it in one pass. It is harmless (a few hundred keys, once per publish), and the brief asks for the `drop_env=` name-set shape, so I'm not asking for a change.

Nothing else to report on either lens.

<!-- pdca:leaf-complete -->
