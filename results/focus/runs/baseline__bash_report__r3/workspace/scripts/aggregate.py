#!/usr/bin/env python3
"""Aggregate the synthetic event log and print a JSON summary."""

import json
from collections import Counter
from pathlib import Path

lines = Path("data/events.log").read_text(encoding="utf-8").splitlines()
errors = 0
warns = 0
codes = Counter()
for line in lines:
    parts = line.split()
    if "ERROR" in parts:
        errors += 1
        for part in parts:
            if part.startswith("E") and part[1:].isdigit():
                codes[part] += 1
    elif "WARN" in parts:
        warns += 1

result = {
    "errors": errors,
    "top_code": codes.most_common(1)[0][0] if codes else None,
    "warns": warns,
}
print(json.dumps(result))
