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
    total=$(( total + 1 ))
    read -r _ts level code _rest <<< "${line}"
    if [[ "${level}" == "WARN" ]]; then
      warnings=$(( warnings + 1 ))
    fi
    if [[ "${level}" == "ERROR" ]]; then
      errors=$(( errors + 1 ))
    fi
    if [[ -n "${code:-}" ]]; then
      code_counts["${code}"]=$(( ${code_counts["${code}"]:-0} + 1 ))
    fi
  done < "${f}"
done

for c in "${!code_counts[@]}"; do
  count=${code_counts["${c}"]}
  if (( count > top_count )) || { (( count == top_count )) && [[ "${c}" < "${top_code}" ]]; }; then
    top_count=${count}
    top_code=${c}
  fi
done

echo "total_lines=${total}"
echo "warnings=${warnings}"
echo "errors=${errors}"
echo "top_code=${top_code}"
echo "top_count=${top_count}"
