#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
w=$(realpath "$1");s="$w/research/knowledge/evidence/scripts";r="$w/reader-7fc7a2e"; mode=$2
t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
case "$mode" in
original)
  xz -dc "$s/EXP1670/scope.json.xz" >"$t/scope"
  xz -dc "$s/EXP1688/proof.json.xz" >"$t/frames"
  python -B "$s/EXP1995/inspect.py" "$s/EXP1745/read.cjs" >"$t/base.cjs"
  python -B "$s/EXP2028/inject.py" original "$t/base.cjs" >"$t/read.cjs"
  node "$t/read.cjs" "$r" "$s" "$w/research" "$t/scope" "$t/frames";;
net)
  xz -dc "$s/EXP1448/checked.json.xz" >"$t/scope"
  python -B "$s/EXP2028/inject.py" net "$s/EXP1744/read-net.cjs" |
  sed "s/'pvec',s.name==='PLANE'?'normal':'axis','x_axis'/'pvec',s.name==='PLANE'?'normal':'axis','x_axis',...(s.name==='CYLINDER'?['radius']:[])/;s/assert(raw\[k\].end-raw\[k\].at===24\&\&s.values\[k\].every(/if(k==='radius'){assert(raw[k].end-raw[k].at===8\&\&Object.is(s.values[k],xt.readDoubleBE(raw[k].at)));continue;}assert(raw[k].end-raw[k].at===24\&\&s.values[k].every(/" >"$t/read.cjs"
  node "$t/read.cjs" "$r" "$s" "$w/net-source/parts" "$t/scope";;
*) exit 2;;
esac
