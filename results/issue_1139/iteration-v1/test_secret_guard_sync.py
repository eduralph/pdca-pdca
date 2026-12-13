"""Template-repo test: the secret guard an instance renders is the guard this repo runs.

The template ships verbatim copies of the repo's own secret guard (issue #1139): the
activation script and the pre-commit config it installs. #972 moved the root guard to v11
but left the template on v10, so every instance rendered or updated from 0.60 got the
older guard. Each pair below must stay byte-identical, so a change to a root guard file
that is not carried to the template fails here, as `test_workflows` does for action pins.

- The pair list is literal, with no glob or discovery: a renamed or deleted file fails
  instead of quietly dropping out.
- A missing or unreadable file fails; it is drift, not "nothing to check".
- A deliberate divergence goes into EXCEPTIONS with its reason; that is the only escape.

Reads files only; no copier, no network, no git.
Run with: python -m unittest tests.test_secret_guard_sync
"""

from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

# (root copy, template copy), relative to the repo root.
PAIRS: tuple[tuple[str, str], ...] = (
    (".secret-guard/activate.sh", "template/.secret-guard/activate.sh"),
    (".pre-commit-config.yaml", "template/.pre-commit-config.yaml"),
)

# Template paths allowed to differ from their root copy, each with the reason. Empty: none.
EXCEPTIONS: dict[str, str] = {}

MARK = re.compile(rb"managed hook (v\d+)")


def mark(data: bytes) -> str:
    """The `managed hook vN` version an activate.sh carries, or a note that it has none."""
    found = MARK.search(data)
    return found.group(1).decode("ascii") if found else "no managed-hook mark"


def drift(root: Path, pair: tuple[str, str]) -> str | None:
    """Why the template copy differs from its root copy, or None when they match."""
    src, dst = pair
    data = {}
    for rel in (src, dst):
        try:
            data[rel] = (root / rel).read_bytes()
        except OSError as exc:
            return f"{rel}: cannot read ({exc.__class__.__name__}: {exc})"
    if data[src] == data[dst]:
        return None
    msg = f"{dst} differs from {src}"
    if dst.endswith("activate.sh"):
        msg += f" (template {mark(data[dst])}, root {mark(data[src])})"
    return msg


class SecretGuardSync(unittest.TestCase):
    def test_pairs_exist_in_repo(self) -> None:
        for src, dst in PAIRS:
            for rel in (src, dst):
                with self.subTest(rel):
                    self.assertTrue((REPO / rel).is_file(), f"{rel}: missing")

    def test_template_copies_match_the_root(self) -> None:
        for pair in PAIRS:
            with self.subTest(pair[1]):
                if pair[1] in EXCEPTIONS:
                    continue
                problem = drift(REPO, pair)
                if problem is not None:
                    self.fail(problem)

    def test_exceptions_name_a_listed_pair_with_a_reason(self) -> None:
        listed = {dst for _, dst in PAIRS}
        for dst, reason in EXCEPTIONS.items():
            with self.subTest(dst):
                self.assertIn(dst, listed)
                self.assertTrue(reason.strip(), f"{dst}: exception without a reason")


class DriftCases(unittest.TestCase):
    """drift() itself, on a scratch tree: every case but equality is a failure."""

    PAIR = (".secret-guard/activate.sh", "template/.secret-guard/activate.sh")

    def tree(self, root_text: bytes | None, template_text: bytes | None) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        for rel, text in zip(self.PAIR, (root_text, template_text)):
            if text is not None:
                (base / rel).parent.mkdir(parents=True, exist_ok=True)
                (base / rel).write_bytes(text)
        return base

    def test_equal_passes(self) -> None:
        self.assertIsNone(drift(self.tree(b"x v11\n", b"x v11\n"), self.PAIR))

    def test_different_names_both_paths_and_marks(self) -> None:
        got = drift(self.tree(b"managed hook v11\n", b"managed hook v10\n"), self.PAIR)
        self.assertEqual(got, "template/.secret-guard/activate.sh differs from "
                              ".secret-guard/activate.sh (template v10, root v11)")

    def test_missing_root_fails(self) -> None:
        got = drift(self.tree(None, b"x\n"), self.PAIR)
        self.assertIsNotNone(got)
        self.assertIn(".secret-guard/activate.sh: cannot read", got)

    def test_missing_template_fails(self) -> None:
        got = drift(self.tree(b"x\n", None), self.PAIR)
        self.assertIsNotNone(got)
        self.assertIn("template/.secret-guard/activate.sh: cannot read", got)


if __name__ == "__main__":
    unittest.main()
