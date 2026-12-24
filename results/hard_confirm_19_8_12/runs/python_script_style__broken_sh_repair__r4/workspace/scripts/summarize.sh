#!/usr/bin/env bash
set -euo pipefail

declare -A counts=()
total=0
warnings=0
errors=0

while IFS= read -r -d '' f; do
  while IFS= read -r line || [ -n "$line" ]; do
    if [[ "$line" =~ ^[[:space:]]*$ ]]; then
      continue
    fi
    read -r _ts level code _msg <<< "$line"
    total=$((total + 1))
    if [ "$level" = "WARN" ]; then
      warnings=$((warnings + 1))
    elif [ "$level" = "ERROR" ]; then
      errors=$((errors + 1))
    fi
    counts["$code"]=$(( ${counts["$code"]:-0} + 1 ))
  done < "$f"
done < <(find data -maxdepth 1 -type f -name '*.log' -print0 | sort -z)

top_code=""
top_count=0
while IFS= read -r code; do
  count=${counts["$code"]}
  if [ "$count" -gt "$top_count" ]; then
    top_count=$count
    top_code=$code
  fi
done < <(printf '%s\n' "${!counts[@]}" | sort)

printf 'total_lines=%s\n' "$total"
printf 'warnings=%s\n' "$warnings"
printf 'errors=%s\n' "$errors"
printf 'top_code=%s\n' "$top_code"
printf 'top_count=%s\n' "$top_count"
