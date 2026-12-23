#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); g=$2
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
rank=${3:-}
if [ -z "$rank" ]; then
  rank="$t/rank"
  python3 -B "$s/EXP2181/rank.py" "$s" > "$rank"
fi
python3 -B "$d/scope.py" "$s" "$rank" > "$t/scope"
python3 -B - "$s" <<'PY2' > "$t/read.cjs"
from pathlib import Path
import sys
S=Path(sys.argv[1])
src=(S/'EXP2013/read.cjs').read_text()
a=src.index('const appropriate=')
z=src.index(chr(10),a)
guard=r'const appropriate=/^(?:(?:Contents\/)?Config-\d+(?:-ResolvedFeatures)?|(?:(?:Contents|swXmlContents)\/)?KeyWords(?:__ZLB)?|(?:_MO_VERSION_\d+\/)?History)$/i;'
print(src[:a]+guard+src[z:],end='')
PY2
if [ "$g" = original ]; then
  f="$w/research"; scope="$t/scope"
else
  [ "$g" = net ]; f="$w/net-source/parts"; scope="$s/EXP2099/original-ids.json"
fi
node "$t/read.cjs" "$w/reader-7fc7a2e" "$f" "$scope" "$g" |
    python3 -B "$d/check.py" "$s" "$g" "$t/scope"
