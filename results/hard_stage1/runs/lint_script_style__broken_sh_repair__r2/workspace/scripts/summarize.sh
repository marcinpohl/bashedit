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
  while IFS= read -r line || [[ -n "${line}" ]]; do
    if [[ "${line}" =~ ^[[:space:]]*$ ]]; then
      continue
    fi
    total=$((total + 1))
    read -r _timestamp level code _ <<<"${line}"
    case "${level}" in
      WARN) warnings=$((warnings + 1)) ;;
      ERROR) errors=$((errors + 1)) ;;
      *) ;;
    esac
    code_counts["${code}"]=$(( ${code_counts["${code}"]:-0} + 1 ))
  done <"${f}"
done

if [[ ${#code_counts[@]} -gt 0 ]]; then
  sorted_codes_list=$(printf '%s\n' "${!code_counts[@]}" | LC_ALL=C sort) || exit 1
  mapfile -t sorted_codes <<<"${sorted_codes_list}"
  for code in "${sorted_codes[@]}"; do
    count=${code_counts["${code}"]}
    if (( count > top_count )); then
      top_count=${count}
      top_code=${code}
    fi
  done
fi

printf 'total_lines=%d\n' "${total}"
printf 'warnings=%d\n' "${warnings}"
printf 'errors=%d\n' "${errors}"
printf 'top_code=%s\n' "${top_code}"
printf 'top_count=%d\n' "${top_count}"
