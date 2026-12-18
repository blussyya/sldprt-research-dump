"""EXP-795. Match four stored planar frame rows to earlier flange cap quads."""
from collections import Counter
import json
import math
import struct
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP793'))
from predict_bend_trims import prep,add,mul,sub,dot,cross,inputs,planes,unit,order_error

BAR=1e-9
PLANAR=b'moPlanarFaceGeom_c'
FLANGE=b'moEdgeFlange_c'
CORNER=b'moCornerFeat_c'


def main(root,maps,native,dest):
    d,stream,_,gap,preds=prep(root,maps)
    f=next(q for q in inputs(root,maps) if q['sha'][:8]==d)
    rf=next(s for s in f['streams'] if s['id']==stream)
    lw=next(s for s in f['streams'] if s['name']==rf['name'].replace('-ResolvedFeatures','-LWDATA'))
    O,Z,_,_=planes(lw,14000)[2]
    b=rf['data']
    s=b.index(FLANGE)
    assert b[s-6:s]==bytes.fromhex('ffff01000e00')
    assert b[s-32:s-30]==bytes(2) and b[s-22:s-6]==bytes(16)
    near,wide=struct.unpack_from('<d',b,s-30)[0],struct.unpack_from('<d',b,s-40)[0]
    assert 0<near<wide
    edge=b.index(PLANAR,b.index(CORNER))
    assert b[edge-8:edge]==bytes.fromhex('0400ffff01001200') and edge-gap==36
    fields=[[d,stream,s-30,s-22,'sheetEdgeFlange.checkedDatumDepth']]
    aux=[]
    for j in range(4):
        k=edge+len(PLANAR)+50*j
        if j<3:
            assert b[k+48:k+50]==bytes.fromhex('ac88')
        P=struct.unpack_from('<3d',b,k)
        N=struct.unpack_from('<3d',b,k+24)
        G=unit(cross(N,Z))
        assert abs(math.hypot(*N)-1)<=1e-12 and abs(dot(N,Z))<=1e-12
        # All four verified bend pairs have the same radii in this sheet.
        _,_,inner,outer=preds[0][1]
        assert all(abs(m[2]-inner)<=1e-12 and abs(m[3]-outer)<=1e-12 for _,m,_ in preds)
        thickness=outer-inner
        U=dot(sub(P,O),Z)
        def corners(height,t,shift=0):
            out=[]
            for h,side in ((-height,-1),(-outer,-1),(-outer,1),(-height,1)):
                out.append(add(P,add(mul(G,t*side/2+shift),mul(Z,h-U))))
            return out
        ref=corners(near,thickness)
        assert math.dist(P,tuple(math.fsum(z)/4 for z in zip(*ref)))<=BAR
        aux.append([k,P,N,ref,[corners(wide,thickness),corners(near+1e-6,thickness),
                              corners(near,thickness+1e-6),corners(near,thickness,1e-6)]])
        fields.extend([[d,stream,k,k+24,'sheetCorner.preClosureFaceCentre'],
                       [d,stream,k+24,k+48,'sheetCorner.preClosureFaceNormal']])
    dd,code,states=json.loads(native.read_text())
    assert d==dd and code==14000
    n=Counter()
    matches=[]
    for off,point,normal,wanted,wrong in aux:
        hit=[]
        for i,_,state,row in states:
            assert i==stream
            candidates=[]
            for idx,p,v,poly in row['planes']:
                if len(poly)!=4 or abs(abs(dot(v,normal))-1)>1e-12:
                    continue
                if abs(dot(sub(p,point),normal))>BAR:
                    continue
                candidates.append((idx,poly))
            n['coplanarQuads']+=len(candidates)
            for idx,poly in candidates:
                assert all(order_error(w,poly)>BAR for w in wrong)
                e=order_error(wanted,poly)
                if e<=BAR:
                    n['matchingQuads']+=1
                    n['vertices']+=4
                    n['controlsRejected']+=len(wrong)
                    hit.append([state,idx,e])
        (state,idx,error),=hit
        assert state==16022
        matches.append([off,state,idx,error])
    assert n['matchingQuads']==4 and n['vertices']==16 and n['controlsRejected']==16
    assert len({r[2] for r in matches})==4
    dest.write_text(json.dumps(dict(id=d,stream=stream,counts=n,offset=s-30,fields=sorted(fields),rows=matches),
                               indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
