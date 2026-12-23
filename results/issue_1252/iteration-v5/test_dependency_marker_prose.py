"""A build-notes line declares an external dependency only when it names one (#1252).

`assemble._declared_external_deps` took every line that starts `NEEDS-HUMAN` and holds the
words "external dependency" anywhere. So a sentence that wraps just before them ("…there is
no" / "NEEDS-HUMAN external dependency.") became an open §6 item, and so did `…: none`. The
Do-exit halt reads the same parser (`dependency_halt.declared_dependencies`) and saw the same
false declarations.

The tests hold both directions: prose and "none" declare nothing, and a dependency that is
named is never dropped. The second matters more: a false item costs the human one tick, a
dropped declaration hides a gap.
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
    f"{M}).",  # "(there is no" stands on the line above
    f"{M}** here. The code encodes that routing.",
    f"{M} remains: `cargo-machete` was the only tool gap.",
    f"{M} remains:",  # the same sentence, wrapped after its colon
    "NEEDS-HUMAN item by design. No external dependency was missing: `python3.13` was.",
]

# Not an item: the name says there is none.
NONE = [
    f"{M}: none",
    f"{M}: None.",
    f"{M} — none",
    f"{M}: n/a",
    f"{M}: none — every tool was present",
    f"{M}: none —",  # the same line, wrapped after its dash
    f"{M} (none)",
    f"{M} none",
    # Emphasis, a code span or whitespace around the name or the words changes nothing.
    f"**{M}:** none",
    f"_{M}: none_",
    f"__{M}: _none___",
    f"{M}: **`none`**.",
    f"{M} ( NONE. )",
    "NEEDS-HUMAN `external dependency: none` — every tool was present",
]

# An item: (line, the dependency it names).
NAMED = [
    (DECLARED, "protoc"),
    (f"- {DECLARED}", "protoc"),
    (DECLARED.lower(), "protoc"),
    (DECLARED.upper(), "PROTOC"),
    (f"{M}: protoc", "protoc"),
    (f"-- {M}: protoc", "protoc"),
    (f"-**{M}:** protoc", "protoc"),
    (f"**{M}:** qemu — no image to boot", "qemu"),
    (f"{M} — protoc (not installed)", "protoc"),
    ("NEEDS-HUMAN — external dependency — protoc", "protoc"),
    (f"{M} – protoc", "protoc"),
    (f"{M} -- protoc", "protoc"),
    (f"{M} (protoc): no compiler", "protoc"),
    (f"{M} (protoc)", "protoc"),
    (f"{M} (protoc) blocks the stubs", "protoc"),
    (f"{M} (sdk:)", "sdk:"),
    (f"{M} `protoc` — no compiler", "protoc"),
    (f"{M} `sdk:`", "sdk:"),
    (f"{M} `_none_`", "_none_"),
    (f"{M} protoc", "protoc"),
    (f"{M} protoc — not installed", "protoc"),
    (f"{M} protoc (not installed)", "protoc"),
    (f"{M} n_one", "n_one"),
    (f"{M}. A real external dependency: protoc — missing", "protoc"),
    (f"{M}: none of the runners has KVM — the VM test is skipped", "KVM"),
    (f"{M} `protoc 3.21` is missing", "protoc 3.21"),
    # Markup around the words means nothing, also when it opens on the line above.
    ("NEEDS-HUMAN `external dependency`: `protoc` — no compiler", "protoc"),
    (f"{M}`: protoc — no compiler", "protoc"),
    (f"{M}__: protoc — no compiler", "protoc"),
    # None of these names is `none`: a lone `_` belongs to it, and so does a dash in it.
    (f"{M}: none_ — no such tool here", "none_"),
    (f"{M}: none-ls — no formatter", "none-ls"),
    # A code span is literal text.
    (f"{M}: `*none*`", "*none*"),
    (f"{M}: `none — legacy` is missing", "none"),
    ("NEEDS-HUMAN `external dependency: _none_`", "_none_"),
    # A parenthesis or a code span may close on the next line.
    (f"{M} (the protoc", "protoc"),
    (f"{M} `protoc 3.21", "protoc"),
]

# Named as well, but not read at all before #1252: the bullet before bold, the `+` and the
# `__` hid the marker.
NAMED_BEHIND_NEW_PREFIX = [
    f"- **{M}:** qemu — no image to boot",
    f"+ {M}: qemu",
    f"__{M}:__ qemu",
]

# Nothing else may stand before the marker: such a line quotes it, or holds it in a structure.
OTHER_PREFIXES = ["1. ", "> ", "### ", "- [ ] ", "- [x] ", "| ", "`", "• ", "No "]

# The separator with nothing after it: an item, whatever stands below.
EMPTY = [f"{M}:", f"**{M}:**", f"{M} —"]
BELOW = {
    "nothing": "",
    "a heading": "\n## Next section\n",
    "another marker": "NEEDS-HUMAN item by design.\n",
    "the value": "protoc — cannot compile the stubs\n",
    "a toml block": '\n```toml\n[[doctor.checks]]\nid = "protoc"\n```\n',
}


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

    def test_a_marker_behind_any_other_prefix(self) -> None:
        for prefix in OTHER_PREFIXES:
            with self.subTest(prefix=prefix):
                self._assert_declares_nothing(f"{prefix}{DECLARED}\n")


class StillAnItem(unittest.TestCase):
    """A dependency that is named is never dropped, by either reader."""

    def _assert_declares(self, line: str, dependency: str) -> None:
        notes = f"Rationale.\n{line}\n"
        for found in (assemble._declared_external_deps(notes),
                      dependency_halt.declared_dependencies(notes)):
            self.assertEqual(len(found), 1, found)
            # `assertIn`: how the name is cut out of the line is not this test's business.
            self.assertIn(dependency, found[0])

    def test_a_named_dependency(self) -> None:
        for line, dependency in NAMED:
            with self.subTest(line=line):
                self._assert_declares(line, dependency)

    def test_a_marker_the_old_prefix_match_missed(self) -> None:
        for line in NAMED_BEHIND_NEW_PREFIX:
            with self.subTest(line=line):
                self._assert_declares(line, "qemu")

    def test_a_separator_with_nothing_after_it(self) -> None:
        for line in EMPTY:
            for what, below in BELOW.items():
                with self.subTest(line=line, below=what):
                    items = assemble._declared_external_deps(f"Rationale.\n{line}\n{below}")
                    self.assertEqual(len(items), 1, items)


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
        (d / "build-notes.md").write_text(
            "\n".join(["The build is done. There is no", *PROSE, *NONE, DECLARED]) + "\n",
            encoding="utf-8")
        self.cfg.gates_checks = [{"id": "C4", "tier": "C4", "label": "verify",
                                  "scope": "bundle", "gating": True, "cmd": "true"}]
        gates.run_gates(d, self.cfg)
        (d / "check-review.md").write_text("All advisory items PASS.\n", encoding="utf-8")

        assemble.assemble_summary(d, self.cfg)
        self.assertEqual(signoff.open_needs_human(d / "SUMMARY.md"),
                         ["- [ ] external dependency: protoc — cannot compile the stubs"])


if __name__ == "__main__":
    unittest.main()
