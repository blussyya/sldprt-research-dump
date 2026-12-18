"""EXP-784. Cross-check old sketch objects with LWDATA, ghost bodies and counted points."""
from collections import Counter
import json
import math
import struct
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE/'EXP225'))
from placements import I, inputs, planes, transpose
from arrays import arrays, u16, u32

BAR = 1e-9


def f64(*a):
    return struct.pack(f'<{len(a)}d', *a)


def geo(name, handles, xy, lines, arcs, remap):
    args = []
    for cls, slot, _ in handles:
        k = slot+remap
        if k < 0:
            raise IndexError
        if cls == 'sgPointHandle':
            args.append(xy[k])
        elif cls == 'sgLineHandle':
            args.append([xy[j] for j in lines[k]])
        elif cls == 'sgArcHandle':
            args.append(xy[arcs[k][-1]])
        else:
            raise IndexError
    a, b = args
    if name == 'sgAnglDim':
        u, v = [tuple(x-y for x,y in zip(t[1],t[0])) for t in args]
        c = sum(x*y for x,y in zip(u,v))/(math.hypot(*u)*math.hypot(*v))
        angle = math.acos(max(-1.0, min(1.0, c)))
        return angle, math.pi-angle
    if name == 'sgPntLineDist':
        dx,dy = [x-y for x,y in zip(b[1],b[0])]
        x,y = [x-y for x,y in zip(a,b[0])]
        return (abs(dx*y-dy*x)/math.hypot(dx,dy),)
    if name in ('sgPntPntHorDist','sgPntPntVertDist'):
        j = int(name == 'sgPntPntVertDist')
        return (abs(a[j]-b[j]),)
    return (math.dist(a,b),)


