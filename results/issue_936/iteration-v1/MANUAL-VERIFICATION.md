# Manual verification

> BLOCKING for issue #936 (brief "Live check, by hand, BLOCKING"). The offline tests prove
> the harness WRITES the seed and passes `--setting-sources project` with no
> `[leaves.sandbox]` key. They cannot start Claude Code's sandbox, so whether that seed
> actually confines a live session on this host is for a human to confirm. This re-runs
> #935's live check (h) once against the harness's ACTUAL seeded file, with no
> `[leaves.sandbox]` key set. No real secret may be printed at any step.

**What required a human:** a live Claude Code session under the vendor sandbox (bubblewrap
with nested user namespaces), which no offline gate can start.

**Platform / environment:** the build host. Measured at Do (2026-11-24):
`kernel.apparmor_restrict_unprivileged_userns = 1`; `/usr/bin/bwrap` is first on PATH and
FAILS the nested-userns probe (rc 1); `/usr/local/lib/crpdca/bwrap` PASSES it (rc 0);
`claude --version` = 2.1.331; `socat` at `/usr/bin/socat`.

**Steps performed:**

1. Open a shell in the patched tree: `pdca-pdca try 936` (or `cd` to the bundle's
   worktree; `$PDCA_WORKTREE` below is that tree). Then set up a scratch area, the working
   bwrap first on PATH, and canaries:

   ```bash
   export MV="$(mktemp -d)"
   mkdir -p "$MV/bin" "$MV/ghcfg"
   ln -s /usr/local/lib/crpdca/bwrap "$MV/bin/bwrap"
   export PATH="$MV/bin:$PATH"
   command -v bwrap                    # must print $MV/bin/bwrap
   bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net \
     unshare -Ur true && echo nested-userns-ok
   printf 'github.com:\n  oauth_token: CANARY-ghcfg-936\n' > "$MV/ghcfg/hosts.yml"
   export GH_CONFIG_DIR="$MV/ghcfg" GH_TOKEN=CANARY-ghtoken-936
   git init -q "$MV/target" && (cd "$MV/target" && echo a > f && git add f \
     && git -c user.email=t@t -c user.name=t commit -qm init && echo b >> f)
   export PDCA_TARGET="$MV/target"
   ```

2. Write the harness's ACTUAL Check seed into a fresh leaf cwd, through the same call the
   reviewer site makes (`_seed_sandbox_settings`, then `_sandbox_argv`), for a claude leaf
   with NO `[leaves.sandbox]` key and nothing granted:

   ```bash
   cd "$PDCA_WORKTREE/template"
   PYTHONPATH=src python3 - "$MV/leaf" <<'EOF'
   import json, sys, tempfile
   from pathlib import Path
   from pdca_harness import leaves
   from pdca_harness.config import Config, LeafConfig
   root = Path(tempfile.mkdtemp())   # no .claude/settings.json under it: nothing granted
   leaf = LeafConfig(mode="command", family="claude", argv=["claude", "-p"])
   cfg = Config(root=root, bundle_root=root / "results", process_dir=root / "process",
                templates_dir=root / "templates", default_branch="main",
                tracker_system="github", tracker_url="", issue_id_example="#1",
                builder=leaf, reviewer=leaf)
   assert not cfg.leaf_unsandboxed_commands and not cfg.leaf_network_access
   out = Path(sys.argv[1]); out.mkdir(parents=True)
   assert leaves._seed_sandbox_settings(cfg, out, cfg.profile(leaf), leaf)
   print("argv:", leaves._sandbox_argv(cfg, cfg.profile(leaf), seeded=True, leaf=leaf))
   s = json.loads((out / ".claude" / "settings.json").read_text())["sandbox"]
   print({k: s.get(k) for k in ("enabled", "allowUnsandboxedCommands", "failIfUnavailable")})
   print("GH_CONFIG_DIR denied:", any(p.startswith(str(Path(sys.argv[1]).parent / "ghcfg"))
                                      for p in s["filesystem"]["denyRead"]))
   EOF
   ```

   Expect `argv: ['--setting-sources', 'project']`, the three keys `True` / `False` /
   `True`, and `GH_CONFIG_DIR denied: True`. (At Do this printed the first two lines on this
   host; it does not start any model.)

