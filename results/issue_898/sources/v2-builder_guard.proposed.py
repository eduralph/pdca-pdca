#!/usr/bin/env python3
"""PreToolUse guard for the leaves that carry it — enforces the STOP discipline.

The Do beat MAY push to a feature/draft branch and open a draft PR (useful for
CI), but no leaf may land work on a base branch or change the repository's
governance: the ready-mark, the merge and everything else on the blocked list
below are the human's Check sign-off, or the driver's, never a model's (docs
01/03 §STOP discipline). This is enforced mechanically here rather than asked of
the model: scoped to the builder and publisher subagents via a PreToolUse hook,
so the human and the driver's accept step can still mark PRs ready.

Blocked, for ``gh``: ``pr ready|merge|edit|close|reopen|lock|unlock``, ``pr review
--approve``, ``api`` with any method but GET or with a field or input (an implicit
POST), ``secret``, ``variable``, ``release``, ``issue
edit|close|reopen|delete|transfer|lock|unlock|pin|unpin``, ``repo
edit|delete|rename|archive|unarchive|sync|deploy-key``, ``auth`` other than
``status``, ``workflow enable|disable``, ``alias set|import``.

Blocked, for ``git push`` (and ``send-pack``, ``http-push``, ``subtree push``): a
destination of ``main``, ``master`` or ``release/<x>`` (``refs/heads/`` or not), a
wildcard destination, a force or delete in any spelling (``--force``, ``-f``,
``--force-with-lease``, ``--delete``, ``-d``, a ``+`` or empty-source refspec),
``--mirror``, ``--all``, ``--branches``, ``--prune``, and config that can move the
destination: ``-c`` / ``--config-env`` / ``GIT_CONFIG_*`` setting ``remote.*``,
``push.*``, ``branch.*`` or ``url.*``. For every ``git`` command: an alias or include
set on the command line or through ``GIT_CONFIG_*``, and ``git config`` writing any of
those sections. A verb this guard does not know may be an alias, so it is judged as a
push.

Command substitution anywhere in a ``gh`` or ``git push`` command is blocked as
unverifiable, and so is a variable where it could change what the command does.

Each command of a compound line is judged on its own, past leading ``VAR=value``
assignments and redirections, and past the ``gh`` / ``git`` global options before the verb
(``gh -R o/r``, ``git -C /repo``). Any later word that names ``gh``, ``git`` or a shell is
judged as a command too, so a wrapper and its flags (``timeout -k 5 60``, ``env -i``,
``flock /tmp/l``) cannot hide one. A shell string (``sh -c``, ``eval``, ``env -S``, a
here-string or heredoc or literal text fed to a shell) and the inside of a substitution are
commands too. Other quoted text is not, nor is a comment or a heredoc body: ``git commit -m
'x; gh pr merge'`` passes.

This is a backstop for a confused model, not the trust boundary. It reads text, so what
is only known at run time gets past it: a command wholly built from variables, a script
file, a quoted command line handed to a program other than a shell, ``python -c``, a config
file edited by hand, or ``git push origin HEAD`` while on ``main``. What keeps a leaf from
making a publish real is what it is handed: the publisher leaf is spawned with no credential
and no remote (``leaves.run_publish``).

Protocol (Claude Code hooks): read the tool call as JSON on stdin; exit 0 to
allow, exit 2 to block (stderr is shown to the model).

Two more protocols for the same rules, with the same exit codes:
``builder_guard.py --command "<command line>"`` judges a command line, and
``builder_guard.py --argv <tool> <arg>...`` judges one call whose arguments are already
split, exactly as the tool will get them. pdca_harness.guard's ``gh`` and ``git`` PATH
shims use the second, so non-claude leaves get the SAME single-sourced rules with no
quoting left to re-read.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import sys

# `gh <verb> <sub>` that are never a leaf's: None blocks the verb whole.
BLOCKED: dict[str, frozenset[str] | None] = {
    "secret": None,
    "variable": None,
    "release": None,
    "pr": frozenset({"ready", "merge", "edit", "close", "reopen", "lock", "unlock"}),
    "issue": frozenset({"edit", "close", "reopen", "delete", "transfer", "lock", "unlock",
                        "pin", "unpin"}),
    "repo": frozenset({"edit", "delete", "rename", "archive", "unarchive", "sync",
                       "deploy-key"}),
    "auth": frozenset({"login", "logout", "refresh", "setup-git", "switch", "token",
                       "git-credential"}),
    "workflow": frozenset({"enable", "disable"}),
    "alias": frozenset({"set", "import"}),
}
_GH_VALUE_OPTS = frozenset({"-R", "--repo"})
# `gh api`'s short flags that take a value: one of these ends a cluster like `-iXPUT`.
_GH_API_VALUE_FLAGS = frozenset("HpqtRXfF")

# `git push` long options that force, delete or push more than the branch named. git
# accepts any unique prefix of a long option, so these are matched by prefix.
_PUSH_BLOCKED = ("force", "force-with-lease", "force-if-includes", "delete", "mirror",
                 "all", "branches", "prune")
_PUSH_VALUE_OPTS = frozenset({"repo", "receive-pack", "exec", "push-option"})
_GIT_VALUE_OPTS = frozenset({"-C", "-c", "--git-dir", "--work-tree", "--namespace",
                             "--config-env", "--super-prefix", "--attr-source"})
_PUSH_VERBS = frozenset({"push", "send-pack", "http-push", "subtree"})
# git runs a built-in before it looks for an alias of that name, so these verbs mean what
# they say. Any other may be an alias, so it is judged as a push; leaving a real command
# off this list only costs a false block when it names a base branch or a force.
_GIT_VERBS = frozenset("""
    add am annotate apply archive bisect blame branch bugreport bundle cat-file check-attr
    check-ignore check-mailmap check-ref-format checkout checkout-index cherry cherry-pick
    clean clone column commit commit-graph commit-tree config count-objects credential
    describe diff diff-files diff-index diff-tree difftool fast-export fast-import fetch
    fetch-pack filter-branch for-each-ref format-patch fsck gc grep hash-object help
    index-pack init interpret-trailers lfs log ls-files ls-remote ls-tree maintenance merge
    merge-base merge-file merge-tree mergetool mktag mktree mv name-rev notes pack-objects
    pack-refs patch-id prune pull range-diff read-tree rebase reflog remote repack replace
    request-pull rerere reset restore rev-list rev-parse revert rm shortlog show show-branch
    show-ref sparse-checkout stage stash status submodule switch symbolic-ref tag
    unpack-objects update-index update-ref var verify-commit verify-tag version whatchanged
    worktree write-tree
