#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$1;s=$2;o=$3;n=$4;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
cat "$s/EXP1580"/header-census.part??.xz | xz -dc >"$tmp/header-census.json"
for g in original net;do
    dir=$o; if [ "$g" = net ]; then dir=$n;fi
    node "$here/check_all_header_tail_bounds.cjs" "$r" "$s" "$dir" "$tmp/header-census.json" "$g" >"$tmp/$g.json"
    cat "$here"/"$g".part??.xz | xz -dc | cmp - "$tmp/$g.json"
done
python3 -B "$here/propose_all_header_tail_exact.py" "$s/EXP1606" "$tmp/original.json" "$tmp/header-census.json" >"$tmp/proposed.json"
cmp "$tmp/proposed.json" "$here/all-header-tail-proposed.json"
python3 -B -c 'import sys,json;print(json.dumps(sorted(json.load(open(sys.argv[1]))["proposed"]),separators=(",",":")))' "$tmp/proposed.json" >"$tmp/flat.json"
cmp "$tmp/flat.json" "$here/flat.json"
python3 -B "$here/map_fields.py" "$s/EXP1606/counts.json" "$tmp/flat.json" "$tmp/delta.json.xz" "$tmp/counts.json" 1609 3200
cmp "$tmp/delta.json.xz" "$here/delta.json.xz"
cmp "$tmp/counts.json" "$here/counts.json"
