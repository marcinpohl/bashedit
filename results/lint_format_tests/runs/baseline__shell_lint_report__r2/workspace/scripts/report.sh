#!/usr/bin/env bash
set -euo pipefail

shopt -s nullglob

declare -A counts=()
total=0
warnings=0
errors=0

for file in data/*.log; do
  while IFS= read -r line || [[ -n "$line" ]]; do
    if [[ ! "$line" =~ [^[:space:]] ]]; then
      continue
    fi
    read -r _ level code _ <<< "$line"
    total=$((total + 1))
    case "$level" in
      WARN) warnings=$((warnings + 1)) ;;
      ERROR) errors=$((errors + 1)) ;;
    esac
    counts["$code"]=$(( ${counts["$code"]:-0} + 1 ))
  done < "$file"
done

top_code=""
top_count=0
for code in "${!counts[@]}"; do
  count=${counts[$code]}
  if (( count > top_count )) || { (( count == top_count )) && [[ -n "$top_code" && "$code" < "$top_code" ]]; }; then
    top_code=$code
    top_count=$count
  fi
done

printf 'total_lines=%d\n' "$total"
printf 'warnings=%d\n' "$warnings"
printf 'errors=%d\n' "$errors"
printf 'top_code=%s\n' "$top_code"
printf 'top_count=%d\n' "$top_count"
