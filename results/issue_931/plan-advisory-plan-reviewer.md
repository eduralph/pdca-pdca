Bash was unavailable in this run (every command failed with `apply-seccomp: … Permission denied`); this review was done with Read, Grep and Glob only.

# Plan advisory — plan-reviewer (refute the brief)

I tried to fault the root cause, the criterion, the scope and the target, and checked them against the target source at `43b112c`. The root cause holds. `leaves.py:644` builds `run_env = {**os.environ, **env} if env else None`, which can only add keys. `run_publish` at `leaves.py:4600-4621` routes the publisher through it with no filtering. The cited lines all resolve: `_publish_prompt` at `:4659-4660`, the wrapper at `template/agents/publisher.md.jinja:65-66`, `Bash(git -C:*)` at `template/.claude/settings.json:33`, the admission tests at `tests/test_leaf_workspace_admission.py:203-211`, and `_run_review_sandboxed` at `:3326`. What remains are the gaps below.

- NEEDS-HUMAN — **The tracker record cannot be checked.** This sandbox has no `notes.json`, no `sources/` and no `dependency-state.json`; the only input is `brief.md`. So several load-bearing claims cannot be verified here:
  - the #853 "Done when" quote ("the leaf's process has no `gh` auth");
  - residual 5 being "accepted (human, 2026-11-11)";
  - "v1–v5 … withdrawn at v5 sign-off";
  - the `Conflicts with: 898, 854, 855` declarations, and whether 932 really `Depends on` this bundle.

  The human should confirm these against #897 and #853 before sign-off. The brief also tells Do to "Start from the scrub hunks of `results/issue_897/iteration-v6/patch.diff`". Confirm that this file exists in the bundle Do receives. If it does not, the Citations section points at a phantom input.

- NEEDS-HUMAN — **The scrub can be skipped on an untested path.** `handoff.session` yields `{}` when it cannot register the state file (`template/src/pdca_harness/handoff.py:508-512`). For a `native_guard` (claude) publisher, `run_publish` then passes `env=merged or None`, which is `None` (`leaves.py:4607`, `:4612`, `:4617`). At `:644` the `if env else None` short-circuit then hands the child the full `os.environ`. If the new `drop_env` path is gated the same way (drop only when `env` is truthy), or the scrub keys are merged in after a step that can come out empty, the publisher spawns unscrubbed exactly when handoff fails.

  None of cells (a)–(h) and none of the Cases covers "handoff registration failed". Add a case or cell: with `handoff.session` yielding `{}`, the dump still meets (a) and (b). Also require that `drop_env` takes effect even when `env` is empty or `None`.

- NEEDS-HUMAN — **Cell (h) contradicts the brief's own test rule.** Cell (h) says the other five leaves "get no `drop_env`". The Test-file line says "Assert on the dump, the filesystem and exit codes, never on a new symbol by name." `drop_env` is a new keyword, and the module's existing `fake_invoke` (`tests/test_leaf_workspace_admission.py:89-91`) captures only `extra_argv`, `env` and `prompt`. So (h) cannot be checked as written without naming the new kwarg. Under C4 (production hunks reverted) a kwarg-based check is also not falsifiable.

  Restate (h) in observable terms. For example: a real command-mode spawn of sign-off, Act or Plan with an env-dumping argv still shows the parent's `GH_TOKEN`, `SSH_AUTH_SOCK` and `PDCA_TARGET`.

- NEEDS-HUMAN — **The new "real spawn" cells cannot go into the existing test class.** The brief appends them to `test_leaf_workspace_admission.py`. That module's `setUp` replaces `leaves._invoke` with a fake for every test (`:86-96`). A cell in that class never reaches the real `_invoke` or the `:644` env build, so it passes trivially or tests nothing. The brief should require a separate `TestCase` that does not patch `_invoke`. Otherwise Do may build cells that are green on `main` and lose the RED the Falsifiability line promises.

- NEEDS-HUMAN — **"Zero skips" depends on unchecked host tools.** The brief requires the module's skip count to stay at zero on the gate host. Cells (d) and (e) need the real `gh` binary and a working fake Secret Service bus. External dependencies list `gh` but give it no "no-check: base toolchain" status the way git gets one. The RED evidence names one host only: "Linux, git 2.53, gh 2.103.3".

  The brief does not say what (d) does on a gate host without `gh`, or where `gh` reads the keyring differently. It could fail, which makes the gate red for an environmental reason, or skip, which breaks the zero-skip rule. The brief should name the gate host's `gh` as a precondition or define the fallback. As written, (d)'s verdict depends on the host as much as on the patch.

- NEEDS-HUMAN — **One side effect of the scrub is not in the residual list.** The brief points `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_SYSTEM` at an empty file, which drops the operator's `safe.directory` (and `core.sshCommand`, `includeIf`, …). The leaf is told to cite the checkout only via `git -C <checkout>` (`leaves.py:4659-4660`, `agents/publisher.md.jinja:65-66`). Where the operator relies on a global `safe.directory` (a checkout owned by another uid, a container mount), every `git -C` read in the leaf fails with "dubious ownership". The Publish leaf then loses its only sanctioned way to cite the target.

  This is a functional regression, like residual 5. It is neither listed nor accepted, and no Case covers it. Either list it next to residual 5 with the documented workaround, or have the scrub carry `safe.directory` forward.

- NEEDS-HUMAN — **A second behaviour change is folded into the fix (scope, minor).** `_PUBLISHER_MIN_GIT` / `_publisher_git_refusal` (cell f) is more than a scrub: on git < 2.32 the publisher session does not start at all. It is coupled to the fix, because `GIT_CONFIG_GLOBAL`/`GIT_CONFIG_SYSTEM` are ignored by older git and the scrub would then fail open, but the brief never states that reason. The human should knowingly accept that `publish` stops with missing texts on old-git hosts, and the brief should say why the refusal belongs to this fix rather than a follow-up.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
