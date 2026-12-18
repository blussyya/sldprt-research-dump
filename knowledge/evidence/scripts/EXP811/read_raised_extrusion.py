"""EXP-811. Read the raised stops on the code-18000 plate."""
import json,math,struct,sys
from collections import defaultdict
from pathlib import Path
B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/f'EXP{i}') for i in (183,192,203,213,486,594,790)]
from arrays import arrays
from virtual import recover
from chains import TAIL
from regions import group,R
from verify_template_radii import read_parameter,tag
from extrusion_end_headers import feature_header,CLASS
from feature_nodes import inputs,xml,features_tag,candidates

T=1e-9


def follow(ed,coord):
    graph=defaultdict(list)
    for a,b in ed:
        graph[a].append(b)
        graph[b].append(a)
    open0=sorted(a for a,v in graph.items() if len(v)==1)
    assert all(len(v) in (1,2) for v in graph.values())
    assert len(open0) in (0,2)
    if open0:
        a,b=open0
        graph[a].append(b)
        graph[b].append(a)
    first=min(graph);used=[first]
    prev,curr=first,graph[first][0]
    for _ in range(len(graph)):
        if curr==first:break
        used.append(curr)
        prev,curr=curr,next(v for v in graph[curr] if v!=prev)
    assert curr==first and len(used)==len(graph)
    return [coord[i] for i in used],open0


def clip(P,axis,bound,sign):
    def value(q):return sign*(q[axis]-bound)
    out=[]
    for a,b in zip(P,P[1:]+P[:1]):
        u,v=value(a),value(b)
        if u>=-T:out.append(a)
        if (u>=-T)!=(v>=-T) and abs(a[axis]-b[axis])>T:
            w=(bound-a[axis])/(b[axis]-a[axis])
            q=[a[k]+w*(b[k]-a[k]) for k in range(2)]
            q[axis]=bound
            out.append(tuple(q))
    return out


def area(P):
    return sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(P,P[1:]+P[:1]))/2


def inside(Q,P):
    sign=math.copysign(1.,area(P))
    return all(sign*((b[0]-a[0])*(Q[1]-a[1])-(b[1]-a[1])*(Q[0]-a[0]))>=-1e-15
               for a,b in zip(P,P[1:]+P[:1]))


def dist(Q,P):
    if inside(Q,P):return 0.
    ds=[]
    for a,b in zip(P,P[1:]+P[:1]):
        dx,dy=b[0]-a[0],b[1]-a[1]
        n=dx*dx+dy*dy
        if n<=T*T:continue
        t=max(0,min(1,((Q[0]-a[0])*dx+(Q[1]-a[1])*dy)/n))
        ds.append(math.hypot(Q[0]-a[0]-t*dx,Q[1]-a[1]-t*dy))
    return min(ds)


