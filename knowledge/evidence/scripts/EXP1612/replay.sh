#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$1;s=$2;o=$3;n=$4;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$tmp/originals.json"
import json,lzma,sys
print(json.dumps(sorted(json.load(lzma.open(sys.argv[1]))),separators=(',',':')))
PY
printf '[]\n' >"$tmp/none.json"
node "$here/read_rf.cjs" "$r" "$o" "$tmp/none.json" "$here/scope.json" |
    python3 -B "$here/check_layout.py" "$s" original >"$tmp/original-layout.json"
cmp "$tmp/original-layout.json" "$here/original-layout.1.json"
node "$here/read_rf.cjs" "$r" "$n" "$tmp/originals.json" |
    python3 -B "$here/check_layout.py" "$s" net >"$tmp/net-layout.json"
cmp "$tmp/net-layout.json" "$here/net-layout.1.json"
for g in original net; do
    dir=$o; if [ "$g" = net ];then dir=$n;fi
    node "$here/native_loop.cjs" "$r" "$s" "$dir" "$tmp/$g-layout.json" >"$tmp/native-$g.json"
    cmp "$tmp/native-$g.json" "$here/native-$g.1.json"
done
python3 -B "$here/propose.py" "$here/scope.json" "$tmp/native-original.json" >"$tmp/proposal.json"
cmp "$tmp/proposal.json" "$here/proposal.json"
python3 -B -c 'import json,sys;print(json.dumps(sorted([h,i,a,z,k]for h,i,c,a,z,k in json.load(open(sys.argv[1]))["ranges"]),separators=(",",":")))' "$tmp/proposal.json" >"$tmp/flat.json"
cmp "$tmp/flat.json" "$here/flat.json"
python3 -B "$here/map_fields.py" "$s/EXP1609/counts.json" "$tmp/flat.json" "$tmp/delta.json.xz" "$tmp/counts.json" 1612 32
cmp "$tmp/delta.json.xz" "$here/delta.json.xz"
cmp "$tmp/counts.json" "$here/counts.json"
