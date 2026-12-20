#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER BASE_EVIDENCE DUMP_FIXTURES LATER_EVIDENCE' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3"); t=$(realpath "$4")
(cd "$s" && sha256sum -c "$d/base-inputs.sha256" >/dev/null)
(cd "$t" && sha256sum -c "$d/later-inputs.sha256" >/dev/null)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 -B "$d/index.py" "$s" >"$tmp/atlas.json"
cat "$s"/EXP1580/header-census.part??.xz | xz -dc >"$tmp/census.json"
xz -dc "$t/EXP1702/proof.json.xz" >"$tmp/active.json"
node "$d/read.cjs" "$r" "$s" "$f" "$tmp/atlas.json" "$tmp/census.json" "$tmp/active.json" |
  python3 -B "$d/join.py" "$t/EXP1640" |
  cmp - <(xz -dc "$d/proof.json.xz")
