# Build notes — issue 671 / cleanup-closes-a-duplicate-as-a-duplicate (iteration 4)

Target: `eduralph/pdca-harness` `main`. Worktree HEAD = `origin/main` = `43b112c`; the brief's
`d6057eb` is an ancestor, and `cleanup.py` / `test_cleanup.py` are unchanged since it. Lines
marked "pre-patch" are on `43b112c`; all other lines are on the patched worktree.

## What this round changes

**The code does not change.** `patch.diff` is byte-identical to `iteration-v3/patch.diff`
(sha256 `719dabb9…f8fe103` for both; `cmp` clean). Iteration 3's full Check found no
implementation defect (C1–C5, T1, T2, T5 PASS; advisory code review "no correctness bug").
The only finding sent back is T3: the real close-and-comment call was never run against
github.com. That finding is about evidence, not code, so I worked on the evidence:

1. I ran the **production `cleanup.run` with the real `gh` 2.103.3** (nothing mocked) against
   a local fake GitHub and recorded exactly what gh sends. Red/green holds at that level too.
2. I re-read GitHub's **live schema** and a fresh sample of **real github.com duplicate
   closes** (read-only).
3. I wrote a **one-command live check** that runs the same flow against a real sandbox repo,
   for whoever is allowed to write there (appendix).
4. I **declared the missing sandbox properly** this time. Iteration 3's declaration named a
   dependency that no check row matched, so the harness recorded it as "unconfirmed: no
   parseable proposed row names it" (`iteration-v3/dependency-adjudication.json`). This
   round's declaration and row share one id, `sandbox-gh-issues`.

## 1. Why there is still no live GitHub write

A live run needs to open two issues and close one as a duplicate. I did not do that:

- The only sandbox credential provisioned for live checks on this host,
  `~/.config/pdca/sandbox-gh-token` (the `sandbox-gh-token` row, instance `pdca.toml:1263-1268`),
  is dead: `gh api repos/eduralph/pdca-stack-sandbox` with it returns `401 Bad credentials`.
  That registered row's own command exits 1 here today.
