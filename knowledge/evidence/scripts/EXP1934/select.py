from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import base64,json,lzma,struct,sys
s,mode,scope=Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3])
T={'moEndFaceSurfIdRep_c':(2,40),'moEndFace3IntSurfIdRep_c':(3,81),'moFromSktEnt3IntSurfIdRep_c':(3,83)}
wanted=defaultdict(list)
if mode=='original':
    for h,c,i,a,z in json.load(scope.open())['rows']:wanted[h,i].append((c,a,z))
else:
    for h,c,i,a,z in json.load(scope.open())['rows']:wanted[h,i].append((c,a,z))
with lzma.open(s/'EXP1149'/f'{mode}-literal-name-widths.json.xz','rt') as f:
    prior={(r['file'],r['stream'],r['at']):r for r in json.load(f)['rows'] if r['className'] in T}
out=[];C=Counter();seen=set()
for line in sys.stdin:
    h,c,streams=json.loads(line)
    for i,n,v in streams:
        if (h,i) not in wanted:continue
        b=base64.b64decode(v);seen.add((h,i))
        for cc,a,z in wanted[h,i]:
            assert c==cc
            C['windows']+=1
            for name,(width,typ) in T.items():
                mark=struct.pack('<3H',65535,1,len(name))+name.encode('ascii')
                at=z-2-len(mark)
                if at<a or not b.startswith(mark,at):continue
                body=at+len(mark)
                C['literal']+=1
                if b[body:z]!=bytes(2):continue
                C['nullContext']+=1
                fr,doc,own,stamp=struct.unpack_from('<2H2I',b,z)
                if not (32768<=fr<65535 and 0<doc<32768 and 0<own<100000 and 700000000<=stamp<=2200000000):continue
                # Revalidate the exact right shoulder; the left label is the authenticated atlas bound.
                shifted=[j for j in (-4,-2,2,4) if b.startswith(mark,at+j) and b[body+j:z+j]==bytes(2)]
                assert not shifted
                if (r:=prior.get((h,i,at))) is None:
                    C['notInEarlierProof']+=1;continue
                assert (r['owner'],r['stamp'],r['fr'],r['doc'],r['body'],r['keyAt'],r['width'])==(own,stamp,fr,doc,body,z+12,width)
                w=struct.Struct('<'+'i'*width)
                starts=[z+12+j for j in (-4,-2,0,2,4)]
                assert [list(w.unpack_from(b,j)) for j in starts]==r['words']
                # Scoped ordinal and type are confirmed independently again by native replay.
                out.append(dict(h=h,i=i,c=c,a=a,z=z,at=at,body=body,width=width,expected=typ,name=name,owner=own,stamp=stamp,
                                dg=sha256(b).hexdigest(),priorTypes=[sorted({x['nativeType'] for x in t}) for t in r['tests']]))
                C['independentPriorFence']+=1
assert seen==set(wanted)
print(json.dumps(dict(counts=C,rows=sorted(out,key=lambda x:(x['h'],x['i'],x['at']))),separators=(',',':'),sort_keys=True))
