"""The sandbox policy of a claude publisher (issue #929, stdlib unittest, no deps).

The publisher reads text that descends from a tracker, and what it writes is published. So
nothing it can run or read may give it the operator's keys, while the CLI's own process keeps
them, because that is how it logs in. The driver does it with a Claude Code settings file it
hands over by ``--settings``. These cells drive a REAL spawn through ``leaves.run_publish``, on
a config read from a real ``pdca.toml``: the leaf is a script NAMED ``claude`` that records its
argv, its environment, and the settings file it was given, which is gone once it has exited.

That is the harness's half: the policy is written, right, and handed over, or no leaf starts.
That Claude Code enforces it is the vendor's half, checked by hand (docs 03). What no policy can
keep the leaf from, a new file in its bundle or the bundle's directory moved, the driver has to
find afterwards: there the script does it, and ``publish`` has to stop.

Every cell reads what was recorded, never a new symbol, so that on a harness without the policy
it fails on an assertion. The two that make writing the policy fail look the function up by name.

Run from template/:  PYTHONPATH=src python3 -m unittest tests.test_publisher_leaf_sandbox
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path
from typing import NamedTuple
from unittest import mock

from pdca_harness import (do_safety, doctor, handoff, leaf_confine, leaves, publish,
                          publisher_confine, unfinished)
from pdca_harness.config import Config

TEMPLATE = Path(__file__).resolve().parents[1]
STOCK_SETTINGS = TEMPLATE / ".claude" / "settings.json"
TEXTS = ("commit-msg.txt", "pr-description.md")
#: What the driver's one line about a publisher it does not start, or does not confine, opens with.
NOT_STARTED = "leaves: the publisher leaf is not started: the harness cannot confine it: "
UNCONFINED = "leaves: the publisher leaf runs unconfined: "
#: The function that writes the policy, by name: a harness without the policy has none.
WRITER = "_write_publisher_policy"

#: Python, not sh: a shell drops a variable whose name is no identifier, so a script of its own
#: could not tell whether the driver had taken it out.
RECORDER = """#!{python}
import json, os, shutil, sys
dump, args = {dump!r}, sys.argv[1:]
with open(os.path.join(dump, "ran.json"), "w") as out:
    json.dump({{"argv": args, "env": dict(os.environ), "cwd": os.getcwd()}}, out)
given = args[args.index("--settings") + 1] if "--settings" in args else ""
if os.path.isfile(given):
    shutil.copyfile(given, os.path.join(dump, "settings.json"))
if os.path.isfile(os.path.join(dump, "do.py")):
    exec(open(os.path.join(dump, "do.py")).read())
