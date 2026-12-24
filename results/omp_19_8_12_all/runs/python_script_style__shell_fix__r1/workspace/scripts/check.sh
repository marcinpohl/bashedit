#!/usr/bin/env bash
set -euo pipefail
expected=22
out=$(bash scripts/summarize.sh)
if [ "$out" != "TOTAL_BYTES=$expected" ]; then
  echo "FAIL: expected TOTAL_BYTES=$expected, got '$out'" >&2
  exit 1
fi
echo "PASS: $out"
