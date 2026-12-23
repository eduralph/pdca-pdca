# Build notes: #1252, attempt 3

A build-notes line now counts as a declared external dependency only when it names one, as the
brief's rule says. The new test fails without the fix and passes with it (gate C4). The two full
suites fail on the same four tests with and without the patch (see Evidence).

In the examples, `M` stands for the marker words `NEEDS-HUMAN external dependency`, and `/`
stands for a line break.

## Decisions to check

1. **Underlined text directly under an empty marker is still an item.** In `M:` /
   `Next section` / `------------`, with no blank line between, Markdown joins the marker and the
   text into one heading. The text can therefore be the marker's value, and the brief keeps a
   line that can be read two ways. Attempt 2 dropped this layout, and with it `- M:` / `protoc` /
   `---`, where Markdown sees a value above a rule. With a blank line between, `Next section` is
   a heading and the marker is no item, as round 1 asked.

2. **After a blank line, a value directly above `---` is lost.** In `M:` / blank line /
   `protoc — cannot compile` / `---`, Markdown renders the value as a heading, so by the brief's
   rule the marker names nothing. A blank line above the `---` keeps the item. Round 2 asked for
   underlined headings to be recognised. Only the length of the underline sets this case apart
   from an underlined `Step 2 — verify`, and Markdown ignores that length.

3. **A bullet in front of a bold marker is now read.** `main` ignores `- **M:** qemu` and
   `__M:__ qemu`, so such a declaration vanishes. The brief says that bullets and emphasis carry
   no meaning, so the patch reads both. Notes like these now produce a §6 row. A `1.`, `>`, `###`
   or `- [ ]` in front still hides the marker, as on `main`.

4. **Some lines that say "none" are still items**, because the brief compares the whole name with
   `none`: `M: none. Every tool was present.`, `M: none (all there)`, `M: none, all there` and
   `M (none — all there)`. `M-free build` is one too, because the hyphen counts as a separator.
   Each costs one tick.

## Findings carried forward

| Finding | Now |
|---|---|
| Round 1: `M (sdk:)` and ``M `sdk:` `` were dropped | Items. Only a bare word that ends in a colon is prose. |
| Round 1: an empty marker above an underlined heading was an item | No item, if a blank line stands between (decision 1). |
| Round 1: `#1234 blocks the stubs` was read as a heading | The marker above it stays an item. A heading needs a space or the end of the line after the `#`s. |
| Round 2: `n_one` was read as `none` | An item in all four forms. Only a pair of `*` or `_` runs is emphasis; a lone `_` belongs to the name. |
| Round 2: `none` padded with whitespace, `M (\tNONE.\t)`, was an item | No item. |
| Round 2: clear underlined headings were missed | Recognised with a dash in the title, with `===`, over several lines, and with an indented underline. |

Each has a case in the test. The findings held for you (9 in round 1, 8 in round 2) are in
`deferred-findings.json`; I did not open that file.

## How a line is read

`_names_external_dep` (`assemble.py:1128` in the patched file) removes paired emphasis, then
tries each occurrence of the words `external dependency` for one of the four forms. A name that
is empty, `none` or `n/a` does not count. If the line ends in its separator, `_value_may_follow`
(`:1117`) looks at the next non-blank line, and `_heading_at` (`:1093`) decides whether a heading
starts there. Code fences are followed by the package's own tracker, `split._unfenced`
(`split.py:69`).

The text of an item is built as before. The Do-exit halt still reads the same parser
(`dependency_halt.py:87`), and that file did not change.

## Changes, by line on `main` @ `3047b92`

| Place | Change |
|---|---|
| `template/src/pdca_harness/assemble.py:18` | Import `split`. |
| `assemble.py:1069` | Insert the rule: its patterns and the three functions above. |
| `assemble.py:1079` | Replace the docstring's sentence on the match with the new rule. |
| `assemble.py:1083-1086` | The loop asks `_names_external_dep` instead of "does the line contain the words". It also strips a bullet in front of emphasis (decision 3). |
| `docs/04-do.md:300` | One sentence: a line that names no dependency, or says `none` or `n/a`, declares nothing. |
| `template/tests/test_dependency_marker_prose.py` | New, 9 tests. It holds every line of the brief's Cases. |

## Evidence