""".split())
# Config that changes what a git verb means, whatever the verb; and config that can move
# where a push lands with no refspec on the command line. Section names ignore case.
_CONFIG_REDEFINES_VERB = frozenset({"alias", "include", "includeif"})
_CONFIG_REDIRECTS_PUSH = frozenset({"remote", "push", "branch", "url"})
_CONFIG_FILES = ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM", "GIT_CONFIG")
_GIT_CONFIG_WRITES = frozenset({"--add", "--replace-all", "--unset", "--unset-all",
                                "--rename-section", "--remove-section"})
_GIT_CONFIG_READS = frozenset({"--get", "--get-all", "--get-regexp", "--get-urlmatch",
                               "--list", "-l"})
_GIT_CONFIG_VALUE_OPTS = frozenset({"--file", "-f", "--blob", "--type", "--default",
                                    "--comment", "--value"})

# Words that may come before a command with nothing to judge in them.
_KEYWORDS = frozenset({"if", "then", "elif", "else", "fi", "do", "done", "while", "until",
                       "!", "}", "coproc", "function"})
# Commands whose arguments are text, even when a word of it is `git`. Any other command may
# be running the rest of its line (see _line_reason). Only as the first word: a later `echo`
# can be the lock file of `flock echo gh …`.
_TEXT_COMMANDS = frozenset({"echo", "printf", "grep", "egrep", "fgrep", "rg", "ag", "man",
                            "which", "whereis", "whatis", "type", "for", "case", "select"})
_SHELLS = frozenset({"sh", "bash", "dash", "zsh", "ksh"})
_SHELL_VALUE_OPTS = frozenset({"-o", "+o", "-O", "+O", "--rcfile", "--init-file"})
_DECLARATIONS = frozenset({"export", "declare", "typeset", "readonly", "local"})
_FIND_EXEC = frozenset({"-exec", "-execdir", "-ok", "-okdir"})

_ASSIGNMENT = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)\+?=")
_PARAMETER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*|[0-9@*#?$!-]")
_FD_WORD = re.compile(r"[0-9]+|\{[A-Za-z_][A-Za-z0-9_]*\}")
_BRACE_LIST = re.compile(r"\{([^{}]*,[^{}]*)\}")
_BRACE_ALTERNATIVE = re.compile(r"[A-Za-z_0-9@*#?$!-]+(?:\[[^\]]*\])?:?[-=+?](.+)", re.DOTALL)
_PLAIN_VARIABLE = re.compile(r"\$(?:([A-Za-z_][A-Za-z0-9_]*)|\{([A-Za-z_][A-Za-z0-9_]*)\})")
_GLOB = re.compile(r"[*?\[]")
_WORD_END = " \t\r\n;&|()<>"
_REDIRECTS = ("&>>", "&>", "<<<", "<<-", "<<", "<&", "<>", "<", ">>", ">&", ">|", ">")
_OPERATORS = (";;&", ";;", ";&", "&&", "||", "|&", ";", "&", "|")

_BLOCK_MSG = (
    "Blocked by the STOP discipline: {what} is not a leaf's to do. A leaf may read, "
    "push a feature branch and open a DRAFT PR (the publisher leaf not even that: the "
    "driver does it); the rest happens at human Check sign-off (docs 03 §STOP discipline)."
)
_SUBST_MSG = (
    "Blocked by the STOP discipline: a `gh` or `git push` command carrying command "
    "substitution, or a variable that could change what it does, cannot be statically "
    "verified — write its arguments literally (`--body-file` for a PR or issue body)."
)


def _block(what: str) -> str:
    return _BLOCK_MSG.format(what=what)


# ----------------------------------------------------------------------------
# Reading a command line the way a shell does.
# ----------------------------------------------------------------------------
class _Unreadable(Exception):
    """Text this lexer cannot read the way every shell would: see :func:`_commands`."""


class _Word(str):
    """One shell word after quote removal; an expansion keeps its source text. ``subst``:
    it holds a command substitution. ``var``: it holds any other expansion, or an escape
    this guard does not decode. ``bare``: an expansion sits outside quotes, so the word may
    split into several."""

    subst = False
    var = False
    bare = False

    @property
    def dynamic(self) -> bool:
        return self.subst or self.var


class _Parts:
    """A word while it is being read."""

    def __init__(self) -> None:
        self.text: list[str] = []
        self.subst = False
        self.var = False
        self.bare = False

    def word(self) -> _Word:
        word = _Word("".join(self.text))
        word.subst, word.var, word.bare = self.subst, self.var, self.bare
        return word


class _Command:
    """One simple command: its words, what a heredoc or here-string feeds it, and the
    command piped into it."""

    def __init__(self, words: list[_Word] | None = None) -> None:
        self.words = words or []
        self.stdin: str | None = None
        self.piped_from: _Command | None = None


class _Lexer:
    """Splits text into simple commands the way bash does, so quoting cannot hide a verb
    and quoted text cannot fake one. Every command lands in ``commands``, wherever it sits:
    the inside of a substitution, a subshell, a function body, an ``if``."""

    def __init__(self, text: str, commands: list[_Command] | None = None) -> None:
        self.text = text
        self.pos = 0
        self.commands = [] if commands is None else commands
        self.heredocs: list[tuple[_Command, str, bool, bool]] = []
        self.arithmetic = 0  # inside `((` or `$((`, where `<<` is a shift

    def read(self) -> list[_Command]:
        self._list(closing=False)
        return self.commands

    def _peek(self, offset: int = 0) -> str:
        i = self.pos + offset
        return self.text[i] if i < len(self.text) else ""

    def _end(self, command: _Command, piped: bool = False) -> _Command:
        """Close ``command``, and return the one that follows it."""
        if not command.words:
            return command  # keeps `piped_from` across `echo x |<newline>sh`
        self.commands.append(command)
        following = _Command()
        if piped:
            following.piped_from = command
        return following

    def _list(self, closing: bool) -> None:
        """Read commands up to the end of the text or, when ``closing``, up to the ``)``
        that closes this level. A heredoc opened in a level dies with it: its body must
        start before the ``)``, so what follows is read as commands, which at worst costs
        a false block on a shell that reads on."""
        outer_heredocs, self.heredocs = self.heredocs, []
        command = _Command()
        opened: list[bool] = []  # the parens open at this level; True for a `((`
        cases = 0
        while True:
            c = self._peek()
            if not c:
                if closing or opened:
                    raise _Unreadable("unbalanced parentheses")
                break
            if c in " \t\r":
                self.pos += 1
            elif c == "\\" and self._peek(1) == "\n":
                self.pos += 2
            elif c == "#":
                end = self.text.find("\n", self.pos)
                self.pos = len(self.text) if end < 0 else end
            elif c == "\n":
                self.pos += 1
                command = self._end(command)
                self._read_heredocs()
            elif c == ")":
                self.pos += 1
                command = self._end(command)
                if opened:
                    if opened.pop():
                        self.arithmetic -= 1
                        if self._peek() == ")":
                            self.pos += 1
                elif closing and not cases:
                    break
            elif c == "(":
                is_arithmetic = self._peek(1) == "(" and not command.words
                self.pos += 2 if is_arithmetic else 1
                self.arithmetic += is_arithmetic
                opened.append(is_arithmetic)
                command = self._end(command)
            elif c in "<>" and self._peek(1) == "(":
                self.pos += 1
                start = self.pos
                self._substitution()
                parts = _Parts()
                parts.subst = True
                parts.text.append(self.text[start - 1:self.pos])
                command.words.append(parts.word())
            elif c in "<>" or self.text.startswith("&>", self.pos):
                self._redirect(command)
            elif c in ";&|":
                op = next(o for o in _OPERATORS if self.text.startswith(o, self.pos))
                self.pos += len(op)
                command = self._end(command, piped=op in ("|", "|&"))
            else:
                word = self._word()
                if self._peek() in ("<", ">") and _FD_WORD.fullmatch(word):
                    continue  # `2>file`: the 2 is no argument, and no command either
                if word == "{":
                    command = self._end(command)
                    continue
                if all(earlier in _KEYWORDS for earlier in command.words):
                    cases += (word == "case") - (word == "esac")
                command.words.append(word)
        self._end(command)
        self.heredocs = outer_heredocs

    def _redirect(self, command: _Command) -> None:
        op = next(o for o in _REDIRECTS if self.text.startswith(o, self.pos))
        self.pos += len(op)
        if op in ("<<", "<<-") and self.arithmetic:
            return
        while self._peek() in (" ", "\t"):
            self.pos += 1
        if not self._peek() or self._peek() in _WORD_END:
            return
        start = self.pos
        target = self._word()
        if op == "<<<":
            command.stdin = str(target)
        elif op in ("<<", "<<-"):
            expands = not re.search(r"['\"\\]", self.text[start:self.pos])
            self.heredocs.append((command, str(target), op == "<<-", expands))

    def _line(self) -> str:
        end = self.text.find("\n", self.pos)
        if end < 0:
            line, self.pos = self.text[self.pos:], len(self.text)
        else:
            line, self.pos = self.text[self.pos:end], end + 1
        return line

    def _read_heredocs(self) -> None:
        pending, self.heredocs = self.heredocs, []
        for command, delimiter, strip_tabs, expands in pending:
            lines: list[str] = []
            while self.pos < len(self.text):
                line = self._line()
                while (expands and self.pos < len(self.text)
                       and (len(line) - len(line.rstrip("\\"))) % 2):
                    line = line[:-1] + self._line()
                if strip_tabs:
                    line = line.lstrip("\t")
                if line == delimiter:
                    break
                lines.append(line)
            command.stdin = "\n".join(lines)
            if expands:
                _Lexer(command.stdin, self.commands)._expansions()

    def _expansions(self) -> None:
        """Run what an unquoted heredoc's body runs: its substitutions, and only those."""
        parts = _Parts()
        while self.pos < len(self.text):
            c = self._peek()
            if c == "\\":
                self.pos += 2
            elif c == "$":
                self._dollar(parts, quoted=True)
            elif c == "`":
                self._backtick(parts, in_dquote=True)
            else:
                self.pos += 1

    def _word(self) -> _Word:
        parts = _Parts()
        while True:
            c = self._peek()
            if not c or c in _WORD_END:
                return parts.word()
            if c == "\\":
                if self._peek(1) != "\n":
                    parts.text.append(self._peek(1))
                self.pos += 2
            elif c == "'":
                end = self.text.find("'", self.pos + 1)
                if end < 0:
                    raise _Unreadable("unterminated single quote")
                parts.text.append(self.text[self.pos + 1:end])
                self.pos = end + 1
            elif c == '"':
                self._dquote(parts)
            elif c == "$":
                self._dollar(parts, quoted=False)
            elif c == "`":
                self._backtick(parts, in_dquote=False)
            else:
                parts.text.append(c)
                self.pos += 1
                if c == "{" and _BRACE_LIST.match(self.text, self.pos - 1):
                    parts.var = parts.bare = True  # brace expansion: several words at run time

    def _dquote(self, parts: _Parts) -> None:
        self.pos += 1
        while True:
            c = self._peek()
            if not c:
                raise _Unreadable("unterminated double quote")
            if c == '"':
                self.pos += 1
                return
            if c == "\\":
                following = self._peek(1)
                if following == "\n":
                    pass
                elif following and following in '$`"\\':
                    parts.text.append(following)
                else:
                    parts.text.append(c + following)
                self.pos += 2
            elif c == "$":
                self._dollar(parts, quoted=True)
            elif c == "`":
                self._backtick(parts, in_dquote=True)
            else:
                parts.text.append(c)
                self.pos += 1

    def _dollar(self, parts: _Parts, quoted: bool) -> None:
        start = self.pos
        following = self._peek(1)
        if following == "(":
            self.pos += 1
            self._substitution()
            parts.subst = True
        elif following == "{":
            self._brace(parts)
            parts.var = True
        elif following == "'" and not quoted:
            self._ansi_c(parts)
            return
        elif following == '"' and not quoted:
            self.pos += 1
            self._dquote(parts)
            return
        else:
            match = _PARAMETER.match(self.text, self.pos + 1)
            if not match:
                parts.text.append("$")
                self.pos += 1
                return
            self.pos = match.end()
            parts.var = True
        parts.bare = parts.bare or not quoted
        parts.text.append(self.text[start:self.pos])

    def _substitution(self) -> None:
        """Read a ``$(…)``, ``$((…))`` or ``<(…)`` whose ``(`` is next."""
        is_arithmetic = self._peek(1) == "("
        self.pos += 1
        self.arithmetic += is_arithmetic
        self._list(closing=True)
        self.arithmetic -= is_arithmetic

    def _brace(self, parts: _Parts) -> None:
        """Read a ``${…}``. Quotes inside one follow rules that differ by operator and by
        shell, so they are not read at all: see :func:`_commands`. The text of a ``:-`` and
        the like is what the word becomes at run time, so it may be a command line itself."""
        self.pos += 2
        start = self.pos
        depth = 1
        while depth:
            c = self._peek()
            if not c or c in "'\"":
                raise _Unreadable("a quote inside ${…}, or no closing brace")
            if c == "\\":
                self.pos += 2
            elif c == "`":
                self._backtick(parts, in_dquote=True)
            elif self.text.startswith("$(", self.pos):
                self.pos += 1
                self._substitution()
                parts.subst = True
            elif self.text.startswith("${", self.pos):
                self.pos += 2
                depth += 1
            else:
                depth -= c == "}"
                self.pos += 1
        alternative = _BRACE_ALTERNATIVE.match(self.text, start, self.pos - 1)
        if alternative:
            _Lexer(alternative.group(1), self.commands).read()

    def _ansi_c(self, parts: _Parts) -> None:
        """Read a ``$'…'``. bash reads ``\\'`` inside one as a quote and dash as the end of
        the string, so a line holding one is not read at all: see :func:`_commands`."""
        self.pos += 2
        start = self.pos
        while True:
            c = self._peek()
            if not c or (c == "\\" and self._peek(1) == "'"):
                raise _Unreadable("an escaped quote inside $'…', or no closing quote")
            if c == "'":
                break
            self.pos += 2 if c == "\\" else 1
        body = self.text[start:self.pos]
        self.pos += 1
        parts.var = parts.var or "\\" in body
        parts.text.append(body)

    def _backtick(self, parts: _Parts, in_dquote: bool) -> None:
        start = self.pos
        self.pos += 1
        inner: list[str] = []
        while True:
            c = self._peek()
            if not c:
                raise _Unreadable("unterminated backtick")
            if c == "`":
                self.pos += 1
                break
            following = self._peek(1)
            if c == "\\" and following and (following in "`$\\"
                                            or (in_dquote and following == '"')):
                inner.append(following)
                self.pos += 2
            else:
                inner.append(c)
                self.pos += 1
        _Lexer("".join(inner), self.commands).read()
        parts.subst = True
        parts.bare = parts.bare or not in_dquote
        parts.text.append(self.text[start:self.pos])


