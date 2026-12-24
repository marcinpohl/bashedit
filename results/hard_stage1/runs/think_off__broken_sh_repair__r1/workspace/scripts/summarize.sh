#!/usr/bin/env bash
set -u

total=0
warnings=0
errors=0
top_code=""
top_count=0

declare -A counts=()
shopt -s nullglob

for f in data/*.log; do
  while IFS= read -r line || [ -n "$line" ]; do
    # Ignore lines that are empty or consist only of whitespace.
    if [[ "$line" =~ ^[[:space:]]*$ ]]; then
      continue
    fi
    # Split off the first three whitespace-separated fields:
    # timestamp, level, code. The remainder is the message.
    read -r _ts level code _rest <<< "$line"

    total=$((total + 1))
    if [ "$level" = "WARN" ]; then
      warnings=$((warnings + 1))
    fi
    if [ "$level" = "ERROR" ]; then
      errors=$((errors + 1))
    fi
    counts["$code"]=$(( ${counts["$code"]:-0} + 1 ))
  done < "$f"
done

# Pick the most frequent code; break ties by lexicographically smallest code.
for code in $(printf '%s\n' "${!counts[@]}" | LC_ALL=C sort); do
  count=${counts["$code"]}
  if [ "$count" -gt "$top_count" ]; then
    top_count=$count
    top_code=$code
  fi
done

echo "total_lines=$total"
echo "warnings=$warnings"
echo "errors=$errors"
echo "top_code=$top_code"
echo "top_count=$top_count"
