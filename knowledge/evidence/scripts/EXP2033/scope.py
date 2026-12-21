from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

s,m=Path(sys.argv[1]),sys.argv[2]
if m=='original':
    src=Path(sys.argv[3]).read_bytes()
    assert sha256(src).hexdigest()=='e7f840aa0f878beecce8cdd2683be6257da8bd645356f44218d6683227834e21'
    rows=[x[:5]for x in json.loads(src)['rows'] if x[5:7]==['checkedCopiedName.nativeWord7','topologyReference.shortTag']]
    assert len(rows)==1549 and sum(x[4]-x[3]for x in rows)==25871
elif m=='net':
    known=json.load(lzma.open(s/'EXP1448/checked.json.xz'))['rows']
    net={x['h'][:8]:x['h']for x in known if x['group']=='net'}
    original=set(json.load(lzma.open(s/'EXP186/atlas.json.xz')))
    assert not original.intersection(net.values())
    rows=[[net[h],i,None,p+4*w]for h,i,p,t,w,*_ in json.load(lzma.open(s/'EXP1160/net-copied-native-words.json.xz')) if w==3]
    assert len(rows)==3350 and len({x[0]for x in rows})==276
else:
    raise SystemExit('unknown scope')
print(json.dumps(dict(rows=rows),separators=(',',':')))
