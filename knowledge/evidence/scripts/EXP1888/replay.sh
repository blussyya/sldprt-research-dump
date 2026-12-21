#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); p=$(realpath "$1"); t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
(cd "$d" && sha256sum -c SHA256SUMS >/dev/null)
python3 -B "$d/apply.py" "$p" "$t/residual" > "$t/summary"
cmp "$t/summary" "$d/summary.json"
xz -dc "$d/residual.ndjson.xz" | cmp - "$t/residual"
cat "$t/summary"
