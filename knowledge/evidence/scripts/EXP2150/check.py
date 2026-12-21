from collections import Counter, defaultdict
from pathlib import Path
from hashlib import sha256
import base64,gzip,json,lzma,re,sys,struct
sys.dont_write_bytecode=True

R=Path(sys.argv[1])
rank=Path(sys.argv[2]).read_bytes()
assert sha256(rank).hexdigest()=='bd7ca25330e80c6ba0c5a439456efb5e5c2e204b968ad4c4a63b6d76f24dac21'

keys={('topologyReference.namingSavedSecond','topologyReference.shortTag'):1,('copiedNamingLink.savedSecond','featureClassLiteral.newClassTag'):2}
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
assert mode in ('original','net','native-input')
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
sys.path.insert(0,str(R/'EXP1237'))
from check_literal_body_scope_arrays import check,prefix
classes_={'moOneContour_c','moPerBodyChooserDataWithFileName_c',
          'moCirPatternSurfIdRep_c','moWzdHoleSurfIdRep_c','moUnBendSurfIdRep_c'}
def control(b,p,q,z,c,h,i,k):
    d=(-4,-2,2,4)
    declared=b[p:q]
    exact=bool(prefix(b,z+2))
    shift=sum(bool(prefix(b,z+2+j)) for j in d)
    class_shift=sum(b[p+j:q+j]==declared for j in d)
    ar=check(b,p-8,z) if k=='moPerBodyChooserDataWithFileName_c' and q==z-2 else []
    return [exact,shift,class_shift,[[a,e,len(val),s] for a,e,val,_,s in ar]]
for line in sys.stdin:
    h,c,rs=json.loads(line)
    if mode=='net' and h in disjoint:
        continue
    for i,_,raw in rs:
        if mode=='net':
            counts[0]['streams']+=1
            b=base64.b64decode(raw)
            for p,q,k in classes_in(b):
                if k not in classes_:
                    continue
                counts[0]['classHits']+=1
                z=q+2
                ct=control(b,p,q,z,c,h,i,k)
                if ct[0] and not ct[1] and not ct[2]:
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
                ct=control(b,a+p,a+q,z,c,h,i,k) if n==1 else None
                if mode=='native-input':
                    if not ct or not ct[-1]:
                        continue
                    ar=check(b,a+p-8,z)
                    assert len(ar)==1
                    u0,e,values,owner,_=ar[0]
                    hits.append(dict(h=h,i=i,c=c,a=a,z=z,at=u0,end=e,terms=values,
                                     owner=owner,dg=sha256(b).hexdigest()))
                else:
                    hits.append([h,i,c,a,z,a+p,a+q,k,ct])
assert not rows
print(json.dumps(dict(counts=counts,literalHits=classes,rows=sorted(hits)),separators=(',',':'),sort_keys=True))
