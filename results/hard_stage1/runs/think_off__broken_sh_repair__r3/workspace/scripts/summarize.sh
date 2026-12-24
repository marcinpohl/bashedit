#!/usr/bin/env bash
set -u

shopt -s nullglob

total=0
warnings=0
errors=0

declare -A code_counts

for f in data/*.log; do
  while IFS= read -r line || [ -n "$line" ]; do
    # Split into at most 4 fields; message may contain spaces.
    read -r ts level code _ <<< "$line"
    # Skip blank/whitespace-only lines.
    if [ -z "${ts:-}" ]; then
      continue
    fi
    total=$((total + 1))
    case "$level" in
      WARN) warnings=$((warnings + 1)) ;;
      ERROR) errors=$((errors + 1)) ;;
    esac
    code_counts["$code"]=$(( ${code_counts["$code"]:-0} + 1 ))
  done < "$f"
done

top_code=""
top_count=0
for code in "${!code_counts[@]}"; do
  count=${code_counts["$code"]}
  if [ "$count" -gt "$top_count" ] || { [ "$count" -eq "$top_count" ] && [[ "$code" < "$top_code" ]]; }; then
    top_count=$count
    top_code=$code
  fi
done

echo "total_lines=$total"
echo "warnings=$warnings"
echo "errors=$errors"
echo "top_code=$top_code"
echo "top_count=$top_count"
