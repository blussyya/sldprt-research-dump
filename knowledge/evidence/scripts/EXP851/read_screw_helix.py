"""EXP-851. Read the screw's typed helix and its earlier circular sketch."""
import json
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP837'))
from read_versioned_split_selections import inputs,tag,xml,candidates,features_tag,broad

D='d799e9a3'


def read(f,s):
    b=s['data']; c=f['version']; i=s['id']
    assert (c,i)==(10000,7)
    K=next(q for q in f['streams'] if q['type'] in ('KeyWords','KeyWords__ZLB'))
    N={(int(x.get('id')),x.get('Name')):x.get('Type') for x in xml(K) if x.get('id') and x.get('Name')}
    F=[(a,z,j,N[j,t]) for a,z,j,t in candidates(b,features_tag(b)) if (j,t) in N]
    a,z,_,_=next(x for x in F if x[2:]==(698,'Helix/Spiral'))
    assert (a,z)==(55429,55473) and max(x for x in F if x[0]<a)[2]==696
    h=tag('moHelix_c')
    assert b[a-len(h):a]==h
    K=tag('moSweepCut_c')
    assert b[70329:70347]==K
    assert next(x for x in F if x[0]==70347)[2]==770
    def v(p):
        return struct.unpack_from('<d',b,p)[0]
    def match(a,b0):
        assert b[a:a+8]==b[b0:b0+8]
    A=64399
    angle,height,pitch,turns,radius=[v(A+j) for j in (0,16,24,32,48)]
    assert 0<angle<math.tau and abs(height/pitch-turns)==0
    assert struct.pack('<d',height/pitch)==b[A+32:A+40]
    assert abs(turns*pitch-height)<=math.ulp(height)
    assert abs(v(A+40))==0
    y=tag('moScalerDim_c');w=tag('moScalerParameter_c')
    assert b[67455:67474]==y and b[67478:67503]==w
    # These scalar records use a short parameter name node at the class end.
    def scalar(at,name):
        k=b'\xff\xfe\xff\x02'+name.encode('utf-16-le')
        assert b[at+2:at+10]==k
        assert b[at+10:at+32]==bytes.fromhex('0000000000000040ffffffff00000000fffeff000000')
        return at+32
    assert scalar(67503,'D5')==67535 and scalar(68859,'D7')==68891
    pairs=[(64431,67535),(64399,68891),(64415,65265),(64415,65289),(64423,66524),(64431,67984)]
    for l,r in pairs:
        match(l,r)
    Q,=[r for r in broad(b,c) if r[0]==52127]
    assert len(Q[2])==3 and not Q[3][0] and len(Q[3][1])==2
    P=[struct.unpack_from('<2d',b,t[3]+2) for t in Q[2]]
    arcs=[]
    for row in Q[3][1]:
        ends=struct.unpack_from('<2H',b,row[3]);centre=struct.unpack_from('<H',b,row[2])[0]
        assert centre==0 and ends[0]==ends[1] and ends[0]>0
        distance=math.dist(P[centre],P[ends[0]])
        assert abs(distance-radius)<2e-18
        arcs.append([row[1],centre,ends[0],distance])
    fields=[[D,i,a-len(h),a,'screwHelix.featureClass']]
    fields.extend([D,i,A+off,A+off+8,'screwHelix.'+role] for off,role in (
        (0,'startAngle'),(16,'axialHeight'),(24,'pitch'),(32,'turns'),(48,'sourceSketchRadius')))
    fields.extend([[D,i,67455,67474,'screwHelix.scalerDimensionClass'],
                   [D,i,67478,67503,'screwHelix.scalerParameterClass']])
    for (_,r),k in zip(pairs,('typedTurns','typedStartAngle','heightCopy','heightCopy','pitchCopy','turnCopy')):
        fields.append([D,i,r,r+8,'screwHelix.'+k])
    return dict(file=f['sha'],stream=i,save=c,feature=698,sketch=696,cut=770,
                archive=[angle,height,pitch,turns,radius],arcs=arcs,fields=sorted(fields))


def main():
    root,maps=map(Path,sys.argv[1:])
    f=next(f for f in inputs(root,maps) if f['sha'][:8]==D)
    s=next(s for s in f['streams'] if s['id']==7)
    print(json.dumps(read(f,s),sort_keys=True,separators=(',',':')))


if __name__=='__main__':
    main()