def _naive_commands(text: str) -> list[_Command]:
    """``text`` split on every operator, quotes or not, with the quotes left out."""
    commands = []
    for chunk in re.split(r"[;&|()\n]+", text):
        words = []
        for raw in chunk.split():
            word = _Word(re.sub(r"[\\'\"]", "", raw))
            # The split cuts `$(` in two, leaving the `$` on the word it interrupts.
            word.subst = "`" in raw or raw.endswith("$")
            word.var = "$" in raw
            word.bare = word.dynamic
            words.append(word)
        if words:
            commands.append(_Command(words))
    return commands


def _commands(text: str) -> list[_Command]:
    """The simple commands of ``text``. Text the lexer cannot read faithfully (an
    unbalanced quote, or a construct whose quoting differs between shells) is split
    naively as well, so a command in it is still seen; the cost is a possible false block
    on quoted text that reads like a blocked command. What it read before that point stays:
    a shell runs a line before it reaches a broken one."""
    lexer = _Lexer(text)
    try:
        return lexer.read()
    except _Unreadable:
        return lexer.commands + _naive_commands(text)


# ----------------------------------------------------------------------------
# The rules.
# ----------------------------------------------------------------------------
def _short_flags(arg: str, value_flags: frozenset[str] | str):
    """The flags of a short-flag word like ``-iXPUT``, each with the rest of the word. A
    flag that takes a value ends the word."""
    for i, flag in enumerate(arg[1:], start=2):
        yield flag, arg[i:]
        if flag in value_flags:
            return


