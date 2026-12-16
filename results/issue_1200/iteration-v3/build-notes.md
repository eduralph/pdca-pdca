# Build notes: issue 1200, iteration 3 (draft proposal 0009, installable package)

Base: `eduralph/pdca-harness@main` at `3192c44`, the worktree's HEAD. That is the commit the
brief's facts were checked on, so no fact moved. In this file, `draft:N` means line N of the
new `docs/design/proposals/draft/0009-installable-package.md` in this patch, and `v2:N`
means line N of the iteration-2 draft (`iteration-v2/patch.diff` line N+18).

## What the patch does

- **New draft.** `docs/design/proposals/draft/0009-installable-package.md` (469 lines).
  - It is built from `docs/design/templates/proposal.md`: the same frontmatter keys, the
    template blockquote and the seven sections.
  - Its frontmatter and voice follow `0006-least-privilege-agent-identity.md:1-14`.
- **Index row.** `docs/design/proposals/README.md:28` is the 0009 row, directly after the
  0007 row (`:27`).
  - 0007 is the highest-numbered row on this base: `git ls-tree -r 3192c44
    docs/design/proposals` has no 0008 or 0009 file.
  - #1199 (0008) has not merged.
- **Numbering.** 0009 is free on the base, so the fallback was not needed. 0008 stays
  #1199's.
- **No test file.** The brief says "Test file: none". C4 exits 77 by design.
- **Patch scope and application.** `patch.diff` covers exactly those two paths. It applies
  cleanly to `3192c44`:
  - I used `git read-tree 3192c44`, then `git apply --cached --check`, then
    `git apply --cached`, all into a throwaway index.
  - The resulting blobs equal the worktree's: README `1d7fc2c`, draft `b97e64e`.

## Carry-forward, iteration 2: how each P1 was addressed

1. **C5 P1: "Require a final artifact that pip can actually install wherever it can install
   an RC."** v2 defined an "eligible" final by `Requires-Python` alone (v2:233-236). The
   reviewer showed pip selecting an RC when the only final's wheel was tagged for another
   platform. v3 changes three things:
   - **Installability** (draft:230-232): a release is *installable* in an environment when
     it is on PyPI, not yanked, its `Requires-Python` admits the interpreter, and it has a
     file the install accepts there (a wheel whose tags fit, or the sdist where the install
     may build from source).
   - **The rule** (draft:233): "wherever a candidate is installable, a final is installable
     too".
   - **Plain installs** (draft:219-228): a plain install covers wheel-only as well as
     default-format installs. The text names the four ways a final can drop out: yanked,
     deleted, `Requires-Python`, or no acceptable file.
   - **One artifact shape (decided)** (draft:235-244): every release, RC or final, uploads
     its sdist plus one `py3-none-any` wheel, which ADR-0008's stdlib-only rule allows.
     Reach then differs only by `Requires-Python` and by missing or yanked files. The two
     duties (the upload gate, and yank/delete only if the rule still holds) now cover a
     final *file* too, not only a whole final.
2. **C5 P1: "Apply package confinement to any executable extension loaded by the driver."**
   Item 4's invariant (draft:90-102) now enumerates the code it covers:
   - the interpreter and standard library;
   - the package and every directory on its import path;
   - the environment;
   - the launcher it was started through;
   - "any code an extension point makes it load or run (item 1)".

   Item 1's constraint (draft:298-303) requires that code to meet item 4's invariant "as
   the package does". It names the consequence: the planned `pdca_ext/` home
   (`0007-copier-template-distribution.md:29-30`) is held to that bar in a package
   instance.
3. **T5 P1: wheel-only graduation install.**
   - Default install (draft:117-128): the administrator installs and upgrades "**from the
     published wheel only**, through an install that refuses to build from source (for
     pip, `--only-binary :all:`)".
   - Graduation (draft:338-340) now reads "a wheel-only install … which refuses to build
     from source".
   - Suite 2 installs "wheel-only, into a clean administrator-owned environment"
     (draft:172-174).
