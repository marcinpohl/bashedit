#!/usr/bin/env bash
set -euo pipefail

shopt -s nullglob
files=(data/*.log)

total=0
warnings=0
errors=0
codes=()

for file in "${files[@]}"; do
    while IFS= read -r line || [[ -n "$line" ]]; do
        if [[ "$line" =~ ^[[:space:]]*$ ]]; then
            continue
        fi
        total=$((total + 1))
        read -r _ level code _ <<< "$line" || true
        case "$level" in
            WARN) warnings=$((warnings + 1)) ;;
            ERROR) errors=$((errors + 1)) ;;
        esac
        if [[ -n "${code:-}" ]]; then
            codes+=("$code")
        fi
    done < "$file"
done

printf 'total_lines=%d\n' "$total"
printf 'warnings=%d\n' "$warnings"
printf 'errors=%d\n' "$errors"

if (( ${#codes[@]} > 0 )); then
    top_line=$(printf '%s\n' "${codes[@]}" | sort | uniq -c | sort -k1,1nr -k2,2 | head -n 1)
    top_count=$(awk '{print $1}' <<< "$top_line")
    top_code=$(awk '{print $2}' <<< "$top_line")
else
    top_count=0
    top_code=""
fi

printf 'top_code=%s\n' "$top_code"
printf 'top_count=%s\n' "$top_count"
