from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

S=Path(sys.argv[1]);mode=sys.argv[2]
new=json.load(sys.stdin)
old=json.load(lzma.open(S/f'EXP1977/{mode}-proof.json.xz'))
target=sys.argv[3] if len(sys.argv)>3 else ''
if target:
    old=[row for row in old if row['h'].startswith(target)]
    assert mode=='net' and len(old)==1
assert len(new)==len(old)
count=Counter();layouts=Counter();occupancy=Counter();positives=Counter();axialPositive=Counter();witnesses={};nullrows=[]
rooted={}
if mode=='original':
    source=(S/'EXP1956/full.json').read_bytes()
    assert sha256(source).hexdigest()=='11e7087bb743c41e5bfc93f02a0bb262b093125ccdbdb3284b5f5047da319788'
    rooted={(h,s,f,c,j,k):[a,b,carrier,profile] for h,s,f,a,b,c,carrier,profile,k,j in json.loads(source)['proposedHalfOpenWords']}
matched=set()
for a,b in zip(new,old,strict=True):
    rec=a.pop('presence')
    assert a==b
    h,s,f=a['h'],a['stream'],a['frame']
    declared={r[0]:r for r in rec}
    nulls=Counter()
    for at,end,n,own,ch,ok,sh in b['rows']:
        assert ok and not sh
        row=declared[n]; assert row[1:3]==[own,ch]
        width,extra,offset=row[7:10]
        assert width in (2,4) and extra in (0,1)
        j,k=divmod((at-offset)//8,width)
        assert offset+8*(j*width+k)==at and row[12][j][k]=='N'
        nulls[n]+=1
    for n,own,ch,code,at,countRows,words,width,extra,offset,xyz,supports,masks,planes,axial,partial in rec:
        group=[code,[s0[1] for s0 in supports],width,extra]
        layouts[json.dumps(group,separators=(',',':'))]+=1
        count['qualifiedRecords']+=1
        if nulls[n]:
            count['recordsWithScopedSentinels']+=1
            nullrows.append([h,s,f,a['code'],n,own,ch,code,at,countRows,words,width,extra,supports,
                             dict(Counter(masks[:countRows])),dict(Counter(masks[countRows:])),nulls[n],axial,partial])
        for j,mask in enumerate(masks):
            presence=''.join('0' if z=='N' else '1' for z in mask)
            occ=(code,'extra' if j==countRows else 'row',presence)
            occupancy[occ]+=1
            witnesses.setdefault('occupancy:'+':'.join(map(str,occ)),[h,s,f,n,own,j,supports])
        for slot,j,k,l,shifted in planes:
            assert not shifted
            label=(code,slot,k,l,masks[j])
            positives[label]+=1
            witnesses.setdefault('plane:'+':'.join(map(str,label)),[h,s,f,n,own,j,supports])
        for slot,j,k,sign,shifted in axial:
            label=(code,supports[slot][1],slot,k,sign,masks[j],bool(shifted))
            axialPositive[label]+=1
            witnesses.setdefault('axial:'+':'.join(map(str,label)),[h,s,f,n,own,j,supports])
        if width==4 and extra==0:
            for j,mask in enumerate(masks):
                for slot in [0,1]:
                    key=(h,s,f,own,j,slot)
                    if key not in rooted:continue
                    x,y,carrier,prof=rooted[key]
                    assert mask[2*slot+1]=='V' and x==offset+8*(4*j+2*slot+1) and y==x+8
                    assert supports[slot]==[carrier,'SWEPT_SURF']
                    matched.add(key)
assert len(matched)==len(rooted)
out={'mode':mode,'proofFrames':len(old),'counts':count,'layouts':[[json.loads(k),v] for k,v in sorted(layouts.items())],
    'occupancy':[[*k,v] for k,v in sorted(occupancy.items())],
    'positiveExactPlanePairs':[[*k,v] for k,v in sorted(positives.items())],
    'exactAxialWitnesses':[[*k,v] for k,v in sorted(axialPositive.items())],'rootedSweptRows':len(matched),'scopedNullRecords':nullrows,'witnesses':witnesses,
    'priorExactProofDigest':sha256(json.dumps(old,separators=(',',':'),sort_keys=True).encode()).hexdigest()}
print(json.dumps(out,separators=(',',':'),sort_keys=True))
