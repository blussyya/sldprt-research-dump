"""EXP-797. Check five held-out sheet parts against native cylinder pairs."""
from collections import Counter
import json
import math
import struct
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/'EXP790'),str(BASE/'EXP225')]
from verify_template_radii import inputs,read_parameter,tag
from names import candidates,features_tag
from placements import planes

RADIUS_BAR=1e-9
ANGLE_BAR=1e-9
PUBLIC_COMMIT='7dc050ee10a9137f7cd2b653f191174ddfa98cc7'
W={
    '16cf9b74':('moOneBend_c',101,98),
    '49282cec':('moOneBend_c',107,101),
    '4e624b14':('moOneBend_c',183,169),
    '584c64c0':('moSketchBend_c',97,91),
    'f6e650c0':('moOneBend_c',76,70),
}


def parameter(b,a,z,name):
    key=b'\xff\xfe\xff\x02'+name.encode('utf-16-le')+struct.pack('<4I',0,0x40000000,0xffffffff,0)+b'\xff\xfe\xff\0\0\0'
    q=b.index(key,a,z)-2
    return read_parameter(b,q,name)


def check_state(rows,owner,r,theta):
    by={}
    for atom,mod,idx,radius,minor,vertices,circ,key in rows:
        if owner!=mod or vertices<2:
            continue
        oe=[abs(a[4]-theta) if a[3] is None else abs(abs(a[4]-a[3])-theta)
            for a in circ if a[4] is not None and abs(a[5]-radius)<=RADIUS_BAR]
        # A rolled sheet can span much more than the smaller endpoint angle.
        minor_error=abs(minor-theta)
        if oe:
            err=max(oe)
        elif theta<=math.pi:
            err=minor_error
        else:
            continue
        if err>ANGLE_BAR:
            continue
        key=tuple(key[0:1])+tuple(key[1])+tuple(key[2])
        by.setdefault(key,[]).append((radius,idx,err,len(oe),minor_error))
    out=[]
    for v in by.values():
        radii=sorted({r[0] for r in v})
        if len(radii)!=2 or abs(radii[0]-r)>RADIUS_BAR:
            continue
        outer=radii[1]
        assert all(abs((r+1e-6)-x)>RADIUS_BAR for x in radii)
        out.append([outer,max(x[2] for x in v),sum(x[3] for x in v),min(x[4] for x in v),
                    len(v)])
    return out


def main(root,maps,replay,dest):
    assert len(W)==5
    native={d:(v,st) for d,v,st in map(json.loads,replay.read_text().splitlines())}
    seen=set()
    R=[]
    C=Counter()
    for f in inputs(root,maps):
        d=f['sha'][:8]
        assert d not in seen and f['version']==16000
        seen.add(d)
        s,=[s for s in f['streams'] if s['type']=='Config-N-ResolvedFeatures'
            and tag('moTemplateSheetMetal_c') in s['data']]
        b=s['data']
        lw=next(x for x in f['streams'] if x['name']==s['name'].replace('-ResolvedFeatures','-LWDATA'))
        pre=b.index(tag('moTemplateSheetMetal_c'))
        cls,id,owner=W[d]
        p=b.index(tag(cls),pre)+len(tag(cls))
        scope,=[x for x in candidates(b,features_tag(b)) if x[0]==p and x[2]==id]
        assert scope[1]>p
        next_scope=min(x[0] for x in candidates(b,features_tag(b)) if x[0]>p)
        t,rt=parameter(b,pre,p,'D1')
        r,ri=parameter(b,p,next_scope,'D1')
        a,theta=parameter(b,p,next_scope,'D4')
        assert rt==.0007366 and 0<ri and 0<theta<2*math.pi
        assert b[r+31:r+55]==b[r+55:r+79]
        Q=struct.unpack_from('<3d',b,r+31)
        O,Z,_,_=planes(lw,16000)[2]
        witness=abs(sum((x-y)*z for x,y,z in zip(Q,O,Z)))
        assert native[d][0]==16000
        states=[]
        for i,_,stage,obs in native[d][1]:
            if i!=s['id']:
                continue
            ps=check_state(obs['surface'],owner,ri,theta)
            if ps:
                states.append([stage,ps])
        assert states
        kinds=set()
        for _,ps in states:
            for ro,e,directed,small,face_count in ps:
                assert ro>ri and e<=ANGLE_BAR
                kinds.add('outer' if abs(witness-ro)<=RADIUS_BAR else
                          'inner' if abs(witness-ri)<=RADIUS_BAR else
                          'zero' if witness==0 else 'other')
                C['matchingNativePairs']+=1
                C['matchingNativeFaces']+=face_count
                C['directedCircleIntervals']+=directed
                if theta>math.pi:
                    assert small>1 and directed>=2
                    C['longBendPairs']+=1
        k,=kinds
        C['chartTriples'+k.title()]+=1
        C['templateOverride']+=ri!=rt
        C['parts']+=1
        C['physicalBytes']+=f['size']
        R.append(dict(id=d,sha256=f['sha'],stream=s['id'],feature=id,bodyModifier=owner,template=[t,rt],
                      bend=[r,ri,a,theta],chartSpacing=witness,chartRole=k,witnesses=states))
    assert seen==set(W) and C['chartTriplesOuter']==1 and C['chartTriplesInner']==2
    assert C['chartTriplesZero']==2 and C['longBendPairs']>=1
    dest.write_text(json.dumps(dict(commit=PUBLIC_COMMIT,counts=C,rows=R),indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
