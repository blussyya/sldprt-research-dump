from collections import Counter
from pathlib import Path
import json,math,struct,sys

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,225)]
from arrays import inputs
from placements import planes

tag=b'\xff\xff\x01\x00\x13\x00moFixedRefPlnData_c'
I=(1.,0.,0.,0.,1.,0.,0.,0.,1.)
C=Counter()
out=[]
fields=[]
seen=set()

def near(a,b):
    return math.dist(a,b)<=1e-12
def dot(a,b):
    return sum(x*y for x,y in zip(a,b))
def values(data,p):
    o=struct.unpack_from('<3d',data,p)
    n=struct.unpack_from('<3d',data,p+24)
    f=data[p+48]
    if f not in (0,1):
        return None
    m=struct.unpack_from('<9d',data,p+49) if f else I
    z=p+49+72*f
    v=struct.unpack_from('<3d',data,z)
    if not all(math.isfinite(x) for x in (*o,*n,*m,*v)):
        return None
    R=[m[i:i+3] for i in (0,3,6)]
    Q=[m[i::3] for i in (0,1,2)]
    err=max(abs(dot(R[i],R[j])-float(i==j)) for i in range(3) for j in range(3))
    det=dot(R[0],(R[1][1]*R[2][2]-R[1][2]*R[2][1], R[1][2]*R[2][0]-R[1][0]*R[2][2], R[1][0]*R[2][1]-R[1][1]*R[2][0]))
    if err>1e-12 or abs(det-1)>1e-12 or abs(math.hypot(*n)-1)>1e-12:
        return None
    return o,n,f,R,Q,v,z+24

for f in inputs(*map(Path,sys.argv[1:3])):
    d,c=f['sha'],f['version']
    if d in seen:
        continue
    seen.add(d)
    S={s['name']:s for s in f['streams']}
    for s in f['streams']:
        if s['type']!='Config-N-ResolvedFeatures':
            continue
        b=s['data']; k=0
        while (a:=b.find(tag,k))>=0:
            p=a+len(tag);k=p
            C['literalTags']+=1
            v=values(b,p)
            if v is None:
                C['invalidPoses']+=1
                continue
            o,n,flag,R,Q,dst,end=v
            C['validPoses']+=1
            C['rotation.'+str(flag)]+=1
            C['code.'+str(c)]+=1
            mask=[]
            for axes,rt in ((R,'row'),(Q,'column')):
                for j,t in enumerate(axes):
                    for sign, k0 in ((1,'+'),(-1,'-')):
                        if near(n,[sign*x for x in t]):
                            C['normal.'+rt+k0+str(j)]+=1
                for sign,name in ((1,'+'),(-1,'-')):
                    x=[sign*dot(v,o) for v in axes]
                    if near(x,dst):
                        mask.append(rt+name)
                        C['translation.'+rt+name]+=1
                        C['translationNonzero.'+rt+name]+=math.hypot(*dst)>1e-12
            ctrl=[j for j in (-2,2) if values(b,p+j)]
            C['shiftedValid']+=len(ctrl)
            related=[]
            lw=S.get(s['name'].replace('-ResolvedFeatures','-LWDATA'))
            if lw:
                try:M=planes(lw,c)
                except (AssertionError,UnicodeError,IndexError,ValueError,struct.error):M={}
                m=tuple(x for axis in R for x in axis)
                same=[j for j,(x,y,v,w) in M.items() if near(x,o) and near(y,n) and near(v,m) and near(w,dst)]
                C['exactGeometrySameNamedPlanes']+=len(same)
                related=same
            gap=68 if c<=6000 else 70 if c<=11000 else 76
            t=end+gap
            raw=b[p+48:end]
            duplicate=b[t:t+len(raw)]==raw
            hasScale=b[t+len(raw):t+len(raw)+8]==struct.pack('<d',1.0)
            C['repeatedFrame']+=duplicate and hasScale
            C['shiftedCopyControl']+=any(
                b[t+shift:t+shift+len(raw)]==raw and b[t+shift+len(raw):t+shift+len(raw)+8]==struct.pack('<d',1.0)
                for shift in (-2,2))
            assert near(Q[2],n) and near([-dot(q,o) for q in Q],dst)
            F=[(a,p,'literalClass'),(p,p+24,'origin'),(p+24,p+48,'normal'),(p+48,p+49,'rotationFlag')]
            if flag:
                F.append((p+49,end-24,'rotation'))
            F.append((end-24,end,'translation'))
            fields.extend([d[:8],s['id'],u,v,'fixedPlane.'+label] for u,v,label in F)
            out.append([d[:8],s['id'],c,a,p,end,flag,len(related),t if duplicate and hasScale else None,mask])
print(json.dumps({'counts':C,'rows':sorted(out),'fields':sorted(fields)},indent=2,sort_keys=True))
