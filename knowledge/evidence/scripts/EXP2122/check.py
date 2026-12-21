from collections import Counter, defaultdict
from pathlib import Path
from hashlib import sha256
import base64,json,re,sys,struct
sys.dont_write_bytecode=True

R=Path(sys.argv[1])
sys.path.insert(0,str(R/'EXP1237'))
from check_counted_body_scope_gaps import candidates,prefix
rank=Path(sys.argv[2]).read_bytes()
assert sha256(rank).hexdigest()=='5880740b98bdd5e48624112111a5420f09ef8ba8ec93889fef63fa8e273c2121'
keys={('checkedCopiedName.nativeWord7','parameterRelease.savedRelease'):1908,
      ('copiedNamingLink.savedSecond','topologyReference.shortTag'):1913}
old={n:{tuple(r) for r in json.loads((R/f'EXP{n}/scope.json').read_bytes())['rows']}
     for n in keys.values()}
rows=defaultdict(list)
counts=defaultdict(Counter)
classes=defaultdict(Counter)
hits=[]
for h,i,c,a,z,k,l,size,role in json.loads(rank)['rows']:
    n=keys.get((k,l))
    if n is None or role!='Config-N-ResolvedFeatures':
        continue
    assert (h,c,i,a,z) in old[n]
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
def classes_in(x):
    for m in lit.finditer(x):
        width=m[1][0]
        token=m[2][:width]
        if len(token)==width:
            yield m.start(),m.start()+6+width,token.decode()
def controls(b,p,q,z,code):
    shifts=(-4,-2,2,4)
    return [bool(prefix(b,z+2)),sum(bool(prefix(b,z+2+j)) for j in shifts),
            sum(b[p+j:q+j]==b[p:q] for j in shifts),
            len(list(candidates(b,max(0,p-112),z))) if z+40<=len(b) else 0]
matcher={'moContourChooser_c':6,'moOneContour_c':2,'moPerBodyChooserDataWithFileName_c':2,'moPerBodyChooserData_c':2}
lit=re.compile(rb'\xff\xff\x01\x00([\x02-\x64])\x00([A-Za-z_][A-Za-z_0-9]+)')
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
                ct=controls(b,p,q,z,c)
                counts[0]['classHits']+=1
                if ct[0] and not ct[1] and not ct[2]:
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
                ct=controls(b,a+p,a+q,z,c)
                hits.append([h,i,c,a,z,a+p,a+q,k,ct])
assert not rows
print(json.dumps(dict(counts=counts,literalHits=classes,rows=sorted(hits)),separators=(',',':'),sort_keys=True))
