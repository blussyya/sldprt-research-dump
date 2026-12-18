"""EXP-832. Read the closed profiles behind two clipped legacy cap sets."""
from collections import defaultdict
import json
import math
import struct
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{i}') for i in (815,192)]
from read_revolved_controls import inputs,planes,u16,u32,xml,candidates,features_tag
from virtual import point_segment_options,walk,line_distance

SHA='0739c559259803a1fcaa83be72e5af51e634eb228517e153e2df73b5eb48c61b'
T=1e-9
C=((615875,261,434,629557,619520),(642941,444,455,661407,647031))


def main(root,maps,dest):
    f=next(f for f in inputs(root,maps) if f['sha']==SHA)
    s,= [q for q in f['streams'] if q['id']==7]
    c,b=f['version'],s['data']
    assert c==8000 and s['type']=='Config-N-ResolvedFeatures'
    P=planes(next(q for q in f['streams'] if q['name']==s['name'].rsplit('-',1)[0]+'-LWDATA'),c)
    kw=next(q for q in f['streams'] if q['type'] in ('KeyWords','KeyWords__ZLB'))
    names={(int(x.get('id')),x.get('Name')):x.tag for x in xml(kw) if x.get('id') and x.get('Name')}
    F=[(p,i,names[i,k]) for p,z,i,k in candidates(b,features_tag(b)) if (i,k) in names]
    O=point_segment_options(b,c)
    cases,fields=[],[]
    def add(a,z,k):
        if a<z:
            fields.append([SHA[:8],7,a,z,'legacyClippedSketch.'+k])

    for a,feature,extrude,rotation,end in C:
        _,i,kind=max(q for q in F if q[0]<a)
        nextAt,j,jkind=min(q for q in F if q[0]>a)
        assert (i,kind,j,jkind)==(feature,'Sketch',extrude,'Extrusion')
        assert a<end<rotation<nextAt and struct.unpack_from('<3H',b,a-2)==(0x8c74,14,0)
        add(a-2,a,'sketchClassTag')
        add(a,a+2,'pointCount')
        add(a+2,a+4,'pointListFlagsUnknown')
        (p,points),=walk(b,O,a+4,14,'point')
        XY=[struct.unpack_from('<2d',b,q[3]+2) for q in points]
        assert all(math.isfinite(v) for q in XY for v in q)
        n=u16(b,p)
        assert n=={261:7,444:9}[feature] and u32(b,p+2)==0
        add(p,p+2,'lineCount')
        add(p+2,p+6,'lineListFlagsUnknown')
        segs,p0,placeholder=[],p+6,None
        for j in range(n):
            if feature==444 and j==7:
                assert p0==646421 and u32(b,p0)==0 and u32(b,p0+4)==0xffffffff
                k=p0+64
                assert struct.unpack_from('<HHi',b,k)==(5,0xffff,-2)
                assert b[k+8:k+12]==bytes(4) and struct.unpack_from('<dI',b,k+12)==(-1.,0x10000)
                add(p0,p0+8,'placeholderIds')
                add(p0+8,k,'placeholderAttributesUnknown')
                add(k,k+2,'placeholderPointSlot')
                add(k+2,k+4,'placeholderNoSecondSlot')
                add(k+4,k+12,'placeholderWordsUnknown')
                add(k+12,k+24,'placeholderTailUnknown')
                placeholder=p0
                p0=k+24
                continue
            r,=[q for q in O[p0] if q[0]=='s']
            _,start,stop,v,attr,_=r
            l,h,flags=struct.unpack_from('<3H',b,v)
            assert max(l,h)<14 and flags in (0,1)
            add(start,start+4,'lineP')
            add(start+4,start+8,'lineSecondId')
            add(start+8,v,'lineAttributesUnknown')
            add(v,v+4,'linePointSlots')
            add(v+4,v+6,'lineProfileFlag')
            add(v+6,stop,'lineTailUnknown')
            segs.append([start,j,u32(b,start),l,h,None,flags])
            p0=stop
        assert b[p0:p0+12]==bytes.fromhex('000000000000010000000000')
        add(p0,p0+6,'arcListLeadUnknown')
        add(p0+6,p0+8,'arcCount')
        add(p0+8,p0+12,'arcListFlagsUnknown')
        r,=[q for q in O[p0+12] if q[0]=='s']
        _,start,stop,v,attr,_=r
        l,h,flags=struct.unpack_from('<3H',b,v)
        ctr=u16(b,stop)
        assert max(l,h,ctr)<14 and flags==1 and stop+20==end and b[stop+2:stop+18]==b'\xfe\xff\xff\xff'*4
        radius,other=math.dist(XY[ctr],XY[l]),math.dist(XY[ctr],XY[h])
        assert abs(radius-other)<T and radius=={261:.0254,444:.010159999999999995}[feature]
        add(start,start+4,'arcP')
        add(start+4,start+8,'arcSecondId')
        add(start+8,v,'arcAttributesUnknown')
        add(v,v+4,'arcPointSlots')
        add(v+4,v+6,'arcProfileFlag')
        add(v+6,stop,'arcTailUnknown')
        add(stop,stop+2,'arcCentreSlot')
        add(stop+2,end,'arcCentreTailUnknown')
        segs.append([start,0,u32(b,start),l,h,ctr,flags])

        perPoint=defaultdict(list)
        active=[q for q in segs if q[-1]]
        assert len(active)=={261:5,444:6}[feature]
        for q in active:
            _,slot,_,l,h,centre,_=q
            for j in (l,h):
                perPoint[j].append((slot,centre is not None,False))
            if centre is not None:
                perPoint[centre].append((slot,True,True))
        useCounts=0
        virtual=[]
        for j,(kind,o,z,v,attr,handles) in enumerate(points):
            t,flags,nuse=struct.unpack_from('<H16xHH',b,v)
            want=perPoint[j]
            assert nuse>=len(want)
            add(o,o+6,'pointHeadUnknown')
            add(o+6,o+10,'pointId')
            add(o+10,v,'pointAttributesUnknown')
            add(v,v+2,'pointKind')
            add(v+2,v+18,'pointLocalUVMetres')
            add(v+18,v+20,'pointFlagsUnknown')
            add(v+20,v+22,'pointUseCount')
            if kind=='p':
                assert t==30 and sum(k[2] for k in want)==u16(b,z-42)
                h=v+22
                todo=[]
                for _ in range(2):
                    tag=u16(b,h)
                    add(h,h+2,'pointHandleTag' if tag else 'pointNullHandle')
                    if tag:
                        assert tag in (0x8c80,0x8dad)
                        index=u16(b,h+2)
                        todo.append((index,tag==0x8dad,False))
                        add(h+2,h+4,'pointHandleTargetSlot')
                        add(h+4,h+12,'pointHandleTailUnknown')
                        h+=12
                    else:
                        h+=2
                assert h==z-42 and sorted(index for index,_,_ in todo)==sorted(handles)
                assert sorted(todo)==sorted(k for k in want if not k[2]) if nuse==2 else not todo
                add(h,h+2,'pointCentreCount')
                add(h+2,z,'pointTailUnknown')
                useCounts+=bool(want) and nuse==len(want)
            else:
                assert (feature,j,t,nuse)==(261,5,26,0)
                A,B1=(struct.unpack_from('<2d',b,v+j) for j in (32,48))
                assert A==XY[1] and B1==XY[4]
                u=XY[0];w=XY[3]
                err=max(line_distance(u,A,XY[j]),line_distance(w,B1,XY[j]))
                assert err<T and min(line_distance(u,A,B1),line_distance(w,B1,A))>T
                virtual.append([j,1,4,err])
                add(v+22,v+32,'virtualPointLeadUnknown')
                add(v+32,v+64,'virtualPointSupportUVMetres')
                add(v+64,z,'virtualPointTailUnknown')
        assert useCounts=={261:6,444:7}[feature]
        M=struct.unpack_from('<9d',b,rotation)
        V=struct.unpack_from('<3d',b,rotation+72)
        assert M==P[5][2] and V==(0.,0.,0. if feature==261 else -.0492125)
        if feature==444:
            assert struct.pack('<9d',*M)==struct.pack('<9d',*P[876][2]) and V!=P[876][3]
        add(rotation,rotation+72,'sketchRotation')
        add(rotation+72,rotation+96,'sketchInverseOrigin')

        def world(q):
            return [sum(k*(u-t) for k,u,t in zip(M[j:j+3],(*q,0),V)) for j in (0,3,6)]

        shape=[[k,world(XY[l]),world(XY[h]),world(XY[ctr]) if ctr is not None else None]
               for _,_,k,l,h,ctr,_ in active]
        degrees=defaultdict(int)
        for _,_,_,l,h,_,_ in active:
            degrees[l]+=1
            degrees[h]+=1
        assert len(degrees)==len(active) and set(degrees.values())=={2}
        seen={active[0][3]}
        for _ in active:
            seen.update(j for _,_,_,l,h,_,_ in active if l in seen or h in seen for j in (l,h))
        assert seen==degrees.keys()
        depth=None
        if feature==261:
            at=631423
            assert b[at:at+26]==bytes.fromhex('fffeff02440031000000000000000040ffffffff000000000000')
            depth=struct.unpack_from('<d',b,at+26)[0]
            assert depth==.098425
            add(at+26,at+34,'extrudeDepthMetres')
        cases.append(dict(sketch=feature,extrude=extrude,start=a,end=end,virtual=virtual,placeholder=placeholder,
                          pointRecordStarts=[q[1] for q in points],checkedUses=useCounts,radius=radius,
                          groups=[14,n,1],shape=shape,pose=rotation,origin=world((0.,0.)),depth=depth))
    if str(dest)=='-':
        print(json.dumps(dict(file=SHA,stream=7,cases=cases),separators=(',',':')))
    else:
        for q in cases:
            q['segments']=[v[0] for v in q.pop('shape')]
        dest.write_text(json.dumps(dict(file=SHA,stream=7,save=c,cases=cases,fields=sorted(fields)),
                                   separators=(',',':'),sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
