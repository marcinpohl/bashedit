#!/usr/bin/env bash
set -euo pipefail
total=0
while IFS= read -r -d '' f; do
  size=$(wc -c < "$f")
  total=$((total + size))
done < <(find data -type f -print0)
echo "TOTAL_BYTES=$total"
