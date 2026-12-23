"""A build-notes line declares an external dependency only when it names one (#1252).

`assemble._declared_external_deps` used to take every line starting `NEEDS-HUMAN` that held
the words "external dependency" anywhere, so a wrapped sentence ("…there is no" /
"NEEDS-HUMAN external dependency.") or `…: none` became an open §6 item, and the Do-exit
dependency halt (`dependency_halt.declared_dependencies`, which reads the same parser) saw
the same false declaration. A line is now an item only when the words are followed by one
of four forms that name something: a separator and a value, a parenthesis, a code span, or
one bare word. A dependency declared in any of those forms is never dropped.
"""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from pdca_harness import assemble, dependency_halt, gates, signoff
from pdca_harness.config import Config, LeafConfig

M = "NEEDS-HUMAN external dependency"

# Nothing but prose after the words.
PROSE = [
    f"{M}.",
    f"**{M}.**",
    M,
    f"{M}. The off-Check run needs a cluster.",
    f"{M}** here. The code encodes that routing.",
    f"{M} remains: `cargo-machete` was the only tool gap.",
    "NEEDS-HUMAN item by design. No external dependency was missing: `python3.13` was.",
]

# A separator with nothing after it, and nothing below it (checked as the last line and
# before another marker).
EMPTY_SEPARATOR = [f"{M}:", f"**{M}:**", f"{M} —"]

# The name says there is none.
NONE_NAMED = [
    f"{M}: none",
    f"{M}: None.",
    f"{M} — none",
    f"{M}: n/a",
    f"{M}: none — every tool was present",
    f"{M} (none)",
    f"{M} none",
]

# (line, the dependency both parsers must carry).
STILL_ITEMS = [
    (f"{M}: protoc — cannot compile the stubs", "protoc"),
    (f"- {M}: protoc — cannot compile the stubs", "protoc"),
    (f"* {M}: protoc — cannot compile the stubs", "protoc"),
    ("needs-human EXTERNAL DEPENDENCY: protoc — cannot compile the stubs", "protoc"),
    (f"{M}: protoc", "protoc"),
    (f"**{M}:** qemu — no image to boot", "qemu"),
    (f"{M} — protoc (not installed)", "protoc"),
    ("NEEDS-HUMAN — external dependency — protoc", "protoc"),
    (f"{M} -- protoc", "protoc"),
    (f"{M} (protoc): no compiler", "protoc"),
    (f"{M} (protoc)", "protoc"),
    (f"{M} (protoc) blocks the stubs", "protoc"),
    (f"{M} `protoc` — no compiler", "protoc"),
    (f"{M} protoc", "protoc"),
    (f"{M} protoc — not installed", "protoc"),
    (f"{M} protoc (not installed)", "protoc"),
    (f"{M}. A real external dependency: protoc — missing", "protoc"),
    (f"{M}: none of the runners has KVM — the VM test is skipped", "KVM"),
]

# An empty separator whose value (or proposed toml block) stands below it.
EMPTY_SEPARATOR_WITH_VALUE_BELOW = [
    f"{M}:\nprotoc — cannot compile the stubs\n",
    f"{M}:\n\n```toml\n[[doctor.checks]]\nid = \"protoc\"\ncmd = \"protoc --version\"\n```\n",
]

DECLARED = f"{M}: protoc — cannot compile the stubs"


def _stub_config(root: Path) -> Config:
    return Config(
        root=root,
        bundle_root=root / "results",
        process_dir=root / "process",
        templates_dir=root / "templates",
        default_branch="main",
        tracker_system="github",
        tracker_url="",
        issue_id_example="#1",
        builder=LeafConfig(mode="stub", family="claude"),
        reviewer=LeafConfig(mode="stub", family="codex"),
    )


class NotAnItem(unittest.TestCase):
    """(a): a line that names no dependency declares nothing, in either reader."""

    def _assert_nothing(self, text: str) -> None:
        self.assertEqual(assemble._declared_external_deps(text), [], repr(text))
        self.assertEqual(dependency_halt.declared_dependencies(text), [], repr(text))

    def test_prose_after_the_words(self) -> None:
        for line in PROSE:
            with self.subTest(line=line):
                self._assert_nothing(f"done. No\n{line}\n")

    def test_empty_separator_with_nothing_below(self) -> None:
        for line in EMPTY_SEPARATOR:
            with self.subTest(line=line, where="last line"):
                self._assert_nothing(f"Notes.\n{line}\n")
            with self.subTest(line=line, where="last line, trailing blanks"):
                self._assert_nothing(f"Notes.\n{line}\n\n   \n")
            with self.subTest(line=line, where="before another marker"):
                self._assert_nothing(f"{line}\n\nNEEDS-HUMAN item by design.\n")
            with self.subTest(line=line, where="before a bulleted bold marker"):
                self._assert_nothing(f"{line}\n- **NEEDS-HUMAN** something else\n")
            with self.subTest(line=line, where="before a heading"):
                self._assert_nothing(f"{line}\n\n## Next section\n")

    def test_name_says_none(self) -> None:
        for line in NONE_NAMED:
            with self.subTest(line=line):
                self._assert_nothing(f"{line}\n")


class StillAnItem(unittest.TestCase):
    """(b): every documented form of a declaration is kept, with its dependency."""

    def test_named_forms(self) -> None:
        for line, dep in STILL_ITEMS:
            with self.subTest(line=line):
                items = assemble._declared_external_deps(f"Rationale.\n{line}\n")
                names = dependency_halt.declared_dependencies(f"Rationale.\n{line}\n")
                self.assertEqual(len(items), 1, items)
                self.assertEqual(len(names), 1, names)
                self.assertIn(dep, items[0])
                self.assertIn(dep, names[0])

    def test_empty_separator_with_value_below(self) -> None:
        for text in EMPTY_SEPARATOR_WITH_VALUE_BELOW:
            with self.subTest(text=text):
                self.assertEqual(len(assemble._declared_external_deps(text)), 1)
                self.assertEqual(dependency_halt.declared_dependencies(text), [])


class Section6(unittest.TestCase):
    """(c): through assemble_summary, only the declared dependency reaches §6."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.cfg = _stub_config(self.tmp)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_only_the_declaration_reaches_section6(self) -> None:
        # Each empty-separator marker stands before another marker; the last one before
        # the declaration itself.
        notes = "\n".join(["Chose approach X. No", *PROSE, *NONE_NAMED,
                           *EMPTY_SEPARATOR, DECLARED, ""])
        d = self.cfg.bundle("PROSE")
        d.mkdir(parents=True)
        (d / "brief.md").write_text("- **Slug:** prose\n", encoding="utf-8")
        (d / "patch.diff").write_text("--- a\n+++ b\n", encoding="utf-8")
        (d / "build-notes.md").write_text(notes, encoding="utf-8")
        self.cfg.gates_checks = [{"id": "C4", "tier": "C4", "label": "verify",
                                  "scope": "bundle", "gating": True, "cmd": "true"}]
        gates.run_gates(d, self.cfg)
        (d / "check-review.md").write_text("All advisory items PASS.\n", encoding="utf-8")

        assemble.assemble_summary(d, self.cfg)
        rows = [it for it in signoff.open_needs_human(d / "SUMMARY.md")
                if "external dependency" in it.lower()]
        self.assertEqual(len(rows), 1, rows)
        self.assertIn("protoc", rows[0])


if __name__ == "__main__":
    unittest.main()
