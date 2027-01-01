# Advisory code review: issue_1334

One finding needs a decision and two are minor. I found no crash, leak or cleanup bug in the new launch path: both refusal returns sit inside the `with` / `finally` that remove the scratch directory and the target copy. I re-ran the new test file on the patched tree: 74 tests, OK, 1 skipped (the live `RealClaudePublisher` cell). So nothing here shows that Claude Code enforces the policy.

## Findings

- NEEDS-HUMAN [human] — `template/src/pdca_harness/publisher_confine.py:630`: the tracked-settings allow-list accepts any string in `permissions.allow`, but two kinds of allow rule widen the sandbox itself.
  - **Writes:** the settings schema in the installed Claude Code 2.1.358 says of the sandbox's additional write paths: "Merged with paths from Edit(...) allow permission rules". A tracked `"allow": ["Edit(~/**)"]` should therefore let the leaf's commands write `~/.bashrc` or the real target checkout. The policy's `denyWrite` covers only entries of the instance root, the bundles, `additionalDirectories` and the policy file, and `blockWritesOutsideWorkingDirectories` is described as a limit on file tools.
  - **Network:** the same schema treats `WebFetch(domain:...)` allow rules as a source of allowed domains beside `allowedDomains`. `docs/03-plan.md:812` names only `sandbox.network.allowedDomains` as the way a file could be sent out.
  - **Checked:** `_publisher_refusal` returns `""` (would start) for `Edit(~/**)`, `Edit(//home/me/.bashrc)`, `WebFetch(domain:evil.example)` and bare `WebFetch`. The equivalent `sandbox.filesystem.allowWrite` is refused. I did not run a live session to show the write succeeding.
  - **Reach:** the stock file is not affected; its `Edit` has no path. An instance that added such a rule is, and neither publish nor doctor says so.
  - **Decision:** the brief lists `permissions.allow` as permitted without qualification. Either refuse `Edit(<path>)`-style rules that reach outside the instance root (and decide on `WebFetch(domain:...)`), or accept both and name them in docs 03 item 9. `test_what_it_may_hold` (`template/tests/test_publisher_leaf_sandbox.py:825`) tries only `"allow": ["Read"]`.

- Minor — `template/src/pdca_harness/doctor.py:525`: on native Windows the `publisher sandbox` row reads `OK confined: ...`, although publish always refuses there (`_publisher_platform_problem`, `publisher_confine.py:784`). I confirmed the row with `sys.platform` set to `win32`. Doctor still fails overall through the required `bwrap` / `socat` rows, as the brief accepts, but those point to a Linux package while this row says the leaf is confined. Having `_publisher_posture` ask `_publisher_platform_problem()` as well would fix it.

- Minor, reuse — `template/src/pdca_harness/publisher_confine.py:771-776` repeats the builder's environment screen (`template/src/pdca_harness/leaves.py:3940-3947`): `_unconfinable_env`, then the same loop over `_UNHOOKED_ENV`. The patch already moved that table and the argv screen into `leaf_confine.py`; a small helper there for the loop would keep the two leaves from drifting apart.

## Checked, nothing to report

- The policy's variable list is built from `_spawn_env(merged, drop, profile)`, the same composition `_invoke` spawns with, after `PDCA_TARGET` is set.
- `--settings` comes last, so a list-taking option cannot swallow the seed prompt.
- The write denies handle links, a nested bundle root and a bundle outside the instance without covering the two texts.
- Moving `_edit_rules`, `_option_values`, `_settings_object` and the argv screen out of `leaves.py` keeps the builder's checks; one shared message now says "the leaf's sandbox" instead of "the builder's".

<!-- pdca:leaf-complete -->
