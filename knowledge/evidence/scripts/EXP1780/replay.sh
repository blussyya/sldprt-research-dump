#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -lt 10 ] || [ "$#" -gt 11 ]; then
    echo 'usage: replay.sh READER BASE_EVIDENCE LATER_EVIDENCE DUMP_FIXTURES RANGE_DIR EXP1719_DELTA EXP1725_DELTA EXP1742_DELTA EXP1759_DELTA EXP1762_DELTA [--ranges]' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
bash "$d/replay-raw.sh" "${@:1:10}" > "$t/raw.json"
python3 -B "$d/report.py" "$3" "$t/raw.json" "$t/delta.json" | cmp - <(xz -dc "$d/proof.json.xz")
sha256sum "$t/delta.json" | cut -d' ' -f1 | cmp - "$d/delta.sha256"
if [ "${11:-}" = --ranges ]; then cat "$t/delta.json"; fi
