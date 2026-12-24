"""Which `build-notes.md` lines declare an external dependency (#1252).

The builder marks a dependency Plan didn't list with a line
`NEEDS-HUMAN external dependency: <dep> — <what it blocks>`. SUMMARY §6 and the Do-exit halt
both read it through `assemble._declared_external_deps`. A sentence that happens to wrap just
before those words declares nothing, and neither does a line that says `none`. A line that
names a dependency stays an item, whether the name follows a separator, stands in a
parenthesis or a code span, or is one bare word. So does a marker whose name was left out. A
false row costs the human one tick, a dropped declaration hides a gap.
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
    f"{M} remains:",
    f"{M} **remains:**",
    "NEEDS-HUMAN item by design. No external dependency was missing: `python3.13` was.",
    "NEEDS-HUMAN item by design (no external dependency)",
    "NEEDS-HUMAN `external dependency` here. The code encodes that routing.",
    # Neither an option nor a hyphenated word is a spaced dash.
    f"{M} probe -v printed nothing.",
    f"{M} pre- and post-checks found nothing.",
]

# The name says there is none, or the parenthesis is empty.
NONE = [
    f"{M}: none",
    f"{M}: None.",
    f"{M} — none",
    f"{M} -- none",
    f"{M}: n/a",
    f"{M} (none)",
    f"{M} ()",
    f"{M} none",
    f"{M}: none  ",  # a Markdown line break
    # The name ends at a spaced dash, also where the line wraps right behind it.
    f"{M}: none — every tool was present",
    f"{M}: none – every tool was present",
    f"{M}: none -- every tool was present",
    f"{M}: none - every tool was present",
    f"{M}: none —",
    # Emphasis around the name, the words or the whole line changes nothing.
    f"{M}: **none**",
    f"{M}: _**None**_.",
    f"**{M}:** none",
    f"**{M}: None.**",
    f"**{M}: none —** every tool was present",
    f"_{M}: none_",
    f"{M} **(n/a)**",
    # A code span with nothing else in it.
    f"{M}: `none`",
    f"{M}: `None.`",
    f"{M} `` none ``",
    f"{M} **`N/A`** — every tool was present",
    "NEEDS-HUMAN `external dependency`: none",
    "NEEDS-HUMAN `external dependency: none.`",
]

# (line, the dependency it names)
NAMED = [
    (f"{M}: protoc — cannot compile the stubs", "protoc"),
    (f"- {M}: protoc — cannot compile the stubs", "protoc"),
    (f"* {M}: protoc — cannot compile the stubs", "protoc"),
    ("needs-human External Dependency: protoc — cannot compile the stubs", "protoc"),
    ("NEEDS-HUMAN EXTERNAL DEPENDENCY: PROTOC", "PROTOC"),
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
    (f"{M} protoc – not installed", "protoc"),
    (f"{M} protoc -- not installed", "protoc"),
    (f"{M} protoc - not installed", "protoc"),
    (f"{M} protoc —", "protoc"),
    (f"{M} protoc (not installed)", "protoc"),
    (f"{M} n_one", "n_one"),
    # Any occurrence of the words can name it.
    (f"{M}. A real external dependency: protoc — missing", "protoc"),
    (f"{M} (none) last round, now an external dependency: protoc", "protoc"),
    # The words again, inside the name: what stands in a code span is literal.
    (f"{M} `external dependency scanner CLI`", "external dependency scanner CLI"),
    (f"{M}: `external dependency scanner CLI` — no licence", "external dependency scanner CLI"),
    (f"{M} (`external dependency scanner CLI`)", "external dependency scanner CLI"),
    ("NEEDS-HUMAN `external dependency` `external dependency scanner CLI`",
     "external dependency scanner CLI"),
    (f"{M}: `external dependency: none` — the stub server", "external dependency: none"),
    # `none` is only a part of the name.
    (f"{M}: none of the runners has KVM — the VM test is skipped", "none of the runners"),
    (f"{M}: `none — legacy`", "none"),
    (f"{M} `none of them`", "none of them"),
    (f"{M} `none``tool`", "none``tool"),
    (f"{M}: none-ls — not packaged", "none-ls"),
    (f"{M}: n*one — not packaged", "n*one"),
    # A code span or a parenthesis that ends on the next line.
    (f"{M} `protoc 3.21 or", "protoc 3.21 or"),
    (f"{M} (protoc 3.21 or", "protoc 3.21 or"),
    # Emphasis around the words, the name or the whole line does not hide the name.
    (f"**{M}** `protoc` is missing", "protoc"),
    (f"**{M}** (protoc)", "protoc"),
    (f"{M} **(protoc)** blocks the stubs", "protoc"),
    (f"**{M}**  protoc", "protoc"),
    (f"**{M} ** protoc", "protoc"),
    (f"{M} **protoc** — not installed", "protoc"),
    (f"{M} protoc **— not installed**", "protoc"),
    (f"**{M} protoc —** not installed", "protoc"),
    (f"{M} __`protoc`__ is missing", "protoc"),
    (f"**{M} `protoc` is missing**", "protoc"),
    ("NEEDS-HUMAN `external dependency`: protoc", "protoc"),
    ("NEEDS-HUMAN `external dependency: protoc`", "protoc"),
    ("NEEDS-HUMAN `external dependency protoc —` not installed", "protoc"),
]

# A plain bullet or emphasis before the marker, in any order, does not hide it either.
NAMED_BEHIND_NEW_PREFIX = [
    (f"- **{M}:** qemu — no image to boot", "qemu"),
    (f"+ {M}: qemu", "qemu"),
    (f"__{M}:__ qemu", "qemu"),
    (f"_{M}: qemu_", "qemu"),
    (f"_{M} qemu —_ not installed", "qemu"),
    (f"  + _**{M}**_ `qemu` is missing", "qemu"),
]

# Behind anything else it is not a marker line, whatever it says.
OTHER_PREFIXES = ["1. ", "> ", "### ", "- [ ] ", "- [x] ", "| ", "`", "• "]

# A separator and nothing after it: the name was left out, so a human has to look. What stands
# below such a line is not read.
EMPTY = [f"{M}:", f"**{M}:**", f"{M} —"]
BELOW = {
    "nothing": "",
    "a heading": "\n## What I ruled out\n",
    "another marker": "NEEDS-HUMAN: is the wording of the docs right?\n",
    "the value": "protoc — cannot compile the stubs\n",
    "a toml block": '\n```toml\n[[doctor.checks]]\nid = "protoc"\n```\n',
}


def _read(line: str) -> tuple[list[str], list[str]]:
    """What the two readers find in notes with ``line`` in them: §6 items, the halt's names."""
    notes = f"The suite ran offline, so there is no\n{line}\nRuled out approach Y.\n"
    return assemble._declared_external_deps(notes), dependency_halt.declared_dependencies(notes)


