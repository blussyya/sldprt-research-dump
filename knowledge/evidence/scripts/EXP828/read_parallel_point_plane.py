"""EXP-828. Rebuild a reference plane from its selected sketch point."""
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

T=1e-9
PART='0739c559'
dot=lambda a,b: sum(x*y for x,y in zip(a,b))

def transform(M,p):
    return tuple(dot(M[k:k+3],p) for k in (0,3,6))

def read_pose(b,a):
    q=struct.unpack_from('<6d',b,a)
    assert b[a+48]==1
    R=struct.unpack_from('<9d',b,a+49)
    t=struct.unpack_from('<3d',b,a+121)
    assert struct.unpack_from('<d',b,a+145)==(1.,)
    return (q[:3],q[3:],R,t)

def main(root,maps,dest):
    F=next(f for f in inputs(root,maps) if f['sha'].startswith(PART))
    c=F['version']
    s=next(s for s in F['streams'] if s['id']==7)
    b=s['data']
    assert c==8000 and s['type']=='Config-N-ResolvedFeatures'
    K=next(s for s in F['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB'))
    names={(int(x.get('id')),x.get('Name')):x.tag for x in xml(K) if x.get('id') and x.get('Name')}
    nodes={i:(p,n,names[i,n]) for p,z,i,n in candidates(b,features_tag(b)) if (i,n) in names}
    assert nodes[852]==(847765,'Sketch26','Sketch') and nodes[876]==(870259,'Plane1','Feature')
    assert nodes[5][1:] == ('Right','Feature')
    decl=b.index(tag('moFacePtRefPlnData_c'),nodes[876][0])
    a=decl+len(tag('moFacePtRefPlnData_c'))
    assert a==870584
    pos=b.index(tag('moPointRef_w'),a,871269)
    assert pos==870795
    source=u32(b,a+276)
    slot=u16(b,a+286)
    base=u32(b,a+411)
    assert (source,slot,base)==(852,8,5)
    assert u16(b,a+284)==0x8c76 and b[a+288:a+296]==b'\xff'*4+bytes(4)
    v=struct.unpack_from('<3d',b,a+340)
    G=next(q for q in get_arrays(b,c) if q[0]==847934)
    points=[struct.unpack_from('<2d',b,q[3]+2)+(0.,) for q in G[2]]
    P=planes(next(q for q in F['streams'] if q['name']==s['name'].rsplit('-',1)[0]+'-LWDATA'),c)
    old=read_pose(b,866700)
    R,t=old[2:]
    duplicate=struct.unpack_from('<12d',b,867608)
    assert duplicate==(*R,*t)
    assert math.dist(old[0],transform(R,tuple(-x for x in t)))<=T
    def model(index,sign):
        return transform(R,tuple(x+sign*y for x,y in zip(points[index],t)))
    correct=model(slot,-1)
    assert correct==v
    point_controls=[math.dist(model(i,-1),v) for i in (slot-1,slot+1)]
    point_controls.append(math.dist(model(slot,1),v))
    point_controls.append(math.dist(points[slot],v))
    assert min(point_controls)>T
    old_origin,n,W,_=P[base]
    shift=dot(tuple(a-z for a,z in zip(correct,old_origin)),n)
    new_origin=tuple(x+shift*y for x,y in zip(old_origin,n))
    tnew=tuple(-dot(W[k::3],new_origin) for k in (0,1,2))
    fit=read_pose(b,a)
    assert (new_origin,n,W,tnew)==fit==P[876]
    assert read_pose(b,871081)==P[base]
    assert dot(tuple(x-y for x,y in zip(correct,new_origin)),n)==0.
    fields=[]
    def add(p,z,k):
        fields.append([PART,s['id'],p,z,'pointParallelPlane.'+k])
    def assign(p,mode):
        add(p,p+24,mode+'OriginMetres')
        add(p+24,p+48,mode+'Normal')
        add(p+48,p+49,mode+'RotationPresent')
        add(p+49,p+121,mode+'Rotation')
        add(p+121,p+145,mode+'InverseOriginMetres')
        add(p+145,p+153,mode+'UnitScale')
    add(decl,a,'planeDataDeclaration')
    add(pos,pos+len(tag('moPointRef_w')),'pointRefDeclaration')
    assign(a,'target')
    assign(871081,'base')
    add(a+276,a+280,'sourceSketchId')
    add(a+284,a+286,'pointHandleTag')
    add(a+286,a+288,'sourcePointSlot')
    add(a+340,a+364,'pointWorldMetres')
    add(a+411,a+415,'basePlaneId')
    # The source rotations already have their own atlas labels where those records were read.
    add(866749,866821,'sourceSketchRotation')
    add(866821,866845,'sourceSketchInverseOriginMetres')
    add(867608,867680,'sourceSketchRotationCopy')
    add(867680,867704,'sourceSketchInverseOriginCopyMetres')
    out=dict(file=F['sha'],save=c,stream=s['id'],source=source,slot=slot,base=base,plane=876,
             sourcePose=[866700,867608],targetPose=a,basePose=871081,worldPoint=a+340,
             pointErrorMetres=math.dist(correct,v),pointControlErrorsMetres=point_controls,
             planeOriginErrorMetres=math.dist(new_origin,fit[0]),fields=sorted(fields))
    dest.write_text(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n')

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
