#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PYEOF'
import glob
from collections import Counter

total = 0
warnings = 0
errors = 0
counts = Counter()

for path in sorted(glob.glob("data/*.log")):
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            fields = line.split()
            if len(fields) < 3:
                continue
            total += 1
            level = fields[1]
            code = fields[2]
            if level == "WARN":
                warnings += 1
            elif level == "ERROR":
                errors += 1
            counts[code] += 1

if counts:
    top_code, top_count = min(counts.items(), key=lambda item: (-item[1], item[0]))
else:
    top_code, top_count = "", 0

print(f"total_lines={total}")
print(f"warnings={warnings}")
print(f"errors={errors}")
print(f"top_code={top_code}")
print(f"top_count={top_count}")
PYEOF