class NotAnItem(unittest.TestCase):
    def test_prose_after_the_words_declares_nothing(self) -> None:
        for line in PROSE:
            with self.subTest(line=line):
                self.assertEqual(_read(line), ([], []))

    def test_none_declares_nothing(self) -> None:
        for line in NONE:
            with self.subTest(line=line):
                self.assertEqual(_read(line), ([], []))

    def test_a_marker_behind_any_other_prefix_stays_unread(self) -> None:
        for prefix in OTHER_PREFIXES:
            with self.subTest(prefix=prefix):
                self.assertEqual(_read(f"{prefix}{M}: protoc — cannot compile the stubs"),
                                 ([], []))


class StillAnItem(unittest.TestCase):
    """Where an item keeps stray markup today (`** qemu`), its text is not pinned."""

    def _assert_named(self, cases: list[tuple[str, str]]) -> None:
        for line, dependency in cases:
            with self.subTest(line=line):
                items, names = _read(line)
                self.assertEqual((len(items), len(names)), (1, 1), f"{items} {names}")
                self.assertIn(dependency, items[0])
                self.assertIn(dependency, names[0])

    def test_a_named_dependency_is_never_dropped(self) -> None:
        self._assert_named(NAMED)

    def test_a_bullet_or_emphasis_does_not_hide_the_marker(self) -> None:
        self._assert_named(NAMED_BEHIND_NEW_PREFIX)

    def test_the_item_is_what_follows_the_marker(self) -> None:
        self.assertEqual(_read("NEEDS-HUMAN — external dependency — protoc")[0],
                         ["external dependency — protoc"])

    def test_an_empty_marker_counts_whatever_stands_below_it(self) -> None:
        for line in EMPTY:
            for what, below in BELOW.items():
                with self.subTest(line=line, below=what):
                    items = assemble._declared_external_deps(f"{line}\n{below}")
                    self.assertEqual(len(items), 1, items)


class Section6(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.cfg = Config(
            root=self.tmp,
            bundle_root=self.tmp / "results",
            process_dir=self.tmp / "process",
            templates_dir=self.tmp / "templates",
            default_branch="main",
            tracker_system="github",
            tracker_url="",
            issue_id_example="#1",
            builder=LeafConfig(mode="stub", family="claude"),
            reviewer=LeafConfig(mode="stub", family="codex"),
        )

    def test_only_the_declared_dependency_opens_a_row(self) -> None:
        # Passing gates and a clean review: §6 is fed only by build-notes.md.
        d = self.cfg.bundle("PROSE")
        d.mkdir(parents=True)
        (d / "brief.md").write_text("- **Slug:** ext\n", encoding="utf-8")
        (d / "patch.diff").write_text("--- a\n+++ b\n", encoding="utf-8")
        declared = f"{M}: protoc — cannot compile the stubs"
        (d / "build-notes.md").write_text(
            "\n".join([*PROSE, declared, *NONE]) + "\n", encoding="utf-8")
        self.cfg.gates_checks = [{"id": "C4", "tier": "C4", "label": "verify", "scope": "bundle",
                                  "gating": True, "cmd": "true"}]
        gates.run_gates(d, self.cfg)
        (d / "check-review.md").write_text("All advisory items PASS.\n", encoding="utf-8")

        assemble.assemble_summary(d, self.cfg)

        rows = signoff.open_needs_human(d / "SUMMARY.md")
        self.assertEqual(len(rows), 1, rows)
        self.assertIn("external dependency: protoc — cannot compile the stubs", rows[0])


if __name__ == "__main__":
    unittest.main()
