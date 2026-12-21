from collections import Counter, defaultdict
from pathlib import Path
from hashlib import sha256
import base64,json,re,sys,struct
sys.dont_write_bytecode=True

R=Path(sys.argv[1])
rank=Path(sys.argv[2]).read_bytes()
assert sha256(rank).hexdigest()=='5880740b98bdd5e48624112111a5420f09ef8ba8ec93889fef63fa8e273c2121'
keys={('copiedNamingLink.savedSecond','copiedNamingLink.shortTag'):1934}
rows=defaultdict(list)
counts=defaultdict(Counter)
classes=defaultdict(Counter)
hits=[]
for h,i,c,a,z,k,l,size,role in json.loads(rank)['rows']:
    n=keys.get((k,l))
    if n is None or role!='Config-N-ResolvedFeatures':
        continue
    counts[n][str(z-a)]+=1
    counts[n]['windows']+=1
    counts[n]['bytes']+=z-a
    rows[h,i].append((n,c,a,z,size))
if sys.argv[3]=='scope':
    print(json.dumps(dict(rows=sorted(rows)),separators=(',',':')))
    raise SystemExit
mode=sys.argv[3]
assert mode in ('original','net')
if mode=='net':
    disjoint={h for h,_,_,_,*_ in json.loads(rank)['rows']}
    rows.clear()
    counts.clear()
lit=re.compile(rb'\xff\xff\x01\x00([\x02-\x64])\x00([A-Za-z_][A-Za-z_0-9]+)')
def classes_in(x):
    for m in lit.finditer(x):
        width=m[1][0]
        token=m[2][:width]
        if len(token)==width:
            yield m.start(),m.start()+6+width,token.decode()
edges={'moBottomEdgeIdRep_c','moDerivedEdgeIdRep_c','moEndEdgeIdRep_c','moStartEdgeIdRep_c','moTopEdgeIdRep_c'}
def shoulder(b,q):
    if q+14>len(b):
        return False
    fr,doc,ow,stamp=struct.unpack_from('<2H2I',b,q+2)
    return 32768<=fr<65535 and 0<doc<32768 and 0<ow<100000 and 700000000<=stamp<=2200000000
for line in sys.stdin:
    h,c,rs=json.loads(line)
    if mode=='net' and h in disjoint:
        continue
    for i,_,raw in rs:
        if mode=='net':
            counts[0]['streams']+=1
            b=base64.b64decode(raw)
            for p,q,k in classes_in(b):
                if k not in edges:
                    continue
                counts[0]['classHits']+=1
                if shoulder(b,q):
                    cls=b[p:q+2]
                    assert not any(b[p+d:q+2+d]==cls for d in (-4,-2,2,4))
                    classes[0][k]+=1
                    counts[0]["nonzeroInterveningWord"]+=b[q:q+2]!=bytes(2)
                    hits.append([h,i,c,p,q,q+2,k])
            continue
        rr=rows.pop((h,i),[])
        if not rr:
            continue
        b=base64.b64decode(raw)
        for n,v,a,z,size in rr:
            assert len(b)==size and v==c
            for p,q,k in classes_in(b[a:z]):
                classes[n][k]+=1
                ct=[]
                hits.append([h,i,c,a,z,a+p,a+q,k,ct])
assert not rows
print(json.dumps(dict(counts=counts,literalHits=classes,rows=sorted(hits)),separators=(',',':'),sort_keys=True))
