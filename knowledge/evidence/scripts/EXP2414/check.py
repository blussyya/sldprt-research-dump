from base64 import b64decode
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,re,sys

S,R=map(Path,sys.argv[1:3]); mode=sys.argv[3]
rank=R.read_bytes()
assert sha256(rank).hexdigest()=='e77a08ed2ff308dfe6cd2c6d3a651e68085f6e3a05ebd3d65e4712a3182ce2ba'
W=defaultdict(list)
for h,i,c,a,z,l,r,n,k in json.loads(rank)['rows']:
    if (l,r,k)==('topologyReference.namingSavedSecond','topologyReference.shortTag','Config-N-ResolvedFeatures'):
        W[h,i].append((c,a,z,n))
assert sum(map(len,W.values()))==350 and sum(z-a for w in W.values() for c,a,z,n in w)==29248
if mode=='scope':
    print(json.dumps(dict(rows=sorted(W)),separators=(',',':')));raise SystemExit
sys.path[:0]=[str(S/f'EXP{i}') for i in (567,268,266)]
from standalone_topology_prefixes import prefix
from topology_naming_rows import naming
from short_reference_prefixes import KEY
old=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
marks=re.compile(re.escape(KEY))
widths=(42,76,86)
C=Counter();ret=[]
for h,c,ss in map(json.loads,sys.stdin):
    if mode=='net' and h in old:continue
    for i,n,x in ss:
        Q=W.pop((h,i),[]) if mode=='original' else []
        if mode=='original' and not Q:continue
        b=b64decode(x,validate=True)
        C['streams']+=1
        P={m.start()-22 for m in marks.finditer(b) if prefix(b,m.start()-20)}
        def name(p):
            if p<0:return
            x=naming(b,p)
            if x and 0<x[2]<65536 and 700000000<=x[3]<=2200000000:return x
        typed={p+56:name(p+40) for p in P if name(p+40)}
        if mode=='net':
            Q=[(c,z-w,z,len(b)) for z in sorted(P) for w in widths if z-w in typed]
        tokens=defaultdict(list)
        for e in sorted(typed):
            for start,stop in ((e-56,e),(e-16,e),(e-56,e-16)):
                tokens[b[start:stop]].append(e)
        for cc,a,z,ln in Q:
            assert cc==c and ln==len(b)
            C['windows']+=1
            if z-a not in widths:continue
            C['widthWindows']+=1
            if a not in typed or z not in P:
                C['invalidFences']+=1;continue
            if any(a+d in typed or z+d in P for d in (-4,-2,2,4)):
                C['shiftedFences']+=1;continue
            C['admitted']+=1
            C['width'+str(z-a)]+=1
            A=typed[a]
            def same(k):return int(k[1]==A[1])+int(k[2:]==A[2:])
            earlier=[e for e in typed if e<a and same(typed[e])==2]
            C['earlierExactKey']+=bool(earlier)
            for w in (16,40,56):
                for p in range(a,z-w+1):
                    q=p+w
                    t=b[p:q]
                    src=tokens.get(t,())
                    if not any(e<a for e in src):continue
                    k=[e for e in src if e!=p+56 and e!=q]
                    s=sum(b[p+d:q+d]==t for d in (-4,-2,2,4) if a<=p+d and q+d<=z)
                    C['copyBytes'+str(w)]+=1;C['shiftedCopies']+=s
                    ret.append([h,i,c,a,z,p,q,k,s,sha256(b).hexdigest()])
if mode=='original':assert not W
print(json.dumps(dict(counts=C,rows=sorted(ret)),sort_keys=True,separators=(',',':')))
