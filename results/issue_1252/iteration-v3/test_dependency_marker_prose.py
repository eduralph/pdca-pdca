"""A build-notes line declares an external dependency only when it names one (#1252).

`assemble._declared_external_deps` took every line that starts `NEEDS-HUMAN` and holds the
words "external dependency" anywhere. So a sentence that wraps just before them ("…there is
no" / "NEEDS-HUMAN external dependency.") became an open §6 item, and so did `…: none`. The
Do-exit halt reads the same parser (`dependency_halt.declared_dependencies`) and saw the same
false declarations.

A line is now an item only when a name stands right after the words: a separator and a value,
a parenthesis, a code span, or one bare word. The tests hold both directions: prose and "none"
declare nothing, and a dependency that is named is never dropped. The second matters more: a
false item costs the human one tick, a dropped declaration hides a gap.
"""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from pdca_harness import assemble, dependency_halt, gates, signoff
from pdca_harness.config import Config, LeafConfig

M = "NEEDS-HUMAN external dependency"
DECLARED = f"{M}: protoc — cannot compile the stubs"

# Not an item: nothing but prose after the words.
PROSE = [
    f"{M}.",
    f"**{M}.**",
    M,
    f"{M}. The off-Check run needs a cluster.",
    f"{M}** here. The code encodes that routing.",
    f"{M} remains: `cargo-machete` was the only tool gap.",
    "NEEDS-HUMAN item by design. No external dependency was missing: `python3.13` was.",
]

# Not an item: the name says there is none.
NONE = [
    f"{M}: none",
    f"{M}: None.",
    f"{M} — none",
    f"{M}: n/a",
    f"{M}: none — every tool was present",
    f"{M} (none)",
    f"{M} none",
    # Emphasis and whitespace of any kind around the name do not make it one.
    f"**{M}:** none",
    f"_{M}: none_",
    f"{M}: `none`.",
    f"{M} (\tNONE.\t)",
    f"{M}: none —",  # wrapped right after the dash
]

# The line ends in its separator: an item only if the value may stand below it.
EMPTY = [f"{M}:", f"**{M}:**", f"{M} —"]

NOTHING_BELOW = {
    "last line": "",
    "blank lines only": "\n   \n",
    "another marker": "NEEDS-HUMAN item by design.\n",
    "a bulleted, bold marker": "\n- **NEEDS-HUMAN** something else\n",
    "a heading": "## Next section\n",
    "a heading without text": "\n##\n",
    "an underlined heading": "\nNext section\n------------\n",
    "an underlined heading with a dash in it": "\nStep 2 — verify\n---------------\n",
    "a heading with an indented underline": "\nNext section\n   ------------\n",
    "a heading underlined with =": "\nStep 2 — verify\n===\n",
    "an underlined heading of two lines": "\nWhat the next section\nis about\n---\n",
}

VALUE_BELOW = {
    "the value": "protoc — cannot compile the stubs\n",
    "the value after a blank line": "\nprotoc — cannot compile the stubs\n\n---\n",
    "the proposed block": '\n```toml\n[[doctor.checks]]\nid = "protoc"\n```\n',
    "an issue reference": "#1234 blocks the stubs\n",
    "indented code": "\n    # apt install protobuf-compiler\n",
    # Text right below the marker is the marker's own paragraph, so it is no other heading.
    "the value above a rule": "protoc — cannot compile the stubs\n---\n",
    "a bare name above a rule": "protoc\n---\n",
    "a list above a rule": "\n- protoc\n---\n",
    "the value above a YAML block": "\nprotoc, configured by\n```yaml\n---\n",
    "a commented-out heading": "\n<!--\n## Next section\n-->\nprotoc — missing\n",
}

# An item: (line, the dependency it names).
NAMED = [
    (DECLARED, "protoc"),
    (f"- {DECLARED}", "protoc"),
    (f"* {DECLARED}", "protoc"),
    (DECLARED.lower(), "protoc"),
    (DECLARED.upper(), "PROTOC"),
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
    (f"{M} **protoc** — no compiler", "protoc"),
    (f"{M} ``protoc`` — no compiler", "protoc"),
    # A `_` that is part of a name is not emphasis: none of these says `none`.
    (f"{M}: n_one — needed for verification", "n_one"),
    (f"{M} (n_one)", "n_one"),
    (f"{M} `n_one`", "n_one"),
    (f"{M} n_one", "n_one"),
    (f"{M}: none_ — needed for verification", "none_"),
    # Only a BARE word that ends in a colon is prose (`remains: …`).
    (f"{M} (sdk:)", "sdk:"),
    (f"{M} `sdk:`", "sdk:"),
    # The parenthesis or code span may wrap and close on the next line.
    (f"{M} (the protoc", "protoc"),
    (f"{M} `protoc 3.21", "protoc"),
]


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
    """A line that names no dependency declares nothing, to either reader."""

    def _assert_declares_nothing(self, notes: str) -> None:
        self.assertEqual(assemble._declared_external_deps(notes), [])
        self.assertEqual(dependency_halt.declared_dependencies(notes), [])

    def test_prose_after_the_words(self) -> None:
        for line in PROSE:
            with self.subTest(line=line):
                self._assert_declares_nothing(f"The build is done. There is no\n{line}\n")

    def test_a_name_that_says_none(self) -> None:
        for line in NONE:
            with self.subTest(line=line):
                self._assert_declares_nothing(f"{line}\n")

    def test_a_separator_with_nothing_below(self) -> None:
        for line in EMPTY:
            for what, below in NOTHING_BELOW.items():
                with self.subTest(line=line, below=what):
                    self._assert_declares_nothing(f"Notes.\n{line}\n{below}")


