"""EXP-807. Read the code-6000 fill table and the seed polygon dimensions."""
from collections import Counter
import json
import math
import struct
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{i}') for i in (170,203,790)]
from feature_nodes import candidates,features_tag,inputs,xml
from verify_template_radii import tag

ROW=struct.Struct('<IB4dB')
G=struct.Struct('<II')
END=struct.pack('<IBI',1,0,0)
T=1e-9


def read(b,a):
    if a<0 or a+4>len(b):
        return None
    n=struct.unpack_from('<I',b,a)[0]
    if not 1<=n<=1000:
        return None
    p=a+4
    groups=[]
    seen=set()
    for _ in range(n):
        if p+8>len(b):
            return None
        g,m=G.unpack_from(b,p)
        if not 1<=g<=1000 or not 1<=m<=1000 or p+8+38*m>len(b) or g in seen:
            return None
        seen.add(g)
        group=[p,g,m,[]]
        p+=8
        inside=set()
        for j in range(m):
            r,flag,x,y,z,scale,end=ROW.unpack_from(b,p)
            if not 1<=r<=1000 or (flag,y,scale,end)!=(0,0.,1.,0) or r in inside:
                return None
            if not all(math.isfinite(q) and abs(q)<1000 for q in (x,z)):
                return None
            inside.add(r)
            group[-1].append((r,p,x,z))
            p+=38
        groups.append(group)
    if b[p:]!=END:
        return None
    return p,groups


def parameter(b,a,z,name):
    raw=bytes.fromhex('fffeff')+bytes([len(name)])+name.encode('utf-16-le')
    p=b.index(raw,a,z)
    t=struct.unpack_from('<H',b,p-2)[0]
    assert 0x8000<=t<0xffff
    h=p+len(raw)
    assert b[h:h+18]==struct.pack('<4IH',0,0x40000000,0xffffffff,0,0)
    q=h+18
    v=struct.unpack_from('<d',b,q)[0]
    assert math.isfinite(v) and v>0
    return q,v


def main(root,maps,dest):
    manifest=json.loads(Path(__file__).with_name('public-fixtures.json').read_text())
    expected={v['sha256']:v for v in manifest['parts']}
    found={}
    for f in inputs(root,maps):
        d,c=f['sha'],f['version']
        if d not in expected or d in found:
            continue
        assert c==6000 and f['size']==expected[d]['bytes']
        s=next(s for s in f['streams'] if s['id']==24)
        assert s['type']=='Config-N-ResolvedFeatures'
        b=s['data']
        q=b.find(tag('moAPattern_c'))
        assert (q>=0)==expected[d]['containsFillPattern']
        found[d]=(f,s,q)
    assert found.keys()==expected.keys()
    (d,(f,s,q)),=[(d,v) for d,v in found.items() if v[2]>=0]
    b=s['data']
    a=q+len(tag('moAPattern_c'))
    kw=next(s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB'))
    ids={(int(n.get('id')),n.get('Name')) for n in xml(kw) if n.get('id') and n.get('Name')}
    owner,=[(p,i) for p,_,i,name in candidates(b,features_tag(b)) if p==a and (i,name) in ids]
    assert owner==(12515,43)
    table=21165
    end,groups=read(b,table)
    assert end==32107 and len(groups)==23
    assert all(read(b,table+t) is None for t in (-2,2))
    seed=15906
    points=struct.unpack_from('<3d',b,seed)
    axis=struct.unpack_from('<3d',b,seed+24)
    sides=struct.unpack_from('<I',b,seed+48)[0]
    assert struct.unpack_from('<I',b,seed-4)[0]==1
    assert b[seed-16:seed-12]==bytes.fromhex('fffeff00')
    assert math.hypot(*axis)==1 and axis==(0.,-1.,0.) and sides==6
    p,pitch=parameter(b,a,table,'D1')
    j,angle=parameter(b,a,table,'D2')
    o,flat=parameter(b,a,table,'D9')
    t,tip=parameter(b,a,table,'D10')
    assert 0<angle<math.pi/2 and abs(flat-tip*math.cos(math.pi/sides))<=T
    u=pitch*math.cos(angle); v=pitch*math.sin(angle)
    eq=(0.,0.)
    rows=[]
    for g0,g,n,L in groups:
        for m,x0,x,z in L:
            i,k=round(x/u),round(z/v)
            eq=max(eq[0],abs(x-i*u)),max(eq[1],abs(z-k*v))
            rows.append([g,m,x0,i,k])
    assert len(rows)==len({tuple(q[3:]) for q in rows})==283
    assert max(eq)<=T and sum(q[3:]==[0,0] for q in rows)==1
    group_order=[g for _,g,_,_ in groups]
    first_order=[r[0] for r in groups[0][-1]]
    assert group_order!=list(range(1,24)) and first_order!=list(range(1,len(first_order)+1))
    data=dict(part=d,stream=s['id'],feature=43,seed=seed,seedPlaneNormal=seed+24,
              seedSideCount=[seed+48,sides],diameter=[t,tip],acrossFlats=[o,flat],
              pitch=[p,pitch],angle=[j,angle],table=[table,end],tailBytes=len(b)-end,
              groupRows=[[off,g,n] for off,g,n,_ in groups],members=rows,
              groupsInStoredOrder=group_order,firstMembersInStoredOrder=first_order,
              groupSizes=Counter(n for _,_,n,_ in groups),maxLatticeResidualMetres=eq,
              zeroSite=[q[:2] for q in rows if q[3:]==[0,0]])
    dest.write_text(json.dumps(data,sort_keys=True,separators=(',',':'))+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
