#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
reader=$(realpath "$1")
s=$(realpath "$2")
original=$(realpath "$3")
net=$(realpath "$4")
wire=$(realpath "$5")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
printf '[]\n' >"$tmp/empty.json"
for x in orig net; do
    root=$original
    if [ "$x" = net ]; then root=$net; fi
    frames="$wire/census-$x.json"
    node "$here/read_rf_keywords.cjs" "$reader" "$root" "$tmp/empty.json" original "$frames" |
        node "$here/attrs.cjs" "$reader" "$frames" >"$tmp/attrs.json"
    node "$here/read_rf_keywords.cjs" "$reader" "$root" "$tmp/empty.json" original "$frames" |
        python3 -B "$here/verify.py" "$s" "$x" "$frames" "$tmp/attrs.json" >"$tmp/$x.json"
    cat "$tmp/$x.json"
done
python3 -B "$here/atlas.py" "$s/EXP1661" "$tmp/orig.json"
