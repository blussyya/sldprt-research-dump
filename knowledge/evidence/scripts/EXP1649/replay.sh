#!/usr/bin/env bash
set -euo pipefail
R=$1
S=$2
N=$3
E=$(cd "$(dirname "$0")" && pwd)
w=$(mktemp)
trap 'rm -f "$w"' EXIT
while IFS=: read -r digest cfg; do
  node "$E/read_body.cjs" "$R" "$S" "$N/$digest.sldprt" "$cfg" |
    python3 -B "$E/check_body.py" >> "$w"
done < <(python3 -B -c 'import sys,json;print(*[f"{h}:{i}"for h,i in json.load(open(sys.argv[1]))],sep=chr(10))' "$E/scope.json")
python3 -B -c 'import sys,json;print(json.dumps([json.loads(line)for line in open(sys.argv[1])],sort_keys=True,separators=(",",":")))' "$w" | cmp - "$E/proof.json"
