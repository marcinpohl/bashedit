#!/usr/bin/env bash
set -u

shopt -s nullglob

total=0
warnings=0
errors=0
top_code=""
top_count=0

declare -A code_counts=()

for f in data/*.log; do
  while IFS= read -r line || [ -n "$line" ]; do
    # Ignore blank or whitespace-only lines
    trimmed="${line//[[:space:]]/}"
    if [ -z "$trimmed" ]; then
      continue
    fi
    total=$((total + 1))
    read -r _ts level code _rest <<< "$line"
    if [ "$level" = "WARN" ]; then
      warnings=$((warnings + 1))
    fi
    if [ "$level" = "ERROR" ]; then
      errors=$((errors + 1))
    fi
    code_counts["$code"]=$(( ${code_counts["$code"]:-0} + 1 ))
  done < "$f"
done

if [ "${#code_counts[@]}" -gt 0 ]; then
  while IFS= read -r code; do
    count=${code_counts["$code"]}
    if [ "$count" -gt "$top_count" ]; then
      top_count=$count
      top_code=$code
    fi
  done < <(printf '%s\n' "${!code_counts[@]}" | LC_ALL=C sort)
fi

echo "total_lines=$total"
echo "warnings=$warnings"
echo "errors=$errors"
echo "top_code=$top_code"
echo "top_count=$top_count"
