"""EXP-827. Rebuild the clean inset from the backed-up rounded outline."""
import json
import math
import struct
import sys
from pathlib import Path

B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/f'EXP{i}') for i in (183,822,825,826)]
from arrays import u16,u32,inputs
from check_hexagon_line_bias import get_arrays
from read_following_relation_tables import read
from read_rounded_backup_outline import SHA,T,geometry

def offset(Q,arc,width):
    if arc:
        C=Q[2]
        def endpoint(p):
            v=[p[k]-C[k] for k in (0,1)]
            r=math.hypot(*v)
            return [C[k]+v[k]*((r-width)/r) for k in (0,1)]
        return [endpoint(Q[0]),endpoint(Q[1]),C]
    a,z=Q
    dx,dy=z[0]-a[0],z[1]-a[1]
    length=math.hypot(dx,dy)
    return [[p[0]+dy*width/length,p[1]-dx*width/length] for p in Q]

def main(root,maps,raw,dest):
    prior=json.loads(raw.read_text())
    f=next(f for f in inputs(root,maps) if f['sha']==SHA)
    s=next(s for s in f['streams'] if s['id']==9)
    b=s['data']
    assert prior['file']==SHA and f['version']==16000 and s['type']=='Config-N-ResolvedFeatures'
    G=next(x for x in get_arrays(b,16000) if x[0]==251835)
    XY=[struct.unpack_from('<2d',b,q[3]+2) for q in G[2]]
    depths=(261827,261914)
    head0=depths[0]-32
    head1=depths[1]-32
    label=b'\xff\xfe\xff\x02D\x001\x00'
    assert b[head0+2:head0+10]==b[head1+2:head1+10]==label
    assert b[head0-6:head0]==b[head1-6:head1] and u16(b,head1-2)==0x81fa
    assert b[head0+10:depths[0]]==b[head1+10:depths[1]]
    assert u32(b,261858)==u32(b,261945)==16
    zero,width=(struct.unpack_from('<d',b,p)[0] for p in depths)
    assert zero==0. and width==.0002
    table=read(b,261961,263663)
    assert [len(q[2]) for q in table]==[0,16,0]

    pairs,fields=[],[]
    def add(a,z,k):
        if a<z: fields.append([SHA[:8],s['id'],a,z,'roundedInset.'+k])
    for j,(a,z,rows) in enumerate(table):
        add(a,a+2,'relationGroupCount')
        for at,p,k,d,H,head,extras in rows:
            assert (k,d,extras)==(16,2,None)
            assert len(H)==2 and H[0][0]==H[1][0] in (0x81ef,0x81fd)
            arc=H[0][0]==0x81fd
            R=G[4 if arc else 3]
            h1,h2=(h[1] for h in H)
            assert h2==h1+4
            def shape(q):
                a,z=struct.unpack_from('<HH',b,q[3])
                C=(u16(b,q[2]),) if arc else ()
                return [XY[k] for k in (a,z,*C)]
            A,Z=map(shape,[R[h1],R[h2]])
            err=min(max(math.dist(x,y) for x,y in zip(A,p0)) for p0 in (Z,Z[1::-1]+Z[2:]))
            pairs.append([at,'arc' if arc else 'line',h1,h2,err])
            add(at,head,'relationPrefixUnknown')
            add(head,head+4,'relationKind')
            add(head+4,head+6,'dispatchWord')
            add(head+6,H[0][3],'relationHeaderUnknown')
            for tag,slot,name,q,v in H:
                add(q,v,'lineHandleTag' if not arc else 'arcHandleTag')
                add(v,v+2,'handleSlot')
                add(v+2,v+10,'handleTailUnknown')
            add(H[-1][4]+10,p,'relationTailUnknown')

    shapes,controls=[],[0,0,0]
    for j,row in enumerate(prior['rows']):
        _,_,kind,_,locs,*_=row
        arc=kind=='arc'
        Q=[struct.unpack_from('<2d',b,p) for p in locs]
        A=offset(Q,arc,width)
        hits=geometry(b,G,arc,A,False)
        assert len(hits)==2 and sum(a[1]>0 for a in hits)==1
        for i,v in enumerate((0.,-width,2*width)):
            controls[i]+=bool(geometry(b,G,arc,offset(Q,arc,v),False))
        shapes.append([j,kind,hits])
    assert not any(controls)
    assert sum(q[-1]<=T for q in pairs)==13 and all(q[-1]<=T for q in pairs[8:])
    maximum=max(row[-1] for _,_,hits in shapes for row in hits)
    dest.write_text(json.dumps(dict(file=SHA,stream=s['id'],scope=303,
                                    offsetParameters=[list(q) for q in zip(depths,(zero,width))],
                                    range=[261961,263663],maxGeometryMetres=maximum,
                                    controls=controls,pairs=pairs,shapes=shapes,fields=fields),
                               sort_keys=True,separators=(',',':'))+'\n')

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
