#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
import glob
from collections import Counter

total = warnings = errors = 0
codes = Counter()

for path in sorted(glob.glob("data/*.log")):
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            parts = line.split()
            if len(parts) < 3:
                continue
            total += 1
            level = parts[1]
            code = parts[2]
            if level == "WARN":
                warnings += 1
            elif level == "ERROR":
                errors += 1
            codes[code] += 1

if codes:
    top_code, top_count = min(codes.items(), key=lambda kv: (-kv[1], kv[0]))
else:
    top_code, top_count = "", 0

print(f"total_lines={total}")
print(f"warnings={warnings}")
print(f"errors={errors}")
print(f"top_code={top_code}")
print(f"top_count={top_count}")
PY
