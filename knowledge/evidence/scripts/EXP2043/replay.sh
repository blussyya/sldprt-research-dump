#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
w=$(realpath "$1"); s="$w/research/knowledge/evidence/scripts"; mode=$2
case "$mode" in original|net);; *) exit 2;; esac
bash "$d/read.sh" "$w" "$mode" |
  python -B "$d/check.py" "$s" "$mode" | cmp - <(xz -dc "$d/$mode.json.xz")