class StillAnItem(unittest.TestCase):
    """A dependency that is named is never dropped, by either reader."""

    def _assert_declares(self, notes: str, dependency: str) -> None:
        for found in (assemble._declared_external_deps(notes),
                      dependency_halt.declared_dependencies(notes)):
            self.assertEqual(len(found), 1, found)
            # `assertIn`: how the name is cut out of the line is not this test's business.
            self.assertIn(dependency, found[0])

    def _assert_waits_for_its_value(self, notes: str) -> None:
        """An item with today's text and no name: that is not read from the next line."""
        self.assertEqual(assemble._declared_external_deps(notes), ["external dependency:"])
        self.assertEqual(dependency_halt.declared_dependencies(notes), [])

    def test_a_named_dependency(self) -> None:
        for line, dependency in NAMED:
            with self.subTest(line=line):
                self._assert_declares(f"Rationale.\n{line}\n", dependency)

    def test_a_bulleted_bold_marker(self) -> None:
        # Not read at all before #1252: a bullet in front of `**`, or `__`, hid the marker.
        for line in (f"- **{M}:** qemu — no image to boot",
                     f"* **{M}: qemu** — no image to boot",
                     f"__{M}:__ qemu — no image to boot"):
            with self.subTest(line=line):
                self._assert_declares(f"{line}\n", "qemu")

    def test_a_separator_with_the_value_below(self) -> None:
        for what, below in VALUE_BELOW.items():
            with self.subTest(below=what):
                self._assert_waits_for_its_value(f"{M}:\n{below}")

    def test_a_row_of_dashes_further_left_than_the_text_is_a_rule(self) -> None:
        # It ends the list item the text is in, so that text can be the value.
        self._assert_waits_for_its_value(
            f"- {M}:\n\n  protoc — cannot compile the stubs\n---\n")
        notes = f"- {M}:\n\n  Next section\n  ------------\n"
        self.assertEqual(assemble._declared_external_deps(notes), [])

    def test_a_comment_in_the_markers_own_code_fence_is_no_heading(self) -> None:
        self._assert_waits_for_its_value(
            f"```toml\n{M}:\n# protoc is not installed here\n[[doctor.checks]]\n```\n")
        # Closed before the marker, the fence says nothing about the lines below it.
        notes = f"```toml\n[[doctor.checks]]\n```\n{M}:\n# Next section\n"
        self.assertEqual(assemble._declared_external_deps(notes), [])


class Section6(unittest.TestCase):
    """Through `assemble_summary`, §6 lists the declared dependency and nothing else."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.cfg = _stub_config(self.tmp)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_only_the_declaration_reaches_section6(self) -> None:
        # Every gate passes and the review is clean, so §6 is fed by build-notes.md alone.
        d = self.cfg.bundle("PROSE")
        d.mkdir(parents=True)
        (d / "brief.md").write_text("- **Slug:** prose\n", encoding="utf-8")
        (d / "patch.diff").write_text("--- a\n+++ b\n", encoding="utf-8")
        # Each empty marker stands before another marker, and one more is the last line.
        (d / "build-notes.md").write_text(
            "\n".join(["The build is done. There is no", *PROSE, *NONE, *EMPTY, DECLARED,
                       EMPTY[0]]) + "\n", encoding="utf-8")
        self.cfg.gates_checks = [{"id": "C4", "tier": "C4", "label": "verify",
                                  "scope": "bundle", "gating": True, "cmd": "true"}]
        gates.run_gates(d, self.cfg)
        (d / "check-review.md").write_text("All advisory items PASS.\n", encoding="utf-8")

        assemble.assemble_summary(d, self.cfg)
        self.assertEqual(signoff.open_needs_human(d / "SUMMARY.md"),
                         ["- [ ] external dependency: protoc — cannot compile the stubs"])


if __name__ == "__main__":
    unittest.main()
