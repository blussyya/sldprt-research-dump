from collections import Counter, defaultdict
from pathlib import Path
from hashlib import sha256
import base64,gzip,json,lzma,re,sys,struct
sys.dont_write_bytecode=True

R=Path(sys.argv[1])
rank=Path(sys.argv[2]).read_bytes()
assert sha256(rank).hexdigest()=='9dfe149e7b9fe04691a2a46fc8df8fd0ed7a00f866c3935e352b088b07dadb92'

keys={('checkedCopiedName.nativeWord7','feature.name'):1,('checkedCopiedName.nativeWord7','topologyComponent.innerTag'):2}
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
plane='moPlaneRef_w'
prior=defaultdict(list)
F=defaultdict(set)
if mode=='original':
    for r in json.loads(lzma.decompress((R/'EXP266/ranges.json.xz').read_bytes())):
        prior[r[0],r[1]].append(r)
    for r in json.load(gzip.open(R/'EXP203/ranges.json.gz')):
        F[r[0],r[1]].add(r[2])
u=lambda b,p:struct.unpack_from('<H',b,p)[0]
def short(n):return 32768<=n<65535
def comp(b,p,c):
    w=43 if c<=10000 else 67 if c==11000 else 75 if c==12000 else 79 if c<17000 else 83
    if p<0 or p+12+w>len(b) or not short(u(b,p)) or not short(u(b,p+2)):
        return None
    if b[p+4:p+6]!=bytes([2,0]) or (w>=67 and b[p+47:p+63]!=bytes([255])*16):
        return None
    ident,second=struct.unpack_from('<2I',b,p+4+w)
    return w,0<ident<100000 and 700000000<=second<=2200000000
def control(b,p,q,z,c,h,i):
    d=(-4,-2,2,4)
    body=comp(b,q,c)
    refs=[]
    if body and mode=='original':
        w=body[0]
        for r in prior[h,i]:
            v=r[4]
            if v+ w>p or r[-2]!=u(b,q+2):continue
            if b[v:v+w]==b[q+4:q+4+w]:
                refs.append([v,r[-1],sum(b[v:v+w]==b[q+4+j:q+4+j+w] for j in d)])
    return [body,sum(comp(b,q+j,c) is not None for j in d),
            sum(b[p+j:q+j]==b[p:q] for j in d),z in F[h,i],refs]
for line in sys.stdin:
    h,c,rs=json.loads(line)
    if mode=='net' and h in disjoint:
        continue
    for i,_,raw in rs:
        if mode=='net':
            counts[0]['streams']+=1
            b=base64.b64decode(raw)
            for p,q,k in classes_in(b):
                if k!=plane:
                    continue
                counts[0]['classHits']+=1
                ct=control(b,p,q,0,c,h,i)
                if ct[0] and not ct[2]:
                    classes[0][k]+=1
                    hits.append([h,i,c,p,q,k,ct])
            continue
        rr=rows.pop((h,i),[])
        if not rr:
            continue
        b=base64.b64decode(raw)
        for n,v,a,z,size in rr:
            assert len(b)==size and v==c
            for p,q,k in classes_in(b[a:z]):
                classes[n][k]+=1
                ct=control(b,a+p,a+q,z,c,h,i) if k==plane else None
                hits.append([h,i,c,a,z,a+p,a+q,k,ct])
assert not rows
print(json.dumps(dict(counts=counts,literalHits=classes,rows=sorted(hits)),separators=(',',':'),sort_keys=True))
