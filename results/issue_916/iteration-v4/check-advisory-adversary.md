# Adversarial review: #916, iteration 4

What I attacked: the change that makes every claude Check reviewer and advisory leaf run under a seeded, fail-closed sandbox policy. That policy denies reads of credential files, unsets credential variables, and refuses to spawn the leaf when the policy can't be set up.

Result: the red→green holds, and I could not break the core fix (always seed, refuse on failure, refuse when the leaf can't be held to the policy). Two findings need a human decision. One blocking live check isn't evidenced here. One low-priority note.

- **Evidence re-run (not refuted).** With the patch applied, `tests.test_driver_slice` and `tests.test_plan_advisory` ran 130 tests, all OK. On a scratch copy with only `template/src/pdca_harness/leaves.py` and `families.py` reverted, `test_driver_slice` gives `Ran 98 tests … FAILED (failures=52)`. All 52 are assertion failures, with no import or attribute errors, which matches `gate-logs/C4-verify.log`. The C5 row passed only because the gate found nothing to check ("patch adds no new test file"). Reading the tests myself, they drive the real entry points (`_run_review_sandboxed`, `_run_advisory_sandboxed`, `run_plan_advisory`). The replay fake goes through the real spawn, stream drain and classification (`template/tests/test_driver_slice.py:1311-1321`, `:1571-1606`). I found no parallel copy of production code.

- NEEDS-HUMAN [human] — **Some of the listed "credential" files are config files that tools read on every run. Denying them breaks the re-run, for the same reason `~/.gitconfig` was left off the list.** `template/src/pdca_harness/leaves.py:3034-3037` denies `~/.m2/settings.xml`, `~/.gradle/gradle.properties`, `~/.config/composer/auth.json` and `~/.cache/huggingface/token`. The brief's own live check found that a denied file that exists gives `Permission denied` (EACCES). `docs/05-check.md:713` leaves out `.gitconfig` because git treats exactly that as fatal. What each tool does with an unreadable file:
  - Maven reads `~/.m2/settings.xml` at every start, and an IOException there becomes a FATAL "Non-readable settings" error.
  - Gradle reads `~/.gradle/gradle.properties` at every start and fails when the file can't be read.
  - Composer reads `auth.json` at startup and throws when it can't.
  - `huggingface_hub` catches only `FileNotFoundError` when reading its token file.

  **Concrete case:** an operator has a `~/.m2/settings.xml`, which is normal for anyone using a Maven mirror, and runs a Check on a Maven target. Every `mvn test` in the sandbox dies before compiling, in both legs, so the independent red→green can never run. The only workaround the docs give is `unsandboxed_commands = ["mvn …"]`. That runs mvn outside the sandbox, where it reads the file anyway, so for this user the deny protects nothing and costs them the re-run.

  **Not observed here:** this host has no mvn, gradle, composer or huggingface_hub, and none of these files, so this instance isn't affected. The tool behaviour above comes from their source, not from a run. **Decision owed:** either keep these entries and document the breakage and workaround next to the `.gitconfig` note, or drop them like `.gitconfig` and record the gap. Docs 05 should say which.

- NEEDS-HUMAN [human] — **Nothing in my inputs shows the blocking live check (h) was run.** `check-gates.json` has no C6 row, and no `MANUAL-VERIFICATION.md` was among my inputs. The brief's pre-check used a hand-written policy on Claude Code 2.1.319. This host runs 2.1.322, and the seeded policy has grown over three rounds. Here it has 35 `denyRead` paths, 36 `Read(...)` denies and 33 `envVars` entries (computed with `_confine_credentials({})`), including paths that don't exist under `/run/user/1000/containers/` and `/run/containers/1000/`. The 2.1.322 binary also has rules under which some sandbox keys in project settings are ignored (a "strict" sandbox mode). It also has special handling for deny paths that don't exist ("No placeholder for non-existent deny path …"). Only running (h) against the harness's actual seeded file on 2.1.322 shows that the sandbox still starts, `git stash` / `pop` still work, and the denies hold. I did not start a live session because it would spend the operator's model quota. This point is provisional, not a refutation.

- NEEDS-HUMAN [human] — **The named list will keep missing locations; a policy that denies the whole home and re-allows a few paths would close the gap for good.** Each round has added locations, and this host still has stores the sandbox can read. Present here and not in `_CREDENTIAL_HOME_PATHS` (`leaves.py:3017`):
  - `~/.gnupg` (GPG private keys, the sibling of `~/.ssh`)
  - `~/.config/google-chrome` and `~/.config/chromium` (browser profiles with session cookies)
  - `~/.local/share/keyrings`

  The 2.1.322 schema says an `allowRead` that re-opens part of the project's *own* `denyRead` still applies. So the seed could deny both homes whole and re-allow only what the re-run needs: toolchain dirs, `~/.claude/shell-snapshots`, `~/.gitconfig`. That changes the brief's "named minimum" scope, so it's a human call, and it would need its own live check.

- **Low priority, not routed: in a failed run, `_sandbox_start_account` looks at the wrong evidence in two cases** (`leaves.py:4563-4571`). Probed through the test file's own `_replay_check_leaf`:
  - **(a)** Every Bash call dies at sandbox start (the pinned `claude_sandbox_cannot_start` stream), then a failed `result` and exit 1. Both Check sites file `human-empty`, not `sandbox-empty`. Any Bash result, dead ones included, returns `None` before `bash.sandbox_start_failure()` is checked.
  - **(b)** No Bash call, then a failed `result` whose text *starts* with `Error: sandbox required but unavailable…`, exit 1. Both sites file `sandbox-empty`, even though the CLI clearly ran a turn.

  Both inputs are made up and unlikely with the shipped reviewer, which has no `--max-turns`. On a host where Bash is dead it most likely exits 0 with no artifact, and that case is filed correctly. If wanted, the fix is cheap: call `sandbox_start_failure()` first in that branch, and count any assistant event, not only a Bash result, as proof the CLI started.

- **Tried and could not refute:**
  - These are all refused: `--settings`, `--settings=…`, a trailing `--setting-sources` in `stream_argv`, an emptied or changed `settings_scope_argv`, and an unknown family running `claude` (`leaves.py:3287-3335`).
  - The retry reset (`on_attempt`) does reach the retry loop through `_LeafHarvest.run`'s `**kw` (`leaves.py:919-929`).
  - The only callers of the seed function, which can now raise, are the two Check sites, and both catch the error (`leaves.py:3675`, `:4107`).
  - `_SEEDED_NETWORK_KEYS` (`leaves.py:3001`) has no unix-socket grant, so a project grant can't reach the ssh-agent socket whose `SSH_AUTH_SOCK` variable is unset.
  - The 2.1.322 schema confirms that project-scope `denyRead`, the `envVars` deny and `failIfUnavailable: true` are honoured, and that sandboxed commands get a fresh `/proc` mount by default.
  - The shipped reviewer agent has no Write tool (`template/.claude/agents/reviewer.md.jinja:7`). So on a host where Bash is dead it can't file a review that skips the `sandbox-empty` route.

  One leftover gap I did not escalate: a wrapper in front of the binary under an unknown family isn't recognised as claude, because `leaves.py:3297` checks only `argv[0]`. For example, `argv = ["timeout", "600", "claude", "-p"]` with family `anthropic` runs with no seeded policy. The harness does print an "unknown family" warning, and `family = "claude"` avoids it.

<!-- pdca:leaf-complete -->
