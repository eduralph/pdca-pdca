Bash was unavailable in this run (every command failed with `apply-seccomp: … Permission denied`); this review was done with Read, Grep and Glob only.

# Plan advisory — plan-reviewer — issue 898 / stop-guard-gh-allow-list

I checked the defect against `$PDCA_TARGET` and found it accurate. `BLOCKED` is at `template/.claude/hooks/builder_guard.py:27-31`. The substitution false-block is at `:37-38` and `:72-73`. The unknown-flag fallthrough to JSON returning 0 is at `:91-94`. The shim's `"gh $*"` is at `template/src/pdca_harness/guard.py:35`. The hook is wired at `builder.md.jinja:19` and `publisher.md.jinja:20`. `BuilderGuard` is at `test_driver_slice.py:1128-1154`. The fake `gh` writes `echo "$@"` at `test_guard_shim.py:76` and `:134`. The substring checks are at `:98`, `:160` and `:161`. The re-scope to `gh` only matches the owner comment 6823011115. The findings below are what is still open.

- NEEDS-HUMAN — **The base this plan builds on does not exist yet.** `dependency-state.json` lists `957` as `"state": "PLANNED"`, so nothing has been built. Several parts of the brief describe what #957's code will look like, but nobody can check them yet:
  - "the rule function #957 leaves in `builder_guard.py`" (Citations)
  - the C4 base `$PDCA_VERIFY_BASE` = "the folded integration branch of the wave #957 lands in" (Falsifiability)
  - the specific red cell "`gh pr create --draft … --body "$(cat <<'EOF' …)"` → 2 … bashwalker reports the body as a non-literal word"

  The external dependency also does not match the thread. The brief says the bundle "Needs getwyrd/bashwalker#24 published to PyPI". The thread (comment 6848979331) says "#957 depends on getwyrd/bashwalker#6, #7 and #8" and never mentions #24. Either confirm that #24 is the real gate and add it to #957's record, or hold this brief until #957 reaches Check. Otherwise the Falsifiability section is a forecast, not a measured result.

- NEEDS-HUMAN — **The token-exposure rules are a scope addition the tracker never asked for.** Both the issue body and the owner's re-scope comment allow `auth status` with no conditions. The body says: "`auth status`, `repo view`, …" and lists `gh auth status` under "Still exits 0". The brief adds new rules and cases on top of that:
  - an `auth status` flag allow-list (`-t`, `--show-token`, bundled `-at`, `--json`, `--jq` and `--template` blocked)
  - the `GH_DEBUG` rule (prefix, `export`, `env`)
  - about eight must-block cells for these
  - a new clause in the Invariant: "or print the credential"

  The brief credits these to a "2026-11-14" decision. That session is not in `notes.json`. The brief cites a comment 6878957120 as the #962 annotation, but `notes.json` only holds 6823011115 and 6848979331, so the citation cannot be checked here. The token rules may be right, but they are a second logical fix (credential disclosure) bundled with the STOP-discipline fix. The human should either confirm it belongs in this slice or move it to a follow-up.

- NEEDS-HUMAN — **The `--argv` test cells could hang on the C4 red leg instead of failing.** The brief adds `--argv` rows to `CommandMode`, whose helper is `sp.run([...], capture_output=True)` at `test_guard_shim.py:41-43`. That call passes no `stdin`, so the child inherits the test runner's stdin. On the red leg the hook does not know `--argv`, so it falls through to `json.load(sys.stdin)` (`builder_guard.py:91-92`). The brief's own repro shows the hook needs stdin closed to return: `--argv gh pr ready 5 </dev/null` → 0. The brief requires a closed stdin only for the shim ("the hook gets a closed stdin (no hang)"), not for the table cells. The Test file section should say every `--argv` and `--command` cell runs with `stdin=DEVNULL`, or with an explicit empty `input=`. Then red fails on the verdict instead of timing out on whatever stdin the gate runner provides.

- NEEDS-HUMAN — **The list of docs to update misses passages that still describe the old guard.** After this patch the guard covers far more than ready and merge, but these lines are not in the Scope list:
  - `template/docs/INTEGRATION.md.jinja:70` ("so it can't `gh pr ready`/`merge`") and `:120` ("[built — ready-mark blocked]")
  - `template/README.md.jinja:147`
  - `template/docs/fork-discipline.md.jinja:82`
  - `docs/05-check.md:927-928`
  - `template/pdca.toml.jinja:725` and `:732` ("skip the driver's gh PATH shim … same builder_guard.py rules")
  - `template/PCDA/quality-cycle/05-repository-integration.md:233` ("the `builder_guard.py` ready-mark hook")

  None of these are wrong once the patch lands, because ready and merge stay blocked. But the Scope sentence "Update the text that lists what the guard blocks" will be checked against the enumerated list. Either add these lines or state that they are intentionally left as they are, so a reviewer doesn't raise them as drift.

- NEEDS-HUMAN — **`Fixes #898` would close an issue whose title and body still describe the `git` half.** The title is "…allow-list `gh` and `git push` … with a `git` shim". The owner's comment 6823011115 says "A `git` follow-up will be filed only if that turns out not to be enough". The brief instead says #962 was "filed 2026-11-14" and holds the `git` half. That is a different decision, and nothing in `notes.json` confirms it. Before publishing, confirm that #962 exists and is linked from #898. Otherwise closing #898 silently drops the `git push` requirement that was the issue's headline (`sev:critical`).

I tried to fault the stated defect and the core success criterion (the exit codes, the `STOP discipline` stderr text, empty or non-empty stdout, and the fake `gh` recording the exact argv). I could not fault them. The cases can be checked by a gate, and the code citations hold on the target.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
