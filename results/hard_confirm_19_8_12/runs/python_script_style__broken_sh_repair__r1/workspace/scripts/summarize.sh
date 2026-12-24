#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
from collections import Counter
from pathlib import Path

total = 0
warnings = 0
errors = 0
counts = Counter()

for path in sorted(Path("data").glob("*.log")):
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            fields = line.split()
            total += 1
            level = fields[1]
            code = fields[2]
            if level == "WARN":
                warnings += 1
            elif level == "ERROR":
                errors += 1
            counts[code] += 1

if counts:
    top_count = max(counts.values())
    top_code = min(code for code, count in counts.items() if count == top_count)
else:
    top_code = ""
    top_count = 0

print(f"total_lines={total}")
print(f"warnings={warnings}")
print(f"errors={errors}")
print(f"top_code={top_code}")
print(f"top_count={top_count}")
PY