- Its documented scope is "Contents + Pull requests read/write" (`pdca.toml:1267`), for the
  stack-mode live tool (#625). Issues were never part of it.
- The other credential on this host is your personal gh login. Opening a repo or issues with
  it is a visible change on your account that nobody authorized for this beat, so I left it
  alone. (Builders on #838 handled live sandbox steps the same way: written up for the human.)

So the reviewer's second option, "obtain authorized sandbox evidence", needs a credential
that is not on this host. That is the dependency declared in §6 below.

## 2. New evidence: production cleanup → real gh → local fake GitHub

The script in the appendix (`dup_close_check.py --fake`) builds a scratch instance with one
COMPLETE duplicate bundle (`Duplicate of: #1`, `Close when: now`, marker `duplicate`, empty
patch, accepted §9 — the same shape `CleanupBase._staged` builds, `test_cleanup.py:103-115`),
then calls `pdca_harness.cleanup.run(cfg, ["2"], apply=True, repo="o/r")`. Nothing is
patched: `cleanup._gh` (`cleanup.py:81-82`) runs the real `/usr/bin/gh` 2.103.3.

gh is pointed at its own `github.localhost` dev host (gh source `internal/ghinstance/host.go`:
that host uses plain `http://api.github.localhost/graphql`), reached through an HTTP proxy that
is the fake server on 127.0.0.1. HTTPS proxying is refused, so no request can reach a real
host; the run checks that none tried. The gh login for the fake host lives in a scratch
`GH_CONFIG_DIR`, so your real gh config is never read.

Patched code (`.pdca-scratch/fake-run-patched.txt` in the worktree), the requests gh sent
during the cleanup run:

```
GET  http://api.github.localhost/                      (gh auth status)
POST http://api.github.localhost/graphql  issueOrPullRequest #2   (cleanup: issue state)
POST http://api.github.localhost/graphql  issueOrPullRequest #2   (cleanup: comment probe)
POST http://api.github.localhost/graphql  issueOrPullRequest #2   (gh issue close: lookup)
POST http://api.github.localhost/graphql  addComment {"subjectId": "I_fake2", "body": "Closed as a duplicate of #1."}
     mutation CommentCreate($input:AddCommentInput!){addComment(input: $input){commentEdge{node{url}}}}
POST http://api.github.localhost/graphql  closeIssue {"issueId": "I_fake2", "stateReason": "DUPLICATE"}
     mutation IssueClose($input:CloseIssueInput!){closeIssue(input: $input){issue{id}}}
```

All 10 checks PASS: rc 0; `gh issue view` reads `CLOSED` / `DUPLICATE` with the one comment
"Closed as a duplicate of #1."; a second `cleanup.run` reports "all in sync" and sends no
mutation; nothing tried to leave the host.

Same script with `cleanup.py` reset to `43b112c` (`.pdca-scratch/fake-run-prefix.txt`): exit 1.
The same two mutations go out, but the comment is "Closed as not planned: the review
concluded a close/no-fix disposition (see the cycle records)." and the close input is
`{"issueId": "I_fake2", "stateReason": "NOT_PLANNED"}`. 4 checks FAIL (reason, comment text,
and the two wire checks on them). The fixed file was restored and the worktree diff
re-compared to `patch.diff` (`cmp` clean).

What this adds over iteration 3: the argv that `_close_issue` builds (`cleanup.py:218-221`) is
accepted by the real gh, and gh turns it into exactly one comment plus one `closeIssue` whose
input is `{issueId, stateReason: DUPLICATE}`. That is **the same mutation document** the
existing not-planned row already sends on every live `cleanup --apply`; only the enum value
and the comment text differ.

## 3. Read-only evidence about github.com itself (all reads, 2026-11-09)

- **Schema** (GraphQL introspection): `CloseIssueInput.issueId` is the only required field;
  `stateReason` is `IssueClosedStateReason` = `COMPLETED`, `NOT_PLANNED`, `DUPLICATE` (none
  deprecated); `duplicateIssueId` is a nullable `ID`, described only as "ID of the issue that
  this is a duplicate of." Nothing says it is required for `DUPLICATE`. The captured input
  satisfies the schema.
- **Real duplicate closes**: the 100 most recently updated issues closed as duplicate
  (`is:issue is:closed reason:duplicate sort:updated-desc`; ClosedEvents 2026-11-01 to
  2026-11-09): all 100 ClosedEvents carry `stateReason: DUPLICATE`, and **59 have no linked
  target** (`duplicateOf: null`), one of them closed by the `github-actions` bot, so through
  the API. github.com accepts a duplicate close with no target. (I could not tell which API
  path that bot used. Iteration 3's earlier sample had 84 of 100.)
- **gh**: `--reason duplicate` without `--duplicate-of` is a documented gh option since
  v2.88.0 (cli/cli#12811, merged 2026-03-04). Searching cli/cli issues for "reason duplicate"
  finds no report of it failing (two hits, both unrelated: #14364, #14996).

## 4. What is still unproven, and what happens if it is wrong

Unproven: that github.com's server accepts `closeIssue(stateReason: DUPLICATE)` with no
`duplicateIssueId` **on a real issue**, from gh's GraphQL path. Everything up to the wire is
shown above; the schema and real closes say the server allows it; only a live write proves it.

If github.com refused it: gh posts the comment first, then the close fails; cleanup prints
`close failed`, counts the row as failed and exits 1 (`cleanup.py:221-224`, `:657-676`). The
issue stays open with a "Closed as a duplicate of #N." comment. A re-run finds that comment,
does not post it again, and fails the same way (`_close_issue` probe, `cleanup.py:205-220`).
The issue is never closed for the wrong reason. The existing not-planned path can reach the
same half-done state on a transient failure (`_close_issue` docstring, `cleanup.py:191-201`).

## 5. The live check (about a minute)

It opens two scratch issues in the repo you name, lets the production cleanup close the
second as a duplicate of the first, checks the result, re-runs cleanup, and closes the first.

```sh
# a pdca-harness checkout with the patch applied — the cycle worktree if it still exists,
# else: git -C /home/eddie/pdca/pdca-harness worktree add /tmp/dupcheck 43b112c &&
#       git -C /tmp/dupcheck apply /home/eddie/pdca/pdca-pdca/results/issue_671/patch.diff
cd /home/eddie/pdca/pdca-harness.pdca-wt-l0
awk '/^```python dup_close_check.py$/{f=1;next} /^```$/{f=0} f' \
  /home/eddie/pdca/pdca-pdca/results/issue_671/build-notes.md > /tmp/dup_close_check.py
PYTHONPATH=template/src python3 /tmp/dup_close_check.py --fake        # offline, no writes
PYTHONPATH=template/src python3 /tmp/dup_close_check.py --live eduralph/pdca-stack-sandbox
# or with the sandbox token, once it is renewed with Issues: read and write:
GH_TOKEN="$(cat ~/.config/pdca/sandbox-gh-token)" \
  PYTHONPATH=template/src python3 /tmp/dup_close_check.py --live eduralph/pdca-stack-sandbox
```

Pass looks like this (numbers vary):

```
gh issue view: {"state": "CLOSED", "stateReason": "DUPLICATE", "comments": ["Closed as a duplicate of #T."]}
...
PASS  (cleanup: .../template/src/pdca_harness/cleanup.py; gh version 2.103.3 (2026-10-26))
```

A pass clears the T3 item and the dependency item below. If the close fails, the row needs
`--duplicate-of` after all, which the brief ruled out (`brief.md:26`, `:28`); that goes back
to Plan. If a step fails part-way, the duplicate issue may stay open; close it by hand.

## 6. The declared dependency

NEEDS-HUMAN external dependency: sandbox-gh-issues — no authorized GitHub sandbox on this host where a live check may open and close issues (the instance's sandbox token gets 401 Bad credentials, and its documented scope is Contents + Pull requests, not Issues), so the remaining T3 item, a live github.com run of cleanup's close-as-duplicate call, could not be produced here; run the live check in build-notes §5, or accept the risk on the offline evidence in §2-§3.

```toml
[[doctor.checks]]
group = "engine"
id    = "sandbox-gh-issues"
cmd   = "test -s \"$HOME/.config/pdca/sandbox-gh-token\" && GH_TOKEN=\"$(cat \"$HOME/.config/pdca/sandbox-gh-token\")\" gh api 'repos/eduralph/pdca-stack-sandbox/issues?state=all&per_page=1' --silent"
hint  = "renew ~/.config/pdca/sandbox-gh-token (it gets 401 now) as a fine-grained token on eduralph/pdca-stack-sandbox with Issues: read and write as well as Contents + Pull requests, so a live check may open and close scratch issues there"
level = "WARN"
```

What the harness will do with it (`[driver].dependency_halt = true`, instance `pdca.toml:260`):
the row's id matches the declared name, so it resolves, and its command exits non-zero here
(the token is dead), so the claim is **confirmed**. That sends this round down the close fast
path: gates recorded N/A, no reviewer, straight to sign-off, resumable with iterate-do once the
token works (instance `src/pdca_harness/driver.py:85-102`). I chose that on purpose instead of
leaving the declaration unmatched again: the patch is byte-identical to iteration 3's, whose
full Check is in `iteration-v3/` (gates and review), and my own C4/T2/T3 runs on this exact
patch are in §9. A second reviewer round could only repeat the T3 item.

Limits of the row: it shows the token can **read** issues in the sandbox, not write them;
only a write shows that. A token with only Pull requests access may also pass it, since
GitHub's issue list includes PRs. Either way the live check then fails at its first
`gh issue create` and says why, so it fails safe. I ran the `cmd` here: exit 1 (401).

Two ways to clear it at sign-off: run §5 yourself with your own login (no token change
needed), or renew the token with Issues access and answer iterate-do so the next build runs
§5 and records the output.

## 7. The full change (unchanged from iteration 3)

- `template/src/pdca_harness/cleanup.py`
  - `:31-39` module docstring matrix: a duplicate row; the old close/no-fix row (pre-patch
    `:31-32`) now says "not a duplicate".
  - `:58` `import re`.
  - `:103-120` `_pr_state(url, repo="")` (pre-patch `:95-108`): optional `--repo`, so the bare
    PR number of `Close when: PR #M merged` is read from the tracker repo. Existing callers
    pass a URL and no repo; their argv is unchanged.
  - `:323-327` the `Close when` forms and the `Duplicate of` form as regexes.
  - `:330-371` `_close_condition(cond, number, repo)` → `(verdict, text)`; only `met` may
    close. A condition naming the issue itself → `never`, with no gh call. PR via `_pr_state`:
    MERGED→met, OPEN→wait, CLOSED→never, unreadable→unknown. Issue via `_issue_state`
    (`:85-100`): OPEN→wait, CLOSED+COMPLETED→met, CLOSED otherwise→never, unreadable→unknown.
    Any other value→unknown.
  - `:374-437` `_duplicate_row(d, st, number, repo)`, modelled on the cited peer
    `_split_parent_row` (`:247-320`, pre-patch `:235-308`): reads the bundle record, checks
    other tracker items fail-closed, and closes through `_close_issue(..., reason="duplicate",
    fallback_body=body, prefer_bundle_comment=False)` with a body it builds (hand
    `tracker-comment.md`, then "Closed as a duplicate of #N." plus the met condition when it
    is not `now`). Returns None with neither a `Duplicate of` field nor a `duplicate` marker,
    so the old not-planned row runs unchanged. A target naming the issue itself is
    report-only (`:401-406`).
  - `:554-559` the hook inside `if _empty_patch(d):` (pre-patch `:425`), after the merged-PR
    and unreadable-PR checks, so a merged PR still closes as completed.
- `template/templates/brief.md.tpl:98-103`: the two optional fields right after
  `Disposition hint` (`:90-97`), each a wrapped `<…` placeholder with a short explanation.
- `docs/07-crosscutting.md:1141-1142` (pre-patch `:1141`): a duplicate row in the cleanup
  table; the old row now says "not a duplicate" and "as `not planned`".
- `template/tests/test_cleanup.py:627-855` `class DuplicateClose(CleanupBase)`, 19 tests: the
  five brief cases, the `tracker-comment.md` sub-case, `likely-close` + `Duplicate of`,
  unreadable and unrecognized conditions, two self-reference tests, and two not-planned
  guards (one reads the real template placeholders).

Marker semantics, re-checked on `43b112c`: the driver writes the first configured close class
contained in the hint (`driver.py:222-259` → `config.py:542-553`; default order
`config.py:21-27` puts `likely-close` before `duplicate`), so `likely-close — duplicate of #463`
writes `likely-close`, as the brief says. The row keys on the `Duplicate of` field too.

## 8. Choices and what I ruled out

- **No live write**: §1.
- **No `--duplicate-of`**: pinned by the brief. The wire capture shows the call needs none.
- **Not taken: iteration 3's advisory nits.** All three fail safe and were not sent back as
  build work. I left them because this round's Check is skipped by the dependency halt, so a
  code change now would reach sign-off without the harness's gates. Each is cheap if you
  want it on the next iterate-do:
  - Backticked values (`` `#41` ``, `` `now` ``) read as "not an issue number" / "not one of"
    (report-only). Fix: 2 changed lines plus one ~8-line test —
    `m = _DUP_TARGET.match(raw_target.strip().strip("`"))` at `cleanup.py:392` and
    `cond = brief.field(bp, "close when").strip().strip("`").strip()` at `:407`.
  - A template placeholder left above a filled `Duplicate of` line wins
    (`brief.parse_fields` first-match, `brief.py:30`); with a `likely-close` marker that bundle
    keeps today's not-planned close, with a `duplicate` marker it is report-only. Fix: about
    8 lines (scan for the first non-placeholder value in `_duplicate_row`) plus a test. The
    template says to fill or delete the line, so I would leave it.
  - "#53 was closed as closed, not completed" when gh gives no `stateReason`
    (`cleanup.py:368`). Wording only.
- **Not done: a test in the target suite that runs the real gh.** It would depend on gh's
  internal query shapes and on gh being installed in CI, and it goes past the brief's test
  plan. It stays a tool for the human (appendix).
- I did not act on the 6 deferred findings (held for the human, not build work).

## 9. Test runs (project runners, from the instance root, `PDCA_BUNDLE` / `PDCA_WORKTREE` set, each under `timeout`)

- **C4 `engine/scripts/run-verify.sh`**: green leg `Ran 56 tests … OK`; red leg (production
  hunks reverted, test kept) `Ran 56 tests … FAILED (failures=18)`, 18 `FAIL:` lines, no
  `ERROR:`; `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. The one
  `DuplicateClose` test green on both legs is
  `test_wontfix_marker_without_a_target_still_closes_not_planned`, which guards today's
  behaviour. Log: `.pdca-scratch/c4-run.log` in the worktree.
- **T2 `engine/scripts/run-docs-check.sh`**: `lint_docs: OK`, `render_site: wrote 70 page(s)`,
  `link audit OK`.
- **T3 `engine/scripts/run-suite.sh`**: root suite `Ran 52 tests … OK`, driver suite `Ran 2965 tests … OK (skipped=2)` (the same
  counts as iteration 3); `PDCA-EVIDENCE: root suite OK, driver suite OK`.
- **Fake-GitHub check** (§2): patched PASS (10/10); pre-patch FAIL (4 of 10).
- The worktree diff was compared to `patch.diff` after every run that touched the tree
  (`cmp` clean). `git diff --check`: no whitespace errors.
- **Formatter / commit hooks:** the target configures none. No `.pre-commit-config.yaml`,
  ruff / flake8 / black config or root `pyproject.toml`; `core.hooksPath` unset and the hooks
  directory holds only samples. CI lint is the docs check (`.github/workflows/docs-check.yml`,
  covered by T2 and the host-ci row); `docs-immutability.yml` guards only `docs/design/`.

## 10. Self-refutation

- **(a) Genuine red? Yes.** C4 reverted the production hunks (`cleanup.py`, `brief.md.tpl`,
  the docs table) and kept the test: 18 assertion failures, no errors. Main closes each of
  these bundles as `not planned` at once. At the wire, the same check against pre-patch
  `cleanup.py` sends `stateReason: NOT_PLANNED` and a comment without `#1`.
- **(b) Production path? Yes.** The tests drive the real `cleanup.run` → `_plan_bundle` →
  `_duplicate_row` → `brief.field` / `_close_condition` → `_close_issue`, patching only
  `subprocess.run` and `shutil.which` through the existing `CleanupBase` fake gh
  (`test_cleanup.py:49-93`). The fake-GitHub check patches nothing: production cleanup runs
  the real gh binary.
- **(c) Fixture includes the fault? Yes, offline; no, live.** The fixtures are real COMPLETE
  bundles (accepted §9, whitespace-only patch, a marker) with an open tracker issue, and the
  wire check uses the real gh client. The one element no fixture here includes is
  github.com's server, which is the declared dependency in §6.

## 11. Housekeeping

- Worktree scratch, untracked and not in the patch: `.pdca-scratch/` (the check script, run
  logs, scratch instances, copies of gh v2.103.3 source read for this work).
- `results/issue_671/.c4-run.log` and `.red-leg-prod.patch` are leftovers from earlier rounds.
- `results/issue_671/test_cleanup.py` is byte-identical to the worktree's
  `template/tests/test_cleanup.py`.
- The registered `sandbox-gh-token` doctor row also fails on this host now (token gets 401),
  so the stack-mode live tool (#625) cannot run here either until the token is renewed.
- Network calls I made were all reads: gh source and history in `cli/cli`, GitHub schema
  introspection, a GraphQL search plus public issue timelines and file reads, code and issue
  searches. No writes to any GitHub repo.

## Appendix: `dup_close_check.py`

Extract with the `awk` line in §5. It is the exact file I ran
(`.pdca-scratch/dup_close_check.py` in the worktree).

```python dup_close_check.py
#!/usr/bin/env python3
"""Close-as-duplicate check for `pdca cleanup` (#671) that drives the PRODUCTION code.

One flow, two targets. It opens two issues with `gh issue create`, builds a COMPLETE
duplicate bundle for the second (`Duplicate of: #<first>`, `Close when: now`), runs
`pdca_harness.cleanup.run(..., apply=True)` with the REAL `gh` on PATH (nothing mocked:
cleanup builds the argv and runs gh), reads the issue back with `gh issue view`, runs
cleanup again (it must change nothing), then closes the first issue. The target is:

  --fake             a local fake GitHub: gh's `github.localhost` dev host, reached through
                     an HTTP proxy on 127.0.0.1 (HTTPS is refused, so nothing leaves this
                     host). Also checks the exact GraphQL requests gh sent.
  --live OWNER/REPO  a real repo (use a sandbox you own). Uses your gh login, or GH_TOKEN
                     (needs Issues: read and write on that repo).

Run it from a pdca-harness checkout with the patch applied:
    PYTHONPATH=template/src python3 dup_close_check.py --fake
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from pdca_harness import cleanup, signoff, state
from pdca_harness.config import Config, LeafConfig

TODAY = "2026-11-09"


def gh(*args: str) -> str:
    p = subprocess.run(["gh", *args], capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit(f"gh {' '.join(args)} failed ({p.returncode}): {p.stderr.strip()}")
    return p.stdout.strip()


def bundle_instance(root: Path, repo: str, number: int, target: int) -> Config:
    """An instance holding one COMPLETE close/no-fix bundle that duplicates #target,
    built the way test_cleanup.py's CleanupBase._staged builds one."""
    templates = Path(cleanup.__file__).resolve().parents[2] / "templates"
    cfg = Config(root=root, bundle_root=root / "results", process_dir=root / "process",
                 templates_dir=templates, default_branch="main", tracker_system="github",
                 tracker_url=f"https://github.com/{repo}/issues", issue_id_example="1",
                 builder=LeafConfig(mode="stub"), reviewer=LeafConfig(mode="stub"))
    d = cfg.bundle(str(number))
    d.mkdir(parents=True)
    (d / "brief.md").write_text(f"- **Slug:** s\n- **Duplicate of:** #{target}\n"
                                "- **Close when:** now\n", encoding="utf-8")
    (d / "patch.diff").write_text("   \n", encoding="utf-8")
    (d / "check-gates.json").write_text("{}", encoding="utf-8")
    shutil.copyfile(templates / "SUMMARY.md.tpl", d / "SUMMARY.md")
    signoff.record(d / "SUMMARY.md", action="accept", by="dup-close-check", date=TODAY)
    (d / state.CLOSE_MARKER).write_text("duplicate\n", encoding="utf-8")
    assert state.state(d) == state.COMPLETE, state.state(d)
    return cfg


def run_cleanup(cfg: Config, repo: str, number: int) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        rc = cleanup.run(cfg, [str(number)], apply=True, repo=repo, today=TODAY)
    return rc, out.getvalue().strip()


def scenario(repo: str, workdir: Path, mark=lambda: 0) -> tuple[dict[str, bool], list[int]]:
    """The shared flow. ``mark()`` returns a position in the fake's request log (0 live)."""
    body = "Scratch issue for the pdca cleanup duplicate-close check (#671); safe to delete."
    target = int(gh("issue", "create", "-R", repo, "-t", "pdca #671 check: target",
                    "-b", body).rsplit("/", 1)[1])
    number = int(gh("issue", "create", "-R", repo, "-t", "pdca #671 check: duplicate",
                    "-b", body).rsplit("/", 1)[1])
    print(f"opened #{target} (target) and #{number} (duplicate) in {repo}")
    cfg = bundle_instance(workdir / "instance", repo, number, target)
    marks = [mark()]
    rc, out = run_cleanup(cfg, repo, number)
    marks.append(mark())
    print(f"cleanup.run rc={rc}\n  {out}")
    view = json.loads(gh("issue", "view", str(number), "-R", repo,
                         "--json", "state,stateReason,comments"))
    comments = [c["body"] for c in view["comments"]]
    print("gh issue view:", json.dumps({"state": view["state"],
                                        "stateReason": view["stateReason"],
                                        "comments": comments}))
    marks.append(mark())
    rc2, out2 = run_cleanup(cfg, repo, number)
    marks.append(mark())
    print(f"second cleanup.run rc={rc2}\n  {out2}")
    again = [c["body"] for c in json.loads(gh("issue", "view", str(number), "-R", repo,
                                              "--json", "comments"))["comments"]]
    gh("issue", "close", str(target), "-R", repo, "--reason", "not planned")
    print(f"closed the scratch target #{target}")
    return {
        "cleanup exited 0": rc == 0,
        f"#{number} is CLOSED": view["state"] == "CLOSED",
        f"#{number} stateReason is DUPLICATE": view["stateReason"] == "DUPLICATE",
        f"its only comment is 'Closed as a duplicate of #{target}.'":
            comments == [f"Closed as a duplicate of #{target}."],
        "second run exited 0, reported in sync, posted nothing":
            rc2 == 0 and "all in sync" in out2 and again == comments,
    }, marks


class FakeGitHub(ThreadingHTTPServer):
    """Just enough of GitHub's API for `gh auth status`, `gh issue create`, `gh issue view`
    and `gh issue close [--comment]` on one repo, o/r."""

    def __init__(self) -> None:
        super().__init__(("127.0.0.1", 0), _Handler)
        self.requests: list[dict] = []
        self.issues: dict[int, dict] = {}
        self.lock = threading.Lock()

    def node(self, n: int) -> dict:
        i = self.issues[n]
        comments = [{"id": f"IC_{n}_{k}", "body": b, "author": {"login": "fake-user"},
                     "authorAssociation": "OWNER", "createdAt": f"{TODAY}T00:00:00Z",
                     "includesCreatedEdit": False, "isMinimized": False, "minimizedReason": "",
                     "reactionGroups": [], "viewerDidAuthor": True,
                     "url": f"http://github.localhost/o/r/issues/{n}#issuecomment-{k}"}
                    for k, b in enumerate(i["comments"], 1)]
        return {"__typename": "Issue", "id": f"I_fake{n}", "number": n, "title": i["title"],
                "body": i["body"], "state": i["state"], "stateReason": i["stateReason"],
                "closedAt": None if i["state"] == "OPEN" else f"{TODAY}T00:00:00Z",
                "url": f"http://github.localhost/o/r/issues/{n}",
                "comments": {"nodes": comments, "totalCount": len(comments),
                             "pageInfo": {"hasNextPage": False, "endCursor": ""}}}

    def answer(self, query: str, var: dict) -> dict:
        by_id = {f"I_fake{n}": n for n in self.issues}
        inp = var.get("input") or {}
        if "createIssue(" in query:
            n = len(self.issues) + 1
            self.issues[n] = {"title": inp.get("title", ""), "body": inp.get("body", ""),
                              "state": "OPEN", "stateReason": None, "comments": []}
            return {"data": {"createIssue": {"issue": self.node(n)}}}
        if "closeIssue(" in query:
            self.issues[by_id[inp["issueId"]]].update(
                state="CLOSED", stateReason=inp.get("stateReason") or "COMPLETED")
            return {"data": {"closeIssue": {"issue": {"id": inp["issueId"]}}}}
        if "addComment(" in query:
            n = by_id[inp["subjectId"]]
            self.issues[n]["comments"].append(inp["body"])
            return {"data": {"addComment": {"commentEdge": {"node": {
                "url": f"http://github.localhost/o/r/issues/{n}"
                       f"#issuecomment-{len(self.issues[n]['comments'])}"}}}}}
        if "repository(" in query and "number" in var:
            n = int(var["number"])
            if n not in self.issues:
                return {"data": {"repository": {"hasIssuesEnabled": True, "issue": None}},
                        "errors": [{"type": "NOT_FOUND", "path": ["repository", "issue"],
                                    "message": f"Could not resolve to an issue with number {n}."}]}
            return {"data": {"repository": {"hasIssuesEnabled": True, "issue": self.node(n)}}}
        if "repository(" in query:
            return {"data": {"repository": {"id": "R_fake", "name": "r",
                                            "owner": {"login": "o"}, "hasIssuesEnabled": True,
                                            "viewerPermission": "ADMIN"}}}
        if "viewer" in query:
            return {"data": {"viewer": {"login": "fake-user"}}}
        return {"errors": [{"message": "fake GitHub: unhandled query"}]}


class _Handler(BaseHTTPRequestHandler):
    server: FakeGitHub

    def log_message(self, *_args) -> None:
        pass

    def _send(self, code: int, obj: dict, headers: tuple = ()) -> None:
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        for k, v in headers:
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_CONNECT(self) -> None:  # an HTTPS request: refused, so nothing leaves this host
        self.server.requests.append({"method": "CONNECT", "url": self.path})
        self.send_response(403)
        self.end_headers()

    def do_GET(self) -> None:
        self.server.requests.append({"method": "GET", "url": self.path})
        if urlsplit(self.path).path == "/":
            self._send(200, {}, (("X-Oauth-Scopes", "repo, read:org"),))
        else:
            self._send(404, {"message": "Not Found"})

    def do_POST(self) -> None:
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        self.server.requests.append({"method": "POST", "url": self.path, "body": body})
        if urlsplit(self.path).path != "/graphql":
            self._send(404, {"message": "Not Found"})
            return
        with self.server.lock:
            self._send(200, self.server.answer(body.get("query", ""), body.get("variables") or {}))


def _op(req: dict) -> str:
    q = req.get("body", {}).get("query", "")
    for name in ("createIssue", "closeIssue", "addComment", "issueOrPullRequest", "repository",
                 "viewer"):
        if f"{name}(" in q or f"{name}{{" in q or f"{name} " in q:
            return name
    return req["method"]


def fake(workdir: Path) -> int:
    srv = FakeGitHub()
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    proxy = f"http://127.0.0.1:{srv.server_address[1]}"
    # A login for github.localhost only, in a scratch gh config. No token variable: gh
    # reads GH_TOKEN for github.com too, and `gh auth status` would then check github.com.
    conf = workdir / "gh-config"
    conf.mkdir(parents=True, exist_ok=True)
    (conf / "hosts.yml").write_text("github.localhost:\n    oauth_token: fake-token\n"
                                    "    user: fake-user\n    git_protocol: https\n",
                                    encoding="utf-8")
    for k in ("GH_TOKEN", "GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN",
              "GH_REPO"):
        os.environ.pop(k, None)
    os.environ.update({"GH_HOST": "github.localhost", "GH_CONFIG_DIR": str(conf),
                       "HTTP_PROXY": proxy, "http_proxy": proxy,
                       "HTTPS_PROXY": proxy, "https_proxy": proxy, "NO_PROXY": "", "no_proxy": "",
                       "GH_NO_UPDATE_NOTIFIER": "1", "GH_PROMPT_DISABLED": "1",
                       "DO_NOT_TRACK": "1", "NO_COLOR": "1"})
    checks, marks = scenario("o/r", workdir, mark=lambda: len(srv.requests))
    first, second = srv.requests[marks[0]:marks[1]], srv.requests[marks[2]:marks[3]]
    print(f"\nrequests gh sent during the first cleanup.run ({len(first)}):")
    for r in first:
        var = r.get("body", {}).get("variables")
        print(f"  {r['method']} {r['url']}  {_op(r)}  {json.dumps(var) if var else ''}")
        if _op(r) in ("addComment", "closeIssue"):
            print(f"      query: {' '.join(r['body']['query'].split())}")
    writes = [r for r in first if r["method"] == "POST" and "mutation" in r["body"]["query"]]
    checks.update({
        "wire: cleanup's gh sent exactly addComment then closeIssue":
            [_op(r) for r in writes] == ["addComment", "closeIssue"],
        "wire: comment input is {subjectId: #2, body naming #1}": len(writes) == 2
            and writes[0]["body"]["variables"]["input"]
            == {"subjectId": "I_fake2", "body": "Closed as a duplicate of #1."},
        "wire: close input is exactly {issueId: #2, stateReason: DUPLICATE}": len(writes) == 2
            and writes[1]["body"]["variables"]["input"]
            == {"issueId": "I_fake2", "stateReason": "DUPLICATE"},
        "wire: the second cleanup.run sent no mutation":
            not any(r["method"] == "POST" and "mutation" in r["body"]["query"] for r in second),
        "wire: no HTTPS request tried to leave this host":
            not any(r["method"] == "CONNECT" for r in srv.requests),
    })
    return _verdict(checks)


def _verdict(checks: dict[str, bool]) -> int:
    print()
    for name, ok in checks.items():
        print(f"  {'PASS' if ok else 'FAIL'}  {name}")
    passed = all(checks.values())
    version = gh("--version").splitlines()[0]
    print(f"\n{'PASS' if passed else 'FAIL'}  (cleanup: {cleanup.__file__}; {version})")
    return 0 if passed else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--fake", action="store_true", help="offline, against a local fake GitHub")
    mode.add_argument("--live", metavar="OWNER/REPO", help="against a real (sandbox) repo")
    ap.add_argument("--workdir", type=Path, help="where to build the scratch instance "
                    "(default: a new temp dir)")
    a = ap.parse_args()
    if shutil.which("gh") is None:
        sys.exit("gh not found on PATH")
    workdir = a.workdir or Path(tempfile.mkdtemp(prefix="dup-close-check-"))
    workdir.mkdir(parents=True, exist_ok=True)
    if a.fake:
        return fake(workdir)
    checks, _marks = scenario(a.live, workdir)
    return _verdict(checks)


if __name__ == "__main__":
    sys.exit(main())
```
