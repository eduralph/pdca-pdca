# Build notes — issue 931 (publisher spawn drops forge/git credentials)

**Base.** The lane worktree sits at `f4df6fb` (the stack base `pdca-integration/main-r940f92e39f76`
named in `stack-base` / `stack-base-tip`), not the brief's `43b112c`. Line numbers below are
on `f4df6fb` + this patch. Pre-patch the spots the brief cites are: `_invoke`'s env line at
`template/src/pdca_harness/leaves.py:644`, `run_publish` at `:5301-5321`, the prompt's
citation line at `:5360-5361`, the wrapper body at `template/agents/publisher.md.jinja:65-66`.

## What changed

1. **`_invoke` can drop inherited keys** (`leaves.py:583-586`, `:602`, `:637-641`, `:657-658`).
   New `_inherited_env(drop)` returns `os.environ` minus the named keys. `_invoke` takes
   `drop_env=()`; the child env is `{**_inherited_env(drop), **(env or {})}` whenever there
   is an overlay OR a drop set. That last part is criterion (i): before, `if env else None`
   (old `:644`) handed the whole `os.environ` to the child whenever the overlay was empty,
   which is exactly what a claude publisher gets when `handoff.session` yields `{}`. With no
   overlay and no drop it is still `None` (inherit unchanged), so the other five leaves'
   spawns are byte-identical.
2. **Publisher scrub** (`leaves.py:5315-5427`; block header comment `:5315-5325`): `_PUBLISHER_DROP_NAMES`,
   `_PUBLISHER_DROP_PREFIXES`, `_PUBLISHER_MIN_GIT`, `_publisher_drop_keys`,
   `_publisher_scrub_env`, `_publisher_git_refusal`. Ported from the v6 patch
   (`results/issue_897/iteration-v6/patch.diff:283-365`, `:478-499`), minus every copy /
   `PUBLISH_COPY_*` / sweep piece.
3. **`run_publish`** (`leaves.py:5428-5463`): old-git refusal before the spawn (prints one
   stderr line naming the git binary, the version it reported, and the two files to write
   by hand, then returns: `publish._ensure_texts` then aborts "still missing", as it does
   when the leaf writes nothing). The spawn gets `env = shim ∪ handoff ∪ scrub` and
   `drop_env=_publisher_drop_keys()`. The codex `gh` PATH shim, the handoff env and the
   grant `_bundle_grant([d], cfg, profile)` are unchanged. The scrub's scratch dirs live in a
   `TemporaryDirectory` that closes with the session.
4. **Wording**: `_publish_prompt` (`leaves.py:5503-5504`) and the wrapper body
   (`template/agents/publisher.md.jinja:66-68`) add one sentence: gh is not authenticated,
   git has no credential and no transport. The citation line itself is unchanged.
   `.claude/agents/publisher.md.jinja` includes that body, so one edit covers both.
5. **Docs 03** (`docs/03-plan.md:496-563`): the rule, the exact lists (same as the code),
   residuals 1–7.

### Residual 6 wording (the brief's explicit fix vs v6)
v6 said "no `file` transport, so it can't push into the real checkout by its path" and
framed that as protecting the tree publish commits from. That was wrong: local writes need
no transport. The code comment (the Leaf 5 block header at `leaves.py:5315-5325` and the
`GIT_ALLOW_PROTOCOL` comment at `:5392-5399`) and docs residual 6 (`docs/03-plan.md:551-555`)
now say plainly that "no transport" does NOT protect the checkout from
`git -C <checkout> config …` / planted hooks, and point at #933.

