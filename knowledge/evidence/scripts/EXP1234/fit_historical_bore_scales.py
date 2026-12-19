"""Fit a chord-error scale from source-only feature envelopes, then score the holdout."""
from collections import Counter,defaultdict
from math import cos,inf,isfinite,pi
from pathlib import Path
import json,sys


def key(r):
    return r['part'],r['partition'],r['body'],r['writer']


def measures(r):
    m={'nativeRadius':r['radiusMetres'],'nativeDepth':r['depthMetres']}
    for scope in ('ring','primaryOwner','primaryBody'):
        for read in ('vertex','boundary'):
            x=r[scope].get(read)
            if x:m[scope+'/'+read]=x
    if h:=r['historical']:
        for scope in ('firstOwner','firstBody','earlierBody'):
            for read in ('vertex','boundary'):
                x=h[scope].get(read)
                if x:m[scope+'/'+read]=x
        for read in ('vertex','boundary'):
            x=h['firstBody'].get(read)
            y=h['earlierBody'].get(read)
            if x and y and abs(x-y)>1e-9:
                m['bodyDiagonalChange/'+read]=abs(x-y)
    return m


def interval(face,n):
    if any(observed<n for radius,observed,s in face):return None
    left=max(radius*(1-cos(pi/observed))/s for radius,observed,s in face)
    right=min(radius*(1-cos(pi/(observed-1)))/s if observed>n else inf for radius,observed,s in face)
    if left<right:return left,right
    return None


def fit(R):
    train=[(k,v)for k,v in R.items()if int(k[0][0],16)<8]
    test=[(k,v)for k,v in R.items()if int(k[0][0],16)>=8]
    points=sorted(set(a for _,r in train for a,z in r))
    if not points:return dict(train=len(train),holdout=len(test),trainFeasible=sum(bool(r)for _,r in train),holdoutFeasible=sum(bool(r)for _,r in test),trainMatches=0,holdoutMatches=0,factor=None)
    best,scale=max(((sum(any(a<=x<z for a,z in r)for _,r in train),x)for x in points),key=lambda v:(v[0],-v[1]))
    return dict(train=len(train),holdout=len(test),trainFeasible=sum(bool(r)for _,r in train),
                holdoutFeasible=sum(bool(r)for _,r in test),trainMatches=best,
                holdoutMatches=sum(any(a<=scale<z for a,z in r)for _,r in test),factor=scale)


def run(native,prior,out):
    by={}
    for r in json.loads(native.read_bytes())['rows']:
        k=key(r)+(r['face'],)
        assert k not in by
        by[k]=r
    P=defaultdict(dict)
    C=Counter()
    for r in json.loads(prior.read_bytes())['cases']:
        k=key(r)
        group=[]
        for radius,n,_,face,h in r['shape']:
            q=by.get(k+(face,))
            if q is None:
                C['missing']+=1
                break
            assert q['n']==n and abs(q['radiusMetres']-radius)<=1e-9
            group.append((radius,n,measures(q)))
        if len(group)!=len(r['shape']):continue
        C['fullGroups']+=1
        C['faces']+=len(group)
        names=set.intersection(*(set(q[2])for q in group))
        for m in names:
            B=[(a,n,v[m])for a,n,v in group]
            assert all(isfinite(v)and v>0 for _,_,v in B)
            P[m][k]=[q for n in (12,24)if (q:=interval(B,n))is not None]
        P['baselineSavedDiagonal'][k]=[(a/r['source']['diagonalMetres'],z/r['source']['diagonalMetres'])
            for mode,n,a,z in r['intervals']if mode==1 and n in (12,24) and z>a]if (r['source'] or {}).get('diagonalMetres')else []
        P['baselineRawTolerance'][k]=[(a,z)for mode,n,a,z in r['intervals']if mode==1 and n in (12,24) and z>a]
    outrows=[]
    for k,V in sorted(P.items()):
        if k in ('baselineSavedDiagonal','baselineRawTolerance'):continue
        # Compare the same train/holdout parts for every alternative.
        B={x:P['baselineSavedDiagonal'][x]for x in V if P['baselineSavedDiagonal'].get(x)}
        R={x:V[x]for x in B}
        if R:outrows.append(dict(scale=k,source=fit(R),savedDiagonalOnSameParts=fit(B),rawToleranceOnSameParts=fit({x:P['baselineRawTolerance'][x]for x in R})))
    out.write_text(json.dumps(dict(counts=C,scales=outrows),indent=1,sort_keys=True)+'\n')
    for r in outrows:
        l=r['source'];b=r['savedDiagonalOnSameParts']
        print(r['scale'],l['trainMatches'],l['train'],l['holdoutMatches'],l['holdout'],l['holdoutFeasible'],'baseline',b['holdoutMatches'],b['holdout'])


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
