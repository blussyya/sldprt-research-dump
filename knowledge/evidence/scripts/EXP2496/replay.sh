#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s="$w/research/knowledge/evidence/scripts"
test "$(git -C "$w/reader-7fc7a2e" rev-parse HEAD)" = 7fc7a2ef7e6567f1b3360a39a019e6d87377764b
(cd "$s" && sha256sum --quiet -c "$d/inputs.sha256")
bash "$s/EXP2464/replay.sh" "$w" | cmp - <(xz -dc "$s/EXP2464/proof.json.xz")
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$d/build.py" "$s" "$d" > "$t/read.cjs"
xz -dc "$s/EXP1670/scope.json.xz" > "$t/scope"
xz -dc "$s/EXP1688/proof.json.xz" > "$t/prior"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope" "$t/prior" | python3 -B "$d/report.py" "$s"
