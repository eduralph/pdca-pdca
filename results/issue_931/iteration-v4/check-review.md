# Advisory review — SKIPPED (builder-declared external dependency confirmed, #341)

The builder declared an unmet external dependency in build-notes.md and the claim was CONFIRMED deterministically (the named [[doctor.checks]] row's detect cmd exited non-zero), so the Check beat was not spent adjudicating a patch already stated to be unverifiable. Gates are recorded N/A; no reviewer or adversary ran. The bundle is resumable.

- NEEDS-HUMAN — External dependency `windows-host` confirmed absent (detect cmd `grep -qs 'windows-' ../pdca-harness-0.59/.github/workflows/render-check.yml` exited 1). Install hint: the target supports Windows (scripts/install.ps1, os.name == 'nt' branches) but no gate or CI job runs there; validate a Windows-only change by hand on a Windows host, or add a windows-latest job to the target's render-check.yml. Provide it and answer iterate-do to resume the full Do+Check band, or discontinue at sign-off.
