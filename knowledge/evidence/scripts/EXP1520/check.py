"""Compare the CnfgObjs pre-count word against checked configuration links and object fields."""
from collections import Counter, defaultdict
import hashlib
import json
import lzma
from pathlib import Path
import struct
import sys

S, root, scope = map(Path, sys.argv[1:])
sys.argv[1] = str(S)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'cnfg-tolerance'))
from records import stream

def load(rel):
    return json.load(lzma.open(S / rel))

A = load('EXP186/atlas.json.xz')
O = {x['file']: x for x in load('EXP1020/checked-own.json.xz')['rows']}
V = {x['file']: x for x in load('EXP1022/checked.json.xz')['rows']}
W = defaultdict(list)
for _, _, label, rows in json.loads(scope.read_text()):
    for h,i,c,a,z in rows:
        W[h].append((label,i,c,a,z))
proof = []
values = defaultdict(Counter)
totals = defaultdict(Counter)
shifts = (-4,-2,0,2,4)
for f in root.rglob('*'):
    if f.suffix.lower() != '.sldprt' or not f.is_file():
        continue
    raw = f.read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    if h not in W:
        continue
    rows = W.pop(h)
    c, _, _, p, ss = A[h]
    i, = {r[1] for r in rows}
    assert ss[i][0] == 'CnfgObjs'
    b = stream(raw,p,i)
    o=O[h]
    owners={r['flagAt']+8:r for r in o['owners'] if r['roles']}
    refs=sorted((r['at'],r['id'],r['cmgrAgrees'],r['featuresXMLAgrees']) for r in o['refs'])
    params={(r['countAt'],r['parent']):r for r in V.get(h,{}).get('parameters',[])}
    for label,_,code,a,z in rows:
        assert a + 4 == z and code == c and a in owners
        own=owners[a]
        number=struct.unpack_from('<H',b,z)[0]
        assert (number == 0) == label.startswith('configObjectFooter')
        if number:
            assert params[z,own['at']]['count']==number
        prev = next((r for r in reversed(refs) if r[0] < a),None)
        tail = [r for r in refs if a < r[0]]
        curr = tail[0] if tail else None
        other = tail[1] if len(tail)>1 else None
        hist = [r for r in o["pairs"] if r["at"]+8==a and curr and r["config"]==curr[1] and r["feature"]==own["feature"] and r["archiveFlag"]==int(not r["nativeHead"])]
        assert len(hist)<=1
        val=struct.unpack_from('<I',b,a)[0]
        values[label][val]+=1
        t=totals[label]
        t['records']+=1
        cmp={'feature':own['feature'],'flag':own['flag'],'count':number}
        if hist:
            cmp["historyNativeFlag"]=hist[0]["archiveFlag"]
        for k,r in [('following',curr),('previous',prev),('secondFollowing',other)]:
            if r and r[2] and r[3]:
                cmp[k]=r[1]
        for k,n in cmp.items():
            t[k+':eligible']+=1
            for off in shifts:
                match=struct.unpack_from('<I',b,a+off)[0]==n
                t[k+':'+str(off)]+=match
                t[k+':nonzero:'+str(off)]+=bool(n) and match
        proof.append([h,i,c,a,val,number,own['feature'],[r[1] if r and r[2] and r[3] else None for r in (prev,curr,other)]])
assert not W
print(json.dumps(dict(counts=totals,values=values,records=sorted(proof)),sort_keys=True,separators=(',',':')))
