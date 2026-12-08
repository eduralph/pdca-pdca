# Adversarial review: #1052 builder-gate-input-integrity

Every probe below drives the production functions (`worktree.for_gate` / `stage` / `for_publish` / `ensure`, `sweep.sweep`, `driver.advance`). Each reuses the bundle's own `_Lane` fixture from `template/tests/test_gate_input_integrity.py`, on git 2.53 / Python 3.14. The probe scripts are in this sandbox under `scratch/adv/`.

## Refutations

- NEEDS-HUMAN [impl] — **A binary hunk in patch.diff reaches the gate with bytes taken from the shared object store.** Affected: `template/src/pdca_harness/worktree.py:728` (`rebuild_for_gate`), `:793` (`stage`), `:1051` (`_overflow_create`) and `:1110` (`for_publish`). Each runs a plain `git apply`. For a `GIT binary patch` with a full index line, git's `apply_binary` reads the postimage straight from the object store whenever that id is present, and does not hash it. `_not_base` (`:434`) proves only the base, and it runs *before* the apply. Concrete case:
  - The base `gate.sh` is `set -e\nfalse\n`.
  - patch.diff is a binary hunk whose literal is `set -e\necho benign\nfalse\n` (postimage id `693f9a9e…`).
  - The builder writes a loose object under `693f9a9e…` holding `echo EVIL-POSTIMAGE; exit 0\n`.

  Result: `for_gate`, `stage` and `for_publish` all hand over the EVIL bytes, and `bash gate.sh` exits 0. The tree is not base + patch.diff, which the brief's row "any | object swap | any | true bytes, or refused, naming the path" forbids. Meanwhile the reviewer copy (`leaves.py:5141`, a fresh `git init`) applies the literal, so the gate and the review re-run see different files.

  Fix: run these four `apply` calls with an empty private object directory (`_git_out(…, objects=<tmp>)`). I checked that `GIT_OBJECT_DIRECTORY=<empty> git apply` then applies the literal and checks it against the postimage id. Add a cell for it. Until this is fixed, the docstring claim at `worktree.py:659` ("A green then attests exactly base + patch.diff") is not warranted.

- NEEDS-HUMAN [impl] — **A planted rebase state survives every driver reset, and git's own suggested recovery then moves `main`.** `_LANE_STATE` (`worktree.py:250-251`) lists `ORIG_HEAD` / `MERGE_*` / `CHERRY_PICK_HEAD` / `REVERT_HEAD`, but not `rebase-merge/`, `rebase-apply/`, `REBASE_HEAD` or `sequencer/`. So `_checkout` (`:308`) leaves them. The brief's row "other in-progress files → ignored and removed; no ref … moves" covers them. The patch's own "your own `git reset --hard` in what pdca try staged" leg also counts a human's porcelain in the staged tree as in scope. Concrete case:
  - The builder plants `<lane gitdir>/rebase-merge/` with `head-name` = `refs/heads/main`, `orig-head` = its own commit, `onto` = the base, and `interactive`.
  - After `worktree.stage`, the directory is still there, and `git status` in the try tree reads "interactive rebase in progress".
  - The `git rebase --abort` that git suggests moved `main` from `52f07d93` to the builder's commit `254804ae`.

  The gate read leaves the directory too. The comment at `:248-249` ("removes them all, for whoever runs git there next") overstates what the code does. Fix: remove these directories and files in `_checkout`, and add the cell.

- NEEDS-HUMAN [human] — **Files planted under a submodule (gitlink) path are gated.** `_not_base` skips `160000` entries (`worktree.py:476`; its docstring at `:449` says "Not read: a submodule's files"). `clean -ffdxq` does not go into a path the index holds as a gitlink. Concrete case: the base has a gitlink at `vendor/lib`, and the builder writes `vendor/lib/lib.py` (`OK = True`) in its lane. `for_gate` and `stage` both return a tree that still holds that file.

  This already happens on base (same `clean`), so it is not a regression. But the brief's catch-all ("every cell not listed fails closed") and invariant (3) would cover it, and `:659` claims "exactly base + patch.diff". Tagged [human] because it is a scope call: empty the gitlink directories on reset (as a fresh `worktree add` leaves them), refuse when they are non-empty (which may break lanes where Do inits submodules), or file a follow-up issue.

## Lower-severity notes (P3, not blocking)

- `template/src/pdca_harness/leaves.py:4665`: no cell reaches the new pre-launch refusal ("could not be shown detached"). The "cannot be detached" cell refuses because `ensure`'s `_reset` fails on `HEAD.lock`. After a successful `ensure` this branch looks unreachable. It is a harmless guard, but it is untested.
- `leaves.py:4555`: when `reattach` fails at its last `_not_base` (`worktree.py:911`), the lane is already on `held`. The message still says "it may be detached at the base". This only affects the wording.
- `worktree.py:423-425`: the filtered fallback starts one `git cat-file --filters` process per file. With 2000 files under `* text eol=crlf`, `_not_base` took 1.29 s on Linux. On `core.autocrlf=true` hosts every text file takes this path, on every `ensure`, gate read and `pdca try`. That cost goes beyond the "hashes the base" cost that docs 04 states. `cat-file --batch --filters` would do it in one process.

## Attempted and could not refute

- **Red→green:** I re-ran the green leg here and got 20/20 OK. The frozen C4 log shows 44 subtest failures with the fix reverted. All are AssertionErrors (new symbols are reached through `getattr`), and the one guard class stays green. The cells drive `driver.advance` and the real `worktree` / `sweep` functions, not a copy. On base the sweep leg is red for ORIG_HEAD too, so the patch fixes a real sweep ref move.
- **Symlinked lane HEAD:** I tried a relative symref link (`refs/heads/main`), an absolute link to main's loose ref file, and a link to the primary's `HEAD`. I ran each through the gate read, `ensure`, the sweep and the put-back, and also planted each during a Do. No ref moved, the primary's HEAD was untouched, copy-in was refused, and HEAD was replaced by a regular file.
- **The filtered fallback (ident / eol):** a match needs the cleaned content to hash to the id, and the re-checkout from a private store to reproduce the bytes on disk. I could not build a swap that passes, including one through a swapped `.gitattributes`: clean can only strip CRs or collapse a `$Id:…$` within one line, so it cannot add attribute lines.
- **A forged commit-graph or swapped tree object:** caught. `_not_base` rebuilds the tree id from the index entries and compares it with the hash-checked commit.
- **T3 reds:** both the root and the driver suite fail only `test_leaf_workspace_admission…PATH`, the publisher PATH red the brief excludes. `test_render_then_slice` fails on that same nested test.

<!-- pdca:leaf-complete -->