4. **T5 P1: evidence for the published sdist.** The release workflow's "only tested files
   are published" invariant (draft:205-208) decides that the wheel is **built from the
   sdist**. So the suites that install the wheel exercise the sdist too, and the publishing
   job uploads exactly those two files once every suite item 5 requires has passed. The
   graduation bullet (draft:335-337) names "an sdist and the wheel built from it that the
   release's suites installed".
5. **Code-review P1: item 4's invariant vs the item 1 constraint.** I took option (i) from
   the finding: item 1's loaded code must meet item 4's invariant (fix 2 above). That is
   also the bar C5 asked for.
   - v2's invariant said "the code the driver runs is out of the leaves' reach"
     (v2:97-101). That would also have covered gate commands, which are instance files.
   - v3 names the covered code exactly. The new **Scope (decided)** paragraph
     (draft:104-115) lists what stays under today's instance-root rule in either shape:
     `pdca.toml`, the gate commands an instance configures, and the item-2 assets,
     including the hook the `gh` guard shim consults (`guard.py:56`).
   - Security impact lists that as an accepted residual (draft:390-393, citing R10/R11 at
     `10-quality-risks-glossary.md:46-47`).

## Carry-forward, iteration 1: re-checked, not regressed

- **RC continuously eligible:** the standing rule is kept and strengthened (fix 1 above).
- **Supported platforms vs release coverage:**
  - The item 5 invariant (draft:160-165) now carries the Linux-only runner fact and the
    "a platform joins only with a runner" rule. v2 had these in a separate Platforms
    paragraph (v2:187-190), which I merged here.
  - The first packaged release still requires suites 1 and 2 only (draft:181-186).
  - The workflow-permission claim is now limited to the new workflow (draft:200-201). v2's
    comparison with the triage and welcome workflows is dropped, so no claim about them
    remains to be wrong.
- **Eject vs the confinement verdict:** kept and made more precise. The scope paragraph
  puts an ejected instance's driver under today's rule (draft:104-115). The default-install
  paragraph says "An ejected instance's own `.venv` is the eject shape" (draft:120-121).
- **macOS vs release CI:**
  - macOS stays unsupported for the package until a runner and a location exist
    (draft:139-142, Open question 3).
  - New, draft:135-136: "Support (item 5) is a promise, not a gate: wherever the wheel
    installs, the confinement row alone decides whether a model leaf starts." The new
    `py3-none-any` decision makes the wheel installable on macOS and Windows. This sentence
    keeps that from reading as a contradiction with "not supported".

## Advisory findings (P2/P3) also handled

These are not rebuild triggers, but they were cheap.

- **P2, Python floor vs matrix.**
  - Item 5 (draft:153-158) no longer implies a 3.11 commitment. The package's versions are
    "deferred to implementation" and listed in Deferred (draft:468-469).
  - The eject's support is now stated as the versions suite 1 runs on, 3.12 today
    (`render-check.yml:38`). Without that, the "no unexercised supported path" invariant
    would have been false for the eject on 3.11.
