"""Interactive-leaf workspace admission (issue #494, stdlib unittest, no deps).

Every leaf the driver spawns runs with cwd ``cfg.root`` (a claude-family CLI walks up
from cwd to find ``.claude/agents`` + its hooks — ``leaves._do_build_command``), so
anything it is told to read outside that root has to be ADMITTED to its workspace by the
driver, via the family's grounding flag (``--add-dir`` for claude/codex,
``--include-directories`` for gemini — families.py:93/:112/:123). The headless half
already does that: the builder's worktree and bundle dir (``_do_build_command``), the
reviewer's resolved target (``_run_review_sandboxed``), both advisories. The six
INTERACTIVE spawns — ``do_plan``, ``do_plan_batch``, ``run_signoff``,
``run_signoff_batch``, ``run_act``, ``run_publish`` —
passed no ``extra_argv`` at all, while their prompts point straight at
the target checkout. So the human was asked to approve the same out-of-workspace read
every session, and could not make the approval stick: the grant would live in the
operator's untracked ``.claude/settings.local.json``, which a lane worktree never
materializes and ``--setting-sources project`` (families.py:100-102) drops by design.
A seventh interactive spawn — the plan-advisory revision pass inside
``run_plan_advisory_batch``, entered from ``do_plan``/``do_plan_batch`` when
``[[leaves.plan_advisory]]`` findings trigger it — had the same defect and is covered
below by the bundle-scoped rule (i), not Plan's known-target fallback (ii): the revision
already knows the bundles it is about (issue #550).

This module asserts the whole contract over the argv the driver produces — which is the
whole of what the harness controls:

* (i)   five of the six admit the primary checkout the bundles of THAT session resolve
        to, deduped, existing-directories only. The sixth, the publisher, admits a
        disposable no-remote clone of that checkout instead, or nothing, and never the
        checkout itself (issue #897): the rule that picks the checkout is unchanged, what
        the leaf may hold is not;
* (ii)  with nothing to resolve, and ONLY for Plan (the beat that authors the first
        brief), it is the instance's known target set — ``[publisher.checkouts]`` ∪ what
        its existing briefs resolve to. A sign-off / Act / publish session already has a
        bundle to be about and NEVER widens to that set, even when its own bundle names
        a repo this host has no checkout of;
* (iii) never a lane worktree, even with one on disk that ``worktree.path()`` returns;
* (iv)  nothing wider — an existing sibling checkout named by neither the config nor any
        brief is never admitted, nor is the parent directory holding them;
* (v)   a family with no grounding mechanism (``generic``) is spawned byte-identically;
* (vi)  no other spawn property moves — cwd stays ``cfg.root``, the handoff env survives;
* (viii) the publisher leaf is handed no forge or git credential and no push-capable
        remote (issue #897). On a REAL spawn its environment holds none of the forge or
        git variables it would inherit (removed, not blanked) and only the scrub's own:
        ``gh`` and ``git`` find no login or config — ``gh`` not even in the OS keyring
        on the session bus, which it cannot reach — git may use no transport (not the
        network, not a local path into the real checkout), and ``$PDCA_TARGET`` is the
        clone, or absent. Every other variable — a model CLI's login, a cloud's keys,
        HOME — arrives exactly as the parent has it. On a git too old to honour the
        empty config files, the leaf is not started at all. The recording ``_invoke``
        sees only the env OVERLAY, so it cannot prove a removal; the real-spawn tests
        can. And the driver still pushes and opens the draft PR itself afterwards. The
        clone never outlives the publish: Ctrl-C while it is built or while the leaf
        runs removes it, and the footprint sweep removes one a driver killed outright
        left behind — even mid-clone — never one a live driver still holds.

(vii) is the plan-advisory revision pass above, tested below under its own heading.

Run from template/:  PYTHONPATH=src python3 -m unittest tests.test_leaf_workspace_admission
"""

from __future__ import annotations

import contextlib
import http.server
import io
import itertools
import json
import os
import pickle
import shutil
import signal
import socket
import struct
import subprocess as sp
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from pdca_harness import handoff, leaves, publish, sweep, worktree
from pdca_harness.config import Config, LeafConfig

# An interactive leaf on a family that HAS a grounding mechanism, and one that has none
# (an empty family resolves to the `generic` profile, whose grounding_flag is "" —
# families.py:44/:126). The second is criterion (v)'s subject.
_CLAUDE = LeafConfig(mode="command", family="claude", argv=["claude"], interactive=True)
_GENERIC = LeafConfig(mode="command", family="", argv=["true"], interactive=True)

_ALL_SIX = ("planner", "planner", "signoff", "signoff", "act", "publisher")

# The stub plan-advisory leaf (the `_REVIEWER` shape, test_plan_advisory.py:26-30): its
# artifact always writes a NEEDS-HUMAN line (leaves._stub_plan_advisory), which counts as
# a finding and — with a command-mode planner — triggers the revision pass this module's
# seventh-spawn tests drive.
_PLAN_REVIEWER = {"id": "plan-reviewer", "mode": "stub",
                  "role": "refute the brief: wrong root cause, untestable criterion, "
                          "hidden scope"}

_HOOK = Path(__file__).resolve().parents[1] / ".claude" / "hooks" / "builder_guard.py"
# What the rendered `/handoff <id>` command runs, and the package it imports.
_HANDOFF_HOOK = Path(__file__).resolve().parents[1] / ".claude" / "hooks" / "handoff_guard.py"
_SRC = Path(__file__).resolve().parents[1] / "src"
# A remote nothing listens on (the discard port, refused at once): a fixture checkout has a
# push-capable `origin` like a real one, and a push that escaped would fail fast, offline.
_ORIGIN_URL = "https://127.0.0.1:9/org/repo.git"
# Applies to `_checkout`'s x.txt at its base, and to nothing else in these fixtures.
_PATCH = "--- a/x.txt\n+++ b/x.txt\n@@ -1 +1,2 @@\n base\n+fixed\n"
# A fix PR's usual shape: that edit plus a file the fix ADDS (its regression test). And a
# patch that renames x.txt. Each puts a path in the tree that the base does not track.
_ADD_PATCH = _PATCH + (
    "diff --git a/tests/test_new.py b/tests/test_new.py\n"
    "new file mode 100644\n"
    "--- /dev/null\n"
    "+++ b/tests/test_new.py\n"
    "@@ -0,0 +1,2 @@\n"
    "+def test_new():\n"
    "+    assert True\n")
_RENAME_PATCH = (
    "diff --git a/x.txt b/y.txt\n"
    "similarity index 50%\n"
    "rename from x.txt\n"
    "rename to y.txt\n"
    "--- a/x.txt\n"
    "+++ b/y.txt\n"
    "@@ -1 +1,2 @@\n"
    " base\n"
    "+renamed\n")
# What the publisher's overlay must set (issue #897), and the value where it is fixed.
# GIT_ALLOW_PROTOCOL is judged by what it does (no transport at all, not even `file`), and
# DBUS_SESSION_BUS_ADDRESS by where it leads (a bus that is not there: the OS keyring
# lives on it), not by their spelling.
_SCRUB = {"GH_CONFIG_DIR": None, "GLAB_CONFIG_DIR": None, "GIT_CONFIG_GLOBAL": None,
          "GIT_CONFIG_SYSTEM": None, "GIT_CONFIG_COUNT": "0", "GIT_SSH_COMMAND": None,
          "GIT_ASKPASS": None, "GIT_TERMINAL_PROMPT": "0", "GIT_ALLOW_PROTOCOL": None,
          "DBUS_SESSION_BUS_ADDRESS": None}
# Every transport git has a name for, as `git ls-remote` would reach it, and the protocol
# git names when it refuses one. All are refused at once or point nowhere, so a probe that
# escapes the scrub still stays offline.
_TRANSPORTS = {"https": ("https://127.0.0.1:9/o/r.git", "https"),
               "http": ("http://127.0.0.1:9/o/r.git", "http"),
               "ssh": ("ssh://127.0.0.1:9/o/r.git", "ssh"),
               "git": ("git://127.0.0.1:9/o/r.git", "git"),
               "file-url": ("file://$d/no-such-repo.git", "file"),
               "path": ("$d/no-such-repo.git", "file")}

# Where the leaf's `gh` may be asked for its login at all: on Linux the scrub's dead session
# bus keeps the OS keyring out of its reach. Elsewhere `gh` keeps the login in the
# Keychain or the Credential Manager, which the scrub does not cut off (a stated residual,
# docs/03-plan.md), so asking there would read the real login of whoever runs the suite.
_GH_PROBES = sys.platform.startswith("linux")

# What a real publisher spawn records about itself: its whole environment (exactly, as
# JSON), then what gh and git can reach with it, then what `$PDCA_TARGET` is. `@DUMP@` is
# the record dir, `@PY@` this interpreter. gh is asked only under PROBE_GH, and `gh auth
# status` only once `gh auth token` found no token (with one in reach it would check it
# with the host); every URL it tries is refused at once or reserved, so it stays offline
# with or without the fix.
_LEAF_SCRIPT = r"""#!/bin/sh
d='@DUMP@'
pwd > "$d/cwd"
printf '%s\n' "$@" > "$d/argv"
'@PY@' -c 'import json, os, sys
with open(sys.argv[1], "w", encoding="utf-8") as f:
    json.dump(dict(os.environ), f)' "$d/env.json"
test -d "$GH_CONFIG_DIR"; echo $? > "$d/gh-config-isdir"
ls -A "$GH_CONFIG_DIR" > "$d/gh-config" 2>&1
test -d "$GLAB_CONFIG_DIR"; echo $? > "$d/glab-config-isdir"
ls -A "$GLAB_CONFIG_DIR" > "$d/glab-config" 2>&1
test -f "$GIT_CONFIG_GLOBAL"; echo $? > "$d/gitconfig-global-isfile"
wc -c < "$GIT_CONFIG_GLOBAL" > "$d/gitconfig-global-size" 2>&1
test -f "$GIT_CONFIG_SYSTEM"; echo $? > "$d/gitconfig-system-isfile"
wc -c < "$GIT_CONFIG_SYSTEM" > "$d/gitconfig-system-size" 2>&1
git config --list > "$d/git-config" 2>&1
sh -c "$GIT_SSH_COMMAND" > /dev/null 2>&1; echo $? > "$d/ssh-rc"
sh -c "$GIT_ASKPASS" > /dev/null 2>&1; echo $? > "$d/askpass-rc"
case "${DBUS_SESSION_BUS_ADDRESS:-}" in
  unix:path=*) if [ -e "${DBUS_SESSION_BUS_ADDRESS#unix:path=}" ]; then echo there
               else echo absent; fi ;;
  *) echo "not a unix path" ;;
esac > "$d/bus-path"
command -v gh > "$d/gh-path" 2>&1
if [ -n "${PROBE_GH:-}" ] && command -v gh > /dev/null 2>&1; then
  gh auth token > "$d/gh-token" 2>&1; echo $? > "$d/gh-token-rc"
  if [ "$(cat "$d/gh-token-rc")" = 0 ]; then
    echo "not run: gh found a token, and checking it would call the host" > "$d/gh-status"
    echo 0 > "$d/gh-status-rc"
  else
    gh auth status > "$d/gh-status" 2>&1; echo $? > "$d/gh-status-rc"
  fi
fi
probe() { git ls-remote "$2" > "$d/transport-$1-out" 2>&1; echo $? > "$d/transport-$1-rc"; }
@PROBES@
if [ -n "${PROBE_URL:-}" ]; then
  git ls-remote "$PROBE_URL" > "$d/probe-out" 2>&1; echo $? > "$d/probe-rc"
fi
if [ -n "${PDCA_TARGET:-}" ]; then
  git -C "$PDCA_TARGET" remote > "$d/remote" 2>&1; echo $? > "$d/remote-rc"
  git -C "$PDCA_TARGET" log --oneline -3 > "$d/log-oneline" 2>&1; echo $? > "$d/log-oneline-rc"
  git -C "$PDCA_TARGET" log --format=%s > "$d/log" 2>&1
  git -C "$PDCA_TARGET" rev-parse HEAD > "$d/head" 2>&1
  git -C "$PDCA_TARGET" symbolic-ref -q HEAD > /dev/null 2>&1; echo $? > "$d/symbolic-rc"
  git -C "$PDCA_TARGET" diff --stat > "$d/diff-stat" 2>&1; echo $? > "$d/diff-stat-rc"
  git -C "$PDCA_TARGET" status --porcelain > "$d/status" 2>&1
  git -C "$PDCA_TARGET" diff --cached --name-only > "$d/staged" 2>&1
  git -C "$PDCA_TARGET" config --local user.name > "$d/user-name" 2>&1
  git -C "$PDCA_TARGET" config --local user.email > "$d/user-email" 2>&1
  git -C "$PDCA_TARGET" config --local commit.gpgsign > "$d/gpgsign" 2>&1
  ls -A "$(dirname "$PDCA_TARGET")" > "$d/holder" 2>&1
  git -C "$PDCA_TARGET" push > "$d/push-out" 2>&1; echo $? > "$d/push-rc"
  git -C "$PDCA_TARGET" push git@example.invalid:o/r.git HEAD:refs/heads/fix/x \
    > "$d/ssh-push-out" 2>&1; echo $? > "$d/ssh-push-rc"
  if [ -n "${PROBE_PRIMARY:-}" ]; then
    # Control: with local paths allowed, as when the copy is built, this push WOULD land.
    GIT_ALLOW_PROTOCOL=file git -C "$PDCA_TARGET" push --dry-run "$PROBE_PRIMARY" \
      HEAD:refs/heads/injected > "$d/path-push-control-out" 2>&1
    echo $? > "$d/path-push-control-rc"
    git -C "$PDCA_TARGET" push "$PROBE_PRIMARY" HEAD:refs/heads/injected \
      > "$d/path-push-out" 2>&1; echo $? > "$d/path-push-rc"
    git -C "$PDCA_TARGET" push "file://$PROBE_PRIMARY" HEAD:refs/heads/injected-url \
      > "$d/file-url-push-out" 2>&1; echo $? > "$d/file-url-push-rc"
  fi
fi
""".replace("@PROBES@", "\n".join(f'probe {name} "{url}"'
                                  for name, (url, _proto) in _TRANSPORTS.items()))