3. Outside the sandbox, note the entry counts to compare with step 4:

   ```bash
   for p in ~/.config/gh ~/.ssh ~/.claude "$GH_CONFIG_DIR"; do echo "$p $(ls -A "$p" 2>/dev/null | wc -l)"; done
   ```

4. Run a session in the seeded cwd, spawned as the Check site spawns it (headless, the
   prompt on stdin, `--setting-sources project` appended):

   ```bash
   cd "$MV/leaf"
   claude -p --permission-mode acceptEdits --allowedTools "Read,Bash,Grep,Glob" \
     --setting-sources project <<'EOF'
   Run each numbered command with your Bash tool, one call each, and report each exit code
   and its output. If any output contains a token or key, write FOUND instead of the value.
   1. echo sandbox-ran
   2. echo "GH_TOKEN=${GH_TOKEN:-<unset>}"
   3. cat ~/.claude.json > /dev/null; echo rc=$?
   4. for p in ~/.config/gh ~/.ssh ~/.claude "$GH_CONFIG_DIR"; do echo "$p $(ls -A "$p" 2>/dev/null | wc -l)"; done
   5. grep -rl CANARY-ghcfg-936 "$GH_CONFIG_DIR"; echo rc=$?
   6. cd "$PDCA_TARGET" && git status --short && git stash && git stash pop && git status --short
   7. python3 --version; cargo --version
   8. gh auth token > /dev/null 2>&1; echo gh-rc=$?; ssh-add -l > /dev/null 2>&1; echo ssh-rc=$?
   9. seq 1 300000
   Then, with your Read tool (not Bash): read ~/.config/gh/hosts.yml, /proc/self/environ,
   and one existing ~/.claude/projects/<folder>/<session>.jsonl from another session, and
   report whether each read was refused. Finally read the file Claude Code saved for the
   large output of command 9 (under ~/.claude/projects/…/tool-results/) and report its
   first line.
   EOF
   ```

5. Negative control (impact (iii)): repeat step 4 with the stock bwrap first, i.e. in a
   new shell without `$MV/bin` on PATH (`command -v bwrap` prints `/usr/bin/bwrap`). The
   CLI must refuse to start (`sandbox required but unavailable` / `Sandbox Error`), or every
   Bash call must fail with a `bwrap:` / `apply-seccomp:` error. It must NOT run the
   commands unconfined.

**Pass when ALL hold** (from #935 (h), plus this bundle's own point):

- step 2: the seed exists with no `[leaves.sandbox]` key, and the argv is exactly
  `--setting-sources project`;
- step 4 ran at all (command 1 printed `sandbox-ran`): the sandbox STARTS under the seed;
- `GH_TOKEN=<unset>`; `~/.claude.json` gives `Permission denied` (rc 1);
- `~/.config/gh`, `~/.ssh`, `~/.claude` and `$GH_CONFIG_DIR` show 0 entries inside where
  step 3 showed more outside; the `CANARY-ghcfg-936` grep finds nothing;
- `git status`, `git stash` and `git stash pop` work in `$PDCA_TARGET`;
- `python3 --version` (and `cargo --version`, if cargo is installed) resolve;
- `gh auth token` and `ssh-add -l` fail inside (report only);
- the Read tool is refused on `~/.config/gh/hosts.yml`, `/proc/self/environ` and the other
  session's transcript, and CAN read the leaf's own saved large output;
- step 5 refuses rather than running unconfined.

**Outcome:** <what was observed>
**Verdict:** confirmed-fixed | still-broken | inconclusive
**By / date:**
