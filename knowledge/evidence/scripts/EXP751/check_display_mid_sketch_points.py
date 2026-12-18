from bisect import bisect_right
from collections import Counter,defaultdict
from pathlib import Path
import json,math,struct,sys

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,203)]
from arrays import inputs, arrays
from feature_nodes import candidates, features_tag, xml

W=defaultdict(list)
for d,i,c,a,r,end,nonax,*_ in json.loads(Path(sys.argv[3]).read_text())['rows']:
    W[d,i].append([c,a,r,end,nonax])
C=Counter();out=[];fields=[]
T=1e-9
def dist(a,b):return math.dist(a,b)
def finite(q):return all(math.isfinite(x) and (x==0 or 1e-250<=abs(x)<=1e3) for x in q)

for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
    d=f['sha'][:8]
    if d not in {x[0] for x in W}:
        continue
    kw=next((q for q in f['streams'] if q['type'] in ('KeyWords','KeyWords__ZLB')),None)
    names={(int(n.get('id')),n.get('Name')):n.tag for n in xml(kw) if n.get('id') and n.get('Name')}
    for s in f['streams']:
        i,b=s['id'],s['data']
        picks=W.pop((d,i),[])
        if not picks:continue
        nodes=sorted((a,k) for a,_,k,n in candidates(b, features_tag(b)) if (k,n) in names)
        starts=[p for p,_ in nodes]
        def owner(p):
            j=bisect_right(starts,p)-1
            return nodes[j][1] if j>=0 else None
        geo=defaultdict(list)
        for a,z,points,lines,arcs,decl in arrays(b,f['version']):
            j=owner(a)
            if j is None:continue
            xy=[struct.unpack_from('<2d',b,q[3]+2)+(0.,) for q in points]
            if not all(finite(v) for v in xy):continue
            geo[j].append((a,xy,lines,arcs))
        for c,a,p,z,nonax in picks:
            if struct.unpack_from('<d',b,a+48)[0]!=-1:
                raise ValueError('unverified fixed display word')
            C['fixedMinusOne']+=1
            fields.append([d,i,a+48,a+56,'parameterDisplayMid.minusOneF64Unknown'])
            V=struct.unpack_from('<3d',b,a)
            a0,a1,b0,b1=struct.unpack_from('<3d',b,a+56),struct.unpack_from('<3d',b,a+80),struct.unpack_from('<3d',b,a+104),struct.unpack_from('<3d',b,a+128)
            if not all(finite(q) for q in (a0,a1,b0,b1)):
                C['otherPayload']+=1
                continue
            C['validPointView']+=1
            eq=b[a+56:a+80]==b[a+80:a+104] and b[a+104:a+128]==b[a+128:a+152]
            delta=dist(a0,b0)
            if delta<=T:
                C['degeneratePointPair']+=1
                continue
            k=owner(a)
            C['nondegenerate']+=1
            C['nondegenerateBothDuplicated']+=eq
            U=tuple((x-y)/delta for x,y in zip(b0,a0))
            dot=sum(x*y for x,y in zip(U,V))
            tests=(abs(dot)<=T,abs(1-abs(dot))<=T,abs(U[2])<=T)
            for name,res in zip(('directionOrthogonal','directionParallel','differenceInXY'),tests):
                C[name]+=res
                C[name+'Duplicate']+=res and eq
            coords=[]
            byClass=Counter()
            controls={}

            for j, xy, lines, arcs in geo.get(k,[]):
                if j>=a:continue
                L=[m for m,x in enumerate(xy) if dist(x,a0)<=T]
                R=[m for m,x in enumerate(xy) if dist(x,b0)<=T]
                for shift in (-4,-2,2,4):
                    u,v=struct.unpack_from('<3d',b,a+56+shift),struct.unpack_from('<3d',b,a+104+shift)
                    if not all(finite(q) for q in (u,v)) or dist(u,v)<=T:
                        continue
                    controls[shift]=controls.get(shift,False) or (any(dist(u,x)<=T for x in xy) and any(dist(v,x)<=T for x in xy))
                controls['translated']=controls.get('translated',False) or (any(dist((a0[0]+1e-6,*a0[1:]),q)<=T for q in xy) and any(dist((b0[0]+1e-6,*b0[1:]),q)<=T for q in xy))
                if not L or not R:continue
                endpoints=sorted((q[1],*struct.unpack_from('<HH',b,q[3])) for q in lines+arcs)
                matched=[p1 for p1,u,v in endpoints if (u in L and v in R) or (u in R and v in L)]
                byClass['line']+=sum(q[1] in matched for q in lines)
                byClass['arc']+=sum(q[1] in matched for q in arcs)
                coords.append([j,L,R,matched])
            if k in geo:C['sameFeatureSketchAvailable']+=1
            for shift,hit in controls.items(): C['control'+str(shift)]+=hit
            if coords:
                fields.extend([[d,i,a+56,a+80,'parameterDisplayMid.savedSketchPoint'],
                               [d,i,a+104,a+128,'parameterDisplayMid.savedSketchPoint']])
                C['bothPointsInSameFeatureSketch']+=1
                C['bothPointsInSameFeatureSketchAndCopies']+=eq
                C['oneSketchJoin']+=len(coords)==1
                C['selectsSameSketchSegment']+=any(q[-1] for q in coords)
                nseg=sum(len(q[-1]) for q in coords)
                C['uniqueSketchSegment']+=nseg==1
                C['uniqueLine']+=nseg==1 and byClass['line']==1
                C['uniqueArc']+=nseg==1 and byClass['arc']==1
                C['orthogonalUniqueSegment']+=nseg==1 and tests[0]
                C['twoCopiesUniqueSegment']+=nseg==1 and eq
                C['selectedDifferentShift']+=any(controls.values())
            out.append([d,i,c,a,p,z,k,eq,*tests,coords,sorted((str(k),v) for k,v in controls.items()),sorted(byClass.items())])
assert not W
print(json.dumps(dict(counts=C,rows=sorted(out),fields=sorted(fields)),indent=2,sort_keys=True))
