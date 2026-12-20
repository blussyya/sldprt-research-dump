"""Extend ordered storage roles only in compact records with a whole-row witness."""
from bisect import bisect_right
from collections import Counter, defaultdict
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys

root=Path(sys.argv[1])
scope=Path(sys.argv[2])
inputs=list(map(Path,sys.argv[3:]))
experiments=[1709,1715,1721,1744,1745,1751]
assert len(inputs)==len(experiments)
frames={}
for f in json.loads(lzma.decompress(scope.read_bytes()))['frames']:
    k=f['h'][:8],f['stream'],f['frame']
    assert k not in frames
    frames[k]=(f, sorted(f['records'],key=lambda r:r['dataRange']))
witness=defaultdict(lambda:defaultdict(dict))
old=defaultdict(set)
sources={}
for n,path in [(1689,root/'EXP1689/overlay.json'),*zip(experiments,inputs)]:
    raw=path.read_bytes()
    m=root/f'EXP{n}'
    if n==1689:
        expected=json.loads((root/'EXP1744/overlap.json').read_bytes())['priorDigests'][0]
    elif n==1751:
        expected,= [d for d,f in (line.split() for line in (m/'SHA256SUMS').read_text().splitlines()) if f==path.name]
    else:
        expected=(m/'delta.sha256').read_text().strip()
    assert sha256(raw).hexdigest()==expected
    sources[n]=expected
    for h,i,j,spans in json.loads(raw):
        k=h[:8],i,j
        f,records=frames[k]
        assert h==k[0] or h==f['h']
        starts=[r['dataRange'][0] for r in records]
        for a,z,label,exp,before in spans:
            assert exp==n and before=='plain'
            if not label.startswith('intersectionData.'):
                continue
            ordered=bisect_right(starts,a)-1
            assert ordered>=0
            r=records[ordered]
            lo,hi=r['dataRange']
            width=4 if r['uvType']==4 else 2
            assert lo<=a<z<=hi and (a-lo)%8==0 and (z-a)%8==0
            identity=k+(r['curve'],)
            for pos in range(a,z,8):
                ix=(pos-lo)//8
                row,col=divmod(ix,width)
                assert row<r['sampleCount']
                assert pos not in old[identity]
                old[identity].add(pos)
                group=witness[identity][row]
                assert col not in group
                group[col]=n
counts=Counter()
by_pair=Counter()
details=[]
delta=[]
for k,(f,records) in sorted(frames.items()):
    rows=[]
    for r in records:
        counts['records']+=1
        identity=k+(r['curve'],)
        if r['uvType']!=4 or r['extraTupleCount']!=0:
            counts['otherLayout']+=1
            continue
        cert=sorted((row,sorted(t.items())) for row,t in witness[identity].items() if len(t)==4)
        if not cert:
            counts['noJointColumnWitness']+=1
            continue
        counts['qualifiedRecords']+=1
        counts['qualifiedRows']+=r['sampleCount']
        by_pair[tuple(v for _,v in r['surfaceOrder'])]+=1
        a,z=r['dataRange']
        assert z-a==32*r['sampleCount']
        added=0
        for pos in range(a,z,8):
            col=(pos-a)//8%4
            if pos in old[identity]:
                counts['preservedSlots']+=1
                continue
            slot,axis=divmod(col,2)
            rows.append([pos,pos+8,f'intersectionData.sampledSupport{slot}Component{axis}BE64',1774,'plain'])
            added+=1
            counts['newSlots']+=1
        details.append([*k,r['curve'],r['chart'],r['data'],r['sampleCount'],cert,added])
    if rows:
        rows.sort()
        assert all(t[1]<=s[0] for t,s in zip(rows,rows[1:]))
        delta.append([*k,rows])
assert counts['records']==348 and counts['qualifiedRecords']==68 and counts['qualifiedRows']==333
raw=json.dumps(delta,separators=(',',':'))+'\n'
print(raw,end='')
print(json.dumps({'counts':dict(counts),'supportPairCounts':[[*k,n] for k,n in sorted(by_pair.items())],
                  'priorDigests':sources,'records':details,'deltaSHA256':sha256(raw.encode()).hexdigest()},
                 separators=(',',':'),sort_keys=True),file=sys.stderr)
