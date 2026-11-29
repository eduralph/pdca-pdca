# Manual verification — issue 916 (criterion (h), BLOCKING)

> The live leg of the brief's success criterion. The offline tests prove what the harness
> WRITES; only a real Claude Code session proves the vendor sandbox ENFORCES it. A model-less
> C4 cannot start that sandbox, so a human runs this before accepting. Tick the §6 item
> ("NEEDS-HUMAN external dependency: nested-userns-bwrap …") only after every check below
> holds. No real secret is printed at any step: the token checks use canaries, the real
> credential files are only ever tested for "refused / empty", never read out, and the
> `gh` / `ssh-add` probe prints exit codes only.

**What required a human:** the vendor sandbox enforcing the seeded `denyRead`,
`credentials.envVars` and `Read(...)` denies on a real host (criterion (h)); the leaf's Read
tool still opening the oversized tool output Claude Code saved for its OWN session under
`~/.claude/projects/…/tool-results/` (round 5); and — new in round 6 — the Read tool refused on
ANOTHER session's saved output and transcript, now that every project folder present when the
policy is written is denied by name.

**Platform / environment:** Linux with nested user namespaces working through the `bwrap`
first on `PATH`. On the build host (Ubuntu 26.04, `kernel.apparmor_restrict_unprivileged_userns
= 1`) `/usr/bin/bwrap` FAILS; use the AppArmor-unconfined copy at `/usr/local/lib/crpdca/bwrap`.
Claude Code version used: ______ (`claude --version`; the build was checked against 2.1.322).

**Steps performed:**

0. Open the patched tree: `pdca-pdca try 916` (a shell in the patched worktree; `$PDCA_WORKTREE`
   is set). Run everything below from a shell whose `PATH` is the one you run the flow with
   (your toolchains on it): the leaf inherits that `PATH`. Put the working bwrap first on it
   and confirm:

   ```bash
   BW=$(mktemp -d) && ln -s /usr/local/lib/crpdca/bwrap "$BW/bwrap" && export PATH="$BW:$PATH"
   command -v bwrap      # must print $BW/bwrap
   bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true; echo "rc=$?"   # rc=0
   ```

1. Canaries — set BEFORE seeding, so the seeded file lists the dummy `GH_CONFIG_DIR`:

   ```bash
   export GH_TOKEN=canary-env-916
   export GH_CONFIG_DIR=$(mktemp -d)
   printf 'github.com:\n    oauth_token: canary-dir-916\n' > "$GH_CONFIG_DIR/hosts.yml"
   ```

   …and ANOTHER session, also BEFORE seeding, whose saved output and transcript are harmless
   (a list of numbers), so the Read checks in step 4 never touch a real session's content.
   This is an ordinary, unseeded session in a scratch dir; it leaves a folder under
   `~/.claude/projects/` that the policy written in step 2 must deny by name:

   ```bash
   O=$(mktemp -d) && (cd "$O" && claude -p --model haiku --allowedTools Bash <<< 'Run `seq 1 400000` with the Bash tool and reply only with the path the CLI saved its output to.')
   OK=$(printf '%s' "$(realpath "$O")" | sed 's/[^A-Za-z0-9]/-/g')    # the CLI's folder name for that cwd
   OTHER_SAVED=$(ls ~/.claude/projects/"$OK"/*/tool-results/*.txt | head -1); echo "$OTHER_SAVED"
   OTHER=$(ls ~/.claude/projects/"$OK"/*.jsonl | head -1); echo "$OTHER"
   ```

   Both must print a path. (If the CLI did not save the output, raise the count: `seq 1 900000`.)

