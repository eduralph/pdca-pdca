"""Build the #935 credential deny for THIS host in memory (nothing written) and print counts.

Run from <worktree>/template with PYTHONPATH=src. Prints counts, timing and a digest only —
no path or rule is printed, so nothing about the host's files leaves this process.
"""
import hashlib
import json
import time

from pdca_harness import leaves

best = None
for _ in range(5):
    start = time.perf_counter()
    policy = leaves._deny_credentials({})
    took = time.perf_counter() - start
    best = took if best is None else min(best, took)
text = json.dumps(policy, indent=2)
deny = policy["permissions"]["deny"]
print("denyRead:", len(policy["sandbox"]["filesystem"]["denyRead"]),
      "envVars:", len(policy["sandbox"]["credentials"]["envVars"]),
      "rules:", len(deny),
      "rules with ?:", sum("?" in r for r in deny),
      "bytes:", len(text.encode("utf-8")),
      "best of 5 ms: %.1f" % (best * 1000),
      "sha256:", hashlib.sha256(json.dumps(policy, sort_keys=True).encode()).hexdigest()[:16])
