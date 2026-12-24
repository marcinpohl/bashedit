#!/usr/bin/env bash
set -u

shopt -s nullglob

total=0
warnings=0
errors=0
declare -A counts=()

for f in data/*.log; do
  while IFS= read -r line || [[ -n "${line}" ]]; do
    trimmed=${line//[[:space:]]/}
    if [[ -z "${trimmed}" ]]; then
      continue
    fi

    total=$((total + 1))

    read -r _ts level code _rest <<< "${line}"

    case "${level}" in
      WARN) warnings=$((warnings + 1)) ;;
      ERROR) errors=$((errors + 1)) ;;
      *) ;;
    esac

    counts["${code}"]=$(( ${counts["${code}"]:-0} + 1 ))
  done < "${f}"
done

top_code=""
top_count=0

sorted_codes=$(printf '%s\n' "${!counts[@]}" | LC_ALL=C sort)
while IFS= read -r code; do
  count=${counts["${code}"]}
  if [[ "${count}" -gt "${top_count}" ]] || { [[ "${count}" -eq "${top_count}" ]] && [[ "${code}" < "${top_code}" ]]; }; then
    top_count=${count}
    top_code=${code}
  fi
done <<< "${sorted_codes}"

echo "total_lines=${total}"
echo "warnings=${warnings}"
echo "errors=${errors}"
echo "top_code=${top_code}"
echo "top_count=${top_count}"
