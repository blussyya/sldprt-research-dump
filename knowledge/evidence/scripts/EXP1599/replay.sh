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
python3 -B "$here/cmgr_precompact_census.py" "$s/EXP1598" >"$tmp/cmgr-precompact-gaps.json"
cmp "$tmp/cmgr-precompact-gaps.json" "$here/cmgr-precompact-gaps.json"
for g in original net; do
    dir=$o;if [ "$g" = net ]; then dir=$n;fi
    node "$here/read_cmgr_precompact.cjs" "$r" "$dir" |
        python3 -B "$here/check_cmgr_precompact.py" "$s" "$g" "$tmp/cmgr-precompact-gaps.json" "$tmp/originals.json" >"$tmp/cmgr-precompact-$g.json"
    cmp "$tmp/cmgr-precompact-$g.json" <(xz -dc "$here/$g.json.xz")
done
python3 -B "$here/propose_cmgr_precompact.py" "$tmp" >"$tmp/proposed.json"
cmp "$tmp/proposed.json" "$here/cmgr-precompact-proposed.json"
python3 -B "$here/map_fields.py" "$s/EXP1598/counts.json" "$tmp/proposed.json" "$tmp/delta.json.xz" "$tmp/counts.json" 1599 200
cmp "$tmp/delta.json.xz" "$here/delta.json.xz"
cmp "$tmp/counts.json" "$here/counts.json"