def _gh_api_reason(args: list[_Word]) -> str:
    # An unquoted expansion can split into flags, and any word opening with one can be one.
    if any(w.dynamic and (w.bare or w.startswith("$")) for w in args):
        return _SUBST_MSG

    def method_reason(method: str) -> str:
        return "" if method.upper() == "GET" else _block(f"`gh api` with method {method or '?'}")

    for i, arg in enumerate(args):
        following = args[i + 1] if i + 1 < len(args) else ""
        name = arg.split("=", 1)[0]
        if name == "--method":
            reason = method_reason(arg.split("=", 1)[1] if "=" in arg else following)
            if reason:
                return reason
        elif name in ("--field", "--raw-field", "--input"):
            return _block(f"`gh api {name}` (an implicit POST)")
        elif arg.startswith("-") and not arg.startswith("--"):
            for flag, rest in _short_flags(arg, _GH_API_VALUE_FLAGS):
                if flag in "fF":
                    return _block(f"`gh api -{flag}` (an implicit POST)")
                if flag == "X":
                    reason = method_reason(rest.lstrip("=") or following)
                    if reason:
                        return reason
    return ""


def _gh_positionals(args: list[_Word]) -> list[_Word]:
    """The words of a ``gh`` command that are not flags, past the value of ``-R``."""
    positional: list[_Word] = []
    i = 0
    while i < len(args):
        if args[i] in _GH_VALUE_OPTS:
            i += 2
            continue
        if not args[i].startswith("-"):
            positional.append(args[i])
        i += 1
    return positional