# The parent's forge and git variables, in every shape issue #897 criterion (a) names: a
# token for each forge CLI, the SSH agent, a credential helper two ways
# (GIT_CONFIG_PARAMETERS, and the GIT_CONFIG_COUNT triple), GIT_DIR, the D-Bus starter's
# address, plus the operator's own gh / glab login directories, session bus and git prompt
# setting, which the scrub must replace. Each value but the agent's pid carries
# `forge-sekret`, so a leak shows wherever it lands.
#
# The session bus is a dead address on purpose, in every test: a leaf that kept it (the
# defect) must never reach the bus of whoever runs the suite, or the real keyring on it.
_FORGE_ENV = {
    "GH_TOKEN": "forge-sekret-gh", "GITHUB_TOKEN": "forge-sekret-github",
    "GH_ENTERPRISE_TOKEN": "forge-sekret-ghe", "GITLAB_TOKEN": "forge-sekret-gitlab",
    "GLAB_TOKEN": "forge-sekret-glab", "BITBUCKET_TOKEN": "forge-sekret-bitbucket",
    "GITEA_TOKEN": "forge-sekret-gitea", "FORGEJO_TOKEN": "forge-sekret-forgejo",
    "SSH_AUTH_SOCK": "/nonexistent/forge-sekret-agent", "SSH_AGENT_PID": "4242",
    "SSH_ASKPASS": "/nonexistent/forge-sekret-askpass",
    "GIT_CONFIG_PARAMETERS": "'credential.helper'='store --file=/operator/forge-sekret-p'",
    "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "credential.helper",
    "GIT_CONFIG_VALUE_0": "store --file=/operator/forge-sekret-git-credentials",
    "GIT_DIR": "/operator/forge-sekret-gitdir", "GIT_TERMINAL_PROMPT": "1",
    "DBUS_STARTER_ADDRESS": "unix:path=/nonexistent/forge-sekret-starter-bus",
    "DBUS_SESSION_BUS_ADDRESS": "unix:path=/nonexistent/forge-sekret-session-bus",
    "GH_CONFIG_DIR": "/operator/forge-sekret-gh",
    "GLAB_CONFIG_DIR": "/operator/forge-sekret-glab",
}
# Keys that must be ABSENT from the leaf, not merely blank: the inherited ones above that
# the scrub does not set back, and the two harness variables that could name the real
# checkout (every real spawn below inherits both, pointing at it).
_REMOVED = tuple(k for k in _FORGE_ENV if k not in _SCRUB) + ("PDCA_WORKTREE",)
# The forge and git groups of criterion (a), and its single names. No key in a group
# but the scrub's own may reach the leaf, and none of these may keep its inherited value.
_FORGE_GROUPS = ("GIT_", "GH_", "GITHUB_", "GITLAB_", "GLAB_", "BITBUCKET_", "GITEA_",
                 "FORGEJO_")
_FORGE_NAMES = ("SSH_AUTH_SOCK", "SSH_AGENT_PID", "SSH_ASKPASS", "DBUS_STARTER_ADDRESS",
                "DBUS_SESSION_BUS_ADDRESS", "PDCA_TARGET", "PDCA_WORKTREE")
# What a model CLI logs in to its model with, a cloud route's credentials included, as the
# parent holds them (issue #897 criterion (c)). They are not the forge's or git's, so they
# must reach the leaf byte for byte. Values with spaces, `=` and `/` show nothing rewrote
# them on the way.
_MODEL_ENV = {
    "ANTHROPIC_API_KEY": "model sk-ant=api/key+1", "CLAUDE_CODE_USE_BEDROCK": "1",
    "AWS_ACCESS_KEY_ID": "model-aws-id", "AWS_SECRET_ACCESS_KEY": "model aws=secret/+",
    "AWS_SESSION_TOKEN": "model-aws-session=token",
    "GOOGLE_APPLICATION_CREDENTIALS": "/operator/model gcp/creds.json",
    "GOOGLE_API_KEY": "model-google-api-key", "GEMINI_API_KEY": "model-gemini=key",
    "OPENAI_API_KEY": "model sk-openai", "AZURE_OPENAI_API_KEY": "model-azure-openai",
}

# A driver in a process of its own, so a test can kill it outright: the real `run_publish`
# on the bundle in argv[2], with the test's pickled Config from the file in argv[1].
_DRIVER = (
    "import pickle, sys\n"
    "from pathlib import Path\n"
    "from pdca_harness import leaves\n"
    "with open(sys.argv[1], 'rb') as f:\n"
    "    cfg = pickle.load(f)\n"
    "leaves.run_publish(Path(sys.argv[2]), cfg)\n")


# -- a fake session bus: the OS keyring gh reads its login from, with no real keyring ------
# The D-Bus wire format, little-endian out, either order in, for the few types the
# Secret Service lookup below uses. Alignment is from the message start (the header) or
# from the body start, which the header pads to 8.
_ALIGN = {"y": 1, "b": 4, "n": 2, "q": 2, "i": 4, "u": 4, "x": 8, "t": 8, "d": 8, "s": 4,
          "o": 4, "g": 1, "a": 4, "(": 8, "{": 8, "v": 1, "h": 4}
_FIXED = {"y": "B", "b": "I", "n": "h", "q": "H", "i": "i", "u": "I", "x": "q", "t": "Q",
          "d": "d", "h": "I"}


def _dbus_types(sig: str) -> list[str]:
    """``sig`` split into its complete types: ``"aoo"`` → ``["ao", "o"]``."""
    out, i = [], 0
    while i < len(sig):
        j = i
        while sig[j] == "a":
            j += 1
        if sig[j] in "({":
            depth = 0
            for k in range(j, len(sig)):
                depth += sig[k] in "({"
                depth -= sig[k] in ")}"
                if depth == 0:
                    j = k
                    break
        out.append(sig[i:j + 1])
        i = j + 1
    return out


def _dbus_put(buf: bytearray, t: str, v) -> None:
    buf += b"\0" * (-len(buf) % _ALIGN[t[0]])
    if t[0] in _FIXED:
        buf += struct.pack("<" + _FIXED[t[0]], v)
    elif t[0] in "so":
        raw = v.encode()
        buf += struct.pack("<I", len(raw)) + raw + b"\0"
    elif t[0] == "g":
        buf += bytes([len(v)]) + v.encode() + b"\0"
    elif t[0] == "v":
        _dbus_put(buf, "g", v[0])
        _dbus_put(buf, v[0], v[1])
    elif t[0] == "a":
        at = len(buf)
        buf += b"\0\0\0\0"
        buf += b"\0" * (-len(buf) % _ALIGN[t[1]])
        start = len(buf)
        for item in (v.items() if t[1] == "{" else v):
            _dbus_put(buf, t[1:], item)
        struct.pack_into("<I", buf, at, len(buf) - start)
    else:                                                    # a struct or a dict entry
        for sub, value in zip(_dbus_types(t[1:-1]), v):
            _dbus_put(buf, sub, value)


def _dbus_get(data: bytes, pos: int, t: str, order: str):
    pos += -pos % _ALIGN[t[0]]
    if t[0] in _FIXED:
        fmt = order + _FIXED[t[0]]
        return struct.unpack_from(fmt, data, pos)[0], pos + struct.calcsize(fmt)
    if t[0] in "so":
        n = struct.unpack_from(order + "I", data, pos)[0]
        return data[pos + 4:pos + 4 + n].decode(), pos + 5 + n
    if t[0] == "g":
        n = data[pos]
        return data[pos + 1:pos + 1 + n].decode(), pos + 2 + n
    if t[0] == "v":
        sig, pos = _dbus_get(data, pos, "g", order)
        value, pos = _dbus_get(data, pos, sig, order)
        return (sig, value), pos
    if t[0] == "a":
        n = struct.unpack_from(order + "I", data, pos)[0]
        pos += 4
        pos += -pos % _ALIGN[t[1]]
        items, end = [], pos + n
        while pos < end:
            item, pos = _dbus_get(data, pos, t[1:], order)
            items.append(item)
        return (dict(items) if t[1] == "{" else items), pos
    values = []
    for sub in _dbus_types(t[1:-1]):
        value, pos = _dbus_get(data, pos, sub, order)
        values.append(value)
    return tuple(values), pos


class _FakeSessionBus:
    """A session bus on a unix socket, with a Secret Service on it holding one gh login —
    where `gh auth login` keeps the token on a Linux desktop, and where gh (go-keyring
    over godbus) looks when its environment and config hold none. Stdlib only, it speaks
    just the part of D-Bus that lookup uses. ``connections`` counts the clients that
    connected, and ``calls`` names what they asked."""

    LOGIN = "/org/freedesktop/secrets/collection/login"
    ITEM = LOGIN + "/1"
    SESSION = "/org/freedesktop/secrets/session/1"

    def __init__(self, path: Path, secret: str) -> None:
        self.address = f"unix:path={path}"
        self.secret = secret
        self.connections = 0
        self.calls: list[str] = []
        self._serial = itertools.count(1)
        self._sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self._sock.bind(str(path))
        self._sock.listen()
        threading.Thread(target=self._accept, daemon=True).start()

    def close(self) -> None:
        self._sock.close()

    def _accept(self) -> None:
        while True:
            try:
                conn, _ = self._sock.accept()
            except OSError:
                return
            self.connections += 1
            threading.Thread(target=self._serve, args=(conn,), daemon=True).start()

    def _serve(self, conn: socket.socket) -> None:
        with conn, conn.makefile("rb") as stream:
            try:
                if stream.read(1) != b"\0":
                    return
                while True:                         # the line-based authentication
                    line = stream.readline().rstrip(b"\r\n")
                    if not line:
                        return
                    # With or without the uid: the socket already says who connects.
                    if line.startswith((b"AUTH EXTERNAL", b"DATA")):
                        conn.sendall(b"OK " + b"0" * 32 + b"\r\n")
                    elif line == b"NEGOTIATE_UNIX_FD":
                        conn.sendall(b"ERROR\r\n")
                    elif line == b"BEGIN":
                        break
                    else:
                        conn.sendall(b"REJECTED EXTERNAL\r\n")
                while True:
                    head = stream.read(16)
                    if len(head) < 16:
                        return
                    order = ">" if head[:1] == b"B" else "<"
                    length, serial, fields = struct.unpack(order + "III", head[4:16])
                    body_at = 16 + fields + (-(16 + fields) % 8)
                    data = head + stream.read(body_at - 16 + length)
                    header = {code: value for code, (_sig, value)
                              in _dbus_get(data, 12, "a(yv)", order)[0]}
                    body, args, pos = data[body_at:], [], 0
                    for t in _dbus_types(header.get(8, "")):
                        value, pos = _dbus_get(body, pos, t, order)
                        args.append(value)
                    if head[1] == 1:                # a method call wants an answer
                        conn.sendall(self._answer(serial, header.get(2), header.get(3), args))
            except (OSError, ValueError, IndexError, struct.error):
                return

    def _answer(self, serial: int, interface: str | None, member: str | None,
                args: list) -> bytes:
        self.calls.append(f"{interface}.{member}")
        found = [self.ITEM] if (member == "SearchItems" and args
                                and args[0].get("service") == "gh:github.com") else []
        secret = (self.SESSION, b"", self.secret.encode(), "text/plain")
        replies = {
            "Hello": ("s", [":1.1"]),
            "AddMatch": ("", []), "RemoveMatch": ("", []), "Close": ("", []),
            "ReadAlias": ("o", [self.LOGIN]),
            "OpenSession": ("vo", [("s", ""), self.SESSION]),
            "Unlock": ("aoo", [args[0] if args else [], "/"]),
            "GetSecret": ("(oayays)", [secret]),
            "GetSecrets": ("a{o(oayays)}", [{self.ITEM: secret}]),
        }
        if member == "Get" and args[1:] == ["Collections"]:
            reply = ("v", [("ao", [self.LOGIN])])
        elif member == "Get" and args[1:] == ["Locked"]:
            reply = ("v", [("b", False)])
        elif member == "SearchItems":
            service = interface == "org.freedesktop.Secret.Service"
            reply = ("aoao", [found, []]) if service else ("ao", [found])
        else:
            reply = replies.get(member or "")
        sig, values = reply or ("s", [f"the fake bus has no {interface}.{member}"])
        body = bytearray()
        for t, value in zip(_dbus_types(sig), values):
            _dbus_put(body, t, value)
        fields = [(5, ("u", serial)), (6, ("s", ":1.1"))]
        if sig:
            fields.append((8, ("g", sig)))
        if reply is None:
            fields.append((4, ("s", "org.freedesktop.DBus.Error.UnknownMethod")))
        out = bytearray(b"l" + bytes([2 if reply else 3, 0, 1]))
        out += struct.pack("<II", len(body), next(self._serial))
        _dbus_put(out, "a(yv)", fields)
        out += b"\0" * (-len(out) % 8)
        return bytes(out + body)


@contextlib.contextmanager
def _fds_to(path: Path):
    """Point this process's fds 1 and 2 at ``path``: publish runs its git steps with the
    terminal inherited, and their output must not land in the suite's own (issue #402)."""
    sys.stdout.flush()
    sys.stderr.flush()
    saved = [os.dup(1), os.dup(2)]
    with open(path, "w", encoding="utf-8") as sink:
        os.dup2(sink.fileno(), 1)
        os.dup2(sink.fileno(), 2)
    try:
        yield
    finally:
        sys.stdout.flush()
        sys.stderr.flush()
        for fd, copy in zip((1, 2), saved):
            os.dup2(copy, fd)
            os.close(copy)


