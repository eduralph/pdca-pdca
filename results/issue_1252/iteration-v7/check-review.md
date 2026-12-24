# Advisory review — SKIPPED (builder-declared external dependency confirmed, #341)

The builder declared an unmet external dependency in build-notes.md and the claim was CONFIRMED deterministically (the named [[doctor.checks]] row's detect cmd exited non-zero), so the Check beat was not spent adjudicating a patch already stated to be unverifiable. Gates are recorded N/A; no reviewer or adversary ran. The bundle is resumable.

- NEEDS-HUMAN — External dependency `tmp-free-inodes` confirmed absent (detect cmd `python3 -c "import os, sys; s = os.statvfs(os.environ.get('TMPDIR') or '/tmp'); sys.exit(0 < s.f_files and s.f_favail < 20000)"` exited 1). Install hint: make room in /tmp (`df -i /tmp` shows the free inodes; it is a tmpfs, so a reboot empties it). Provide it and answer iterate-do to resume the full Do+Check band, or discontinue at sign-off.