def _gh_reason(args: list[_Word]) -> str:
    if any(w.subst for w in args):
        return _SUBST_MSG
    verb, sub = (_gh_positionals(args) + [_Word(""), _Word("")])[:2]
    if verb.dynamic:
        return _SUBST_MSG
    if verb == "api":
        return _gh_api_reason(args)
    if verb == "pr" and sub == "review":
        for arg in args:
            if arg.startswith("--approve") or (
                    arg.startswith("-") and not arg.startswith("--")
                    and any(flag == "a" for flag, _ in _short_flags(arg, "bF"))):
                return _block("`gh pr review --approve`")
    if verb not in BLOCKED:
        return ""
    subs = BLOCKED[verb]
    if subs is None or sub in subs:
        return _block(f"`gh {verb}{' ' + sub if subs else ''}`")
    return _SUBST_MSG if sub.dynamic else ""


def _base_branch(ref: str) -> bool:
    """Whether a push destination names a base branch, or may (a wildcard)."""
    name = re.sub(r"^(refs/)?(heads/)?", "", ref)
    return "*" in name or name in ("main", "master") or name.startswith("release/")


def _refspec_reason(refspec: str) -> str:
    if refspec.startswith("+"):
        return _block(f"a force-push (`{refspec}`)")
    src, colon, dst = refspec.partition(":")
    if colon and not src:
        return _block(f"`git push` with an empty source (`{refspec}`: a delete, or every "
                      "matching branch)")
    if _base_branch(dst or src):
        return _block(f"`git push` to a base branch (`{refspec}`)")
    return ""