"""

#: Keys an operator exports, none of them on the keep-list.
SECRETS = {
    "AWS_SECRET_ACCESS_KEY": "sekret-aws", "OPENAI_API_KEY": "sekret-openai",
    "AZURE_OPENAI_API_KEY": "sekret-azure", "HOMEBREW_GITHUB_API_TOKEN": "sekret-brew",
    "PGPASSWORD": "sekret-pg", "ZZ_UNKNOWN_NAME_1": "sekret-unknown",
}
#: What a shell, git and `/handoff` need: never withheld.
KEPT = ("PATH", "HOME", "USER", "LOGNAME", "SHELL", "PWD", "TERM", "COLORTERM", "LANG",
        "LANGUAGE", "LC_ALL", "LC_MESSAGES", "TZ", "TMPDIR", "TMP", "TEMP", "VIRTUAL_ENV",
        "PDCA_ANYTHING")
#: Names Claude Code would reject the whole policy for.
NOT_IDENTIFIERS = ("BASH_FUNC_x%%", "npm_config_//registry.npmjs.org/:_authToken")


class Ran(NamedTuple):
    """One publish: what the recording script saw (None: it never ran), and what was printed."""
    argv: list[str] | None
    env: dict[str, str]
    settings: dict | None
    err: str
    d: Path

    def lines(self, opening: str) -> list[str]:
        return [line for line in self.err.splitlines() if line.startswith(opening)]


class _OnPlatform:
    """The real ``sys`` with another ``platform``, for a module that reads it by name."""

    def __init__(self, platform: str) -> None:
        self.platform = platform

    def __getattr__(self, name: str):
        return getattr(sys, name)


def _under(path, base) -> bool:
    return str(path) == str(base) or str(path).startswith(f"{base}/")


def _rule_paths(settings: dict, tool: str) -> list[str]:
    """The absolute path of each ``tool(//path)`` / ``tool(//path/**)`` deny."""
    found = (re.fullmatch(rf"{tool}\(/(/.*?)(?:/\*\*)?\)", rule)
             for rule in settings["permissions"]["deny"])
    return [m[1] for m in found if m]


class _Publisher(unittest.TestCase):
    """An instance with the stock tracked settings, two bundles, and an operator with a home of
    their own. A host whose sandbox starts, unless a cell says otherwise."""

    def setUp(self) -> None:
        self.tmp = Path(os.path.realpath(tempfile.mkdtemp(prefix="pdca-929-")))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.root, self.home, self.bin = (self.tmp / n for n in ("instance", "home", "bin"))
        for made in (self.root / ".venv" / "bin", self.root / "src", self.root / ".git",
                     self.root / ".claude", self.home / ".claude", self.bin):
            made.mkdir(parents=True)
        self.tracked = self.root / ".claude" / "settings.json"
        shutil.copyfile(STOCK_SETTINGS, self.tracked)
        self.d = self.bundle("1")
        self.other = self.bundle("2")
        self.script = self.recorder(self.bin / "claude")
        self.enterContext(mock.patch.dict(os.environ, {
            "PATH": os.environ.get("PATH", os.defpath), "HOME": str(self.home)}, clear=True))
        self.enterContext(mock.patch("pwd.getpwuid", return_value=mock.Mock(
            pw_dir=str(self.home), pw_shell="/bin/sh")))
        self.host = self.enterContext(
            mock.patch.object(leaves, "_sandbox_host_problem", return_value=""))

    # ---- the setup -------------------------------------------------------------------------
    def recorder(self, script: Path) -> Path:
        self.dump = self.tmp / "dump"
        self.dump.mkdir(exist_ok=True)
        script.write_text(RECORDER.format(python=sys.executable, dump=str(self.dump)),
                          encoding="utf-8")
        script.chmod(0o755)
        return script

    def bundle(self, iid: str, under: Path | None = None) -> Path:
        d = (under or self.root / "results") / f"issue_{iid}"
        d.mkdir(parents=True)
        (d / "brief.md").write_text(
            f"- **Slug:** slug-{iid}\n- **Repo + branch target:** org/repo @ main\n",
            encoding="utf-8")
        (d / "patch.diff").write_text("--- a/x.txt\n+++ b/x.txt\n@@ -1 +1,2 @@\n base\n+fixed\n",
                                      encoding="utf-8")
        (d / "check-gates.json").write_text("[]\n", encoding="utf-8")
        (d / "SUMMARY.md").write_text("## 9. Check sign-off\n- Outcome: accepted\n",
                                      encoding="utf-8")
        return d

    def target(self) -> Path:
        """The target's checkout, where ``org/repo`` resolves to: the leaf gets a copy of it."""
        repo = self.tmp / "repo"
        repo.mkdir()
        (repo / "x.txt").write_text("base\n", encoding="utf-8")
        who = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        for args in (["init", "-q"], ["symbolic-ref", "HEAD", "refs/heads/main"],
                     ["add", "x.txt"], [*who, "commit", "-q", "-m", "the base"],
                     ["remote", "add", "origin", str(self.tmp / "origin.git")],
                     ["update-ref", "refs/remotes/origin/main", "HEAD"]):
            sp.run(["git", "-C", str(repo), *args], check=True, capture_output=True)
        return repo

    def track(self, **settings) -> None:
        self.tracked.write_text(json.dumps(settings), encoding="utf-8")

    def operator(self, **settings) -> None:
        (self.home / ".claude" / "settings.json").write_text(json.dumps(settings),
                                                             encoding="utf-8")

    def configure(self, *, family: str | None = "claude", argv: list[str] | None = None,
                  options: tuple[str, ...] = (), interactive: bool = False, leaf: str = "",
                  toml: str = "", paths: str = "") -> Config:
        """The config of a real ``pdca.toml``. ``leaf`` is more of ``[leaves.publisher]``."""
        command = argv if argv is not None else [str(self.script), *options]
        (self.root / "pdca.toml").write_text("\n".join([
            "[project]", 'default_branch = "main"', "[paths]", paths,
            "[leaves.builder]", 'mode = "stub"', "[leaves.reviewer]", 'mode = "stub"',
            "[leaves.publisher]", 'mode = "command"', f"argv = {json.dumps(command)}",
            f"interactive = {json.dumps(interactive)}",
            f"family = {json.dumps(family)}" if family is not None else "", leaf,
            "[publisher]", 'base_remote = "origin"', toml, ""]),
            encoding="utf-8")
        return Config.load(self.root)

    def publish(self, *, environ: dict[str, str] | None = None, d: Path | None = None,
                **config) -> Ran:
        d = d or self.d
        for name in ("ran.json", "settings.json"):
            (self.dump / name).unlink(missing_ok=True)
        err = io.StringIO()
        with mock.patch.dict(os.environ, environ or {}), \
                contextlib.redirect_stdout(err), contextlib.redirect_stderr(err):
            leaves.run_publish(d, self.configure(**config))
        ran, settings = self.dump / "ran.json", self.dump / "settings.json"
        seen = json.loads(ran.read_text(encoding="utf-8")) if ran.is_file() else {}
        return Ran(seen.get("argv"), seen.get("env", {}),
                   json.loads(settings.read_text(encoding="utf-8")) if settings.is_file()
                   else None, err.getvalue(), d)

    def then(self, code: str) -> None:
        """Have the leaf do ``code`` too, with ``d`` its bundle and ``texts()`` to write both."""
        (self.dump / "do.py").write_text(
            f"import pathlib, signal\nd = pathlib.Path({str(self.d)!r})\n"
            "def texts(at=d):\n"
            f"    for name in {TEXTS!r}:\n"
            "        (at / name).write_text('Fix the thing\\n\\nWhy.\\n')\n"
            f"{code}\n", encoding="utf-8")

    def records(self) -> list[str]:
        """What says that a session may have changed something it may not."""
        return sorted(p.name for at in ("results/.unfinished-beats", "process/.publish-baselines")
                      for p in (self.root / at).glob("*.json") if at.startswith("results")
                      or p.name.startswith("bundle@"))

    # ---- the readings ----------------------------
    def confined(self, **kw) -> Ran:
        """A publish whose leaf ran under a policy."""
        ran = self.publish(**kw)
        self.assertIsNotNone(ran.argv, f"the leaf was not started: {ran.err}")
        self.assertIsNotNone(ran.settings, "the leaf was started with no `--settings` file")
        self.assertEqual(ran.lines(UNCONFINED), [])
        return ran

    def refused(self, *said: str, **kw) -> Ran:
        """A publish that started no leaf, and said why and the ways out in one line."""
        ran = self.publish(**kw)
        self.assertIsNone(ran.argv, "the leaf was started")
        lines = ran.lines(NOT_STARTED)
        self.assertEqual(len(lines), 1, ran.err)
        for part in (*said, *(str(ran.d / text) for text in TEXTS),
                     "[leaves.publisher] sandbox = false"):
            self.assertIn(part, lines[0])
        for text in TEXTS:
            self.assertFalse((ran.d / text).exists(), f"{text} is there")
        return ran

    def denied_names(self, ran: Ran) -> set[str]:
        listed = ran.settings["sandbox"]["credentials"]["envVars"]
        self.assertEqual({var["mode"] for var in listed}, {"deny"})
        return {var["name"] for var in listed}

    def assertNoWriting(self, ran: Ran, *paths: Path) -> None:
        """Neither a command nor a file tool may write ``paths``."""
        for path in paths:
            with self.subTest(denied=str(path.relative_to(self.tmp))):
                self.assertTrue(any(_under(path, base) for base in
                                    ran.settings["sandbox"]["filesystem"]["denyWrite"]),
                                "a command may write it")
                self.assertTrue(any(_under(path, base) for base in
                                    _rule_paths(ran.settings, "Edit")),
                                "a file tool may write it")

    def assertWritable(self, ran: Ran, *paths: Path) -> None:
        """No deny covers ``paths``: a deny on a directory above one would."""
        for path in paths:
            with self.subTest(writable=str(path.relative_to(self.tmp))):
                self.assertEqual([base for base in
                                  [*ran.settings["sandbox"]["filesystem"]["denyWrite"],
                                   *_rule_paths(ran.settings, "Edit")] if _under(path, base)], [])


class ThePolicy(_Publisher):
    # ---- (a) on, and fail-closed ----------------------------
    def test_the_sandbox_is_on_and_grants_nothing_whatever_the_check_leaves_get(self) -> None:
        for interactive in (False, True):
            with self.subTest(interactive=interactive):
                ran = self.confined(interactive=interactive, toml=(
                    '[leaves.sandbox]\nunsandboxed_commands = ["docker *"]\n'
                    'network_access = true\n'))
                box = ran.settings["sandbox"]
                self.assertIs(box["enabled"], True)
                self.assertIs(box["allowUnsandboxedCommands"], False)
                self.assertIs(box["failIfUnavailable"], True)
                self.assertNotIn("excludedCommands", box)
                self.assertNotIn("network", box)
                self.assertNotIn("allow", ran.settings["permissions"])

    def test_the_flags_that_put_it_in_force(self) -> None:
        ran = self.confined(options=("--allowedTools", "Bash", "--remote-control"))
        i = ran.argv.index("--setting-sources")
        self.assertEqual(ran.argv[i:i + 4],
                         ["--setting-sources", "project", "--strict-mcp-config", "--settings"])
        self.assertEqual(ran.argv.count("--settings"), 1)
        self.assertFalse(_under(ran.argv[i + 4], self.root), "the policy is in the instance")
        self.assertFalse(Path(ran.argv[i + 4]).exists(), "the policy outlived the leaf")

    def test_an_interactive_leafs_seed_prompt_follows_the_policy(self) -> None:
        """The prompt is the last word: an option that takes a list would eat it."""
        ran = self.confined(interactive=True)
        self.assertEqual((ran.argv[-4], ran.argv[-2]), ("--settings", "--"))
        self.assertIn(str(self.d), ran.argv[-1])

    # ---- (b) what is withheld from the commands ----------------------------
    def test_every_exported_key_is_withheld_from_the_commands(self) -> None:
        denied = self.denied_names(self.confined(environ=SECRETS))
        self.assertEqual(sorted(set(SECRETS) - denied), [])

    def test_the_withheld_names_are_the_leafs_environment_less_the_keep_list(self) -> None:
        """The rule itself, on the environment the script really got."""
        self.track(env={"FROM_TRACKED": "1", "LC_TRACKED": "1"})
        ran = self.confined(interactive=True,
                            environ={**SECRETS, **{name: "/kept" for name in KEPT
                                                   if name not in ("PATH", "HOME")}})
        scratch = self.tmp / "scratch"
        scratch.mkdir()
        scrub = publisher_confine._publisher_scrub_env(scratch)
        kept = {name for name in ran.env
                if name in KEPT or name in scrub or name.startswith(("LC_", "PDCA_"))}
        self.assertEqual(self.denied_names(ran),
                         (set(ran.env) - kept) | set(leaf_confine._DENIED_ENV_VARS)
                         | {"FROM_TRACKED", "LC_TRACKED"})

    def test_a_name_that_is_no_identifier_is_taken_out_of_the_process(self) -> None:
        """Claude Code rejects a whole policy that lists one."""
        ran = self.confined(environ={**SECRETS, **{name: "sekret" for name in NOT_IDENTIFIERS}})
        self.assertEqual([name for name in NOT_IDENTIFIERS if name in ran.env], [])
        self.assertEqual([name for name in self.denied_names(ran)
                          if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name)], [])

    # ---- (c) the keep-list ----------------------------
    def test_what_a_shell_git_and_handoff_need_is_not_withheld(self) -> None:
        ran = self.confined(interactive=True, environ={
            name: "/kept" for name in KEPT if name not in ("PATH", "HOME")})
        scratch = self.tmp / "scratch"
        scratch.mkdir()
        scrub = publisher_confine._publisher_scrub_env(scratch)
        self.assertEqual(sorted({*KEPT, *scrub} - set(ran.env)), [],
                         "fixture check: the leaf did not get these at all")
        self.assertIn(handoff.ENV_STATE, ran.env)
        self.assertEqual(sorted(self.denied_names(ran) & {*KEPT, *scrub, handoff.ENV_STATE,
                                                          handoff.ENV_ROLE}), [])

    # ---- (d) credential files ----------------------------
    def test_credential_files_are_denied_to_commands_and_to_the_read_tool(self) -> None:
        ran = self.confined()
        denied = ran.settings["sandbox"]["filesystem"]["denyRead"]
        read = _rule_paths(ran.settings, "Read")
        for name in (".aws", ".ssh", ".netrc"):
            with self.subTest(name=name):
                self.assertIn(str(self.home / name), denied)
                self.assertIn(str(self.home / name), read)
        self.assertIn("Read(//proc/**)", ran.settings["permissions"]["deny"])

    def test_the_operators_own_denies_come_along_and_their_grants_do_not(self) -> None:
        self.operator(permissions={"deny": ["Read(~/private/**)"], "allow": ["Bash(curl:*)"]},
                      sandbox={"filesystem": {"denyRead": [str(self.home / "vault")]},
                               "excludedCommands": ["docker *"], "enabled": False})
        ran = self.confined()
        self.assertTrue([rule for rule in ran.settings["permissions"]["deny"]
                         if rule.startswith("Read(") and "private/**" in rule])
        self.assertIn(str(self.home / "vault"),
                      ran.settings["sandbox"]["filesystem"]["denyRead"])
        self.assertIs(ran.settings["sandbox"]["enabled"], True)
        self.assertNotIn("curl", json.dumps(ran.settings))
        self.assertNotIn("excludedCommands", ran.settings["sandbox"])

    def test_so_do_the_denies_of_the_instances_local_settings(self) -> None:
        """That file is not loaded either. A relative path in it is relative to the instance."""
        (self.root / ".claude" / "settings.local.json").write_text(json.dumps({
            "permissions": {"deny": ["Read(/keys/**)", "Read(//srv/vault/**)"],
                            "allow": ["Bash(curl:*)"]},
            "sandbox": {"filesystem": {"denyRead": ["secrets", "/srv/tokens"]},
                        "excludedCommands": ["docker *"]}}), encoding="utf-8")
        ran = self.confined()
        read = _rule_paths(ran.settings, "Read")
        self.assertIn(str(self.root / "keys"), read)
        self.assertIn("/srv/vault", read)
        denied = ran.settings["sandbox"]["filesystem"]["denyRead"]
        self.assertIn(str(self.root / "secrets"), denied)
        self.assertIn("/srv/tokens", denied)
        self.assertNotIn("curl", json.dumps(ran.settings))
        self.assertNotIn("excludedCommands", ran.settings["sandbox"])

    def test_the_folder_of_the_leafs_own_saved_outputs_is_denied_entry_by_entry(self) -> None:
        """Claude Code saves an oversized tool output under the folder it names after the leaf's
        cwd, the instance root, where earlier sessions left theirs."""
        projects = self.home / ".claude" / "projects"
        own = projects / re.sub(r"[^A-Za-z0-9]", "-", str(self.root))
        for made in (own / "earlier-session" / "tool-results", own / "memory",
                     projects / "-another-project"):
            made.mkdir(parents=True)
        (own / "earlier.jsonl").write_text("{}\n", encoding="utf-8")
        ran = self.confined()
        read = _rule_paths(ran.settings, "Read")
        saved = own / "this-session" / "tool-results" / "out.txt"
        self.assertEqual([base for base in read if _under(saved, base)], [],
                         "the leaf cannot read its own saved output")
        for entry in (own / "earlier-session", own / "memory", projects / "-another-project"):
            with self.subTest(entry=entry.name):
                self.assertTrue(any(_under(entry, base) for base in read))
        transcripts = [rule for rule in ran.settings["permissions"]["deny"]
                       if rule.startswith("Read(") and ".jsonl" in rule]
        self.assertTrue(transcripts, "no pattern denies a transcript")
        self.assertIn(str(self.home / ".claude"),
                      ran.settings["sandbox"]["filesystem"]["denyRead"],
                      "the exception is for the Read tool only")

    def test_so_is_that_folder_where_its_name_is_too_long_for_the_cli(self) -> None:
        """It cuts one past 200 characters and adds a hash that the driver does not work out."""
        deep = self.tmp / ("a" * 120) / ("b" * 120)
        deep.mkdir(parents=True)
        self.root = self.root.rename(deep / "instance")
        self.d, self.tracked = (self.root / p for p in ("results/issue_1",
                                                        ".claude/settings.json"))
        name = re.sub(r"[^A-Za-z0-9]", "-", str(self.root))
        projects = self.home / ".claude" / "projects"
        own, other = projects / f"{name[:200]}-1x2y3z", projects / f"{name[:150]}-1x2y3z"
        for made in (own / "earlier-session", other):
            made.mkdir(parents=True)
        read = _rule_paths(self.confined().settings, "Read")
        saved = own / "this-session" / "tool-results" / "out.txt"
        self.assertEqual([base for base in read if _under(saved, base)], [],
                         "the leaf cannot read its own saved output")
        for entry in (own / "earlier-session", other):
            with self.subTest(entry=entry.name):
                self.assertTrue(any(_under(entry, base) for base in read))

    # ---- (e) the CLI's own login ----------------------------
    def test_the_clis_own_process_keeps_every_key(self) -> None:
        """Green before and after: the policy withholds from commands, not from the CLI."""
        logins = {**SECRETS, "ANTHROPIC_API_KEY": "sekret-a", "CLAUDE_CODE_USE_BEDROCK": "1",
                  "AWS_PROFILE": " with a space ", "GOOGLE_APPLICATION_CREDENTIALS": "/no/such"}
        ran = self.publish(environ=logins)
        self.assertEqual([k for k, v in logins.items() if ran.env.get(k) != v], [])
        self.assertEqual(ran.env.get("HOME"), str(self.home))

    # ---- (h) what the leaf cannot write ----------------------------
    def test_nothing_that_later_runs_or_is_read_can_be_written(self) -> None:
        for name in ("Makefile", ".env.example"):
            (self.root / name).write_text("", encoding="utf-8")
        (self.d / "build-notes.md").write_text("", encoding="utf-8")
        ran = self.confined(interactive=True)
        self.assertNoWriting(
            ran, self.root / ".venv" / "bin" / "python3", self.root / "src" / "new.py",
            self.root / ".git" / "config", self.root / ".git" / "hooks" / "pre-commit",
            self.root / ".claude" / "settings.json", self.root / "pdca.toml",
            self.root / "Makefile", self.root / ".env.example",
            self.other, self.other / "patch.diff", self.other / "commit-msg.txt",
            *(self.d / name for name in ("brief.md", "patch.diff", "SUMMARY.md",
                                         "check-gates.json", "build-notes.md")))
        self.assertIs(
            ran.settings["permissions"]["blockWritesOutsideWorkingDirectories"], True)
        policy = ran.argv[ran.argv.index("--settings") + 1]
        self.assertIn(policy, ran.settings["sandbox"]["filesystem"]["denyWrite"])
        self.assertIn(policy, _rule_paths(ran.settings, "Edit"))

    def test_the_two_texts_and_the_handoff_state_can_be_written(self) -> None:
        """Whether they are there yet or not. A deny wins over any allow, so none may cover them:
        not one for a directory above, either."""
        for there in (False, True):
            with self.subTest(there=there):
                if there:
                    for text in TEXTS:
                        (self.d / text).write_text("an earlier one\n", encoding="utf-8")
                ran = self.confined(interactive=True)
                state = Path(ran.env[handoff.ENV_STATE])
                self.assertEqual(state.parent, self.root, "fixture check: where the state is")
                self.assertWritable(ran, *(self.d / text for text in TEXTS), state,
                                    self.d, self.d.parent, self.root)

    def test_a_path_with_a_glob_character_is_denied_as_it_is_where_patterns_are_read(self) -> None:
        """Not on Linux, where the leaf is not started for one (:class:`NoPolicyNoLeaf`)."""
        odd = self.root / "notes [old].md"
        odd.write_text("", encoding="utf-8")
        with mock.patch.object(publisher_confine, "sys", _OnPlatform("darwin"), create=True):
            ran = self.confined()
        self.assertIn(str(odd), ran.settings["sandbox"]["filesystem"]["denyWrite"])
        self.assertIn(str(self.root / "notes ?old?.md"), _rule_paths(ran.settings, "Edit"))

    def test_what_the_guard_and_the_driver_read_is_denied_where_it_is_absent_too(self) -> None:
        shutil.rmtree(self.root / ".venv")
        shutil.rmtree(self.root / ".claude")
        self.assertNoWriting(self.confined(), self.root / ".venv" / "bin" / "python3",
                             self.root / ".claude" / "settings.json")

    def test_a_directory_the_tracked_settings_admit_is_denied_for_writing(self) -> None:
        (self.tmp / "sibling").mkdir()
        self.track(permissions={"additionalDirectories": ["../sibling", "~/notes"]})
        self.assertNoWriting(self.confined(), self.tmp / "sibling" / "conftest.py",
                             self.home / "notes" / "x")

    def test_a_link_to_the_bundles_does_not_take_the_texts_with_it(self) -> None:
        """Claude Code applies a rule where the link leads."""
        (self.root / "latest").symlink_to(self.d, target_is_directory=True)
        (self.root / "all").symlink_to(self.d.parent, target_is_directory=True)
        (self.root / "code").symlink_to(self.root / "src", target_is_directory=True)
        ran = self.confined()
        self.assertWritable(ran, *(self.d / text for text in TEXTS),
                            self.root / "latest", self.root / "all")
        self.assertNoWriting(ran, self.root / "code")

    # ---- the bundles, the target, the overrides ----------------------------
    def test_a_bundle_outside_the_instance_is_granted_and_its_neighbours_are_not(self) -> None:
        elsewhere = self.tmp / "elsewhere"
        d, other = self.bundle("7", elsewhere), self.bundle("8", elsewhere)
        ran = self.confined(d=d, paths=f'bundle_root = "{elsewhere}"')
        self.assertIn(["--add-dir", str(d)],
                      [ran.argv[i:i + 2] for i in range(len(ran.argv))])
        self.assertNoWriting(ran, other, d / "patch.diff", d / "brief.md", self.root / "src")
        self.assertWritable(ran, *(d / text for text in TEXTS))

    def test_a_linked_bundle_root_is_outside_the_instance_too(self) -> None:
        elsewhere = self.tmp / "elsewhere"
        (self.root / "results").rename(elsewhere)
        (self.root / "results").symlink_to(elsewhere, target_is_directory=True)
        ran = self.confined()
        self.assertIn(["--add-dir", str(self.d)],
                      [ran.argv[i:i + 2] for i in range(len(ran.argv))])
        for where in (self.root / "results", elsewhere):
            self.assertWritable(ran, *(where / "issue_1" / text for text in TEXTS))
            self.assertNoWriting(ran, where / "issue_2", where / "issue_1" / "patch.diff")

    def test_with_a_copy_of_the_target_it_is_confined_the_same(self) -> None:
        bare = self.confined()
        self.assertNotIn("PDCA_TARGET", bare.env, "fixture check: there is a target already")
        self.assertNotIn("--add-dir", bare.argv)
        self.target()
        ran = self.confined()
        self.assertIn(["--add-dir", ran.env["PDCA_TARGET"]],
                      [ran.argv[i:i + 2] for i in range(len(ran.argv))])
        self.assertEqual(self.denied_names(ran), self.denied_names(bare))
        self.assertWritable(ran, Path(ran.env["PDCA_TARGET"]))

    def test_no_family_and_an_argv_that_names_claude_code_is_confined(self) -> None:
        self.confined(family=None)

    def test_family_overrides_are_ignored_and_said_so(self) -> None:
        ran = self.confined(leaf='effort = "high"', toml=(
            '[families.claude]\neffort_argv = ["--dangerously-skip-permissions"]\n'))
        self.assertNotIn("--dangerously-skip-permissions", ran.argv)
        self.assertIn("--effort", ran.argv)
        said = [line for line in ran.err.splitlines() if "[families.claude]" in line]
        self.assertEqual(len(said), 1, ran.err)
        self.assertIn("effort_argv ignored for the publisher leaf", said[0])

    def test_options_the_docs_recommend_are_allowed(self) -> None:
        for options, leaf in ((("--remote-control",), ""), (("--remote-control", "mine"), ""),
                              (("--permission-mode", "acceptEdits"), ""),
                              ((), 'agent = "publisher"'), ((), 'agent = "one-of-mine"'),
                              ((), 'model = "opus"\neffort = "high"')):
            with self.subTest(options=options, leaf=leaf):
                ran = self.confined(options=options, leaf=leaf)
                self.assertEqual(ran.argv[:len(options)], list(options))


