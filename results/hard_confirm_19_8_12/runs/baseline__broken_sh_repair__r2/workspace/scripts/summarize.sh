#!/usr/bin/env bash
set -u

total=0
warnings=0
errors=0
declare -A code_counts=()

shopt -s nullglob
for f in data/*.log; do
  while IFS= read -r line || [ -n "$line" ]; do
    if [[ "$line" =~ ^[[:space:]]*$ ]]; then
      continue
    fi
    total=$((total + 1))
    read -r _ts level code _msg <<< "$line"
    if [ "$level" = "WARN" ]; then
      warnings=$((warnings + 1))
    fi
    if [ "$level" = "ERROR" ]; then
      errors=$((errors + 1))
    fi
    code_counts["$code"]=$(( ${code_counts["$code"]:-0} + 1 ))
  done < "$f"
done
shopt -u nullglob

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
