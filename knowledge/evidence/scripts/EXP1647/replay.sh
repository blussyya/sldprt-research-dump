#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1");s=$(realpath "$2");o=$(realpath "$3");n=$(realpath "$4")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1586/scope.json.xz" >"$tmp/original-scope.json"
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$tmp/originals.json"
import json,lzma,sys
print(json.dumps(sorted(json.load(lzma.open(sys.argv[1]))),separators=(',',':')))
PY
for g in original net; do
    if [ "$g" = original ]; then
        reader="$s/EXP1586/read_original.cjs"; root=$o; selector="$tmp/original-scope.json"; mode=$selector
    else
        reader="$s/EXP1586/read_net.cjs"; root=$n; selector="$tmp/originals.json"; mode=net
    fi
    node "$reader" "$r" "$root" "$selector" |
        python3 -B "$s/EXP1645/read_footer.py" "$s" "$mode" >"$tmp/footer.json"
    python3 -B - "$tmp/footer.json" <<'PY' >"$tmp/targets.json"
import json,sys
print(json.dumps(sorted({(r['h'],r['i'],r['z']) for r in json.load(open(sys.argv[1]))['rows']})))
PY
    node "$reader" "$r" "$root" "$selector" |
        python3 -B "$here/check_prefix_color.py" "$s" "$tmp/targets.json" |
        cmp - <(xz -dc "$here/prefix-color-$g.json.xz")
done
