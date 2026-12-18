"""EXP-788. Check flange depth, derived profile and external edges against native caps."""
from collections import Counter, defaultdict
import json
import math
import struct
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE/'EXP784'))
from verify_legacy_sketch import arrays, f64, inputs, planes, transpose, u16, u32

BAR = 1e-9


def scalar(a):
    return struct.unpack('<d',bytes.fromhex(a))[0]


def xyz(a):
    return struct.unpack('<3d',bytes.fromhex(a))


def caps(proof):
    native=[(state,body) for kind,state,ids,bodies in proof[4]
            for atom,rows in bodies if atom==101 and kind=='main' for body in rows]
    (state,body),=native
    cut=defaultdict(set)
    for signature in body[6][3]:
        surf,sense,loops=json.loads(signature)
        if surf[0]!=50:
            continue
        props=dict(surf[1:])
        nx,ny,nz=map(scalar,props['normal'])
        if max(abs(nx),abs(nz))>BAR or abs(abs(ny)-1)>BAR:
            continue
        level=scalar(props['pvec'][1])
        for ring in loops:
            fins=[json.loads(s) for s in ring.split('/')]
            for i,(a,curve,fin) in enumerate(fins):
                b=fins[(i+1)%len(fins)][0]
                if curve[0]!=30:
                    continue
                assert xyz(a)[1]==xyz(b)[1]==level
                cut[level].add(tuple(sorted((a,b))))
    assert len(cut)==2 and all(cut.values())
    return state,body[3],cut


def ordered_error(p,q,a,b):
    return min(max(math.dist(p,a),math.dist(q,b)),max(math.dist(p,b),math.dist(q,a)))