| Check | Result |
|---|---|
| C4, `run-verify.sh` | Pass. Without the fix 57 failures, with it 9 tests OK. |
| The three suites the brief names | Pass, files unchanged. Together with the new test: 97 tests, also on Python 3.11 and 3.12. |
| T3, `run-suite.sh`, on clean clones of the base and of base + patch | The same failures on both (listed below). |
| T2, `run-docs-check.sh` | Pass. |
| C5, `run-prod-path.py` | The test imports the production package. |
| Commit hooks | `gitleaks` finds nothing in the three files (I have 8.21.2, the repo pins 8.30.1). The repo sets up no formatter. |
| Headings, against the docs site's Markdown parser | 1.47 million documents. The patch never saw a heading where the parser saw none. In 2–3 % it missed one, so a row stays; most of those are headings inside list items. |
| The rule, against a second, independent reading of the brief | 400,000 random marker lines, 99.5 % agree. None of the lines that only the patch drops names a dependency in one of the four forms. |
| Old parser against new | 100,000 random documents. No item is reworded or reordered, and new items come only from decision 3. |
| Speed | The slowest hostile line of 20,000 characters takes 1.7 s. A row of `*` took 54 s until I limited an emphasis run to three characters. |

The T3 failures, on the base and on the patched tree alike:

- `test_publisher_gh_finds_no_login_in_the_os_keyring_either` needs a Unix socket, which my
  sandbox blocks.
- `test_real_installed_copy_nests` wants a root-owned `bwrap` copy. Inside my sandbox, files owned
  by root show up as owned by `nobody`.
- `test_no_pdca_toml_is_clean_error_not_traceback` fails only in the rendered instance's suite. I
  did not look for the cause.
- `test_render_then_slice` runs that rendered suite, so it fails with the three above.

In the worktree itself, three root tests could not start: they copy the tree, and the sandbox puts
unreadable placeholder files in it. That is why I used clean clones.

### The three questions

- **(a) Genuine red?** Yes. C4 reverts the production change and reruns the test: 57 failures, in
  7 of the 9 tests. The other two, `test_a_named_dependency` and
  `test_a_separator_with_the_value_below`, hold the brief's "still an item" list, which `main`
  already gets right.
- **(b) Production path?** Yes. The tests call `assemble._declared_external_deps` and
  `dependency_halt.declared_dependencies`. The §6 test goes through `gates.run_gates`,
  `assemble.assemble_summary` and `signoff.open_needs_human`. Nothing is mocked.
- **(c) Fixture includes the fault?** Yes. The §6 test puts every "not an item" line of the brief
  into one build-notes file, next to one real declaration that has to survive.

## Ruled out

- **Settling decision 1 by the width of the underline.** Two more lines in `_heading_at`:

  ```diff
  -    if text and at > 0:
  +    if text:
  -                return bool(underline) and len(underline[1]) >= len(text[1])
  +                return (bool(underline) and len(underline[1]) >= len(text[1])
  +                        and (at > 0 or len(line.strip()) >= len(lines[at][0].strip())))
  ```

  I tried it. It drops the marker above `Next section`, but also `- M:` / `protoc` / `------`,
  which Markdown reads as a value above a rule. A lost declaration is the expensive mistake.
- **Removing every `*` and `_`**, as attempt 2 did, turns `n_one` into `none`. Stripping them only
  at the edges of the name turns `none_` into `none`. Removing pairs takes one pattern and a
  two-line loop (`assemble.py:1084` and `:1134-1135` in the patched file).
- **A Markdown parser as a dependency.** `markdown-it-py` and the `mdurl` it needs would join the
  package's one runtime dependency (`template/pyproject.toml.jinja:14`), to replace 30 lines
  (`assemble.py:1085-1114`). I used it only to check those lines.
- **Reusing `brief._HEADING_RE`** (`brief.py:34`) for `#` headings. It saves one line, but it
  accepts any indentation. Indented code such as `    # apt install protobuf-compiler` would then
  count as a heading and drop the marker above it.
- **Following HTML comments**, which takes `rubric.py` nine lines (`:61`, `:66-73`). The line that
  opens a comment is itself the next non-blank line, and it is no heading. So this would matter
  only for a marker that is itself commented out.
- **Requiring ` — <what it blocks>`.** It was rejected on #642, and the brief forbids it.

## Not done

- I did not repeat Plan's count over the 4,418 real build-notes files, because my role reads only
  the brief. Plan's figures were 388 lines read and 34 dropped, all prose. To check them against
  the shipped parser, run this from `template/` with `PYTHONPATH=src` and pass the folder that
  holds the bundles:

  ```python
  import sys
  from pathlib import Path
  from pdca_harness import assemble, split

  read = dropped = 0
  for path in Path(sys.argv[1]).rglob("build-notes.md"):
      lines = list(split._unfenced(path.read_text(encoding="utf-8", errors="replace")))
      for i, (line, _) in enumerate(lines):
          low = line.strip().lstrip("-*").strip().lower()
          if low.startswith("needs-human") and "external dependency" in low:
              read += 1
              if not assemble._names_external_dep(line, lines[i + 1:]):
                  dropped += 1
                  print(f"{path}: {line}")
  print(f"{read} lines read on main, {dropped} of them dropped now")
  ```

- I pushed nothing and opened no PR. No external tool or service was missing for the build.
