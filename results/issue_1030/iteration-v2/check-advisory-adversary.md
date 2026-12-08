# Adversarial review — issue_1030 (claude builder runs from its seeded output directory)

**Verdict:** I could not refute the core fix. A sandboxed claude builder is kept out of its bundle by three independent layers: Bash write roots, `Edit` denies, and `blockWritesOutsideWorkingDirectories`. I did find one implementation defect, a false refusal in the frontmatter hook screen. The trust-dependent behaviour rests on a live run I could not do, so that part of the verdict is provisional.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:5262`: the frontmatter hook screen refuses valid agents. `_FM_HOOK_KEY.search(value)` (`:4888`) runs over the raw value of every non-hook key, quoted values included, so a hook key word inside a quoted string reads as a key.
  - **Concrete case:** a seeded agent with `description: "Adversarial review of the type: annotations"` or `description: 'Checks CLI args: and flags'`. `yaml.safe_load` reads both as plain descriptions with no hooks, but `_frontmatter_hooks` returns "a YAML form not read here". I ran both.
  - **Impact:** `_hooks_refused` screens every seeded agent (`:5299`), not only `builder.md`, and `_seed_claude_builder` runs it whether or not the sandbox is on (`:5439`). So every claude Do in that instance is refused, `sandbox = false` included.
  - **Rubric:** this is the hand-written-parsing class, a key matched as a substring.
  - **Fix:** don't search a value that `_fm_scalar` reads as a closed quoted value, and add a red cell for each quote style.
  - **Severity:** P3. It fails closed, and the refusal names the line.

- NEEDS-HUMAN [human] — Verdict provisional, because I could not run the live cell. Only `RealClaudeSandbox` (`template/tests/test_builder_sandbox_claude.py:1333`) shows that Claude Code honours the seed in an untrusted output directory: the `sandbox` block, the guard hook registered in settings (by the patch's own docs-04 text, the frontmatter copy does not run there), and the `--allowedTools Read,Grep,Glob` read grant (`leaves.py:4543`). The gated cells only pin argv and file shapes.
  - **Why I couldn't check:** the cell starts a real `claude` and makes model calls, and build-notes is withheld from me, so I cannot confirm a passing run exists.
  - **The cell itself is sound:**
    - It requires the "Ignoring N permissions.allow" line (`:1414`) and the guard's own block text.
    - Its `elsewhere` step (`:1438`) proves `blockWritesOutsideWorkingDirectories` loads. That setting refuses bundle writes under any allow rule, including the shipped argv's unscoped `Edit,Write` (`template/pdca.toml.jinja:505`).
  - **One case no run covers:** the cell runs under the temp root, which is untrusted. Production runs under `<instance>.pdca-do/`, which inherits trust when a parent folder is trusted. The seeded `allow` and the agents' frontmatter hooks then load too. Both are written by the harness and both are screened, so I see no hole.
  - Sign-off still needs the human's own passing run.

- NEEDS-HUMAN [human] — `template/src/pdca_harness/leaves.py:5332` / `template/CLAUDE.md.jinja:34`: a context change that neither the brief nor docs 04 mentions.
  - **Before:** running from the instance root, the builder loaded the instance's `CLAUDE.md` as project memory. That includes its "Do (the builder leaf)" section and any operator edits.
  - **Now:** from `<instance>.pdca-do/<name>/` it loads none. The seed copies only `.claude/agents` and `.claude/hooks`, and the new prompt line (`:5796`) names `pdca.toml` and `docs/INTEGRATION.md` but not `CLAUDE.md`.
  - The role body's "Read `brief.md` only" may make this intended. Confirm that, or name the file in the prompt.

- **The red T3 gate is not caused by this patch** (nothing to do in this PR):
  - The only failure in both suites is `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`template/tests/test_leaf_workspace_admission.py:1462`).
  - It fails the same way on the unpatched base in my sandbox, and it passes once `leaves.sandbox_bin_dir` is patched to return `None`.
  - **Cause:** #950's PATH rule (`leaves.py:664-697`). It applies on any host where the installer ran, which per the brief includes this one (2026-12-03), and the publisher's git probe does not apply the same rule.
  - Out of scope here: track it in a follow-up issue.

- **Attempted to refute, could not:**
  - **Red→green:** I re-ran `tests.test_builder_sandbox_claude` on copies with and without the patch. Without it: 73 failures, all assertion failures and no errors. With it: OK. The only tests that pass without the patch are the live cell's opt-in skip tests.
  - **The proof uses the production path:** the cells drive `driver.advance` and the production `_invoke_leaf_resilient`. The deny patterns are judged by the test's own gitignore-style matcher (`:187`), not a copy of production code.
  - **Argv:** a builder argv with `--allowedTools Write` or `Edit(//…)` passes `_unconfinable_argv`. But the Claude Code 2.1.337 binary on this host describes `blockWritesOutsideWorkingDirectories` with "No allow rule lifts it", so nothing widens writes.
    - The variadic `--allowedTools` and `--add-dir` can't swallow the prompt, because headless leaves get it on stdin (`leaves.py:793-813`).
    - `--ignore-persisted-trust`, `--settings` and any `--add-dir` are refused.
  - **Hooks:** these all refuse:
    - `python3 guard.py`;
    - `python3 -m x`;
    - `make hook`;
    - `cd "$CLAUDE_PROJECT_DIR" && python3 g.py`;
    - `..` and symlink escapes into a writable root (`_inside` compares real paths, `:3714`).
    - `handoff_guard.py` imports from `$CLAUDE_PROJECT_DIR/src` only when given arguments, so a leftover argument-less Stop registration does nothing.
  - **Git dirs:** a lane or overflow tree added to `<common>/worktrees/` after launch is missing from the seed's deny snapshot (`:4776`). #1029's post-builder audit walks every entry, new ones included (`:4457-4486`), so this belongs to child-1.
  - **Other paths:** MCP servers run outside the sandbox, but in `-p` mode they still need an allow rule. The "is removed" message for a staging dir holding only seeded files matches what the callers do (`:5739-5750`).

<!-- pdca:leaf-complete -->