def main(root, maps, input_file, destination):
    replay = {r['name']:r for r in json.loads(input_file.read_text())['rows']}
    ghosts = {(d,i):slots for d,i,_,slots in json.loads((BASE/'EXP179'/'ghosts.json').read_text())}
    ghost_links = json.loads((BASE/'EXP179'/'links.json').read_text())
    seen, out, fields, counts = set(), [], [], Counter()
    for part in inputs(root,maps):
        d = part['sha'][:8]
        if d!='300f9732' or d in seen:
            continue
        seen.add(d)
        assert part['version']==7000
        streams = {s['name'].split('/')[-1]:s for s in part['streams']}
        for cfg, r in sorted(replay.items()):
            S = streams[cfg+'-ResolvedFeatures']
            b = S['data']
            w = streams[cfg+'-LWDATA']
            g = streams[cfg+'-GhostPartition']
            mark = lambda a,z,k:fields.append([d,S['id'],a,z,k])
            assert r['id']==d and r['stop'][:2]==[14,9992]
            assert [(q[3],q[4]) for q in r['top'][-4:]]==[
                ('moRefPlane_c',2),('moRefPlane_c',3),('moRefPlane_c',4),('moOriginProfileFeature_c',5)]
            A = planes(w,7000)
            pose_rows = []
            for a,i,p,z,e,slot,o,n,tr,m in r['planes']:
                ref_o,ref_n,ref_m,ref_t = A[i]
                m = tuple(x for row in m for x in row) if tr else I
                v = e-88-24-72*tr-1-48
                assert b[v:v+48] == f64(*o,*n) == f64(*ref_o,*ref_n)
                assert b[v+48]==tr and m==ref_m and ref_t==(0,0,0)
                raw_m = b[v+49:v+121] if tr else f64(*I)
                bits = raw_m==f64(*ref_m)
                assert struct.unpack('<9d',raw_m)==m
                assert all(x==y or (x==0.0 and y==0.0) for x,y in zip(m,ref_m))
                shifted = [j for j in A if j!=i and A[j][1]==tuple(n)]
                assert not shifted
                if tr:
                    mark(v+49,v+121,'legacy.defaultPlaneMatrix')
                mark(z,v,'legacy.defaultPlaneDataTag')
                mark(v,v+24,'legacy.defaultPlaneOrigin')
                mark(v+24,v+48,'legacy.defaultPlaneNormal')
                mark(v+48,v+49,'legacy.defaultPlaneMatrixFlag')
                pose_rows.append([i,a,p,z,v,e,slot,tr,bits,m==transpose(ref_m)])
                counts['defaultPlanes'] += 1
                counts['matrixBitExact'] += bits
                counts['transposeMatches'] += m==transpose(ref_m)
            origin = r['origin']
            assert origin==[9148,9992,5,9343,9972,1,0,0,9851,9926,2,[0,3],1,0,[-7,0,120],0,0,0]
            x,y,j = r['originList']
            assert (x,y)==(9638,9642) and j==r['next']+106
            assert b[x-4:x]==bytes(4) and u16(b,x+2)==0
            mark(x,y,'legacy.originEmptyObjectList')
            start,end,name,z,feat,point,component,body = r['oldExternal']
            assert (start,end,name,z,feat,point,component,body)==(11271,11393,11441,11473,5,0,11322,10001)
            assert u32(b,component+17)==body and u32(b,component+15)!=body and u32(b,component+19)!=body
            select, = [h for h in ghosts[d,g['id']] if h[0]==body]
            assert select[4:]==[0,0,1,1]
            link, = [q for q in ghost_links if q[0]==d and q[1]==streams[cfg]['id'] and q[3]==body]
            assert link[4:7]==[20,-1,S['id']] and component in link[7]
            assert b[name:name+3]==b'\xff\xfe\xff' and b[z-2:z]!=bytes(2)
            assert struct.unpack_from('<iiII',b,end+22)==(-12345,-12345,0,7000)
            mark(component+17,component+21,'legacy.originGhostBodyId')
            mark(end+22,end+30,'legacy.externalPointSignedSentinels')
            mark(end+34,end+38,'legacy.externalPointSaveCode')
            mark(name,z,'legacy.externalPointName')
            a,e,pts,ls,cs,_ = next(q for q in arrays(b,7000) if q[0]==10187)
            assert z==pts[7][3]-19 and (len(pts),len(ls),len(cs))==(12,2,2)
            xy = [struct.unpack_from('<2d',b,q[3]+2) for q in pts]
            lines = [struct.unpack_from('<2H',b,q[3]) for q in ls]
            arcs = [(*struct.unpack_from('<2H',b,q[3]),u16(b,q[2])) for q in cs]
            counts['typedDiameterRecords'] += len(r['oldCircle'])
            counts['typedOtherDimensions'] += len(r['oldDistance'])
            assert u16(b,e+30)==len(r['oldCircle'])
            assert u16(b,r['oldCircle'][-1][1])==len(r['oldDistance'])
            c0,c1,k = arcs[0]
            radius = math.dist(xy[c0],xy[k])
            assert f64(radius)==f64(math.dist(xy[c1],xy[k]))
            near = [j for j,q in enumerate(r['oldCircle']) if q[5]==0 and f64(q[4])==f64(radius)]
            assert near==[3] and arcs[1][0]>=len(xy)
            mark(r['oldCircle'][3][3],r['oldCircle'][3][3]+8,'legacy.dimensionArcRadius')
            radial = [[i, c[3], abs(c[4]-radius)] for i,c in enumerate(r['oldCircle']) if c[5]==0]
            relation = []
            for j,(start,end,p,o,v,H,tail,t,n,flag,word,name) in enumerate(r['oldDistance']):
                counts['dimension.'+name] += 1
                assert b[o:o+8]==f64(v) and u32(b,o-4)==0
                for mode in (0,-1):
                    try:
                        pred=geo(name,H,xy,lines,arcs,mode)
                    except (IndexError, ValueError, ZeroDivisionError):
                        continue
                    label = 'normal' if mode==0 else 'shifted'
                    counts[label+'HandleGeometryChecks'] += 1
                    err=min(abs(v-h) for h in pred)
                    if err<=BAR:
                        counts[label+'HandleGeometryMatches'] += 1
                        if mode==0:
                            mark(o,o+8, 'legacy.dimensionCheckedAngle' if name=='sgAnglDim' else
                                 'legacy.dimensionCheckedLength')
                            relation.append([j,o,name,err])
            assert len(relation)==10 and {q[0] for q in relation}=={7,9,12,14,21,23,28,30,32,34}
            out.append(dict(id=d,stream=S['id'],lw=w['id'],ghost=g['id'],planeRows=pose_rows,
                            emptyList=[x,y,j],ext=[r['oldExternal'],select[1]],
                            radiusTests=radial,geometryMatches=relation,stop=r['stop']))
    assert seen=={'300f9732'} and len(out)==2
    assert counts['shiftedHandleGeometryMatches']==0
    destination.write_text(json.dumps(dict(counts=counts,rows=out,fields=sorted(fields)),indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
