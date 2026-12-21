from collections import Counter, defaultdict
from pathlib import Path
from hashlib import sha256
import base64,json,re,sys,struct
sys.dont_write_bytecode=True

R=Path(sys.argv[1])
sys.path[:0]=[str(R/f'EXP{n}') for n in (266,567,691)]
from standalone_topology_prefixes import prefix
from short_reference_prefixes import component,body_width
from one_face_records import shape
rank=Path(sys.argv[2]).read_bytes()
assert sha256(rank).hexdigest()=='5880740b98bdd5e48624112111a5420f09ef8ba8ec93889fef63fa8e273c2121'
keys={('copiedNamingLink.savedSecond','topologyComponent.innerTag'):1952}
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
def ends(b,z,code):
    w=body_width(code)
    return [d for d in (2,4) if (q:=z+d+w+3)+54<=len(b)
            and prefix(b,q) and component(b,q,w)==z+d]
def controls(b,p,q,z,code,k):
    shifts=(-4,-2,2,4)
    s,hit=shape(b,p,code) if k=='moSingleFaceRef_w' and p+160<len(b) else ('none',[])
    return [ends(b,z,code),sum(bool(ends(b,z+d,code)) for d in shifts),
            sum(b[p+d:q+d]==b[p:q] for d in shifts),
            s,[[row[1],row[2],row[3]] for row in hit]]
matcher={'moSurfaceRef_w':2,'moLineRef_w':2,'moSingleFaceRef_w':2,'moSingleBendData_c':20}
for line in sys.stdin:
    h,c,rs=json.loads(line)
    if mode=='net' and h in disjoint:
        continue
    for i,_,raw in rs:
        if mode=='net':
            counts[0]['streams']+=1
            b=base64.b64decode(raw)
            for p,q,k in classes_in(b):
                if k not in matcher:
                    continue
                z=q+matcher[k]
                ct=controls(b,p,q,z,c,k)
                counts[0]['classHits']+=1
                if ct[0] and not ct[2]:
                    classes[0][k]+=1
                    hits.append([h,i,c,p,q,z,k,ct])
            continue
        rr=rows.pop((h,i),[])
        if not rr:
            continue
        b=base64.b64decode(raw)
        for n,v,a,z,size in rr:
            assert len(b)==size and v==c
            for p,q,k in classes_in(b[a:z]):
                classes[n][k]+=1
                ct=controls(b,a+p,a+q,z,c,k)
                hits.append([h,i,c,a,z,a+p,a+q,k,ct])
assert not rows
print(json.dumps(dict(counts=counts,literalHits=classes,rows=sorted(hits)),separators=(',',':'),sort_keys=True))