### PDCA_TARGET
Peer callsite cited: `_run_review_sandboxed` sets `PDCA_TARGET` in its overlay. This child
only drops an inherited one (it's in `_PUBLISHER_DROP_NAMES`) and sets nothing. Cell (a)
asserts it is absent.

## What I ruled out
- **Mocking `handoff.session` for (i).** I forced the real failure instead: `cfg.root` is
  made `0o555`, so `NamedTemporaryFile(dir=cfg.root)` raises, and the real `except OSError`
  branch (`handoff.py:508-512`) yields `{}`. The test first checks the "could not register"
  stderr line, so the fixture proves it took that path. (Runs as uid 1000; root would
  bypass the chmod. The gate host is not root.)
- **Changing `_invoke`'s rule to always build an env.** That would change every other
  leaf's spawn (`None` → explicit dict). Behaviour is the same but (h) asks that the others
  stay unchanged, so the `None` path stays for "no overlay, no drop".
- **Anything from v6 about the copy, publish.py, sweep.py, cli.py, docs 07/08, the
  admission rewrite.** Out of scope per the brief (child-2 / #933).

## Test
`template/tests/test_leaf_workspace_admission.py`: a NEW class `PublisherLeafEnvironment`
(`:768`) that never replaces `leaves._invoke`. The existing class and its tests are
unchanged (only the import block grew). The publisher's argv is a shell script that dumps
its environment as JSON and records gh / git probes. Cells:

| criterion | test |
|---|---|
| (a) | `test_publisher_holds_none_of_the_forge_or_git_keys_it_inherits` (claude, codex, generic interactive, generic headless) |
| (b) | `test_publisher_points_gh_glab_and_git_at_nothing` |
| (c) | `test_publisher_keeps_every_model_provider_key_and_home_byte_for_byte` (green both legs, regression guard) |
| (d) | `test_publisher_gh_finds_no_login_in_the_operators_hosts_yml`, `test_publisher_gh_finds_no_login_in_the_os_keyring_either` (fake Secret Service bus; both first prove gh outside the leaf logs in from the fixture; both fail, not skip, without gh) |
| (e) | `test_publisher_cannot_push_to_the_checkouts_origin_or_a_local_path` (checkout's `origin` is a local bare repo; control pushes land first, then are removed), `test_publisher_git_cannot_log_in_from_a_netrc_under_the_home_it_keeps` (local HTTP server; control proves git sends the `.netrc` login; the server then sees no request from the leaf) |
| (f) | `test_publisher_is_not_started_on_a_git_older_than_2_32` (2.31.8, 1.9.5, unparsable, empty, `--version` failing → not started; 2.32.0 / Apple 2.39.5 → started), `test_publish_stops_with_the_texts_missing_on_an_old_git` (real `publish.publish` → rc 1, no texts, no ref pushed), `test_publisher_starts_with_no_git_on_path` |
| (g) | `test_the_driver_still_pushes_and_opens_the_pr_after_a_scrubbed_leaf` (real `publish.publish`; real push to the bare origin; recording `gh` stand-in shows the leaf's gh had no token and the driver opened the draft PR with its own; the driver's own env is unchanged) |
| (h) | `test_the_other_five_leaves_still_inherit_the_parents_environment` (real spawns of do_plan, do_plan_batch, run_signoff, run_signoff_batch, run_act; observable only, no assertion on `drop_env`) |
| (i) | `test_publisher_is_scrubbed_when_handoff_registration_fails` |

`test_publish_admits_the_bundles_own_checkout` and `test_no_spawn_admits_a_directory_nobody_named`
are untouched and green.

No assertion prints the leaf's whole environment (it holds the real env of whoever runs the
suite). My first red run did print it through `assertIsNone(rec["env"])`; I replaced both
such asserts with `assertTrue(... is None, msg)` and re-checked that the red-leg output holds
no real env key.

## Evidence (project runners)
- `engine/scripts/run-verify.sh` (C4): green leg `Ran 30 tests … OK`; red leg (production
  hunks reverted, test kept) `Ran 30 tests … FAILED (failures=28)`; `PDCA-EVIDENCE: C4 PASS`.
  No skips in the module.
- `engine/scripts/run-suite.sh` (T3): root suite 52 OK; driver suite 2999 OK (skipped=2,
  none in this module). `tests/test_publish_slice.py` is in that run, green.
- `engine/scripts/run-docs-check.sh` (T2): lint_docs OK, render + link audit OK.
- Commit-readiness: the target has no pre-commit config or formatter; its CI runs the docs
  checkers and the suites above, all green. pyflakes is not installed here; the module
  compiles and every new import is used.

## Refuting my own test
- **(a) Genuine red?** Yes. The C4 red leg reverts `leaves.py` (keeps the test) and 28
  subtests fail. The reasons are the right ones, not fixture breakage: "GH_TOKEN reached the
  leaf (removed, not blanked)" (a, g, i, no-git), "gh in the leaf read the login from
  hosts.yml" / "…from the OS keyring" (d — the outside fixture checks passed first),
  "origin-push: the leaf pushed" (e — the injected ref was created in the bare repo),
  the HTTP server received `Basic b3Bl…` from the leaf (e/netrc), `gh-config-isdir '1' != '0'`
  (b), and the leaf WAS started on fake git 2.31 (f). (c) and (h) stay green on both legs, by
  design (regression guards).
- **(b) Production path?** Yes. Every cell calls the real `leaves.run_publish` (or the real
  `publish.publish`, or the real other-leaf entry points), which calls the real `_invoke`,
  which spawns the real subprocess. The only stand-ins are the leaf program itself (a
  recording script in place of claude/codex, which is the point), the fake `git --version`
  wrapper for (f) (it execs the real git for everything else), and the recording `gh` in (g)
  (the host CLI; the leaf's side of (d) uses the real gh).
- **(c) Fixture includes the fault?** Yes. The parent env exports every key (a) names with a
  `forge-sekret` value; (d)'s hosts.yml and fake keyring each first log the real gh in from
  outside the leaf; (e)'s pushes and `.netrc` login are first shown to work without the
  scrub; (i) forces the real handoff registration failure and checks it happened. The (e)
  cells leave `GIT_DIR` out of the parent on purpose: with it, an unfixed leaf's git would
  fail for that reason alone and the cell would be green for the wrong reason.

## For the human at sign-off
- Residual 7 (`safe.directory` lost under the empty global/system config) is a stated
  NEEDS-HUMAN accept in the brief; it has no test cell (needs a second uid). Documented at
  `docs/03-plan.md:556-561`.
- Residual 5: a model CLI logged in through the Secret Service keyring can't log in inside
  the publisher. Accepted 2026-11-11 per the brief; documented.
