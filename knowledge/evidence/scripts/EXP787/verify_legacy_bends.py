"""EXP-787. Match archived bend centres, angles and radii to native cylinder trims."""
from collections import Counter, defaultdict
import json
import math
import struct
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE/'EXP784'))
from verify_legacy_sketch import arrays, f64, inputs, u16

BAR = 1e-9
RANGES = ((37576,44932,92),(44932,52143,98),(52143,59540,110))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def angle(a,b):
    cross = (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    return math.atan2(math.hypot(*cross),dot(a,b))


def scalar(x):
    return struct.unpack('<d',bytes.fromhex(x))[0]


def cylinders(same_config):
    source = [(state,body) for kind,state,ids,bodies in same_config[4] if kind=='main'
              for atom,rows in bodies if atom==101 for body in rows]
    (state,body), = source
    native = defaultdict(list)
    for f in body[6][3]:
        surface,sense,loops = json.loads(f)
        if surface[0]!=51:
            continue
        data = dict(surface[1:])
        center = tuple(map(scalar,data['pvec']))
        axis = tuple(map(scalar,data['axis']))
        radius = scalar(data['radius'])
        U=[]
        for loop in loops:
            for item in loop.split('/'):
                p,curve,sense = json.loads(item)
                vertex=struct.unpack('<3d',bytes.fromhex(p))
                delta=tuple(x-y for x,y in zip(vertex,center))
                length=dot(delta,axis)/dot(axis,axis)
                U.append(tuple(x-length*y for x,y in zip(delta,axis)))
        errors=[abs(math.hypot(*u)-radius) for u in U]
        assert len(U)==4 and max(errors)<=BAR
        fan = max(angle(u,v) for u in U for v in U)
        native[bytes.fromhex(''.join(data['pvec']))].append((radius,fan,axis))
    return state,body[3],native


def main(root,maps,replay,native,dest):
    W = {r['name']:r for r in json.loads(replay.read_text())['rows']}
    B = {r[2]:r for r in json.loads(native.read_text())['rows']}
    seen, fields, proof, counts = set(), [], [], Counter()
    for full in inputs(root,maps):
        d=full['sha'][:8]
        if d!='300f9732' or d in seen:
            continue
        seen.add(d)
        streams={s['name'].split('/')[-1]:s for s in full['streams']}
        for cfg,r in sorted(W.items()):
            s=streams[cfg+'-ResolvedFeatures']
            b=s['data']
            mark=lambda a,z,k:fields.append([d,s['id'],a,z,k])
            _,_,pts,lines,arcs,_=next(q for q in arrays(b,7000) if q[0]==10187)
            stat,mod,pairs=cylinders(B[cfg])
            assert B[cfg][0:3]==[d,s['id'],cfg] and mod==80 and len(pairs)==3
            assert r['baseFlange']==[37484,59651,80,r['top'][-2][2],22,4]
            assert r['stop'][:3]==[16,37484,59651]
            proven, selected=[],set()
            for j,(a,z,feature,p_at,pose,own,ob,H,display) in enumerate(r['bendRecords']):
                assert (a,z,feature)==RANGES[j] and ob==r['firstSketch'][5] and u16(b,own)==ob
                r_at,t_at,owner,second,theta,arc,r_end,t_end,favorite=display
                assert owner==mod and len(arc)==10
                x=t_end+69
                raw=b[x:x+24]
                assert raw in pairs and raw not in selected
                selected.add(raw)
                R=struct.unpack_from('<d',b,r_end-8)[0]
                T=struct.unpack_from('<d',b,t_end-8)[0]
                assert f64(T)==f64(theta)
                bends=pairs[raw]
                assert len(bends)==2
                radii=sorted(q[0] for q in bends)
                assert R==radii[j<2] and math.isclose(radii[1]-radii[0],0.001,abs_tol=BAR,rel_tol=0)
                errors=[abs(q[1]-T) for q in bends]
                assert max(errors)<=BAR
                p,e,m,scl=pose[0]
                assert m is not None and scl==1
                raw_matrix=struct.unpack_from('<9d',b,p+1)
                assert raw_matrix==tuple(y for row in m for y in row)
                assert f64(math.atan2(raw_matrix[6],raw_matrix[0]))==f64(T)
                assert abs(math.atan2(raw_matrix[2],raw_matrix[0])-T)>BAR
                expected_display=angle(arc[:3],arc[3:6])
                assert abs(expected_display-T)<=BAR
                assert all(abs(k-radii[1])<=BAR for k in (math.hypot(*arc[6:8]),math.hypot(*arc[8:10])))
                assert b[x-2:x+22] not in pairs and b[x+2:x+26] not in pairs
                v=struct.unpack('<3d',raw)
                assert all(math.dist((v[0]+1e-6,*v[1:]),struct.unpack('<3d',p))>BAR for p in pairs)
                assert all(abs(k[1]-T)>BAR for p,other in pairs.items() if p!=raw for k in other)
                if j<2:
                    at=H[0][3]
                    source={0:lines,1:arcs}
                    ends=[struct.unpack_from('<2H',b,source[int('Arc' in kind)][slot][3])
                          for o,end,kind,slot,idx in H[1:]]
                    assert set(ends[0])&set(ends[1])=={at} and at<len(pts)
                    counts['jointSlots']+=1
                else:
                    assert [h[3] for h in H]==[0,0x777f,0x777f]
                    _,_,v1,v2,center=r['firstSketch'][-1][2]
                    xy=lambda p:struct.unpack_from('<2d',b,pts[p][3]+2)
                    assert all(f64(math.dist(xy(i),xy(center)))==f64(radii[1]) for i in (v1,v2))
                    counts['arcRadiusFromSketch']+=1
                counts['nativeFaceChecks']+=len(bends)
                counts['centresExact']+=1
                counts['signedRotationExact']+=1
                mark(x,x+24,'legacy.bendNativeCylinderCentre')
                mark(t_end-8,t_end,'legacy.bendAngleRadians')
                mark(p+1,p+73,'legacy.bendAngleMatrix')
                mark(own,own+2,'legacy.bendSourceSketchRef')
                proven.append([feature,a,z,r_end-8,t_at,t_end-8,x,p+1,own,stat,errors,j<2])
            assert len(selected)==3
            proof.append(dict(id=d,stream=s['id'],owner=mod,rows=proven))
    assert len(proof)==2 and counts['nativeFaceChecks']==12
    dest.write_text(json.dumps(dict(counts=counts,rows=proof,fields=sorted(fields)),indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