class LeafWorkspaceAdmission(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "instance"          # the pdca instance (cwd of every leaf)
        (self.root / "results").mkdir(parents=True)
        # Two real target checkouts, siblings of the instance root exactly as the
        # `<root>/../<repo>` convention resolves them (publish.py:579-587)...
        self.target = self._checkout("repo")
        self.other = self._checkout("other")
        # ...and a third that neither the config nor any brief in these fixtures names.
        # It exists, and it sits in the very directory the sibling convention searches —
        # criterion (iv)'s negative is only worth anything because it is reachable.
        self.unrelated = self._checkout("unrelated")
        self.base = self._git(self.target, "rev-parse", "HEAD")
        # The HOME a real spawn's parent holds: the operator's, as far as the leaf can
        # tell, and nobody's real one (no gitconfig, netrc or gh login of whoever runs
        # the suite can reach a leaf that kept it).
        self.home = self.tmp / "operator-home"
        self.home.mkdir()

        self.captured: list[dict] = []
        self._orig_invoke = leaves._invoke

        def fake_invoke(leaf, workdir, prompt, **kw):
            env = kw.get("env") or {}
            self.captured.append({"workdir": workdir, "extra_argv": kw.get("extra_argv"),
                                  "env": kw.get("env"), "prompt": prompt,
                                  "drop_env": kw.get("drop_env"),
                                  # The copy is gone once run_publish returns, so what it
                                  # holds is read here, while the leaf would be running.
                                  "copy": self._inspect(env.get("PDCA_TARGET"))})

        leaves._invoke = fake_invoke

    def tearDown(self) -> None:
        leaves._invoke = self._orig_invoke
        shutil.rmtree(self.tmp, ignore_errors=True)

    # -- fixtures ---------------------------------------------------------------
    def _checkout(self, name: str) -> Path:
        """A target checkout as a real one looks: `main` with a commit and the history
        behind it, a push-capable `origin`, and `origin/main` where the last fetch left
        it. Without that, every publish spawn would take the no-copy path and prove
        nothing about the copy."""
        p = self.tmp / name
        p.mkdir()
        sp.run(["git", "init", "-q", str(p)], check=True, capture_output=True)
        self._git(p, "symbolic-ref", "HEAD", "refs/heads/main")
        self._commit(p, "ancestor\n", "the base's history")
        sha = self._commit(p, "base\n", "the base")
        self._git(p, "remote", "add", "origin", _ORIGIN_URL)
        self._git(p, "update-ref", "refs/remotes/origin/main", sha)
        return p

    @staticmethod
    def _git(repo: Path, *args: str) -> str:
        return sp.run(["git", "-C", str(repo), "-c", "user.name=t",
                       "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", *args],
                      check=True, capture_output=True, text=True).stdout.strip()

    def _commit(self, repo: Path, text: str, message: str, name: str = "x.txt") -> str:
        (repo / name).write_text(text, encoding="utf-8")
        self._git(repo, "add", name)
        self._git(repo, "commit", "-q", "-m", message)
        return self._git(repo, "rev-parse", "HEAD")

    def _branch_off(self, repo: Path, branch: str, message: str) -> str:
        """A new branch in ``repo`` with one more commit on which `_PATCH` still applies
        (x.txt back at "base"), its own subject in the log. Returns that commit; the
        checkout is left on ``main``."""
        self._git(repo, "checkout", "-q", "-b", branch)
        self._commit(repo, "detour\n", f"{message} (detour)")
        head = self._commit(repo, "base\n", message)
        self._git(repo, "checkout", "-q", "main")
        return head

    def _unrelated_branch(self, repo: Path) -> None:
        """Leave ``repo`` checked out on a branch where `_PATCH` does NOT apply."""
        self._git(repo, "checkout", "-q", "-b", "unrelated")
        self._commit(repo, "something else entirely\n", "unrelated work")

    def _inspect(self, target: str | None) -> dict | None:
        if target is None or not Path(target).is_dir():
            return None
        repo = Path(target)
        return {"path": target,
                "remotes": self._git(repo, "remote"),
                "head": self._git(repo, "rev-parse", "HEAD"),
                "symbolic": sp.run(["git", "-C", target, "symbolic-ref", "-q", "HEAD"],
                                   capture_output=True).returncode,
                "log": self._git(repo, "log", "--format=%s"),
                # --no-renames: whether git pairs a rename depends on how alike the two
                # files are; the paths are what these tests are about.
                "status": self._git(repo, "status", "--porcelain", "--no-renames"),
                "diff": self._git(repo, "diff"),
                "diff_names": self._git(repo, "diff", "--no-renames", "--name-only"),
                "staged": self._git(repo, "diff", "--cached", "--name-only"),
                "x": ((repo / "x.txt").read_text(encoding="utf-8")
                      if (repo / "x.txt").is_file() else None),
                "name": self._git(repo, "config", "--local", "user.name"),
                "email": self._git(repo, "config", "--local", "user.email"),
                "gpgsign": self._git(repo, "config", "--local", "commit.gpgsign")}

    def _cfg(self, *, checkouts: dict | None = None, **leaf_cfg) -> Config:
        cfg = Config(
            root=self.root,
            bundle_root=self.root / "results",
            process_dir=self.root / "process",
            templates_dir=self.root / "templates",
            default_branch="main",
            tracker_system="github",
            tracker_url="",
            issue_id_example="1",
            builder=LeafConfig(mode="stub"),
            reviewer=LeafConfig(mode="stub"),
            base_remote="origin",
            **leaf_cfg,
        )
        # Default: nothing configured, so a brief's target resolves by the sibling
        # convention — the shape of the instance this defect was found in
        # ([publisher.checkouts] empty, `../pdca-harness` next door).
        cfg.repo_checkouts = dict(checkouts or {})
        return cfg

    def _bundle(self, cfg: Config, iid: str, target: str = "org/repo @ main", *,
                patch: str | None = None, brief_lines: tuple[str, ...] = ()) -> Path:
        """A PLANNED bundle whose brief names ``target``; with ``patch``, a built one
        carrying that ``patch.diff``."""
        d = cfg.bundle(iid)
        d.mkdir(parents=True)
        (d / "brief.md").write_text(
            f"- **Slug:** slug-{iid}\n- **Repo + branch target:** {target}\n"
            + "".join(line + "\n" for line in brief_lines),
            encoding="utf-8")
        if patch is not None:
            (d / "patch.diff").write_text(patch, encoding="utf-8")
        return d

    def _publishable(self, cfg: Config, iid: str, target: str = "org/repo @ main",
                     *brief_lines: str) -> Path:
        """A bundle with a non-empty patch that applies on its target's base."""
        return self._bundle(cfg, iid, target, patch=_PATCH, brief_lines=brief_lines)

    def _unplanned(self, cfg: Config, iid: str) -> Path:
        d = cfg.bundle(iid)
        d.mkdir(parents=True)
        return d

    def _frozen(self, cfg: Config, iid: str, target: str = "org/repo @ main") -> Path:
        """A COMPLETE (frozen) bundle — what Act reviews (act.py:87-94)."""
        d = self._bundle(cfg, iid, target)
        (d / "patch.diff").write_text("--- a/x\n+++ b/x\n", encoding="utf-8")
        (d / "check-gates.json").write_text("[]\n", encoding="utf-8")
        (d / "SUMMARY.md").write_text(
            "## 9. Check sign-off\n- Outcome: accepted\n", encoding="utf-8")
        return d

    # -- helpers ----------------------------------------------------------------
    @staticmethod
    @contextlib.contextmanager
    def _quiet():
        """Swallow whatever the driven production code prints — the suite's own report
        is the only thing this module's run should say (issue #402)."""
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            yield buf

    def _admitted(self, index: int = -1) -> list[str]:
        """The directories the ``index``-th spawn admitted (flag/value pairs stripped)."""
        argv = self.captured[index]["extra_argv"]
        self.assertIsNotNone(
            argv, "the spawn passed no extra_argv at all — nothing was admitted")
        self.assertEqual(argv[0::2], ["--add-dir"] * (len(argv) // 2),
                         f"every admitted dir must ride the family's grounding flag: {argv}")
        return argv[1::2]

    def _admits_nothing(self, index: int, why: str) -> None:
        """Assert the ``index``-th spawn admits no directory AND names no flag.

        Empty and absent are the same spawn: ``leaves._invoke`` folds ``extra_argv`` in
        with ``argv += list(extra_argv or [])``, so both produce a byte-identical command
        line. The contract is "no grant", not a representation.
        """
        self.assertFalse(self.captured[index]["extra_argv"], why)

    def _drive_all_six(self, cfg: Config) -> None:
        """Run each of the six interactive spawns once, in ``_ALL_SIX`` order."""
        cfg.act_cadence = 1
        self._frozen(cfg, "15")          # Act reviews frozen bundles, so give it one
        with self._quiet():
            leaves.do_plan(self._unplanned(cfg, "10"), cfg)
            leaves.do_plan_batch(cfg, ids=["11"])
            leaves.run_signoff(self._bundle(cfg, "12"), cfg)
            leaves.run_signoff_batch(cfg, [self._bundle(cfg, "13"),
                                           self._bundle(cfg, "14", "org/other @ main")])
            leaves.run_act(cfg, "2026-08-16")
            leaves.run_publish(self._publishable(cfg, "16"), cfg)
        self.assertEqual(len(self.captured), 6, "one spawn per interactive leaf")

    def _siblings_named(self, prefix: str) -> list[str]:
        return sorted(p.name for p in self.tmp.iterdir() if p.name.startswith(prefix))

    def _assert_a_copy_of(self, path: str, primary: Path, *, pid: int | None = None) -> None:
        """``path`` is a clone in a directory of its own BESIDE ``primary`` (same
        filesystem, so its objects hardlink; never the temp dir), named after it and
        after the driver that made it, and none of it outlived the leaf."""
        copy = Path(path)
        holder = copy.parent
        self.assertNotEqual(copy, primary)
        self.assertEqual(copy.name, primary.name)
        self.assertEqual(holder.parent, primary.parent,
                         "the clone's directory must sit beside the primary")
        prefix = f"{primary.name}.pdca-publish-{os.getpid() if pid is None else pid}-"
        self.assertTrue(holder.name.startswith(prefix), holder.name)
        self.assertFalse(holder.exists(), "the copy outlived the leaf")

    def _assert_copy_at(self, spawn: dict, sha: str, primary: Path | None = None) -> None:
        copy = spawn["copy"]
        self.assertIsNotNone(copy, "the spawn was grounded on no copy at all")
        self._assert_a_copy_of(copy["path"], primary or self.target)
        self.assertEqual(copy["remotes"], "", "the copy still has a remote to push to")
        self.assertEqual(copy["head"], sha)
        self.assertEqual(copy["symbolic"], 1, "the copy must be on a detached HEAD")
        self.assertEqual(copy["status"], "M x.txt", "the patch must sit uncommitted")
        self.assertIn("+fixed", copy["diff"])
        self.assertEqual(copy["x"], "base\nfixed\n")

    def _assert_scrubbed(self, spawn: dict) -> None:
        env = spawn["env"] or {}
        for key, value in _SCRUB.items():
            self.assertTrue(env.get(key), f"the overlay does not set {key}")
            if value is not None:
                self.assertEqual(env[key], value, key)

    def _assert_no_target(self, spawn: dict) -> None:
        self.assertFalse(spawn["extra_argv"], "no copy, so no grant")
        self.assertNotIn("PDCA_TARGET", spawn["env"] or {})
        self.assertIsNone(spawn["copy"])
        self._assert_scrubbed(spawn)

    # -- (i) the bundles the session is about -----------------------------------
    def test_signoff_admits_the_bundles_own_checkout(self) -> None:
        cfg = self._cfg(signoff=_CLAUDE)
        self._bundle(cfg, "1", "org/other @ main")   # a NEIGHBOUR bundle, not this session's
        d = self._bundle(cfg, "2")
        with self._quiet():
            leaves.run_signoff(d, cfg)
        self.assertEqual(len(self.captured), 1)
        self.assertEqual(self._admitted(), [str(self.target)])
        self.assertEqual(self.captured[0]["workdir"], cfg.root)          # (vi) cwd unmoved

    def test_publish_admits_a_no_remote_copy_never_the_checkout(self) -> None:
        cfg = self._cfg(publisher=_CLAUDE)
        d = self._publishable(cfg, "3")
        with self._quiet():
            leaves.run_publish(d, cfg)
        spawn = self.captured[-1]
        self.assertNotIn(str(self.target), self._admitted())
        self.assertEqual(self._admitted(), [(spawn["env"] or {}).get("PDCA_TARGET")])
        self._assert_copy_at(spawn, self.base)
        # The whole history, for `git log` / `blame` / full hashes.
        self.assertEqual(spawn["copy"]["log"], "the base\nthe base's history")
        # Pinned as _reviewer_repo pins its copy: the leaf's global git config is empty.
        self.assertEqual(spawn["copy"]["name"], "pdca-publisher")
        self.assertEqual(spawn["copy"]["email"], "pdca-publisher@localhost")
        self.assertEqual(spawn["copy"]["gpgsign"], "false")
        self._assert_scrubbed(spawn)
        self.assertEqual(spawn["workdir"], cfg.root)
        # (vi) the exit-contract env still rides along, unchanged by the grant.
        self.assertEqual(spawn["env"].get(handoff.ENV_ROLE), "publisher")
        # The real checkout is only read: still on its branch, with its remote, clean.
        self.assertEqual(self._git(self.target, "remote"), "origin")
        self.assertEqual(self._git(self.target, "status", "--porcelain"), "")
        self.assertEqual(self._git(self.target, "rev-parse", "HEAD"), self.base)

    def test_publish_prompt_names_the_copy_and_says_gh_is_unauthenticated(self) -> None:
        cfg = self._cfg(publisher=_CLAUDE)
        d = self._publishable(cfg, "3")
        with self._quiet():
            leaves.run_publish(d, cfg)
        prompt = self.captured[-1]["prompt"]
        copy = (self.captured[-1]["env"] or {}).get("PDCA_TARGET")
        self.assertTrue(copy, "the publisher was handed no copy to cite")
        self.assertIn("$PDCA_TARGET", prompt)
        self.assertIn(copy, prompt)
        self.assertIn("not authenticated", prompt)
        self.assertIn("no remote and no transport", prompt)
        self.assertIn("AS LAST FETCHED", prompt)
        self.assertIn("UNCOMMITTED", prompt)
        self.assertNotIn("<checkout>", prompt)

    def test_publish_copy_diff_shows_the_files_a_patch_adds_or_renames(self) -> None:
        # The leaf is told `git diff` in the copy shows the change. A path the patch ADDS
        # (a new test file, a rename's new name) must be in it too, not left untracked —
        # else a publisher can write that the fix ships no test. Nothing is committed or
        # staged: HEAD stays the base, and `git diff` holds all of it.
        cfg = self._cfg(publisher=_CLAUDE)
        for n, (patch, status) in enumerate((
                (_ADD_PATCH, {"M x.txt", "A tests/test_new.py"}),
                (_RENAME_PATCH, {"D x.txt", "A y.txt"}))):
            with self.subTest(status=sorted(status)):
                with self._quiet():
                    leaves.run_publish(self._bundle(cfg, f"56-{n}", patch=patch), cfg)
                copy = self.captured[-1]["copy"]
                self.assertIsNotNone(copy, "the spawn was grounded on no copy at all")
                self.assertEqual({line.strip() for line in copy["status"].splitlines()},
                                 status, copy["status"])
                self.assertEqual(set(copy["diff_names"].splitlines()),
                                 {line.split()[1] for line in status},
                                 "`git diff` in the copy does not show the whole patch")
                self.assertEqual(copy["staged"], "", "the patch must not be staged")
                self.assertEqual(copy["head"], self.base, "the patch must not be committed")
                self.assertEqual(copy["log"], "the base\nthe base's history")

    # -- the publisher copy's base: publish's own base ref, as last fetched --------------
    def test_publish_copy_ignores_whatever_the_primary_has_checked_out(self) -> None:
        cfg = self._cfg(publisher=_CLAUDE)
        d = self._publishable(cfg, "60")
        self._unrelated_branch(self.target)      # the patch does NOT apply on this HEAD
        with self._quiet():
            leaves.run_publish(d, cfg)
        self._assert_copy_at(self.captured[-1], self.base)

    def test_publish_copy_takes_the_remote_tracking_ref_not_a_local_branch(self) -> None:
        # origin/main is ahead of every local branch, so its commit is on no branch a plain
        # clone would carry over; the local clone's whole object store still holds it.
        cfg = self._cfg(publisher=_CLAUDE)
        d = self._publishable(cfg, "61")
        ahead = self._branch_off(self.target, "ahead", "origin moved on")
        self._git(self.target, "update-ref", "refs/remotes/origin/main", ahead)
        self._git(self.target, "branch", "-q", "-D", "ahead")
        with self._quiet():
            leaves.run_publish(d, cfg)
        self._assert_copy_at(self.captured[-1], ahead)
        self.assertIn("origin moved on", self.captured[-1]["copy"]["log"])

    def test_publish_copy_is_the_base_as_last_fetched_with_no_fetch(self) -> None:
        # The real origin has moved on; this checkout has not fetched it. The copy is at
        # what origin/main says HERE, and the checkout's refs are left as they were.
        upstream = self.tmp / "upstream.git"
        sp.run(["git", "init", "-q", "--bare", str(upstream)], check=True, capture_output=True)
        moved = self._branch_off(self.target, "moved", "upstream only")
        self._git(self.target, "push", "-q", str(upstream), "moved:refs/heads/main")
        self._git(self.target, "branch", "-q", "-D", "moved")
        self._git(self.target, "remote", "set-url", "origin", str(upstream))
        cfg = self._cfg(publisher=_CLAUDE)
        d = self._publishable(cfg, "59")
        with self._quiet():
            leaves.run_publish(d, cfg)
        self._assert_copy_at(self.captured[-1], self.base)
        self.assertEqual(self._git(self.target, "rev-parse", "origin/main"), self.base,
                         "the copy must not fetch the primary's remote")
        # Fixture check: upstream really is ahead, so a fetch WOULD have moved the base.
        self.assertEqual(self._git(upstream, "rev-parse", "main"), moved)
        self.assertNotEqual(moved, self.base)

    def test_publish_copy_of_a_wave_bundle_is_at_the_recorded_line_tip(self) -> None:
        cfg = self._cfg(publisher=_CLAUDE)
        d = self._publishable(cfg, "62")
        tip = self._branch_off(self.target, "line", "wave 1")
        # The line has grown past the commit this bundle was built on (#593).
        self._git(self.target, "checkout", "-q", "line")
        grown = self._commit(self.target, "later wave\n", "later wave")
        self._git(self.target, "checkout", "-q", "main")
        self._git(self.target, "update-ref", "refs/remotes/origin/line", grown)
        publish.write_stack_base(d, "line", tip)
        with self._quiet():
            leaves.run_publish(d, cfg)
        self._assert_copy_at(self.captured[-1], tip)

    def test_publish_copy_of_a_merge_mode_wave_bundle_is_at_the_line(self) -> None:
        # Merge mode never cuts from the recorded tip (publish.py, `wave_stacked`).
        cfg = self._cfg(publisher=_CLAUDE)
        cfg.wave_mode = "merge"
        d = self._publishable(cfg, "58")
        tip = self._branch_off(self.target, "line-tip", "the recorded tip")
        line = self._branch_off(self.target, "line", "the line now")
        self._git(self.target, "update-ref", "refs/remotes/origin/line", line)
        publish.write_stack_base(d, "line", tip)
        with self._quiet():
            leaves.run_publish(d, cfg)
        self._assert_copy_at(self.captured[-1], line)

    def test_publish_copy_of_a_bundle_with_a_stack_base_and_no_tip_is_at_the_line(self) -> None:
        cfg = self._cfg(publisher=_CLAUDE)
        d = self._publishable(cfg, "63")
        line = self._branch_off(self.target, "line", "the line")
        self._git(self.target, "update-ref", "refs/remotes/origin/line", line)
        publish.write_stack_base(d, "line")
        with self._quiet():
            leaves.run_publish(d, cfg)
        self._assert_copy_at(self.captured[-1], line)

    def test_publish_copy_of_a_stacks_on_bundle_is_at_the_parents_branch(self) -> None:
        cfg = self._cfg(publisher=_CLAUDE)
        d = self._publishable(cfg, "64", "org/repo @ main", "- **Stacks on:** 65")
        parent = self._bundle(cfg, "65")
        (parent / "publish.json").write_text(json.dumps({"branch": "fix/65"}), encoding="utf-8")
        head = self._branch_off(self.target, "fix/65", "the parent's fix")
        self._git(self.target, "update-ref", "refs/remotes/origin/fix/65", head)
        with self._quiet():
            leaves.run_publish(d, cfg)
        self._assert_copy_at(self.captured[-1], head)

    def test_publish_copy_of_an_onto_branch_bundle_is_at_that_branch(self) -> None:
        # `Onto branch` returns from publish() before its base resolution
        # (`_publish_stacked`); the copy and that path must still agree on the base.
        cfg = self._cfg(publisher=_CLAUDE)
        d = self._publishable(cfg, "66", "org/repo @ main", "- **Onto branch:** origin/pr-head")
        head = self._branch_off(self.target, "pr-head", "the PR's head")
        self._git(self.target, "update-ref", "refs/remotes/origin/pr-head", head)
        with self._quiet():
            leaves.run_publish(d, cfg)
        self._assert_copy_at(self.captured[-1], head)

    # -- the publisher with no copy: no grant, and never the real checkout ------------
    def test_publish_fails_closed_when_the_base_does_not_resolve(self) -> None:
        cfg = self._cfg(publisher=_CLAUDE)
        d = self._publishable(cfg, "67", "org/repo @ gone")    # no origin/gone here
        with self._quiet() as out:
            leaves.run_publish(d, cfg)
        self._assert_no_target(self.captured[-1])
        self.assertEqual(out.getvalue().count("no copy of"), 1, out.getvalue())
        self.assertIn("origin/gone", out.getvalue(), "the note must name the ref")
        self.assertEqual(self._siblings_named("repo.pdca-publish-"), [])

    def test_publish_fails_closed_when_the_patch_does_not_apply(self) -> None:
        cfg = self._cfg(publisher=_CLAUDE)
        d = self._publishable(cfg, "68")
        moved = self._commit(self.target, "moved on\n", "moved")
        self._git(self.target, "update-ref", "refs/remotes/origin/main", moved)
        with self._quiet() as out:
            leaves.run_publish(d, cfg)
        self._assert_no_target(self.captured[-1])
        self.assertEqual(out.getvalue().count("no copy of"), 1, out.getvalue())
        self.assertIn("origin/main", out.getvalue())
        self.assertEqual(self._siblings_named("repo.pdca-publish-"), [],
                         "a failed copy must not be left beside the checkout")

    def test_publish_fails_closed_when_publish_has_no_base_to_cut_from(self) -> None:
        # `Stacks on` a prerequisite that has published no branch yet: publish refuses
        # it, so there is no base to build the copy on. The checkout is on disk and the
        # patch would apply on its main, so the missing base is the ONLY reason.
        cfg = self._cfg(publisher=_CLAUDE)
        d = self._publishable(cfg, "74", "org/repo @ main", "- **Stacks on:** 75")
        self._bundle(cfg, "75")                                  # no publish.json yet
        with self._quiet() as out:
            leaves.run_publish(d, cfg)
        self._assert_no_target(self.captured[-1])
        self.assertEqual(out.getvalue().count("no copy of"), 1, out.getvalue())
        self.assertEqual(self._siblings_named("repo.pdca-publish-"), [])

    def test_publish_of_an_empty_patch_has_no_copy(self) -> None:
        # self.target is a seeded checkout whose base resolves, so the missing or empty
        # patch is the ONLY reason for no copy.
        cfg = self._cfg(publisher=_CLAUDE)
        for iid, patch in (("69", "  \n"), ("70", None)):
            d = self._bundle(cfg, iid, patch=patch)
            with self.subTest(patch_file=patch is not None), self._quiet() as out:
                leaves.run_publish(d, cfg)
                self._assert_no_target(self.captured[-1])
                self.assertEqual(out.getvalue().count("no copy of"), 0,
                                 "a bundle with nothing to ground on is not a failure")
        # The same checkout DOES yield a copy for a bundle with a patch.
        with self._quiet():
            leaves.run_publish(self._publishable(cfg, "57"), cfg)
        self._assert_copy_at(self.captured[-1], self.base)

    def test_publish_of_a_target_not_on_disk_has_no_copy(self) -> None:
        cfg = self._cfg(publisher=_CLAUDE)
        d = self._publishable(cfg, "71", "org/absent @ main")
        with self._quiet():
            leaves.run_publish(d, cfg)
        self._assert_no_target(self.captured[-1])

    def test_publish_on_a_family_with_no_grounding_flag_still_gets_copy_and_scrub(self) -> None:
        cfg = self._cfg(publisher=_GENERIC)
        d = self._publishable(cfg, "72")
        with self._quiet():
            leaves.run_publish(d, cfg)
        spawn = self.captured[-1]
        self._admits_nothing(-1, "faked a grant for a family that has no grounding flag")
        self._assert_copy_at(spawn, self.base)
        self._assert_scrubbed(spawn)

    def test_publish_does_not_start_the_leaf_on_a_git_that_ignores_the_empty_config(self) -> None:
        # GIT_CONFIG_GLOBAL / GIT_CONFIG_SYSTEM arrived in git 2.32 (GIT_CONFIG_COUNT in
        # 2.31). An older git ignores them and reads the operator's ~/.gitconfig, so
        # `git credential fill` in the leaf would reach the helper named there. Such a
        # leaf is not started at all; a version that cannot be read counts as old.
        real_git = shutil.which("git")
        cfg = self._cfg(publisher=_CLAUDE)
        for n, (said, starts) in enumerate((
                ("git version 2.31.8", False),
                ("git version 2.25.1", False),
                ("git version 1.9.5", False),
                ("git version unknown", False),
                ("", False),
                ("git version 2.32.0", True),
                ("git version 2.39.5 (Apple Git-154)", True),
                ("git version 3.0.0", True))):
            with self.subTest(said=said):
                bin_dir = self.tmp / f"git-says-{n}"
                bin_dir.mkdir()
                (bin_dir / "git").write_text(
                    "#!/bin/sh\n"
                    f'if [ "$1" = --version ]; then printf "%s\\n" "{said}"; exit 0; fi\n'
                    f'exec "{real_git}" "$@"\n', encoding="utf-8")
                (bin_dir / "git").chmod(0o755)
                d = self._publishable(cfg, f"77-{n}")
                self.captured.clear()
                path = f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}"
                with mock.patch.dict(os.environ, {"PATH": path}), self._quiet() as out:
                    leaves.run_publish(d, cfg)
                if starts:
                    self.assertEqual(len(self.captured), 1, out.getvalue())
                    self._assert_copy_at(self.captured[0], self.base)
                    continue
                self.assertEqual(self.captured, [],
                                 "the leaf was started on a git that reads ~/.gitconfig")
                self.assertIn("not started", out.getvalue())
                self.assertIn("2.32", out.getvalue())
                if said:
                    self.assertIn(said, out.getvalue(), "the note must name the version")
                self.assertEqual(self._siblings_named("repo.pdca-publish-"), [])

    def test_publish_still_starts_the_leaf_with_no_git_on_path(self) -> None:
        # The old-git refusal is about a git that would read ~/.gitconfig. With no git at
        # all there is none to reach a credential helper with, so the leaf starts — with
        # no copy (nothing can build one) and still scrubbed.
        empty = self.tmp / "no-git-here"
        empty.mkdir()
        cfg = self._cfg(publisher=_CLAUDE)
        d = self._publishable(cfg, "98")
        with mock.patch.dict(os.environ, {"PATH": str(empty)}), self._quiet():
            leaves.run_publish(d, cfg)
        self.assertEqual(len(self.captured), 1, "the leaf was not started with no git")
        self._assert_no_target(self.captured[0])
        self.assertEqual(self._siblings_named("repo.pdca-publish-"), [])

    def test_stub_publisher_does_not_spawn(self) -> None:
        cfg = self._cfg(publisher=LeafConfig(mode="stub"))
        d = self._publishable(cfg, "73")
        with self._quiet():
            leaves.run_publish(d, cfg)
        self.assertEqual(self.captured, [])
        self.assertTrue((d / "commit-msg.txt").is_file())
        self.assertEqual(self._siblings_named("repo.pdca-publish-"), [])

    def test_the_other_five_spawns_are_unchanged_and_drop_nothing(self) -> None:
        # Issue #897 touches the publisher alone: sign-off, sign-off batch, Act and the
        # two Plan spawns admit what they did before it, carry no scrub key in their
        # overlay and are passed no `drop_env`, so they inherit the parent's environment
        # unchanged, as before.
        cfg = self._cfg(signoff=_CLAUDE, publisher=_CLAUDE, planner=_CLAUDE, act=_CLAUDE,
                        checkouts={"org/repo": str(self.target)})
        self._drive_all_six(cfg)
        target, other = str(self.target), str(self.other)
        for i, admits in enumerate(([target], [target], [target], [target, other], [target])):
            with self.subTest(spawn=i, leaf=_ALL_SIX[i]):
                spawn = self.captured[i]
                self.assertEqual(self._admitted(i), admits)
                self.assertFalse(spawn["drop_env"], "a non-publisher spawn drops a key")
                overlay = set(spawn["env"] or {})
                self.assertFalse(overlay & (set(_SCRUB) | {"PDCA_TARGET"}),
                                 f"a non-publisher spawn carries the scrub: {overlay}")
                self.assertIsNone(spawn["copy"])

    # -- a REAL spawn: what the publisher leaf's process actually holds (issue #897) ------
    def _real_publish(self, d: Path, cfg: Config, family: str, *, interactive: bool = True,
                      environ: dict[str, str | None] | None = None, extra_script: str = "",
                      drive=None) -> dict[str, str]:
        """Spawn a real command-mode publisher, through the real ``_invoke``, whose
        script records what it holds; returns the recordings by name. The parent's
        environment is the forge/git set (:data:`_FORGE_ENV`), the model logins
        (:data:`_MODEL_ENV`), a fixture HOME, and an inherited ``PDCA_TARGET`` /
        ``PDCA_WORKTREE`` naming the real checkout; ``environ`` overrides it, a value of
        None unsetting the key. ``drive``, when given, is called instead of
        ``leaves.run_publish`` (a driver path that spawns the leaf itself); its return
        value is recorded as ``rc`` and its output as ``out``. ``driver-env-changed``
        names any key of the DRIVER's own environment the run changed (none, if the scrub
        stays the leaf's)."""
        dump = self.tmp / f"dump-{d.name}"
        dump.mkdir()
        script = self.tmp / f"leaf-{d.name}.sh"
        script.write_text(_LEAF_SCRIPT.replace("@DUMP@", str(dump))
                          .replace("@PY@", sys.executable) + extra_script, encoding="utf-8")
        script.chmod(0o755)
        # The parent's SSH command and password helper: one that leaves a mark and fails.
        # The leaf must never hold it; and the red leg stays offline because of it.
        helper = self.tmp / f"parent-helper-{d.name}"
        helper_ran = self.tmp / f"parent-helper-ran-{d.name}"
        helper.write_text(f'#!/bin/sh\ntouch "{helper_ran}"\nexit 1\n', encoding="utf-8")
        helper.chmod(0o755)
        cfg.publisher = LeafConfig(mode="command", family=family, argv=[str(script)],
                                   interactive=interactive)
        leaves._invoke = self._orig_invoke
        parent = {**_FORGE_ENV, **_MODEL_ENV,
                  "GIT_SSH_COMMAND": str(helper), "GIT_ASKPASS": str(helper),
                  # An operator's own value must never survive to name the real checkout.
                  "PDCA_TARGET": str(self.target), "PDCA_WORKTREE": str(self.target),
                  "HOME": str(self.home), "XDG_CONFIG_HOME": str(self.home / ".config"),
                  "AN_ORDINARY_SETTING": "ordinary",
                  # Nothing a probe tries may go through a proxy: all of it is local.
                  "NO_PROXY": "127.0.0.1,localhost", "no_proxy": "127.0.0.1,localhost",
                  "PROBE_GH": "1" if _GH_PROBES else None,
                  **(environ or {})}
        with mock.patch.dict(os.environ, {k: v for k, v in parent.items() if v is not None}), \
                self._quiet() as out:
            # Restored by patch.dict on exit: an ``environ`` value of None unsets that key.
            for key in (k for k, v in parent.items() if v is None):
                os.environ.pop(key, None)
            before = dict(os.environ)
            rc = leaves.run_publish(d, cfg) if drive is None else drive()
            # The scrub is the leaf's alone: the driver keeps its own environment, and with
            # it the credential it pushes and opens the draft PR with afterwards.
            changed = sorted(k for k in before.keys() | os.environ.keys()
                             if before.get(k) != os.environ.get(k))
        recorded = {p.name: p.read_text(encoding="utf-8").strip() for p in dump.iterdir()
                    if p.name != "env.json"}
        env_json = dump / "env.json"
        recorded["env.json"] = (env_json.read_text(encoding="utf-8") if env_json.is_file()
                                else "{}")
        recorded["parent-helper-ran"] = "yes" if helper_ran.exists() else "no"
        recorded["rc"], recorded["out"] = str(rc), out.getvalue()
        recorded["driver-env-changed"] = " ".join(changed)
        recorded["parent.json"] = json.dumps({k: v for k, v in parent.items()
                                              if v is not None})
        return recorded

    @staticmethod
    def _env_of(dump: dict[str, str]) -> dict[str, str]:
        return json.loads(dump["env.json"])

    # Never assertIn/NotIn/Equal over the leaf's whole environment: a failure would print
    # all of it, and it holds the REAL environment of whoever runs the suite (a gate log
    # is kept in the bundle). Messages name keys only.
    def _assert_holds_no_forge_key(self, dump: dict[str, str]) -> dict[str, str]:
        """Issue #897 criterion (a): every forge/git variable the parent exported is gone
        or replaced, and the only forge/git keys left are the scrub's own."""
        env = self._env_of(dump)
        inherited = json.loads(dump["parent.json"])
        self.assertTrue(env, "the leaf recorded no environment at all")
        for key in _REMOVED:
            self.assertFalse(key in env, f"{key} reached the leaf (removed, not blanked)")
        for key, value in inherited.items():
            if key.startswith(_FORGE_GROUPS) or key in _FORGE_NAMES:
                self.assertNotEqual(env.get(key), value,
                                    f"{key} arrived with its inherited value")
        for key, value in env.items():
            self.assertFalse("forge-sekret" in value,
                             f"{key} carries a forge/git value the parent exported")
        forge = sorted(k for k in env if k.startswith(_FORGE_GROUPS))
        self.assertEqual(forge, sorted(k for k in _SCRUB if k.startswith(_FORGE_GROUPS)),
                         "forge/git keys other than the scrub's own reached the leaf")
        self.assertEqual(dump["parent-helper-ran"], "no",
                         "the leaf held or ran the parent's SSH command / password helper")
        return env

    def _assert_scrub_in_force(self, dump: dict[str, str]) -> None:
        """Issue #897 criterion (b): what the scrub sets, by what each key does."""
        env = self._env_of(dump)
        self.assertEqual(dump["gh-config-isdir"], "0", "GH_CONFIG_DIR names no directory")
        self.assertEqual(dump["gh-config"], "", "GH_CONFIG_DIR must name an empty directory")
        self.assertEqual(dump["glab-config-isdir"], "0", "GLAB_CONFIG_DIR names no directory")
        self.assertEqual(dump["glab-config"], "", "GLAB_CONFIG_DIR must name an empty directory")
        for which in ("global", "system"):
            self.assertEqual(dump[f"gitconfig-{which}-isfile"], "0",
                             f"GIT_CONFIG_{which.upper()} names no file")
            self.assertEqual(dump[f"gitconfig-{which}-size"], "0",
                             f"GIT_CONFIG_{which.upper()} must name an empty file")
        self.assertEqual(env.get("GIT_CONFIG_COUNT"), "0")
        self.assertFalse(dump["git-config"],
                         f"git still finds {len(dump['git-config'].splitlines())} config "
                         "line(s) (not printed: they may hold a credential)")
        self.assertNotEqual(dump["ssh-rc"], "0", "GIT_SSH_COMMAND must be a command that fails")
        self.assertNotEqual(dump["askpass-rc"], "0", "GIT_ASKPASS must be a command that fails")
        self.assertEqual(env.get("GIT_TERMINAL_PROMPT"), "0")
        # No transport at all — not `file` either.
        for name, (_url, proto) in _TRANSPORTS.items():
            self.assertNotEqual(dump[f"transport-{name}-rc"], "0", f"{name}: git reached it")
            self.assertIn(f"transport '{proto}' not allowed", dump[f"transport-{name}-out"],
                          name)
        self.assertEqual(dump["bus-path"], "absent",
                         "DBUS_SESSION_BUS_ADDRESS must name a session bus that is not there")

    def _assert_grounded_on_the_copy(self, dump: dict[str, str], base: str,
                                     primary: Path, log: str = "the base\nthe base's history",
                                     ) -> None:
        """Issue #897 criterion (f), as the leaf itself sees it."""
        env = self._env_of(dump)
        self.assertTrue(env.get("PDCA_TARGET"), "the leaf was handed no copy")
        self._assert_a_copy_of(env["PDCA_TARGET"], primary)
        self.assertIn("pdca-publish-copy", dump["holder"].split(),
                      "the copy's directory holds no marker")
        self.assertEqual(dump["remote-rc"], "0", dump["remote"])
        self.assertEqual(dump["remote"], "", "`git remote` must print nothing")
        self.assertEqual(dump["log-oneline-rc"], "0", dump["log-oneline"])
        oneline = dump["log-oneline"].splitlines()
        self.assertTrue(base.startswith(oneline[0].split()[0]), dump["log-oneline"])
        self.assertEqual(dump["log"], log)
        self.assertEqual(dump["head"], base)
        self.assertEqual(dump["symbolic-rc"], "1", "the copy must be on a detached HEAD")
        self.assertEqual(dump["diff-stat-rc"], "0", dump["diff-stat"])
        self.assertIn("x.txt", dump["diff-stat"])
        self.assertIn("1 insertion", dump["diff-stat"])
        self.assertEqual(dump["status"], "M x.txt")
        self.assertEqual(dump["staged"], "", "the patch must not be staged")
        self.assertEqual(dump["user-name"], "pdca-publisher")
        self.assertEqual(dump["user-email"], "pdca-publisher@localhost")
        self.assertEqual(dump["gpgsign"], "false")
        self.assertNotEqual(dump["push-rc"], "0", "a bare push has no remote to go to")
        self.assertNotEqual(dump["ssh-push-rc"], "0")
        self.assertIn("not allowed", dump["ssh-push-out"])

    def _assert_gh_not_logged_in(self, dump: dict[str, str]) -> None:
        # gh's own words are not printed: logged in, they name a token or an account.
        self.assertTrue(dump.get("gh-path"), "fixture check: the leaf found no gh to ask")
        self.assertNotEqual(dump["gh-token-rc"], "0", "`gh auth token` found a token")
        self.assertNotEqual(dump["gh-status-rc"], "0", "`gh auth status` reports a login")
        self.assertTrue("not logged" in dump["gh-status"],
                        "`gh auth status` did not say it is not logged in")

    # -- #897 criterion (a): the forge/git keys are removed, not blanked -----------------
    def test_real_spawn_holds_none_of_the_forge_or_git_keys_it_inherits(self) -> None:
        for family, interactive in (("claude", True), ("generic", True), ("generic", False)):
            with self.subTest(family=family, interactive=interactive):
                cfg = self._cfg()
                d = self._publishable(cfg, f"8-{family}-{interactive}".lower())
                dump = self._real_publish(d, cfg, family, interactive=interactive)
                env = self._assert_holds_no_forge_key(dump)
                # Kept, beside them: the parent's ordinary settings, and the handoff
                # contract (an interactive leaf's alone).
                self.assertEqual(env.get("AN_ORDINARY_SETTING"), "ordinary")
                if interactive:
                    self.assertEqual(env.get(handoff.ENV_ROLE), "publisher")
                self.assertEqual(dump["cwd"], str(cfg.root))

    # -- #897 criterion (b): the scrub's own keys are set ------------------------------
    def test_real_spawn_points_gh_glab_and_git_at_nothing(self) -> None:
        for family, interactive in (("claude", True), ("generic", True), ("generic", False)):
            with self.subTest(family=family, interactive=interactive):
                cfg = self._cfg()
                d = self._publishable(cfg, f"9-{family}-{interactive}".lower())
                dump = self._real_publish(d, cfg, family, interactive=interactive)
                self._assert_scrub_in_force(dump)

    # -- #897 criterion (c): model-provider keys and HOME arrive untouched ----------------
    def test_real_spawn_keeps_every_model_provider_key_and_home_byte_for_byte(self) -> None:
        for family, interactive in (("claude", True), ("generic", False)):
            with self.subTest(family=family, interactive=interactive):
                cfg = self._cfg()
                d = self._publishable(cfg, f"10-{family}-{interactive}".lower())
                dump = self._real_publish(d, cfg, family, interactive=interactive)
                env = self._env_of(dump)
                for key, value in {**_MODEL_ENV, "HOME": str(self.home)}.items():
                    self.assertEqual(env.get(key), value, f"{key} did not arrive as is")

    # -- #897 criterion (d): no gh login, from a config file or from the OS keyring -----
    def _gh_outside(self, config: Path, bus: str) -> sp.CompletedProcess:
        """`gh auth token` as the operator's shell would run it — no scrub, no token in
        its environment — with ``config`` as its config directory and ``bus`` as the
        session bus."""
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("GH_", "GITHUB_"))}
        env.update({"GH_CONFIG_DIR": str(config), "DBUS_SESSION_BUS_ADDRESS": bus,
                    "HOME": str(self.home), "XDG_CONFIG_HOME": str(self.home / ".config"),
                    "GH_NO_UPDATE_NOTIFIER": "1"})
        return sp.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=60,
                      env=env)

    def _with_gh_shim(self) -> None:
        hooks = self.root / ".claude" / "hooks"       # a codex publisher gets the gh shim
        hooks.mkdir(parents=True, exist_ok=True)
        shutil.copy2(_HOOK, hooks / "builder_guard.py")

    @unittest.skipUnless(_GH_PROBES and shutil.which("gh"),
                         "needs the real gh (doctor row `gh`), on Linux")
    def test_real_spawn_gh_finds_no_login_in_the_operators_hosts_yml(self) -> None:
        """A token in `hosts.yml` under the parent's own GH_CONFIG_DIR, as `gh auth login`
        leaves it with file storage. Outside the leaf, that gh logs in from it; inside,
        `gh auth token` and `gh auth status` both find no login."""
        self._with_gh_shim()
        token = "gho_pdca_fixture_hosts_yml_T897"
        config = self.tmp / "operator-gh-config"
        config.mkdir()
        (config / "config.yml").write_text('version: "1"\n', encoding="utf-8")
        (config / "hosts.yml").write_text(
            "github.com:\n    users:\n        operator:\n"
            f"            oauth_token: {token}\n    git_protocol: https\n"
            f"    oauth_token: {token}\n    user: operator\n", encoding="utf-8")
        dead_bus = f"unix:path={self.tmp / 'no-bus-here'}"
        # The fixture has to hold the fault: outside the leaf this gh logs in from it.
        outside = self._gh_outside(config, dead_bus)
        self.assertEqual(outside.stdout.strip(), token,
                         "fixture check: gh does not log in from the fixture hosts.yml")
        no_env_token = dict.fromkeys(k for k in _FORGE_ENV if k.startswith(("GH_", "GITHUB_")))
        for family in ("claude", "codex"):
            with self.subTest(family=family):
                cfg = self._cfg()
                d = self._publishable(cfg, f"78-{family}")
                dump = self._real_publish(
                    d, cfg, family,
                    environ={**no_env_token, "GH_CONFIG_DIR": str(config),
                             "DBUS_SESSION_BUS_ADDRESS": dead_bus})
                self.assertFalse(token in dump.get("gh-token", ""),
                                 "gh in the leaf read the login from hosts.yml")
                self._assert_gh_not_logged_in(dump)
                self._assert_holds_no_forge_key(dump)
        self.assertEqual((config / "hosts.yml").read_text(encoding="utf-8").count(token), 2,
                         "the operator's hosts.yml was changed")

    @unittest.skipUnless(_GH_PROBES and shutil.which("gh"),
                         "needs the real gh (doctor row `gh`), on Linux")
    def test_real_spawn_gh_finds_no_login_in_the_os_keyring_either(self) -> None:
        """Where `gh auth login` keeps the token in the OS keyring, `hosts.yml` holds none,
        and an empty GH_CONFIG_DIR does not log gh out: with no token in its environment
        or config, gh asks the Secret Service on the session bus. Here that bus is a fake
        one (no real keyring is touched) holding a gh login. The real gh outside the leaf
        first shows it logs in from there with no token in its environment and an empty
        config; inside the leaf, the same gh must find no login at all, and must not even
        reach the bus."""
        self._with_gh_shim()
        token = "gho_pdca_fixture_keyring_login_T897"
        bus = _FakeSessionBus(self.tmp / "session-bus", token)
        self.addCleanup(bus.close)
        # The operator's gh config as `gh auth login` leaves it with the keyring: the
        # account is named, its token is not.
        operator_config = self.tmp / "operator-gh-config"
        operator_config.mkdir()
        (operator_config / "config.yml").write_text('version: "1"\n', encoding="utf-8")
        (operator_config / "hosts.yml").write_text(
            "github.com:\n    git_protocol: https\n    users:\n        operator:\n"
            "    user: operator\n", encoding="utf-8")
        empty_config = self.tmp / "empty-gh-config"
        empty_config.mkdir()
        # The fixture has to hold the fault: outside the leaf, with no token in its
        # environment, this gh logs in from the keyring — with the operator's config, and
        # with an empty config directory alike.
        for config in (operator_config, empty_config):
            outside = self._gh_outside(config, bus.address)
            self.assertEqual(outside.stdout.strip(), token,
                             f"fixture check: gh with {config.name} does not log in from "
                             "the fake keyring")
        no_env_token = dict.fromkeys(k for k in _FORGE_ENV if k.startswith(("GH_", "GITHUB_")))
        for family in ("claude", "codex"):
            with self.subTest(family=family):
                before = bus.connections
                cfg = self._cfg()
                d = self._publishable(cfg, f"79-{family}")
                dump = self._real_publish(
                    d, cfg, family,
                    environ={**no_env_token, "GH_CONFIG_DIR": str(operator_config),
                             "DBUS_SESSION_BUS_ADDRESS": bus.address})
                self.assertFalse(token in dump.get("gh-token", ""),
                                 "gh in the leaf read the login from the OS keyring")
                self._assert_gh_not_logged_in(dump)
                self.assertEqual(bus.connections, before,
                                 f"the leaf reached the session bus: {bus.calls}")
                self._assert_holds_no_forge_key(dump)

    def test_real_spawn_of_a_non_claude_publisher_keeps_the_gh_shim(self) -> None:
        self._with_gh_shim()
        cfg = self._cfg()
        d = self._publishable(cfg, "91")
        dump = self._real_publish(d, cfg, "codex")
        env = self._assert_holds_no_forge_key(dump)
        self._assert_grounded_on_the_copy(dump, self.base, self.target)
        argv = dump["argv"].splitlines()
        self.assertEqual(argv[argv.index("--add-dir") + 1], env["PDCA_TARGET"])
        if shutil.which("gh"):
            # The shim is first on PATH and still reaches the real gh, which is only
            # unauthenticated.
            shim_dir = env["PATH"].split(os.pathsep)[0]
            self.assertEqual(dump["gh-path"], str(Path(shim_dir) / "gh"))
            if _GH_PROBES:
                self._assert_gh_not_logged_in(dump)

    # -- #897 criterion (e): no git transport — not a local path, not the network ---------
    def test_real_spawn_cannot_push_into_the_real_checkout_by_its_path(self) -> None:
        # `git remote` is empty in the copy, but `git push <checkout> HEAD:<ref>` needs no
        # remote: it would write the human's branches, or refs/remotes/origin/*, in the
        # very tree `publish` later commits from. Every ref there must be left as it was.
        # No GIT_DIR here: with one inherited, the unfixed leaf's git would fail for that
        # reason alone, and this cell must go red for the push itself.
        cfg = self._cfg()
        d = self._publishable(cfg, "88")
        refs = ("for-each-ref", "--format=%(refname) %(objectname)")
        before = self._git(self.target, *refs)
        dump = self._real_publish(d, cfg, "claude",
                                  environ={"GIT_DIR": None,
                                           "PROBE_PRIMARY": str(self.target)})
        # The fixture holds the fault: allow local paths, and this very push would land.
        self.assertEqual(dump.get("path-push-control-rc"), "0",
                         "fixture check: with `file` allowed, the leaf's git must reach the "
                         f"checkout, but it said: {dump.get('path-push-control-out')}")
        for leg in ("path-push", "file-url-push"):
            self.assertNotEqual(dump[f"{leg}-rc"], "0",
                                f"{leg}: the leaf pushed into the real checkout")
            self.assertIn("transport 'file' not allowed", dump[f"{leg}-out"], leg)
        after = self._git(self.target, *refs)
        self.assertNotIn("injected", after, "the leaf wrote a ref into the real checkout")
        self.assertEqual(after, before)
        self._assert_grounded_on_the_copy(dump, self.base, self.target)

    def test_real_spawn_git_cannot_log_in_from_a_netrc_under_the_home_it_keeps(self) -> None:
        # HOME stays, for the model CLI's own login, and git's HTTP layer reads $HOME/.netrc
        # with no config involved. A real server, so a request git sends is there to see.
        seen: list[str] = []

        class Recorder(http.server.BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                seen.append(self.headers.get("Authorization", ""))
                self.send_response(401)
                self.send_header("WWW-Authenticate", 'Basic realm="x"')
                self.send_header("Content-Length", "0")
                self.end_headers()

            def log_message(self, *args) -> None:
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Recorder)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        url = f"http://127.0.0.1:{server.server_address[1]}/o/r.git"
        (self.home / ".netrc").write_text(
            "machine 127.0.0.1 login operator password forge-sekret-netrc\n", encoding="utf-8")
        (self.home / ".netrc").chmod(0o600)
        direct = {"HOME": str(self.home), "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"}
        # The fixture has to hold the fault: this git, with no config at all, logs in from it.
        sp.run(["git", "ls-remote", url], capture_output=True, timeout=60,
               env={**os.environ, **direct, "GIT_TERMINAL_PROMPT": "0",
                    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull})
        self.assertTrue(any(header.startswith("Basic ") for header in seen),
                        "fixture check: this git sent no login from .netrc")
        seen.clear()

        cfg = self._cfg()
        d = self._publishable(cfg, "95")
        dump = self._real_publish(d, cfg, "claude", environ={"PROBE_URL": url})
        self.assertEqual(seen, [], "git reached the server the leaf must not be able to log in to")
        self.assertNotEqual(dump["probe-rc"], "0")
        self.assertIn("transport 'http' not allowed", dump["probe-out"])
        self._assert_holds_no_forge_key(dump)

    # -- #897 criterion (f): the copy, as the leaf sees it -------------------------------
    def test_real_spawn_is_grounded_on_a_no_remote_copy(self) -> None:
        for family, interactive in (("claude", True), ("generic", True), ("generic", False)):
            with self.subTest(family=family, interactive=interactive):
                cfg = self._cfg()
                name = f"real-{family}-{interactive}".lower()
                repo = self._checkout(name)
                base = self._git(repo, "rev-parse", "HEAD")
                d = self._publishable(cfg, f"11-{name}", f"org/{name} @ main")
                dump = self._real_publish(d, cfg, family, interactive=interactive)
                self._assert_grounded_on_the_copy(dump, base, repo)
                env = self._env_of(dump)
                argv = dump["argv"].splitlines()
                self.assertNotIn(str(repo), argv)
                if family == "claude":
                    self.assertEqual(argv[argv.index("--add-dir") + 1], env["PDCA_TARGET"])
                else:
                    self.assertNotIn("--add-dir", argv)
                # The real checkout is only read.
                self.assertEqual(self._git(repo, "remote"), "origin")
                self.assertEqual(self._git(repo, "status", "--porcelain"), "")
                self.assertEqual(self._siblings_named(f"{name}.pdca-publish-"), [])

    def test_real_spawn_diff_stat_lists_the_files_a_patch_adds_or_renames(self) -> None:
        # What the leaf itself sees: `git -C "$PDCA_TARGET" diff --stat` must name the file
        # a fix adds (its regression test) and a rename's new name, beside the edit — and
        # the base stays HEAD, nothing committed.
        for n, (patch, paths) in enumerate(((_ADD_PATCH, ("x.txt", "tests/test_new.py")),
                                            (_RENAME_PATCH, ("x.txt", "y.txt")))):
            with self.subTest(paths=paths):
                cfg = self._cfg()
                d = self._bundle(cfg, f"87-{n}", patch=patch)
                dump = self._real_publish(d, cfg, "claude")
                self.assertTrue(dump.get("diff-stat"), "the leaf had no copy to run git in")
                for path in paths:
                    self.assertIn(path, dump["diff-stat"],
                                  f"the leaf's `git diff --stat` does not show {path}")
                self.assertEqual(dump["head"], self.base, "the patch must not be committed")
                self.assertEqual(dump["log"], "the base\nthe base's history")

    def test_real_spawn_with_no_copy_drops_an_inherited_pdca_target(self) -> None:
        cfg = self._cfg()
        for iid, target in (("90", "org/repo @ gone"),      # the base does not resolve
                            ("89", "org/absent @ main")):   # no checkout on this disk
            with self.subTest(target=target):
                d = self._publishable(cfg, iid, target)
                dump = self._real_publish(d, cfg, "claude")
                env = self._assert_holds_no_forge_key(dump)
                self.assertFalse("PDCA_TARGET" in env, "an inherited PDCA_TARGET survived")
                self.assertNotIn("--add-dir", dump["argv"].splitlines())
                self.assertFalse("remote" in dump, "the leaf had a target to run git in")

    def test_the_real_checkout_is_not_touched_by_a_real_spawn(self) -> None:
        cfg = self._cfg()
        d = self._publishable(cfg, "93")
        self._unrelated_branch(self.target)
        before = self._git(self.target, "rev-parse", "HEAD")
        dump = self._real_publish(d, cfg, "claude")
        self._assert_grounded_on_the_copy(dump, self.base, self.target)
        self.assertEqual(self._git(self.target, "rev-parse", "HEAD"), before)
        self.assertEqual(self._git(self.target, "status", "--porcelain"), "")
        self.assertEqual(self._git(self.target, "remote"), "origin")
        self.assertEqual(self._siblings_named("repo.pdca-publish-"), [])

    # -- #897 criterion (g): a shallow primary still gets its copy ------------------------
    def test_real_spawn_of_a_shallow_primary_is_grounded_at_the_resolved_commit(self) -> None:
        """`git clone --depth 1`, then upstream moved on and the checkout fetched it:
        origin/main is past the local main. A clone of a shallow repository carries its
        branches, not that commit; the copy must still be at it, grafted where the
        primary is, and nothing deepened."""
        upstream = self._checkout("shallow-upstream")
        primary = self.tmp / "shallow"
        sp.run(["git", "clone", "-q", "--depth", "1", f"file://{upstream}", str(primary)],
               check=True, capture_output=True)
        moved = self._commit(upstream, "moved\n", "upstream moved on", name="y.txt")
        self._git(primary, "fetch", "-q", "origin")
        # Fixture check: shallow, and origin/main is a commit the local branch is not.
        self.assertEqual(self._git(primary, "rev-parse", "--is-shallow-repository"), "true")
        self.assertEqual(self._git(primary, "rev-parse", "origin/main"), moved)
        self.assertNotEqual(self._git(primary, "rev-parse", "main"), moved)
        graft = (primary / ".git" / "shallow").read_text(encoding="utf-8")
        cfg = self._cfg()
        d = self._publishable(cfg, "76", "org/shallow @ main")
        dump = self._real_publish(d, cfg, "claude",
                                  environ={"PDCA_TARGET": None, "PDCA_WORKTREE": None})
        self.assertTrue(dump.get("head"), "a shallow primary got no copy at all")
        self._assert_grounded_on_the_copy(dump, moved, primary,
                                          log="upstream moved on\nthe base")
        self.assertEqual((primary / ".git" / "shallow").read_text(encoding="utf-8"), graft,
                         "the primary was deepened")
        self.assertEqual(self._git(primary, "remote"), "origin")

    # -- #897 criterion (h): the driver still publishes ----------------------------------
    def test_the_driver_still_pushes_and_opens_the_pr_after_a_scrubbed_leaf(self) -> None:
        """The issue's "done when": the leaf's process has no `gh` auth and no
        push-capable remote, and the draft PR is still opened — by the driver, with the
        driver's credential. The host (`gh`) is a recording stand-in on PATH; the push goes
        to a real local bare origin; everything between is production."""
        origin = self.tmp / "pushable-origin.git"
        sp.run(["git", "init", "-q", "--bare", str(origin)], check=True, capture_output=True)
        repo = self._checkout("pushable")
        base = self._git(repo, "rev-parse", "HEAD")
        self._git(repo, "remote", "set-url", "origin", str(origin))
        self._git(repo, "push", "-q", "origin", "main")
        self._git(repo, "fetch", "-q", "origin")
        for key, value in (("user.name", "Driver"), ("user.email", "driver@example.com"),
                           ("commit.gpgsign", "false")):
            self._git(repo, "config", key, value)
        cfg = self._cfg(checkouts={"org/pushable": str(repo)})
        d = self._frozen(cfg, "99", "org/pushable @ main")
        (d / "patch.diff").write_text(_PATCH, encoding="utf-8")
        # The host CLI: records who called it (the leaf, which carries the handoff role,
        # or the driver) with which token, and answers `pr create`.
        bin_dir = self.tmp / "host-bin"
        bin_dir.mkdir()
        calls = self.tmp / "gh-calls"
        (bin_dir / "gh").write_text(
            "#!/bin/sh\n"
            f'printf \'%s|%s|%s\\n\' "${{PDCA_HANDOFF_ROLE:-driver}}" "${{GH_TOKEN:-}}" '
            f'"$*" >> "{calls}"\n'
            'if [ "$1 $2" = "pr create" ]; then\n'
            '  echo https://example.invalid/org/pushable/pull/7; exit 0\nfi\n'
            "exit 1\n", encoding="utf-8")
        (bin_dir / "gh").chmod(0o755)
        # The leaf writes the two texts, then records what it holds.
        texts = (f'printf \'Fix the thing\\n\\nBody.\\n\' > "{d}/commit-msg.txt"\n'
                 f'printf \'## Summary\\n**User impact:** x.\\n\' > "{d}/pr-description.md"\n')
        path = f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}"

        def drive() -> int:
            with _fds_to(self.tmp / "driver-output"):   # publish's git steps print
                return publish.publish(cfg, "99", by="T", today="2026-11-09")

        # The driver's own git must run against the checkout, so no inherited GIT_DIR here.
        # The leaf asks gh on every host: this gh is the recording stand-in.
        dump = self._real_publish(d, cfg, "claude",
                                  environ={"PATH": path, "GIT_DIR": None, "PROBE_GH": "1",
                                           "PDCA_TARGET": None, "PDCA_WORKTREE": None},
                                  extra_script=texts, drive=drive)
        self.assertEqual(dump["rc"], "0", dump["out"])
        # The leaf: no forge key, no remote in its copy, and its gh saw no token.
        self._assert_holds_no_forge_key(dump)
        self._assert_grounded_on_the_copy(dump, base, repo)
        lines = calls.read_text(encoding="utf-8").splitlines()
        leaf_calls = [line for line in lines if line.startswith("publisher|")]
        self.assertTrue(leaf_calls, "fixture check: the leaf never ran gh")
        for line in leaf_calls:
            self.assertTrue(line.startswith("publisher||"), "the leaf's gh held a token")
        # The driver: pushed the branch to the real origin, and opened the draft PR holding
        # its own credential — still there, because the scrub never touched the driver's
        # own environment, only the leaf's.
        creates = [line for line in lines if "|pr create --draft" in line]
        self.assertEqual(len(creates), 1, lines)
        self.assertTrue(creates[0].startswith("driver|forge-sekret-gh|"),
                        "the draft PR was not opened by the driver with its own token")
        self.assertEqual(dump["driver-env-changed"], "",
                         "the publisher spawn changed the driver's own environment")
        heads = sp.run(["git", "-C", str(origin), "for-each-ref", "--format=%(refname)",
                        "refs/heads"], capture_output=True, text=True, check=True).stdout
        self.assertIn("refs/heads/fix/99-slug-99", heads)
        pushed = sp.run(["git", "-C", str(origin), "log", "-1", "--format=%s",
                         "refs/heads/fix/99-slug-99"],
                        capture_output=True, text=True, check=True).stdout.strip()
        self.assertEqual(pushed, "Fix the thing", "the commit is not built from the texts")
        record = json.loads((d / "publish.json").read_text(encoding="utf-8"))
        self.assertEqual(record["pr_url"], "https://example.invalid/org/pushable/pull/7")

    # -- under the scrub, what the leaf needs still works: /handoff ----------------------
    def test_real_spawn_handoff_still_passes_under_the_scrub(self) -> None:
        """The session's own exit-contract check: the rendered `/handoff <id>` command
        runs `python3 .claude/hooks/handoff_guard.py --check <id>` from the project root,
        inside the leaf, so in its scrubbed environment. That very hook, in a real spawn,
        must still pass and record the pass where the driver's reap reads it."""
        hooks = self.root / ".claude" / "hooks"
        hooks.mkdir(parents=True)
        shutil.copy2(_HANDOFF_HOOK, hooks / "handoff_guard.py")
        # The hook imports the harness from `<root>/src` and reads `<root>/pdca.toml`.
        (self.root / "src").symlink_to(_SRC, target_is_directory=True)
        (self.root / "pdca.toml").write_text(
            '[leaves.publisher]\nmode = "command"\ninteractive = true\n', encoding="utf-8")
        cfg = self._cfg()
        d = self._publishable(cfg, "86")
        texts = (f'printf \'Fix the thing (#86)\\n\\nBody.\\n\' > "{d}/commit-msg.txt"\n'
                 f'printf \'## Summary\\n**User impact:** x.\\n\\nFixes #86\\n\' '
                 f'> "{d}/pr-description.md"\n'
                 f'"{sys.executable}" .claude/hooks/handoff_guard.py --check {d.name} '
                 '> "$d/handoff-out" 2>&1; echo $? > "$d/handoff-rc"\n'
                 'cat "$PDCA_HANDOFF_STATE" > "$d/handoff-state" 2>&1\n')
        dump = self._real_publish(d, cfg, "claude", extra_script=texts,
                                  environ={"CLAUDE_PROJECT_DIR": str(self.root),
                                           "PDCA_BUNDLE_ROOT": None})
        self._assert_holds_no_forge_key(dump)
        self.assertEqual(dump["handoff-rc"], "0", dump["handoff-out"])
        self.assertIn(f"handoff(publisher) {d.name}: PASS", dump["handoff-out"])
        self.assertEqual(json.loads(dump["handoff-state"])["passed"], [d.name])
        # And the driver's reap, re-reading the two texts, finds nothing unmet.
        self.assertNotIn("handoff:", dump["out"])

    # -- the copy never outlives the publish: Ctrl-C, or a driver killed outright -------
    def _sigint_is_ctrl_c(self) -> None:
        """For this test, SIGINT to this process raises KeyboardInterrupt, as Ctrl-C does
        in a terminal, whatever handler the runner installed."""
        previous = signal.signal(signal.SIGINT, signal.default_int_handler)
        self.addCleanup(signal.signal, signal.SIGINT, previous)

    @staticmethod
    def _dead_pid() -> int:
        """A pid that provably no longer exists (a reaped child)."""
        p = sp.Popen(["true"])
        p.wait()
        return p.pid

    def test_ctrl_c_while_the_copy_is_built_leaves_nothing_beside_the_checkout(self) -> None:
        """Ctrl-C while the driver builds the copy: a real SIGINT to this process, sent by
        a `git` wrapper first on PATH once the clone, the checkout or the apply has done
        its work on disk, and the wrapper then keeps running, as a slow step does. The
        interrupt still stops the publish, no leaf is spawned, and no half-built copy is
        left beside the checkout."""
        self._sigint_is_ctrl_c()
        real_git = shutil.which("git")
        cfg = self._cfg(publisher=_CLAUDE)
        for n, step in enumerate(("clone", "checkout", "apply")):
            with self.subTest(step=step):
                bin_dir = self.tmp / f"git-interrupting-{step}"
                bin_dir.mkdir()
                fired = self.tmp / f"interrupted-{step}"
                (bin_dir / "git").write_text(
                    "#!/bin/sh\n"
                    f'if [ "$1" = {step} ]; then\n'
                    f'  "{real_git}" "$@"\n'
                    f'  : > "{fired}"\n'
                    '  kill -INT "$PPID"\n'
                    "  exec sleep 30\n"
                    "fi\n"
                    f'exec "{real_git}" "$@"\n', encoding="utf-8")
                (bin_dir / "git").chmod(0o755)
                d = self._publishable(cfg, f"83-{n}")
                path = f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}"
                with mock.patch.dict(os.environ, {"PATH": path}), self._quiet(), \
                        self.assertRaises(KeyboardInterrupt, msg="Ctrl-C did not stop it"):
                    leaves.run_publish(d, cfg)
                self.assertTrue(fired.exists(), f"fixture check: the {step} never ran")
                self.assertEqual(self._siblings_named("repo.pdca-publish-"), [],
                                 f"Ctrl-C during the {step} left a copy beside the checkout")
                self.assertEqual(self.captured, [], "a leaf was spawned after Ctrl-C")

    def test_ctrl_c_during_the_session_still_removes_the_copy(self) -> None:
        """The session itself Ctrl-C'd: the leaf (a real spawn) records what it holds,
        sends SIGINT to the driver and keeps running. The copy goes with the session."""
        self._sigint_is_ctrl_c()
        cfg = self._cfg()
        d = self._publishable(cfg, "82")

        def drive() -> str:
            try:
                leaves.run_publish(d, cfg)
            except KeyboardInterrupt:
                return "interrupted"
            return "finished"

        dump = self._real_publish(d, cfg, "claude", drive=drive,
                                  extra_script='kill -INT "$PPID"\nexec sleep 30\n')
        self.assertEqual(dump["rc"], "interrupted", "Ctrl-C did not stop the publish")
        # Grounded on the copy while it ran, and the copy is gone now.
        self._assert_grounded_on_the_copy(dump, self.base, self.target)
        self.assertEqual(self._siblings_named("repo.pdca-publish-"), [])

    def test_sweep_removes_a_killed_publishs_copy_and_never_a_live_ones(self) -> None:
        """A driver killed outright while its leaf runs (SIGKILL; a closed terminal ends it
        the same way) runs no cleanup, so its copy stays beside the checkout. The footprint
        sweep removes it once that driver is gone, and never while it lives: another
        process's publisher may still be citing from it. Nor does it remove what it cannot
        prove is a copy. The driver is the real `run_publish` in a process of its own; its
        leaf reports the copy, then waits for the driver to go."""
        ready = self.tmp / "leaf-ready"
        leaf = self.tmp / "waiting-leaf.sh"
        leaf.write_text(
            "#!/bin/sh\n"
            f'printf \'%s\\n\' "${{PDCA_TARGET:-}}" > "{ready}.part"\n'
            f'mv "{ready}.part" "{ready}"\n'
            'while kill -0 "$PPID" 2> /dev/null; do sleep 1; done\n', encoding="utf-8")
        leaf.chmod(0o755)
        cfg = self._cfg(publisher=LeafConfig(mode="command", family="claude",
                                             argv=[str(leaf)], interactive=True))
        d = self._publishable(cfg, "81")
        pickled = self.tmp / "driver-cfg.pickle"
        pickled.write_bytes(pickle.dumps(cfg))
        scratch = self.tmp / "driver-tmp"            # its temp files go with the fixture
        scratch.mkdir()
        driver = sp.Popen([sys.executable, "-c", _DRIVER, str(pickled), str(d)],
                          env={**os.environ, "PYTHONPATH": str(_SRC), "TMPDIR": str(scratch)},
                          stdin=sp.DEVNULL, stdout=sp.DEVNULL, stderr=sp.DEVNULL)
        self.addCleanup(driver.wait)
        self.addCleanup(driver.kill)
        deadline = time.monotonic() + 120
        while not ready.exists():
            self.assertIsNone(driver.poll(), "the driver ended before its leaf started")
            self.assertLess(time.monotonic(), deadline, "the driver never started its leaf")
            time.sleep(0.05)
        target = ready.read_text(encoding="utf-8").strip()
        self.assertTrue(target, "the leaf was handed no copy")
        copy = Path(target)
        holder = copy.parent                         # the copy's own directory
        self.assertNotEqual(copy, self.target)
        self.assertEqual(holder.parent, self.target.parent)
        self.assertTrue(holder.name.startswith(f"repo.pdca-publish-{driver.pid}-"),
                        holder.name)
        self.assertTrue(copy.is_dir(), "the leaf's copy is not on disk while it runs")

        lines = sweep.sweep(cfg, [d])
        self.assertTrue(copy.is_dir(), "the sweep removed the copy of a live publisher")
        self.assertTrue(any("owner process still alive" in ln for ln in lines), lines)

        driver.kill()
        driver.wait(timeout=60)
        self.assertTrue(copy.is_dir(), "fixture check: the killed driver left no copy")
        # Named like a copy of a dead driver, but not provably one: a clone with no
        # marker, and a symlink to the real checkout.
        dead = self._dead_pid()
        stranger = self.tmp / f"repo.pdca-publish-{dead}-someones"
        sp.run(["git", "init", "-q", str(stranger)], check=True, capture_output=True)
        (stranger / "precious.txt").write_text("someone's work\n", encoding="utf-8")
        alias = self.tmp / f"repo.pdca-publish-{dead}-alias"
        alias.symlink_to(self.target, target_is_directory=True)
        # Empty, as a driver killed between creating the directory and marking it leaves
        # it: nothing in it to lose, so a dead driver's goes. A live one's is mid-build.
        emptied = self.tmp / f"repo.pdca-publish-{dead}-empty"
        emptied.mkdir()
        building = self.tmp / f"repo.pdca-publish-{os.getpid()}-building"
        building.mkdir()

        lines = sweep.sweep(cfg, [d], dry_run=True)
        self.assertTrue(copy.is_dir(), "a dry run removed the copy")
        self.assertTrue(any("would remove 2 orphaned publisher" in ln for ln in lines), lines)
        lines = sweep.sweep(cfg, [d])
        self.assertFalse(holder.exists(), "the sweep left the copy of a killed driver")
        self.assertFalse(emptied.exists(), "the sweep left a dead driver's empty directory")
        self.assertTrue(building.is_dir(), "the sweep removed a live driver's directory")
        self.assertTrue((stranger / "precious.txt").is_file(), "the sweep removed a stranger")
        self.assertTrue(alias.is_symlink())
        self.assertEqual(sum("not ours to remove" in ln for ln in lines), 2, lines)
        self.assertTrue(any("left 1 publisher copy tree(s)" in ln for ln in lines), lines)
        # The real checkout is untouched.
        self.assertEqual(self._git(self.target, "rev-parse", "HEAD"), self.base)
        self.assertEqual(self._git(self.target, "status", "--porcelain"), "")
        self.assertEqual(self._git(self.target, "remote"), "origin")

    def test_sweep_removes_a_copy_whose_driver_was_killed_during_the_clone(self) -> None:
        """A driver killed outright while its `git clone` still runs gets no further: it
        writes nothing after the clone. What it leaves must still be provably the
        harness's, so the sweep can remove it. The driver is the real `run_publish` in a
        process of its own; a `git` wrapper first on its PATH runs the real clone, then
        holds the step open (a slow clone) until the driver is gone."""
        real_git = shutil.which("git")
        bin_dir = self.tmp / "git-slow-clone"
        bin_dir.mkdir()
        cloning, wrapper_done = self.tmp / "cloning", self.tmp / "clone-wrapper-done"
        (bin_dir / "git").write_text(
            "#!/bin/sh\n"
            'if [ "$1" = clone ]; then\n'
            f'  "{real_git}" "$@"\n'
            f'  : > "{cloning}"\n'
            '  while kill -0 "$PPID" 2> /dev/null; do sleep 0.1; done\n'
            f'  : > "{wrapper_done}"\n'
            "  exit 1\n"
            "fi\n"
            f'exec "{real_git}" "$@"\n', encoding="utf-8")
        (bin_dir / "git").chmod(0o755)
        spawned = self.tmp / "leaf-spawned"
        leaf = self.tmp / "recording-leaf.sh"
        leaf.write_text(f'#!/bin/sh\n: > "{spawned}"\n', encoding="utf-8")
        leaf.chmod(0o755)
        cfg = self._cfg(publisher=LeafConfig(mode="command", family="claude",
                                             argv=[str(leaf)], interactive=True))
        d = self._publishable(cfg, "80")
        pickled = self.tmp / "driver-cfg.pickle"
        pickled.write_bytes(pickle.dumps(cfg))
        scratch = self.tmp / "driver-tmp"
        scratch.mkdir()
        driver = sp.Popen([sys.executable, "-c", _DRIVER, str(pickled), str(d)],
                          env={**os.environ, "PYTHONPATH": str(_SRC), "TMPDIR": str(scratch),
                               "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}"},
                          stdin=sp.DEVNULL, stdout=sp.DEVNULL, stderr=sp.DEVNULL)
        self.addCleanup(driver.wait)
        self.addCleanup(driver.kill)
        deadline = time.monotonic() + 120
        while not cloning.exists():
            self.assertIsNone(driver.poll(), "the driver ended before its clone")
            self.assertLess(time.monotonic(), deadline, "the driver never started the clone")
            time.sleep(0.05)
        driver.kill()
        driver.wait(timeout=60)
        while not wrapper_done.exists():                  # the clone step has let go too
            self.assertLess(time.monotonic(), deadline, "the clone step outlived its driver")
            time.sleep(0.05)
        left = self._siblings_named("repo.pdca-publish-")
        self.assertEqual(len(left), 1, f"fixture check: the killed driver left {left}")
        self.assertTrue(any((self.tmp / left[0]).rglob("HEAD")),
                        "fixture check: the clone never wrote anything")
        self.assertFalse(spawned.exists(), "fixture check: the driver got as far as the leaf")

        lines = sweep.sweep(cfg, [d], dry_run=True)
        self.assertTrue(any("would remove 1 orphaned publisher" in ln for ln in lines), lines)
        lines = sweep.sweep(cfg, [d])
        self.assertEqual(self._siblings_named("repo.pdca-publish-"), [],
                         f"the sweep left the copy of a driver killed mid-clone: {lines}")
        self.assertFalse(any("not ours to remove" in ln for ln in lines), lines)
        # The real checkout is untouched.
        self.assertEqual(self._git(self.target, "rev-parse", "HEAD"), self.base)
        self.assertEqual(self._git(self.target, "status", "--porcelain"), "")
        self.assertEqual(self._git(self.target, "remote"), "origin")

    def test_signoff_batch_admits_each_targets_checkout_once(self) -> None:
        cfg = self._cfg(signoff=_CLAUDE)
        bundles = [self._bundle(cfg, "4"),
                   self._bundle(cfg, "5", "org/other @ main"),
                   self._bundle(cfg, "6")]                       # same target as issue_4
        with self._quiet():
            leaves.run_signoff_batch(cfg, bundles)
        self.assertEqual(len(self.captured), 1, "one seeded session over the whole batch")
        self.assertEqual(self._admitted(), [str(self.target), str(self.other)])

    def test_act_admits_the_reviewed_bundles_checkouts_once(self) -> None:
        cfg = self._cfg(act=_CLAUDE)
        cfg.act_cadence = 1
        self._frozen(cfg, "7")
        self._frozen(cfg, "8", "org/other @ main")
        self._frozen(cfg, "9")                                   # same target as issue_7
        with self._quiet():
            leaves.run_act(cfg, "2026-08-16")
        self.assertEqual(len(self.captured), 1)
        self.assertEqual(self._admitted(), [str(self.target), str(self.other)])

    # -- (vii) the plan-advisory revision pass, a seventh bundle-scoped spawn (#550) ----
    def test_plan_revision_admits_the_bundles_checkouts(self) -> None:
        cfg = self._cfg(planner=_CLAUDE, plan_advisory_leaves=[_PLAN_REVIEWER])
        d = self._bundle(cfg, "50")                     # default target → self.target
        with self._quiet():
            leaves.run_plan_advisory_batch(cfg, [d])
        self.assertEqual(len(self.captured), 1, "one revision spawn over the reviewed bundle")
        self.assertEqual(self._admitted(), [str(self.target)])
        self.assertEqual(self.captured[0]["workdir"], cfg.root)          # (vi) cwd unmoved
        # (vi) the prompt itself must not move — only the admission argv is new.
        self.assertEqual(self.captured[0]["prompt"], leaves._plan_revision_prompt(cfg, [d]))

    def test_plan_revision_admits_nothing_when_its_bundles_checkout_is_absent(self) -> None:
        # Mirrors test_a_bundle_scoped_session_never_widens_to_the_known_targets: the
        # fixture's known-target set is proven non-empty first (through the one leaf that
        # may use it, Plan), so the revision's negative means something rather than passing
        # for the wrong reason — the revision session already has a bundle and must never
        # fall back to `[publisher.checkouts]` / other briefs' targets (leaves.py:830-841).
        cfg = self._cfg(planner=_CLAUDE, plan_advisory_leaves=[_PLAN_REVIEWER],
                        checkouts={"org/repo": str(self.target)})
        with self._quiet():
            leaves.do_plan(self._unplanned(cfg, "51"), cfg)
        self.assertEqual(self._admitted(0), [str(self.target)],
                         "fixture check: this instance HAS a known target, so a leaf "
                         "falling back would visibly admit it")
        d = self._bundle(cfg, "52", "org/absent @ main")   # named, but not checked out here
        with self._quiet():
            leaves.run_plan_advisory_batch(cfg, [d])
        self.assertEqual(len(self.captured), 2)
        self._admits_nothing(
            1, "the revision spawn admitted the instance's known targets for a bundle "
               "whose own checkout is absent — a session that already has a bundle must "
               "never widen to the instance's other targets")

    def test_plan_revision_generic_family_planner_spawns_with_no_admission(self) -> None:
        cfg = self._cfg(planner=_GENERIC, plan_advisory_leaves=[_PLAN_REVIEWER])
        d = self._bundle(cfg, "53")
        with self._quiet():
            leaves.run_plan_advisory_batch(cfg, [d])
        self._admits_nothing(
            0, "spawn faked a grant for a family that has no grounding flag")
        self.assertEqual(self.captured[0]["workdir"], cfg.root)

    # -- (ii) the pre-brief fallback: PLAN's, and only Plan's --------------------
    def test_plan_admits_the_instances_known_targets(self) -> None:
        # do_plan runs on an UNPLANNED bundle — there is no brief to resolve, which is
        # the whole point of the beat. The set is what the instance already names:
        # [publisher.checkouts] first, then what its existing briefs resolve to.
        cfg = self._cfg(planner=_CLAUDE, checkouts={"org/repo": str(self.target)})
        self._bundle(cfg, "20", "org/other @ main")
        with self._quiet():
            leaves.do_plan(self._unplanned(cfg, "21"), cfg)
        self.assertEqual(len(self.captured), 1)
        self.assertEqual(self._admitted(), [str(self.target), str(self.other)])
        self.assertEqual(self.captured[0]["workdir"], cfg.root)

    def test_plan_batch_admits_the_instances_known_targets(self) -> None:
        # `do_plan_batch`'s CSV/default path picks its ids MID-session, so not even a
        # bundle list exists to resolve from; an id-seeded batch is UNPLANNED for the
        # same reason. Both land on the same known-target set.
        cfg = self._cfg(planner=_CLAUDE)
        self._bundle(cfg, "22", "org/other @ main")
        self._unplanned(cfg, "23")
        with self._quiet():
            leaves.do_plan_batch(cfg, ids=["23"])
            leaves.do_plan_batch(cfg, csv="issues.csv")
        self.assertEqual(len(self.captured), 2)
        self.assertEqual(self._admitted(0), [str(self.other)])
        self.assertEqual(self._admitted(1), [str(self.other)])

    def test_an_archived_brief_still_names_a_known_target(self) -> None:
        # `results/completed/issue_*` is the archive convention (config.py:496-512): a
        # brief there is an existing brief, so its checkout is a known target too.
        cfg = self._cfg(planner=_CLAUDE)
        archived = cfg.bundle_root / "completed" / "issue_24"
        archived.mkdir(parents=True)
        (archived / "brief.md").write_text(
            "- **Slug:** s\n- **Repo + branch target:** org/other @ main\n", encoding="utf-8")
        with self._quiet():
            leaves.do_plan(self._unplanned(cfg, "25"), cfg)
        self.assertEqual(self._admitted(), [str(self.other)])

    def test_nothing_known_admits_nothing(self) -> None:
        # No config, no briefs, nothing on disk to point at: the set is empty rather
        # than guessed — no tracker-URL derivation, no parent, no "probably next door".
        cfg = self._cfg(planner=_CLAUDE)
        with self._quiet():
            leaves.do_plan(self._unplanned(cfg, "26"), cfg)
        self._admits_nothing(0, "an instance that names no target must grant none")

    def test_a_replan_over_an_existing_brief_stays_at_that_bundles_target(self) -> None:
        # The fallback is for an EMPTY resolved set (criterion ii). A re-plan (an
        # iterate-to-Plan) has a brief, so it resolves like any other session and must
        # not pick up the instance's other targets on top.
        cfg = self._cfg(planner=_CLAUDE, checkouts={"org/other": str(self.other)})
        with self._quiet():
            leaves.do_plan(self._bundle(cfg, "27"), cfg)
        self.assertEqual(self._admitted(), [str(self.target)],
                         "a briefed Plan session resolved its own target, so the "
                         "known-target fallback must not fire on top of it")

    def test_a_bundle_scoped_session_never_widens_to_the_known_targets(self) -> None:
        """Sign-off / batch / Act / publish have a bundle to be about — when its brief
        names a repo this host has no checkout of, the honest grant is NOTHING.

        This is the regression the previous attempt shipped: one fallback for all six
        spawns silently handed a sign-off session the instance's OTHER checkouts. The
        fixture is built so that mistake is VISIBLE — the instance's known-target set is
        non-empty here, and the first assertion proves it through the one leaf that may
        use it (Plan). A fixture without that would pass while admitting nothing for the
        wrong reason.
        """
        cfg = self._cfg(planner=_CLAUDE, signoff=_CLAUDE, publisher=_CLAUDE, act=_CLAUDE,
                        checkouts={"org/repo": str(self.target)})
        cfg.act_cadence = 1
        self._bundle(cfg, "40")                                  # resolvable: → self.target
        absent = self._frozen(cfg, "41", "org/absent @ main")     # named, but not on disk
        with self._quiet():
            leaves.do_plan(self._unplanned(cfg, "42"), cfg)
        self.assertEqual(self._admitted(0), [str(self.target)],
                         "fixture check: this instance HAS a known target, so a leaf "
                         "falling back would visibly admit it")
        with self._quiet():
            leaves.run_signoff(absent, cfg)
            leaves.run_signoff_batch(cfg, [absent])
            leaves.run_act(cfg, "2026-08-16")       # covered == the frozen bundle only
            leaves.run_publish(absent, cfg)
        self.assertEqual(len(self.captured), 5)
        self._assert_no_target(self.captured[4])
        for i, leaf in ((1, "run_signoff"), (2, "run_signoff_batch"),
                        (3, "run_act"), (4, "run_publish")):
            self._admits_nothing(
                i, f"{leaf} admitted {self.captured[i]['extra_argv']} for a bundle whose "
                   "target is not checked out here — a session that already has a bundle "
                   "must never widen to the instance's other targets")

    # -- (iii) never a lane worktree --------------------------------------------
    def test_no_spawn_admits_a_lane_worktree(self) -> None:
        cfg = self._cfg(signoff=_CLAUDE, publisher=_CLAUDE, planner=_CLAUDE, act=_CLAUDE)
        wt = self.tmp / ("repo" + worktree.WT_SUFFIX)
        sp.run(["git", "init", "-q", str(wt)], check=True, capture_output=True)
        # The trap has to be live, or the negative proves nothing: run SERIALLY,
        # `lane.current()` is None (lane.py:26-28), so `worktree._wt_dir` names the
        # unsuffixed `<name>.pdca-wt` and `worktree.path()` hands it back — this is
        # exactly what a `_reviewer_target`-based resolver would have admitted.
        probe = self._bundle(cfg, "30")
        self.assertEqual(worktree.path(probe, cfg), wt)
        self._drive_all_six(cfg)
        for i in range(len(self.captured)):
            for admitted in self._admitted(i):
                self.assertNotIn(worktree.WT_SUFFIX, admitted,
                                 f"spawn {i} admitted a harness-owned worktree: {admitted}")

    # -- (iv) nothing wider ------------------------------------------------------
    def test_no_spawn_admits_a_directory_nobody_named(self) -> None:
        cfg = self._cfg(signoff=_CLAUDE, publisher=_CLAUDE, planner=_CLAUDE, act=_CLAUDE,
                        checkouts={"org/repo": str(self.target)})
        self._drive_all_six(cfg)
        allowed = {str(self.target), str(self.other)}
        for i in range(len(self.captured)):
            admitted = self._admitted(i)
            if _ALL_SIX[i] == "publisher":
                # Nothing, or one copy of a named checkout: a `<checkout>.pdca-publish-*`
                # directory beside it, holding the clone (issue #897). Never the
                # checkout itself, nor anything else.
                self.assertLessEqual(len(admitted), 1,
                                     f"the publisher spawn admitted {admitted}")
                for path in admitted:
                    copy = Path(path)
                    self.assertTrue(
                        any(copy.parent.parent == Path(p).parent and copy.name == Path(p).name
                            and copy.parent.name.startswith(f"{Path(p).name}.pdca-publish-")
                            for p in allowed),
                        f"the publisher spawn admitted {path}, not a copy of a named "
                        "checkout")
            else:
                self.assertTrue(admitted, f"spawn {i} admitted nothing at all")
                self.assertLessEqual(set(admitted), allowed,
                                     f"spawn {i} admitted more than the config and the "
                                     f"briefs name: {admitted}")
            # Named explicitly, because these two are the failure modes that matter: an
            # unrelated checkout next door, and the parent directory holding them all.
            self.assertNotIn(str(self.unrelated), admitted)
            self.assertNotIn(str(self.tmp), admitted)

    def test_a_target_that_is_not_on_disk_is_not_admitted(self) -> None:
        # Existence-restricted (criterion i): a brief may name a repo this machine has
        # no checkout of — admitting the path anyway would be a grant to nothing. Here
        # for Plan, the one leaf with a fallback: an unresolvable brief contributes
        # nothing to the known-target set either.
        cfg = self._cfg(planner=_CLAUDE)
        self._bundle(cfg, "31", "org/absent @ main")
        with self._quiet():
            leaves.do_plan(self._unplanned(cfg, "32"), cfg)
        self._admits_nothing(0, "a checkout that is not on this disk must not be granted")

    # -- (v) a family with no grounding mechanism --------------------------------
    def test_generic_family_spawns_are_byte_identical(self) -> None:
        cfg = self._cfg(signoff=_GENERIC, publisher=_GENERIC, planner=_GENERIC,
                        act=_GENERIC, checkouts={"org/repo": str(self.target)})
        self._drive_all_six(cfg)
        for i, spawn in enumerate(self.captured):
            self._admits_nothing(
                i, f"spawn {i} ({_ALL_SIX[i]}) faked a grant for a family that has no "
                   f"grounding flag — the argv must be what it was before #494")
            self.assertEqual(spawn["workdir"], cfg.root)
        # (vi) again, on the leaf that merges two env sources: the exit contract still
        # reaches a publisher whose family has no native STOP guard.
        self.assertEqual((self.captured[5]["env"] or {}).get(handoff.ENV_ROLE), "publisher")


if __name__ == "__main__":
    unittest.main()
