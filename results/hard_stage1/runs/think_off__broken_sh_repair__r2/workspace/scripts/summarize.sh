#!/usr/bin/env bash
set -u

shopt -s nullglob
files=(data/*.log)

total=0
warnings=0
errors=0

declare -A counts=()

for f in "${files[@]}"; do
  while IFS= read -r line || [ -n "$line" ]; do
    # ignore blank or whitespace-only lines
    if [[ "$line" =~ ^[[:space:]]*$ ]]; then
      continue
    fi
    total=$((total + 1))
    read -r _ts level code _rest <<< "$line"
    case "$level" in
      WARN) warnings=$((warnings + 1)) ;;
      ERROR) errors=$((errors + 1)) ;;
    esac
    counts["$code"]=$(( ${counts["$code"]:-0} + 1 ))
  done < "$f"
done

top_code=""
top_count=0
for code in "${!counts[@]}"; do
  c=${counts["$code"]}
  if [ "$c" -gt "$top_count" ] || { [ "$c" -eq "$top_count" ] && [[ "$code" < "$top_code" ]]; }; then
    top_count=$c
    top_code=$code
  fi
done

printf 'total_lines=%s\n' "$total"
printf 'warnings=%s\n' "$warnings"
printf 'errors=%s\n' "$errors"
printf 'top_code=%s\n' "$top_code"
printf 'top_count=%s\n' "$top_count"
