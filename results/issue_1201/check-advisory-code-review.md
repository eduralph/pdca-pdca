# Advisory code review: #1201, proposal 0010 (round 6)

Scope: `patch.diff`. It adds one docs-only draft and one index row. Every citation was checked on `$PDCA_TARGET`. This round's change is the one-line qualification of the `cli_name` exemption at `docs/design/proposals/draft/0010-installable-package-instance.md:292-297`.

**Verdict: clean on both lenses at P0/P1.** No finding needs an `[impl]` rebuild. Under the brief's severity rule (`brief.md:101-120`), the two notes below are P2/P3 advisories and do not trigger a rebuild.

Checked and correct:
- `template/pyproject.toml.jinja:16-17`: the `[project.scripts]` `{{ cli_name }}` entry.
- `template/Makefile:16` and `:53-61`: `make install` and the `.venv/.installed` bootstrap.
- `template/pdca.toml.jinja:1228`: the T4 row `{{ cli_name }} contribcheck`.
- `template/src/pdca_harness/gates.py:243`: the gate rows run with `cwd=cfg.root`.
- `template/.gitignore.jinja:5`: `.venv/` is ignored.
- 0009 "Package identity" (`docs/design/proposals/draft/0009-installable-package.md:69-74`): one console script, `pdca`.

The new clause matches the "Where it stops" PATH bullet (`:298-304`) and the Deferred `cli_name` bullet (`:600-605`). It adds no new guarantee, section or open question. The index row (`docs/design/proposals/README.md`, directly after 0009) is unchanged and correct. I could not compare this round's diff with `iteration-v5/patch.diff` because it is not among my inputs, so whether the rest of the draft stayed unchanged is left to the reviewer leaf.

## Findings

- P2 (deferred to implementation): the exemption at `docs/design/proposals/draft/0010-installable-package-instance.md:294-295` checks how `pdca` resolves on *migration's* `PATH`, at one moment. A gate row runs later with the driver's inherited `os.environ` (`template/src/pdca_harness/gates.py:1048`, `_merged_env` at `:1313-1317`). That environment can differ: an activated `.venv`, or the bootstrap PATH link that points `<cli>` at `.venv/bin` (`template/scripts/bootstrap-tools.sh:94-138`). The `.venv` link survives the move, because `.venv/` is gitignored and is no entry of `template/`. So `pdca` can resolve to the installed package when migration checks it and still pick up the dead rendered launcher when T4 runs. The "Where it stops" bullet (`:302`, "through `PATH`") already puts this outside the guarantee, so this is not a contradiction. A later implementation could close it by naming the stale `.venv/bin/<cli_name>` launcher and PATH link in the refusal or in `doctor`. That belongs with the Deferred `cli_name` bullet (`:600-605`). No rebuild this round.
- P3 (deferred to implementation): the Graduation criteria at `docs/design/proposals/draft/0010-installable-package-instance.md:418-419` have migration refuse only for "a `cli_name` other than `pdca`". The new qualification adds a second refusal case: `cli_name = pdca` that resolves to the rendered `.venv` launcher, not the installed package. No graduation fixture exercises it. Add that case when the implementation slice writes the migration tests. The round-5 sign-off said "Change nothing else", so this is not a rebuild item.

No other correctness, reuse or simplification findings in this diff.

<!-- pdca:leaf-complete -->
