#!/usr/bin/env bash
set -u

total=0
warnings=0
errors=0
top_code=""
top_count=0

declare -A code_counts=()

shopt -s nullglob

# Read each log file as a whole so it works without needing a file descriptor per file,
# and iterate over the filenames safely with spaces.
for f in data/*.log; do
  [ -f "$f" ] || continue
  while IFS= read -r line || [ -n "$line" ]; do
    # Skip only blank/whitespace-only lines.
    if [[ "$line" =~ ^[[:space:]]*$ ]]; then
      continue
    fi
    total=$((total + 1))

    # Use an explicit IFS to extract fields; message may contain spaces.
    IFS=$' \t' read -r _ts level code _message <<< "$line"

    case "$level" in
      WARN) warnings=$((warnings + 1)) ;;
      ERROR) errors=$((errors + 1)) ;;
    esac

    count="${code_counts[$code]:-0}"
    count=$((count + 1))
    code_counts[$code]=$count
  done < "$f"
done

# Choose the most frequent code; break ties by lexicographically smallest code.
for code in "${!code_counts[@]}"; do
  count="${code_counts[$code]}"
  if [ "$count" -gt "$top_count" ] || { [ "$count" -eq "$top_count" ] && { [ -z "$top_code" ] || [[ "$code" < "$top_code" ]]; }; }; then
    top_count=$count
    top_code=$code
  fi
done

echo "total_lines=$total"
echo "warnings=$warnings"
echo "errors=$errors"
echo "top_code=$top_code"
echo "top_count=$top_count"
