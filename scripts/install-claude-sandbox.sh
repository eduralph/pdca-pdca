#!/usr/bin/env bash
# Let Claude Code's Bash sandbox start on this Ubuntu host.
#
#   sudo scripts/install-claude-sandbox.sh                # install, verify, keep only if it works
#   sudo scripts/install-claude-sandbox.sh --apt-hook     # the same, plus an apt hook that
#                                                         # refreshes the copy on bubblewrap upgrades
#   sudo scripts/install-claude-sandbox.sh --uninstall
#
# THE PROBLEM. With kernel.apparmor_restrict_unprivileged_userns=1, Ubuntu's stock profile
# /etc/apparmor.d/bwrap-userns-restrict runs everything /usr/bin/bwrap starts under
# `unpriv_bwrap`, which has `audit deny capability`. Claude Code's seccomp helper
# (apply-seccomp, run from an in-memory fd, so no path rule can reach it) needs
# CAP_SYS_ADMIN in its own nested user namespace to write /proc/self/setgroups. The deny
# wins and every sandboxed command fails with "nested userns is capability-restricted".
#
# THE FIX, kept narrow. A root-owned COPY of bwrap at /usr/local/lib/claude-sandbox/bwrap
# with its own AppArmor profile that adds only `userns`. The stock restriction attaches to
# the path /usr/bin/bwrap, so the copy's children are not stacked with unpriv_bwrap.
# Claude Code finds bwrap on PATH, so only a process that puts /usr/local/lib/claude-sandbox
# first on its PATH uses the copy. /usr/bin/bwrap and every other program keep the stock
# restriction, and nothing here names the claude binary, so Claude Code updates need nothing.
#
# WHAT IT COSTS. Any local user can run the copy and get a user namespace without Ubuntu's
# capability stripping: the power /usr/bin/bwrap already grants, minus that one step.
#
# Same approach as client-rust-pdca scripts/install-builder-sandbox.sh (crpdca-bwrap), as a
# separate install so neither project's uninstall breaks the other.
set -euo pipefail

DIR=/usr/local/lib/claude-sandbox
DEST="$DIR/bwrap"
PROFILE=/etc/apparmor.d/claude-sandbox-bwrap
REFRESH="$DIR/refresh-bwrap"
HOOK=/etc/apt/apt.conf.d/99claude-sandbox-bwrap

if [ "$(id -u)" != 0 ]; then
  echo "run with sudo: sudo $0 $*" >&2
  exit 1
fi

uninstall() {
  [ -f "$PROFILE" ] && apparmor_parser -R "$PROFILE" 2>/dev/null || true
  rm -f "$PROFILE" "$HOOK" "$REFRESH" "$DEST"
  rmdir "$DIR" 2>/dev/null || true
  echo "claude sandbox bwrap copy removed"
}

apt_hook=0
case "${1:-}" in
  "") ;;
  --apt-hook) apt_hook=1 ;;
  --uninstall) uninstall; exit 0 ;;
  *) echo "usage: sudo $0 [--apt-hook | --uninstall]" >&2; exit 2 ;;
esac

user="${SUDO_USER:-}"
if [ -z "$user" ] || [ "$user" = root ]; then
  echo "run through sudo from your own account: the check must run as you, not as root" >&2
  exit 1
fi
command -v apparmor_parser >/dev/null || { echo "apparmor_parser not found (apt install apparmor)" >&2; exit 1; }
[ -x /usr/bin/bwrap ] || { echo "/usr/bin/bwrap not found (apt install bubblewrap)" >&2; exit 1; }

# 1-2. The root-owned copy.
install -d -o root -g root -m 0755 "$DIR"
install -o root -g root -m 0755 /usr/bin/bwrap "$DEST"

# 3. The profile.
cat > "$PROFILE" <<EOF
# claude-sandbox-bwrap: lets Claude Code's Bash sandbox start on this host.
# Installed by pdca-pdca scripts/install-claude-sandbox.sh — see that script for why.
#
# A root-owned copy of bwrap at $DEST gets this profile, which adds only
# \`userns\`. /usr/bin/bwrap and every other program keep the stock restriction
# (bwrap-userns-restrict). Only processes with $DIR first on PATH use the copy.
#
# Remove: sudo scripts/install-claude-sandbox.sh --uninstall, or by hand:
#   sudo apparmor_parser -R $PROFILE
#   sudo rm $PROFILE $HOOK
#   sudo rm -r $DIR
abi <abi/4.0>,
include <tunables/global>

profile claude-sandbox-bwrap $DEST flags=(unconfined) {
  userns,
  include if exists <local/claude-sandbox-bwrap>
}
EOF
chmod 0644 "$PROFILE"

# 4. Load it (AppArmor also loads it at every boot).
apparmor_parser -r "$PROFILE"

# Optional: keep the copy in step with /usr/bin/bwrap after package upgrades, so
# bubblewrap security fixes reach it. The refresh script is root-owned.
if [ "$apt_hook" -eq 1 ]; then
  cat > "$REFRESH" <<EOF
#!/bin/sh
# Keep $DEST identical to /usr/bin/bwrap (pdca-pdca scripts/install-claude-sandbox.sh).
set -e
[ -x /usr/bin/bwrap ] || exit 0
cmp -s /usr/bin/bwrap $DEST 2>/dev/null && exit 0
install -o root -g root -m 0755 /usr/bin/bwrap $DEST
EOF
  chown root:root "$REFRESH"
  chmod 0755 "$REFRESH"
  cat > "$HOOK" <<EOF
// Installed by pdca-pdca scripts/install-claude-sandbox.sh: keep Claude's bwrap copy
// in step with /usr/bin/bwrap after every package operation.
DPkg::Post-Invoke { "if [ -x $REFRESH ]; then $REFRESH; fi"; };
EOF
fi

# The check: exactly what failed — a user namespace with setgroups written, created
# INSIDE the copy, by the real user. Keep the install only if it passes.
log="$(mktemp)"
trap 'rm -f "$log"' EXIT
if sudo -u "$user" -- "$DEST" --ro-bind / / --dev /dev --proc /proc --unshare-user \
     -- unshare --user --map-root-user true 2>"$log"; then
  echo "installed and verified: a nested user namespace works inside $DEST"
  echo "  profile $PROFILE (loaded; reloaded at every boot)"
  [ "$apt_hook" -eq 1 ] && echo "  apt hook $HOOK (refreshes the copy after bubblewrap upgrades)"
  echo "use it: put $DIR first on PATH for the claude process, e.g."
  echo "  PATH=$DIR:\$PATH claude ..."
  exit 0
fi
echo "the check still fails, so nothing is left installed:" >&2
cat "$log" >&2
uninstall >&2
exit 1
