"""Intersect the circle-chord error intervals instead of fitting each face separately."""
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import re
import struct
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183,949)]
from arrays import inputs
from read_reference_plane_box import TAG,TOL,check

EDGE=1e-15
MINIMA=(3,6,8,10,12,14,16,18,20,24)
STEP=(1,2,4)
FACTORS=(.025,.05)

def sagitta(radius,n):
    return 2*radius*math.sin(math.pi/(2*n))**2

def bounds(group,minimum,stride):
    if any(n<minimum or n%stride and n!=minimum for _,n,*_ in group):
        return None
    lower=max((sagitta(r,n) for r,n,*_ in group if not(n==minimum and n%stride)),default=0.)
    upper=min((sagitta(r,n-stride) for r,n,*_ in group if n>minimum),default=math.inf)
    return lower,upper

def approximate_count(radius,deflection,minimum,stride):
    alpha=2*math.asin(math.sqrt(min(1.,max(0.,deflection/(2*radius)))))
    return max(minimum, stride*math.ceil(math.pi/(stride*alpha)-1e-10))

def main(root,maps,scope):
    W=defaultdict(lambda: defaultdict(list))
    for q in json.load(scope.open())['rows']:
        if not q['pass']:continue
        W[q['h']][q['partition'],q['body'],q['writer']].append((q['radiusMetres'],q['n'],q['displayIndex'],q['face'],q['heightMetres']))
    cases=[]
    C=Counter()
    T=defaultdict(Counter)
    for f in inputs(root,maps):
        h=f['sha'][:8]
        terms=W.pop(h,{})
        if not terms:continue
        B={}
        for s in f['streams']:
            if s['type']!='Config-N':continue
            b=s['data']; options=set()
            for hit in re.finditer(re.escape(TAG),b):
                at=hit.end()
                v=check(b,at)
                if v and v[0]>0 and max(v[1:3])<=TOL:
                    options.add((v[0],struct.unpack_from('<I',b,at+16)[0]))
            if len(options)==1:B[s['name']]=next(iter(options))
        for (name,body,writer),group in terms.items():
            if len({q[1]for q in group})<=1:continue
            C['mixedBodies']+=1
            C['mixedFaces']+=len(group)
            key=name.removesuffix('-Partition')
            if name.endswith('/Partition')or name=='Partition':
                key=name.rsplit('/',1)[0]+'/Config-0' if '/'in name else 'Config-0'
            candidate=B.get(key)
            source=None if candidate is None else {'diagonalMetres':candidate[0],'nearBoxWord':candidate[1]}
            allBounds=[]
            fits=[]
            for m in STEP:
                for n0 in MINIMA:
                    if n0 % m:continue
                    v=bounds(group,n0,m)
                    if v is None:continue
                    lo,hi=v
                    if math.isinf(hi):continue
                    allBounds.append([m,n0,lo,hi])
                    if hi-lo>EDGE:
                        fits.append([m,n0,hi-lo])
                        T[m,n0]['bodiesWithTolerance']+=1
                    elif abs(lo-hi)<=EDGE:
                        T[m,n0]['boundaryOnly']+=1
                    if candidate:
                        D,w=candidate
                        for f0 in FACTORS:
                            vals=[q for q in range(1,106)
                                  if all(approximate_count(r,f0*D/(6+1.6*q),n0,m)==n for r,n,*_ in group)]
                            row=T[m,n0]
                            row['field:'+str(f0)]+=bool(vals)
                            row['savedWord:'+str(f0)]+=w in vals
            C['anyTolerance']+=bool(fits)
            C['hasSourceBox']+=source is not None
            cases.append(dict(part=h,partition=name,body=body,writer=writer,
                              shape=group,source=source,intervals=allBounds,feasible=fits))
    assert not W
    intervals=defaultdict(list)
    for q in cases:
        valid=[(n,lo,hi)for m,n,lo,hi in q['intervals']if m==1 and n in (12,24) and hi-lo>EDGE]
        C['floor12or24']+=bool(valid)
        if not valid:continue
        intervals['absolute'].append([(lo,hi)for n,lo,hi in valid])
        if q['source']:
            D=q['source']['diagonalMetres']
            intervals['scaled'].append([(lo/D,hi/D)for n,lo,hi in valid])
    common={}
    for name,groups in intervals.items():
        # For interval membership the score can rise only at a lower bound.
        starts=sorted({lo for group in groups for lo,_ in group})
        best=max((sum(any(lo<=x<hi for lo,hi in group) for group in groups),x)for x in starts)
        common[name]=dict(compared=len(groups),bestCount=best[0],oneExampleTolerance=best[1])
    result=dict(counts=C,models=[[m,n,v]for (m,n),v in sorted(T.items())],common=common,cases=cases)
    print(json.dumps(result,indent=1,sort_keys=True))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
