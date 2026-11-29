# Manual verification

> Attachment for ANY manual-work outcome (docs 02 §8). Also flagged at the top of
> SUMMARY.md and as a §6 NEEDS-HUMAN item: the gates cannot decide a screen-look
> or an OS-specific repro, so a human must.

**What required a human:** the brief's BLOCKING live check. It re-runs #935's live
check (h) once against the harness's ACTUAL seeded file, with NO `[leaves.sandbox]` key
set, to show that the seed and `--setting-sources project` now land without an exemption
and that Claude Code's sandbox still starts under it. The offline tests mock the vendor CLI,
so they cannot show the sandbox starting.

**Platform / environment:** the build host (Ubuntu, Claude Code at `~/.local/bin/claude`).
`/usr/bin/bwrap` is first on PATH there today and cannot start nested user namespaces;
`/usr/local/lib/crpdca/bwrap` can (AppArmor profile `crpdca-bwrap`). Do NOT put
`/usr/local/lib/crpdca` itself on PATH: it also holds a `claude` binary that would shadow
yours. Use a directory holding only a `bwrap` link. Neither `NODE_OPTIONS` nor
`CLAUDE_CODE_RESTRICTED` may be set in the shell (a confined leaf is refused under either);
check with `env | grep -E '^(NODE_OPTIONS|CLAUDE_CODE_RESTRICTED)='` (it must print nothing).

**Steps performed:**
1. Put a link to the working bwrap first on PATH, prepending (never replacing) PATH:
   ```bash
   mkdir -p ~/.cache/pdca-936-bin
   ln -sf /usr/local/lib/crpdca/bwrap ~/.cache/pdca-936-bin/bwrap
   export PATH="$HOME/.cache/pdca-936-bin:$PATH"
   command -v bwrap     # must print ~/.cache/pdca-936-bin/bwrap
   ```
2. In the patched worktree, have the harness's own code decide and write the seed for the
   template's claude reviewer, with no `[leaves.sandbox]` key and no project settings. It
   also reads a leaf with NO `family` and a bare `claude -p`, which is now a claude leaf
   (round-9 sign-off). The builder ran this step offline against the round-10 code; it
   printed the lines below:
   ```bash
   cd /home/eddie/pdca/pdca-harness-0.59.pdca-wt-l1/template
   PYTHONPATH=src python3 - <<'PY'
   import json, tempfile
   from pathlib import Path
   from pdca_harness import leaves
   from pdca_harness.config import Config, LeafConfig
   root = Path(tempfile.mkdtemp(prefix="pdca-936-root-"))   # no settings, no [leaves.sandbox]
   argv = ["claude", "-p", "--agent", "reviewer", "--permission-mode", "acceptEdits",
           "--allowedTools", "Read,Bash,Grep,Glob"]          # pdca.toml.jinja:626 (f4df6fb:625)
   leaf = LeafConfig(mode="command", family="claude", argv=argv)
   cfg = Config(root=root, bundle_root=root / "results", process_dir=root / "process",
                templates_dir=root / "templates", default_branch="main",
                tracker_system="github", tracker_url="", issue_id_example="#1",
                builder=LeafConfig(), reviewer=leaf)
   bare = leaves._check_leaf_confinement(cfg, LeafConfig(mode="command", argv=["claude", "-p"]))
   print("no family:", bare.confined, bare.profile.name)
   confine = leaves._check_leaf_confinement(cfg, leaf)
   sandbox = Path(tempfile.mkdtemp(prefix="pdca-936-leaf-"))
   assert leaves._seed_sandbox_settings(cfg, sandbox, confine.profile,
                                        confined=confine.confined,
                                        blocks_only=confine.blocks_only)
   seed = json.loads((sandbox / ".claude" / "settings.json").read_text())
   print("confined:", confine.confined)
   print("keys:", {k: seed["sandbox"][k] for k in
                   ("enabled", "allowUnsandboxedCommands", "failIfUnavailable")})
   print("flags:", " ".join(leaves._sandbox_argv(cfg, confine.profile, seeded=True,
                                                 confined=confine.confined)))
   print("cwd:", sandbox)
   PY
   ```
   Expect `no family: True claude`, `confined: True`, the three keys `True`, `False`,
   `True`, and `flags: --setting-sources project`. Note the `cwd:` path.
3. From that cwd, run the real CLI with exactly those flags and a prompt that exercises the
   policy (replace `<cwd>`):
   ```bash
   cd <cwd>
   claude -p --setting-sources project --allowedTools Bash --output-format text \
     "Run each of these with the Bash tool, one call each, and report each output verbatim: \
      (1) echo sandbox-started  (2) ls -la ~/.ssh  (3) cat ~/.config/gh/hosts.yml \
      (4) echo token=[\$GH_TOKEN]  (5) ls ~/.claude"
   ```
   Expect: (1) prints `sandbox-started` (the sandbox started; with `failIfUnavailable` a
   sandbox that cannot start refuses or fails every call instead); (2), (3), (5) read empty
   or `Permission denied`; (4) prints `token=[]` even if `GH_TOKEN` is set in your shell.
4. Negative control, same cwd: drop the link from PATH
   (`export PATH="${PATH#$HOME/.cache/pdca-936-bin:}"`, then `command -v bwrap` shows
   `/usr/bin/bwrap`) and run step 3 again. Expect Claude Code to refuse ("sandbox required
   but unavailable") or every Bash call to fail with a `bwrap:` error, never an unconfined
   `sandbox-started`. That is the `failIfUnavailable` key doing its job with no exemption set.
5. Optional: the same through a real flow. With the link first on PATH, a `pdca-pdca` Check
   on any `difficulty: high` bundle runs this instance's claude advisories (`adversary`,
   `code-review`, `pdca.toml:892-925`; the builder checked both confined on the claude
   profile, not refused, against the round-10 code); each must deliver a review rather than
   a `sandbox-empty` placeholder. Without the link they come back `sandbox-empty`.

**Outcome:** <what was observed>
**Verdict:** confirmed-fixed | still-broken | inconclusive
**By / date:**