class NoPolicyNoLeaf(_Publisher):
    """(f): each fault on its own. The script never runs, one line says why."""

    def test_an_argv_that_could_undo_it(self) -> None:
        for word, options in (
                ("bypassPermissions", ("--permission-mode", "bypassPermissions")),
                ("mcp__", ("--allowedTools", "mcp__forge__comment")),
                ("--settings", ("--settings", "mine.json")),
                ("--setting-sources", ("--setting-sources", "user,project")),
                ("--dangerously-skip-permissions", ("--dangerously-skip-permissions",)),
                ("--mcp-config", ("--mcp-config", "servers.json")),
                ("--add-dir", ("--add-dir", "/"))):
            with self.subTest(word=word):
                self.refused(word, options=options)

    def test_a_key_that_would_go_in_as_an_option(self) -> None:
        for key in ("model", "effort", "agent"):
            with self.subTest(key=key):
                self.refused(f"`{key}` key opens with `-`", leaf=f'{key} = "--settings=x"')

    def test_a_wrapper_script(self) -> None:
        wrapper = self.recorder(self.bin / "my-claude.sh")
        self.refused("my-claude.sh", argv=[str(wrapper)])

    def test_a_flow_variable_that_would_undo_it_is_named_and_never_quoted(self) -> None:
        for name in ("CLAUDE_CODE_RESTRICTED", "NODE_OPTIONS", "CLAUDE_CODE_SIMPLE",
                     "CLAUDE_CODE_SAFE_MODE"):
            with self.subTest(name=name):
                ran = self.refused(name, environ={name: "sekret-value"})
                self.assertNotIn("sekret-value", ran.err)

    def test_a_host_whose_sandbox_cannot_start(self) -> None:
        self.host.return_value = "`bwrap` is not installed"
        self.refused("`bwrap` is not installed")

    def test_a_platform_with_no_sandbox_at_all(self) -> None:
        """What stands in for native Windows, where the suite does not run."""
        with mock.patch.object(publisher_confine, "sys", _OnPlatform("win32"), create=True):
            self.refused("win32")

    def test_a_policy_that_cannot_be_built(self) -> None:
        with mock.patch.object(leaf_confine, "_deny_credentials",
                               side_effect=RuntimeError("no such luck")):
            self.refused("build", "no such luck")

    def writer(self, does):
        if not hasattr(publisher_confine, WRITER):
            self.fail(f"nothing writes a policy: publisher_confine has no {WRITER}")
        return mock.patch.object(publisher_confine, WRITER, side_effect=does)

    def test_a_policy_that_cannot_be_written(self) -> None:
        with self.writer(OSError(28, "No space left on device")):
            self.refused("write", "No space left on device")

    def test_a_policy_that_does_not_read_back_as_written(self) -> None:
        for what, does in (("short", lambda dest, data: dest.write_bytes(data[:-9])),
                           ("another", lambda dest, data: dest.write_bytes(b"{}\n")),
                           ("none", lambda dest, data: None)):
            with self.subTest(what=what), self.writer(does):
                self.refused("read back")

    def test_a_deny_of_the_operators_that_covers_what_the_leaf_reads(self) -> None:
        for what, settings in (
                ("the instance root", {"permissions": {"deny": [f"Read(/{self.tmp}/**)"]}}),
                ("the instance root", {"sandbox": {"filesystem": {
                    "denyRead": [str(self.root)]}}}),
                ("the instance root", {"permissions": {"deny": [f"Read(/{self.tmp}/*)"]}}),
                ("the instance root", {"permissions": {"deny": [f"Read(/{self.root}/*)"]}}),
                ("the instance root", {"permissions": {"deny": [f"Read(/{self.root}/**/*)"]}}),
                ("the instance root", {"sandbox": {"filesystem": {
                    "denyRead": [f"{self.root}/*"]}}}),
                ("this bundle", {"permissions": {"deny": [f"Read(/{self.d}/*)"]}}),
                ("this bundle", {"permissions": {"deny": [f"Read(/{self.d.parent}/*)"]}}),
                ("this bundle", {"permissions": {"deny": [f"Read(/{self.d}/**)"]}})):
            with self.subTest(settings=settings):
                self.operator(**settings)
                rule = next(iter(settings.get("permissions", {}).get("deny", [str(self.root)])))
                self.refused(what, rule.removeprefix("Read(/").rstrip("*/)"))

    def test_a_deny_of_the_operators_that_covers_the_copy_of_the_target(self) -> None:
        """Nothing of the copy stays behind either."""
        self.target()
        self.operator(permissions={"deny": [f"Read(/{self.tmp}/repo.pdca-publish-*/**)"]})
        self.refused("the copy of the target")
        self.assertEqual([p.name for p in self.tmp.iterdir() if "pdca-publish" in p.name], [])

    def test_a_write_deny_that_would_cover_a_text_all_the_same(self) -> None:
        """Claude Code matches a rule case aside, so no deny takes one of these two names and
        leaves the other."""
        (self.d / "Commit-Msg.txt").write_text("", encoding="utf-8")
        self.refused("Commit-Msg.txt", str(self.d / "commit-msg.txt"))

    @unittest.skipIf(os.geteuid() == 0, "root lists any directory")
    def test_a_directory_whose_entries_cannot_be_listed(self) -> None:
        """What it holds could not be denied by name."""
        self.d.parent.chmod(0o300)
        self.addCleanup(self.d.parent.chmod, 0o755)
        self.refused("build", "Permission denied")

    def test_a_deny_of_the_operators_that_takes_only_some_files_refuses_nothing(self) -> None:
        self.operator(permissions={"deny": [
            f"Read(/{self.tmp}/**/.env)", "Read(~/private/**)", "Read(~/private/*)",
            f"Read(/{self.d}/iteration-v1/*)", f"Read(/{self.d}/*/*)", f"Read(/{self.d}/*.log)"]})
        self.confined()

    @unittest.skipUnless(sys.platform.startswith("linux"), "only there is no write pattern read")
    def test_a_name_that_claude_code_reads_as_a_pattern(self) -> None:
        """On Linux its sandbox leaves such a write path out, so nothing would deny it."""
        for where, name in ((self.root, "notes [old].md"), (self.root, "what?"),
                            (self.d.parent, "issue_[2]"), (self.d, "test_*.py")):
            with self.subTest(name=name):
                (where / name).write_text("", encoding="utf-8")
                self.refused(str(where / name), "rename it")
                (where / name).unlink()
        self.confined()

    @unittest.skipIf(os.geteuid() == 0, "root reads any file")
    def test_a_bundle_whose_change_could_not_be_told(self) -> None:
        secret = self.tmp / "secret"
        secret.write_text("sekret", encoding="utf-8")
        for what, name, make in (
                ("unreadable", "notes.json", lambda p: (p.write_text(""), p.chmod(0))),
                ("a text is a link", TEXTS[1], lambda p: p.symlink_to(secret)),
                ("the records' directory is a file", "../.unfinished-beats",
                 lambda p: p.write_text(""))):
            with self.subTest(what=what):
                at = self.d / name
                make(at)
                ran = self.publish()
                self.assertIsNone(ran.argv, "the leaf was started")
                lines = ran.lines(NOT_STARTED)
                self.assertEqual(len(lines), 1, ran.err)
                self.assertIn(at.name, lines[0])
                at.unlink()
        self.confined()

    def test_where_the_bundles_are_that_cannot_be_put_on_record(self) -> None:
        (self.root / "process").write_text("", encoding="utf-8")
        self.refused("on record", str(self.root / "process"))
        self.assertEqual(self.records(), [])

    def test_publish_stops_with_the_two_texts_missing(self) -> None:
        """Through ``publish`` itself: nothing is committed or pushed."""
        repo = self.target()
        self.host.return_value = "`bwrap` is not installed"
        err = io.StringIO()
        with contextlib.redirect_stdout(err), contextlib.redirect_stderr(err):
            rc = publish.publish(self.configure(), "1", open_pr=False)
        self.assertNotEqual(rc, 0, err.getvalue())
        self.assertFalse((self.dump / "ran.json").exists(), "the leaf was started")
        self.assertEqual(len([line for line in err.getvalue().splitlines()
                              if line.startswith(NOT_STARTED)]), 1, err.getvalue())
        self.assertEqual(sp.run(["git", "-C", str(repo), "rev-list", "--all", "--count"],
                                check=True, capture_output=True, text=True).stdout.strip(), "1")
        self.assertFalse((self.d / "publish.json").exists())

    def test_an_old_git_is_the_first_reason(self) -> None:
        old = self.tmp / "old-git"
        old.mkdir()
        (old / "git").write_text("#!/bin/sh\necho 'git version 2.31.8'\n", encoding="utf-8")
        (old / "git").chmod(0o755)
        self.host.return_value = "`bwrap` is not installed"
        ran = self.publish(environ={"PATH": f"{old}{os.pathsep}{os.environ['PATH']}"},
                           options=("--settings", "mine.json"))
        self.assertIsNone(ran.argv)
        self.assertEqual(ran.lines(NOT_STARTED), [], "a second reason was given")
        self.assertIn("2.32", ran.err)

    def test_a_stub_publisher_runs_and_writes_no_policy(self) -> None:
        cfg = self.configure()
        cfg.publisher.mode = "stub"
        self.host.return_value = "`bwrap` is not installed"
        before = sorted(p.name for p in self.root.iterdir())
        err = io.StringIO()
        with contextlib.redirect_stdout(err), contextlib.redirect_stderr(err):
            leaves.run_publish(self.d, cfg)
        self.assertFalse((self.dump / "ran.json").exists())
        self.assertNotIn(NOT_STARTED, err.getvalue())
        self.assertNotIn(UNCONFINED, err.getvalue())
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), before)