def _git_push_reason(args: list[_Word]) -> str:
    positional: list[_Word] = []
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            positional += args[i:]
            break
        if arg.startswith("--"):
            name = arg[2:].split("=", 1)[0]
            if any(option.startswith(name) for option in _PUSH_BLOCKED):
                return _block(f"`git push {arg}`")
            if "=" not in arg and name in _PUSH_VALUE_OPTS:
                i += 1
        elif arg.startswith("-"):
            for flag, rest in _short_flags(arg, "o"):
                if flag in "fd":
                    return _block(f"`git push {arg}`")
                if flag == "o" and not rest:
                    i += 1
        else:
            positional.append(arg)
    if any(word.dynamic for word in positional):
        return _SUBST_MSG
    # The first positional is the repository, not a refspec (builtin/push.c); a remote
    # called `main` is not worth telling apart from a mistyped destination.
    if positional and re.fullmatch(r"main|master|release/.+", positional[0]):
        return _block(f"`git push {positional[0]}` (a base branch, with no remote named)")
    for refspec in positional[1:]:
        reason = _refspec_reason(refspec)
        if reason:
            return reason
    return ""


def _section(key: str) -> str:
    return key.partition(".")[0].lower()


def _git_config_reason(args: list[_Word]) -> str:
    """``git config`` writing a key that changes what a verb means or where a push lands."""
    positional: list[_Word] = []
    writes = False
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg in _GIT_CONFIG_READS:
            return ""
        if arg in _GIT_CONFIG_VALUE_OPTS:
            i += 1
        elif arg in _GIT_CONFIG_WRITES:
            writes = True
        elif not arg.startswith("-"):
            positional.append(arg)
    if positional and positional[0] in ("get", "list"):
        return ""
    if positional and positional[0] in ("set", "unset", "rename-section", "remove-section"):
        writes = True
        positional = positional[1:]
    if not positional or not (writes or len(positional) > 1):
        return ""
    if positional[0].dynamic:
        return _SUBST_MSG
    if _section(positional[0]) in _CONFIG_REDEFINES_VERB | _CONFIG_REDIRECTS_PUSH:
        return _block(f"`git config {positional[0]}` (it can change what a git command does "
                      "or where a push lands)")
    return ""


def _git_global_options(args: list[_Word]) -> tuple[int, list[str]]:
    """Where a ``git`` command's verb sits, and the config keys its options set."""
    keys: list[str] = []
    i = 0
    while i < len(args) and args[i].startswith("-"):
        arg = args[i]
        if arg in ("-c", "--config-env") and i + 1 < len(args):
            keys.append(args[i + 1].partition("=")[0])
        elif arg.startswith("--config-env="):
            keys.append(arg.partition("=")[2].partition("=")[0])
        i += 2 if arg in _GIT_VALUE_OPTS else 1
    return i, keys


def _env_config_keys(env: dict[str, str]) -> list[str]:
    """The config keys ``GIT_CONFIG_KEY_<n>`` and ``GIT_CONFIG_PARAMETERS`` set in ``env``."""
    keys = [value for name, value in env.items() if name.startswith("GIT_CONFIG_KEY_")]
    parameters = env.get("GIT_CONFIG_PARAMETERS")
    if parameters:
        try:
            keys += [entry.partition("=")[0] for entry in shlex.split(parameters)]
        except ValueError:
            keys.append("alias.unreadable")
    return keys


