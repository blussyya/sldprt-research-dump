#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
cat "$s/EXP1529"/proof.part*.xz >"$tmp/prior.xz"
xz -dc "$tmp/prior.xz" >"$tmp/prior.json"
export BASE=$tmp/prior.json
for bits in 160 192; do
    cat "$here"/proof-"$bits".part*.xz >"$tmp/proof-$bits.xz"
    { cat "$s/EXP1460/native-input.cjs"
      if [ "$bits" = 192 ]; then sed 's/1n<<914n/1n<<882n/' "$here/census.cjs"
      else cat "$here/census.cjs"; fi
    } | node - "$@" "$tmp/membership.json" >"$tmp/actual-$bits.json"
    xz -dc "$tmp/proof-$bits.xz" | cmp - "$tmp/actual-$bits.json"
    test "$(sha256sum "$tmp/actual-$bits.json" | cut -d ' ' -f1)" = "$(cat "$here/proof-$bits.sha256")"
done
python3 -B "$here/audit.py" "$tmp/prior.xz" "$tmp/proof-160.xz" "$tmp/proof-192.xz" | cmp - "$here/summary.json"
