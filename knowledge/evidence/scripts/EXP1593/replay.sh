#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$1;s=$2;o=$3;n=$4;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
python3 -B "$here/config_drafting_gap_census.py" "$s/EXP1586" >"$tmp/scope.json"
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$tmp/originals.json"
import json,lzma,sys
print(json.dumps(sorted(json.load(lzma.open(sys.argv[1]))),separators=(',',':')))
PY
for g in original net; do
    dir=$o; scope="$tmp/scope.json"
    if [ "$g" = net ]; then dir=$n; scope="$here/config-drafting-net-scope.json"; fi
    node "$here/read_config_drafting.cjs" "$r" "$dir" "$scope" |
        python3 -B "$here/check_config_drafting_standard.py" "$s" "$g" "$scope" >"$tmp/config-drafting-standard-$g.json"
    if [ "$g" = net ]; then
        cat "$here"/net.part??.xz | xz -dc >"$tmp/reference.json"
    else
        xz -dc "$here/original.json.xz" >"$tmp/reference.json"
    fi
    cmp "$tmp/config-drafting-standard-$g.json" "$tmp/reference.json"
done
python3 -B "$here/propose_drafting_standard.py" "$tmp" "$tmp/originals.json" >"$tmp/proposal.json"
cmp "$tmp/proposal.json" "$here/config-drafting-standard-proposed.json"
python3 -B "$here/map_fields.py" "$s/EXP1586/counts.json" "$tmp/proposal.json" "$tmp/delta.json.xz" "$tmp/counts.json" 1593 1762
cmp "$tmp/delta.json.xz" "$here/delta.json.xz"
cmp "$tmp/counts.json" "$here/counts.json"