def main(root,maps,replay,native,dest):
    W={r['name']:r for r in json.loads(replay.read_text())['rows']}
    B={r[2]:r for r in json.loads(native.read_text())['rows']}
    seen,fields,proof,counts=set(),[],[],Counter()
    for full in inputs(root,maps):
        d=full['sha'][:8]
        if d!='300f9732' or d in seen:
            continue
        seen.add(d)
        streams={s['name'].split('/')[-1]:s for s in full['streams']}
        for cfg,r in sorted(W.items()):
            s=streams[cfg+'-ResolvedFeatures']; b=s['data']
            mark=lambda a,z,k:fields.append([d,s['id'],a,z,k])
            assert r['completeFlange'][:3]==[37484,75155,80] and r['stop'][:3]==[16,37484,75155]
            assert r['flangeProof'][:3]==[59717,59865,[101]]
            pre,a,z,atom,bends,profile,h,ch,da,dz,value,p_end,fav=r['flangeDepth']
            assert (a,z,atom,da,dz)==(61270,61373,101,61402,62876)
            assert [x[1] for x in bends]==[92,98,110] and profile==r['baseFlange'][3]
            assert u32(b,61343)==atom and u16(b,61359)==3
            assert struct.unpack_from('<3H',b,61361)==tuple(x[0] for x in bends)
            assert u16(b,61371)==profile
            mark(61343,61347,'legacy.sheetmetalComponentAtom')
            mark(61359,61367,'legacy.sheetmetalComponentBends')
            mark(61371,61373,'legacy.sheetmetalComponentProfile')
            state,owner,cap=caps(B[cfg])
            assert B[cfg][0:3]==[d,s['id'],cfg] and owner==80
            levels=sorted(cap)
            depth=levels[-1]-levels[0]
            assert f64(depth)==f64(ch)==f64(value)
            for off in (61394,p_end-8,fav-36,fav-12):
                assert b[off:off+8]==f64(depth)
                assert b[off-2:off+6]!=f64(depth) and b[off+2:off+10]!=f64(depth)
                mark(off,off+8,'legacy.baseFlangeDepthMetres')
            _,g_end,_,groups=r['flangeGroups']
            assert g_end==62992 and len(groups)==4
            assert [[v[3] for v in g[3]] for g in groups]==[[3,1],[0],[1,0],[0,1]]
            for a,z,ob,H in groups:
                assert ob==r['firstSketch'][5] and u32(b,a)==len(H) and u16(b,a+4)==ob
                mark(a,a+6,'legacy.flangeSourceSketchHandleGroup')
                for q,h,k,i,_ in H:
                    assert u16(b,q+2)==i and h-q==12
                    mark(q,q+4,'legacy.flangeSourceSketchHandle')
            a,z,feat,body,body_end,obj,pl,pl_end,plane,M,chains,axis,num=r['derivedProof']
            assert (a,z,feat,body,body_end,pl,pl_end,plane,axis,num)==(
                62992,75155,117,63163,75135,74962,75017,3,0,4)
            ref=planes(streams[cfg+'-LWDATA'],7000)[plane][2]
            assert ref==tuple(x for row in M for x in row)
            assert b[pl_end+7:pl_end+79]==f64(*ref)!=f64(*transpose(ref))
            mark(pl_end+7,pl_end+79,'legacy.derivedFlangePlaneMatrix')
            order=[x[2][0] for x in chains]
            assert order==([1,2,3] if cfg=='Config-0' else [3,2,1])
            for start,end,seq in chains:
                assert u16(b,start+2)==1 and u32(b,start+4)==seq[0]
                mark(start+4,start+8,'legacy.derivedFlangeChainMember')
            start,end,P,L,C,_=next(q for q in arrays(b,7000) if q[0]==63165)
            assert (len(P),len(L),len(C),r['derivedDimensions'])==(13,4,3,[10,10])
            xy=[struct.unpack_from('<2d',b,q[3]+2) for q in P]
            edges=[]
            for slot,q in enumerate(L):
                A,B0=struct.unpack_from('<2H',b,q[3])
                controls=[]
                for level in levels:
                    pts=[xy[k] for k in (A,B0)]
                    project=lambda v,sign=1: (v[0],level,-sign*v[1])
                    u,v=map(project,pts)
                    sig=tuple(sorted((f64(*u).hex(),f64(*v).hex())))
                    match=[(a,b0) for a,b0 in cap[level] if ordered_error(u,v,xyz(a),xyz(b0))<=BAR]
                    assert (len(match),sig in cap[level])==((1,True) if slot in (1,3) else (0,False))
                    wrong=[
                        ordered_error(project(pts[0],-1),project(pts[1],-1),xyz(a),xyz(b0))
                        for a,b0 in cap[level]]
                    assert min(wrong)>BAR
                    shift=lambda p:(p[0]+1e-6,p[1],p[2])
                    assert all(ordered_error(shift(u),shift(v),xyz(a),xyz(b0))>BAR for a,b0 in cap[level])
                    controls.append(len(match))
                    counts['exactNativeCapEdges']+=len(match)
                if slot in (1,3):
                    for k in (A,B0):
                        mark(P[k][3]+2,P[k][3]+18,'legacy.derivedFlangePointOnCap')
                edges.append([slot,[A,B0],controls])
            e0,e1=r['derivedRefs']
            assert e0[5]==L[1][4] and e1[5]==L[3][4]
            assert [x[1] for x in e0[-2]]==[80,80,92] and [x[1] for x in e1[-2]]==[80,80,98,80]
            s0,s1,idx,source,link=e0[-1]
            assert (s0,s1,source,link-idx)==(65471,65495,98,1) and e1[-1] is None
            assert u16(b,s0+6)==r['link'][9] and u32(b,s0+8)==source
            mark(s0,s0+12,'legacy.derivedEdgeSecondUnbendLink')
            for q in (e0,e1):
                ext,ent,ent_end,tail,name,z,tag,n,chain,extra=q
                assert u32(b,tail+34)==7000 and struct.unpack_from('<ii',b,tail+22)==(-12345,-12345)
                assert name==tail+48 and u16(b,name)==0xfeff and n==5
                for a,z in ((tail+22,tail+30),(tail+34,tail+38)):
                    mark(a,z,'legacy.derivedEdgeTrailerFields')
            proof.append(dict(id=d,stream=s['id'],state=state,owner=owner,depthOffsets=[61394,p_end-8,fav-36,fav-12],
                              plane=plane,order=order,edges=edges,sourceBends=[x[1] for x in bends],
                              external=[e0[:6]+e0[-2:],e1[:6]+e1[-2:]]))
    assert len(proof)==2 and counts['exactNativeCapEdges']==8
    dest.write_text(json.dumps(dict(counts=counts,rows=proof,fields=sorted(fields)),indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
