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
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
xz -dc "$here/definition-scope.json.xz" >"$tmp/scope.json"
node "$here/read_stamp_scope.cjs" "$r" "$s" "$tmp/membership.json" "$o" "$n" |
 python3 -B "$here/header_tail_census.py" "$s" >"$tmp/header-census.json"
cmp "$tmp/header-census.json" <(cat "$here"/header-census.part??.xz | xz -dc)
for g in original net; do
    fixtures=$o; ex="$tmp/none.json"
    if [ "$g" = net ]; then fixtures=$n; ex="$tmp/originals.json"; fi
    node "$here/check_header_tail_bounds.cjs" "$r" "$s" "$fixtures" "$tmp/header-census.json" "$g" >"$tmp/header-$g.json"
    node "$here/read_definition.cjs" "$r" "$fixtures" "$ex" |
      python3 -B "$here/drafting_class.py" "$s" "$tmp/scope.json" "$g" >"$tmp/drafting-$g.json"
    node "$here/read_config_definition.cjs" "$r" "$fixtures" "$ex" |
      python3 -B "$here/material_copy.py" "$s" "$tmp/scope.json" "$g" >"$tmp/material-$g.json"
    for k in header drafting material;do cmp "$tmp/$k-$g.json" <(xz -dc "$here/$k-$g.json.xz");done
done
python3 -B "$here/propose_header_bounds.py" "$s/EXP1574" "$tmp/header-original.json" "$tmp/header-census.json" |
  cmp - <(xz -dc "$here/header-proposed.json.xz")
python3 -B "$here/propose_header_labels.py" "$s/EXP1574" "$tmp/header-original.json" "$tmp/header-census.json" >"$tmp/header-labeled.json"
python3 -B "$here/combine.py" "$tmp/header-labeled.json" "$tmp/drafting-original.json" "$tmp/material-original.json" >"$tmp/ranges.json"
cmp "$tmp/ranges.json" <(xz -dc "$here/proposed.json.xz")
python3 -B "$here/map_fields.py" "$s/EXP1574/counts.json" "$tmp/ranges.json" "$tmp/delta.json.xz" "$tmp/counts.json" 1580 3536
cmp "$tmp/delta.json.xz" "$here/delta.json.xz"
cmp "$tmp/counts.json" "$here/counts.json"
python3 -B "$here/coverage.py" >"$tmp/full.json"
python3 -B - "$tmp/full.json" "$here/counts.json" <<'PY'
import json,sys
a,c=[json.load(open(p)) for p in sys.argv[1:]]
assert a['totals']['extractedOutside']==c['remainingBytes']['extracted']
assert a['totals']['extractedExplicitUnknown']==c['extractedExplicitUnknown']
PY