- **P2, predecessor selection** (from the reviewer's evidence) is a new Deferred bullet
  (draft:464-467). `prior_release_ref` (`tests/test_update_compat.py:55-69`) returns the
  commit's own tag once it is tagged. Suite 3 now says "newest *earlier* packaged final".
- **P3, version table:** the redundant third row is now one sentence (draft:211-212).
- **P3, length:** see below.

## Two more consistency fixes found in my own read-through

- **"The user the leaves run as" → "any user a leaf runs as"** (draft:95). The
  default-install paragraph says "a leaf's user" (draft:124-125), which is also per leaf.
  Open PR #1199 (proposal 0008, per-role OS users) would make the leaf user plural. The old
  wording would have quietly assumed one user.
- **The launcher.** v2's invariant covered "the `pdca` launcher" (v2:99), while item 2 lets
  the companion add a per-instance shim. v3 says "the launcher it was started through"
  (draft:93), and the item 2 constraint adds "a shim is a launcher that item 4's invariant
  covers" (draft:304-307). An alias lives in a shell startup file, which the residual
  already covers (draft:394-395).

## Alternatives I weighed, with costs

- **Extension code: option (ii) from the code review** (carve it out under the eject rule
  and list it as a residual). Cost: about 3 lines. Rejected: C5 asked for the opposite
  ("Apply package confinement to any executable extension loaded by the driver"), so (ii)
  would have traded one P1 for another.
- **Gate commands under item 4 too.** Rejected:
  - Every instance's own gate scripts would have to be root-owned. In this instance that
    means `engine/scripts/run-*.sh`, with a `sudo` step for every gate edit.
  - That is item 2's ground (instance files).
  - It protects nothing against *confined* leaves that the seed denial
    (`leaves.py:6288-6301`) doesn't already. An unconfined leaf already acts as the
    operator.

  I made it an explicit residual instead (draft:390-393).
- **The `gh` guard hook in the package.** Moving the hook out of the instance would need an
  item-2 decision. I named it as an instance file and a residual rather than deciding the
  companion's item.
- **RCs never uploaded to PyPI.** That makes the invariant trivial, but the brief maps
  `vX.Y.0-rcN` to a PEP 440 pre-release, and "where an initial RC goes" is in the mandated
  Deferred list. The standing rule already allows never uploading (an empty upload set
  satisfies it).
- **sdist evidence.** I weighed three options:
  - (a) build the wheel from the sdist (chosen): zero extra suites;
  - (b) a second run of suite 2 on a wheel rebuilt from the sdist: one more full suite per
    release;
  - (c) publish no sdist: contradicts the brief's "sdist + wheel from the tag".

## Length: 469 lines against "about 300–400"

v2 had 464. Sections:

| Section | Lines |
|---|---|
| Motivation | 27 |
| Core decision | 33 |
| Item 4 | 70 |
| Item 5 | 37 |
| Item 7 | 84 |
| Constraints | 19 |
| Instance surface | 23 |
| Alternatives | 17 |
| Graduation | 23 |
| Security impact | 45 |
| Backward compatibility | 13 |
| Open questions | 19 |
| Deferred | 39 |

The five P1 fixes needed about 30 lines of new decided text: installability, the artifact
shape, the scope paragraph, wheel-only, sdist-from-wheel, the item-1 bar and the eject's
Python versions. I took out about 25 lines elsewhere:

- merged the Platforms paragraph (v2:187-190) into item 5's invariant;
- folded "Why host tooling" (v2:267) into Wheel contents;
- folded alternative (d) (v2:327) into (b) (draft:322-324);
- folded Open question 5 (v2:428) into the ADR-0016 bullet (decided: `doctor` warns,
  draft:282);
- dropped the duplicate console-script bullet from Backward compatibility (v2:402);
- dropped the workflow-permission comparison (v2:204-207).

What remains is mandated content or a template section, and it holds no procedure: no
algorithm, hash input, step order, fixture shape or interpreter flag outside the Deferred
list. The one pip option, `--only-binary :all:`, is the wheel-only decision named
concretely, as the T5 finding asked; it is not a check procedure.

## Facts re-checked during this run

- **Citations.** A script resolved every backticked `path:line` cite in the draft (bare
  file names by unique basename, `:N` continuations by the preceding file) and printed the
  cited lines. I read each against its claim; all match.
- **Driver size.** `template/src/pdca_harness/leaves.py` has 11,797 lines (`wc -l`).
- **Base tree.** There is no root `pyproject.toml` and no release or publish workflow on
  `3192c44` (`git ls-tree`).
- **PyPI.** `pdca-harness`, `pdca_harness` and `pdca` all still returned 404 from
  `pypi.org/pypi/<name>/json` on 2026-12-16 (draft:190).
- **Issues**, through the public REST API:
  - #1118 says "pins it like any other dependency" (the quote at draft:279-280) and was
    raised by "the pdca-pdca Act review of 2026-12-09".
  - Its item 1 allows "config, hooks or overlays". Code hooks are therefore in scope for
    item 1, which is why its constraint covers loaded or run code.
  - Its item 2 keeps `.claude/hooks/*` in the instance, which matches the residual.
  - #1058, #1059, #1079, #1195–#1197, #342, #495 and #1201 all have matching titles. #1201
    is referred to only by issue link (`grep 0010` finds nothing).
- **The driver loads no instance code today.** I ran `grep -rnE` for
  `importlib|runpy|exec\(|spec_from_file_location|sys\.path\.(insert|append)|__import__`
  in `template/src/pdca_harness/`. Its only hit is `cli.py:131-148`, where `pdca flow`
  re-execs itself under `systemd-inhibit` or `caffeinate` (#244).
  - That re-exec forwards argv as is, or uses `sys.executable -m pdca_harness.cli` for a
    `.py` argv[0] (`cli.py:115-122`). The launcher clause covers it (draft:93).
  - The inhibitor binary is found on `PATH` (`cli.py:110`), and so is a bare `pdca`
    argv[0]. So a directory early on the operator's `PATH` that a leaf can write stays the
    accepted residual at draft:394-395. The draft needs no change.

  Extension code is therefore new ground (item 1 or `pdca_ext/`), not something the
  invariant newly breaks.

## The 9 deferred plan-level findings (`deferred-findings.json`)

The carry-forward routes these to Plan, not to this build. Here is how this build stands
against each, so none is mistaken for open build work.

| # | Finding (short) | Where this build stands |
|---|---|---|
| 1 | The numbering fallback collides with the companion's number | Not used: 0009 is free on `3192c44` |
| 2 | Link to the companion, or only name it? | Issue link only, #1201 (draft:295); no file link and no number |
| 3 | #1199 merged before Do's base | Not the case: the base has no 0008 file or row, and the 0009 row follows 0007 (README:27-28) |
| 4 | The brief was not checked against the tracker | Checked through the public REST API (see "Facts re-checked") |
| 5 | Criterion 3 lets the core decision become an open question | It is decided (draft:48-50). Open questions 1–4 cover the build root, Windows, macOS and the exact path (draft:412-429) |
| 6 | Nothing says what builds the wheel | Build-source invariant decided (draft:254); where the build root lives is Open question 1 (draft:414) |
| 7 | Console-script name vs namespaced `cli_name` overlap | One console script, `pdca` (draft:77); per-instance `cli_name` commands are left to item 2 (draft:304-307) |
| 8 | "Companion draft 0010" is easy to get wrong | No "0010" anywhere in the draft (`grep`) |
| 9 | #1059→#1195–#1197 and #1079 can't be checked from the target | Titles checked through the public REST API |

## Checks run on the patched worktree

| Check | Result |
|---|---|
| T2-docs row: `engine/scripts/run-docs-check.sh` (advisory) | lint OK; 77 pages; link audit OK; exit 0 |
| host-ci-docs row: `engine/scripts/run-host-ci.sh` (gating) | "docs lint clean, site render + link audit clean"; exit 0 |
| `.github/docs-check/docs_links.py` (`python3 -I`) | 729 relative links in 83 Markdown files, 0 broken |
| `.github/docs-check/adr_index.py` | 16 ADRs, 0 problems |
| `unittest discover -s .github/docs-check` | 6 tests OK |
| `docs/publishing/tools/test_docs_permission_mode.py` | 6 tests OK |
| `docs-immutability.yml` | not runnable locally. A file missing on the base has no base status (`git show` fails at `docs-immutability.yml:60`), so `document_status` (`:118-138`) returns 1 and the check passes it (`:232`). README falls through to `*)` (`:134-136`). So both changes are allowed |
| `git diff --check` | clean |

**Commit hooks** (`.pre-commit-config.yaml`). They are a machine-local file-name filter and
gitleaks; there is no formatter.

- Neither path matches the filter regex.
- `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` exits 0 on both files. This
  used the local gitleaks 8.21.2; the hook pins v8.30.1.
- I did not run `pre-commit run`. It would install the pinned hook repository into
  `~/.cache/pre-commit`, which is outside my write roots.

**Worktree state left behind** (the harness reclaims both):

- The new draft is marked intent-to-add (`git add -N`) in the worktree's index, so the
  `git ls-files`-based `docs_links.py` sees it as CI will. That index entry is the only git
  state I changed.
- A throwaway index from the apply check remains at
  `<worktree gitdir>/pdca-do-check-index`.

## Forced refutation

- **(a) Genuine red? Yes, for the machine-checkable part.** The brief names no behavioural
  test, and the C4 verification tier exits 77 by design (`brief.md:64-65`, `:165`).
  - Success criteria 1–4 and 6 (`brief.md:17-56`) are judged by reading.
  - Criterion 5 is decided by the docs checks.
  - Within that scope, the checks that can go red do go red:
  - **Artifact presence.** `git cat-file -e 3192c44:docs/design/proposals/draft/0009-installable-package.md`
    fails on the base, and the base README has 0 `0009` rows. The patched tree has the
    draft and exactly 1 row at `:28`.
  - **NC1, broken relative link.** I appended `[a missing ADR](../../adr/0099-missing.md)`
    to the real draft:
    - T2 exit 1 ("1 dangling output link(s), 1 unresolved source link(s)");
    - host-ci exit 1;
    - `docs_links.py` exit 1, naming `0009-installable-package.md:471`.
  - **NC2, Obsidian wikilink.** I appended `[[0007-copier-template-distribution]]`. T2 exited
    1 ("Obsidian wikilink [[...]]"), and so did host-ci.
  - **Restoring.** After each control I truncated the file back to its original size. The
    sha256 matched the original (`1bbdd93c…`) both times. No backup file was written.
- **(b) Production path? Yes.** The gates ran the target's own checkers on the patched
  worktree: `docs/publishing/tools/lint_docs.py`, `render_site.py --check`,
  `.github/docs-check/docs_links.py` and `adr_index.py`. They ran through this instance's
  configured gate scripts and the workflow's own invocation. Nothing was a copy.
- **(c) Fixture includes the fault? Yes.** The fixture is the real worktree at the base
  commit plus the actual patch, and the negative controls injected their faults into the
  real draft file.

## For the human at sign-off

No external dependency was missing, so there is no `NEEDS-HUMAN external dependency`
marker. The brief's one dependency, `docs-render deps (.venv)`, is present: `import
markdown_it, yaml` works in the instance `.venv`, and both docs gates ran with it.

The C4 tier's exit 77 sends the design to you for a reading. In order:

1. **Each P1 fix**, at the draft lines listed above:
   - RC installability: draft:219-244;
   - extension code under item 4: draft:90-102 and :298-303;
   - wheel-only: draft:117-128 and :338-340;
   - the sdist through the wheel built from it: draft:205-208;
   - the invariant/scope split: draft:104-115.
2. **Consequence for the companion (#1201).**
   - Instance extension code, including `pdca_ext/`, must live somewhere item 4's invariant
     holds; in practice it is root-installed or shipped in the package.
   - A per-instance shim must be root-owned too. This is stricter than v2 and follows from
     the C5 finding; it is the item most likely to need your call.
3. **Accepted residual.** Instance files stay leaf-writable to unconfined leaves in both
   shapes, as today (draft:390-393). This includes `pdca.toml`, gate scripts and the
   `builder_guard.py` hook that the `gh` shim consults.
4. **The default setup changes.** Installing and upgrading become a `sudo` action from
   wheels only (draft:117-128). macOS and native Windows stay on the eject (draft:139-149).
   The reviewer's fitness-to-purpose row put this to you.
5. **The eject's support is now stated per Python version**: 3.12 today, the version the
   render CI uses (draft:153-158).
6. **Length**: 469 lines (see above).
