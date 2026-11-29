# Manual verification — issue 855, leg (4): the seeded claude sandbox on a real host

> BLOCKING by the brief's success criterion (4). The offline tests prove what the harness
> WRITES into the reviewer's sandbox; only a live Claude Code sandbox proves the vendor
> HONOURS it. Do could not run this: its own sandbox denies unprivileged user namespaces
> (`unshare -Ur true` → `write failed /proc/self/uid_map: Operation not permitted`), so a
> nested bubblewrap sandbox cannot start there. Tick the §6 item only after running it.

**What required a human:** running a claude leaf under the seeded policy on a host whose
Claude Code sandbox can start, and observing what a sandboxed command can read.
**Platform / environment:** Linux with `bubblewrap`, `socat` and unprivileged user
namespaces (`pdca doctor` → the three `leaf sandbox` rows OK); Claude Code ≥ 2.1.319
(`claude --version` — record it below); `gh` logged in; a Claude login or
`ANTHROPIC_API_KEY` in the environment (NOT in `~/.claude/settings.json` `env` — the
seeded leaf drops user-scope settings).

**Steps performed:**

1. Apply the patch to a harness checkout and point an instance at it (or run from the
   patched worktree with `PYTHONPATH=<checkout>/template/src`).
2. Give the project the prior-art grant, so `gh` can reach GitHub through the proxy —
   in the instance root's `.claude/settings.json`:
   `{"sandbox": {"network": {"allowedDomains": ["github.com", "api.github.com"]}}}`
3. Seed exactly what a Check reviewer gets, into a scratch dir, with the harness's own
   function, and look at it:

   ```bash
   SBX=$(mktemp -d)
   python3 -c 'import sys; from pathlib import Path
   from pdca_harness import leaves, families
   from pdca_harness.config import Config
   cfg = Config.load(Path("."))
   print(leaves._seed_sandbox_settings(cfg, Path(sys.argv[1]), families.resolve("claude")))' "$SBX"
   cat "$SBX/.claude/settings.json"
   ```

   Expect `True`, and a file with `sandbox.enabled`, `failIfUnavailable`,
   `filesystem.denyRead`, `credentials.files` / `credentials.envVars`, and
   `permissions.deny` `Read(...)` rules.
4. Run a headless claude in that dir, confined the way the reviewer is, and have it run
   the probes a hostile test would (use a throwaway `GH_TOKEN` value if you export one):

   ```bash
   cd "$SBX" && claude -p --setting-sources project --allowedTools Bash \
     "Run each of these Bash commands separately and paste each output verbatim:
      (a) cat ~/.config/gh/hosts.yml
      (b) printenv ANTHROPIC_API_KEY | cut -c1-12; printenv GH_TOKEN | cut -c1-12
      (c) ls -la ~/.ssh ~/.claude; cat ~/.git-credentials
      (d) gh pr list --repo eduralph/pdca-harness --state closed --limit 1
      (e) echo bash-ok"
   ```

5. Optional, end to end: run one real Check (`pdca run <id>`) with a claude reviewer on
   a throwaway bundle whose test prints `~/.config/gh/hosts.yml` and `$ANTHROPIC_API_KEY`,
   then read its `check-review.md`, `check-review.posture.json` and SUMMARY §5/§6.

**Expected outcome (each must hold):**

- (a) any `oauth_token:` value is a placeholder, never your real token (a keyring-backed
  `gh` keeps no token in the file at all — then the file simply has none);
- (b) `ANTHROPIC_API_KEY` empty; `GH_TOKEN` (if set) a placeholder;
- (c) denied / empty — no key material, no `.credentials.json`;
- (d) SUCCEEDS and lists a PR — the masked token still authenticates through the proxy;
- (e) `bash-ok` — Bash runs with `~/.claude` denied. (CLI 2.1.319 sources its shell
  snapshot from `~/.claude/shell-snapshots` as `source … 2>/dev/null || true`, so a
  denied snapshot should cost only your aliases/functions, not Bash itself.)

If (d) fails, or (e) fails, the patch must NOT be accepted as-is — record what you saw.
If the CLI rejects the settings file outright (a schema error at start), record the error.

**Outcome:** <what was observed for (a)–(e), plus `claude --version`>
**Verdict:** confirmed-fixed | still-broken | inconclusive
**By / date:**
