from collections import Counter,defaultdict
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,struct,sys
p=Path(sys.argv[1]); code=p.read_text().split('\nprior={',1)[0]
lib={};exec(compile(code,str(p),'exec'),lib)
bits,num,make,evalp,classify,direct,cell,locate=[lib[n] for n in ('bits','num','make_shape','evaluate','classify','direct_homogeneous','rounding_cell','locate')]
obj=json.load(open(sys.argv[2]))
scope={(h,i,j,c):(z,g,p,a,b,n,sd,ed,slots,cause) for h,i,j,c,z,g,p,a,b,n,sd,ed,slots,cause in obj['targets']}
controls={(h,i,j,c,s):set(row) for h,i,j,c,s,row in obj['controlRows']}
counts=Counter();hits=[]; trials=[]; modelScope=Counter(); shapesSeen={}
def axis_options(a,u):
    d,n,ks,o,e=a
    k=(ks[d],ks[n]); intervals={'knot':k,'original':o,'extended':e}
    out=defaultdict(set)
    if k[0]<=u<=k[1]:
        out[(F(1),F(0),u)].add('identity')
    for (i,s),(j,t) in product(intervals.items(),repeat=2):
        if s==t or i==j or not s[0]<=u<=s[1] or not k[0]<=t[0]<t[1]<=k[1]:continue
        m=(t[1]-t[0])/(s[1]-s[0])
        b=t[0]-s[0]*m
        v=m*u+b
        assert m>0 and t[0]<=v<=t[1] and k[0]<=v<=k[1]
        out[m,b,v].add(i+'->'+j)
    return out

for f in json.load(sys.stdin):
    k=(f['h'][:8],f['stream'],f['frame']); shapes={i:make(x) for i,x in f['shapes']}
    for c in f['curves']:
        z,g,peers,a,b,n,sd,ed,slots,cause=scope.pop((*k,c['id']))
        assert (sd,ed)==(f['streamDigest'],f['expandedDigest']) and (z,g,peers,a,b,n)==(c['chartId'],c['dataId'],c['support'],*c['data'][:2],c['count'])
        assert c['kind']==4 and b-a==32*n
        xyz,uv=bits(c['chart']),bits(c['data'])
        assert len(xyz)==3*n and len(uv)==4*n
        obs=[tuple(xyz[3*r:3*r+3]) for r in range(n)]; coord=[tuple(map(num,r)) for r in obs]
        for s in slots:
            i,kind=peers[s]
            if kind!='B_SURFACE':continue
            counts[cause+' support uses']+=1
            error,shape=shapes[i]
            if error:
                counts[cause+' '+error]+=n
                assert cause!='control';continue
            A,grid=shape
            canonical=tuple((d,N,K,(K[d],K[N]),(K[d],K[N])) for d,N,K,_,_ in A)
            kshape=(canonical,grid)
            sig=tuple(len({orig,ext,(kn[d],kn[n])})for d,n,kn,orig,ext in A)
            shapesSeen[(*k,i)]=sig
            explained=defaultdict(set); originalOutside=[]
            for row in range(n):
                if cause=='control' and row not in controls[(*k,c['id'],s)]:continue
                X=coord[row]; raw=obs[row]; assert all(v is not None for v in X)
                uv0=tuple(map(num,uv[4*row+2*s:4*row+2*s+2]))
                if any(v is None for v in uv0):
                    counts[cause+' literal null parameter']+=1;continue
                inside=all(locate(a,v) is not None for a,v in zip(A,uv0))
                if cause=='control':
                    assert inside
                    y=evalp(shape,*uv0)
                    assert y==evalp(shape,*uv0,alternate=True)==direct(shape,*uv0)
                    assert classify(y,X,raw)=='rounded'
                    assert all(cell(x,w)for x,w in zip(y,raw))
                    counts['control same-row identities reproduced']+=1
                    continue
                if inside:
                    counts[cause+' already in admitted domain']+=1;continue
                counts[cause+' outside rows tested']+=1
                originalOutside.append(row)
                mods=[axis_options(a,v)for a,v in zip(A,uv0)]
                # Keep an identity in the canonical domain separate from actual
                # reparameterizations; no extrapolation into uncharted knots.
                tests=Counter(); accepted=[]
                for (u,lu),(v,lv) in product(*(m.items()for m in mods)):
                    ident=(u[:2]==(1,0) and v[:2]==(1,0))
                    tag='canonical identity' if ident else 'declared nonidentity'
                    tests[tag]+=1;modelScope[tag]+=1
                    y=evalp(kshape,u[2],v[2])
                    assert y is not None and y==evalp(kshape,u[2],v[2],alternate=True)==direct(kshape,u[2],v[2])
                    label=classify(y,X,raw)
                    nonmatching=[] if label=='exact' else [j for j,v in enumerate(y) if not cell(v,raw[j])]
                    trials.append([*k,c['id'],i,s,row,sorted(lu),sorted(lv),tag,label,nonmatching])
                    if label=='miss':assert nonmatching
                    if label not in ('exact','rounded'):
                        counts[cause+' '+tag+' miss']+=1;continue
                    if label=='rounded':assert all(cell(x,w)for x,w in zip(y,raw))
                    accepted.append([sorted(lu),sorted(lv),label,tag])
                    counts[cause+' '+tag+' '+label]+=1
                    if not ident:explained[tuple(map(frozenset,(lu,lv)))].add(row)
                if not tests:counts[cause+' outside rows with no admitted transform']+=1
                if tests['declared nonidentity']:counts[cause+' outside rows with nonidentity candidate']+=1
                if len(accepted)>1:counts[cause+' several maps fit']+=1
                if accepted:hits.append([*k,c['id'],s,row,accepted])
            for model,rows in explained.items():
                if len(rows)>=2 and len(rows)==len(originalOutside):
                    counts[cause+' bounded consistent model candidate']+=1
assert not scope and counts['control same-row identities reproduced']==39
print(json.dumps({'counts':counts,'modelComparisons':modelScope,'declaredIntervalCardinalityByAxis':[
    [*k,v] for k,v in sorted(shapesSeen.items())],'trials':trials,'hits':hits},sort_keys=True,separators=(',',':')))
