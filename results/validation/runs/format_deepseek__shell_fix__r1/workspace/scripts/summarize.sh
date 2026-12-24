#!/usr/bin/env bash
set -euo pipefail
total=0
for f in data/*.log; do
  size=$(wc -c < "$f")
  total=$((total + size))
done
echo "TOTAL_BYTES=$total"