def read(root,maps,K):
    f=next(f for f in inputs(root,maps) if f['sha']==K['part'])
    s=next(s for s in f['streams'] if s['id']==10);b=s['data'];c=f['version']
    assert c==18000 and s['type']=='Config-N-ResolvedFeatures'
    A=list(arrays(b,c));V,_=recover(b,c,A)
    G=next(q for q in A+[r[0] for r in V] if q[0]==47913)
    D=K['depth'][1];baseR=struct.unpack_from('<9d',b,K['plane'][2])
    baseO=struct.unpack_from('<3d',b,K['plane'][3])
    assert baseO==(0.,0.,0.)
    def base_pt(p):
        x,y=struct.unpack_from('<2d',b,p)
        return (baseR[0]*x+baseR[1]*y,baseR[6]*x+baseR[7]*y)
    base=[base_pt(p) for _,k,coords,_ in K['caseRows'] if k=='line' for p in coords]
    circles=[(base_pt(q[0]),math.dist(base_pt(q[0]),base_pt(q[1])))
             for _,k,q,_ in K['caseRows'] if k=='circle']
    assert len(base)==4 and len(circles)==28
    box=[(k,fn(q[k] for q in base),sgn) for k in range(2) for fn,sgn in ((min,1),(max,-1))]
    assert all(any(abs(q[k]-v)<=T for v in (min(x[k] for x in base),max(x[k] for x in base)))
               for q in base for k in range(2))
    p0=b.index(tag('moFaceRefPlnData_c'))+len(tag('moFaceRefPlnData_c'))
    O=struct.unpack_from('<3d',b,p0);N=struct.unpack_from('<3d',b,p0+24)
    assert O==(0.,D,0.) and N==(0.,1.,0.) and b[p0+48]==1
    M=struct.unpack_from('<9d',b,p0+49);P0=struct.unpack_from('<3d',b,p0+121)
    assert max(abs(O[k]+sum(M[3*k+j]*P0[j] for j in range(3))) for k in range(3))<=T
    assert tuple(M[j] for j in (2,5,8))==N
    def wp(r):
        x,y=struct.unpack_from('<2d',b,r[3]+2)
        return (O[0]+M[0]*x+M[1]*y,O[2]+M[6]*x+M[7]*y)
    XY=[wp(r) for r in G[2]]
    L=[(*struct.unpack_from('<II',b,q[1]),struct.unpack_from('<HH',b,q[3]),struct.unpack_from('<I',b,q[4])[0]) for q in G[3]]
    _,_,reuse,_=group(b,b.index(R)-4,c)
    z,regs,_,_=group(b,113479,c,reuse)
    assert len(regs)==29 and b[z:z+30]==bytes(30)
    assert struct.unpack_from('<II',b,z+30)==(24,24)
    key={tuple(sorted(L[d[-1]][0] for d in x[3])):(j,x[3]) for j,x in enumerate(regs)}
    assert len(key)==29
    a=z+38;polygons=[];seen=set();maxOff=0.
    for _ in range(24):
        _,n=struct.unpack_from('<HH',b,a); q=a+4+n*4
        flag,ordinal,k=struct.unpack_from('<HII',b,q);ids=struct.unpack_from(f'<{n}I',b,a+4)
        assert n==4 and flag==1 and k==6 and TAIL.match(b,q+10)
        i,F=key[tuple(sorted(ids))]
        assert i not in seen;seen.add(i)
        src={L[d[-1]][0]:L[d[-1]] for d in F}
        E=[src[id] for id in ids]
        usable=[r[2] for r in E if not r[-1]&1]
        G0,open0=follow(usable,XY)
        assert len(G0)==4 and sum(q[-1]&1 for q in E)==bool(open0)
        distToGuide=None
        if open0:
            marked,=[r for r in E if r[-1]&1]
            u,v=[XY[p] for p in marked[2]]
            dx,dy=v[0]-u[0],v[1]-u[1]
            distToGuide=max(abs(dx*(XY[j][1]-u[1])-dy*(XY[j][0]-u[0]))/math.hypot(dx,dy) for j in open0)
            maxOff=max(maxOff,distToGuide)
        Q=G0
        for w,v,sgn in box:Q=clip(Q,w,v,sgn)
        assert len(Q)>=3 and abs(area(Q))>T*T
        sideNatural=[];sideBoundary=[]
        for u,v in zip(Q,Q[1:]+Q[:1]):
            if math.dist(u,v)<=T:continue
            if any(abs(u[k]-v0)<=T and abs(v[k]-v0)<=T for k,v0,_ in box):sideBoundary.append((u,v))
            else:sideNatural.append((u,v))
        overlaps=[j for j,(c,r) in enumerate(circles) if dist(c,Q)<r-T]
        polygons.append([ordinal,i,G0,Q,open0,distToGuide,sideNatural,sideBoundary,overlaps])
        a=q+60
    assert a==117055
    kw=next(t for t in f['streams'] if t['type'] in ('KeyWords','KeyWords__ZLB'))
    K0={(int(t.get('id')),t.get('Name')):t.tag for t in xml(kw) if t.get('id') and t.get('Name')}
    F=[(p,i,K0[i,n]) for p,_,i,n in candidates(b,features_tag(b)) if (i,n) in K0]
    q=b.index(tag('moICE_c'),a)+len(tag('moICE_c'))
    assert (q,57,'Extrusion') in F
    end=min(p for p,_,_ in F if p>q)
    named=b.index(bytes.fromhex('fffeff02')+'D1'.encode('utf-16-le'),q,end)-2
    at,depth=read_parameter(b,named,'D1')
    assert (at,depth)==(224289,0.001)
    old=b.index(CLASS)+len(CLASS)
    off=b.index(b[old:old+63],q,named)
    assert (old,off)==(45852,223558)
    assert b[off-2:off]==b'\x75\x82'
    assert not any(b.find(b[old:old+63],off+d,named)>=0 for d in (1,2))
    H=feature_header(b,off)
    assert H==(1,0,'shortDimension') and all(feature_header(b,off+d)!=H for d in (-2,2))
    side=b[off+10]
    assert side in (0,1)
    new=D+N[1]*(1 if side==0 else -1)*depth
    spans=[[off-2,off,'raisedExtrusion.endSpecShortTag'],
           [off,off+10,'raisedExtrusion.endSpecLeadUnknown'],
           [off+10,off+11,'raisedExtrusion.reverseDirection'],
           [off+11,off+16,'raisedExtrusion.endSpecMiddleUnknown'],
           [off+16,off+20,'raisedExtrusion.endSpecMode'],
           [off+20,off+24,'raisedExtrusion.endSpecWordUnknown'],
           [off+24,off+26,'raisedExtrusion.dimensionShortTag'],
           [off+26,off+63,'raisedExtrusion.copiedWordsUnknown']]
    spans=[[f['sha'][:8],s['id'],u,v,l] for u,v,l in spans]
    reported=dict(file=f['sha'],stream=s['id'],save=c,sketch=40,feature=57,baseFeature=39,
                  regionRange=[113479,z],counts=[z+30,24,24],chainEnd=a,
                  omitted=sorted(set(range(len(regs)))-seen),active=[(t[0],t[1],len(t[3])) for t in polygons],
                  repairOffsets=[(t[0],t[1],t[4],t[5]) for t in polygons if t[4]],
                  boundaryLoops=sum(bool(t[7]) for t in polygons),boundarySpans=sum(len(t[7]) for t in polygons),
                  innerWalls=sum(len(t[6]) for t in polygons),circleCrossings=sum(bool(t[8]) for t in polygons),
                  facePlane=[p0,p0+24,p0+49,p0+121],endSpec=[old,off,side,H[1]],
                  depth=[at,depth],capLevels=[D,new],fields=spans)
    return reported,dict(file=f['sha'],stream=s['id'],base=base,circles=circles,tip=new,baseTop=D,polygons=polygons)


if __name__=='__main__':
    report,geometry=read(Path(sys.argv[1]),Path(sys.argv[2]),json.loads(Path(sys.argv[3]).read_text()))
    dest=sys.argv[4]
    if dest=='-':
        print(json.dumps(geometry,separators=(',',':')))
    else:
        Path(dest).write_text(json.dumps(report,sort_keys=True,separators=(',',':'))+'\n')