def _git_reason(args: list[_Word], env: dict[str, str]) -> str:
    i, keys = _git_global_options(args)
    keys += _env_config_keys(env)
    sections = {_section(key) for key in keys}
    if sections & _CONFIG_REDEFINES_VERB:
        return _block("`git` with an alias or include set for one command")
    if any("$" in key or "`" in key for key in keys):
        return _SUBST_MSG
    verb = args[i] if i < len(args) else _Word("")
    rest = args[i + 1:]
    if verb.dynamic:
        return _SUBST_MSG
    if verb == "config":
        return _git_config_reason(rest)
    if verb == "subtree":
        if "push" not in rest:
            return ""
        rest = rest[rest.index("push") + 1:]
    if not verb or (verb in _GIT_VERBS and verb not in _PUSH_VERBS):
        return ""
    if any(word.subst for word in args):
        return _SUBST_MSG
    if sections & _CONFIG_REDIRECTS_PUSH:
        return _block("`git push` with config that can move its destination")
    if any(name in env for name in _CONFIG_FILES):
        return _block("`git push` with a config file named on the command line, which can "
                      "move its destination")
    reason = _git_push_reason(rest)
    if reason and verb not in _PUSH_VERBS:
        return _block(f"`git {verb}`, which may be an alias of `push`, with a base branch or "
                      "a force in its arguments (spell the verb out if it is not)")
    return reason


def _piped_text(command: _Command) -> str:
    """What ``command`` will read on stdin, when the line says."""
    if command.stdin is not None:
        return command.stdin
    source = command.piped_from
    if source is None or not source.words:
        return ""
    name = os.path.basename(source.words[0])
    args = source.words[1:]
    if name == "echo":
        return " ".join(a for a in args if a not in ("-n", "-e", "-E"))
    if name == "printf":
        return " ".join(args).replace("\\n", "\n")
    return source.stdin or "" if name == "cat" else ""


def _shell_script(name: str, args: list[_Word], command: _Command) -> str:
    """The command text a shell or ``eval`` will run, as far as the line shows it."""
    if name == "eval":
        return " ".join(args)
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg in _SHELL_VALUE_OPTS:
            i += 1
        elif arg == "--":
            break
        elif arg.startswith("--"):
            continue
        elif arg.startswith(("-", "+")):
            if "c" in arg:
                script = args[i:i + 1]
                if script == ["--"]:
                    script = args[i + 1:i + 2]
                return " ".join(script)
            if "s" in arg:
                break
        else:
            return ""  # a script file, which this guard does not read
    return _piped_text(command)


def _env_split_string(flag: str, following: list[_Word]) -> str | None:
    """The command line in ``env``'s ``-S`` / ``--split-string`` flag, or None."""
    if flag.startswith("--"):
        name, _, value = flag[2:].partition("=")
        if not name or not "split-string".startswith(name):
            return None
    elif "S" in flag:
        value = flag.split("S", 1)[1]
    else:
        return None
    return " ".join(([value] if value else []) + following)


def _find_reason(args: list[_Word], scope: dict[str, str]) -> str:
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg not in _FIND_EXEC:
            continue
        words: list[_Word] = []
        while i < len(args) and args[i] not in (";", "+"):
            word = _Word(args[i])
            word.var, word.bare = args[i].var, args[i].bare
            # `{}` is whatever find turns up.
            word.subst = args[i].subst or "{}" in args[i]
            words.append(word)
            i += 1
        reason = _command_reason(_Command(words), dict(scope))
        if reason:
            return reason
    return ""


def _dynamic_head_reason(head: _Word, args: list[_Word], scope: dict[str, str],
                         command: _Command) -> str:
    """A command word only known at run time: expand it if this line shows what it holds,
    and judge what the rest of the line shows, as ``gh`` arguments, as ``git push``
    arguments, and as a shell's."""
    listed = _BRACE_LIST.fullmatch(head)
    if listed:
        return _head_reason([_Word(w) for w in listed.group(1).split(",")] + args, scope,
                            command)
    variable = _PLAIN_VARIABLE.fullmatch(head)
    if variable:
        value = scope.get(variable.group(1) or variable.group(2))
        if value is not None:
            reason = block_reason(" ".join([value, *args]), {
                k: v for k, v in scope.items() if k != (variable.group(1) or variable.group(2))})
            if reason:
                return reason
    gh_verb = (_gh_positionals(args) + [""])[0]
    if gh_verb == "api" or gh_verb in BLOCKED:
        reason = _gh_reason(args)
        if reason:
            return reason
    i, _ = _git_global_options(args)
    if i < len(args) and args[i] in _PUSH_VERBS:
        reason = _git_reason(args, scope)
        if reason:
            return reason
    return block_reason(_shell_script("sh", args, command), scope)


