#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
r=$(realpath "$1");s=$(realpath "$2");o=$(realpath "$3");n=$(realpath "$4")
t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
python3 -B "$s/EXP1991/rebuild-scope-index.py" "$s" "$t/index.json" >&2
python3 -B "$d/scope.py" "$s" original "$t/index.json" >"$t/original-scope.json"
node "$s/EXP1990/read-rf.cjs" "$r" "$o" "$t/original-scope.json" original |
   python3 -B "$d/extract.py" "$s" original "$t/original-scope.json" | cmp - "$d/original.json"
python3 -B "$d/scope.py" "$s" net >"$t/net-scope.json"
sed 's/if((!net\&\&!wanted.has(h))||seen.has(h))/if(!wanted.has(h)||seen.has(h))/' "$s/EXP1990/read-rf.cjs" >"$t/read-net.cjs"
node "$t/read-net.cjs" "$r" "$n" "$t/net-scope.json" net |
   python3 -B "$d/scan-net.py" "$t/net-scope.json" | cmp - "$d/net-full.json"
node "$d/native.cjs" "$r" "$s" "$o" "$d/original.json" | cmp - "$d/owned-and-alternates-original.json"
for m in original net; do
 if [[ "$m" == original ]];then scope="$d/original.json";root=$o;else scope="$d/net-full.json";root=$n;fi
 node "$d/read-planes.cjs" "$r" "$root" "$scope" |
   python3 -B "$d/lw.py" "$s" "$scope" | cmp - "$d/lw-$m-final.json"
done
python3 -B "$d/roles.py" "$s" "$t/index.json" "$t/delta.json" | cmp - "$d/counts.json"
cmp "$t/delta.json" "$d/delta.json"
