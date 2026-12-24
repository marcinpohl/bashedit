#!/usr/bin/env bash
set -u

total=0
warnings=0
errors=0
declare -A code_counts=()

for f in data/*.log; do
  [ -e "$f" ] || continue
  while IFS= read -r line || [ -n "$line" ]; do
    # Strip leading/trailing whitespace to test for blank lines
    trimmed=${line//[[:space:]]/}
    [ -z "$trimmed" ] && continue
    total=$((total + 1))
    read -r _ts level code _ <<< "$line"
    if [ "$level" = "WARN" ]; then
      warnings=$((warnings + 1))
    fi
    if [ "$level" = "ERROR" ]; then
      errors=$((errors + 1))
    fi
    code_counts["$code"]=$(( ${code_counts["$code"]:-0} + 1 ))
  done < "$f"
done

top_code=""
top_count=0
for code in "${!code_counts[@]}"; do
  count=${code_counts["$code"]}
  if [ "$count" -gt "$top_count" ] || { [ "$count" -eq "$top_count" ] && { [ -z "$top_code" ] || [[ "$code" < "$top_code" ]]; }; }; then
    top_count=$count
    top_code=$code
  fi
done

echo "total_lines=$total"
echo "warnings=$warnings"
echo "errors=$errors"
echo "top_code=$top_code"
echo "top_count=$top_count"
