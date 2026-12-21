#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); o=$(realpath "$3"); n=$(realpath "$4")
(cd "$s" && sha256sum -c "$d/inputs.sha256" >/dev/null)
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" > "$t/selection"
xz -dc "$s/EXP1913/native-proof.json.xz" > "$t/original"
xz -dc "$s/EXP1913/net-native-proof.json.xz" > "$t/net"
cat "$s/EXP1460/native-input.cjs" "$d/read.cjs" | node - "$r" "$s" "$o" "$n" "$t/selection" "$t/original" "$t/net"
