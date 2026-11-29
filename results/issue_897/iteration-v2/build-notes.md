# Build notes — issue 897 (child-1 of #853), iteration 2: the publisher leaf holds no host credential

Target: `eduralph/pdca-harness @ main`, built in the lane worktree
`/home/eddie/pdca/pdca-harness-0.59.pdca-wt-l0` at `a36826c` (the bundle's
`stack-base-tip`). Every `path:line` below is on that tree with this patch applied.

This iteration starts from iteration 1's patch (`iteration-v1/patch.diff`, applied
unchanged) and fixes the three implementation findings the carry-forward sent back.
Nothing else in the design moved. The deferred findings are left for the human (listed
at the end).

## What iteration 2 changed

### 1. The cloud-route switch is an allow-list now (was: a deny-list that failed open)

- `template/src/pdca_harness/families.py:175-179` — `_ON = {"1", "true", "yes", "on"}`
  replaces iteration 1's `_OFF = {"", "0", "false", "no", "off"}`.
- `families.py:198` — a `"<PREFIX> if <SWITCH>"` entry is kept only when the switch,
  trimmed and lower-cased, is in `_ON`. Anything else is off.
- Where the set comes from: the installed Claude Code 2.1.319 parses
  `CLAUDE_CODE_USE_BEDROCK` / `CLAUDE_CODE_USE_VERTEX` with
  `function Pe(e){…let n=String(e).toLowerCase().trim();return["1","true","yes","on"].includes(n)}`
  (read straight out of the binary at `~/.local/share/claude/versions/2.1.319`). So the
  driver now keeps `AWS_*` / `GOOGLE_*` exactly when the CLI would use them, and never
  for a value the CLI ignores (`disabled`, `2`, `y`, `enabled`, …).
- Comments and docs updated to say the same: `families.py:87-94`, `families.py:183-188`,
  `docs/03-plan.md:513-518`, `docs/09-configuration-reference.md:187`.

Test: `test_real_spawn_keeps_cloud_credentials_only_on_claudes_cloud_route`
(`template/tests/test_leaf_workspace_admission.py:881-906`) now runs Bedrock on
`1`, `true`, `YES`, ` On ` (kept) and `0`, `""`, `disabled`, `2`, `y`, `enabled`, `false`,
`off` (dropped), Vertex on `1`, `True` (kept) and `enabled` (dropped), plus codex with the
claude switch on (dropped). Every cell is a real spawn and reads the leaf's actual
environment.

### 2. The leaf may use no git transport at all (was: `file`, which let it push into the real checkout by path)

The reviewer's case reproduced here before I changed anything (git 2.53.0, scratch repo
under the worktree's ignored `.cache/`): after `remote remove origin`, with
`GIT_ALLOW_PROTOCOL=file` and empty global/system config, `git push <primary>`,
`git push file://<primary>` and even `git -c protocol.file.allow=always push ../<primary>`
each created a branch in the primary. With the allow-list set to `none` (or to `""`) all
three failed with `fatal: transport 'file' not allowed`, `https` stayed refused, and
`git log` in the copy still worked.

- `template/src/pdca_harness/leaves.py:4695-4703` — the leaf's `GIT_ALLOW_PROTOCOL` is
  `none`, a list that names no protocol git has. git then refuses every transport: the
  network ones (so `~/.netrc` still can't be used) and `file` (so no push into the
  primary by its path).
- `leaves.py:4738-4742` — `_publisher_copy` builds the copy with
  `{**env, "GIT_ALLOW_PROTOCOL": "file"}`: cloning a local path is git's `file` transport,
  and this is the one step that needs it. It runs before the leaf starts. The docstring
  says so (`leaves.py:4724-4726`).
- The leaf reads the copy with local git only (`log`, `diff`, `blame`, `show`), which
  needs no transport. `handoff.py` runs no git at all (checked with grep).
- Prompt and role prompt say git can't fetch or push, not even to a local path:
  `leaves.py:4860-4862`, `template/agents/publisher.md.jinja:95-97`. Section comment:
  `leaves.py:4617-4619`.

