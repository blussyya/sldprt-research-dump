import json,lzma,sys
from pathlib import Path

s=Path(sys.argv[1]); mode=sys.argv[2]
if mode=='original':
    with lzma.open(s/'EXP1670/scope.json.xz','rt') as f:
        rows=[q for q in json.load(f) if q['h'].startswith('3c4752f1') and q['stream']==q['frame']==0]
    assert len(rows)==1
    print(json.dumps(rows,separators=(',',':')))
else:
    assert mode=='net'
    with lzma.open(s/'EXP1974/net-proof.json.xz','rt') as f:
        scope={q['h'] for q in json.load(f) if any(r[4]=='localBlend.rollingBallTypeCode' for r in q['blends'])}
    with lzma.open(s/'EXP1448/checked.json.xz','rt') as f:
        rows=[q for q in json.load(f)['rows'] if q['h'] in scope and q['group']=='net']
    assert len(rows)==len(scope)==2
    print(json.dumps(dict(rows=rows),separators=(',',':')))
