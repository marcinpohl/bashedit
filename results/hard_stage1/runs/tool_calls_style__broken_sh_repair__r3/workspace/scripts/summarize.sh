#!/usr/bin/env bash
set -u

shopt -s nullglob

total=0
warnings=0
errors=0
top_code=""
top_count=0
declare -A counts=()

for f in data/*.log; do
  while IFS= read -r line || [ -n "$line" ]; do
    if [[ "$line" =~ ^[[:space:]]*$ ]]; then
      continue
    fi
    total=$((total + 1))
    read -r _ts level code _ <<< "$line"
    if [ "$level" = "WARN" ]; then
      warnings=$((warnings + 1))
    fi
    if [ "$level" = "ERROR" ]; then
      errors=$((errors + 1))
    fi
    counts["$code"]=$(( ${counts["$code"]:-0} + 1 ))
  done < "$f"
done

for code in $(printf '%s\n' "${!counts[@]}" | LC_ALL=C sort); do
  count=${counts["$code"]}
  if [ "$count" -gt "$top_count" ]; then
    top_count=$count
    top_code=$code
  fi
done

printf 'total_lines=%s\n' "$total"
printf 'warnings=%s\n' "$warnings"
printf 'errors=%s\n' "$errors"
printf 'top_code=%s\n' "$top_code"
printf 'top_count=%s\n' "$top_count"
