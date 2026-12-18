"""EXP-833. Check the repeated old sketch frames and their finite source profiles."""
from collections import Counter
import json
import math
from pathlib import Path
import re
import struct
import sys

B=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(B/f'EXP{i}') for i in (183,203,406)]
from arrays import inputs
from broader_sketch_arrays import broad
from feature_nodes import candidates,features_tag,xml

PAIR=re.compile(re.escape(bytes.fromhex('fcfffffffcffffff')))
SHA='0739c559259803a1fcaa83be72e5af51e634eb228517e153e2df73b5eb48c61b'
T=1e-9
EXPECTED={490366:411,1110748:928,1151246:1455,1193215:935}


def vector(b,p,n):
    return struct.unpack_from(f'<{n}d',b,p)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def frame(b,p):
    if p<49 or p+263>len(b) or b[p-1]!=1 or b[p+166]!=1 or b[p:p+96]!=b[p+167:p+263]:
        return None
    ON=vector(b,p-49,6)
    M=vector(b,p,9)
    T0=vector(b,p+72,3)
    if not all(math.isfinite(v) and abs(v)<=1.0000001 for v in (*ON,*M,*T0)):
        return None
    V=[M[j:j+3] for j in (0,3,6)]
    if max(abs(dot(V[i],V[j])-(i==j)) for i in range(3) for j in range(3))>1e-10:
        return None
    if ON[3:]!=tuple(v[-1] for v in V) or ON[:3]!=tuple(-dot(v,T0) for v in V):
        return None
    return V,T0,ON[:3],ON[3:]


def checked_profile(f,s,p,E):
    b=s['data']
    M,T0,O,N=E
    a=max((q for q in broad(b,f['version']) if q[1]<p),key=lambda q:q[1])
    kw=next(q for q in f['streams'] if q['type'] in ('KeyWords','KeyWords__ZLB'))
    names={(int(x.get('id')),x.get('Name')):x.tag for x in xml(kw) if x.get('id') and x.get('Name')}
    F=[(at,i,names[i,k]) for at,z,i,k in candidates(b,features_tag(b)) if (i,k) in names]
    at,i,typ=max(q for q in F if q[0]<p)
    assert i==EXPECTED[p] and typ=='Sketch' and at<a[0] and a[1]<p
    assert f['sha']==SHA and s['id']==7 and f['version']==8000 and len(a[2])==15 and len(a[3][0])==12
    XY=[vector(b,j[3]+2,2) for j in a[2]]
    L=[]
    for row in a[3][0]:
        k=struct.unpack_from('<I',b,row[1])[0]
        u,v,flag=struct.unpack_from('<3H',b,row[3])
        if k in (1,10,3,11):
            assert flag==1
            L.append((k,u,v))
    assert L==[(1,0,1),(10,1,6),(3,6,2),(11,2,0)]
    assert XY[0]==(0.,0.) and max(abs(XY[j][0]) for j in (0,1))<T
    assert max(abs(XY[0][1]-XY[2][1]),abs(XY[1][1]-XY[6][1]),abs(XY[2][0]-XY[6][0]))<T
    assert min(XY[1][1],XY[2][0])>0
    for p0 in (p-2,p+2):
        assert frame(b,p0) is None

    def world(q):
        return tuple(dot(v,[x-y for x,y in zip((*q,0.),T0)]) for v in M)

    S=[world(XY[j]) for j in (0,1,2,6,13,14)]
    assert S[0]==O
    assert math.dist([-x for x in S[0]],S[0])>T
    return dict(owner=i,offset=p,pointSpans=[a[0],a[1]],axisSlots=[0,1,13,14],
                radiusSlots=[2,6],world=S,normal=N,uv=XY,radius=XY[2][0],length=XY[1][1])


def run(root,maps,mode,dest):
    files=set()
    streams=0
    rows,fields,profiles=[],[],[]
    for f in inputs(root,maps):
        d,c=f['sha'],f['version']
        if d in files:
            continue
        files.add(d)
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            streams+=1
            b=s['data']
            i=s['id']
            for m in PAIR.finditer(b):
                p=m.start()-143
                E=frame(b,p)
                if E is None:
                    continue
                rows.append([d[:8],c,i,p])
                if mode!='original':
                    continue
                for a,z,k in ((p-49,p-25,'originMetres'),(p-25,p-1,'unitNormal'),(p-1,p,'rotationFlag'),
                              (p,p+72,'rotation'),(p+72,p+96,'inverseOriginMetres'),
                              (p+166,p+167,'copiedFlag'),(p+167,p+239,'copiedRotation'),
                              (p+239,p+263,'copiedInverseOriginMetres')):
                    fields.append([d[:8],i,a,z,'repeatedLegacyFrame.'+k])
                if d==SHA:
                    profiles.append(checked_profile(f,s,p,E))
    checks=dict(files=len(files),streams=streams,rows=sorted(rows),
                byCode=Counter(q[1] for q in rows),affectedFiles=len({q[0] for q in rows}))
    if mode=='original':
        assert len(rows)==12 and sorted(q['offset'] for q in profiles)==sorted(EXPECTED)
        slots=[j for j in range(15) if len({p['uv'][j] for p in profiles})==1]
        assert slots==[0,3,4,5,7,8,9,10,11,12,13,14]
        checks['identicalLocalSlots']=slots
        checks.update(fields=sorted(fields),profiles=profiles)
    if str(dest)=='-':
        assert mode=='original'
        for q in profiles:
            del q['uv']
        print(json.dumps(dict(file=SHA,stream=7,cases=profiles),separators=(',',':')))
    else:
        for q in profiles:
            del q['world'],q['normal'],q['uv']
        dest.write_text(json.dumps(checks,separators=(',',':'),sort_keys=True)+'\n')


if __name__=='__main__':
    r,m,mode,d=sys.argv[1:]
    run(Path(r),Path(m),mode,Path(d))