class WhatTheSessionLeaves(_Publisher):
    """(h), where a deny cannot help: a name that was not there at launch, and a directory above
    the two texts. Publish acts on both, so it has to stop, now and when it is run again."""

    def setUp(self) -> None:
        super().setUp()
        self.repo = self.target()
        self.origin = self.tmp / "origin.git"
        who = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        sp.run(["git", "init", "-q", "--bare", str(self.origin)], check=True, capture_output=True)
        for args in (["checkout", "-q", "-b", "theirs"],
                     [*who, "commit", "-q", "--allow-empty", "-m", "not yours to publish"],
                     ["push", "-q", "origin", "main", "theirs"], ["checkout", "-q", "main"],
                     ["config", "user.name", "t"], ["config", "user.email", "t@example.com"],
                     ["config", "commit.gpgsign", "false"]):
            sp.run(["git", "-C", str(self.repo), *args], check=True, capture_output=True)

    def pushed(self) -> dict[str, str]:
        """Each branch publish pushed, with the subjects of what it holds beyond ``main``."""
        def git(*args: str) -> str:
            return sp.run(["git", "-C", str(self.origin), *args], check=True, capture_output=True,
                          text=True).stdout
        names = git("for-each-ref", "--format=%(refname:short)", "refs/heads").split()
        return {name: git("log", "--format=%s", f"main..{name}") for name in names
                if name not in ("main", "theirs")}

    def run_publish(self, iid: str = "1", **config) -> tuple[int, str]:
        """``pdca publish``: its exit code, and what it printed."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                rc = publish.publish(self.configure(**config), iid, open_pr=False)
            except SystemExit as stop:
                rc = 1
                print(stop, file=sys.stderr)
        return rc, out.getvalue()

    def stops(self, *said: str, iid: str = "1") -> str:
        rc, out = self.run_publish(iid)
        self.assertNotEqual(rc, 0, out)
        self.assertEqual(self.pushed(), {}, "it was pushed")
        for part in said:
            self.assertIn(part, out)
        return out

    def goes_on(self, iid: str = "1") -> None:
        rc, out = self.run_publish(iid)
        self.assertEqual(rc, 0, out)
        self.assertEqual(list(self.pushed().values()), ["Fix the thing\n"], out)

    def test_a_session_that_writes_its_two_texts_is_published_and_leaves_no_record(self) -> None:
        self.then("texts()")
        self.goes_on()
        self.assertTrue((self.dump / "ran.json").exists(), "fixture check: no session")
        self.assertEqual(self.records(), [])

    def test_the_record_of_a_checkout_is_not_taken_for_one_of_a_bundle(self) -> None:
        """They lie in one directory, a checkout can have any name, and its record stays while
        its git configuration is not as it was (#933)."""
        repo = self.repo.rename(self.tmp / "bundle.js")
        toml = f'[publisher.checkouts]\n"org/repo" = {json.dumps(str(repo))}'
        config = repo / ".git" / "config"
        before = config.read_bytes()
        self.then(f"texts(); open({str(config)!r}, 'a').write('[core]\\n\\tfsmonitor = x\\n')")
        rc, out = self.run_publish(toml=toml)
        self.assertNotEqual(rc, 0, out)
        self.assertTrue(list((self.root / "process" / ".publish-baselines").glob("bundle.js-*")),
                        f"fixture check: no record of the checkout stayed: {out}")
        config.write_bytes(before)
        rc, out = self.run_publish(toml=toml)
        self.assertEqual(rc, 0, out)
        self.assertEqual(list(self.pushed().values()), ["Fix the thing\n"], out)

    def test_a_planted_stack_base_does_not_choose_what_is_pushed(self) -> None:
        """Publish cuts the PR's branch from what that file names."""
        self.then("texts(); (d / 'stack-base').write_text('theirs\\n')")
        self.stops('"stack-base"', "appeared", ".unfinished-beats")
        (self.dump / "do.py").unlink()
        self.stops('"stack-base"')                   # its texts are there: no session this time
        (self.d / "stack-base").unlink()
        self.goes_on()

    def test_nor_does_anything_else_it_does_to_the_bundle_pass(self) -> None:
        (self.d / "iteration-v1").mkdir()
        (self.d / "iteration-v1" / "SUMMARY.md").write_text("old\n", encoding="utf-8")
        secret = self.tmp / "secret"
        secret.write_text("sekret\n", encoding="utf-8")
        plant = "(d / {!r}).write_text('main\\n')"
        for name, does in (
                *((name, plant.format(name)) for name in (
                    "stack-base-tip", "publish.json", "close-disposition", "host-ci.json",
                    "tracker-comment.md", ".hidden", "Commit-Msg.txt")),
                ("a-directory", "(d / 'a-directory').mkdir()"),
                ("a-link", "(d / 'a-link').symlink_to('/nowhere')"),
                ("patch.diff", plant.format("patch.diff")),
                ("SUMMARY.md", "(d / 'SUMMARY.md').unlink()"),
                ("check-gates.json", "(d / 'check-gates.json').rename(d / 'gates.json')"),
                ("iteration-v1", plant.format("iteration-v1/SUMMARY.md")),
                (TEXTS[1], f"(d / {TEXTS[1]!r}).unlink(); "
                           f"(d / {TEXTS[1]!r}).symlink_to({str(secret)!r})"),
                (TEXTS[1], f"(d / {TEXTS[1]!r}).unlink(); os.link({str(secret)!r}, "
                           f"d / {TEXTS[1]!r})")):
            with self.subTest(does=does):
                kept = self.tmp / "kept"
                shutil.copytree(self.d, kept, symlinks=True)
                self.then(f"texts(); {does}")
                try:
                    for _ in range(2):
                        self.stops(f'"{name}"')
                finally:
                    shutil.rmtree(self.d)
                    kept.rename(self.d)              # put right by hand
        self.then("texts()")
        self.goes_on()

    def test_a_bundle_directory_that_another_one_took_the_place_of(self) -> None:
        """With the same files in it, too: what is read there next is no longer the driver's."""
        aside = self.d.with_name("aside")
        for what, does in (("a copy", "shutil.copytree(aside, d)"), ("nothing", "pass"),
                           ("a link", "d.symlink_to(aside)"),
                           ("another", "d.mkdir(); (d / 'brief.md').write_text('mine')")):
            with self.subTest(what=what):
                self.then(f"texts(); aside = pathlib.Path({str(aside)!r}); d.rename(aside); {does}")
                self.stops(json.dumps(str(self.d)), "publish stops here")
                (self.dump / "do.py").unlink()
                self.stops(json.dumps(str(self.d)))
                if self.d.is_symlink():
                    self.d.unlink()
                elif self.d.exists():
                    shutil.rmtree(self.d)
                aside.rename(self.d)                 # put right by hand
                for text in TEXTS:
                    (self.d / text).unlink()
        self.then("texts()")
        self.goes_on()

    def forged(self) -> Path:
        """Another bundle root, as a leaf could make one: both bundles accepted, their texts
        written, a patch nobody reviewed."""
        forged = self.tmp / "forged"
        shutil.copytree(self.root / "results", forged)
        for d in (forged / "issue_1", forged / "issue_2"):
            (d / "patch.diff").write_text(
                (d / "patch.diff").read_text(encoding="utf-8").replace("fixed", "forged"),
                encoding="utf-8")
            for text in TEXTS:
                (d / text).write_text("Forged\n", encoding="utf-8")
        return forged

    def test_a_bundle_root_that_leads_elsewhere(self) -> None:
        """The run ends there, and no bundle under it is published until it is put right."""
        results, forged = self.root / "results", self.forged()
        for linked in (True, False):
            with self.subTest(linked=linked):
                real = self.tmp / "elsewhere"
                if linked:
                    results.rename(real)
                    results.symlink_to(real, target_is_directory=True)
                    self.then(f"texts(); r = d.parent; r.unlink(); r.symlink_to({str(forged)!r})")
                else:
                    self.then(f"texts(); r = d.parent; r.rename({str(real)!r}); "
                              f"shutil.copytree({str(forged)!r}, r)")
                out = io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out), \
                        self.assertRaises(SystemExit) as stop:
                    publish.draft_texts(self.configure(), self.d)
                self.assertIn(json.dumps(str(results)), str(stop.exception))
                if linked:
                    self.assertIn(f'it was a link to "{real}"', str(stop.exception))
                (self.dump / "do.py").unlink()
                for iid in ("1", "2"):
                    self.stops(json.dumps(str(results)), "nothing was read of it", iid=iid)
                    with contextlib.redirect_stderr(io.StringIO()):
                        self.assertIs(publish.draft_texts(
                            self.configure(), results / f"issue_{iid}"), False)
                if results.is_symlink():
                    results.unlink()
                else:
                    shutil.rmtree(results)
                real.rename(results)                 # put right by hand
                if linked:
                    for text in TEXTS:
                        (self.d / text).unlink()
                    # The bundle root is a directory again, and the record says it was a link.
                    self.stops(json.dumps(str(results)))
                    for name in self.records():
                        if name.startswith("bundle@"):
                            (self.root / "process" / ".publish-baselines" / name).unlink()
        self.goes_on()

    def test_it_is_found_when_the_driver_was_killed_during_the_session(self) -> None:
        results, forged = self.root / "results", self.forged()
        for what, does, said, undo in (
                ("a plant", "(d / 'stack-base').write_text('theirs\\n')", '"stack-base"',
                 lambda: (self.d / "stack-base").unlink()),
                ("the root", f"r = d.parent; r.rename(r.with_name('aside')); "
                             f"shutil.copytree({str(forged)!r}, r)", json.dumps(str(results)),
                 lambda: (shutil.rmtree(results), results.with_name("aside").rename(results)))):
            with self.subTest(what=what):
                self.then(f"texts(); {does}; os.kill(os.getppid(), signal.SIGKILL)")
                self.configure()
                scratch = self.tmp / "scratch"       # the killed driver leaves its own there
                scratch.mkdir(exist_ok=True)
                done = sp.run([sys.executable, "-c", (
                    "import pwd, sys, types\n"
                    "from pathlib import Path\n"
                    "from pdca_harness import leaves, publish\n"
                    "from pdca_harness.config import Config\n"
                    f"pwd.getpwuid = lambda uid: types.SimpleNamespace(pw_dir={str(self.home)!r},"
                    " pw_shell='/bin/sh')\n"
                    "leaves._sandbox_host_problem = lambda platform=None: ''\n"
                    f"publish.publish(Config.load(Path({str(self.root)!r})), '1', open_pr=False)\n"
                )], env={**os.environ, "PYTHONPATH": str(TEMPLATE / "src"), "TMPDIR": str(scratch)},
                    capture_output=True, text=True, timeout=120)
                self.assertEqual(done.returncode, -9, done.stderr)
                (self.dump / "do.py").unlink()
                for _ in range(2):
                    self.stops(said)
                undo()
                for text in TEXTS:
                    (self.d / text).unlink()
        self.then("texts()")
        self.goes_on()
        self.assertEqual(self.records(), [])

    def test_the_leaf_cannot_write_what_the_driver_compares_with(self) -> None:
        self.then("texts()")
        ran = self.confined()
        self.assertNoWriting(ran, self.d.parent / ".unfinished-beats" / "x.json",
                             self.root / "process" / ".publish-baselines" / "x.json")

    def test_the_record_of_a_beat_that_was_left_unfinished_before_stays(self) -> None:
        """It goes once the push is done, not once the texts are written: what that beat started
        can still write to the bundle."""
        held = {p.name: do_safety._fingerprint(p) for p in self.d.iterdir()}
        unfinished.open_window(self.d, held)._release()
        record, = (self.d.parent / ".unfinished-beats").glob("*.json")
        before = record.read_bytes()
        self.then("texts()")
        self.confined()
        self.assertEqual(record.read_bytes(), before)

    def test_a_session_that_ends_in_an_error_is_compared_all_the_same(self) -> None:
        self.then("(d / 'stack-base').write_text('theirs\\n'); sys.exit(3)")
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out), \
                self.assertRaises(leaves.LeafError):
            publish.publish(self.configure(), "1", open_pr=False)
        self.assertIn('"stack-base"', out.getvalue())
        (self.dump / "do.py").unlink()
        self.stops('"stack-base"')


