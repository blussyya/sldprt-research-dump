set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); s=$(realpath "$2"); t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
python3 "$d/scope.py" "$s" > "$t/targets"
python3 - "$s/EXP1702/read.cjs" > "$t/read.cjs" <<'PY2'
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
a='const a=L.archive(raw);'
b='c:a.code,models,nativeIds,historyTimes,'
assert s.count(a)==s.count(b)==1
s=s.replace(a,a+"""
    const directory=Object.fromEntries(['CMgrHdr2','CMgr','Header2','ModelStamps'].map(k=>[k,a.names.filter(n=>exact(n,k)).length]));
    directory.Features=a.names.filter(n=>/^(?:swXmlContents\/)?Features(?:__ZLB)?$/i.test(n)).length;
""").replace(b,b+'directory,')
print(s)
PY2
node "$t/read.cjs" "$1" "$s" "$t/targets" "$3" | python3 "$d/check.py" "$s"
