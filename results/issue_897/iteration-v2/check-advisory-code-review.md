# Advisory code review — issue_897 (publisher spawn holds no host credential)

Lens: bugs the patch introduces, plus reuse / simplification / efficiency. No finding
blocks, and none needs a human decision. The three round-1 findings are fixed in this
diff:

- `families.py:179` now uses an allow-list, with cells for `disabled`, `2` and `y`.
- `leaves.py:4703` hands the leaf `GIT_ALLOW_PROTOCOL=none`, and a `push <primary>` /
  `file://` cell has a positive control.
- docs 03 now matches `_CREDENTIAL_NAME`.

I checked that `commit_base_ref` gives the same ref as the code it replaces. Its
`wave_mode != "merge" and wave_base and wave_tip` → `origin/<stack>` →
`<base_remote>/<base>` order is the same as the old `cut_from_tip` / `stack_branch`
branches. `Onto branch` is handled first, and `publish.publish` returns before reaching
it anyway (`publish.py:225-228`). Gates C4, T3 and host-ci-docs pass.

Small notes, none tagged NEEDS-HUMAN:

- `template/src/pdca_harness/publish.py:261-262`: the "cut from the recorded tip"
  decision now lives in two places. `cut_from_tip` is still worked out locally and used
  for the line-tip guard (`:341`, `:361`). `commit_base_ref` (`publish.py:768`) has
  its own copy of the same test to choose `checkout_base`. They agree today. If one is
  edited without the other, the guard checks a different commit than the one the branch
  is cut from. A simple fix: have the helper (or a small sibling) return both values, or
  have the local code compare `checkout_base == wave_tip`.
- `template/src/pdca_harness/publish.py:483`: `_publish_stacked` already has `onto`
  (`:482`) but calls `commit_base_ref`, which parses the brief again. The result is the
  same, so this is only a redundant re-read. The patch chose it on purpose so all three
  call sites share one helper, as the brief asks.
- `template/src/pdca_harness/leaves.py:4754-4755` and `:4805-4807`: the copy lives
  beside the human's checkout as `<name>.pdca-publish-*`, not under `/tmp`. Only the
  `finally` in `run_publish` removes it. If the driver is SIGKILLed or the machine
  crashes mid-session, a full working tree with the patch applied stays next to the
  checkout, and nothing reaps it later. The brief requires the location
  (`dir=primary.parent`). A cleanup sweep of stale `*.pdca-publish-*` directories at the
  next publish would close this. It is cosmetic, not a security issue: the copy has no
  remote.
- `template/src/pdca_harness/leaves.py:4738-4745`: the copy is built with
  `GIT_CONFIG_GLOBAL` set to an empty file, so the operator's `safe.directory` entries do
  not apply. If the primary checkout is owned by another uid (a container mount, a shared
  checkout), `git rev-parse` / `clone` refuse with "dubious ownership". The publisher
  then runs with no target and only a stderr note. This fails closed as the brief wants,
  but before this patch those operators had a grounded publisher. It may be worth a
  sentence in docs 03's "With no copy" list.

Nothing else found. `_inherited_env` / `drop_env` in `_invoke` (`leaves.py:654-655`)
keeps the old `run_env=None` path unchanged when neither argument is given. The
`_CREDENTIAL_NAME` regex (`leaves.py:4648-4650`) does not catch `PATH`, `PWD`,
`XAUTHORITY` or `SSH_AUTH_SOCK`-style names by accident (the SSH agent keys are dropped
by name). `TemporaryDirectory(ignore_cleanup_errors=True)` needs Python 3.10, and the
project requires 3.11 or newer.

<!-- pdca:leaf-complete -->