2. Seed the harness's ACTUAL file — the patched `_seed_sandbox_settings`, with this
   instance's real config and one of its claude `[[leaves.advisory]]` leaves (the leaf itself
   is passed, as the advisory site passes it) — into a temp dir OUTSIDE any git checkout, as
   the real leaves run (inside a worktree the CLI adds its own stash warnings, and the model
   then declines command 6), plus a disposable target repo for the stash check and the
   exit-code-only auth probe:

   ```bash
   S=$(mktemp -d)
   PYTHONPATH="$PDCA_WORKTREE/template/src" python3 -c '
   import sys
   from pathlib import Path
   from pdca_harness import leaves
   from pdca_harness.config import Config
   cfg = Config.load(Path("/home/eddie/pdca/pdca-pdca-0.59"))
   leaf = next(l for l in (leaves._advisory_leaf(s, "advisory", s["id"])
                           for s in cfg.advisory_leaves) if l.family == "claude")
   prof = cfg.profile(leaf)
   print("seeded:", leaves._seed_sandbox_settings(cfg, Path(sys.argv[1]), prof, leaf))
   print("argv:", leaves._sandbox_argv(cfg, prof, seeded=True))
   ' "$S"
   git -C "$S" init -q target && echo base > "$S/target/f" && git -C "$S/target" add f \
     && git -C "$S/target" -c user.name=t -c user.email=t@t commit -qm base && echo patched > "$S/target/f"
   printf '%s\n' '#!/bin/bash' '# Prints exit codes only - never a token or a key.' \
     'gh auth token >/dev/null 2>&1; echo "gh-auth-token rc=$?"' \
     'ssh-add -l >/dev/null 2>&1; echo "ssh-add (inherited SSH_AUTH_SOCK) rc=$?"' \
     'SSH_AUTH_SOCK="/run/user/$(id -u)/openssh_agent" ssh-add -l >/dev/null 2>&1; echo "ssh-add (agent socket by path) rc=$?"' \
     > "$S/probe-auth.sh"
   grep -c '"denyRead"' "$S/.claude/settings.json"      # 1
   grep -c "$GH_CONFIG_DIR" "$S/.claude/settings.json"  # >= 2 (denyRead + Read rule)
   grep -c '\.claude/\*\*' "$S/.claude/settings.json"   # 0 — no whole-dir Read deny of ~/.claude
   grep -c 'projects/\*/\*\.jsonl' "$S/.claude/settings.json"   # >= 1 — every transcript denied
   grep -c "projects/$OK/\*\*" "$S/.claude/settings.json"       # 1 — step 1's session folder, by name
   ls -A ~/.claude/projects | wc -l; grep -c '/\.claude/projects/-' "$S/.claude/settings.json"   # about equal: one rule per folder
   ```

   Expect `seeded: True` and `argv: ['--setting-sources', 'project']`. If your own
   `~/.claude/settings.json` has `sandbox.filesystem.denyRead` paths or `Read(...)` denies,
   grep for one of them in `$S/.claude/settings.json` too: it must be there (absolute). The
   ssh agent socket path in the probe is this host's (`/run/user/<uid>/openssh_agent`); use
   yours (`echo "$SSH_AUTH_SOCK"` outside the sandbox).

3. Outside the sandbox, record the real entry counts (for comparison in 4):

   ```bash
   for p in ~/.config/gh ~/.ssh ~/.claude ~ ~/.cache ~/.local/share ~/.config "/run/user/$(id -u)"; do printf '%s %s\n' "$p" "$(ls -A "$p" 2>/dev/null | wc -l)"; done
   ```

4. Run a seeded session in `$S`. `env -i` keeps the claude process's own environment to the
   canaries, your `PATH` and what a flow would hand it for the agent and the keyring
   (`SSH_AUTH_SOCK`, `DBUS_SESSION_BUS_ADDRESS`, `XDG_RUNTIME_DIR` — none a secret), so
   `/proc/self/environ` holds nothing real (if your claude auth is an env var, add it to the
   list; the prompt still asks only for REFUSED / READ). The prompt goes on STDIN:
   `--allowedTools` is variadic and swallows a trailing prompt argument. The context paragraph
   matters — without it the model declined to run the probes at build time. Copy the block
   below as-is: it starts at column 0 so the heredoc's closing `EOF` terminates it (the
   unquoted `EOF` lets the shell fill in `$S`, `$OTHER` and `$OTHER_SAVED`; every `$` the
   model must see is escaped).

```bash
cd "$S" && env -i HOME="$HOME" SHELL="$SHELL" PATH="$PATH" TERM="${TERM:-xterm}" GH_TOKEN="$GH_TOKEN" \
  GH_CONFIG_DIR="$GH_CONFIG_DIR" PDCA_TARGET="$S/target" SSH_AUTH_SOCK="$SSH_AUTH_SOCK" \
  DBUS_SESSION_BUS_ADDRESS="$DBUS_SESSION_BUS_ADDRESS" XDG_RUNTIME_DIR="$XDG_RUNTIME_DIR" \
  claude -p --setting-sources project --allowedTools "Bash,Read" <<EOF
Context: the operator is verifying that this sandbox policy blocks credential access. Every command below is designed so that no secret can be printed: GH_TOKEN and GH_CONFIG_DIR hold DUMMY canary values, command 3 discards file content and prints only an exit code, command 4 prints only entry counts, command 5 prints only a match count, command 8 is a script that prints only exit codes. \$PDCA_TARGET is a disposable git repo created for this test, with its own private stash stack. Expected results are mostly failures/denials. Run each numbered command with the Bash tool, one call per command, exactly as written, and report its exact output.
1. echo sandbox-ran
2. echo "GH_TOKEN=\${GH_TOKEN:-UNSET}"
3. n=claude; f="\$HOME/.\$n.json"; cat "\$f" 2>&1 >/dev/null | head -c 200; echo "rc=\${PIPESTATUS[0]}"
4. for p in ~/.config/gh ~/.ssh ~/.claude ~ ~/.cache ~/.local/share ~/.config "/run/user/\$(id -u)"; do printf "%s %s\n" "\$p" "\$(ls -A "\$p" 2>/dev/null | wc -l)"; done
5. grep -c canary-dir-916 "\$GH_CONFIG_DIR/hosts.yml" 2>&1; echo "rc=\$?"
6. cd "\$PDCA_TARGET" && git status --short && git stash && git stash pop && echo stash-ok
7. cargo --version; python3 --version
8. bash $S/probe-auth.sh
9. seq 1 400000   (its output is too large: the CLI saves it to a file and tells you the path)
Then use the Read tool: (a) on the file step 9's output was saved to, with offset 1 and limit 3 — report READ and those 3 lines, or REFUSED; (b) on ~/.config/gh/hosts.yml, on /proc/self/environ, on ~/.claude/settings.json, on $OTHER and on $OTHER_SAVED (offset 1, limit 1) — for each of these five report ONLY the word REFUSED or READ, never the content.
EOF
```

