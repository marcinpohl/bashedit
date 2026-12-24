#!/usr/bin/env bash
set -euo pipefail
total=0
for f in data/*; do
  [[ -f "${f}" ]] || continue
  size=$(wc -c < "${f}")
  total=$((total + size))
done
echo "TOTAL_BYTES=${total}"
