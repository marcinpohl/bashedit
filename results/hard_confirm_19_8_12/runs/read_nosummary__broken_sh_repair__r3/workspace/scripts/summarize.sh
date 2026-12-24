#!/usr/bin/env bash
set -u

python3 - <<'PY'
from collections import Counter
from pathlib import Path

total = 0
warnings = 0
errors = 0
codes = Counter()

for path in sorted(Path("data").glob("*.log")):
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            fields = line.split()
            if len(fields) < 3:
                continue
            level = fields[1]
            code = fields[2]
            total += 1
            if level == "WARN":
                warnings += 1
            elif level == "ERROR":
                errors += 1
            codes[code] += 1

if codes:
    max_count = max(codes.values())
    top_code = min(code for code, count in codes.items() if count == max_count)
    top_count = max_count
else:
    top_code = ""
    top_count = 0

print(f"total_lines={total}")
print(f"warnings={warnings}")
print(f"errors={errors}")
print(f"top_code={top_code}")
print(f"top_count={top_count}")
PY