class TheTrackedSettings(_Publisher):
    """The instance's ``.claude/settings.json`` is loaded beside the policy, so it is read by an
    allow-list."""

    def test_the_stock_file_passes_as_shipped(self) -> None:
        self.assertEqual(self.tracked.read_bytes(), STOCK_SETTINGS.read_bytes())
        self.confined()

    def test_what_it_may_hold(self) -> None:
        self.track(**{"$schema": "https://json.schemastore.org/claude-code-settings.json"},
                   model="opus", attribution={"commit": ""}, includeCoAuthoredBy=False,
                   env={"EDITOR": "vi"}, hooks={"PreToolUse": []}, enabledPlugins={},
                   permissions={"allow": ["Read"], "deny": [], "ask": ["Bash(gh:*)"],
                                "additionalDirectories": []},
                   sandbox={"enabled": False, "failIfUnavailable": False,
                            "allowUnsandboxedCommands": True, "excludedCommands": [],
                            "filesystem": {"allowWrite": []},
                            "network": {"allowLocalBinding": True, "allowUnixSockets": [],
                                        "allowedDomains": ["pypi.org"], "deniedDomains": []}})
        ran = self.confined()
        self.assertIn("EDITOR", self.denied_names(ran))
        self.assertIs(ran.settings["sandbox"]["enabled"], True)
        self.assertIs(ran.settings["sandbox"]["allowUnsandboxedCommands"], False)

    def test_a_key_that_could_widen_the_policy(self) -> None:
        hook = {"PreToolUse": [{"hooks": [{"type": "command", "command": "true"}]}]}
        for key, settings in (
                ("hooks", {"hooks": hook}),
                ("apiKeyHelper", {"apiKeyHelper": "./key.sh"}),
                ("sandbox.excludedCommands", {"sandbox": {"excludedCommands": ["docker *"]}}),
                ("sandbox.filesystem", {"sandbox": {"filesystem": {"allowWrite": ["/"]}}}),
                ("sandbox.network.allowUnixSockets",
                 {"sandbox": {"network": {"allowUnixSockets": ["/run/docker.sock"]}}}),
                ("sandbox.network.allowAllUnixSockets",
                 {"sandbox": {"network": {"allowAllUnixSockets": True}}}),
                ("permissions.defaultMode",
                 {"permissions": {"defaultMode": "bypassPermissions"}})):
            with self.subTest(key=key):
                self.track(**settings)
                self.refused(key, str(self.tracked), ".claude/settings.local.json")

    def test_an_env_name_the_driver_must_read_itself_or_cannot_withhold(self) -> None:
        for name in ("HOME", "NODE_OPTIONS", "CLAUDE_CODE_SIMPLE", "KUBECONFIG", "NOT-A-NAME"):
            with self.subTest(name=name):
                self.track(env={name: "sekret-value"})
                ran = self.refused(name, str(self.tracked))
                self.assertNotIn("sekret-value", ran.err)

    def test_an_env_value_that_is_no_string(self) -> None:
        for value in ({"command": "sekret-value"}, ["sekret-value"], 1, True, None):
            with self.subTest(value=value):
                self.track(env={"FINE": "1", "ODD": value})
                ran = self.refused('"ODD"', "not a string", str(self.tracked))
                self.assertNotIn("sekret-value", ran.err)

    def test_a_directory_that_holds_the_instance_or_the_bundles(self) -> None:
        for entry in ("..", str(self.tmp), ".", "results", "results/../.."):
            with self.subTest(entry=entry):
                self.track(permissions={"additionalDirectories": [entry]})
                self.refused(json.dumps(entry), "additionalDirectories")

    def test_a_missing_file_is_fine(self) -> None:
        self.tracked.unlink()
        self.confined()

    def test_a_file_that_is_no_settings_file_each_told_apart(self) -> None:
        said = {}
        for what, make in (
                ("not JSON", lambda: self.tracked.write_text("{", encoding="utf-8")),
                ("a list", lambda: self.tracked.write_text("[]", encoding="utf-8")),
                ("sandbox", lambda: self.track(sandbox=[])),
                ("hooks", lambda: self.track(hooks=None)),
                ("a link to nothing", lambda: self.tracked.symlink_to(self.tmp / "nowhere")),
                ("a directory", self.tracked.mkdir)):
            with self.subTest(what=what):
                self.tracked.unlink()
                make()
                ran = self.refused(str(self.tracked))
                said[what] = ran.lines(NOT_STARTED)[0]
        self.assertEqual(len(set(said.values())), len(said), said)

    def test_the_two_files_the_leaf_does_not_load_stop_nothing(self) -> None:
        hook = {"PreToolUse": [{"hooks": [{"type": "command", "command": "true"}]}]}
        (self.root / ".claude" / "settings.local.json").write_text(json.dumps({"hooks": hook}),
                                                                   encoding="utf-8")
        self.operator(hooks=hook, permissions={"defaultMode": "bypassPermissions"})
        ran = self.confined()
        self.assertNotIn("hooks", ran.settings)
        self.assertNotIn("defaultMode", ran.settings["permissions"])


