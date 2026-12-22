#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$d/scope.py" "$s" > "$t/scope"
for item in original net; do
    f="$w/research"; if [[ "$item" == net ]]; then f="$w/net-source/parts"; fi
    node "$s/EXP1619/read_features_selector.cjs" "$w/reader-7fc7a2e" "$f" "$t/scope" "$item" |
        python3 -B "$s/EXP1619/check_features_selector.py" "$t/scope" > "$t/$item"
    node "$d/read.cjs" "$w/reader-7fc7a2e" "$s" "$f" "$t/scope" "$item" >> "$t/read"
done
python3 -B "$d/check.py" "$s" "$t/scope" "$t/original" "$t/net" < "$t/read"
