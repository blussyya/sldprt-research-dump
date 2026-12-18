"""EXP-829. Check the two later forms of a point-defined plane."""
import json
import math
import struct
import sys
from pathlib import Path

B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/f'EXP{i}') for i in (183,203,815,825)]
from arrays import inputs,u16,u32
from check_hexagon_line_bias import get_arrays
from feature_nodes import candidates,features_tag,xml
from read_revolved_controls import planes,tag

S={'0d68d32d':(15000,9,10595,324,10825,184,7,10905,11221),
   'd0d61cde':(16000,10,111412,222,111730,220,4,111814,112286)}
I=(1.,0.,0.,0.,1.,0.,0.,0.,1.)
T=1e-9
dot=lambda a,b:sum(x*y for x,y in zip(a,b))

def pack(b,a):
    V=struct.unpack_from('<6d',b,a)
    flag=b[a+48]
    assert flag in (0,1)
    p=a+49
    R=struct.unpack_from('<9d',b,p) if flag else I
    p+=72*flag
    tt=struct.unpack_from('<3d',b,p)
    assert struct.unpack_from('<d',b,p+24)==(1.,)
    return (V[:3],V[3:],R,tt),p+32,flag

def main(root,maps,dest):
    rows,fields=[],[]
    for f in inputs(root,maps):
        h=f['sha'][:8]
        if h not in S:
            continue
        c,i,a,plane,ref,source,slot,xyz,second=S[h]
        assert f['version']==c
        s=next(s for s in f['streams'] if s['id']==i)
        b=s['data']
        assert s['type']=='Config-N-ResolvedFeatures'
        cl=tag('moFacePtRefPlnData_c')
        assert b[a-len(cl):a]==cl
        K=next(k for k in f['streams'] if k['type'] in ('KeyWords','KeyWords__ZLB'))
        N={(int(k.get('id')),k.get('Name')):k.tag for k in xml(K) if k.get('id') and k.get('Name')}
        nodes={i0:(p,N[i0,n]) for p,z,i0,n in candidates(b,features_tag(b)) if (i0,n) in N}
        assert nodes[source][1]=='Sketch' and nodes[plane][1]=='Feature'
        assert u32(b,ref)==source and u16(b,ref+10)==slot
        assert 0x8000<=u16(b,ref+8)<0xffff and b[ref+12:ref+20]==b'\xff'*4+bytes(4)
        target,e,flag=pack(b,a)
        P=planes(next(x for x in f['streams'] if x['name']==s['name'].rsplit('-',1)[0]+'-LWDATA'),c)
        assert target==P[plane]
        other,other_end,of=pack(b,second)
        assert of==0 and other[1]==target[1]
        p=struct.unpack_from('<3d',b,xyz)
        level=dot(p,other[1])
        expected_origin=tuple(v*level for v in other[1])
        tt=tuple(-dot(target[2][j::3],expected_origin) for j in range(3))
        assert expected_origin==target[0] and tt==target[3]
        assert math.dist(other[0],expected_origin)>T
        point_error=None
        control=[]
        source_pose=None
        aliases=[]
        def add(q,z,k):
            fields.append([h,i,q,z,'laterPointPlane.'+k])
        add(a-len(cl),a,'poseDeclaration')
        add(a,a+24,'newOriginMetres')
        add(a+24,a+48,'newNormal')
        add(a+48,a+49,'rotationPresent')
        if flag:
            add(a+49,a+121,'newRotation')
        add(e-32,e-8,'newInverseOriginMetres')
        add(e-8,e,'newUnitScale')
        add(ref,ref+4,'sourceSketchId')
        add(ref+8,ref+10,'pointHandleTag')
        add(ref+10,ref+12,'sourcePointSlot')
        add(xyz,xyz+24,'worldPointMetres')
        add(second,second+24,'secondaryOriginMetres')
        add(second+24,second+48,'secondaryNormal')
        add(second+48,second+49,'secondaryRotationPresent')
        add(other_end-32,other_end-8,'secondaryInverseWordsUnknown')
        add(other_end-8,other_end,'secondaryUnitScale')
        if c==16000:
            source_pose=110386
            f0,_,flag0=pack(b,source_pose)
            assert flag0==0 and f0[1]==(0.,0.,1.) and f0[2]==I
            G=next(q for q in get_arrays(b,c) if q[0]==103298)
            P0=[struct.unpack_from('<2d',b,q[3]+2)+(0.,) for q in G[2]]
            def at(i,sign):
                return tuple(x+sign*y for x,y in zip(P0[i],f0[3]))
            w=at(slot,-1)
            assert w==p and b[110847:110871]==b[xyz:xyz+24]
            point_error=math.dist(w,p)
            control=[math.dist(at(slot+j,-1),p) for j in (-1,1)]+[math.dist(at(slot,1),p)]
            aliases=[j for j in range(len(P0)) if at(j,-1)==w]
            assert aliases==[0,4,5] and control[1]==0. and min(control[0],control[2])>T
            add(110847,110871,'sourceWorldPointCopyMetres')
        rows.append(dict(file=f['sha'],save=c,stream=i,target=[plane,a,e,flag],
                         source=[source,slot,ref,source_pose],point=xyz,secondary=[second,other_end,of],
                         normalProjectionMetres=math.dist(expected_origin,target[0]),
                         pointErrorMetres=point_error,controlErrorsMetres=control,pointAliases=aliases))
    assert len(rows)==2
    dest.write_text(json.dumps(dict(cases=sorted(rows,key=lambda q:q['save']),fields=sorted(fields)),
                               sort_keys=True,separators=(',',':'))+'\n')

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