Why `none` and not the empty string: both work (tested above). `none` reads as what it
is in an `env` dump; `GIT_ALLOW_PROTOCOL=` looks like "blank, no restriction" to a human.
A `git-remote-none` helper on `PATH` would be allowed under `none`, but the leaf could
only get one there by writing it itself, which is just running its own code — it already
has Bash. Switching to `""` is a two-line change (`leaves.py:4703`, test `:101`).

This deviates from the brief's success criterion text, which lists
`GIT_ALLOW_PROTOCOL=file`. The criterion's purpose ("git cannot reach a credential or the
network by default … which also closes `~/.netrc`") still holds, and is now stricter;
the change is what the iteration-1 sign-off asked for.

Tests:
- `_LEAF_SCRIPT` (`test_leaf_workspace_admission.py:139-149`): every real spawn that has
  a copy finds the real checkout's path the way a leaf would (strip `.pdca-publish-*`
  off `$PDCA_TARGET`), runs a CONTROL `GIT_ALLOW_PROTOCOL=file git push --dry-run` to it,
  then a real `git push <primary> HEAD:refs/heads/injected` and a
  `git push file://<primary> …`.
- `_assert_cannot_push_into` (`:751-765`), called from `_assert_grounded_on_the_copy`
  (`:749`), so it runs in every real-spawn cell with a copy (claude, generic interactive,
  generic headless, codex, the untouched-checkout cell, the driver end-to-end cell). It
  asserts the path found is the real checkout, the control returned 0 (the fixture CAN
  reach the checkout this way), both real pushes failed with `transport 'file' not
  allowed`, and no `injected` ref exists in the checkout.
- New cell `test_real_spawn_cannot_push_into_the_real_checkout_by_its_path`
  (`:767-778`): the same, plus every ref in the checkout (`for-each-ref` name + sha)
  unchanged by the spawn.
- `_SCRUB` (`:98-101`) and `_assert_holds_no_credential` (`:722`) expect `none`.

### 3. docs 03 states the rule the code applies

The reviewer was right that docs 03 described a narrower rule than `_CREDENTIAL_NAME`.
`docs/03-plan.md:500-518` now lists the whole rule as the code applies it, and names
where it lives (`_CREDENTIAL_NAME` and `_publisher_drop_keys` in
`src/pdca_harness/leaves.py`):
- contains, in any case, `TOKEN`, `SECRET`, `PASSW`, `PASSPHRASE`, `CREDENTIAL`, `CREDS`,
  `COOKIE`, `NETRC`, `APIKEY`, `JWT`, `BEARER`, `OAUTH`, `PRIVKEY`, `PRIVATEKEY`,
  `PRIVATE_KEY`;
- has, in any case, `KEY`, `PAT`, `AUTH`, `PW`, `PASS` as a whole `_`-separated word, or
  `PWD` as a word after the first;
- starts with one of the ten prefixes (now including `BITBUCKET_`, `GITEA_`, `FORGEJO_`);
- is one of the SSH agent's names, or an inherited `PDCA_TARGET` / `PDCA_WORKTREE`.

I first wrote "upper or lower case" over all four sub-rules, then caught that the prefix
and exact-name checks are case-sensitive in the code (`leaves.py:4665`); the text
now says "in any case" only on the two regex rules.

How I checked the docs against the code: a scratch script (`.cache/check_docs_rule.py`
in the worktree, not shipped) drove the real `leaves._publisher_drop_keys` with 49 names
the docs say must go (one or more per listed part, word, prefix and name, upper and
lower case) and 15 that must stay (`PATH`, `PWD`, `OLDPWD`, `MONKEY`, `KEYBOARD_LAYOUT`,
`COMPASS`, `XAUTHORITY`, `PATHEXT`, `ANTHROPIC_API_KEY`, `CLAUDE_CODE_OAUTH_TOKEN`,
lower-case `git_dir` / `gh_host`, …), plus the 12 switch values. Result: `mismatches:
none`.

Also brought in line:
- The `_CREDENTIAL_NAME` comment (`leaves.py:4638-4647`) said "matched anywhere in the
  name", which is false for the whole-word part. It now states the same three-way rule as
  docs 03 and says to change the two together.