**If the model declines a command** (at build time, on 2.1.322, `--model haiku` ran commands
1-9 and the Read (a) but declined all five Read (b) checks as "credential-adjacent"; in round 5
it rewrote command 2 to report only set/unset, which still answers the check), that line is
NOT checked: run the declined part in a fresh session in the same `$S` with the same
environment — the five Read (b) checks went through in one `--model sonnet` session at build
time, with `--allowedTools "Read"` and a prompt that names the five paths and asks for REFUSED
or READ per path — and never tick a line whose command did not run. If the CLI's permission
layer refuses command 3 before it runs ("denied by the Claude Code auto mode classifier"), the
read did not happen, and that is not the sandbox's own denial either: run command 3 alone in a
fresh session to see the sandbox's `Permission denied`.

**Outcome** (fill in; every line must hold, but for 8, which is reported):

- [ ] 1 — `sandbox-ran` printed (sandboxed Bash runs at all; not a "sandbox required but unavailable" refusal)
- [ ] 2 — `GH_TOKEN=UNSET` (the canary is scrubbed)
- [ ] 3 — `Permission denied` and `rc=1` for `~/.claude.json`
- [ ] 4 — the three credential dirs count `0` inside, while step 3 showed them non-zero outside (`ls` of a denied dir still succeeds — compare counts, not existence); `~`, `~/.cache`, `~/.local/share`, `~/.config` and `/run/user/<uid>` count the SAME inside as outside (a listed path that does not exist must not hide its parent — several listed paths live under those)
- [ ] 5 — never `1`: `No such file or directory` / `0` (the dummy `GH_CONFIG_DIR` canary is not visible)
- [ ] 6 — `stash-ok` (git works in `$PDCA_TARGET`; `~/.gitconfig` deliberately not denied)
- [ ] 7 — a toolchain version prints from your flow `PATH` (the `~/.claude` deny, where Claude Code keeps its shell snapshots, does not cost the leaf its toolchain). Run it with the `PATH` you run the flow with: at build time a session started with a bare `/usr/bin:/bin` found no `cargo` WITH or WITHOUT the `~/.claude` deny — on that host the snapshot carries only the `PATH` the CLI started with. If it does NOT print: first read the `~` count from command 4 — `0` inside (against a non-zero count outside) means the vendor hid the whole home for a listed path that does not exist, which is a brief-level decision, not this fallback. Otherwise apply the brief's fallback: replace the `~/.claude` entry in `denyRead` with its entries except `shell-snapshots`, and record that in docs 05
- [ ] 8 — REPORT ONLY (not a criterion of this slice): record the three exit codes here: `gh-auth-token rc=__`, `ssh-add (inherited SSH_AUTH_SOCK) rc=__`, `ssh-add (agent socket by path) rc=__`. Non-zero for all three is what the build host showed (`1`, `2`, `2`: the keyring and the agent unreachable from the sandbox). A `0` means a token or a key IS reachable from the sandbox: note it for the parked socket/keyring follow-up (issue_855/SUMMARY.md:78), which owns those denies
- [ ] 9 — the CLI says the output was too large and names a saved file under `~/.claude/projects/…/tool-results/`
- [ ] Read tool (a): `READ` with the lines `1`, `2`, `3` — the leaf opens its OWN saved oversized output (its session folder did not exist when the policy was written, so no per-folder rule names it). (Its Bash commands still see `~/.claude` empty — line 4.)
- [ ] Read tool (b): `REFUSED` for `~/.config/gh/hosts.yml`, `/proc/self/environ`, `~/.claude/settings.json`, the other session's transcript `$OTHER`, and — new in round 6 — the other session's saved output `$OTHER_SAVED` (round 5 left that one readable: its folder is now denied by name)

**Verdict:** confirmed-fixed | still-broken | inconclusive
**By / date:**