def _head_reason(words: list[_Word], scope: dict[str, str], command: _Command) -> str:
    """What ``words[0]`` would do, run with the rest as its arguments, if it is a command
    this guard judges; "" for any other."""
    head, args = words[0], words[1:]
    if head.dynamic or _GLOB.search(head):
        return _dynamic_head_reason(head, args, scope, command)
    name = os.path.basename(head)
    if name in _SHELLS or name == "eval":
        return block_reason(_shell_script(name, args, command), scope)
    if name == "find":
        return _find_reason(args, scope)
    if name == "gh":
        return _gh_reason(args)
    if name == "git":
        return _git_reason(args, scope)
    if name.startswith("git-"):
        return _git_reason([_Word(name[4:]), *args], scope)
    return ""


def _line_reason(words: list[_Word], scope: dict[str, str], command: _Command) -> str:
    """The violation in a command line: in its first word, or in any later word that the
    first may be running in turn (``timeout -k 5 60 gh …``, ``flock /tmp/l git push …``,
    ``$WRAP gh …``). No table of wrappers and their flags is kept, so one it would miss
    cannot hide a command; the cost is a false block on ``mytool git push origin main``."""
    if os.path.basename(words[0]) in _TEXT_COMMANDS:
        return ""
    appended: list[_Word] = []
    env_flags = False
    for i, word in enumerate(words):
        name = os.path.basename(word)
        match = _ASSIGNMENT.match(word)
        if i and match:
            scope = {**scope, match.group(1): word[match.end():]}
            continue
        if env_flags and word.startswith("-"):
            script = _env_split_string(word, words[i + 1:])
            if script is not None:
                return block_reason(script, scope)
        env_flags = env_flags or name == "env"
        if name == "xargs":
            # xargs appends what it reads, and nothing here can tell what that is.
            unknown = _Word("{xargs input}")
            unknown.subst = True
            appended = [unknown]
        reason = _head_reason(words[i:] + appended, scope, command)
        if reason:
            return reason
        # These read the rest of the line themselves.
        if name in _SHELLS or name in ("eval", "find") or (
                i == 0 and (name in ("gh", "git") or name.startswith("git-"))):
            return ""
    return ""


def _command_reason(command: _Command, ambient: dict[str, str]) -> str:
    """The STOP-discipline violation in one simple command, or "". ``ambient`` holds the
    assignments earlier commands of the line made; a bare assignment adds to it."""
    words = command.words
    assigned: dict[str, str] = {}
    i = 0
    while i < len(words):
        match = _ASSIGNMENT.match(words[i])
        if match:
            assigned[match.group(1)] = words[i][match.end():]
        elif words[i] not in _KEYWORDS:
            break
        i += 1
    if i >= len(words):
        ambient.update(assigned)
        return ""
    if os.path.basename(words[i]) in _DECLARATIONS:
        for word in words[i + 1:]:
            match = _ASSIGNMENT.match(word)
            if match:
                ambient[match.group(1)] = word[match.end():]
        return ""
    return _line_reason(words[i:], {**ambient, **assigned}, command)


def block_reason(command: str, env: dict[str, str] | None = None) -> str:
    """The STOP-discipline violation in ``command``, or "" if it passes."""
    ambient = dict(env or {})
    for parsed in _commands(command):
        reason = _command_reason(parsed, ambient)
        if reason:
            return reason
    return ""


def argv_reason(argv: list[str]) -> str:
    """The violation in one call whose arguments are already split (the PATH shims). No
    quoting is left to read, so a word is what the tool will get. The shell has already
    expanded an assignment before the call into the environment this runs in; of those,
    only what sets git config for the call counts, as a leaf's scrubbed environment names
    its own config files."""
    env = {name: value for name, value in os.environ.items()
           if name == "GIT_CONFIG_PARAMETERS" or name.startswith("GIT_CONFIG_KEY_")}
    return _command_reason(_Command([_Word(word) for word in argv]), env)


def _verdict(judge, *args) -> int:
    try:
        reason = judge(*args)
    except Exception as exc:  # noqa: BLE001 — a guard that crashes must not let a command by
        reason = ("Blocked by the STOP discipline: the guard could not read this command "
                  f"({type(exc).__name__}).")
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


def main() -> int:
    argv = sys.argv[1:]
    if argv and argv[0] == "--command":
        # Vendor-neutral CLI mode: the command line is an argument, no JSON envelope.
        return _verdict(block_reason, argv[1] if len(argv) > 1 else "")
    if argv and argv[0] == "--argv":
        # The guard.py PATH shims: one call, its arguments exactly as the tool gets them.
        return _verdict(argv_reason, argv[1:])
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0  # not a parseable tool call — let other layers decide
    command = (data.get("tool_input") or {}).get("command", "")
    if not command:
        return 0
    return _verdict(block_reason, command)


if __name__ == "__main__":
    raise SystemExit(main())