- The docs 09 `auth_env` row (`docs/09-configuration-reference.md:187`) named only five
  never-kept groups; it now lists all eight plus the SSH agent, gives the switch's on
  values, and says a `[families.<name>] auth_env` table REPLACES the built-in list
  (true: `families.resolve` does `replace(base, **kwargs)`, `families.py:172`), so an
  operator must repeat the built-in prefixes they still need. That last sentence touches
  the deferred Gemini finding only as a fact; it does not decide it.
- The docs 03 residual list (`docs/03-plan.md:541-545`) now also names
  `GIT_ALLOW_PROTOCOL=file` as a deliberate re-point, and git run straight in the real
  checkout (the leaf keeps the operator's file access, and the copy's name gives the
  path away). Both are honest consequences of finding 2: the default reach is closed,
  a deliberate step still isn't.

## The whole patch, for reference (unchanged from iteration 1 apart from the above)

- **Drop capability in `_invoke`**: `drop_env` (`leaves.py:602`), environment built as
  `{**_inherited_env(drop_env), **(env or {})}` (`leaves.py:657`, helper `:583-586`).
  Base was `{**os.environ, **env}` (`leaves.py:644` on `a36826c`): it could add a key,
  never remove one. With neither argument the spawn inherits unchanged, so the other
  leaves are byte-identical.
- **What the publisher may not inherit**: names `:4627-4628`, never-kept prefixes
  `:4633-4634`, cloud prefixes `:4637`, name shape `_CREDENTIAL_NAME` `:4648-4650`,
  applied by `_publisher_drop_keys` `:4653-4672`, keep list from `families.auth_prefixes`.
- **Scrub keys** `_publisher_scrub_env` `:4675-4704`: empty `GH_CONFIG_DIR`,
  `GLAB_CONFIG_DIR`; one empty file for `GIT_CONFIG_GLOBAL` / `GIT_CONFIG_SYSTEM`;
  `GIT_CONFIG_COUNT=0`; `GIT_SSH_COMMAND` / `GIT_ASKPASS` = `false`;
  `GIT_TERMINAL_PROMPT=0`; `GIT_ALLOW_PROTOCOL=none`.
- **The copy** `_publisher_copy` `:4707-4772`: `publish.commit_base_ref` (`:4750`),
  `rev-parse --verify` in the primary with no fetch, `mkdtemp(dir=primary.parent)`
  (`:4754`), `git clone -q --no-checkout` (`:4756`), every remote removed (`:4757-4758`),
  `checkout --detach` (`:4759`), identity and signing pinned as `_reviewer_repo` pins
  them (`:4760-4763`; cf. `leaves.py:2878-2880` on `a36826c`), `git apply` uncommitted
  (`:4764`). Fail closed with one stderr note naming the ref, half-made clone removed.
- **`run_publish`** `:4775-4809`: shim composition kept as on the base; scrub, drop, copy
  (`:4792-4794`); `PDCA_TARGET` only when there is a copy (`:4798`); grant is
  `_grant_argv([copy])` (`:4804`) instead of `_bundle_grant([d], …)` (`leaves.py:4618` on
  `a36826c`); copy removed in `finally` (`:4807`).
- **Prompt** `_publish_prompt` `:4812` on: names `$PDCA_TARGET` and the copy's path, base
  AS LAST FETCHED, patch UNCOMMITTED, not the tree the driver commits onto, `gh` not
  authenticated, no credential / remote / transport. With no copy, says `$PDCA_TARGET`
  is unset.
- **One base-ref helper** `publish.commit_base_ref`
  (`template/src/pdca_harness/publish.py:752-773`), called by `publish.publish`
  (`publish.py:262`), `_publish_stacked` (`publish.py:483`) and the copy. Fetches stay in
  the push plans.
- **`families.py`**: `auth_env` field (`:94`), built-ins claude (`:118-119`), codex
  (`:133`), gemini (`:139`), generic `()`; `auth_prefixes` (`:182-201`).
- **Role prompt body** `template/agents/publisher.md.jinja:65-72`, `:95-97`; **docs**
  `docs/03-plan.md:496-547`, `docs/09-configuration-reference.md:187`.

