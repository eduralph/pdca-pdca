# Advisory code review — issue 1006 (operator allowRead checked against the harness's Read denies)

Lenses: correctness bugs the patch introduces, and reuse, simplification or efficiency. Every citation is to `$PDCA_TARGET` with the patch applied.

**Verdict: clean on both lenses.** I found nothing that needs a human or another build round. The notes below are advisory only. None is tagged NEEDS-HUMAN.

## Correctness — checked, no defect found

- `template/src/pdca_harness/leaf_confine.py:843-863`: `_read_rule_paths` handles every shape the harness writes correctly.
  - `Read(//abs/**)` maps to `/abs` and `Read(//abs)` maps to `/abs` (`_read_rule`, `:315`).
  - `Read(//cfg/projects/*/*.jsonl)` maps to `/cfg/projects` (`:607`, `:268`).
  - `Read(//proc/**)` maps to `/proc` (`:233`).
  - Components holding `?` (from `_rule_path` or `_rule_name`) are kept, and `_meets`/`_reaches` treat `?` as a wildcard (`:365-376`, `:733-737`).
  - A rule like `Read(//*)` collapses to `/`, which fails closed. The `or "/"` at `:862` covers it.
  - `Edit(...)` and `Bash(...)` rules are skipped (`:853`).
- `leaf_confine.py:874-876`: the extra paths are only used in the comparison, so nothing extra is written to `denyRead`. Line `:877` still merges only `filesystem["denyRead"] + paths`. The seed's deny policy is unchanged and only the allow decision gets stricter, as the Scope asks.
- `leaf_confine.py:1303-1305`: at both Check spawn sites, `permissions.deny` holds only `_deny_credentials` output when the carry runs. So the operator's own `Read(...)` rules (appended at `:884`, after the comparison) are correctly not compared, as the brief keeps out of scope.
- The builder's extra denies are added after the carry (`leaves.py:4422-4427`), which matches the stated scope.
- The tests can fail. `gate-logs/C4-verify.log` shows 14 subtest failures on the unpatched tree, each an allow being carried, for example `'~/p/self' was carried`, and green with the patch. This also shows that the `_deny_credentials` wrapper in cell (b) (`template/tests/test_operator_allow_read_carry.py:144-155`) takes effect. If it did not, the (b) cells could not go green after the fix, because nothing would deny `/srv/harness-only`.

## Advisory notes (no action required)

- `template/src/pdca_harness/leaf_confine.py:856-858`: no test covers the fail-closed branch for a Read rule that is not absolute (anything other than `//`, which becomes `/` and drops every allow). No harness code path writes such a rule before the carry today (see `:1303-1305` above), so this is defensive code, and it fails closed as the rubric's "a guard fails closed" asks. A one-line unit cell calling `_read_rule_paths(["Read(~/x)", "Edit(//y)"]) == ["/"]` would pin it, but that is optional (P3 at most).
- `template/tests/test_operator_allow_read_carry.py:177-183`: cell (d) works out where each wildcard rule's path stops with its own `"*" in part` cut instead of calling `_read_rule_paths`. This looks deliberate, so the guard does not depend on the code it checks, and I don't count it as a reuse defect. It only recognises `*`, but the harness writes no other glob character in Read rules (`_rule_path` and `_rule_name` turn them into `?`, `:293-309`), so it is adequate.
- Efficiency, `leaf_confine.py:874-876` / `:815-816`: the comparison list now also holds one path per config-dir entry and per `projects` folder. On a host with many session folders, that is a few hundred extra `_meets` calls per operator allow. This runs once per leaf spawn and is negligible. Many of those paths already lie under a `denyRead` entry and could be pruned, but that adds code and saves nothing measurable. I don't recommend it.
- `docs/05-check.md:1101-1109`: the sentence now matches the code. No rendered or template copy of this text exists (only `docs/05-check.md` holds it), so the rule that template and rendered output stay in step is not affected.

<!-- pdca:leaf-complete -->
