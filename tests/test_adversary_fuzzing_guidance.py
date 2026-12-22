"""The adversary's guidance keeps its rules for generated input (pdca-pdca#191).

On 2026-12-22 an adversary fuzzed a shell guard by running random shell lines through a
real `bash`; one was a fork bomb, and the leaf died at its memory bound with no verdict.
`agents/adversary.md` now says how to fuzz without that. This pins the section in both
copies the harness may deliver (the plain body, and the `.claude/agents/` copy with
frontmatter), and that the two bodies stay the same.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pdca_harness import families  # noqa: E402

PLAIN = ROOT / "agents" / "adversary.md"
CLAUDE = ROOT / ".claude" / "agents" / "adversary.md"


class AdversaryFuzzingGuidance(unittest.TestCase):
    def test_both_copies_carry_the_section(self) -> None:
        for path in (PLAIN, CLAUDE):
            text = " ".join(path.read_text(encoding="utf-8").split())
            with self.subTest(path=path.relative_to(ROOT).as_posix()):
                for rule in ("## Fuzzing and generated input",
                             "Call the parser or guard directly",
                             "ulimit -u 64",
                             "timeout -s KILL",
                             "stubs for `gh`",
                             "One fuzzer at a time.",
                             "A resource failure is a finding about the input, not a "
                             "refutation."):
                    self.assertIn(rule, text)

    def test_the_two_copies_have_the_same_body(self) -> None:
        self.assertEqual(
            families.strip_frontmatter(CLAUDE.read_text(encoding="utf-8")).strip(),
            PLAIN.read_text(encoding="utf-8").strip())


if __name__ == "__main__":
    unittest.main()
