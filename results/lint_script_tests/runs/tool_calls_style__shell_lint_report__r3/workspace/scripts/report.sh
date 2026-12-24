#!/usr/bin/env bash
set -euo pipefail
shopt -s nullglob

total_lines=0
warnings=0
errors=0
declare -A code_counts=()

for file in data/*.log; do
    while IFS= read -r line || [[ -n "$line" ]]; do
        if [[ ! "$line" =~ [^[:space:]] ]]; then
            continue
        fi

        total_lines=$((total_lines + 1))

        read -r _ level code _ <<< "$line"

        case "$level" in
            WARN) warnings=$((warnings + 1)) ;;
            ERROR) errors=$((errors + 1)) ;;
        esac

        code_counts["$code"]=$(( ${code_counts["$code"]:-0} + 1 ))
    done < "$file"
done

top_code=""
top_count=0

for code in "${!code_counts[@]}"; do
    count=${code_counts["$code"]}
    if (( count > top_count )); then
        top_code=$code
        top_count=$count
    elif (( count == top_count )) && [[ "$code" < "$top_code" ]]; then
        top_code=$code
        top_count=$count
    fi
done

printf 'total_lines=%d\n' "$total_lines"
printf 'warnings=%d\n' "$warnings"
printf 'errors=%d\n' "$errors"
printf 'top_code=%s\n' "$top_code"
printf 'top_count=%d\n' "$top_count"
