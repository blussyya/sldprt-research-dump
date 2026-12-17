"""EXP-461. Check a type-26 point against the two tangents of its saved arc."""
from pathlib import Path
import json,math,struct,sys
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/'EXP424'))
from extended_point_records import inputs,broad,arrays,recover,first_broad,u16,u32

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))

def normalized_dot(a,b):
    return abs(dot(a,b))/(math.hypot(*a)*math.hypot(*b))

def check(root,maps):
    for f in inputs(root,maps):
        c=f['version']
        if c!=15000:
            continue
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            base=list(arrays(b,c))
            virtual,_=recover(b,c,base)
            prior={(a,z) for a,z,*_ in base}
            prior.update((r[0],r[1]) for r,*_ in virtual)
            prior.update((a,z) for a,z,*_ in first_broad(b,c))
            for a,z,pts,(lines,arcs) in broad(b,c):
                targets=[(i,r) for i,r in enumerate(pts) if r[0]=='x' and u16(b,r[3])==26]
                if not targets or (a,z) in prior:
                    continue
                xy=[struct.unpack_from('<2d',b,r[3]+2) for r in pts]
                counts=dict(points=len(pts),lines=len(lines),arcs=len(arcs),active=0,masked=0,
                            activeOutsideSlots=0,maskedOutsideSlots=0,activeArcRadii=0)
                slots=[]
                for kind,group in [('line',lines),('arc',arcs)]:
                    for i,r in enumerate(group):
                        x,y=struct.unpack_from('<2H',b,r[3])
                        o=u16(b,r[2]) if kind=='arc' else 0
                        flag=u32(b,r[4])
                        active=not flag&1
                        k='active' if active else 'masked'
                        counts[k]+=1
                        if max(x,y,o)>=len(pts):
                            counts[k+'OutsideSlots']+=1
                            slots.append([kind,i,x,y,o,flag])
                        elif active and kind=='arc':
                            counts['activeArcRadii']+=abs(math.dist(xy[x],xy[o])-math.dist(xy[y],xy[o]))<=1e-9
                tests=[]
                for i,r in targets:
                    ex=struct.unpack_from('<4d',b,r[1]+106)
                    endpoints={ex[:2],ex[2:]}
                    candidates=[]
                    for arc in arcs:
                        if u32(b,arc[4])&1:
                            continue
                        x,y=struct.unpack_from('<2H',b,arc[3])
                        o=u16(b,arc[2])
                        if max(x,y,o)>=len(pts) or endpoints!={xy[x],xy[y]}:
                            continue
                        A,B,O,X=xy[x],xy[y],xy[o],xy[i]
                        candidates.append(dict(slots=[x,y,o],radius=math.dist(A,O),
                          tangents=[normalized_dot(sub(A,O),sub(X,A)),normalized_dot(sub(B,O),sub(X,B))],
                          radiusRatio=math.dist(X,O)/math.dist(A,O)))
                    tests.append(dict(slot=i,use=u16(b,r[3]+20),offset=r[1],candidates=candidates))
                yield dict(sha=f['sha'],code=c,stream=s['id'],start=a,end=z,counts=counts,
                           archivedSlots=slots,extended=tests)

if __name__=='__main__':
    for row in check(*map(Path,sys.argv[1:])):
        print(json.dumps(row,sort_keys=True,separators=(',',':')))
