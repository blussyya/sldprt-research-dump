"""EXP-806. Read the counted placement groups before the next feature."""
from collections import Counter
import json
import math
import struct
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{i}') for i in (183,203,790)]
from feature_nodes import candidates,features_tag,inputs,xml
from verify_template_radii import read_parameter,tag

GROUP=struct.Struct('<II')
ROW=struct.Struct('<IB4dB')
PART='daa6e9e9'
T=1e-9


def u32(b,p):
    return struct.unpack_from('<I',b,p)[0]


def read(b,a,limit):
    n=u32(b,a)
    if not 1<=n<=1000:
        return None
    p=a+4
    rows=[]
    for g in range(1,n+1):
        if p+8>limit:
            return None
        ident,m=GROUP.unpack_from(b,p)
        if ident!=g or not 1<=m<=1000 or p+8+38*m>limit:
            return None
        q=p+8
        for j in range(1,m+1):
            at=q+38*(j-1)
            ord,flag,x,y,z,s,end=ROW.unpack_from(b,at)
            if ord!=j or (flag,z,s,end)!=(0,0.,1.,0):
                return None
            if not all(math.isfinite(v) and abs(v)<1000 for v in (x,y)):
                return None
        rows.append((p,ident,m))
        p=q+38*m
    if b[p:limit]!=bytes.fromhex('0100000000'):
        return None
    return p,rows


def main(root,maps,dest):
    f=next(f for f in inputs(root,maps) if f['sha'][:8]==PART)
    s=next(s for s in f['streams'] if s['id']==10)
    assert f['version']==19000 and s['type']=='Config-N-ResolvedFeatures'
    b=s['data']
    kw=next(s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB'))
    ids={(int(x.get('id')),x.get('Name')) for x in xml(kw) if x.get('id') and x.get('Name')}
    a=b.index(tag('moAPattern_c'))+len(tag('moAPattern_c'))
    z=b.index(tag('moDelFace_c'),a)
    nodes=list(candidates(b,features_tag(b)))
    assert [(p,i) for p,q,i,name in nodes if a<=p<=z+len(tag('moDelFace_c')) and (i,name) in ids]==[
        (a,371),(z+len(tag('moDelFace_c')),373)]
    tuples=[(q,read(b,q,z)) for q in range(max(z-12000,a),z-100) if 1<=u32(b,q)<=1000]
    (at,(end,G)),=[(q,v) for q,v in tuples if v and len(v[1])>2]
    assert at==150812 and end==157290 and len(G)==35
    assert all(read(b,at+j,z) is None for j in (-2,2))
    seed=a+2245
    assert u32(b,seed-4)==1 and b[seed-26:seed-22]==bytes.fromhex('fffeff00')
    sx,sy,sz=struct.unpack_from('<3d',b,seed)
    assert all(math.isfinite(v) for v in (sx,sy,sz)) and sz>0
    params=[]
    for n in ('D1','D2','D3'):
        q=b.index(bytes.fromhex('fffeff02')+n.encode('utf-16-le'),seed,at)-2
        params.append(read_parameter(b,q,n))
    (pitchAt,pitch),(angAt,angle),(radAt,radius)=params
    assert pitch>0 and 0<angle<math.pi/2 and radius>0
    X=pitch*math.sin(angle);Y=pitch*math.cos(angle)
    members=[]
    fields=[]
    def add(p,q,k): fields.append([f['sha'][:8],s['id'],p,q,'patternPlacement.'+k])
    add(seed,seed+24,'seedCentreMetres')
    add(at,at+4,'groupCount')
    error=(0.,0.)
    for p,g,n in G:
        add(p,p+4,'groupOrdinal')
        add(p+4,p+8,'memberCount')
        for j in range(1,n+1):
            q=p+8+38*(j-1)
            _,_,x,y,_,_,_=ROW.unpack_from(b,q)
            i,k=round(x/X),round(y/Y)
            error=max(error[0],abs(x-i*X)),max(error[1],abs(y-k*Y))
            members.append([g,j,q,i,k])
            add(q,q+4,'memberOrdinal')
            add(q+4,q+5,'placementFlagUnknown')
            add(q+5,q+29,'translationMetres')
            add(q+29,q+37,'scale')
            add(q+37,q+38,'memberEndFlagUnknown')
    add(end,end+5,'tableEndUnknown')
    assert len(members)==163 and len({tuple(r[3:5]) for r in members})==163
    assert max(error)<=T and sum(r[3:5]==[0,0] for r in members)==1
    out=dict(part=f['sha'],stream=s['id'],feature=371,seed=seed,pitch=[pitchAt,pitch],
             angle=[angAt,angle],radius=[radAt,radius],table=[at,end],nextDeclaration=z,
             groups=G,members=members,groupSizes=Counter(r[2] for r in G),
             maxLatticeResidualMetres=error,fields=sorted(fields))
    dest.write_text(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
