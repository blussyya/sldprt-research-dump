from pathlib import Path
from collections import Counter
import json,lzma,sys
S=Path(sys.argv[1]); mode=sys.argv[2]; D=Path(sys.argv[3])
P=S/'EXP2271'/f'{mode}.json.xz'
base={v['h']:v for v in json.load(lzma.open(P))}
P=D/f'{mode}.json.xz'
if P.is_file(): previous=json.load(lzma.open(P))
else: previous=json.loads((D/f'{mode}-final.json').read_bytes())
wins={(r[0],r[4]['surface']):r[4] for r in previous['padded']}
summary=Counter();controls=Counter();others=[];pads=[];frames=[]
for f in json.load(sys.stdin):
    p=base.pop(f['h'])
    assert all(f.get(k)==p.get(k) for k in ('h','group','code','config','status','digest','streamDigest'))
    s=f['summaries']
    summary.update(f['counts'])
    frames.append([f['h'],f['code'],f['config'],f['digest'],f['streamDigest'],len(s),f['counts']])
    for row in s:
        b,n,bs,v,d,rat,role,direct,owners,plus,minus,zero,missing,allFinite=row
        if (f['h'],b) in wins:
            orig=wins.pop((f['h'],b))
            assert n==orig['nurbs'] and v==orig['controls']
            pads.append([f['h'],f['code'],b,d,rat,role,allFinite,plus,minus,zero,missing])
        if role=='SP_CURVE parameter link':
            controls[f'actual effective dimension {d-rat}']+=1
            controls[f'own parameter curve slot: {direct}']+=1
            controls['one typed SP_CURVE incoming link']+=owners==['SP_CURVE.b_curve']
            if d-rat!=2:others.append([f['h'],f['code'],row])
        controls['nonfiniteControl']+=not allFinite
        controls['positive rational weight words']+=plus
        controls['nonpositiveRationalWeight']+=bool(minus or zero)
    subjects=f['exceptions']
    assert all(x[0] in {z[0] for z in s} for x in subjects)
assert not base and not wins
print(json.dumps(dict(mode=mode,counts=summary,controls=controls,padded=sorted(pads),exceptions=sorted(others),frames=sorted(frames)),sort_keys=True,separators=(',',':')))
