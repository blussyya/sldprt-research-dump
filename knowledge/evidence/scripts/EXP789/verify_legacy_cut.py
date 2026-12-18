"""EXP-789. Verify the first legacy cut's source, depth and native effect."""
from collections import Counter
import json
import struct
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE/'EXP784'))
from verify_legacy_sketch import f64, inputs, u16, u32

BAR = 1e-9


def body_at(tries,atom,owner):
    (state,body),=[(i,b) for mode,i,ids,rows in tries[4] if mode=='main'
                   for k,bodies in rows if k==atom for b in bodies]
    assert body[3]==owner and len(body[5])==len(set(map(tuple,body[5])))
    return state,body


def real(h):
    return struct.unpack('<d',bytes.fromhex(h))[0]


def axial_faces(body):
    for f in body[6][3]:
        surface,sense,loops=json.loads(f)
        if surface[0]==50:
            q=dict(surface[1:])
            n=tuple(map(real,q['normal']))
            if abs(abs(n[1])-1)<1e-12 and abs(n[0])+abs(n[2])<1e-12:
                yield real(q['pvec'][1]),n[1]


def fixed_far(body,level):
    return sorted(f64(*v) for v in body[5] if abs(v[1]-level)<=BAR)


def main(root,maps,replay,native,dest):
    W={r['name']:r for r in json.loads(replay.read_text())['rows']}
    B={r[2]:r for r in json.loads(native.read_text())['rows']}
    proof,fields,seen,counts=[],[],set(),Counter()
    for part in inputs(root,maps):
        d=part['sha'][:8]
        if d!='300f9732' or d in seen:
            continue
        seen.add(d)
        streams={s['name'].split('/')[-1]:s for s in part['streams']}
        for cfg,r in sorted(W.items()):
            s=streams[cfg+'-ResolvedFeatures']; b=s['data']
            mark=lambda a,z,k:fields.append([d,s['id'],a,z,k])
            assert B[cfg][0:3]==[d,s['id'],cfg]
            (a,z,feature,obj,profile,profile_id,ba,bz,kinds,owners,fa,fz,box,boxz,gbox,gboxz,
             pm,pmz)=r['cutProof'][:18]
            end,endz,param,paramz,depth,fav,src,srcz=r['cutProof'][18:]
            assert (a,z,feature,profile_id)==(75155,78057,137,117)
            assert r['stop'][:3]==[18,78057,78059]
            assert (ba,bz,kinds,owners)==(75391,75600,[101],[80,0,0])
            assert (fa,fz,box,boxz,gbox,gboxz)==(75943,76125,76129,76205,76353,76407)
            assert (pm,pmz,end,endz,src,srcz)==(76421,76489,76489,77934,78004,78057)
            assert u16(b,75236)==profile==r['derivedProof'][5]-2
            assert u16(b,76203)==u16(b,76405)==obj
            assert struct.unpack_from('<3I',b,bz)==(1,101,80)
            m,p=body_at(B[cfg],101,80)
            n,q=body_at(B[cfg],102,137)
            assert q[4]-p[4]==10
            assert r['flangeDepth'][7]==0.336 and depth==0.01
            v0=sorted(v[1] for v in p[5]); v1=sorted(v[1] for v in q[5])
            assert (v0[0],v0[-1])==(v1[0],v1[-1])==(0,0.336)
            assert fixed_far(p,v0[-1])==fixed_far(q,v0[-1]) and len(fixed_far(q,v0[-1]))==12
            f0=list(axial_faces(p));f1=list(axial_faces(q))
            realized=[(abs(y-depth),sgn) for y,sgn in f1 if abs(y-depth)<=BAR]
            v_real=[abs(y-depth) for y in v1 if abs(y-depth)<=BAR]
            assert len(realized)==7 and len(v_real)==20
            assert sum(sgn>0 for err,sgn in realized)==5
            assert not any(abs(y-depth)<=BAR for y,sgn in f0)
            assert all(abs(y-target)>BAR for y in v1 for target in (-depth,v0[-1]-depth,depth+1e-6))
            for pos in (paramz-8,fav-36,fav-12):
                assert b[pos:pos+8]==f64(depth)
                assert b[pos-2:pos+6]!=f64(depth) and b[pos+2:pos+10]!=f64(depth)
                mark(pos,pos+8,'legacy.cutVerifiedDepthMetres')
            mark(75236,75238,'legacy.cutSourceDerivedProfile')
            mark(bz,bz+12,'legacy.cutScopeAtomAndOwner')
            mark(76203,76205,'legacy.cutBoundingBoxOwner')
            mark(76405,76407,'legacy.cutGroupBoundingBoxOwner')
            counts['newDepthFaces']+=len(realized);counts['newDepthVertices']+=len(v_real)
            counts['unchangedFarCapVertices']+=12
            proof.append(dict(id=d,stream=s['id'],scope=[101,m,80],result=[102,n,137],
                depthOffsets=[paramz-8,fav-36,fav-12],depth=depth,
                counts=[p[4],q[4],len(realized),len(v_real)],
                errors=[max(e for e,sgn in realized),max(v_real)],end=z))
    assert len(proof)==2 and counts['newDepthFaces']==14
    dest.write_text(json.dumps(dict(counts=counts,rows=proof,fields=sorted(fields)),indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