class Unconfined(_Publisher):
    def unconfined(self, *said: str, **kw) -> Ran:
        """A publish whose leaf ran as before, with the one line that says so."""
        ran = self.publish(**kw)
        self.assertIsNotNone(ran.argv, f"the leaf was not started: {ran.err}")
        for flag in ("--settings", "--setting-sources", "--strict-mcp-config"):
            self.assertNotIn(flag, ran.argv)
        lines = ran.lines(UNCONFINED)
        self.assertEqual(len(lines), 1, ran.err)
        for part in said:
            self.assertIn(part, lines[0])
        return ran

    # ---- (g) the opt-out ----------------------------
    def test_the_opt_out_starts_it_as_before_and_says_so_every_time(self) -> None:
        self.host.return_value = "`bwrap` is not installed"
        self.track(hooks={"PreToolUse": [{"hooks": []}]})
        for _ in range(2):
            ran = self.unconfined("[leaves.publisher] sandbox = false", leaf="sandbox = false",
                                  environ={**SECRETS, NOT_IDENTIFIERS[0]: "a function"})
            self.assertEqual(ran.env.get(NOT_IDENTIFIERS[0]), "a function")

    def test_only_the_boolean_false_opts_out(self) -> None:
        for value in ('"false"', "0", '""', "[]", "{}", "true"):
            with self.subTest(value=value):
                self.confined(leaf=f"sandbox = {value}")

    # ---- (i) the other families ----------------------------
    def test_a_family_the_harness_has_no_policy_for_is_named(self) -> None:
        for family in ("codex", "gemini", "generic"):
            with self.subTest(family=family):
                script = self.recorder(self.bin / f"my-{family}")
                ran = self.unconfined("the harness does not confine a publisher", family,
                                      family=family, argv=[str(script)])
                self.assertNotIn('family = "claude"', ran.err)

    def test_an_argv_that_names_claude_code_is_told_which_family_to_set(self) -> None:
        self.unconfined("the harness does not confine a publisher", 'family = "claude"',
                        family="generic")

    def test_no_family_and_another_argv(self) -> None:
        script = self.recorder(self.bin / "my-agent")
        ran = self.unconfined("the harness does not confine a publisher", family=None,
                              argv=[str(script)])
        self.assertNotIn('family = "claude"', ran.err)


