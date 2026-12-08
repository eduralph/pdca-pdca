# Manual verification

> Attachment for ANY manual-work outcome (docs 02 §8). Also flagged at the top of
> SUMMARY.md and as a §6 NEEDS-HUMAN item: the gates cannot decide a screen-look
> or an OS-specific repro, so a human must.

**What required a human:** brief (f), BLOCKING. This is the real fix: does the installed
copy let Claude Code's leaf sandbox start? It needs root, a kernel with AppArmor's
user-namespace restriction on, and bubblewrap. The offline cells stub `sudo`, `chown`,
`install -o/-g`, `apparmor_parser`, the kernel's profile list and `bwrap`'s namespace
result, and they fake ownership with a patched `os.stat`. They cannot show the kernel
granting `userns` to the copy.

**Platform / environment:** Ubuntu 26.04.1 (or any Ubuntu >= 24.04) with
`sysctl kernel.apparmor_restrict_unprivileged_userns` = 1 and `/usr/bin/bwrap`
(bubblewrap). Run from a rendered instance updated to this patch, with a claude
command-mode reviewer plus a `[leaves.sandbox]` exemption, or a claude plan-advisory leaf,
so that `pdca doctor` prints `== leaf sandbox ==`. Run as the regular account the leaves
run as. A logged-in `claude` is needed for step 5.

**Steps performed:**
1. `pdca doctor`. Expect `MISSING nested user namespaces (bwrap)`. Its hint names
   `sudo scripts/install-leaf-sandbox.sh (or make sandbox-install)` and the sysctl.
   Confirm the stock failure:
   `bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user unshare -Ur true` reports
   `write failed /proc/self/uid_map: Operation not permitted`.
2. `scripts/install-leaf-sandbox.sh --print`, without root. Expect seven entries: two
   directories, the copy, the profile (`userns,` and nothing else), the refresh script,
   the apt hook, and the lock file `/run/pdca-harness-leaf-sandbox.lock`, marked "not
   installed". Check that nothing was written.
3. `sudo make sandbox-install`. Expect `installed: … nests a user namespace for <you>`
   and exit 0. Then check the result:
   - `ls -la /usr/local/lib/pdca-harness/sandbox-bin` shows a root-owned 0755 directory
     holding only `bwrap`;
   - `cmp /usr/bin/bwrap /usr/local/lib/pdca-harness/sandbox-bin/bwrap` is silent;
   - `sudo aa-status | grep pdca-harness-bwrap` lists the profile;
   - `ls -l /run/pdca-harness-leaf-sandbox.lock` shows `-rw-------` and `root root`.
4. `pdca doctor`. Expect `OK nested user namespaces (bwrap)`.
5. Run a headless claude leaf whose Bash call is `echo ok` inside its seeded sandbox. Use
   the snippet below, from the instance root. Expect no `apply-seccomp … setgroups` error,
   a Bash `tool_use` running `echo ok`, and a `tool_result` that reads `ok`.
6. Re-run `sudo make sandbox-install`. Expect the same success line. The `stat -c %Y`
   values of the four installed files should be unchanged.
7. Optional, one run at a time on a real host. In a second terminal, hold the lock:
   `sudo flock /run/pdca-harness-leaf-sandbox.lock sleep 20`. Within those 20 seconds,
   run `sudo make sandbox-uninstall` in the first. Expect `another run is changing the
   leaf sandbox; waiting up to 60s`, and nothing removed until the `sleep` ends. Then it
   completes with `removed: …`. Re-run `sudo make sandbox-install` before step 8.
8. Optional, the stale-copy rule on a real host:
   `sudo sh -c 'printf x >> /usr/local/lib/pdca-harness/sandbox-bin/bwrap'`, then
   `pdca doctor`. Expect `MISSING`: the copy no longer matches `/usr/bin/bwrap`, so the
   leaf rule refuses it and doctor probes `/usr/bin/bwrap`. `sudo make sandbox-install`
   puts the copy back, and doctor shows OK again.
9. `sudo make sandbox-uninstall`, then `pdca doctor`. Expect `MISSING` again.
   `sudo aa-status | grep pdca-harness` shows nothing, and `/usr/local/lib/pdca-harness`
   is gone. The lock file stays in `/run` until the next boot, by design.

```bash
PYTHONPATH=src python3 - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory

from pdca_harness import families, leaves
from pdca_harness.config import LeafConfig

def show_tool_event(event):
    for item in event.get("message", {}).get("content", []):
        if isinstance(item, dict) and item.get("type") in {"tool_use", "tool_result"}:
            print(item)

profile = families.resolve("claude")
leaf = LeafConfig(mode="command", family="claude",
                  argv=["claude", "-p", "--max-turns", "3", "--allowedTools", "Bash"])
with TemporaryDirectory() as directory:
    workdir = Path(directory)
    if not leaves._seed_plan_sandbox_settings(workdir, profile):
        raise SystemExit("Could not seed the fail-closed sandbox")
    leaves._invoke(leaf, workdir, "Run exactly echo ok with the Bash tool.",
                   profile=profile, extra_argv=list(profile.settings_scope_argv),
                   stream_json=True, on_event=show_tool_event)
PY
```

**Outcome:** <what was observed at steps 1, 3, 4, 5 and 9>
**Verdict:** confirmed-fixed | still-broken | inconclusive
**By / date:**
