#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
xz -dc "$4" >"$t/scope.json"
xz -dc "$2/EXP1688/proof.json.xz" >"$t/frames.json"
node "$d/read.cjs" "$1" "$2" "$3" "$t/scope.json" "$t/frames.json"