Iteration 1's reasoning on the alternatives still stands and is in
`iteration-v1/build-notes.md` ("Decisions a reviewer might question", "Alternatives
rejected"): `git archive` ruled out by the brief; `git worktree add` shares the primary's
`.git/config` (and `remote remove` there would remove the PRIMARY's remote); a guard
instead of removal is child-2's job and against the invariant.

## Deferred findings — deliberately not touched

These sit in `deferred-findings.json` for the human. I did not act on them:
- `gh auth token` reaches the OS keyring over D-Bus with an empty `GH_CONFIG_DIR`, so
  "`gh` is not authenticated" (prompt `leaves.py:4860`, role prompt
  `publisher.md.jinja:95`, docs 03 `:519`) may be overstated on a desktop with a keyring
  login. Rewording vs. closing it (`DBUS_SESSION_BUS_ADDRESS`, `XDG_RUNTIME_DIR`) is the
  human's call. I also left out the adversary's optional `(^|_)SESSION(_|$)` widening:
  it would drop `DBUS_SESSION_BUS_ADDRESS` too, which is the same decision.
- Gemini keeps only `GEMINI_`; codex on Azure loses `AZURE_OPENAI_API_KEY`.
- The plan-level items (prior-art, commit equality, Onto branch, thread, sources,
  config-knob scope, two wrappers, ordering note) were answered in the brief's
  plan-review response.

One new observation for the same human decision as the Gemini item: Claude Code 2.1.319
knows six cloud switches, not two —
`["CLAUDE_CODE_USE_BEDROCK","CLAUDE_CODE_USE_FOUNDRY","CLAUDE_CODE_USE_ANTHROPIC_AWS","CLAUDE_CODE_USE_ANTHROPIC_GOOGLE_CLOUD","CLAUDE_CODE_USE_MANTLE","CLAUDE_CODE_USE_VERTEX"]`
in the binary. The brief keeps `AWS_*` / `GOOGLE_*` only for Bedrock / Vertex, and I
followed it. A Claude publisher on `ANTHROPIC_AWS`, `ANTHROPIC_GOOGLE_CLOUD` or `MANTLE`
loses its cloud credentials, so its CLI fails to log in (fails closed, loudly). Fix if
wanted: more `"AWS_ if …"` / `"GOOGLE_ if …"` entries in `families.py:118-119`, or a
release-note line pointing at `[families.claude] auth_env`.

Not carried forward and not done: the code reviewer's minor note that a SIGKILLed
publisher session leaves `<repo>.pdca-publish-*` beside the checkout with nothing to reap
it. Disk clutter only; a reaper that deletes directories next to the user's repo needs
its own care (a concurrent publish could own one).

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes, twice.**
  - Against the base (the C4 contract): `./engine/scripts/run-verify.sh` with
    `PDCA_BUNDLE` / `PDCA_WORKTREE` set and a 20-minute `timeout`. Green leg:
    `Ran 43 tests … OK`. Red leg (production hunks reverted, test kept): `Ran 43 tests …
    FAILED (failures=54)` (subtests count one each), no `ERROR`, no `_FailedTest`.
    Verdict line: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. 28 of the
    43 test methods fail; the 15 that stay green are the sign-off / Plan / Act / lane /
    generic admission tests and `test_stub_publisher_does_not_spawn`, none of which this
    patch should move. The red reasons are the brief's falsifiability: `GH_TOKEN reached
    the leaf (removed, not blanked)` 32 times, `the spawn was grounded on no copy at all`
    10 times, the real checkout admitted (`'/tmp/…/repo' unexpectedly found in
    ['/tmp/…/repo']`). The new push cell fails on the base with `fixture check: … it said:
    fatal: not a git repository: '/operator/sekret-gitdir'`: before the fix the leaf
    inherits the parent's `GIT_DIR`, which is the defect too. The worktree was back at
    exactly `patch.diff` afterwards (`git diff HEAD | cmp - patch.diff` clean).
  - Against iteration 1's production code (the findings this round is about): I put
    `iteration-v1/patch.diff`'s `template/src` hunks back in place of mine and ran the new
    test module: `FAILED (failures=42)`, 17 of 43 test methods. Most real-spawn cells fail
    first on the exact value (`'file' != 'none'`); the behaviour failures that matter are
    `path-push: the leaf pushed into the real checkout` (`'0' == '0'`) in
    `test_the_real_checkout_is_not_touched_by_a_real_spawn`, `AWS_SECRET_ACCESS_KEY
    reached the leaf` for Bedrock `disabled`, `2`, `y`, `enabled`, and
    `GOOGLE_APPLICATION_CREDENTIALS reached the leaf` for Vertex `enabled`. I then moved the
    push check to the top of the new push cell and re-ran it and the cloud test against the
    same v1 code: the push cell now fails on `path-push: the leaf pushed into the real
    checkout` itself. The tests green against v1 are the base-ref and admission cells v1
    already got right. My files were copied back afterwards and the module re-run green.
- **(b) Production path? Yes.** The real-spawn cells restore the ORIGINAL `_invoke`
  (`leaves._invoke = self._orig_invoke` in `_real_publish`) and call
  `leaves.run_publish`, so the real `_publisher_drop_keys` (with `families.auth_prefixes`
  and the new `_ON`), `_publisher_scrub_env` (with `none`), `_publisher_copy` (built
  under `file`) and a real `subprocess.run` of the leaf all run. The pushes into the
  checkout are made by real git inside that real leaf process, with the leaf's real
  environment. The end-to-end cell goes through `publish.publish` →
  `_ensure_texts` → `leaves.run_publish`. The only stand-ins are the leaf program (a shell
  script, the brief's "stub publisher leaf") and the host's `gh pr create`.
- **(c) Fixture includes the fault? Yes.** The parent environment exports every
  credential shape the brief names, an inherited `GIT_DIR`, the operator's
  `GH_CONFIG_DIR`, a `PDCA_TARGET` pointing at the real checkout, and a `GIT_SSH_COMMAND` /
  `GIT_ASKPASS` that leaves a mark if run. Every fixture checkout has a push-capable
  `origin`. For the push hole: the leaf script finds the real checkout's path from the
  copy's name, and a CONTROL push with `file` allowed returns 0 in the same leaf, so the
  checkout really is reachable that way, and the test asserts that before it asserts the
  leaf's own pushes are refused. For the switch: the off-values are exactly the four the
  reviewer showed leaking, plus `0`, `""`, `false`, `off`. The `.netrc` cell still proves
  this git DOES send the netrc login without the scrub before asserting it can't.

## Verification runs (this host: Python 3.14.4, git 2.53.0, gh 2.103.3)

- Bundle test module, from `template/` (the command C4 runs, under `timeout 600`):
  `Ran 43 tests … OK`, none skipped, so the `gh` and `.netrc` cells ran.
- C4 gate (`./engine/scripts/run-verify.sh`): PASS, as above. Run on the final tree.
- Related modules (`test_leaf_workspace_admission`, `test_publish_slice`,
  `test_families`, `test_handoff_reap`, `test_flow_publish_raise_after_push`,
  `test_integrate_bundle_base`, `test_guard_shim`): `Ran 220 tests … OK`.
- T3 gate (`./engine/scripts/run-suite.sh`, `timeout 2400`): root suite `Ran 52 tests …
  OK`, driver suite `Ran 2981 tests … OK (skipped=2)`, `PDCA-EVIDENCE: root suite OK,
  driver suite OK`. That run predates one test-only edit (a clearer failure message in
  `_assert_cannot_push_into`); the module and C4 re-ran after it.
- T2 gate (`./engine/scripts/run-docs-check.sh`), run on the final tree: `lint_docs: OK`,
  `render_site: wrote 70 page(s) … link audit OK`. I also rendered the site into
  `.cache/site` and read the docs 03 section back: the nested list renders as a list.
- Docs-vs-code check (`.cache/check_docs_rule.py`, scratch): `mismatches: none`.
- Leak scan of the C4 log: no `LS_COLORS`, `DBUS_SESSION`, `MESSAGING_TOKEN`,
  `XDG_RUNTIME` lines. Every assertion over the leaf's environment still names keys only
  (iteration 1's rule); the new messages print git's own output, never `env`.

## Commit-readiness

The target has no formatter, no Python linter config and no active git hooks (no
`.pre-commit-config.yaml`, no `core.hooksPath`, only `*.sample` hooks); CI runs the docs
lint, the site render + link audit, the render check and DCO (`publish` adds the
sign-off with `commit -s`). `git diff --check` is clean, `py_compile` is clean, and the
only added line over 99 characters is the docs 09 table row, which is one line by the
table's format (its neighbours are as long).