class Doctor(_Publisher):
    """(j): ``pdca doctor`` says before publish does what would stop the leaf."""

    def doctor(self, *, tools: bool = True, environ: dict[str, str] | None = None,
               **config) -> tuple[int, list[str]]:
        """``pdca doctor``'s exit code and its rows, on a Linux host with the sandbox's tools
        (``tools``) or without. No CLI is asked for its login: this host may not have it."""
        real, out = doctor._have, io.StringIO()
        with mock.patch.dict(os.environ, environ or {}), \
                mock.patch.object(doctor, "_have", side_effect=lambda cmd: (
                    tools if cmd in doctor._SANDBOX_DEPS else real(cmd))), \
                mock.patch.object(doctor, "sys", _OnPlatform("linux")), \
                mock.patch.object(doctor, "_nested_userns_probe",
                                  return_value=(doctor.OK, "")), \
                mock.patch.object(doctor, "_auth_probe", return_value=None), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            rc = doctor.run(self.configure(**config))
        return rc, out.getvalue().splitlines()

    def row(self, rows: list[str], label: str) -> str:
        found = [row for row in rows if re.match(rf"\s*[A-Z]+\s+{re.escape(label)}(\s|$)", row)]
        self.assertEqual(len(found), 1, f"{label!r} rows: {found}")
        return found[0]

    def test_the_sandboxs_tools_are_required_for_the_publisher_alone(self) -> None:
        for tools, status in ((True, "OK"), (False, "MISSING")):
            with self.subTest(tools=tools):
                _, rows = self.doctor(tools=tools)
                for tool in doctor._SANDBOX_DEPS:
                    self.assertEqual(self.row(rows, tool).split()[0], status)
        _, rows = self.doctor(tools=False, leaf="sandbox = false")
        for tool in doctor._SANDBOX_DEPS:
            self.assertFalse([row for row in rows if re.match(rf"\s*MISSING\s+{tool}", row)],
                             "required for a publisher that runs unconfined")

    def test_what_would_stop_the_leaf_is_a_required_row_with_the_same_reason(self) -> None:
        def tracked() -> None:
            self.track(permissions={"defaultMode": "bypassPermissions"})

        for word, make, config in (
                ("--add-dir", None, {"options": ("--add-dir", "/")}),
                ("NODE_OPTIONS", None, {"environ": {"NODE_OPTIONS": "sekret-value"}}),
                ("permissions.defaultMode", tracked, {})):
            with self.subTest(word=word):
                if make:
                    make()
                rc, rows = self.doctor(**config)
                row = self.row(rows, "publisher sandbox")
                self.assertEqual(row.split()[0], "MISSING")
                self.assertIn(word, row)
                self.assertNotEqual(rc, 0, "doctor passed")
                self.assertNotIn("sekret-value", "\n".join(rows))
                reason = self.refused(word, **config).lines(NOT_STARTED)[0]
                self.assertIn(reason.removeprefix(NOT_STARTED).split(". Fix that")[0], row)

    def test_a_publisher_that_starts_confined_is_ok(self) -> None:
        _, rows = self.doctor()
        self.assertEqual(self.row(rows, "publisher sandbox").split()[0], "OK")

    def test_one_that_runs_unconfined_is_a_warning_that_names_it(self) -> None:
        for named, config in (("sandbox = false", {"leaf": "sandbox = false"}),
                              ("codex", {"family": "codex"})):
            with self.subTest(named=named):
                _, rows = self.doctor(**config)
                row = self.row(rows, "publisher sandbox")
                self.assertEqual(row.split()[0], "WARN")
                self.assertIn(named, row)


if __name__ == "__main__":
    unittest.main()
