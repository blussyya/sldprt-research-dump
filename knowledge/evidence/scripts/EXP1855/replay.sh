#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); p=$(realpath "$1")
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
(cd "$d" && sha256sum -c SHA256SUMS >/dev/null)
xz -dc "$d/prior.ndjson.xz" > "$t/prior.ndjson"
printf '%s\n' fd1fae90bc69c21f52c361a362abe1c7dda9734e70c3e84881fe667baeae4a80 > "$t/prior.ndjson.sha256"
xz -dc "$d/1780-delta.json.xz" > "$t/1780.json"
xz -dc "$d/1782-delta.json.xz" > "$t/1782.json"
python3 -B "$d/apply.py" "$p" "$t/prior.ndjson" "$t/1780.json" "$t/1782.json" "$t/residual.ndjson" > "$t/summary"
xz -dc "$d/residual.ndjson.xz" | cmp - "$t/residual.ndjson"
cmp "$t/summary" "$d/summary.json"
cat "$t/summary"
