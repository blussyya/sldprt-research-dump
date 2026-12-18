"""EXP-830. Trace the cap and neighboring side names in three cycles."""
import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/f'EXP{i}') for i in (183,203,815,825,790)]
from arrays import inputs,u16,u32
from check_hexagon_line_bias import get_arrays
from feature_nodes import candidates,features_tag,xml
from read_revolved_controls import planes,pose
from verify_template_radii import read_parameter

SHA='4803f393c2928c7ea77815e6bda2b3feb954190fb1f4b2448858d1b890ce6101'
C0=127369
T=1e-9

def main(root,maps,classes,dest):
    cfg,=(q for q in json.loads(classes.read_text())['rows'] if q[0]==SHA[:8])
    assert cfg[1]=='Contents/Config-0' and dict(cfg[8])=={
        0x40:'moFromSktEnt3IntSurfIdRep_c',0x42:'moFR_c',0x49:'moEndFace3IntSurfIdRep_c'}
    f=next(f for f in inputs(root,maps) if f['sha']==SHA)
    s=next(s for s in f['streams'] if s['id']==9)
    c,b=f['version'],s['data']
    assert c==16000 and s['type']=='Config-N-ResolvedFeatures'
    kw=next(q for q in f['streams'] if q['type'] in ('KeyWords','KeyWords__ZLB'))
    N={(int(x.get('id')),x.get('Name')):x.tag for x in xml(kw) if x.get('id') and x.get('Name')}
    K={i:(p,N[i,n]) for p,z,i,n in candidates(b,features_tag(b)) if (i,n) in N}
    assert (K[110],K[122],K[205])==((67045,'Sketch'),(101692,'Sketch'),(87046,'Extrusion'))
    assert 118 not in K
    assert struct.unpack_from('<IH',b,C0-6)==(0,24)
    end=C0+24*168
    assert end==131401 and struct.unpack_from('<4I',b,end)==(4,16,1,24)
    seq,fields=[],[]
    def add(p,z,label):
        fields.append([SHA[:8],s['id'],p,z,'cyclicCapPath.'+label])
    add(C0-6,C0-2,'leadWordUnknown')
    add(C0-2,C0,'wrapperCount')
    for j in range(24):
        a=C0+168*j
        header=struct.unpack_from('<HIIIBHBI',b,a)
        kind=3 if j<16 else 2
        assert header==(0x83f1,1,0,4,0,kind,0,0)
        assert b[a+22:a+30] == b[a+30:a+38] and u16(b,a+38)==0
        assert b[a+152:a+168]==bytes(8)+bytes.fromhex('803e')+bytes(6)
        add(a,a+2,'wrapperTag')
        add(a+2,a+10,'wrapperLeadUnknown')
        add(a+10,a+14,'wrapperKind')
        add(a+14,a+22,'wrapperModeWordsUnknown')
        add(a+22,a+38,'repeatedReferenceKeyUnknown')
        add(a+38,a+40,'wrapperWordUnknown')
        parts=[]
        for k in range(4):
            p=a+40+28*k
            tag,ctx,fr,doc,feat,second,*nums=struct.unpack_from('<4H2I3i',b,p)
            assert (tag,ctx,fr,doc)==(0x8049 if k==0 else 0x8040,0,0x8042,69)
            assert (feat,second)==((118,1768747949) if j<16 else (205,1768751531))
            assert tuple(nums)==(1,0,0) if k==0 else nums[1:]==[-1,0]
            parts.append(nums[0])
            add(p,p+2,'endNameTag' if not k else 'sideNameTag')
            add(p+2,p+4,'nullContext')
            add(p+4,p+6,'featureReferenceTag')
            add(p+6,p+8,'documentSlot')
            add(p+8,p+12,'referenceFeatureId')
            add(p+12,p+16,'featureSecondWordUnknown')
            add(p+16,p+20,'capSelector' if not k else 'sideNameKey')
            add(p+20,p+28,'nameTailUnknown')
        add(a+152,a+168,'wrapperTailUnknown')
        seq.append(parts[1:])
    cycles=[]
    for a in (0,8,16):
        group=seq[a:a+8]
        ring=[v[0] for v in group]
        assert len(set(ring))==8
        assert group==[[k,ring[(j-1)%8],ring[(j+1)%8]] for j,k in enumerate(ring)]
        assert all(v[1]!=ring[(j+1)%8] for j,v in enumerate(group))
        cycles.append(ring)
    assert cycles[1]==cycles[2] and not set(cycles[0])&set(cycles[1])
    G=next(x for x in get_arrays(b,c) if x[0]==67228)
    XY=[struct.unpack_from('<2d',b,z[3]+2) for z in G[2]]
    keys=set(cycles[2])
    shape={}
    for arc,L in enumerate(G[3:5]):
        for q in L:
            k=u32(b,q[1])
            if k not in keys:
                continue
            assert k not in shape
            A,Z=struct.unpack_from('<HH',b,q[3])
            ctr=XY[u16(b,q[2])] if arc else None
            shape[k]=[A,Z,ctr]
    raw=[]
    first=cycles[2]
    for start,stop in (shape[first[0]][:2],shape[first[0]][1::-1]):
        Q=[[first[0],XY[start],XY[stop],shape[first[0]][2]]]
        for k in first[1:]:
            x,y,C=shape[k]
            if x==stop: q=y
            elif y==stop: q=x
            else:break
            Q.append([k,XY[stop],XY[q],C])
            stop=q
        else:
            if stop==start:
                raw.append(Q)
    (profile,)=raw
    assert sum(C is not None for _,_,_,C in profile)==4
    poseAt=86887
    P=planes(next(x for x in f['streams'] if x['name']==s['name'].rsplit('-',1)[0]+'-LWDATA'),c)
    E=pose(b,poseAt,c)
    assert E[1]==2 and E[5:7]==P[2][2:] and P[2][0]==(0.,0.,0.)
    assert P[2][1]==(0.,0.,1.) and E[5]==(1.,0.,0.,0.,1.,0.,0.,0.,1.)
    depthAt,d=read_parameter(b,89173,'D1')
    assert depthAt==89205 and d==.002 and u32(b,90328)==193
    O,N,*_=P[193]
    assert all(math.isfinite(x) for x in (*O,*N)) and .9<N[2]<1.
    report=dict(file=SHA,stream=9,save=c,range=[C0-6,end],cycles=cycles,sourceOwners=[118,118,205],
                sketch=110,sourcePose=poseAt,endPlane=[90328,193],depth=[depthAt,d],fields=fields)
    if str(dest)=='-':
        print(json.dumps(dict(file=SHA,stream=9,owner=205,profile=profile,plane=[O,N],depth=d,triples=seq[16:])))
    else:
        dest.write_text(json.dumps(report,sort_keys=True,separators=(',',':'))+'\n')

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
